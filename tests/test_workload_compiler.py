"""Offline compiler/security tests; these do not attest Kubernetes/GPU execution."""

import copy
import json
import os
import re
import subprocess
import sys
from datetime import UTC, datetime, timedelta
from pathlib import Path
from uuid import NAMESPACE_URL, uuid5

import pytest
from gpu_platform_agent.user_workloads import (
    GROUP,
    LABEL,
    QUEUE,
    SCOPE,
    CompiledWorkload,
    compile_workload,
    policy_digest,
    validate_compiled,
)
from gpu_platform_agent.workload_compile import main, read_json
from gpu_platform_agent.workload_dependencies import check_dependencies
from gpu_platform_contracts.planning import DraftError, canonical, plan_workload
from gpu_platform_contracts.workload_bindings import WorkloadBinding
from pydantic import ValidationError

ROOT = Path(__file__).resolve().parents[1]
NOW = datetime(2026, 9, 20, tzinfo=UTC)
SECRET_ID = "55555555-5555-4555-8555-555555555555"


def ref(name):
    return {"name": name, "uid": str(uuid5(NAMESPACE_URL, name))}


def fixture(training=False, now=NOW, nodes=None):
    base = ROOT / "examples/user-workloads"
    s = json.loads((base / ("training.json" if training else "batch.json")).read_text())
    p = json.loads((base / "policy.json").read_text())
    s["reporting"] = {"mode": "none"}
    s["environment"] = [{"name": "PUBLIC", "value": "literal $(TOKEN) $$ ${HOME}"}]
    s["secret_refs"] = [{"environment_name": "TOKEN", "secret_id": SECRET_ID, "key": "token"}]
    if nodes:
        s["resources"]["nodes"] = nodes
    b = {
        "contract": "user-workload-binding-v1",
        "revision_sha256": plan_workload(s, p, now=now)["revision_sha256"],
        "policy_sha256": policy_digest(p),
        "attempt_id": ref("attempt")["uid"],
        "cluster_uid": ref("cluster")["uid"],
        "namespace": ref("user-jobs"),
        "scope_id": ref("scope")["uid"],
        "service_account": ref("user-runner"),
        "nodes": [
            {**ref(f"node-{i}"), "rank": i, "architecture": "amd64"}
            for i in range(s["resources"]["nodes"])
        ],
        "queue": ref("user-training") if training else None,
        "storage": [],
        "secrets": [
            {"secret_id": SECRET_ID, "object": ref("model-token"), "resource_version": "42"}
        ],
        "network": {
            "profile": s["network_profile"],
            "contract": "attempt-peers-dns-v1",
            "dns_addresses": ["10.43.0.10", "fd00::53"],
        },
        "gpu_class": s["resources"].get("gpu_class"),
        "gpu_resource": "nvidia.com/gpu" if training else None,
        "issued_at": now.isoformat(),
        "expires_at": (now + timedelta(seconds=60)).isoformat(),
        "deadline": (now + timedelta(seconds=600)).isoformat(),
    }
    for n in b["nodes"]:
        for i, r in enumerate(s["storage_refs"]):
            b["storage"].append(
                {
                    "rank": n["rank"],
                    "storage_id": r["storage_id"],
                    "claim": ref(f"claim-{i}"),
                    "volume": ref(f"volume-{i}"),
                    "access_mode": "ReadOnlyMany" if r["read_only"] else "ReadWriteMany",
                }
            )
    return s, p, b


def refreshed(s, p, b):
    b["revision_sha256"] = plan_workload(s, p, now=NOW)["revision_sha256"]
    b["policy_sha256"] = policy_digest(p)
    return s, p, b


def compile_fixture(training=False, nodes=None):
    return compile_workload(*fixture(training, nodes=nodes), now=NOW)


def jobs(plan):
    return [o for o in plan.body["objects"] if o["kind"] == "Job"]


