"""Approved references through real control-plane accounting and an injected cluster API."""

import copy
import json
from uuid import uuid4

import pytest
from gpu_platform.adapters.agent_runtime import RoutedRuntime
from gpu_platform.application.worker import Worker
from gpu_platform_agent.cpu_journal import CpuJournal
from gpu_platform_agent.journal import ProtocolError
from gpu_platform_agent.kubernetes_http import KubernetesError
from gpu_platform_agent.user_cpu_jobs import UserCpuConfig
from gpu_platform_contracts.user_cpu import UserCpuReferences
from pydantic import ValidationError
from test_user_cpu_execution import (
    cpu_spec,
    drive_user,
    start,
    status,
)
from test_user_cpu_execution import user_cpu as user_cpu
from test_user_submissions import cancel, create, spec, sql
from test_workload_compiler import SECRET_ID, ref

MARKER = "c2VjcmV0LXZhbHVlLW11c3Qtbm90LWJlLXBlcnNpc3RlZA=="


@pytest.fixture
def references(h, user_cpu):
    bundle, http = user_cpu
    directory, _, cfg, now, api, backend = bundle
    body = cpu_spec(h)
    body["storage_refs"] = spec(h)["storage_refs"]
    body["secret_refs"] = [{"secret_id": SECRET_ID, "key": "token", "environment_name": "TOKEN"}]
    mapping = {
        "storage": [
            {
                "storage_id": r["storage_id"],
                "rank": 0,
                "claim": ref(f"claim-{i}"),
                "volume": ref(f"volume-{i}"),
                "access_mode": "ReadWriteOnce",
                "writable": not r["read_only"],
            }
            for i, r in enumerate(body["storage_refs"])
        ],
        "secrets": [
            {
                "secret_id": SECRET_ID,
                "object": ref("model-token"),
                "resource_version": "42",
                "keys": ["token"],
            }
        ],
    }
    cfg = UserCpuConfig({**cfg.values, "references": mapping})
    backend.config = api.cfg = cfg
    objects = {}
    prefix = "/api/v1/namespaces/" + cfg["namespace"]
    for r in mapping["storage"]:
        objects[prefix + "/persistentvolumeclaims/" + r["claim"]["name"]] = {
            "metadata": {**r["claim"], "namespace": cfg["namespace"]},
            "status": {"phase": "Bound"},
            "spec": {"volumeName": r["volume"]["name"], "accessModes": [r["access_mode"]]},
        }
        objects["/api/v1/persistentvolumes/" + r["volume"]["name"]] = {
            "metadata": r["volume"],
            "status": {"phase": "Bound"},
            "spec": {
                "claimRef": {**r["claim"], "namespace": cfg["namespace"]},
                "accessModes": [r["access_mode"]],
            },
        }
    secret = mapping["secrets"][0]
    objects[prefix + "/secrets/" + secret["object"]["name"]] = {
        "metadata": {**secret["object"], "namespace": cfg["namespace"], "resourceVersion": "42"},
        "immutable": True,
        "data": {"token": MARKER},
    }
    original = api.request

    def request(method, path, value=None, **kwargs):
        if path in objects:
            assert method == "GET", "reference objects must never be changed or cleaned up"
            api.calls.append((method, path, None))
            if objects[path] is None:
                raise KubernetesError(404)
            return copy.deepcopy(objects[path])
        return original(method, path, value, **kwargs)

    api.request = request
    return directory, cfg, now, api, backend, http, body, objects


