"""BPF CPU/map fixtures and strict decode; never actual GPU/backing authority."""

import struct
from dataclasses import fields, replace
from itertools import product
from types import SimpleNamespace

import pytest
from gpu_platform_agent import rm_allocation_descriptor_program as p
from gpu_platform_agent import rm_allocation_inventory as m
from gpu_platform_agent import rm_dispatch_windows as w
from gpu_platform_agent.gsp_free_diagnostic import DiagnosticError
from test_rm_dispatch_completion import alloc
from test_rm_dispatch_windows import VM as NativeVM

ROOT = 101


@pytest.mark.parametrize("entry", [False, True])
@pytest.mark.parametrize("flags", list(product([False, True], repeat=4)))
def test_descriptor_branches_keep_distinct_signatures_and_copy_precedence(
    monkeypatch, entry, flags
):
    from gpu_platform_agent import (
        rm_firmware_control_program as firmware,
    )
    from gpu_platform_agent import (
        rm_policy_copy_program as copy,
    )
    from gpu_platform_agent import (
        rm_share_policy_program as share,
    )
    from gpu_platform_agent import (
        rm_unix_registration_program as unix,
    )

    def ignore(*args, **kwargs):
        pass

    program = SimpleNamespace(
        **{
            name: ignore
            for name in ("emit", "branch", "map", "address", "read", "constant", "label")
        }
    )
    calls = []
    active, generations = object(), object()

    def unix_branch(owner, phase, descriptor, *, generations):
        calls.append(("unix", owner, phase, descriptor, generations))

    monkeypatch.setattr(unix, "descriptor_branch", unix_branch)
    for name, module in (("firmware", firmware), ("copy", copy), ("share", share)):

        def branch(owner, phase, *, branch_name=name):
            calls.append((branch_name, owner, phase))

        monkeypatch.setattr(module, "descriptor_branch", branch)
    registration, control, policy_copy, share_policy = flags
    p.capture(
        program,
        20,
        entry,
        unix_registration=registration,
        firmware_control=control,
        policy_copy=policy_copy,
        share_policy=share_policy,
        active_fd=active,
        unix_files=generations,
    )
    expected = []
    if registration:
        expected.append(("unix", program, entry, active, generations))
    if control:
        expected.append(("firmware", program, entry))
    if policy_copy:
        expected.append(("copy", program, entry))
    elif share_policy:
        expected.append(("share", program, entry))
    assert calls == expected


def memory(*, pointer=0, limit=16383, fd=-1, status=0, klass=0x3E):
    return struct.pack(
        "<5I4xQQI4xi4x", ROOT, 1001, 1003, klass, 0x40001010, pointer, limit, status, fd
    )


class VM(NativeVM):
    DESCRIPTORS = 0x40000000

    def __init__(self, selected=None):
        super().__init__(selected)
        self.extra_arrays = {20: (self.DESCRIPTORS, p.RECORD_BYTES, w.LIMIT)}
        self.extra_reads = {(24, 16), (48, 4)}
        self.read_stack_limit = -192
        self.write(self.DESCRIPTORS, bytes(p.RECORD_BYTES * w.LIMIT))

    def program(self, kind):
        return w.instructions(17, 18, 19, self.scope, kind, allocation_fd=20)

    def projection(self):
        native = super().projection()
        return dict(
            mode=m.MODE,
            frames=(*native["frames"], self.read(self.DESCRIPTORS, p.RECORD_BYTES * w.LIMIT)),
            status=native["status"],
        )

    def batch(self, current=None):
        return m.decode(self.projection(), self.scope, current=current or (lambda: self.scope))

    def pair(self, before, after=None, **kw):
        self.begin(before, **kw)
        self.end(before if after is None else after, **kw)

    def parents(self):
        self.pair(alloc(obj=0), alloc(obj=ROOT))
        self.pair(alloc(root=ROOT, parent=ROOT, obj=1001, klass=0x80))

    def close_root(self):
        self.pair(struct.pack("<4I", ROOT, 0, ROOT, 0), command=0x29)


def scenario(before=None, after=None):
    vm = VM()
    vm.parents()
    vm.pair(before or memory(), after, command=0x27)
    vm.close_root()
    assert vm.seal() == 1
    return vm


def test_original_slot_descriptor_binds_reference_generation_not_whole_backing():
    vm = scenario()
    value = vm.batch()
    assert len(value.native.calls) == 4 and len(value.descriptors) == 1
    d = value.descriptors[0]
    assert d.invocation == d.reference_generation == (vm.scope.capture_epoch, 3)
    assert d.before.limit == d.after.limit == 16383
    assert not d.before.pointer_present and d.after.fd_state == "absent" and not d.unresolved
    assert d.before.flags == d.after.flags == 0x40001010
    assert value.references.references[-1][-1] == 8  # native Free boundary, NOT physical
    assert all(getattr(value, f.name) is False for f in fields(value) if not f.init)
    assert type(d).__repr__ is object.__repr__