def snapshots(s, b):
    result = []

    def add(kind, identity, namespace="", **body):
        item = {"apiVersion": "v1", "kind": kind, "metadata": dict(identity), **body}
        if namespace:
            item["metadata"]["namespace"] = namespace
        result.append(item)
        return item

    add("Namespace", {"name": "kube-system", "uid": b["cluster_uid"]})
    ns = add("Namespace", b["namespace"], status={"phase": "Active"})
    ns["metadata"]["annotations"] = {SCOPE: b["scope_id"]}
    namespace = b["namespace"]["name"]
    add("ServiceAccount", b["service_account"], namespace, automountServiceAccountToken=False)
    for node in b["nodes"]:
        add(
            "Node",
            {
                **ref(node["name"]),
                "labels": {"kubernetes.io/arch": node["architecture"], "kubernetes.io/os": "linux"},
            },
            spec={},
            status={
                "conditions": [
                    {"type": c, "status": "True" if c == "Ready" else "False"}
                    for c in ("Ready", "DiskPressure", "MemoryPressure", "PIDPressure")
                ]
            },
        )
    if b["queue"]:
        add("Queue", b["queue"], status={"state": "Open"})["apiVersion"] = (
            "scheduling.volcano.sh/v1beta1"
        )
    seen = set()
    for st in b["storage"]:
        if st["claim"]["name"] in seen:
            continue
        seen.add(st["claim"]["name"])
        add(
            "PersistentVolumeClaim",
            st["claim"],
            namespace,
            status={"phase": "Bound"},
            spec={"volumeName": st["volume"]["name"], "accessModes": [st["access_mode"]]},
        )
        add(
            "PersistentVolume",
            st["volume"],
            status={"phase": "Bound"},
            spec={
                "claimRef": {**st["claim"], "namespace": namespace},
                "accessModes": [st["access_mode"]],
            },
        )
    for secret in b["secrets"]:
        add(
            "Secret",
            {**secret["object"], "resourceVersion": secret["resource_version"]},
            namespace,
            immutable=True,
            data={"token": "c2VjcmV0LW1hdGVyaWFs"},
        )
    return result


@pytest.mark.parametrize("nodes", [1, 2, 4])
def test_torchrun_rank_gang_and_resource_accounting(nodes):
    plan = compile_fixture(True, nodes)
    group = next(o for o in plan.body["objects"] if o["kind"] == "PodGroup")
    assert group["spec"] == {
        "minMember": nodes,
        "queue": "user-training",
        "minResources": {
            "cpu": str(nodes * 8000) + "m",
            "memory": str(nodes * 17179869184),
            "nvidia.com/gpu": str(nodes * 2),
        },
    }
    for rank, job in enumerate(jobs(plan)):
        pod = job["spec"]["template"]
        assert pod["metadata"]["annotations"][GROUP] == group["metadata"]["name"]
        assert pod["metadata"]["annotations"][QUEUE] == "user-training"
        assert pod["spec"]["schedulerName"] == "volcano" and "nodeName" not in pod["spec"]
        container = pod["spec"]["containers"][0]
        argv = container["command"] + container["args"]
        assert argv[0] == "torchrun"
        assert argv[argv.index("--node-rank") + 1] == str(rank)
        assert argv[argv.index("--nnodes") + 1] == str(nodes)
        assert argv[argv.index("--nproc-per-node") + 1] == "2"
        assert argv[argv.index("--") + 1 :] == fixture(True)[0]["argv"]
        assert container["resources"]["limits"]["nvidia.com/gpu"] == "2"
    service = next(o for o in plan.body["objects"] if o["kind"] == "Service")
    assert service["spec"]["type"] == "ClusterIP" and "clusterIP" not in service["spec"]
    assert service["spec"]["selector"]["gpu-platform.dev/node-rank"] == "0"
    assert service["spec"]["publishNotReadyAddresses"] is True


