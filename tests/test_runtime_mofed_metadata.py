"""MOFED request comparison only; TEST data never adds RDMA/OCI authority."""

import base64
import os
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from copy import deepcopy

import pytest
import test_runtime_gpu_host_execution as host_fixture
from gpu_platform_agent.runtime_cdi_annotations import MOFED_METADATA, declaration, residue
from gpu_platform_agent.runtime_member_compile import complete_template, prepare_template
from gpu_platform_evidence import canonical
from gpu_platform_evidence.runtime_cri_policy import create_policy
from gpu_platform_evidence.runtime_cri_wire import message
from test_gpu_device_spec import GPU
from test_runtime_cdi_annotations import packet, wire
from test_runtime_device_plugin_cdi import DEVICE_PLUGIN_QUALIFIED, POLICY
from test_runtime_member_prepare import pending

host_declaration = host_fixture.declaration
target = host_fixture.target

POLICY_MOFED = POLICY | {"mofed_metadata_only": True}


def approved():
    return create_policy(
        {"CDI_devices": [{"name": DEVICE_PLUGIN_QUALIFIED + GPU}, {"name": MOFED_METADATA}]}
    )


def test_explicit_metadata_only_exact_names_no_lookup_or_original_mutation(monkeypatch):
    raw = approved()
    received = packet(raw)
    monkeypatch.setattr(os, "open", lambda *_a, **_kw: pytest.fail("device/host IO"))
    before = deepcopy(POLICY_MOFED)
    assert declaration(POLICY_MOFED, raw, [GPU]) == (DEVICE_PLUGIN_QUALIFIED + GPU, MOFED_METADATA)
    assert residue(received, POLICY_MOFED, raw, [GPU]) == raw
    assert received != raw and before == POLICY_MOFED
    with pytest.raises(ValueError):
        declaration(POLICY, raw, [GPU])


@pytest.mark.parametrize("v", [None, False, 0, 1, "true", [], {}, [MOFED_METADATA]])
def test_no_coercion_or_generic_additional_requests(v):
    with pytest.raises(ValueError):
        declaration(POLICY | {"mofed_metadata_only": v}, approved(), [GPU])


@pytest.mark.parametrize(
    "bad",
    [
        "legacy",
        "missing",
        "duplicate",
        "gds",
        "gdrcopy",
        "GPU-all",
        "mofed-index",
        "order",
        "annotation-value",
        "env",
        "mount",
        "device",
        "resource",
        "hook",
    ],
)
def test_names_annotation_and_all_non_metadata_bytes_remain_exact(bad):
    raw = approved()
    v = message("CreateContainerRequest").FromString(packet(raw))
    k = next(k for k in v.config.annotations if k.startswith("cdi.k8s.io/"))
    if bad == "legacy":
        v.config.CDI_devices[0].name = "nvidia.com/gpu=" + GPU
    elif bad == "missing":
        del v.config.CDI_devices[-1]
    elif bad == "duplicate":
        v.config.CDI_devices.add(name=MOFED_METADATA)
    elif bad in {"gds", "gdrcopy"}:
        v.config.CDI_devices[-1].name = "k8s.device-plugin.nvidia.com/" + bad + "=all"
    elif bad == "GPU-all":
        v.config.CDI_devices[0].name = DEVICE_PLUGIN_QUALIFIED + "all"
    elif bad == "mofed-index":
        v.config.CDI_devices[-1].name = "k8s.device-plugin.nvidia.com/mofed=0"
    elif bad == "order":
        v.config.CDI_devices[0].name, v.config.CDI_devices[1].name = (
            v.config.CDI_devices[1].name,
            v.config.CDI_devices[0].name,
        )
    elif bad == "annotation-value":
        v.config.annotations[k] = DEVICE_PLUGIN_QUALIFIED + GPU
    elif bad == "env":
        v.config.envs.add(key="RDMA", value="1")
    elif bad == "mount":
        v.config.mounts.add(container_path="/dev/infiniband", host_path="/dev/infiniband")
    elif bad == "device":
        v.config.devices.add(
            container_path="/dev/infiniband/uverbs0",
            host_path="/dev/infiniband/uverbs0",
            permissions="rwm",
        )
    elif bad == "resource":
        v.config.linux.resources.cpu_shares = 2048
    else:
        v.config.annotations["operator.example/hook"] = "rdma"
    changed = wire(v)
    if bad == "env":
        # Environment is a central program field, deliberately outside the
        # opaque residue. It remains in full S1/Create wire and is rechecked
        # by validate_requests; this comparison is never program authority.
        assert residue(changed, POLICY_MOFED, raw, [GPU]) == raw
        assert v.config.envs[0].key == "RDMA" and v.config.envs[0].value == "1"
    elif bad in {"mount", "device", "resource", "hook"}:
        assert residue(changed, POLICY_MOFED, raw, [GPU]) != raw
    else:
        with pytest.raises(ValueError):
            residue(changed, POLICY_MOFED, raw, [GPU])


def test_legacy_never_implicitly_selects_mofed():
    with pytest.raises(ValueError):
        declaration(
            {"key_prefix": POLICY["key_prefix"], "mofed_metadata_only": True}, approved(), [GPU]
        )


def test_concurrent_comparison_does_not_create_or_adopt_authority():
    raw = approved()
    received = packet(raw)
    with ThreadPoolExecutor(max_workers=4) as pool:
        assert all(
            v == raw
            for v in pool.map(lambda _: residue(received, POLICY_MOFED, raw, [GPU]), range(32))
        )


def test_original_compiler_preserves_explicit_metadata_only_policy(host_declaration):
    document, member, _ = pending(host_declaration)
    devices = document["execution"]["allocation_plan"]["device_uuids"]
    document["execution"]["rpc"]["cdi_annotations"] = deepcopy(POLICY_MOFED)
    document["create_config"]["CDI_devices"] = [
        {"name": DEVICE_PLUGIN_QUALIFIED + d} for d in devices
    ] + [{"name": MOFED_METADATA}]
    before = canonical(document)
    assert canonical(prepare_template(document)) == before
    compiled = complete_template(document, member)
    raw = base64.b64decode(compiled["rpc"]["create_opaque_base64"])
    assert declaration(compiled["rpc"]["cdi_annotations"], raw, devices)[-1] == MOFED_METADATA
    assert compiled["allocation_plan"]["device_uuids"] == devices
    gpu_only = deepcopy(document)
    del gpu_only["execution"]["rpc"]["cdi_annotations"]["mofed_metadata_only"]
    gpu_only["create_config"]["CDI_devices"].pop()
    assert compiled["gpu"] == complete_template(gpu_only, member)["gpu"]


def test_fresh_process_replay_is_only_byte_comparison():
    raw = approved()
    values = dict(raw=base64.b64encode(raw).decode(), policy=POLICY_MOFED, devices=[GPU])
    code = "import json,sys,base64;from gpu_platform_agent.runtime_cdi_annotations import declaration;v=json.load(sys.stdin);print(json.dumps(declaration(v['policy'],base64.b64decode(v['raw']),v['devices'])))"
    for _ in range(2):
        r = subprocess.run(
            [sys.executable, "-B", "-c", code], input=canonical(values), capture_output=True
        )
        assert r.returncode == 0 and not r.stderr
        assert __import__("json").loads(r.stdout) == [DEVICE_PLUGIN_QUALIFIED + GPU, MOFED_METADATA]
