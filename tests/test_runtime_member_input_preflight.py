"""Pure declaration rejection before TEST central lookup; no native grant."""

from concurrent.futures import ThreadPoolExecutor
from copy import deepcopy

import pytest
from gpu_platform_agent import runtime_member_resolution as module
from gpu_platform_agent.runtime_gpu_host_execution import GPUHostExecutionError
from gpu_platform_evidence import canonical
from test_runtime_gpu_host_execution import declaration as declaration
from test_runtime_gpu_host_execution import target as target
from test_runtime_member_resolution_startup import pending, reader

BAD_INPUTS = [
    "cpu-bool",
    "cpu-zero",
    "memory-bool",
    "memory-negative",
    "gpu-bool",
    "gpu-mismatch",
    "devices-empty",
    "devices-duplicate",
    "devices-string",
    "device-uuid",
    "rpc-path",
    "rpc-length",
    "rpc-pin",
    "rpc-timeout",
    "rpc-timeout-bool",
    "rpc-pod-name",
    "rpc-extra",
    "sandbox-base64",
    "create-base64",
    "sandbox-opaque",
    "create-opaque",
    "termination-policy",
]


def invalid(declaration, bad):
    value, member = pending(declaration)
    plan, rpc = value["allocation_plan"], value["rpc"]
    if bad in {"cpu-bool", "cpu-zero", "memory-bool", "memory-negative", "gpu-bool"}:
        name, kind = bad.split("-")
        plan[name] = {"bool": True, "zero": 0, "negative": -1}[kind]
    elif bad == "gpu-mismatch":
        plan["gpu"] += 1
    elif bad.startswith("devices-"):
        kind = bad.split("-")[1]
        plan["device_uuids"] = {
            "empty": [],
            "duplicate": plan["device_uuids"] * 2,
            "string": plan["device_uuids"][0],
        }[kind]
    elif bad == "device-uuid":
        plan["device_uuids"] = ["GPU-invalid"]
    elif bad == "rpc-path":
        rpc["path"] = "relative.sock"
    elif bad == "rpc-length":
        rpc["path"] = "/" + "x" * 107
    elif bad == "rpc-pin":
        rpc["parent_pin"]["inode"] = 0
    elif bad == "rpc-timeout":
        rpc["timeout"] = 61
    elif bad == "rpc-timeout-bool":
        rpc["timeout"] = True
    elif bad == "rpc-pod-name":
        rpc["pod_name"] = "BAD_name"
    elif bad == "rpc-extra":
        rpc["native_authority"] = True
    elif bad.endswith("-base64"):
        rpc[bad.split("-")[0] + "_opaque_base64"] = "not base64!"
    elif bad.endswith("-opaque"):
        # Valid base64 but a malformed CRI/protobuf policy, not a full request.
        rpc[bad.split("-")[0] + "_opaque_base64"] = "////"
    else:
        rpc["termination_mount"] = {"profile": "foreign"}
    return value, member


@pytest.mark.parametrize("bad", BAD_INPUTS)
def test_invalid_independent_inputs_reject_before_central_lookup(declaration, bad):
    value, member = invalid(declaration, bad)
    before = canonical(value)
    remote, queries = reader(member)
    callbacks = []
    with pytest.raises(ValueError):
        module.bind_execution(value, remote, current=lambda: callbacks.append(True))
    assert queries == callbacks == []
    assert canonical(value) == before


@pytest.mark.parametrize("bad", BAD_INPUTS)
def test_new_reader_still_rejects_without_caching_a_valid_declaration(declaration, bad):
    good, _ = pending(declaration)
    module.declaration(good)
    changed, _ = invalid(declaration, bad)
    with pytest.raises(ValueError):
        module.declaration(changed)
    assert canonical(module.declaration(good)) == canonical(good)
    assert good is not module.declaration(good)


def test_competing_invalid_declarations_never_query_or_create_authority(declaration):
    value, member = invalid(declaration, "create-opaque")
    remote, queries = reader(member)
    original = deepcopy(value)

    def reject(_):
        try:
            module.bind_execution(value, remote, current=lambda: None)
        except GPUHostExecutionError:
            return True
        return False

    with ThreadPoolExecutor(max_workers=8) as pool:
        assert all(pool.map(reject, range(32)))
    assert queries == [] and value == original