def test_cpu_training_and_mixed_architecture():
    s, p, b = fixture(True)
    s["resources"].update(gpu_per_node=0, gpu_class=None)
    s["images"][1]["reference"] = "ghcr.io/example/arm@sha256:" + "b" * 64
    b["nodes"][1]["architecture"] = "arm64"
    b.update(gpu_class=None, gpu_resource=None)
    plan = compile_workload(*refreshed(s, p, b), now=NOW)
    second = jobs(plan)[1]["spec"]["template"]["spec"]
    assert second["containers"][0]["image"] == s["images"][1]["reference"]
    assert "nvidia.com/gpu" not in second["containers"][0]["resources"]["limits"]
    assert second["nodeSelector"]["kubernetes.io/arch"] == "arm64"


def test_security_suspension_and_attempt_network():
    plan = compile_fixture()
    (job,) = jobs(plan)
    assert job["spec"]["suspend"] is True and job["spec"]["backoffLimit"] == 0
    assert job["spec"]["activeDeadlineSeconds"] == 600
    pod = job["spec"]["template"]["spec"]
    assert pod["automountServiceAccountToken"] is False
    assert pod["hostNetwork"] is pod["hostPID"] is pod["hostIPC"] is False
    assert pod["securityContext"]["runAsNonRoot"] is True
    (container,) = pod["containers"]
    assert container["securityContext"] == {
        "allowPrivilegeEscalation": False,
        "capabilities": {"drop": ["ALL"]},
        "privileged": False,
        "readOnlyRootFilesystem": True,
    }
    assert container["resources"]["requests"] == container["resources"]["limits"]
    assert "nvidia.com/gpu" not in container["resources"]["limits"]
    net = plan.body["objects"][0]["spec"]
    assert net["ingress"][0]["from"] == [{"podSelector": net["podSelector"]}]
    assert net["egress"][1]["to"] == [
        {"ipBlock": {"cidr": "10.43.0.10/32"}},
        {"ipBlock": {"cidr": "fd00::53/128"}},
    ]
    assert net["podSelector"]["matchLabels"][LABEL] == fixture()[2]["attempt_id"]
    assert all(not v.get("hostPath") for v in pod["volumes"])


def kubelet_expand(text, env):
    # Independent interpreter for the upstream expansion grammar (not compiler.literal).
    return re.sub(
        r"\$\$|\$\(([^)]*)\)", lambda m: "$" if m[0] == "$$" else env.get(m[1], m[0]), text
    )


def test_literal_argv_env_roundtrip_through_real_cpu_process(tmp_path):
    s, p, b = fixture()
    probe = "import json,os,sys;print(json.dumps([sys.argv[1:],os.environ['PUBLIC']]))"
    arbitrary = [
        "",
        "a b",
        "한글",
        "$(TOKEN)",
        "${HOME}",
        "$$",
        "$$$(TOKEN)",
        "`id`",
        "$(touch " + str(tmp_path / "marker") + ")",
    ]
    s["argv"] = [sys.executable, "-c", probe, *arbitrary]
    plan = compile_workload(*refreshed(s, p, b), now=NOW)
    container = jobs(plan)[0]["spec"]["template"]["spec"]["containers"][0]
    env = dict(os.environ, TOKEN="must-not-expand")
    env["PUBLIC"] = kubelet_expand(container["env"][0]["value"], env)
    argv = [kubelet_expand(x, env) for x in container["command"] + container["args"]]
    result = subprocess.run(argv, env=env, capture_output=True, text=True, check=True)
    assert json.loads(result.stdout) == [arbitrary, s["environment"][0]["value"]]
    assert not (tmp_path / "marker").exists()
    assert "must-not-expand" not in plan.raw.decode()


