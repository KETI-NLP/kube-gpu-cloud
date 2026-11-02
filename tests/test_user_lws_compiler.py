"""User LWS compiler contracts. No Kubernetes, model downloads or GPU execution."""

import copy
import hashlib
from datetime import datetime, timedelta
from uuid import uuid4

import pytest
from gpu_platform.adapters.user_lws import DIGEST, compile_user_group
from gpu_platform_contracts.planning import DraftError, canonical, plan_workload
from gpu_platform_contracts.user_serving import ServingOptions, UserServingDraft, serving_plan
from pydantic import ValidationError
from test_workload_compiler import NOW, fixture, policy_digest


def example():
    s, p, b = fixture(training=True)
    s.update(kind="serving", adapter="lws-v1")
    s["resources"]["processes_per_node"] = 1
    b["revision_sha256"] = plan_workload(s, p, now=NOW)["revision_sha256"]
    b["namespace"]["name"] = "gp-serving-unit"
    d = {
        "name": "independent engine",
        "spec": s,
        "options": {"worker_argv": ["custom-worker", "literal $(TOKEN)", ""]},
    }
    group = {
        "id": uuid4(),
        "attempt_id": b["attempt_id"],
        "deadline": datetime.fromisoformat(b["deadline"]),
        "binding": {
            "cluster_uid": b["cluster_uid"],
            "namespace": b["namespace"]["name"],
            "namespace_uid": b["namespace"]["uid"],
            "queue": b["queue"]["name"],
            "queue_uid": b["queue"]["uid"],
            "scope_id": b["scope_id"],
            "ranks": [
                {"node_name": n["name"], "node_uid": n["uid"], "architecture": n["architecture"]}
                for n in b["nodes"]
            ],
        },
    }
    return group, d, p, b


def compile_example(values=None):
    return compile_user_group(*(values or example()), now=NOW)


def test_captured_cold_grant_window_compiles_but_bare_legacy_input_cannot_borrow_it():
    group, draft, policy, binding = example()
    group["start_before"] = NOW + timedelta(seconds=300)
    group["deadline"] = group["start_before"] + timedelta(
        seconds=draft["spec"]["max_allocated_seconds"]
    )
    binding["deadline"] = group["deadline"].isoformat()
    result = compile_example((group, draft, policy, binding))
    assert result["kind"] == "LeaderWorkerSet"
    del group["start_before"]
    with pytest.raises(DraftError, match="DeadlineExpiredOrUnbounded"):
        compile_example((group, draft, policy, binding))


@pytest.mark.parametrize(
    "fault",
    [
        "missing-timezone",
        "expired",
        "too-long-start",
        "too-long-runtime",
        "too-long-total",
        "malformed",
    ],
)
def test_captured_cold_grant_keeps_all_clock_bounds(fault):
    group, draft, policy, binding = example()
    group["start_before"] = NOW + timedelta(seconds=300)
    group["deadline"] = group["start_before"] + timedelta(
        seconds=draft["spec"]["max_allocated_seconds"]
    )
    if fault == "missing-timezone":
        group["start_before"] = group["start_before"].replace(tzinfo=None)
    elif fault == "expired":
        group["start_before"] = NOW
    elif fault == "too-long-start":
        group["start_before"] = NOW + timedelta(seconds=601)
    elif fault == "too-long-runtime":
        group["deadline"] += timedelta(seconds=1)
    elif fault == "too-long-total":
        group["start_before"] += timedelta(seconds=1)
        group["deadline"] += timedelta(seconds=1)
    else:
        group["start_before"] = "not-a-clock"
    binding["deadline"] = group["deadline"].isoformat()
    with pytest.raises(DraftError, match="DeadlineExpiredOrUnbounded"):
        compile_example((group, draft, policy, binding))


def templates(body):
    t = body["spec"]["leaderWorkerTemplate"]
    return [t["leaderTemplate"]["spec"], t["workerTemplate"]["spec"]]


def test_mixed_architecture_security_literals_and_resource_shape():
    values = example()
    group, d, p, b = values
    b["nodes"][1]["architecture"] = group["binding"]["ranks"][1]["architecture"] = "arm64"
    d["spec"]["argv"] = ["custom-engine", "--model", "my/novel-model", "$(TOKEN)", ""]
    b["revision_sha256"] = plan_workload(d["spec"], p, now=NOW)["revision_sha256"]
    before = copy.deepcopy(values)
    body = compile_example(values)
    assert values == before and body == compile_example(values)
    assert body["spec"]["startupPolicy"] == "LeaderCreated"
    assert body["spec"]["leaderWorkerTemplate"]["size"] == 2
    pods = templates(body)
    for i, pod in enumerate(pods):
        assert pod["schedulerName"] == "volcano"
        assert pod["restartPolicy"] == "Always" and "activeDeadlineSeconds" not in pod
        assert not pod["automountServiceAccountToken"] and not pod["hostNetwork"]
        assert pod["securityContext"]["runAsNonRoot"]
        c = pod["containers"][0]
        assert c["image"] == d["spec"]["images"][i]["reference"]
        assert c["resources"]["requests"] == c["resources"]["limits"]
        assert c["resources"]["requests"]["nvidia.com/gpu"] == "2"
        assert c["securityContext"]["readOnlyRootFilesystem"]
        assert c["securityContext"]["capabilities"]["drop"] == ["ALL"]
        assert c["args"][0] == str(group["deadline"].timestamp())
        assert c["args"][-1] == ""
        assert "$$(TOKEN)" in " ".join(c["args"])
        assert not any(e["name"].startswith("LWS_") for e in c["env"])
        assert len(pod["volumes"]) == 1 + len(d["spec"]["storage_refs"])
    assert "readinessProbe" in pods[0]["containers"][0]
    assert "readinessProbe" not in pods[1]["containers"][0]
    digest = body["metadata"]["annotations"].pop(DIGEST)
    assert digest == hashlib.sha256(canonical(body)).hexdigest()


