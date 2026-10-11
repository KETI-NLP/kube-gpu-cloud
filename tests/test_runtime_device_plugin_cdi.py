"""TEST CDI comparisons/custody only, not allocation/native/GPU authority."""

import base64
import os
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from copy import deepcopy
from uuid import uuid4

import pytest
from gpu_platform_agent.runtime_cdi_annotations import (
    DEVICE_PLUGIN_QUALIFIED,
    PREFIX,
    QUALIFIED,
    residue,
)
from gpu_platform_agent.runtime_cdi_annotations import (
    declaration as cdi_policy,
)
from gpu_platform_agent.runtime_member_compile import complete_template, prepare_template
from gpu_platform_evidence import canonical
from gpu_platform_evidence.runtime_cri_policy import create_policy
from gpu_platform_evidence.runtime_cri_wire import create_opaque, message
from test_gpu_device_spec import GPU
from test_runtime_cdi_annotations import SECOND, packet, wire
from test_runtime_gpu_host_execution import declaration as declaration
from test_runtime_gpu_host_execution import target as target
from test_runtime_member_prepare import pending

POLICY = dict(key_prefix=PREFIX, qualified_prefix=DEVICE_PLUGIN_QUALIFIED)


def opaque(devices=(GPU,), qualified=DEVICE_PLUGIN_QUALIFIED):
    return create_policy(
        {
            "annotations": {"operator.example/policy": "independent"},
            "CDI_devices": [{"name": qualified + d} for d in devices],
        }
    )


def test_explicit_exact_plugin_qualifier_no_IO_or_wire_mutation(monkeypatch):
    approved = opaque((SECOND, GPU))
    incoming = packet(approved)
    value = deepcopy(POLICY)
    monkeypatch.setattr(os, "open", lambda *_a, **_kw: pytest.fail("IO"))
    monkeypatch.setattr(subprocess, "run", lambda *_a, **_kw: pytest.fail("RPC"))
    assert cdi_policy(value, approved, [GPU, SECOND]) == (
        DEVICE_PLUGIN_QUALIFIED + SECOND,
        DEVICE_PLUGIN_QUALIFIED + GPU,
    )
    assert residue(incoming, value, approved, [GPU, SECOND]) == approved
    assert create_opaque(incoming) == incoming != approved and value == POLICY


@pytest.mark.parametrize("explicit", [False, True])
def test_original_legacy_qualifier_and_bytes_unchanged(explicit):
    policy = dict(key_prefix=PREFIX)
    if explicit:
        policy["qualified_prefix"] = QUALIFIED
    approved = opaque(qualified=QUALIFIED)
    assert cdi_policy(policy, approved, [GPU]) == (QUALIFIED + GPU,)
    assert residue(packet(approved), policy, approved, [GPU]) == approved
    with pytest.raises(ValueError):
        cdi_policy(policy, opaque(), [GPU])


@pytest.mark.parametrize(
    "prefix",
    [
        None,
        False,
        1,
        "",
        "nvidia.com/gpu",
        "management.nvidia.com/gpu=",
        "other.example/gpu=",
        "k8s.device-plugin.nvidia.com/gpu",
        "k8s.device-plugin.nvidia.com/mig=",
        "k8s.device-plugin.nvidia.com/gds=",
        DEVICE_PLUGIN_QUALIFIED + " ",
        DEVICE_PLUGIN_QUALIFIED.upper(),
    ],
)
def test_no_custom_vendor_class_coercion_or_incoming_adoption(prefix):
    with pytest.raises(ValueError):
        cdi_policy(POLICY | {"qualified_prefix": prefix}, opaque(), [GPU])


@pytest.mark.parametrize(
    "value", [None, [], {}, POLICY | {"received": True}, POLICY | {"key_prefix": "other.example/"}]
)
def test_closed_shape(value):
    with pytest.raises(ValueError):
        cdi_policy(value, opaque(), [GPU])