@pytest.mark.parametrize(
    "mutate,code",
    [
        (lambda b: b.update(revision_sha256="0" * 64), "RevisionPolicyMismatch"),
        (lambda b: b.update(policy_sha256="0" * 64), "RevisionPolicyMismatch"),
        (lambda b: b.update(queue=ref("queue")), "QueueBindingMismatch"),
        (lambda b: b["nodes"][0].update(architecture="arm64"), "NodeImageMismatch"),
        (lambda b: b.update(storage=[]), "StorageBindingMismatch"),
        (lambda b: b.update(secrets=[]), "SecretBindingMismatch"),
        (lambda b: b["network"].update(profile="different"), "NetworkBindingMismatch"),
        (
            lambda b: b.update(deadline=(NOW + timedelta(seconds=601)).isoformat()),
            "DeadlineExceedsLimit",
        ),
        (
            lambda b: b.update(issued_at=(NOW + timedelta(seconds=1)).isoformat()),
            "BindingExpiredOrFuture",
        ),
    ],
)
def test_binding_mismatch(mutate, code):
    s, p, b = fixture()
    mutate(b)
    with pytest.raises(DraftError, match=code):
        compile_workload(s, p, b, now=NOW)


@pytest.mark.parametrize(
    "mutate",
    [
        lambda b: b["nodes"][0].update(rank=True),
        lambda b: b["nodes"][0].update(rank=1),
        lambda b: b["nodes"].append(b["nodes"][0]),
        lambda b: b["storage"].append(b["storage"][0]),
        lambda b: b["secrets"].append(b["secrets"][0]),
        lambda b: b.update(run_as_user=0),
        lambda b: b.update(gpu_class="nvidia-full"),
        lambda b: b.update(gpu_class="nvidia-full", gpu_resource="kubernetes.io/gpu"),
        lambda b: b.update(issued_at="2026-09-20T00:00:00"),
        lambda b: b.update(expires_at=b["issued_at"]),
        lambda b: b["namespace"].update(name="kube-system"),
        lambda b: b["namespace"].update(name="default"),
        lambda b: b.update(privileged=True),
    ],
)
def test_strict_binding(mutate):
    b = fixture()[2]
    mutate(b)
    with pytest.raises(ValidationError):
        WorkloadBinding.model_validate(b)


@pytest.mark.parametrize(
    "mode,readonly,allowed",
    [
        ("ReadWriteOnce", False, False),
        ("ReadWriteOncePod", True, False),
        ("ReadOnlyMany", False, False),
        ("ReadOnlyMany", True, True),
        ("ReadWriteMany", False, True),
        ("ReadWriteMany", True, True),
    ],
)
def test_shared_claim_modes(mode, readonly, allowed):
    s, p, b = fixture(True)
    s["storage_refs"] = [s["storage_refs"][0]]
    s["storage_refs"][0].update(read_only=readonly, purpose="data")
    p["storage_grants"][0]["writable"] = True
    b["storage"] = [
        r for r in b["storage"] if r["storage_id"] == s["storage_refs"][0]["storage_id"]
    ]
    for r in b["storage"]:
        r["access_mode"] = mode
    refreshed(s, p, b)
    if allowed:
        compile_workload(s, p, b, now=NOW)
    else:
        with pytest.raises(DraftError, match="StorageAccessModeMismatch|StorageMultiNodeConflict"):
            compile_workload(s, p, b, now=NOW)


def test_per_node_rwo_and_conflicting_identity():
    s, p, b = fixture(True)
    for r in b["storage"]:
        r["claim"] = ref(r["claim"]["name"] + "-" + str(r["rank"]))
        r["volume"] = ref(r["volume"]["name"] + "-" + str(r["rank"]))
        r["access_mode"] = "ReadWriteOnce"
    compile_workload(s, p, b, now=NOW)
    b["storage"][2]["claim"]["name"] = b["storage"][0]["claim"]["name"]
    with pytest.raises(DraftError, match="ConflictingClaimBinding"):
        compile_workload(s, p, b, now=NOW)


def test_sdk_reporting_and_lws_are_explicitly_unavailable():
    s, p, b = fixture(True)
    s["reporting"]["mode"] = "sdk-v1"
    with pytest.raises(DraftError, match="ReportCheckpointBindingUnavailable"):
        compile_workload(*refreshed(s, p, b), now=NOW)
    s.update(adapter="lws-v1", kind="serving", reporting={"mode": "none"})
    s["resources"]["processes_per_node"] = 1
    with pytest.raises(DraftError, match="CompilerCapabilityUnavailable"):
        compile_workload(*refreshed(s, p, b), now=NOW)


