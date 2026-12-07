from copy import deepcopy
from datetime import UTC, datetime, timedelta
from uuid import uuid4

import pytest
from gpu_platform_agent.kubernetes_http import KubernetesError

from scripts import runtime_meter_workloads as meter


def make_request(monkeypatch):
    def new():
        return str(uuid4())

    ticket, slot_uid, lws_uid = (new() for _ in range(3))
    nodes = {new(): {}, new(): {}}
    approval = {
        "nodes": nodes,
        "submitted_group": {"lws_uid": lws_uid},
        "binding_slot": {"s1_uid": ticket, "namespace": "trial-system"},
        "expires_at": (datetime.now(UTC) + timedelta(minutes=1)).isoformat(),
    }
    monkeypatch.setattr(
        meter,
        "read_slot",
        lambda *_: ({"metadata": {"uid": slot_uid}}, approval["submitted_group"]),
    )
    templates = {}
    for node in nodes:
        for source, template, _, phase in meter.workloads(ticket, node):
            annotations = {
                "gpu-platform.dev/s1-uid": ticket,
                "gpu-platform.dev/group-slot-uid": slot_uid,
                "gpu-platform.dev/lws-uid": lws_uid,
                "gpu-platform.dev/node-uid": node,
            }
            templates[template] = {
                "kind": "PodTemplate",
                "metadata": dict(
                    name=template, namespace="trial-system", uid=new(), annotations=annotations
                ),
                "template": {
                    "metadata": {
                        "labels": {
                            "gpu-platform.dev/source": source.replace("-", ""),
                            "gpu-platform.dev/role": "source-stage"
                            if phase == "stage"
                            else "session",
                        },
                        "annotations": {"gpu-platform.dev/source-id": source},
                    },
                    "spec": {"containers": [{"name": "observer", "image": "test"}]},
                },
            }

    class API:
        def __init__(self):
            self.created = {}
            self.probes = []

        def request(self, method, path, body=None):
            if method == "GET":
                name = path.rsplit("/", 1)[1]
                if name in templates:
                    return deepcopy(templates[name])
                if path in self.created:
                    return self.created[path]
                raise KubernetesError(404)
            assert method == "POST"
            if path.endswith("?dryRun=All"):
                self.probes.append((path.removesuffix("?dryRun=All"), deepcopy(body)))
                return body
            assert path.rsplit("/", 1)[1] in ("jobs", "pods")
            assert self.probes[-1] == (path, body)
            name = body["metadata"]["name"]
            assert path + "/" + name not in self.created
            value = dict(body, metadata=dict(body["metadata"], uid=new()))
            self.created[path + "/" + name] = value
            return value

    return approval, templates, API()


def test_only_four_approved_workloads_and_no_replay(monkeypatch):
    approval, templates, api = make_request(monkeypatch)
    result = meter.submit_reviewed(approval, api)
    assert len(result) == len(api.created) == 4
    assert {x["approval_uid"] for x in result.values()} == {
        v["metadata"]["uid"] for v in templates.values()
    }
    assert [row["kind"] for row in api.created.values()] == ["Job", "Pod", "Job", "Pod"]
    for row in api.created.values():
        assert (
            row["metadata"]["labels"]["gpu-platform.dev/meter-request"]
            == approval["binding_slot"]["s1_uid"]
        )
    with pytest.raises(ValueError, match="MeteringWorkloadAlreadyExists"):
        meter.submit_reviewed(approval, api)
    assert len(api.created) == 4


@pytest.mark.parametrize("field", ["s1-uid", "node-uid", "lws-uid", "group-slot-uid"])
def test_changed_template_is_rejected_before_create(monkeypatch, field):
    approval, templates, api = make_request(monkeypatch)
    next(iter(templates.values()))["metadata"]["annotations"]["gpu-platform.dev/" + field] = str(
        uuid4()
    )
    with pytest.raises(ValueError, match="MeteringApprovalChanged"):
        meter.submit_reviewed(approval, api)
    assert api.created == {}


def test_policy_propagates_before_first_real_create(monkeypatch):
    approval, _, api = make_request(monkeypatch)
    request = api.request
    delays = []

    def lag(method, path, body=None):
        if path.endswith("?dryRun=All") and not delays:
            raise KubernetesError(422)
        return request(method, path, body)

    monkeypatch.setattr(api, "request", lag)
    assert len(meter.submit_reviewed(approval, api, pause=delays.append)) == 4
    assert delays == [1]


@pytest.mark.parametrize(("status", "probes"), [(422, 4), (403, 1)])
def test_denied_probe_never_creates(monkeypatch, status, probes):
    approval, _, api = make_request(monkeypatch)
    request = api.request
    attempts = []

    def deny(method, path, body=None):
        if path.endswith("?dryRun=All"):
            attempts.append(path)
            raise KubernetesError(status)
        return request(method, path, body)

    monkeypatch.setattr(api, "request", deny)
    with pytest.raises(KubernetesError) as error:
        meter.submit_reviewed(approval, api, pause=lambda _: None)
    assert error.value.status == status
    assert len(attempts) == probes
    assert not api.created


