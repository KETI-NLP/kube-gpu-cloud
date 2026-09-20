"""Two-rank reference contracts and live dependency gates using injected Kubernetes."""

import copy
import json
from datetime import UTC, datetime, timedelta
from uuid import uuid4

import pytest
from gpu_platform_agent.journal import ProtocolError
from gpu_platform_agent.kubernetes_http import KubernetesError
from gpu_platform_agent.user_training_config import UserTrainingConfig
from gpu_platform_agent.user_training_jobs import UserTrainingJobs
from gpu_platform_agent.user_training_route import build_route
from gpu_platform_contracts.planning import DraftError
from gpu_platform_contracts.training_references import UserTrainingReferences
from gpu_platform_contracts.training_routes import TrainingAgentRoute
from gpu_platform_contracts.workloads import WorkloadSpec
from test_user_training_jobs import ROOT, TrainingApi, activations, command, open_journal, state
from test_user_training_jobs import training as training
from test_workload_compiler import ref

MARKER = "c2VjcmV0LXZhbHVlLW11c3Qtbm90LWJlLXBlcnNpc3RlZA=="


def mapping(spec, layout="private"):
    storage = []
    for index, mount in enumerate(spec["storage_refs"]):
        shared = mount["read_only"] or layout == "shared"
        claim, volume = ref(f"claim-{index}"), ref(f"volume-{index}")
        for rank in (0, 1):
            storage.append(
                {
                    "storage_id": mount["storage_id"],
                    "rank": rank,
                    "claim": copy.deepcopy(claim) if shared else ref(f"claim-{index}-{rank}"),
                    "volume": copy.deepcopy(volume) if shared else ref(f"volume-{index}-{rank}"),
                    "access_mode": "ReadOnlyMany"
                    if mount["read_only"]
                    else "ReadWriteMany"
                    if shared
                    else "ReadWriteOnce",
                    "writable": not mount["read_only"],
                }
            )
    return {
        "storage": storage,
        "secrets": [
            {
                "secret_id": spec["secret_refs"][0]["secret_id"],
                "object": ref("dataset-token"),
                "resource_version": "42",
                "keys": ["token"],
            }
        ],
    }


def inject_references(api, cfg):
    objects = {}
    prefix = "/api/v1/namespaces/" + cfg["namespace"]
    for r in cfg["references"]["storage"]:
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
    for r in cfg["references"]["secrets"]:
        objects[prefix + "/secrets/" + r["object"]["name"]] = {
            "metadata": {
                **r["object"],
                "namespace": cfg["namespace"],
                "resourceVersion": r["resource_version"],
            },
            "immutable": True,
            "data": {"token": MARKER},
        }
    objects = copy.deepcopy(objects)
    original = api.request

    def request(method, path, body=None, **kwargs):
        if path in objects:
            assert method == "GET", "reference objects must never be mutated"
            api.calls.append((method, path, None))
            if objects[path] is None:
                raise KubernetesError(404)
            return copy.deepcopy(objects[path])
        return original(method, path, body, **kwargs)

    api.request = request
    return objects


def with_references(training, layout="private"):
    bundle, spec, policy = training
    spec = copy.deepcopy(spec)
    sample = json.loads((ROOT / "examples/user-workloads/training.json").read_text())
    spec.update(storage_refs=sample["storage_refs"], secret_refs=sample["secret_refs"])
    directory, identity, cfg, now, _, _ = bundle
    cfg = UserTrainingConfig({**cfg.values, "references": mapping(spec, layout)})
    api = TrainingApi(cfg, now[0])
    objects = inject_references(api, cfg)
    return ((directory, identity, cfg, now, api, UserTrainingJobs(api, cfg)), spec, policy), objects


@pytest.fixture
def references(training):
    return with_references(training)