def test_scratch_mount_reserved():
    s, p, b = fixture()
    s["storage_refs"][0]["mount_path"] = "/tmp/sub"
    with pytest.raises(DraftError, match="ScratchMountConflict"):
        compile_workload(*refreshed(s, p, b), now=NOW)


def test_plan_revalidation_no_mutation_and_remaining_deadline():
    s, p, b = fixture()
    before = copy.deepcopy((s, p, b))
    plan = compile_workload(s, p, b, now=NOW + timedelta(seconds=10))
    assert jobs(plan)[0]["spec"]["activeDeadlineSeconds"] == 590
    assert (s, p, b) == before
    validate_compiled(plan, s, p, b, now=NOW + timedelta(seconds=20))
    body = plan.body
    body["objects"][-1]["spec"]["suspend"] = False
    assert jobs(plan)[0]["spec"]["suspend"] is True
    with pytest.raises(DraftError, match="CompiledPlanMismatch"):
        validate_compiled(
            CompiledWorkload(canonical(body)), s, p, b, now=NOW + timedelta(seconds=20)
        )
    with pytest.raises(DraftError, match="CompiledPlanExpired"):
        validate_compiled(plan, s, p, b, now=NOW + timedelta(seconds=60))
    with pytest.raises(DraftError, match="BindingExpiredOrFuture"):
        compile_workload(s, p, b, now=NOW + timedelta(seconds=60))


def test_revision_normalization_and_summary_redaction():
    s, p, b = fixture(True)
    first = compile_workload(s, p, b, now=NOW)
    s["storage_refs"].reverse()
    assert compile_workload(s, p, b, now=NOW).raw == first.raw
    summary = json.dumps(first.summary())
    assert "TOKEN" not in summary and "model-token" not in summary
    assert "literal" not in summary and "argv" not in summary
    assert first.summary()["execution_enabled"] is first.summary()["dependencies_verified"] is False


@pytest.mark.parametrize(
    "kind,path,value,code",
    [
        ("Namespace", ("metadata", "uid"), "replaced", "DependencyIdentityMismatch"),
        ("Namespace", ("metadata", "deletionTimestamp"), "now", "DependencyIdentityMismatch"),
        ("ServiceAccount", ("automountServiceAccountToken",), True, "ServiceAccountBindingUnsafe"),
        (
            "ServiceAccount",
            ("imagePullSecrets",),
            [{"name": "ambient"}],
            "ServiceAccountBindingUnsafe",
        ),
        ("Node", ("metadata", "labels", "kubernetes.io/arch"), "arm64", "NodeArchitectureMismatch"),
        ("Node", ("spec", "unschedulable"), True, "NodeNotSchedulable"),
        ("Node", ("spec", "taints"), [{"key": "blocked"}], "NodeNotSchedulable"),
        ("Node", ("status", "conditions"), [], "NodeNotHealthy"),
        ("Queue", ("status", "state"), "Closed", "QueueNotOpen"),
        ("PersistentVolumeClaim", ("status", "phase"), "Pending", "StorageNotBound"),
        ("PersistentVolumeClaim", ("spec", "volumeName"), "elsewhere", "StorageVolumeMismatch"),
        (
            "PersistentVolume",
            ("spec", "claimRef", "uid"),
            "replaced",
            "StorageClaimIdentityMismatch",
        ),
        ("PersistentVolume", ("spec", "volumeMode"), "Block", "StorageModeMismatch"),
        ("Secret", ("immutable",), False, "SecretVersionMismatch"),
        ("Secret", ("metadata", "resourceVersion"), "43", "SecretVersionMismatch"),
        ("Secret", ("data",), {}, "SecretKeyMissing"),
    ],
)
def test_dependency_replacement_and_health_rejection(kind, path, value, code):
    s, _, b = fixture(True)
    objects = snapshots(s, b)
    item = next(o for o in objects if o["kind"] == kind)
    for part in path[:-1]:
        item = item[part]
    item[path[-1]] = value
    with pytest.raises(DraftError, match=code):
        check_dependencies(s, b, objects)