def test_replaced_approval_after_probe_never_creates(monkeypatch):
    approval, templates, api = make_request(monkeypatch)
    request = api.request

    def replace(method, path, body=None):
        result = request(method, path, body)
        if path.endswith("?dryRun=All"):
            next(iter(templates.values()))["metadata"]["uid"] = str(uuid4())
        return result

    monkeypatch.setattr(api, "request", replace)
    with pytest.raises(ValueError, match="MeteringApprovalChanged"):
        meter.submit_reviewed(approval, api)
    assert not api.created


def test_lost_real_reply_does_not_retry(monkeypatch):
    approval, _, api = make_request(monkeypatch)
    request = api.request

    def lost_reply(method, path, body=None):
        result = request(method, path, body)
        if method == "POST" and not path.endswith("?dryRun=All"):
            raise KubernetesError(504)
        return result

    monkeypatch.setattr(api, "request", lost_reply)
    with pytest.raises(KubernetesError) as error:
        meter.submit_reviewed(approval, api)
    assert error.value.status == 504
    assert len(api.created) == len(api.probes) == 1


def test_probe_wait_respects_remaining_approval_time(monkeypatch):
    approval, _, api = make_request(monkeypatch)
    deadline = datetime.fromisoformat(approval["expires_at"])
    now = deadline - timedelta(milliseconds=250)
    request = api.request
    attempts = []

    def delay(seconds):
        nonlocal now
        now += timedelta(seconds=seconds)

    def deny(method, path, body=None):
        if path.endswith("?dryRun=All"):
            attempts.append(path)
            raise KubernetesError(422)
        return request(method, path, body)

    monkeypatch.setattr(api, "request", deny)
    with pytest.raises(ValueError, match="CompactInstallWindowExpired"):
        meter.submit_reviewed(approval, api, clock=lambda: now, pause=delay)
    assert now == deadline
    assert len(attempts) == 1
    assert not api.created


def test_workload_access_template_avoids_configmap_param_kind():
    from pathlib import Path

    template = (
        Path(__file__).resolve().parents[1]
        / "deploy/runtime-observer-installer/templates/workload-access.yaml"
    ).read_text()
    assert '"paramKind" (dict "apiVersion" "v1" "kind" "ConfigMap")' not in template
    assert '"paramKind" (dict "apiVersion" "v1" "kind" "PodTemplate")' in template
    assert "gp-meter-s1-%s" in template
    assert '"parameterNotFoundAction" "Deny"' in template
    assert "params.metadata.ownerReferences.exists" in template


def test_pre_reservation_denial_rejects_meter_run_param_failure():
    from scripts.verify_meter_workload_gate import assert_pre_reservation_denial

    # Regression for HTTP 422 where gp-meter-run failed before gp-approved-*.
    with pytest.raises(ValueError, match="MeterRunParamOrPolicyDenied"):
        assert_pre_reservation_denial(
            "nri-s1-abc-stage",
            1,
            "ValidatingAdmissionPolicy 'gp-meter-run-123' with binding 'gp-meter-run-123' denied request: failed to configure binding: no params found for policy binding with `Deny` parameterNotFoundAction",
            "gp-approved-abc-stage",
        )
    # Expected pre-reservation state: gp-meter-run passes, gp-approved-* denies.
    assert_pre_reservation_denial(
        "nri-s1-abc-stage",
        1,
        "ValidatingAdmissionPolicy 'gp-approved-abc-stage' with binding 'gp-approved-abc-stage' denied request: failed to configure binding: no params found for policy binding with `Deny` parameterNotFoundAction",
        "gp-approved-abc-stage",
    )


def test_build_and_mutate_approved_stage_job():
    from scripts.verify_meter_workload_gate import (
        build_approved_workload,
        mutate_approved_workload,
    )

    ticket = str(uuid4())
    tpl_uid = str(uuid4())
    src = "e66061068de25ee195a07262528f1577"
    template = {
        "metadata": {"name": f"gp-approved-{src}-stage", "uid": tpl_uid},
        "template": {
            "metadata": {
                "labels": {
                    "gpu-platform.dev/source": src,
                    "gpu-platform.dev/role": "source-stage",
                },
                "annotations": {
                    "gpu-platform.dev/source-id": "e6606106-8de2-5ee1-95a0-7262528f1577"
                },
            },
            "spec": {"containers": [{"name": "source-stage", "image": "observer:v1"}]},
        },
    }
    job = build_approved_workload(template, ticket, "trial-system")
    assert job["kind"] == "Job"
    assert job["metadata"]["name"] == f"nri-s1-{src}-stage"
    assert job["metadata"]["labels"]["gpu-platform.dev/meter-request"] == ticket
    assert job["metadata"]["annotations"]["gpu-platform.dev/meter-approval"] == tpl_uid
    mutated = dict(mutate_approved_workload(job, "user-ns"))
    assert set(mutated) == {
        "wrong-approval-uid",
        "extra-annotation",
        "mutated-image",
        "direct-node-name",
        "workspace-namespace",
        "mutated-backoff-limit",
    }
    assert mutated["mutated-backoff-limit"]["spec"]["backoffLimit"] == 1
    assert mutated["workspace-namespace"]["metadata"]["namespace"] == "user-ns"
