"""TEST packed-generation CAS/history, not physical GPU return or authority."""

import ctypes as c
import hashlib
import json
import struct
from types import SimpleNamespace

import pytest
import test_runtime_rm_generation_trace as prior
from gpu_platform_agent import runtime_rm_retirement_trace as m
from gpu_platform_agent import runtime_target_driver_trace as target

LINK = (21, 19, 23, 24, 17)


class VM(prior.VM):
    def __init__(self):
        super().__init__()
        self.retirement = True
        self.linked_tables = {
            18: (self.threads, 32),
            19: (self.objects, 8),
            24: (self.rw_threads, 32),
        }
        self.test_arrays = {23: {i: 0x10000 + i * 32 for i in range(1025)}}
        for p in self.test_arrays[23].values():
            for off in (0, 8, 16):
                self.put(p + off, 0)

    def instructions(self, kind):
        if self.role == "OS":
            return target.instructions(
                17,
                18,
                19,
                77,
                4,
                kind,
                rm=True,
                all_rm_blocks=True,
                rm_error_sites_fd=20,
                rm_retirement=LINK,
            )
        return target.instructions(
            26, 24, 19, 77, 4, kind, rm=True, rm_rwlock=True, rm_retirement=LINK
        )

    def history(self, token):
        p = self.test_arrays[23][token]
        return tuple(self.get(p + off) for off in (0, 8, 16))

    def history_tuple(self):
        return [self.history(i) for i in range(1, self.get(0xF000) + 1)]


def test_regular_public_free_retains_row_and_reuse_has_new_generation_not_new_pointer():
    v = VM()
    v.create()
    assert v.history(1) == (0x6000, 17, 3)
    v.free()
    assert v.get(v.objects[0x6000]) == 19 and v.history(1) == (0x6000, 17, 27)
    original = v.history(1)
    v.create(tid=42)
    assert v.get(v.objects[0x6000]) == 33 and v.history(2) == (0x6000, 33, 3)
    v.free(tid=101)
    assert v.history(1) == original and v.history(2) == (0x6000, 33, 27)
    assert v.counts[:5] == [2, 2, 2, 2, 0] and len(v.objects) == 1


def test_typed_positive_free_corrects_OS_metadata_on_RETURN_only_and_preserves_history():
    v = VM()
    v.allocate()
    assert v.history(1) == (0x6000, 25, 7)
    v.rw("destroy-entry", pid=99, tid=100, group=999)
    assert v.get(v.objects[0x6000]) == 26 and v.counts[:5] == [1, 1, 1, 0, 0]
    v.rw("destroy-return", pid=99, tid=100, group=999)
    assert v.get(v.objects[0x6000]) == 27 and v.history(1) == (0x6000, 25, 31)
    assert v.counts[:5] == [1, 1, 1, 1, 0] and v.get(0x2130) == 0
    v.allocate(tid=42)
    v.destroy(tid=101)
    assert v.history_tuple() == [(0x6000, 25, 31), (0x6000, 41, 31)]
    assert v.counts[:5] == [2, 2, 2, 2, 0]


@pytest.mark.parametrize("typed", [False, True])
@pytest.mark.parametrize("phase", [1, 2])
def test_reuse_of_live_or_free_inflight_generation_remains_error_and_failed_attempt_retained(
    typed, phase
):
    v = VM()
    v.allocate() if typed else v.create()
    if phase == 2:
        if typed:
            v.rw("destroy-entry", pid=99, tid=100, group=999)
        else:
            v.event("destroy-entry", pid=99, tid=100, group=999)
    old = v.get(v.objects[0x6000])
    v.create(tid=42)
    assert v.counts[4] == 1 and v.get(v.objects[0x6000]) == old
    assert v.history(2) == (0x6000, 33, 1)  # failed publication never erased/relabelled


@pytest.mark.parametrize("typed", [False, True])
def test_late_old_free_return_cannot_complete_new_generation(typed):
    v = VM()
    v.allocate() if typed else v.create()
    callback = v.rw if typed else v.event
    frames = v.rw_threads if typed else v.threads
    callback("destroy-entry", pid=99, tid=100, group=999)
    frame_key = next(k for k in frames if k == 99 << 32 | 100)
    old_frame = frames[frame_key]
    callback("destroy-return", pid=99, tid=100, group=999)
    v.create(tid=42)
    current_stamp, row = v.get(v.objects[0x6000]), v.history(2)
    frames[frame_key] = old_frame  # TEST delayed original frame, never fresh lookup adoption
    callback("destroy-return", pid=99, tid=100, group=999)
    assert v.get(v.objects[0x6000]) == current_stamp and v.history(2) == row
    assert (v.get(0x2130) if typed else v.counts[4]) == 1


