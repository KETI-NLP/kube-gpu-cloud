"""CPU original call windows: alias lifetimes are NOT external backing identity."""

import struct
from dataclasses import FrozenInstanceError, fields, replace

import pytest
from gpu_platform_agent import rm_allocation_inventory as m
from gpu_platform_agent import rm_resource_ownership as ownership
from gpu_platform_agent.gsp_free_diagnostic import DiagnosticError
from test_rm_allocation_inventory import ROOT, VM, memory
from test_rm_dispatch_completion import alloc
from test_rm_resource_ownership import EPOCH, Scenario


def duplicate(vm, dest, handle, src, obj, *, worker=None, flags=0):
    kw = {} if worker is None else {"worker": worker}
    vm.pair(struct.pack("<7I", dest, dest, handle, src, obj, flags, 0), command=0x34, **kw)


def root(vm, handle, *, worker=None):
    kw = {} if worker is None else {"worker": worker}
    vm.pair(alloc(obj=0), alloc(obj=handle), **kw)


def free(vm, handle, *, worker=None):
    kw = {} if worker is None else {"worker": worker}
    vm.pair(struct.pack("<4I", handle, 0, handle, 0), command=0x29, **kw)


def seal(vm):
    assert vm.seal() == 1
    return vm.batch()


def aliases(*, close=True, pointer=0, fd=-1, klass=0x3E):
    vm = VM()
    vm.parents()
    vm.pair(memory(pointer=pointer, fd=fd, klass=klass), command=0x27)
    worker = 51 << 32 | 52
    root(vm, 202, worker=worker)
    duplicate(vm, 202, 2001, ROOT, 1003, worker=worker)
    free(vm, ROOT)
    root(vm, 303)
    duplicate(vm, 303, 3001, 202, 2001)
    if close:
        free(vm, 202, worker=worker)
        free(vm, 303)
    return vm


@pytest.mark.parametrize("close", [False, True])
def test_exporter_Free_does_not_retire_recipient_or_transitive_backing_obligation(close):
    vm = aliases(close=close)
    result = seal(vm)
    assert len(result.backing_obligations) == 1
    group = result.backing_obligations[0]
    epoch = vm.scope.capture_epoch
    assert group.origin_generation == group.descriptor_invocation == (epoch, 3)
    assert group.reference_intervals[:2] == ((3, 6, 12), (5, 10, 18 if close else None))
    assert group.reference_intervals[2] == (8, 16, 20 if close else None)
    assert group.observed_references_at(0) == ()
    assert group.observed_references_at(6) == ((epoch, 3),)
    assert group.observed_references_at(10) == ((epoch, 3), (epoch, 5))
    assert group.observed_references_at(12) == ((epoch, 5),)
    assert group.observed_references_at(16) == ((epoch, 5), (epoch, 8))
    assert group.observed_references_at(group.observed_through) == (
        () if close else ((epoch, 5), (epoch, 8))
    )
    # Even closed observed native references do NOT discharge the obligation.
    assert "external-backing-identity-unresolved" in group.unresolved
    assert "external-FD-VMA-and-deferred-completion-unresolved" in group.unresolved
    assert all(getattr(group, f.name) is False for f in fields(group) if not f.init)


@pytest.mark.parametrize("fd,pointer", [(0, 0), (321, 0), (-1, 0xFEDCBA9876543210)])
def test_aliases_inherit_unresolved_original_FD_or_pointer_without_identity_matching(fd, pointer):
    result = seal(aliases(fd=fd, pointer=pointer))
    group = result.backing_obligations[0]
    reason = "FD-backing-identity-unresolved" if fd >= 0 else "pointer-backing-identity-unresolved"
    assert reason in group.unresolved and len(group.reference_intervals) == 3
    assert not group.backing_identity_verified


@pytest.mark.parametrize("fd", [-1, 0, 123])
def test_equal_descriptor_fields_or_reused_handles_do_not_merge_different_origins(fd):
    vm = VM()
    for _ in range(2):
        vm.parents()
        vm.pair(memory(fd=fd), command=0x27)
        vm.close_root()
    a, b = seal(vm).backing_obligations
    assert a.origin_generation != b.origin_generation
    assert a.reference_intervals == ((3, 6, 8),) and b.reference_intervals == ((7, 14, 16),)
    assert a.observed_references_at(16) == b.observed_references_at(16) == ()
    assert a.unresolved == b.unresolved  # same absence/presence is NOT same backing