@pytest.mark.parametrize("ending", ["success", "cancel", "timeout"])
def test_reference_execution_settlement_and_non_destructive_cleanup(h, references, ending):
    directory, cfg, now, api, backend, http, body, objects = references
    row = create(h, body).json()
    response = start(h, row)
    assert response.status_code == 200, response.text
    worker = Worker(h.db.uow, RoutedRuntime(h.db.uow, h.runtime))
    before = copy.deepcopy(objects)
    with CpuJournal(directory, backend, clock=lambda: now[0], inventory=True) as journal:
        active = drive_user(h, worker, journal, http, row, "Running")
        pod = api.pods[0]["spec"]
        assert pod["volumes"][1]["persistentVolumeClaim"] == {
            "claimName": "claim-0",
            "readOnly": True,
        }
        assert pod["volumes"][2]["persistentVolumeClaim"]["readOnly"] is False
        env = pod["containers"][0]["env"]
        assert next(e for e in env if e["name"] == "TOKEN")["valueFrom"]["secretKeyRef"] == {
            "name": "model-token",
            "key": "token",
            "optional": False,
        }
        # Kubernetes omits false value fields, but not pointer-valued optional=false.
        del pod["volumes"][2]["persistentVolumeClaim"]["readOnly"]
        del pod["containers"][0]["volumeMounts"][2]["readOnly"]
        journal.reconcile(active["execution"]["attempt_id"])
        if ending == "cancel":
            assert cancel(h, active, revision=2).status_code == 200
        elif ending == "timeout":
            now[0] += 21000
            journal.reconcile(active["execution"]["attempt_id"])
            assert api.job["spec"]["activeDeadlineSeconds"] == 1
        api.finish(ending == "success")
        now[0] += 2000
        final = drive_user(h, worker, journal, http, row, "Finished")
        assert final["execution"]["release_state"] == "ReleaseVerified"
        assert (
            final["execution"]["outcome"]
            == {"success": "Succeeded", "cancel": "Cancelled", "timeout": "TimedOut"}[ending]
        )
        journal.cleanup(final["execution"]["attempt_id"])
        assert api.job is api.net is None
        persisted = json.dumps([dict(r) for r in journal.c.execute("SELECT state FROM executions")])
        assert MARKER not in persisted
    assert objects == before
    assert len(sql(h, "SELECT * FROM control.usage_intervals")) == 1
    assert not sql(h, "SELECT * FROM fake_runtime.executions")
    # Binding snapshots are pinned before create and again before unsuspend.
    for path in objects:
        assert len([c for c in api.calls if c[:2] == ("GET", path)]) >= 2


@pytest.mark.parametrize(
    "fault",
    [
        "pvc-uid",
        "pv-uid",
        "claim-owner",
        "unbound",
        "block",
        "deleted",
        "secret-uid",
        "secret-version",
        "mutable",
        "missing-key",
        "missing-object",
    ],
)
@pytest.mark.parametrize("stage", ["before-create", "before-activate"])
def test_dependency_changes_never_activate_and_cancel_releases_only_unexecuted(
    h, references, fault, stage
):
    directory, cfg, now, api, backend, http, body, objects = references
    claim = next(v for p, v in objects.items() if "/persistentvolumeclaims/" in p)
    volume = next(v for p, v in objects.items() if "/persistentvolumes/" in p)
    secret = next(v for p, v in objects.items() if "/secrets/" in p)

    def corrupt():
        if fault in {"pvc-uid", "pv-uid", "secret-uid"}:
            {"pvc-uid": claim, "pv-uid": volume, "secret-uid": secret}[fault]["metadata"]["uid"] = (
                str(uuid4())
            )
        elif fault == "claim-owner":
            volume["spec"]["claimRef"]["uid"] = str(uuid4())
        elif fault == "unbound":
            claim["status"]["phase"] = "Pending"
        elif fault == "block":
            volume["spec"]["volumeMode"] = "Block"
        elif fault == "deleted":
            claim["metadata"]["deletionTimestamp"] = "2026-09-20T00:00:00Z"
        elif fault == "secret-version":
            secret["metadata"]["resourceVersion"] = "43"
        elif fault == "mutable":
            secret["immutable"] = False
        elif fault == "missing-key":
            secret["data"] = {}
        else:
            objects[next(p for p in objects if "/secrets/" in p)] = None

    original = api.request
    if stage == "before-create":
        corrupt()
    else:

        def changed(method, path, value=None, **kwargs):
            result = original(method, path, value, **kwargs)
            if method == "POST" and path.endswith("/jobs"):
                corrupt()
            return result

        api.request = changed
    row = create(h, body).json()
    result = start(h, row).json()
    worker = Worker(h.db.uow, RoutedRuntime(h.db.uow, h.runtime))
    worker.once()
    with CpuJournal(directory, backend, clock=lambda: now[0]) as journal:
        journal.apply_batch(http.request("/commands")["items"])
        assert not api.pods
        assert (api.job is None) == (stage == "before-create")
        if api.job:
            assert api.job["spec"]["suspend"] is True
        with pytest.raises((ProtocolError, KubernetesError)):
            journal.reconcile(result["execution"]["attempt_id"])
        assert status(h, row)["reservation_active"]
        assert cancel(h, result, revision=2).status_code == 200
        final = drive_user(h, worker, journal, http, row, "Finished")
        assert final["execution"]["release_state"] == "ReleaseVerified"
        journal.cleanup(final["execution"]["attempt_id"])
        assert not sql(h, "SELECT * FROM control.usage_intervals")
    assert not any(
        c[0] == "PATCH" and any(o["path"] == "/spec/suspend" for o in c[2]) for c in api.calls
    )


