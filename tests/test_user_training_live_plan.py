"""Bounded live plan, actual compiler and numerical acceptance guards; no cluster mutations."""

import base64
import json
import sys
import zlib
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from gpu_platform_contracts.workloads import WorkloadSpec  # noqa: E402
from user_training_live_plan import MARKER, bodies, plan, program, results, workload  # noqa: E402


def test_plan_is_reproducible_and_cpu_only():
    p = plan("8121a012ab")
    assert p == plan("8121a012ab")
    assert p["sha256"] != plan("8121b012ab")["sha256"]
    assert len(p["body"]["bootstrap"]) == 14
    assert p["body"]["bounds"]["gpu"] == p["body"]["bounds"]["pvc"] == 0
    for obj in bodies("8121a012ab"):
        assert obj["kind"] not in (
            "PersistentVolume",
            "PersistentVolumeClaim",
            "Secret",
            "NetworkPolicy",
        )
        if obj["kind"] == "Queue":
            assert obj["spec"]["capability"]["nvidia.com/gpu"] == "0"
        if obj["kind"] == "ResourceQuota":
            assert obj["spec"]["hard"]["requests.nvidia.com/gpu"] == "0"
        if obj["kind"] in ("Role", "ClusterRole"):
            assert all("*" not in rule["verbs"] for rule in obj["rules"])
            assert all("secrets" not in rule.get("resources", []) for rule in obj["rules"])
    assert any(
        rule["resources"] == ["networkpolicies"]
        for obj in bodies("8121a012ab")
        if obj["kind"] == "Role"
        for rule in obj["rules"]
    )


@pytest.mark.parametrize("tag", ["../../escape", "8121A012ab", "short"])
def test_plan_rejects_unsafe_scope_name(tag):
    with pytest.raises(ValueError):
        plan(tag)


def test_exact_sdk_sources_and_program_are_packed_without_installation():
    args = program()
    data = json.loads(zlib.decompress(base64.b64decode("".join(args[2:]))))
    root = Path(__file__).resolve().parents[1]
    for name, source in data["modules"].items():
        assert (
            source == (root / f"packages/training-sdk/src/gpu_platform_sdk/{name}.py").read_text()
        )
        compile(source, name, "exec")
    compile(data["program"], "user-program", "exec")
    assert data["program"] == (root / "examples/user-workloads/cpu_training_probe.py").read_text()
    assert all(len(arg) <= 8192 for arg in args)
    assert args[0] == "-c"
    for target in (2, 3):
        spec = WorkloadSpec.model_validate(workload(target))
        assert spec.resources.gpu_per_node == 0 and spec.resources.nodes == 2
        assert spec.reporting.mode == "sdk-v1" and spec.checkpoint.mode == "none"
        assert not spec.storage_refs and not spec.secret_refs


def logs(target=2):
    return [
        MARKER
        + json.dumps(
            {
                "rank": rank,
                "world_size": 2,
                "target": target,
                "weight": 1.75,
                "expected": 1.75,
                "steps": 3,
                "device": "cpu",
                "backend": "gloo",
            }
        )
        for rank in (0, 1)
    ]


def test_all_rank_numerical_results():
    assert [r["weight"] for r in results(logs(), 2)] == [1.75, 1.75]


@pytest.mark.parametrize(
    "fault", ["missing", "duplicate", "rank", "value", "nan", "backend", "device", "target"]
)
def test_missing_or_wrong_collective_result_fails(fault):
    data = logs()
    if fault == "missing":
        data.pop()
    elif fault == "duplicate":
        data[0] += "\n" + data[0]
    else:
        row = json.loads(data[1][len(MARKER) :])
        field, value = {
            "rank": ("rank", 0),
            "value": ("weight", 1.5),
            "nan": ("weight", float("nan")),
            "backend": ("backend", "nccl"),
            "device": ("device", "cuda"),
            "target": ("target", 3),
        }[fault]
        row[field] = value
        data[1] = MARKER + json.dumps(row)
    with pytest.raises(ValueError):
        results(data, 2)