@pytest.mark.parametrize(
    "fault",
    [
        "missing-rank",
        "rank2",
        "duplicate",
        "claim-name",
        "claim-uid",
        "volume-name",
        "volume-uid",
        "mixed-mode",
        "shared-rwo",
        "shared-rwop",
        "read-only-write",
        "secret-name",
        "secret-uid",
        "secret-key",
    ],
)
def test_operator_mapping_rejects_ambiguous_or_unsafe_references(references, fault):
    fixture, _ = references
    value = copy.deepcopy(fixture[0][2]["references"])
    a, b = value["storage"][:2]
    if fault == "missing-rank":
        value["storage"].pop()
    elif fault == "rank2":
        b["rank"] = 2
    elif fault == "duplicate":
        value["storage"].append(copy.deepcopy(a))
    elif fault == "claim-name":
        b["claim"]["name"] = "other-claim"
    elif fault == "claim-uid":
        b["claim"]["uid"] = str(uuid4())
    elif fault == "volume-name":
        b["volume"]["name"] = "other-volume"
    elif fault == "volume-uid":
        b["volume"]["uid"] = str(uuid4())
    elif fault == "mixed-mode":
        b["access_mode"] = "ReadWriteMany"
    elif fault in {"shared-rwo", "shared-rwop"}:
        for r in (a, b):
            r["access_mode"] = "ReadWriteOnce" if fault == "shared-rwo" else "ReadWriteOncePod"
    elif fault == "read-only-write":
        a["writable"] = True
    elif fault == "secret-key":
        value["secrets"][0]["keys"] = ["invalid key"]
    else:
        second = copy.deepcopy(value["secrets"][0])
        second["secret_id"] = str(uuid4())
        second["object"]["uid" if fault == "secret-name" else "name"] = (
            str(uuid4()) if fault == "secret-name" else "other-secret"
        )
        value["secrets"].append(second)
    with pytest.raises(ValueError):
        UserTrainingReferences.model_validate(value)
    with pytest.raises(ProtocolError):
        UserTrainingConfig({**fixture[0][2].values, "references": value})


@pytest.mark.parametrize("layout", ["private", "shared", "private-rwop"])
def test_compiles_approved_rank_mounts_and_secret_without_persisting_values(training, layout):
    fixture, objects = with_references(training, "private" if layout == "private-rwop" else layout)
    bundle, spec, _ = fixture
    if layout == "private-rwop":
        values = copy.deepcopy(bundle[2].values)
        for r in values["references"]["storage"]:
            if r["writable"]:
                r["access_mode"] = "ReadWriteOncePod"
        cfg = UserTrainingConfig(values)
        api = TrainingApi(cfg, bundle[3][0])
        objects = inject_references(api, cfg)
        bundle = (*bundle[:2], cfg, bundle[3], api, UserTrainingJobs(api, cfg))
        fixture = (bundle, spec, fixture[2])
    directory, _, cfg, now, api, _ = bundle
    before = copy.deepcopy(objects)
    attempt = uuid4()
    with open_journal(fixture, inventory=True) as journal:
        assert not journal.inventory()["issues"]
        result = journal.apply(command(fixture, attempt))["result"]
        assert len(result["allocations"]) == 2
        for rank, part in enumerate(api.apis):
            pod = part.pods[0]["spec"]
            container = pod["containers"][0]
            assert pod["volumes"][1]["persistentVolumeClaim"] == {
                "claimName": "claim-0",
                "readOnly": True,
            }
            assert pod["volumes"][2]["persistentVolumeClaim"]["claimName"] == (
                "claim-1" if layout == "shared" else f"claim-1-{rank}"
            )
            assert (
                next(e for e in container["env"] if e["name"] == "DATASET_TOKEN")["valueFrom"][
                    "secretKeyRef"
                ]["name"]
                == "dataset-token"
            )
            part.finish()
        now[0] += 2000
        final = journal.reconcile(str(attempt))["result"]
        assert final["release_verified"]
        journal.cleanup(str(attempt))
        assert MARKER not in json.dumps(
            [dict(r) for r in journal.c.execute("SELECT state FROM executions")]
        )
        assert MARKER not in json.dumps(journal.pending())
    assert objects == before and not api.objects
    assert all(a.job is None for a in api.apis)
    assert all(
        sum(method == "GET" and path == p for method, path, _ in api.calls) >= 2 for p in objects
    )


