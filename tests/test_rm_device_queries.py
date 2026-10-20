"""Closed Device Core semantics; synthetic replay is never physical proof."""

import struct
from copy import deepcopy
from dataclasses import replace

import pytest
from gpu_platform_agent import rm_client_context_decode as decode
from gpu_platform_agent import rm_core_controls as core
from gpu_platform_agent import rm_resource_ownership as legacy
from test_rm_client_context_decode import material as original_material
from test_rm_core_controls import query
from test_rm_inherited_policy import policy, replay
from test_rm_resource_ownership import EPOCH, Scenario
from test_rm_task_page_origins import tracescope

DEVICE = tuple(s for s in core.SPECS if s[0] == 0x80)


def material(scope=None, *, spec=DEVICE[0]):
    # TEST composition BEFORE the original Raw COMMIT. Replace the synthetic
    # C9 with an exact Device control, never rewrite a real source's Raw.
    raw = original_material(scope)
    fs = list(raw["frames"])
    rows, descriptors = bytearray(fs[1]), bytearray(fs[2])
    root, obj = struct.unpack_from("<2I", rows, 128 + 80)[0], 1001
    words = (root, obj, spec[1], 0, spec[2], 0, 0, 0)
    struct.pack_into("<3I", rows, 256 + 32, 0x2A, 32, 6)
    for at in (256 + 48, 256 + 80):
        struct.pack_into("<8I", rows, at, *words)
    descriptors[128:192] = struct.pack("<8Q", 0, 0, 0, 0, 0, 0, 0, 2)
    fs[1], fs[2] = bytes(rows), bytes(descriptors)
    return dict(raw, frames=tuple(fs))


@pytest.mark.parametrize("spec", DEVICE)
def test_same_original_fixed_shape_Device_query_without_output_or_FD_claim(spec):
    s = tracescope()
    raw = material(s, spec=spec)
    before = deepcopy(raw)
    value = decode.decode(raw, s, current=lambda: s)
    (item,) = value.original.original.original.policy_history.core_controls
    assert (item.class_id, item.control, item.payload_bytes, item.meaning) == spec
    assert raw == before and not item.physical_authority and not item.accounting_eligible
    assert "query-output-and-whole-GPU-inventory-not-observed" in item.unresolved
    if spec[1] == 0x801402:
        assert "host-HAL-selection-and-SOC-pointer-width-clear-unobserved" in item.unresolved
    assert not value.original.original.registrations


@pytest.mark.parametrize("spec", DEVICE)
@pytest.mark.parametrize(
    "fault", ["missing", "retired", "later", "class-reuse", "opaque", "policy-overlap"]
)
def test_original_live_class_and_interval_required_no_late_or_reused_adoption(spec, fault):
    s = Scenario()
    s.root(101)
    if fault != "later":
        s.obj(101, 1001)
    if fault in {"retired", "class-reuse"}:
        s.free(101, 1001)
    if fault == "class-reuse":
        s.add(2, 101, 101, 1001, 0x81)
    changes = []
    if fault == "opaque":
        s.add(0, 101)
    if fault == "policy-overlap":
        changes.append(policy(s))
        s.calls[-1] = replace(s.calls[-1], end=11)
    query(s, spec, obj=1002 if fault == "missing" else 1001)
    if fault == "later":
        s.obj(101, 1001)
    _, h = replay(s, changes)
    assert not h.core_controls


@pytest.mark.parametrize("spec", DEVICE)
def test_duplicate_clients_keep_origin_generation_and_independent_retirement(spec):
    s = Scenario()
    s.root(101)
    birth = s.obj(101, 1001)
    s.root(202)
    alias = s.dup(202, 2001, 101, 1001)
    s.free(101)
    q = query(s, spec, root=202, obj=2001)
    end = s.free(202)
    value, h = replay(s, [])
    (item,) = h.core_controls
    assert item.invocation == (EPOCH, q) and item.resource_generation == (EPOCH, alias)
    assert value.references[1][3] == birth and value.references[1][6] == 2 * end
    assert legacy.replay(s.batch(), EPOCH).references[1][6] is None
    assert not value.physical_authority and not value.backend_qualified


@pytest.mark.parametrize("control,size", [(0x801909, 1), (0x801402, 16), (0x800201, 16)])
def test_performance_mutation_legacy_pointer_ABI_and_nearby_commands_stay_unknown(control, size):
    s = Scenario()
    s.root(101)
    s.obj(101, 1001)
    q = query(s, (0x80, control, size, "core-resource-query"))
    value, h = replay(s, [])
    assert not h.core_controls and (q, "unclassified-control") in value.unresolved