def test_retired_phase_without_positive_history_cannot_be_reused():
    v = VM()
    v.create()
    v.put(v.objects[0x6000], 19)
    v.create(tid=42)
    assert v.counts[4] == 1 and v.history(1) == (0x6000, 17, 3)


def test_lookup_then_CAS_losing_to_another_generation_does_not_overwrite_or_retry():
    v = VM()
    v.create()
    v.free()
    master = v.objects[0x6000]

    def race(address, off):
        if address == master and off == 0:
            v.put(master, 49)  # TEST simultaneous winner

    v.before_atomic = race
    v.create(tid=42)
    assert v.get(master) == 49 and v.counts[4] == 1 and v.history(2)[2] == 1


@pytest.mark.parametrize("mutation", ["identity", "generation", "flags"])
def test_changed_history_rejects_positive_free_without_clearing_error(mutation):
    v = VM()
    v.allocate()
    slot = v.test_arrays[23][1]
    v.put(slot + {"identity": 0, "generation": 8, "flags": 16}[mutation], 999)
    v.destroy()
    assert v.get(0x2130) > 0 and v.get(v.objects[0x6000]) == 25


def test_foreign_creation_or_empty_restart_not_adopted():
    v = VM()
    v.create(group=78)
    v.free()
    assert not v.objects and v.get(0xF000) == 0 and v.counts[:5] == [0] * 5
    w = VM()
    w.destroy()
    assert not w.objects and w.history_tuple() == []


def test_missing_typed_return_does_not_retire_at_entry_or_timeout():
    v = VM()
    v.allocate()
    v.rw("destroy-entry", pid=99, tid=100, group=999)
    assert v.history(1)[2] == 15 and v.counts[3] == 0
    assert v.get(v.objects[0x6000]) == 26


@pytest.mark.parametrize(
    "bad",
    [
        [],
        True,
        (21, 19, 23, 24),
        (21, 19, 23, 24, 18),
        (21, 19, 23, 23, 17),
        (21, 19, 23, 24, True),
    ],
)
def test_closed_tuple_validation_before_native_IO(bad):
    with pytest.raises(ValueError):
        target.instructions(
            17,
            18,
            19,
            77,
            4,
            "create-entry",
            rm=True,
            all_rm_blocks=True,
            rm_error_sites_fd=20,
            rm_retirement=bad,
        )


def test_prior_forty_bytecodes_remain_unchanged():
    prior.test_existing_forty_bytecode_hashes_preserved()


def test_previous_generation_eight_bytecode_SHA_unchanged():
    expected = {
        "OS": [
            "53a2b30c7638ef38a54139b447bd5b09cd86a0c596bbd04c98577b7f9b55d115",
            "9f9db8e5a34e0100cde549a5f4c0cf31510daf8529aef74ce2fc18ef870b7d63",
            "434d944ddf66f6a4dfcc2a4e2a8f3f3981839a899f34bd5e0e72359adbe3f380",
            "f2f3181533a84c7d9bf6670d28d2a974758f9533c23837b27b6a3cb62c1e7773",
        ],
        "RW": [
            "e8cc4bb884494529873f241c884f47d26f53f9e3982b1dc78d5c69868413d6f2",
            "8577613be972c215fc486d426156023823aed6942c2d12cb589641e85fe0bc6b",
            "2c752552a437ab54d1f0266fa6f06df707c00839205ba7f4fcd59682ddcb5ca8",
            "48c1f659f30e8893631ceef2fbd8e06002830a026faf45ddbf328cd8f99e000c",
        ],
    }
    for role, fds, flags in (
        ("OS", (17, 18, 19), dict(all_rm_blocks=True, rm_error_sites_fd=20)),
        ("RW", (26, 24, 23), dict(rm_rwlock=True)),
    ):
        hashes = [
            hashlib.sha256(
                target.instructions(*fds, 77, 4, k, rm=True, rm_rw_link=(21, 19, 23, 24), **flags)
            ).hexdigest()
            for k in prior.KINDS
        ]
        assert hashes == expected[role]  # pinned to reviewed 8d71f97, not recalculated fixture