@pytest.mark.parametrize("fault", ["storage-id", "write", "secret-id", "secret-key"])
def test_unapproved_reference_does_not_fit_route_or_local_mapping(references, fault):
    fixture, _ = references
    spec = copy.deepcopy(fixture[1])
    cfg = fixture[0][2]
    if fault == "storage-id":
        spec["storage_refs"][0]["storage_id"] = str(uuid4())
    elif fault == "write":
        spec["storage_refs"][0]["read_only"] = False
    elif fault == "secret-id":
        spec["secret_refs"][0]["secret_id"] = str(uuid4())
    else:
        spec["secret_refs"][0]["key"] = "other"
    s = WorkloadSpec.model_validate(spec)
    with pytest.raises(DraftError):
        UserTrainingReferences.model_validate(cfg["references"]).resolve(s)
    route = TrainingAgentRoute.model_validate(
        build_route(cfg.values, (datetime.now(UTC) + timedelta(hours=1)).isoformat())
    )
    assert not route.accepts(s, datetime.now(UTC))


@pytest.mark.parametrize("stage", ["before-create", "before-activation", "between-ranks"])
@pytest.mark.parametrize("fault", ["pvc-uid", "pv-uid", "secret-version", "missing-secret"])
def test_reference_conflict_stops_group_before_further_activation(references, stage, fault):
    fixture, objects = references
    api = fixture[0][4]
    attempt = uuid4()

    def mutate():
        if fault == "pvc-uid":
            next(o for p, o in objects.items() if "/persistentvolumeclaims/" in p)["metadata"][
                "uid"
            ] = str(uuid4())
        elif fault == "pv-uid":
            next(o for p, o in objects.items() if "/persistentvolumes/" in p)["metadata"]["uid"] = (
                str(uuid4())
            )
        elif fault == "secret-version":
            next(o for p, o in objects.items() if "/secrets/" in p)["metadata"][
                "resourceVersion"
            ] = "43"
        else:
            objects[next(p for p in objects if "/secrets/" in p)] = None

    if stage == "before-create":
        mutate()
    else:

        def after(method, path, body, result):
            if (
                stage == "before-activation"
                and method == "POST"
                and path.endswith("/jobs")
                and body["metadata"]["name"].endswith("1")
            ) or (
                stage == "between-ranks"
                and method == "PATCH"
                and any(o["path"] == "/spec/suspend" for o in body)
            ):
                mutate()

        api.after = after
    with open_journal(fixture) as journal:
        with pytest.raises((ProtocolError, KubernetesError)):
            journal.apply(command(fixture, attempt))
        assert len(activations(api)) == (1 if stage == "between-ranks" else 0)
        assert not state(journal)["release_verified"]
        api.after = None
        journal.apply(command(fixture, attempt, "Stop", 2))
        for a in api.apis:
            if a.pods:
                a.finish(False)
        fixture[0][3][0] += 2000
        final = journal.reconcile(str(attempt))["result"]
        assert final["release_verified"]
        journal.cleanup(str(attempt))


@pytest.mark.parametrize("fault", ["claim", "writable", "secret-version"])
def test_restart_cannot_change_registered_reference_identity(references, fault):
    from gpu_platform_agent.cpu_journal import CpuJournal

    fixture, _ = references
    bundle = fixture[0]
    with open_journal(fixture) as journal:
        journal.apply(command(fixture, uuid4()))
    values = copy.deepcopy(bundle[2].values)
    if fault == "claim":
        values["references"]["storage"][2]["claim"]["uid"] = str(uuid4())
    elif fault == "writable":
        values["references"]["storage"][2]["writable"] = False
    else:
        values["references"]["secrets"][0]["resource_version"] = "43"
    cfg = UserTrainingConfig(values)
    before = copy.deepcopy(bundle[4].calls)
    with pytest.raises(ProtocolError, match="configuration changed"):
        CpuJournal(bundle[0], UserTrainingJobs(bundle[4], cfg), clock=lambda: bundle[3][0])
    assert bundle[4].calls == before


