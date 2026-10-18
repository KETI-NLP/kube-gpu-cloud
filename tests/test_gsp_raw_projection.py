"""Only fixed fake maps/addresses and CPU emitted-code VM, NOT kernel capture."""

import struct

import pytest
from gpu_platform_agent import gsp_raw_projection as m
from gpu_platform_agent.gsp_free_diagnostic import DiagnosticError
from gpu_platform_evidence import canonical
from gpu_platform_evidence import runtime_gsp_diagnostic as contract
from test_gsp_allocation_origin import VM as OriginVM
from test_gsp_free_copy_program import VM as FreeVM


@pytest.mark.parametrize("factory", [OriginVM, FreeVM])
def test_project_preserves_raw_copies_and_nonpointer_context_WITHOUT_RPC_parse(
    factory, monkeypatch
):
    vm = factory()
    if factory is OriginVM:
        vm.tx()
    else:
        vm.pair()

    def forbidden(*_args, **_kwargs):
        raise AssertionError("NO semantic interpretation before journal COMMIT")

    monkeypatch.setattr(m.origin, "decode_snapshot", forbidden)
    monkeypatch.setattr(m.free, "decode_snapshot", forbidden)
    result = m.project(vm.seed, vm.raw)
    assert set(result) == {"mode", "frames", "status"}
    assert contract.complete_copy_metadata(result["mode"], result["status"])
    assert tuple(len(f) for f in result["frames"]) == contract.MODES[result["mode"]]
    if factory is OriginVM:
        assert result["frames"][0] == result["frames"][1]
    assert "scope_matches" in result["status"] and "stamp" not in result["status"]


@pytest.mark.parametrize("factory", [OriginVM, FreeVM])
@pytest.mark.parametrize("offset", [32, 40, 56])
def test_pending_pointer_NEVER_serialized_hashed_or_exported(factory, offset):
    vm = factory()
    if factory is OriginVM:
        vm.tx()
    else:
        vm.pair()
    vm.set_state(offset, 0xFFFF8000DEAD0000)  # TEST-only fake address.
    result = m.project(vm.seed, vm.raw)
    assert result["status"]["pending_fields_clear"] is False
    encoded = canonical(result["status"])
    assert b"184466" not in encoded and b"dead0000" not in encoded
    assert not contract.complete_copy_metadata(result["mode"], result["status"])


@pytest.mark.parametrize("offset,value", [(0, 18), (8, 0), (16, 1), (24, 1), (48, 1), (64, 0)])
def test_uncertain_map_context_preserved_but_not_a_complete_copy(offset, value):
    vm = OriginVM()
    vm.tx()
    vm.set_state(offset, value)
    result = m.project(vm.seed, vm.raw)
    contract.capture_status(result["mode"], result["status"])
    assert not contract.complete_copy_metadata(result["mode"], result["status"])


def test_changed_copy_and_missing_return_remain_uninterpreted_partial_raw():
    vm = OriginVM()
    vm.event("entry")
    projected = m.project(vm.seed, vm.raw)
    assert not contract.complete_copy_metadata(projected["mode"], projected["status"])
    vm.event("return")
    raw = bytearray(vm.raw)
    raw[m.origin.COPIED + 95] ^= 1
    result = m.project(vm.seed, bytes(raw))
    assert result["status"]["last_copy_matches"] is False
    assert result["frames"][0] != result["frames"][1]


@pytest.mark.parametrize("raw", [None, b"", bytes(327), bytes(329), bytearray(328)])
def test_shape_rejected_before_any_map_word_read(raw):
    with pytest.raises(DiagnosticError, match="^raw-projection-shape$"):
        m.project(OriginVM().seed, raw)


@pytest.mark.parametrize(
    "offset,value",
    [(16, 5), (24, 9), (48, 2), (320, 0xFFFF800001234000), (320, 41 << 32), (320, 42)],
)
def test_pointer_shaped_or_invalid_scalar_context_not_exported(offset, value):
    vm = OriginVM()
    vm.tx()
    raw = bytearray(vm.raw)
    struct.pack_into("<Q", raw, offset, value)
    with pytest.raises(DiagnosticError, match="^raw-projection-context$"):
        m.project(vm.seed, bytes(raw))