@pytest.mark.parametrize("role", ["OS", "RW"])
@pytest.mark.parametrize("kind", prior.KINDS)
def test_closed_CFG_no_unreachable_instructions_or_ldimm_tail_jumps(role, kind):
    v = VM()
    v.role = role
    raw = v.instructions(kind)
    n = len(raw) // 8
    starts, i = set(), 0
    while i < n:
        starts.add(i)
        i += 2 if raw[i * 8] == 0x18 else 1
    pending, seen = [0], set()
    while pending:
        i = pending.pop()
        assert i in starts
        if i in seen:
            continue
        seen.add(i)
        op, _, off, _ = struct.unpack_from("=BBhi", raw, i * 8)
        if op == 0x95:
            continue
        if op in {0x05, 0x15, 0x55, 0x5D, 0x35}:
            pending.append(i + 1 + off)
        if op != 0x05:
            pending.append(i + (2 if op == 0x18 else 1))
    assert seen == starts


def reader(v):
    trace = object.__new__(m.RMRetirementTrace)
    trace.os_blocks = SimpleNamespace(link_pin=LINK[:4])
    trace.sample = lambda: dict(
        zip(
            ["created_entries", "created_returns", "destroy_entries", "destroy_returns", "errors"],
            v.counts[:5],
            strict=True,
        ),
        captured_blocks=v.get(0x2008),
    )
    trace.locks = SimpleNamespace(
        sample=lambda: dict(
            zip(
                [
                    "created_entries",
                    "created_returns",
                    "destroy_entries",
                    "destroy_returns",
                    "errors",
                ],
                [v.get(0x2100 + i) for i in (16, 24, 32, 40, 48)],
                strict=True,
            ),
            captured_blocks=v.get(0x2108),
        )
    )

    def read(fd, key, size):
        if fd == 21:
            return (v.get(0xF000),)
        if fd == 23:
            return v.history(key.value)
        assert fd == 19
        return (v.get(v.objects[key.value]),)

    def nextkey(previous):
        keys = sorted(v.objects)
        return next((k for k in keys if previous is None or k > previous), None)

    trace._read = read
    trace.os_blocks._next_key = nextkey
    return trace


def test_retained_all_generations_history_matches_corrected_OS_and_RW_counters():
    v = VM()
    v.allocate()
    v.destroy()
    v.create(tid=42)
    v.free(tid=101)
    r = reader(v).history()
    assert (
        r["generations"] == 2
        and r["retained_address_rows"] == 1
        and r["retained_prior_generations"] == 1
    )
    assert r["positive_ordinary_free_returns"] == r["positive_RW_free_returns"] == 1
    assert r["pending_generations"] == 0 and r["metadata_history_verified"]
    assert r["whole_GPU_or_fence_or_accounting_or_execution_authority"] is False
    assert "pointer" not in json.dumps(r) and "stamp" not in json.dumps(r)


@pytest.mark.parametrize(
    "fault",
    [
        "pending-old",
        "wrong-latest",
        "missing-address",
        "wrong-token",
        "extra-terminal",
        "RW-error",
        "OS-error",
    ],
)
def test_partial_or_changed_history_cannot_be_promoted_to_verified(fault):
    v = VM()
    v.allocate()
    v.destroy()
    v.create(tid=42)
    v.free(tid=101)
    if fault == "pending-old":
        v.put(v.test_arrays[23][1] + 16, 7)
    elif fault == "wrong-latest":
        v.put(v.objects[0x6000], 17)
    elif fault == "missing-address":
        v.objects.clear()
    elif fault == "wrong-token":
        v.put(v.test_arrays[23][2] + 8, 17)
    elif fault == "extra-terminal":
        v.put(0x2028, 1)
    elif fault == "RW-error":
        v.put(0x2130, 1)
    else:
        v.put(0x2030, 1)
    with pytest.raises(ValueError):
        reader(v).history()


def native(monkeypatch, **kw):
    trace, state, _ = prior.native(monkeypatch, **kw)
    trace.__class__ = m.RMRetirementTrace
    trace.os_blocks.__class__ = m._RetirementOS
    trace.os_blocks.scope_pin = trace.os_blocks._scope()
    original_bpf, libc = trace.os_blocks._bpf, trace.os_blocks.libc
    rw_type = m._RetirementRW

    def bpf(command, raw):
        if command == 0:
            shape = struct.unpack("=IIIII", raw)
            aliases = {
                (1, 8, 8, 1024, 0): (1, 8, 16, 1024, 0),
                (2, 4, 24, 1025, 0): (2, 4, 8, 1, 0),
                (2, 4, 24, 64, 0): (2, 4, 32, 64, 0),
            }
            raw = struct.pack("=IIIII", *aliases.get(shape, shape))
        if command == 1:
            fd, _, _, ptr, _ = struct.unpack("=IIQQQ", raw)
            if fd == trace.os_blocks.failure_fd:
                c.memmove(ptr, b"\0" * 24, 24)
                return 0
            if trace.os_blocks.link_pin is not None and fd in trace.os_blocks.link_pin[:3]:
                size = 24 if fd == trace.os_blocks.link_pin[2] else 8
                c.memmove(ptr, b"\0" * size, size)
                return 0
        return original_bpf(command, raw)

    class RW(rw_type):
        def __init__(self, *args):
            super().__init__(*args)
            self._bpf, self.libc = bpf, libc

    monkeypatch.setattr(m.RMRetirementTrace, "RW_TYPE", RW)
    trace.os_blocks._bpf = bpf
    trace.os_blocks._next_key = lambda previous: None
    return trace, state