def test_dependency_missing_duplicate_scope_and_secret_not_echoed():
    s, _, b = fixture(True)
    objects = snapshots(s, b)
    result = check_dependencies(s, b, objects)
    assert result == {
        "state": "DependencySnapshotMatched",
        "objects_checked": len(objects),
        "live_verified": False,
        "admitted": False,
    }
    assert "c2Vj" not in json.dumps(result)
    with pytest.raises(DraftError, match="DependencyMissing"):
        check_dependencies(s, b, objects[:-1])
    with pytest.raises(DraftError, match="DuplicateDependency"):
        check_dependencies(s, b, objects + [objects[-1]])
    objects[1]["metadata"]["annotations"][SCOPE] = "different-scope"
    with pytest.raises(DraftError, match="NamespaceScopeMismatch"):
        check_dependencies(s, b, objects)


def cli_args(tmp_path):
    s, p, b = fixture(now=datetime.now(UTC))
    args = ["compile"]
    for name, body in (
        ("spec", s),
        ("policy", p),
        ("binding", b),
        ("dependencies", snapshots(s, b)),
    ):
        path = tmp_path / (name + ".json")
        path.write_text(json.dumps(body))
        args += ["--" + name, str(path)]
    return args + ["--output", str(tmp_path / "compiled.json")]


def test_cli_private_file_no_overwrite_and_redaction(tmp_path, capsys):
    args = cli_args(tmp_path)
    assert main(args) == 0
    result = json.loads(capsys.readouterr().out)
    assert result["state"] == "CompiledSuspendedNotAdmitted"
    assert result["dependency_snapshot"]["live_verified"] is False
    output = tmp_path / "compiled.json"
    assert output.stat().st_mode & 0o777 == 0o600
    before = output.read_bytes()
    assert b"c2VjcmV0LW1hdGVyaWFs" not in before
    assert main(args) == 2
    assert output.read_bytes() == before
    assert "literal" not in capsys.readouterr().out


def test_cli_subprocess_no_server_credentials_or_network(tmp_path):
    args = cli_args(tmp_path)
    probe = "import socket,sys; socket.socket=lambda *a,**kw: (_ for _ in ()).throw(AssertionError('network')); from gpu_platform_agent.workload_compile import main; code=main(sys.argv[1:]); assert not any(k.startswith('gpu_platform_server') for k in sys.modules); raise SystemExit(code)"
    result = subprocess.run([sys.executable, "-c", probe, *args], capture_output=True, text=True)
    assert result.returncode == 0, result.stderr
    assert json.loads(result.stdout)["execution_enabled"] is False


@pytest.mark.parametrize(
    "raw",
    [
        '{"secret-value":1,"secret-value":2}',
        '{"a":NaN}',
        "[",
        '"secret-value"',
        '{"extra":"secret-value"}',
    ],
)
def test_cli_bad_input_redaction(tmp_path, capsys, raw):
    args = cli_args(tmp_path)
    (tmp_path / "spec.json").write_text(raw)
    assert main(args) == 2
    assert "secret-value" not in capsys.readouterr().out
    assert not (tmp_path / "compiled.json").exists()


def test_file_limits_fifo_and_symlink_output(tmp_path, capsys):
    source = tmp_path / "oversize"
    source.write_text("x" * 11)
    with pytest.raises(ValueError):
        read_json(source, 10)
    fifo = tmp_path / "pipe"
    os.mkfifo(fifo)
    with pytest.raises(ValueError):
        read_json(fifo, 10)
    args = cli_args(tmp_path)
    target = tmp_path / "keep"
    target.write_text("unchanged")
    (tmp_path / "compiled.json").symlink_to(target)
    assert main(args) == 2
    assert target.read_text() == "unchanged"
    assert main(["binding-schema"]) == 0
    assert '"user-workload-binding-v1"' in capsys.readouterr().out


