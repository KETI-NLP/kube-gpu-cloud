"""Reject admission mutations that would expand PVC or Secret access."""

import copy
import json
from datetime import timedelta
from pathlib import Path
from types import SimpleNamespace

import pytest
from gpu_platform_agent.user_cpu_jobs import UserCpuJobs
from gpu_platform_contracts.user_cpu import UserCpuReferences
from test_workload_compiler import NOW, fixture


def prepared():
    spec, policy, binding = fixture()
    spec["resources"].update(cpu_millicores_per_node=250, memory_bytes_per_node=268435456)
    spec["max_allocated_seconds"] = 60
    cfg = {
        "project_id": spec["project_id"],
        "pool_id": spec["resources"]["pool_id"],
        "cluster_uid": binding["cluster_uid"],
        "namespace": binding["namespace"]["name"],
        "namespace_uid": binding["namespace"]["uid"],
        "scope_id": binding["scope_id"],
        "node_name": binding["nodes"][0]["name"],
        "node_uid": binding["nodes"][0]["uid"],
        "architecture": "amd64",
        "service_account": binding["service_account"],
        "network": binding["network"],
        "references": {
            "storage": [{**r, "writable": True} for r in binding["storage"]],
            "secrets": [{**r, "keys": ["token"]} for r in binding["secrets"]],
        },
    }

    class Config:
        values = cfg

        def __getitem__(self, key):
            return self.values[key]

    backend = UserCpuJobs(None, Config())
    grant = {
        "user_workload": {"spec": spec, "policy": policy},
        "resources": spec["resources"],
        "start_before": (NOW + timedelta(seconds=30)).isoformat(),
    }
    # Resource normalization adds default fields to the command's accounting view.
    from gpu_platform_contracts.workloads import WorkloadSpec

    grant["resources"] = WorkloadSpec.model_validate(spec).resources.model_dump(mode="json")
    now = int(NOW.timestamp() * 1000)
    state = backend.prepare_user(binding["attempt_id"], grant, now, now + 60000)
    return SimpleNamespace(backend=backend, expected=state["manifest"]["spec"]["template"]["spec"])


@pytest.mark.parametrize(
    "fault",
    [
        "write-escalation",
        "claim-swap",
        "mount-subpath",
        "extra-mount",
        "secret-name",
        "secret-key",
        "secret-optional",
        "secret-value",
        "secret-envfrom",
    ],
)
def test_reference_authority_cannot_expand_after_compilation(fault):
    f = prepared()
    actual = copy.deepcopy(f.expected)
    container = actual["containers"][0]
    secret = next(e for e in container["env"] if "valueFrom" in e)
    if fault == "write-escalation":
        actual["volumes"][1]["persistentVolumeClaim"]["readOnly"] = False
        container["volumeMounts"][1]["readOnly"] = False
    elif fault == "claim-swap":
        actual["volumes"][1]["persistentVolumeClaim"]["claimName"] = "another-claim"
    elif fault == "mount-subpath":
        container["volumeMounts"][1]["subPath"] = "other"
    elif fault == "extra-mount":
        container["volumeMounts"].append({"name": "storage-0", "mountPath": "/extra"})
    elif fault in {"secret-name", "secret-key", "secret-optional"}:
        key = fault.removeprefix("secret-")
        secret["valueFrom"]["secretKeyRef"][key] = True if key == "optional" else "unapproved"
    elif fault == "secret-value":
        secret["value"] = "injected"
    else:
        container["envFrom"] = [{"secretRef": {"name": "unapproved"}}]
    assert not f.backend.valid_pod_spec(f.expected, actual)


def test_documented_operator_reference_example_is_valid():
    path = Path(__file__).parents[1] / "examples/user-workloads/cpu-references.json"
    UserCpuReferences.model_validate(json.loads(path.read_text()))