@pytest.mark.parametrize(
    "change,code",
    [
        ("revision", "RevisionBindingMismatch"),
        ("policy", "PolicyBindingMismatch"),
        ("attempt", "AttemptBindingMismatch"),
        ("deadline", "DeadlineBindingMismatch"),
        ("cluster", "ServingScopeBindingMismatch"),
        ("queue", "ServingScopeBindingMismatch"),
        ("namespace", "ServingScopeBindingMismatch"),
        ("node", "NodeBindingMismatch"),
        ("gpu", "GPUClassBindingMismatch"),
        ("network", "NetworkBindingMismatch"),
        ("storage", "StorageBindingMismatch"),
        ("secret", "SecretBindingMismatch"),
        ("expired", "BindingExpiredOrFuture"),
        ("report", "ReportCheckpointBindingUnavailable"),
        ("rwo", "StorageMultiNodeConflict"),
        ("claim", "ConflictingClaimBinding"),
    ],
)
def test_rejects_binding_drift_and_unsafe_storage(change, code):
    group, d, p, b = example()
    if change == "revision":
        b["revision_sha256"] = "0" * 64
    elif change == "policy":
        b["policy_sha256"] = "0" * 64
    elif change == "attempt":
        b["attempt_id"] = str(uuid4())
    elif change == "deadline":
        group["deadline"] += timedelta(seconds=1)
    elif change == "cluster":
        b["cluster_uid"] = str(uuid4())
    elif change == "queue":
        b["queue"]["uid"] = str(uuid4())
    elif change == "namespace":
        b["namespace"]["uid"] = str(uuid4())
    elif change == "node":
        b["nodes"][0]["uid"] = str(uuid4())
    elif change == "gpu":
        b["gpu_class"] = "other"
    elif change == "network":
        b["network"]["profile"] = "other"
    elif change == "storage":
        b["storage"] = []
    elif change == "secret":
        b["secrets"] = []
    elif change == "expired":
        b["issued_at"] = (NOW - timedelta(seconds=5)).isoformat()
        b["expires_at"] = NOW.isoformat()
    elif change == "report":
        b["report_profile"] = "user-training-report-v1"
    elif change == "rwo":
        for r in b["storage"]:
            r["access_mode"] = "ReadWriteOnce"
    elif change == "claim":
        b["storage"][-1]["volume"]["uid"] = str(uuid4())
    with pytest.raises(DraftError, match=code):
        compile_example((group, d, p, b))


@pytest.mark.parametrize("port", [True, "8080", 80, 0, 65536])
def test_strict_port(port):
    with pytest.raises(ValidationError):
        ServingOptions(port=port)


@pytest.mark.parametrize("argv", [[], [""], ["x" * 65537], ["x"] * 257])
def test_bounded_worker_argv(argv):
    with pytest.raises(ValidationError):
        ServingOptions(worker_argv=argv)


@pytest.mark.parametrize(
    "field,value",
    [
        ("nodes", 3),
        ("seconds", 59),
        ("seconds", 871),
        ("adapter", "torchrun-v1"),
        ("reporting", "sdk-v1"),
    ],
)
def test_unsupported_profile_is_explicit(field, value):
    _, d, _, _ = example()
    if field == "nodes":
        d["spec"]["resources"]["nodes"] = value
    elif field == "seconds":
        d["spec"]["max_allocated_seconds"] = value
    elif field == "reporting":
        d["spec"]["reporting"] = {"mode": value}
    else:
        d["spec"][field] = value
    with pytest.raises(ValidationError):
        UserServingDraft.model_validate(d)


def test_plan_contains_no_private_program_and_options_change_identity():
    _, d, p, _ = example()
    a = serving_plan(d, p, now=NOW)
    d["options"]["worker_argv"] = ["totally-different-engine"]
    z = serving_plan(d, p, now=NOW)
    assert a["revision_sha256"] == z["revision_sha256"]
    assert a["options_sha256"] != z["options_sha256"]
    assert b"custom-worker" not in canonical(a)
    assert not a["execution_enabled"] and a["endpoint"] is None
    assert a["resources"]["nodes_per_group"] == 2


def test_policy_defaults_canonical_and_environment_order_deterministic():
    group, d, p, b = example()
    d["spec"]["environment"].append({"name": "SECOND", "value": "z"})
    b["revision_sha256"] = plan_workload(d["spec"], p, now=NOW)["revision_sha256"]
    b["policy_sha256"] = policy_digest(p)
    a = compile_example((group, d, p, b))
    d["spec"]["environment"].reverse()
    assert a == compile_example((group, d, p, b))
