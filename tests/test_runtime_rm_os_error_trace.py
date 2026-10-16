"""Closed TEST BPF interpreter/FD ports; NEVER real kernel/return evidence."""

import ctypes as c
import hashlib
import json
import struct
from pathlib import Path
from types import SimpleNamespace

import pytest
import test_runtime_target_driver_trace as prior
from gpu_platform_agent import runtime_rm_os_error_program as program
from gpu_platform_agent import runtime_rm_os_error_trace as m
from gpu_platform_agent import runtime_rm_shared_probe as shared
from gpu_platform_agent import runtime_target_driver_trace as target


class VM(prior.VM):
    def __init__(self):
        super().__init__(rm=True)
        self.diagnostics = {i: 0xD000 + i * 32 for i in range(64)}
        for value in self.diagnostics.values():
            self.put(value, 0)
            self.put(value + 8, 0)
            self.put(value + 16, 0)
        self.missing_diagnostic = False

    def instructions(self, kind):
        return target.instructions(
            17, 18, 19, 77, 4, kind, rm=True, all_rm_blocks=True, rm_error_sites_fd=20
        )

    def rows(self):
        return {
            (program.KINDS[i // 16], program.REASONS[i % 16]): (self.get(p), self.get(p + 8))
            for i, p in self.diagnostics.items()
            if self.get(p)
        }


def test_balanced_original_objects_no_diagnostic_errors_or_authority():
    v = VM()
    v.create()
    v.free()
    assert v.counts[:5] == [1, 1, 1, 1, 0] and v.rows() == {}


@pytest.mark.parametrize("status", [1, 0x51, 0xFFFFFFFF])
def test_public_NV_STATUS_site_does_not_adopt_a_failed_output(status):
    v = VM()
    v.event("create-entry")
    v.event("create-return", status=status)
    assert v.counts[:5] == [1, 0, 0, 0, 1] and not v.objects
    assert v.rows() == {("create-return", "allocation_status_nonzero"): (1, status)}


def test_multiple_statuses_are_bitwise_OR_not_false_exact_last_status():
    v = VM()
    for status in [1, 2]:
        v.event("create-entry", tid=40 + status)
        v.event("create-return", tid=40 + status, status=status)
    assert v.rows() == {("create-return", "allocation_status_nonzero"): (2, 3)}
    assert v.counts[4] == 2


def test_original_failure_frame_remains_latched_and_next_entry_is_not_recovery():
    v = VM()
    v.event("create-entry")
    v.event("create-return", status=0x51)
    v.event("create-entry")
    v.event("create-return")
    assert v.rows() == {
        ("create-entry", "nested_create"): (1, 0),
        ("create-return", "allocation_status_nonzero"): (1, 0x51),
    }
    assert v.counts[4] == 2 and not v.objects


@pytest.mark.parametrize("kind", program.KINDS)
def test_every_generated_OS_guard_classified_and_only_public_status_retained(monkeypatch, kind):
    instances = []
    original = program._ErrorProgram

    class Recording(original):
        def __init__(self, *a):
            super().__init__(*a)
            instances.append(self)

    monkeypatch.setattr(program, "_ErrorProgram", Recording)
    raw = target.instructions(
        17, 18, 19, 77, 4, kind, rm=True, all_rm_blocks=True, rm_error_sites_fd=20
    )
    assert len(raw) // 8 < 512 and len(instances) == 1
    assert all(slot % 16 != 14 for slot in instances[0].sites)
    assert all(
        not status or slot == 23 for slot, (status, helper_errno) in instances[0].sites.items()
    )
    assert all(
        not helper_errno or slot == 27
        for slot, (status, helper_errno) in instances[0].sites.items()
    )


@pytest.mark.parametrize(
    "fault,reason",
    [
        ("nested", "nested_create"),
        ("null", "null_argument"),
        ("thread-full", "thread_insert"),
        ("output-read", "output_read"),
        ("null-output", "null_created_object"),
        ("capacity", "capture_limit"),
        ("object-full", "object_insert"),
        ("object-delete", "object_delete"),
        ("phase", "unexpected_free_phase"),
        ("zero-depth", "zero_return_depth"),
    ],
)
def test_closed_guard_sites_preserve_original_error_and_never_read_private_layout(fault, reason):
    v = VM()
    if fault == "nested":
        v.event("create-entry")
        v.event("create-entry")
    elif fault == "null":
        v.event("create-entry", output=0)
    elif fault == "thread-full":
        v.full = True
        v.event("create-entry")
    elif fault == "zero-depth":
        v.event("create-entry")
        v.put(next(iter(v.threads.values())) + 8, 0)
        v.event("create-return")
    else:
        if fault == "output-read":
            v.read_error = True
        if fault == "object-full":
            v.object_full = True
        if fault == "capacity":
            v.put(0x2018, 1024)
        v.put(0x5000, 0 if fault == "null-output" else 0x6000)
        v.event("create-entry")
        v.event("create-return")
        if fault == "object-delete":
            v.delete_error = True
            v.free()
        if fault == "phase":
            v.event("destroy-entry")
            v.event("destroy-entry", tid=101)
    assert v.counts[4] > 0 and any(key[1] == reason for key in v.rows())
    assert all(
        not value[1]
        for key, value in v.rows().items()
        if key[1] not in {"allocation_status_nonzero", "object_insert"}
    )


def test_nested_selected_free_and_depth_limit_remain_rejections():
    v = VM()
    v.create()
    v.create(tid=42, pointer=0x6100)
    v.event("destroy-entry", target=0x6000, tid=100)
    v.event("destroy-entry", target=0x6100, tid=100)
    assert v.rows()[("destroy-entry", "nested_tracked_free")] == (1, 0)
    w = VM()
    w.event("create-entry")
    frame = next(iter(w.threads.values()))
    w.put(frame + 8, 8)
    w.event("create-entry")
    assert w.rows()[("create-entry", "depth_limit")] == (1, 0)


def test_diagnostic_lookup_failure_cannot_hide_original_error():
    v = VM()
    v.missing_diagnostic = True
    v.event("create-entry", output=0)
    assert v.counts[4] == 1 and v.rows() == {}  # Reader total equality will reject.


@pytest.mark.parametrize("phase", [1, 2])
def test_failed_NOEXIST_insertion_captures_public_EEXIST_and_own_prior_phase(phase):
    v = VM()
    v.create()
    if phase == 2:
        v.event("destroy-entry", pid=99, tid=100, group=999)
    v.event("create-entry", tid=42)
    v.event("create-return", tid=42)
    slot = 16 + program.REASONS.index("object_insert")
    assert v.rows()[("create-return", "object_insert")] == (1, 17)
    assert v.get(v.diagnostics[slot] + 16) == 1 << phase
    assert v.counts[4] == 1 and len(v.objects) == 1


def test_allocation_during_original_free_return_gap_latches_then_cascades_without_adoption():
    v = VM()
    v.create()
    v.event("destroy-entry", pid=99, tid=100, group=999)
    v.event("create-entry", tid=42)
    v.event("create-return", tid=42)
    v.event("destroy-return", pid=99, tid=100, group=999)
    v.event("create-entry", tid=42)
    v.event("create-return", tid=42)
    assert v.rows() == {
        ("create-return", "object_insert"): (1, 17),
        ("create-entry", "nested_create"): (1, 0),
    }
    assert not v.objects and v.counts[4] == 2


def test_NOEXIST_ENOMEM_is_not_reported_as_duplicate_or_prior_phase():
    v = VM()
    v.object_full = True
    v.create()
    slot = 16 + program.REASONS.index("object_insert")
    assert v.rows()[("create-return", "object_insert")] == (1, 12)
    assert v.get(v.diagnostics[slot] + 16) == 0


def test_foreign_creations_unseen_release_and_restarted_empty_maps_not_adopted():
    v = VM()
    v.create(group=78)
    v.free()
    assert v.counts[:5] == [0] * 5 and v.rows() == {}


@pytest.mark.parametrize("kind", program.KINDS)
def test_CFG_no_unreachable_or_jump_into_ldimm_tail(monkeypatch, kind):
    original = target.instructions
    monkeypatch.setattr(
        prior.m,
        "instructions",
        lambda *a, **kw: original(*a, **kw, all_rm_blocks=True, rm_error_sites_fd=20),
    )
    prior.test_no_structurally_unreachable_instructions_or_jump_into_ldimm_tail(True, kind)


@pytest.mark.parametrize(
    "kw",
    [
        dict(rm_error_sites_fd=True),
        dict(rm_error_sites_fd=-1),
        dict(rm_error_sites_fd=17),
        dict(rm_error_sites_fd=2**31),
        dict(rm=False),
        dict(all_rm_blocks=False),
        dict(rm_block_sizes=True),
        dict(rm_dma=True),
    ],
)
def test_explicit_closed_mode_before_native_IO(kw):
    args = dict(rm=True, all_rm_blocks=True, rm_error_sites_fd=20)
    args.update(kw)
    with pytest.raises(ValueError):
        target.instructions(17, 18, 19, 77, 4, "create-entry", **args)


def test_prior_thirty_six_bytecodes_unchanged():
    proof = json.loads(
        (
            Path(__file__).parents[1]
            / "docs/evidence/linux-dmabuf-child-import-v0670-2026-10-16.json"
        ).read_bytes()
    )
    modes = [
        ("RM624", dict(rm=True)),
        ("UVM", dict(rm=False)),
        ("all-RM", dict(rm=True, all_rm_blocks=True)),
        ("sizes", dict(rm=True, all_rm_blocks=True, rm_block_sizes=True)),
        ("callers", dict(rm=True, all_rm_blocks=True, rm_block_sizes=True, rm_block_callers=True)),
        ("rwlock", dict(rm=True, rm_rwlock=True)),
        ("system-pages", dict(rm=True, rm_system_pages=True)),
        ("DMA", dict(rm=True, rm_dma=True)),
        ("DMA-BUF-import", dict(rm=True, rm_dmabuf_import=True)),
    ]
    for name, kw in modes:
        assert [
            hashlib.sha256(target.instructions(17, 18, 19, 77, 4, k, **kw)).hexdigest()
            for k in program.KINDS
        ] == proof["implementation"]["legacy36_bytecode_SHA"][name]


def native(monkeypatch, **kw):
    trace, state = prior.native_backend(monkeypatch, True, **kw)
    trace.__class__ = m.RMOSErrorTrace
    trace.failure_fd = trace._failure_pin = None
    trace.scope_pin = trace._scope()
    previous = trace._bpf

    def bpf(command, raw):
        if command == 0 and struct.unpack("=IIIII", raw) == (2, 4, 24, 64, 0):
            raw = struct.pack("=IIIII", 2, 4, 64, 1, 0)
        if command == 1 and struct.unpack_from("=I", raw)[0] == trace.failure_fd:
            _, _, _, ptr, _ = struct.unpack("=IIQQQ", raw)
            c.memmove(ptr, b"\0" * 24, 24)
            return 0
        return previous(command, raw)

    trace._bpf = bpf
    return trace, state


def test_owned_extra_array_FD_closes_and_total_errors_zero(monkeypatch):
    trace, state = native(monkeypatch)
    with trace:
        assert trace.failures()["errors_accounted"] == 0 and len(trace.coverage()) == 4
    assert len(trace.fds) == 16 and trace.closed and state["closed"] == list(reversed(trace.fds))
    with pytest.raises(ValueError):
        trace.failures()


@pytest.mark.parametrize("step", range(1, 30))
def test_each_partial_setup_closes_only_original_FDs(monkeypatch, step):
    trace, state = native(monkeypatch, fail_at=step)
    with pytest.raises(OSError):
        trace.__enter__()
    assert trace.closed and state["closed"] == list(reversed(trace.fds))


@pytest.fixture
def reader(monkeypatch):
    trace = object.__new__(m.RMOSErrorTrace)
    trace.failure_fd = 20
    trace._fresh = lambda: None
    slot = 16 + program.REASONS.index("allocation_status_nonzero")
    state = SimpleNamespace(rows={slot: (1, 0x51)}, errors=1, reads=0, race=False)

    def sample():
        state.reads += 1
        return dict(
            errors=state.errors + int(state.race and state.reads > 1),
            physical_release_verified=False,
        )

    def bpf(command, raw):
        fd, _, key, ptr, _ = struct.unpack("=IIQQQ", raw)
        assert command == 1 and fd == 20
        slot = c.c_uint32.from_address(key).value
        row = state.rows.get(slot, (0, 0))
        c.memmove(ptr, struct.pack("=QQQ", *(row if len(row) == 3 else (*row, 0))), 24)

    trace.sample = sample
    trace._bpf = bpf
    return trace, state


def test_error_partition_public_status_is_not_release_authority(reader):
    trace, s = reader
    r = trace.failures()
    assert r["errors_accounted"] == 1 and r["error_sites"] == [
        dict(
            phase="create-return",
            reason="allocation_status_nonzero",
            count=1,
            public_NV_STATUS_bitwise_OR=0x51,
            single_status_exact=True,
        )
    ]
    assert not r["physical_release_or_accounting_or_execution_authority"]


@pytest.mark.parametrize("count,mask", [(1, 0), (1, 2), (1, 4), (1, 8), (2, 6)])
def test_public_helper_errno_and_prior_owned_phase_mask_remain_diagnostic(reader, count, mask):
    trace, s = reader
    s.rows = {27: (count, 17, mask)}
    s.errors = count
    row = trace.failures()["error_sites"][0]
    assert row == dict(
        phase="create-return",
        reason="object_insert",
        count=count,
        public_BPF_errno_bitwise_OR=17,
        single_errno_exact=count == 1,
        prior_owned_phase_mask=mask,
    )


@pytest.mark.parametrize("row", [(1, 0, 4), (1, 4096, 4), (0, 0, 4), (1, 17, 1), (1, 17, 16)])
def test_unknown_helper_code_or_unbounded_phase_cannot_be_reported(reader, row):
    trace, s = reader
    s.rows = {27: row}
    s.errors = row[0]
    with pytest.raises(ValueError):
        trace.failures()


@pytest.mark.parametrize(
    "fault",
    [
        "mismatch",
        "race",
        "reserved",
        "foreign-status",
        "or-without-error",
        "overflow",
        "wide-status",
        "zero-status",
    ],
)
def test_missing_corrupt_racing_sidecar_never_qualified(reader, fault):
    trace, s = reader
    if fault == "mismatch":
        s.errors = 2
    if fault == "race":
        s.race = True
    if fault == "reserved":
        s.rows = {15: (1, 0)}
    if fault == "foreign-status":
        s.rows = {0: (1, 0x51)}
    if fault == "or-without-error":
        s.rows = {23: (0, 1)}
    if fault == "overflow":
        s.rows = {23: (2**63, 0)}
    if fault == "wide-status":
        s.rows = {23: (1, 2**32)}
    if fault == "zero-status":
        s.rows = {23: (1, 0)}
    with pytest.raises(ValueError):
        trace.failures()


@pytest.mark.parametrize("value", [None, 0, 1, "yes", {}])
def test_probe_mode_requires_explicit_boolean_before_context(monkeypatch, value):
    monkeypatch.setattr(shared, "_context", lambda *a, **kw: pytest.fail("no native IO"))
    with pytest.raises(ValueError):
        shared.probe(
            boot_id="TEST", gpu_uuid="TEST", current=lambda: None, observe_os_failures=value
        )


@pytest.mark.parametrize(
    "fault",
    [
        "none",
        "pending",
        "current",
        "source-free",
        "last-free",
        "close-gpu",
        "close-control",
        "trace-enter1",
        "trace-enter2",
        "sample4",
        "coverage",
        "os-error-sites",
    ],
)
def test_same_original_probe_guard_and_cleanup_with_opt_in(monkeypatch, fault):
    from test_runtime_rm_shared_probe import (
        test_whole_own_probe_partial_failure_closes_each_root_and_fd_once as run,
    )

    run(monkeypatch, fault, False, observe_os_failures=True)