@pytest.mark.parametrize(
    "fault", ["storage-unmapped", "write-denied", "secret-unmapped", "key-denied"]
)
def test_operator_mapping_is_required_in_addition_to_project_policy(h, references, fault):
    directory, cfg, now, api, backend, http, body, _ = references
    mapping = copy.deepcopy(cfg.values["references"])
    if fault == "storage-unmapped":
        mapping["storage"] = []
    elif fault == "write-denied":
        mapping["storage"][1]["writable"] = False
    elif fault == "secret-unmapped":
        mapping["secrets"] = []
    else:
        mapping["secrets"][0]["keys"] = ["other"]
    backend.config = UserCpuConfig({**cfg.values, "references": mapping})
    row = create(h, body).json()
    result = start(h, row).json()
    worker = Worker(h.db.uow, RoutedRuntime(h.db.uow, h.runtime))
    worker.once()
    with CpuJournal(directory, backend, clock=lambda: now[0]) as journal:
        with pytest.raises(ProtocolError, match="compilation rejected"):
            journal.record_intent(http.request("/commands")["items"][0])
        assert api.job is api.net is None
        assert not list(journal.c.execute("SELECT * FROM executions"))
        assert status(h, row)["reservation_active"]
        assert cancel(h, result, revision=2).status_code == 200
        final = drive_user(h, worker, journal, http, row, "Finished")
        assert final["execution"]["release_state"] == "ReleaseVerified"


@pytest.mark.parametrize("field", ["storage_id", "claim", "volume"])
def test_ambiguous_mapping_rejected(h, references, field):
    _, cfg, *_ = references
    mapping = copy.deepcopy(cfg.values["references"])
    mapping["storage"][1][field] = mapping["storage"][0][field]
    with pytest.raises(ValidationError, match="duplicate reference"):
        UserCpuReferences.model_validate(mapping)


def test_restart_cannot_replace_pinned_reference_mapping(h, references):
    directory, cfg, now, api, backend, http, body, _ = references
    row = create(h, body).json()
    assert start(h, row).status_code == 200
    worker = Worker(h.db.uow, RoutedRuntime(h.db.uow, h.runtime))
    with CpuJournal(directory, backend, clock=lambda: now[0]) as journal:
        drive_user(h, worker, journal, http, row, "Running")
    mapping = copy.deepcopy(cfg.values["references"])
    mapping["storage"][0]["claim"]["uid"] = str(uuid4())
    backend.config = UserCpuConfig({**cfg.values, "references": mapping})
    with pytest.raises(ProtocolError, match="configuration changed"):
        CpuJournal(directory, backend, clock=lambda: now[0])
