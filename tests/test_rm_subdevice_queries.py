"""Closed host Core semantics, not firmware, FD or physical return proof."""

import struct
from copy import deepcopy
from dataclasses import replace

import pytest
from gpu_platform_agent import rm_client_context_decode as decode
from gpu_platform_agent import rm_core_controls as core
from test_rm_core_controls import query
from test_rm_device_queries import material as device_material
from test_rm_inherited_policy import policy, replay
from test_rm_resource_ownership import EPOCH, Scenario
from test_rm_task_page_origins import tracescope

SUBDEVICE = tuple(s for s in core.SPECS if s[0] == 0x2080)


def material(scope=None, *, spec=SUBDEVICE[0]):
    # TEST composition BEFORE COMMIT; no change to signed/actual Raw.
    raw = device_material(scope, spec=spec)
    fs = list(raw["frames"])
    rows = bytearray(fs[1])
    for at in (128 + 48 + 12, 128 + 80 + 12):
        assert struct.unpack_from("<I", rows, at)[0] == 0x80
        struct.pack_into("<I", rows, at, spec[0])
    fs[1] = bytes(rows)
    return dict(raw, frames=tuple(fs))


@pytest.mark.parametrize("spec", SUBDEVICE)
def test_exact_live_Subdevice_generation_no_output_or_return_inference(spec):
    scope = tracescope()
    raw = material(scope, spec=spec)
    before = deepcopy(raw)
    value = decode.decode(raw, scope, current=lambda: scope)
    (item,) = value.original.original.original.policy_history.core_controls
    assert (item.class_id, item.control, item.payload_bytes, item.meaning) == spec
    assert item.resource_generation == (scope.capture_epoch, 2) and raw == before
    assert "query-output-and-whole-GPU-inventory-not-observed" in item.unresolved
    if spec[1] in {0x20801303, 0x20800102}:
        assert "query-selectors-HAL-and-firmware-output-unobserved" in item.unresolved
    if spec[1] == 0x2080014A:
        assert "GID-cache-initialization-and-selected-HAL-unobserved" in item.unresolved
    assert not item.complete_Unix_FD_lifetime and not item.physical_authority
    assert not item.accounting_eligible and not value.physical_authority


@pytest.mark.parametrize("spec", SUBDEVICE)
@pytest.mark.parametrize("fault", ["missing", "retired", "later", "reuse", "opaque", "overlap"])
def test_original_generation_and_closed_policy_interval_cannot_be_reconstructed(spec, fault):
    s = Scenario()
    s.root(101)
    if fault != "later":
        s.add(2, 101, 101, 1001, spec[0])
    if fault in {"retired", "reuse"}:
        s.free(101, 1001)
    if fault == "reuse":
        s.add(2, 101, 101, 1001, 0x2081)
    changes = []
    if fault == "opaque":
        s.add(0, 101)
    if fault == "overlap":
        changes.append(policy(s))
        s.calls[-1] = replace(s.calls[-1], end=11)
    query(s, spec, obj=1002 if fault == "missing" else 1001)
    if fault == "later":
        s.add(2, 101, 101, 1001, spec[0])
    _, history = replay(s, changes)
    assert not history.core_controls


@pytest.mark.parametrize("spec", SUBDEVICE)
def test_duplicate_keeps_original_class_and_origin_after_original_client_free(spec):
    s = Scenario()
    s.root(101)
    birth = s.add(2, 101, 101, 1001, spec[0])
    s.root(202)
    alias = s.dup(202, 2001, 101, 1001)
    s.free(101)
    q = query(s, spec, root=202, obj=2001)
    end = s.free(202)
    value, history = replay(s, [])
    (item,) = history.core_controls
    assert item.invocation == (EPOCH, q) and item.resource_generation == (EPOCH, alias)
    assert value.references[1][3] == birth and value.references[1][6] == 2 * end
    assert not value.physical_authority and not value.backend_qualified


@pytest.mark.parametrize(
    "cls,control,size",
    [
        (0x2080, 0x20801823, 420),  # BUS_GET_INFO_V2 includes error CLEAR selectors.
        (0x2081, 0x20810108, 992),  # BinaryApi forwards opaque commands to firmware.
        (0x2080, 0x20800101, 16),  # Legacy pointer ABI is not inline V2.
        (0x2080, 0x20801301, 16),
        (0x2080, 0x20801201, 8),  # PERF_BOOST is not a query.
    ],
)
def test_GET_name_success_or_same_prefix_cannot_hide_effects_or_opaque_firmware(cls, control, size):
    s = Scenario()
    s.root(101)
    s.add(2, 101, 101, 1001, cls)
    opaque = query(s, (cls, control, size, "core-resource-query"))
    # A following known query/free must NOT wash away the unknown interval.
    s.add(2, 101, 101, 1002, 0x2080)
    q = query(s, SUBDEVICE[0], obj=1002)
    s.free(101)
    value, history = replay(s, [])
    assert not history.core_controls
    assert (opaque, "unclassified-control") in value.unresolved
    assert (q, "uncertain-client-history") in value.unresolved
    assert not any(r[6] is not None for r in value.references)
    assert not value.physical_authority


@pytest.mark.parametrize("control,size", [(0x2080014A, 268), (0x20800102, 564)])
@pytest.mark.parametrize("fault", ["missing", "retired", "wrong-class", "size", "flags", "header"])
def test_strict_generation_and_ABI_rejection_never_falls_back_to_legacy_READS(control, size, fault):
    from gpu_platform_agent import rm_resource_ownership as legacy

    s = Scenario()
    s.root(101)
    if fault != "missing":
        s.add(2, 101, 101, 1001, 0x2081 if fault == "wrong-class" else 0x2080)
    if fault == "retired":
        s.free(101, 1001)
    q = query(s, (0x2080, control, size + (fault == "size"), "core-resource-query"))
    call = s.calls[-1]
    if fault == "flags":
        a = (*call.before[:3], 1, *call.before[4:])
        s.calls[-1] = replace(call, before=a, after=a)
    if fault == "header":
        s.calls[-1] = replace(call, parameter_bytes=48)
    end = s.free(101)
    old = legacy.replay(s.batch(), EPOCH, _capacity=1024)
    assert old.clients[0][2] == 2 * end and not old.unresolved
    value, history = replay(s, [])
    assert not history.core_controls and (q, "unclassified-control") in value.unresolved
    assert value.clients[0][2] is None
    assert not any(r[6] is not None for r in value.references if r[0] != 2 or fault != "retired")