@pytest.mark.parametrize(
    "bad",
    [
        "legacy",
        "mixed",
        "all",
        "index",
        "MIG",
        "extra",
        "duplicate",
        "order",
        "value-legacy",
        "value-other",
        "value-extra",
        "UUID",
        "annotations",
        "resource",
        "hook",
    ],
)
def test_exact_dual_CDI_surfaces_and_other_opaque_bytes_still_checked(bad):
    approved = opaque((SECOND, GPU))
    received = message("CreateContainerRequest").FromString(packet(approved))
    key = next(k for k in received.config.annotations if k.startswith(PREFIX))
    if bad in {"legacy", "mixed"}:
        received.config.CDI_devices[0].name = QUALIFIED + SECOND
        if bad == "legacy":
            received.config.CDI_devices[1].name = QUALIFIED + GPU
    elif bad in {"all", "index", "MIG"}:
        received.config.CDI_devices[0].name = (
            DEVICE_PLUGIN_QUALIFIED
            + {"all": "all", "index": "0", "MIG": "MIG-" + str(uuid4())}[bad]
        )
    elif bad in {"extra", "duplicate"}:
        received.config.CDI_devices.add(
            name=DEVICE_PLUGIN_QUALIFIED + (GPU if bad == "duplicate" else "all")
        )
    elif bad == "order":
        received.config.CDI_devices[0].name, received.config.CDI_devices[1].name = (
            received.config.CDI_devices[1].name,
            received.config.CDI_devices[0].name,
        )
    elif bad.startswith("value-"):
        received.config.annotations[key] = {
            "value-legacy": QUALIFIED + SECOND + "," + QUALIFIED + GPU,
            "value-other": DEVICE_PLUGIN_QUALIFIED + SECOND,
            "value-extra": received.config.annotations[key] + "," + DEVICE_PLUGIN_QUALIFIED + "all",
        }[bad]
    elif bad == "UUID":
        value = received.config.annotations[key]
        del received.config.annotations[key]
        received.config.annotations[PREFIX + "00000000-0000-1000-8000-000000000001"] = value
    elif bad == "annotations":
        received.config.annotations["cdi.k8s.io/foreign_request"] = DEVICE_PLUGIN_QUALIFIED + GPU
    elif bad == "resource":
        received.config.linux.resources.cpu_shares = 2048
    else:
        received.config.annotations["operator.example/hook"] = "injected"
    raw = wire(received)
    if bad in {"resource", "hook"}:
        # Normalization removes ONLY the bounded UUID key. The existing full
        # opaque equality still rejects all other changes; no default grant.
        assert residue(raw, POLICY, approved, [GPU, SECOND]) != approved
    else:
        with pytest.raises(ValueError):
            residue(raw, POLICY, approved, [GPU, SECOND])
    assert create_opaque(raw) == raw


def test_plugin_contract_through_original_pending_and_complete_compiler(declaration):
    document, member, _ = pending(declaration)
    devices = document["execution"]["allocation_plan"]["device_uuids"]
    document["execution"]["rpc"]["cdi_annotations"] = deepcopy(POLICY)
    document["create_config"]["CDI_devices"] = [
        {"name": DEVICE_PLUGIN_QUALIFIED + d} for d in devices
    ]
    before = canonical(document)
    assert canonical(prepare_template(document)) == before
    compiled = complete_template(document, member)
    approved = base64.b64decode(compiled["rpc"]["create_opaque_base64"])
    assert cdi_policy(compiled["rpc"]["cdi_annotations"], approved, devices) == tuple(
        DEVICE_PLUGIN_QUALIFIED + d for d in devices
    )
    document["execution"]["rpc"]["cdi_annotations"] = {"key_prefix": PREFIX}
    with pytest.raises(ValueError):
        prepare_template(document)


def test_concurrent_replay_and_fresh_process_not_authority(tmp_path):
    approved = opaque()
    incoming = packet(approved)
    with ThreadPoolExecutor(max_workers=4) as pool:
        assert all(
            v == approved
            for v in pool.map(lambda _: residue(incoming, POLICY, approved, [GPU]), range(32))
        )
    input_value = dict(
        policy=POLICY,
        approved=base64.b64encode(approved).decode(),
        incoming=base64.b64encode(incoming).decode(),
        devices=[GPU],
    )
    code = """import base64,json,sys
from gpu_platform_agent.runtime_cdi_annotations import residue
v=json.load(sys.stdin);sys.stdout.buffer.write(residue(base64.b64decode(v['incoming']),v['policy'],base64.b64decode(v['approved']),v['devices']))
"""
    for _ in range(2):
        r = subprocess.run(
            [sys.executable, "-B", "-c", code], input=canonical(input_value), capture_output=True
        )
        assert r.returncode == 0 and r.stdout == approved and not r.stderr