@pytest.mark.parametrize("fault", ["read-only", "claim", "secret", "extra-volume"])
def test_rank_manifest_tampering_keeps_group_release_unknown(references, fault):
    fixture, _ = references
    api = fixture[0][4]
    attempt = uuid4()
    with open_journal(fixture) as journal:
        journal.apply(command(fixture, attempt))
        pod = api.apis[1].pods[0]["spec"]
        if fault == "read-only":
            pod["volumes"][1]["persistentVolumeClaim"]["readOnly"] = False
        elif fault == "claim":
            pod["volumes"][1]["persistentVolumeClaim"]["claimName"] = "other"
        elif fault == "secret":
            next(e for e in pod["containers"][0]["env"] if e["name"] == "DATASET_TOKEN")[
                "valueFrom"
            ]["secretKeyRef"]["name"] = "other"
        else:
            pod["volumes"].append({"name": "foreign", "hostPath": {"path": "/"}})
        with pytest.raises(ProtocolError):
            journal.reconcile(str(attempt))
        assert state(journal)["group_failed"] and not state(journal)["release_verified"]
        assert state(journal)["ranks"][0]["desired"] == "Cancel"


def test_operator_route_cli_exports_logical_grants_not_physical_names_or_values(
    references, tmp_path, capsys
):
    from gpu_platform_agent.journal import digest
    from gpu_platform_agent.user_training_route import main

    fixture, _ = references
    cfg = fixture[0][2]
    source, dest = tmp_path / "config.json", tmp_path / "route.json"
    source.write_text(json.dumps(cfg.values))
    main(["--config", str(source), "--valid-until", "2030-01-01T00:00:00Z", "--output", str(dest)])
    assert json.loads(capsys.readouterr().out)["registered"] is False
    route = json.loads(dest.read_text())
    assert route["configuration_sha256"] == digest(cfg.values)
    assert route["storage_grants"] == [
        {"storage_id": r["storage_id"], "writable": not r["read_only"]}
        for r in fixture[1]["storage_refs"]
    ]
    assert route["secret_grants"][0]["keys"] == ["token"]
    assert all(
        value not in dest.read_text() for value in ["dataset-token", "claim-0", "volume-0", MARKER]
    )
    assert dest.stat().st_mode & 0o777 == 0o600


def test_one_rank_read_only_permission_limits_whole_group_write_capability(references):
    fixture, _ = references
    values = copy.deepcopy(fixture[0][2].values)
    values["references"]["storage"][2]["writable"] = False
    cfg = UserTrainingConfig(values)
    route = TrainingAgentRoute.model_validate(build_route(cfg.values, "2030-01-01T00:00:00Z"))
    assert not route.accepts(WorkloadSpec.model_validate(fixture[1]), datetime.now(UTC))
    with pytest.raises(DraftError):
        UserTrainingReferences.model_validate(cfg["references"]).resolve(
            WorkloadSpec.model_validate(fixture[1])
        )


@pytest.mark.parametrize("field", ["storage_grants", "secret_grants"])
def test_duplicate_route_reference_authority_is_rejected(references, field):
    fixture, _ = references
    route = build_route(fixture[0][2].values, "2030-01-01T00:00:00Z")
    route[field].append(copy.deepcopy(route[field][0]))
    with pytest.raises(ValueError):
        TrainingAgentRoute.model_validate(route)


def test_documented_reference_example_resolves_both_ranks():
    values = json.loads((ROOT / "examples/user-workloads/training-references.json").read_text())
    spec = WorkloadSpec.model_validate_json(
        (ROOT / "examples/user-workloads/training.json").read_text()
    )
    mapping = UserTrainingReferences.model_validate(values)
    resolved = mapping.resolve(spec)
    assert len(resolved["storage"]) == 4 and len(resolved["secrets"]) == 1
    assert {(r["rank"], r["storage_id"]) for r in resolved["storage"]} == {
        (rank, str(r.storage_id)) for rank in (0, 1) for r in spec.storage_refs
    }