def test_composite_shared_map_owner_32_FDs_history_empty_and_single_close(monkeypatch):
    trace, state = native(monkeypatch)
    with trace:
        assert len(state["ops"]) == 58  # exact closed TEST setup/initial-coverage port
        assert len(trace.coverage()) == 8
        r = trace.failures()
        assert r["generation_history_verified"] and r["generation_history"]["generations"] == 0
        assert r["physical_release_or_accounting_or_execution_authority"] is False
        assert len(trace.os_blocks.fds) == 19 and len(trace.locks.fds) == 13
    expected = list(reversed(trace.locks.fds)) + list(reversed(trace.os_blocks.fds))
    assert trace.closed and state["closed"] == expected and len(set(expected)) == 32
    with pytest.raises(ValueError):
        trace.__enter__()
    with pytest.raises(ValueError):
        trace.failures()


@pytest.mark.parametrize("step", range(1, 59))
def test_each_partial_map_hook_and_late_coverage_failure_closes_original_FDs(monkeypatch, step):
    trace, state = native(monkeypatch, fail_at=step)
    with pytest.raises(OSError):
        trace.__enter__()
    expected = ([] if trace.locks is None else list(reversed(trace.locks.fds))) + list(
        reversed(trace.os_blocks.fds)
    )
    assert trace.closed and state["closed"] == expected and len(set(expected)) == len(expected)


@pytest.mark.parametrize("flag", [None, 0, 1, "yes"])
def test_closed_opt_in_and_original_guards_before_IO(flag):
    with pytest.raises(ValueError):
        prior.prior.shared.probe(
            boot_id="invalid",
            gpu_uuid="invalid",
            current=lambda: None,
            observe_os_failures=True,
            correct_rw_lifecycle=flag,
        )


def test_correction_cannot_mix_with_diagnostic_or_skip_error_guard():
    for options in ({}, dict(observe_rw_generation=True, observe_os_failures=True)):
        with pytest.raises(ValueError):
            prior.prior.shared.probe(
                boot_id="invalid",
                gpu_uuid="invalid",
                current=lambda: None,
                correct_rw_lifecycle=True,
                **options,
            )


@pytest.mark.parametrize(
    "fault",
    ["status", "output-read", "null-output", "counter-limit", "object-full", "history-claimed"],
)
def test_failed_publication_or_capture_never_counts_success_and_latches_error(fault):
    v = VM()
    if fault == "counter-limit":
        v.put(0xF000, 1024)
    if fault == "object-full":
        v.object_full = True
    if fault == "history-claimed":
        v.put(v.test_arrays[23][1] + 16, 1)
    if fault == "output-read":
        v.read_error = True
    v.put(0x5000, 0 if fault == "null-output" else 0x6000)
    v.event("create-entry")
    v.event("create-return", status=17 if fault == "status" else 0)
    assert v.counts[4] == 1 and not v.objects
    v.event("create-entry")
    assert v.counts[4] == 2  # failure is not erased by the next attempt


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
        "errors5",
    ],
)
def test_original_probe_guards_and_cleanup_with_explicit_correction_and_unverified_history_denial(
    monkeypatch, fault
):
    from gpu_platform_agent import runtime_rm_os_error_trace as error_module
    from gpu_platform_agent import runtime_rm_shared_probe as shared
    from test_runtime_rm_shared_probe import (
        test_whole_own_probe_partial_failure_closes_each_root_and_fd_once as run,
    )

    original = shared.probe

    def probe(**kw):
        return original(**kw, correct_rw_lifecycle=True)

    def factory(*args):
        t = error_module.RMOSErrorTrace(*args)
        original_failures = t.failures
        t.failures = lambda: {
            **original_failures(),
            "generation_history_verified": fault != "errors5",
        }
        return t

    monkeypatch.setattr(shared, "probe", probe)
    monkeypatch.setattr(m, "RMRetirementTrace", factory)
    run(monkeypatch, fault, False, observe_os_failures=True)