def test_training_scope_config_is_uid_bound_and_disables_pulls(tmp_path):
    from datetime import UTC, datetime, timedelta

    from gpu_platform_agent.user_training_route import build_route
    from validate_user_training_live import UserTrainingScope

    obj = object.__new__(UserTrainingScope)
    obj.tag = "8121a012ab"
    obj.here = tmp_path
    obj.namespace = "gpu-platform-dev-p-voltrain-" + obj.tag
    obj.queue = "gp-voltrain-" + obj.tag
    obj.ns_uid = "11111111-1111-4111-8111-111111111116"
    obj.dns = "10.43.0.10"
    obj.dns_addresses = [obj.dns]
    from uuid import uuid4

    obj.record = {
        "preflight": {"cluster_uid": str(uuid4())},
        "created": [
            {"kind": k, "name": n, "uid": str(uuid4())}
            for k, n in [
                ("Queue", obj.queue),
                ("ServiceAccount", "agent-execution"),
                ("ServiceAccount", "workload"),
            ]
        ],
    }
    cfg = obj.execution()
    route = build_route(cfg, (datetime.now(UTC) + timedelta(minutes=10)).isoformat())
    assert route["max_gpu_per_node"] == 0 and cfg["image_pull_policy"] == "Never"
    assert route["report_profile"] == "user-training-report-v1"
    from gpu_platform_contracts.training_routes import TrainingAgentRoute

    assert TrainingAgentRoute.model_validate(route).accepts(workload(2), datetime.now(UTC))


def test_live_pool_policy_and_workload_exist_in_new_database(h):
    from test_user_submissions import create, publish
    from user_training_live_plan import POOL, ROOT

    policy = json.loads((ROOT / "examples/user-workloads/policy.json").read_text())
    policy.update(
        project_id=h.project,
        pool_id=POOL,
        allowed_registries=["nvcr.io"],
        storage_grants=[],
        secret_grants=[],
    )
    reply = publish(h, {"policy": policy, "enabled": True, "reason": "CPU acceptance plan"})
    assert reply.status_code == 200, reply.text
    reply = create(h, workload(2))
    assert reply.status_code == 201, reply.text
    assert not reply.json()["execution_enabled"]


def test_live_program_compiles_into_two_cpu_only_torchrun_jobs():
    from gpu_platform_agent.user_workloads import compile_workload
    from test_workload_compiler import NOW, fixture, refreshed
    from user_training_live_plan import POOL

    _, policy, binding = fixture(training=True, nodes=2)
    spec = workload(2)
    policy.update(pool_id=POOL, allowed_registries=["nvcr.io"], storage_grants=[], secret_grants=[])
    binding.update(
        storage=[],
        secrets=[],
        gpu_class=None,
        gpu_resource=None,
        report_profile="user-training-report-v1",
    )
    binding["nodes"][1]["architecture"] = "arm64"
    binding["deadline"] = binding["expires_at"]
    compiled = compile_workload(*refreshed(spec, policy, binding), now=NOW).body
    jobs = [obj for obj in compiled["objects"] if obj["kind"] == "Job"]
    assert len(jobs) == 2
    for job in jobs:
        pod = job["spec"]["template"]["spec"]
        container = pod["containers"][0]
        assert container["command"] == ["torchrun"]
        marker = container["args"].index("--")
        assert container["args"][marker + 1 :] == spec["argv"]
        assert "nvidia.com/gpu" not in container["resources"]["requests"]
        assert not pod["automountServiceAccountToken"] and not pod["hostNetwork"]
        assert not any("persistentVolumeClaim" in v or "hostPath" in v for v in pod["volumes"])


@pytest.mark.parametrize(
    "fault", [None, "owner", "namespace", "missing", "not-ready", "port", "invalid-ip"]
)
def test_dns_service_and_ready_endpoints_are_bound(fault):
    from user_training_live_plan import dns_addresses

    service = {
        "metadata": {"name": "dns", "namespace": "kube-system", "uid": "service-uid"},
        "spec": {
            "clusterIP": "10.43.0.10",
            "ports": [{"port": 53, "protocol": p} for p in ("TCP", "UDP")],
        },
    }
    slices = [
        {
            "metadata": {
                "namespace": "kube-system",
                "labels": {"kubernetes.io/service-name": "dns"},
                "ownerReferences": [{"kind": "Service", "uid": "service-uid"}],
            },
            "addressType": "IPv4",
            "ports": [{"port": 53, "protocol": p} for p in ("TCP", "UDP")],
            "endpoints": [{"conditions": {"ready": True}, "addresses": ["10.42.0.10"]}],
        }
    ]
    if fault == "owner":
        slices[0]["metadata"]["ownerReferences"][0]["uid"] = "other"
    elif fault == "namespace":
        slices[0]["metadata"]["namespace"] = "other"
    elif fault == "missing":
        slices = []
    elif fault == "not-ready":
        slices[0]["endpoints"][0]["conditions"]["ready"] = False
    elif fault == "port":
        slices[0]["ports"] = []
    elif fault == "invalid-ip":
        slices[0]["endpoints"][0]["addresses"] = ["example.com"]
    if fault:
        with pytest.raises(ValueError):
            dns_addresses(service, slices)
    else:
        assert dns_addresses(service, slices) == ["10.42.0.10", "10.43.0.10"]