@pytest.mark.parametrize("extended", [False, True])
@pytest.mark.parametrize("klass", [0x3E, 0x71])
def test_public_NVOS21_memory_constructor_cannot_bypass_missing_descriptor(extended, klass):
    vm = VM()
    vm.parents()
    vm.pair(alloc(root=ROOT, parent=1001, obj=1003, klass=klass, extended=extended))
    vm.close_root()
    value = seal(vm)
    assert value.descriptors == () and len(value.backing_obligations) == 1
    group = value.backing_obligations[0]
    assert group.descriptor_invocation is None and group.class_id == klass
    assert "allocation-descriptor-not-observed" in group.unresolved
    assert value.references.unresolved == (
        (3, "import-backing-unresolved" if klass == 0x71 else "allocation-backing-unresolved"),
    )


@pytest.mark.parametrize("kind", [1, 2, 4, 5, 9])
@pytest.mark.parametrize("klass", [0x3E, 0x71])
def test_all_known_native_constructor_kinds_keep_memory_backing_unresolved(kind, klass):
    s = Scenario()
    s.root(101)
    seq = s.add(kind, 101, 101, 1001, klass)
    s.free(101)
    value = ownership.replay(s.batch(), EPOCH)
    assert value.unresolved == (
        (seq, "import-backing-unresolved" if klass == 0x71 else "allocation-backing-unresolved"),
    )
    assert len(value.references) == 1 and not value.backend_qualified


def test_failed_allocation_keeps_descriptor_but_does_not_invent_backing_origin():
    vm = VM()
    vm.parents()
    vm.pair(memory(), memory(status=1), command=0x27)
    vm.close_root()
    result = seal(vm)
    assert result.descriptors[0].reference_generation is None
    assert result.backing_obligations == ()
    assert result.references.unresolved


@pytest.mark.parametrize("event", ["share", "opaque", "failed-duplicate"])
def test_uncertain_recipient_does_not_get_cleared_by_native_Root_Free(event):
    vm = aliases(close=False)
    if event == "share":
        vm.pair(struct.pack("<4IHBxI", 303, 3001, 0, 0, 0, 0, 0), command=0x35)
    elif event == "opaque":
        vm.pair(b"", command=0xFF)
    else:
        vm.pair(struct.pack("<7I", 303, 303, 3002, 202, 2001, 0, 1), command=0x34)
    free(vm, 303)
    result = seal(vm)
    group = result.backing_obligations[0]
    assert group.observed_references_at(group.observed_through)
    assert not group.physical_authority and result.references.unresolved


@pytest.mark.parametrize("boundary", [True, -1, 21, 2**64, 1.0, None])
def test_cannot_extend_observation_by_timeout_or_noninteger_boundary(boundary):
    group = seal(aliases()).backing_obligations[0]
    with pytest.raises(DiagnosticError):
        group.observed_references_at(boundary)


def test_same_Raw_rebuild_and_new_epoch_never_adopt_previous_backing_obligations():
    vm = aliases()
    first = seal(vm)
    assert vm.batch().backing_obligations == first.backing_obligations
    next_vm = VM(replace(vm.scope, capture_epoch="00000000-0000-4000-8000-000000000009"))
    root(next_vm, 303)
    duplicate(next_vm, 303, 3001, 202, 2001)
    assert not seal(next_vm).backing_obligations
    group = first.backing_obligations[0]
    with pytest.raises(FrozenInstanceError):
        group.backing_identity_verified = True
    assert type(group).__repr__ is object.__repr__


def test_current_loss_after_obligations_rebuilt_still_rejects(monkeypatch):
    vm = aliases()
    assert vm.seal() == 1
    build = m._obligations
    lost = []

    def changed(*args):
        result = build(*args)
        assert result
        lost.append(True)
        return result

    monkeypatch.setattr(m, "_obligations", changed)
    with pytest.raises(DiagnosticError):
        vm.batch(lambda: replace(vm.scope, source_revision=vm.scope.source_revision + bool(lost)))