@pytest.mark.parametrize(
    "pointer,fd", [(0, 0), (0xFEDCBA9876543210, -1), (0xFEDCBA9876543210, 321), (0, -2)]
)
def test_pointer_and_FD_values_never_exported_and_presence_never_identity(pointer, fd):
    vm = scenario(memory(pointer=pointer, fd=fd))
    result = vm.batch()
    d = result.descriptors[0]
    assert d.after.pointer_present == bool(pointer)
    assert d.after.fd_state == (
        "absent"
        if fd == -1
        else "unsupported-negative"
        if fd < 0
        else "present-identity-unresolved"
    )
    assert bool(d.unresolved) == bool(pointer or fd != -1)
    raw = b"".join(vm.projection()["frames"])
    if pointer:
        assert struct.pack("<Q", pointer) not in raw
    if fd > 0:
        assert struct.pack("<I", fd) not in raw
    assert not result.backing_identity_verified


def test_different_private_addresses_and_FD_numbers_produce_same_presence_bytes():
    a = scenario(memory(pointer=0xFEDCBA9876543210, fd=321))
    b = scenario(memory(pointer=0xABCDEF9876543210, fd=456))
    assert a.projection() == b.projection()


@pytest.mark.parametrize("limit", [0, 16383, 32767, 2**64 - 1])
def test_actual_output_limit_is_retained_not_assumed_equal_to_request(limit):
    vm = scenario(memory(), memory(limit=limit))
    d = vm.batch().descriptors[0]
    assert d.before.limit == 16383 and d.after.limit == limit
    assert ("unbounded-limit" in d.unresolved) == (limit == 2**64 - 1)


def test_failed_native_allocation_keeps_descriptor_without_adopting_a_reference():
    vm = scenario(memory(), memory(status=1))
    d = vm.batch().descriptors[0]
    assert d.reference_generation is None
    assert {"reference-not-established", "native-call-failed"} <= set(d.unresolved)


def test_no_extra_kernel_reads_for_other_ABIs_and_default_bytecode_is_unchanged():
    vm = VM()
    vm.parents()
    assert not set(vm.reads) & vm.extra_reads
    vm.close_root()
    assert vm.seal() == 1 and not vm.batch().descriptors
    for kind in w.OFFSETS:
        assert w.instructions(17, 18, 19, vm.scope, kind) == w.instructions(
            17, 18, 19, vm.scope, kind, allocation_fd=None
        )
        assert len(vm.program(kind)) // 8 < 512


@pytest.mark.parametrize("offset", [24, 48])
@pytest.mark.parametrize("phase", ["entry", "exit"])
def test_new_descriptor_helper_failure_keeps_original_sticky_Gap(offset, phase):
    vm = VM()
    vm.parents()

    def fail(owner, address, size):
        if address - owner.pointer == offset:
            owner.read_failure = True

    if phase == "entry":
        vm.before_read = fail
    vm.begin(memory(), command=0x27)
    if phase == "exit":
        vm.before_read = fail
        vm.end(memory(), command=0x27)
    vm.read_failure = False
    vm.before_read = None
    vm.seal()
    assert vm.get(vm.STATE + 48) != 0
    with pytest.raises(DiagnosticError):
        vm.batch()


@pytest.mark.parametrize("phase", ["entry", "exit"])
def test_competing_descriptor_publication_CAS_never_becomes_complete_native_inventory(phase):
    vm = VM()
    vm.parents()

    def compete(owner, address, imm):
        if address == vm.DESCRIPTORS + 2 * p.RECORD_BYTES + 56 and imm == 0xF1:
            owner.put(address, 2)

    if phase == "entry":
        vm.before_atomic = compete
    vm.begin(memory(), command=0x27)
    if phase == "exit":
        vm.before_atomic = compete
        vm.end(memory(), command=0x27)
    vm.before_atomic = None
    vm.seal()
    assert vm.get(vm.STATE + 48) != 0
    with pytest.raises(DiagnosticError):
        vm.batch()


@pytest.mark.parametrize("offset,value", [(0, 1), (16, 3), (24, 1), (48, 0), (56, 1)])
def test_missing_partial_or_conflicting_descriptor_does_not_become_inventory(offset, value):
    vm = scenario()
    vm.put(vm.DESCRIPTORS + 2 * p.RECORD_BYTES + offset, value)
    # A finite changed limit IS a legitimate captured value, not corruption.
    if offset in {0, 24}:
        assert vm.batch().descriptors[0].before.limit == (value if offset == 0 else 16383)
    else:
        with pytest.raises(DiagnosticError):
            vm.batch()


@pytest.mark.parametrize("loss", ["scope", "raise"])
def test_source_current_loss_before_or_after_decode_rejects(loss):
    vm = scenario()
    calls = []

    def current():
        calls.append(1)
        if len(calls) > 1:
            if loss == "raise":
                raise OSError("TEST current lost")
            return replace(vm.scope, source_revision=vm.scope.source_revision + 1)
        return vm.scope

    with pytest.raises((DiagnosticError, OSError)):
        vm.batch(current)


@pytest.mark.parametrize("fd", [True, -1, 17, 18, 19, 2**31])
def test_descriptor_map_must_be_a_distinct_owned_FD(fd):
    vm = VM()
    with pytest.raises(ValueError):
        w.instructions(17, 18, 19, vm.scope, "call-entry", allocation_fd=fd)