def test_conflicting_secret_name_rejected():
    s, p, b = fixture()
    other = ref("another-secret-id")["uid"]
    s["secret_refs"].append({"environment_name": "OTHER", "secret_id": other, "key": "token"})
    p["secret_grants"].append({"secret_id": other, "keys": ["token"]})
    b["secrets"].append({**b["secrets"][0], "secret_id": other, "resource_version": "43"})
    with pytest.raises(DraftError, match="ConflictingSecretBinding"):
        compile_workload(*refreshed(s, p, b), now=NOW)


def test_dependency_check_requires_complete_binding():
    s, _, b = fixture()
    objects = snapshots(s, b)
    b["secrets"] = []
    with pytest.raises(DraftError, match="SecretBindingMismatch"):
        check_dependencies(s, b, objects)


def test_binding_cannot_outlive_policy():
    s, p, b = fixture()
    p["expires_at"] = (NOW + timedelta(seconds=30)).isoformat()
    with pytest.raises(DraftError, match="BindingExpiredOrFuture"):
        compile_workload(*refreshed(s, p, b), now=NOW)


def test_fanout_budget_rejected_before_manifests():
    s, p, b = fixture(True, nodes=4)
    s["argv"] = ["script.py", *(["x" * 7500] * 8)]
    # 1024 is valid in the input contract but exceeds this compiler's byte budget.
    s["resources"].update(nodes=1024, gpu_per_node=0, gpu_class=None)
    p["ceiling"].update(nodes=1024, cpu_millicores=8192000, memory_bytes=1024 * 17179869184)
    b.update(
        nodes=[{**ref(f"node-{i}"), "rank": i, "architecture": "amd64"} for i in range(1024)],
        gpu_class=None,
        gpu_resource=None,
        storage=[],
    )
    s["storage_refs"] = []
    with pytest.raises(DraftError, match="CompiledPlanBudgetExceeded"):
        compile_workload(*refreshed(s, p, b), now=NOW)


@pytest.mark.parametrize(
    "path",
    [
        ("objects", -1, "spec", "activeDeadlineSeconds"),
        ("objects", -1, "spec", "template", "spec", "automountServiceAccountToken"),
        ("binding", "namespace", "uid"),
    ],
)
def test_compiled_tampering_is_rejected(path):
    s, p, b = fixture()
    original = compile_workload(s, p, b, now=NOW)
    body = original.body
    at = body
    for part in path[:-1]:
        at = at[part]
    at[path[-1]] = "tampered"
    with pytest.raises(DraftError, match="CompiledPlanMismatch"):
        validate_compiled(CompiledWorkload(canonical(body)), s, p, b, now=NOW)


@pytest.mark.parametrize(
    "name,secret", [("PET_MODULE", False), ("PET_STANDALONE", True), ("PYTHON_EXEC", False)]
)
def test_declared_environment_cannot_change_launcher_mode(name, secret):
    s, p, b = fixture(True)
    if secret:
        s["secret_refs"][0]["environment_name"] = name
    else:
        s["environment"][0]["name"] = name
    with pytest.raises(DraftError, match="LauncherEnvironmentReserved"):
        compile_workload(*refreshed(s, p, b), now=NOW)
    # An arbitrary container executable owns its own environment contract.
    s["adapter"], s["resources"]["nodes"], s["resources"]["processes_per_node"] = (
        "container-v1",
        1,
        1,
    )
    b["queue"], b["nodes"] = None, b["nodes"][:1]
    b["storage"] = [r for r in b["storage"] if r["rank"] == 0]
    compile_workload(*refreshed(s, p, b), now=NOW)


def test_json_exponent_overflow_rejected_even_in_unused_metadata(tmp_path):
    source = tmp_path / "input.json"
    source.write_text('{"unused":1e10000}')
    with pytest.raises(ValueError, match="nonfinite"):
        read_json(source, 100)
