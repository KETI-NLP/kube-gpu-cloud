"""TEST generation-bound public OS/RW callbacks, never real GPU facts."""

import ctypes as c
import hashlib
import json
import struct
from io import StringIO
from pathlib import Path
from types import SimpleNamespace

import pytest
import test_runtime_rm_os_error_trace as prior
from gpu_platform_agent import runtime_rm_generation_trace as m
from gpu_platform_agent import runtime_target_driver_trace as target

KINDS = prior.program.KINDS
LINK = (21, 19, 23, 24)


class VM(prior.VM):
    def __init__(self):
        super().__init__()
        self.rw_objects, self.rw_threads = {}, {}
        self.linked_tables = {
            18: (self.threads, 24),
            19: (self.objects, 16),
            23: (self.rw_objects, 16),
            24: (self.rw_threads, 32),
        }
        self.put(0xF000, 0)
        for offset in range(0, 64, 8):
            self.put(0x2100 + offset, 0)
        self.role = "OS"
        for p in self.diagnostics.values():
            self.put(p + 24, 0)

    def instructions(self, kind):
        kw = dict(rm=True, rm_rw_link=LINK)
        if self.role == "OS":
            return target.instructions(
                17, 18, 19, 77, 4, kind, all_rm_blocks=True, rm_error_sites_fd=20, **kw
            )
        return target.instructions(26, 24, 23, 77, 4, kind, rm_rwlock=True, **kw)

    def rw(self, kind, **kw):
        self.role = "RW"
        try:
            self.event(kind, **kw)
        finally:
            self.role = "OS"

    def allocate(self, pointer=0x6000, tid=41):
        self.rw("create-entry", tid=tid)
        self.create(tid=tid, pointer=pointer)
        self.rw("create-return", tid=tid, status=pointer)

    def destroy(self, pointer=0x6000, tid=100):
        self.rw("destroy-entry", pid=99, tid=tid, group=999, target=pointer)
        self.rw("destroy-return", pid=99, tid=tid, group=999)

    def collision(self, tid=42):
        self.create(tid=tid)
        return self.get(self.diagnostics[27] + 24)


def test_successful_publication_same_frame_same_generation_positive_free_then_collision():
    v = VM()
    v.allocate()
    assert v.get(v.objects[0x6000] + 8) == v.get(v.rw_objects[0x6000] + 8) == 1
    assert not v.rw_threads
    v.destroy()
    assert v.get(v.rw_objects[0x6000]) == 3
    assert v.collision() == 1
    assert v.counts[:5] == [2, 1, 0, 0, 1] and len(v.objects) == 1
    assert v.rows() == {("create-return", "object_insert"): (1, 17)}
    assert v.get(0xF000) == 2  # failed attempt consumes token, never reuses old one


@pytest.mark.parametrize("phase", [1, 2, 3])
@pytest.mark.parametrize("same_token", [True, False])
def test_key_match_alone_or_free_entry_not_positive_same_generation(phase, same_token):
    v = VM()
    v.allocate()
    v.put(v.rw_objects[0x6000], phase)
    if not same_token:
        v.put(v.rw_objects[0x6000] + 8, 999)
    assert v.collision() == int(phase == 3 and same_token)
    assert v.counts[4] == 1  # correlation NEVER clears original guard


def test_failed_OS_publication_inside_new_RW_frame_cannot_adopt_old_row():
    v = VM()
    v.allocate()
    v.destroy()
    v.rw("create-entry", tid=42)
    assert v.collision() == 1
    v.rw("create-return", tid=42, status=0x6000)
    assert v.get(0x2130) == 1 and len(v.rw_objects) == 1
    assert v.get(v.rw_objects[0x6000] + 8) == 1


@pytest.mark.parametrize(
    "fault",
    [
        "missing-OS",
        "foreign-OS",
        "wrong-thread",
        "wrong-output",
        "zero-token",
        "changed-token",
        "changed-phase",
        "duplicate-output",
    ],
)
def test_incomplete_original_pairing_never_publishes_RW_generation(fault):
    v = VM()
    v.rw("create-entry")
    if fault not in {"missing-OS", "foreign-OS"}:
        v.create(tid=42 if fault == "wrong-thread" else 41)
    if fault == "foreign-OS":
        v.create(group=78)
    if fault == "zero-token":
        v.put(next(iter(v.rw_threads.values())) + 24, 0)
    if fault == "changed-token":
        v.put(v.objects[0x6000] + 8, 2)
    if fault == "changed-phase":
        v.put(v.objects[0x6000], 2)
    if fault == "duplicate-output":
        v.create(pointer=0x7000)
    v.rw("create-return", status=0x7000 if fault == "wrong-output" else 0x6000)
    assert v.get(0x2130) > 0 or v.counts[4] > 0
    if fault != "duplicate-output":
        assert not v.rw_objects
    else:
        assert v.counts[4] > 0  # even a later original output cannot qualify whole trace


def test_foreign_or_restarted_observer_cannot_inherit_publication():
    v = VM()
    v.allocate()
    v.destroy()
    fresh = VM()
    fresh.destroy()
    fresh.create()
    assert not fresh.rw_objects and fresh.get(fresh.diagnostics[27] + 24) == 0
    assert not fresh.rows()


def test_interleaved_original_threads_get_unique_atomic_tokens():
    v = VM()
    for tid in (41, 42):
        v.rw("create-entry", tid=tid)
        v.event("create-entry", tid=tid)
    for tid in (42, 41):
        pointer = 0x6000 + tid
        v.put(0x5000, pointer)
        v.event("create-return", tid=tid)
        v.rw("create-return", tid=tid, status=pointer)
    assert {v.get(a + 8) for a in v.rw_objects.values()} == {1, 2}
    for tid in (41, 42):
        v.destroy(0x6000 + tid, tid=tid + 100)
    assert v.get(0x2130) == 0 and v.get(0x2128) == 2


def test_counter_exhaustion_and_map_full_do_not_reuse_or_retry():
    v = VM()
    v.put(0xF000, 1024)
    v.allocate()
    assert v.counts[4] > 0 and not v.objects and not v.rw_objects
    w = VM()
    w.object_full = True
    w.allocate()
    assert w.counts[4] == 1 and w.get(0x2130) == 1
    assert not w.objects and not w.rw_objects


@pytest.mark.parametrize("mutation", ["token", "phase", "removed"])
def test_OS_row_changes_between_typed_lookup_and_confirmation_do_not_match(mutation):
    v = VM()
    v.allocate()
    v.destroy()
    rw_reads = 0

    def before_lookup(fd):
        nonlocal rw_reads
        if fd == 23:
            rw_reads += 1
            if mutation == "removed":
                del v.objects[0x6000]
            elif mutation == "phase":
                v.put(v.objects[0x6000], 2)
            else:
                v.put(v.objects[0x6000] + 8, 9)

    v.before_linked_lookup = before_lookup
    assert v.collision() == 0 and rw_reads == 1 and v.counts[4] == 1


def test_multiple_failed_insertions_are_counted_not_last_writer_or_relabelled():
    v = VM()
    v.allocate()
    v.destroy()
    assert v.collision(tid=42) == 1
    assert v.collision(tid=43) == 2
    assert v.rows() == {("create-return", "object_insert"): (2, 17)}
    assert v.get(0xF000) == 3 and v.counts[4] == 2


@pytest.mark.parametrize("flag", [None, 0, 1, "yes"])
def test_opt_in_is_explicit_bool_before_any_host_or_device_IO(flag):
    with pytest.raises(ValueError):
        prior.shared.probe(
            boot_id="invalid",
            gpu_uuid="invalid",
            current=lambda: None,
            observe_os_failures=True,
            observe_rw_generation=flag,
        )


def test_generation_opt_in_cannot_replace_original_error_guard():
    with pytest.raises(ValueError):
        prior.shared.probe(
            boot_id="invalid", gpu_uuid="invalid", current=lambda: None, observe_rw_generation=True
        )


@pytest.mark.parametrize(
    "bad",
    [
        True,
        [],
        (21, 19, 23),
        (21, 19, 23, 23),
        (21, 19, 23, True),
        (21, 19, 23, -1),
        (17, 19, 23, 24),
    ],
)
def test_closed_shared_map_tuple_validation_before_IO(bad):
    with pytest.raises(ValueError):
        target.instructions(
            17,
            18,
            19,
            77,
            4,
            KINDS[0],
            rm=True,
            all_rm_blocks=True,
            rm_error_sites_fd=20,
            rm_rw_link=bad,
        )


def test_existing_forty_bytecode_hashes_preserved():
    prior.test_prior_thirty_six_bytecodes_unchanged()
    proof = json.loads(
        (
            Path(__file__).parents[1] / "docs/evidence/rm-os-error-provenance-v0671-2026-10-16.json"
        ).read_bytes()
    )
    hashes = [hashlib.sha256(prior.VM().instructions(k)).hexdigest() for k in KINDS]
    assert hashes == proof["implementation"]["new_OS_error_four_bytecode_SHA"]


@pytest.mark.parametrize("role", ["OS", "RW"])
@pytest.mark.parametrize("kind", KINDS)
def test_all_generated_instructions_have_closed_CFG(role, kind):
    v = VM()
    v.role = role
    raw = v.instructions(kind)
    assert len(raw) // 8 < (512 if role == "OS" else 256)
    tails = {i + 1 for i in range(len(raw) // 8) if raw[i * 8] == 0x18}
    for i in range(len(raw) // 8):
        op, _, off, _ = struct.unpack_from("=BBhi", raw, i * 8)
        if op in {0x05, 0x15, 0x55, 0x5D, 0x35}:
            assert 0 <= i + 1 + off < len(raw) // 8 and i + 1 + off not in tails


def test_linked_reader_rejects_more_matches_than_errors_or_wrong_site():
    trace = object.__new__(m._OS)
    assert trace.extra_failure(struct.pack("=QQQQ", 1, 17, 2, 1), 1, True) == {
        "post_failure_token_linked_positive_RW_free": 1
    }
    for count, helper, linked in ((1, True, 2), (0, True, 1), (1, False, 1)):
        with pytest.raises(ValueError):
            trace.extra_failure(struct.pack("=QQQQ", count, 17, 2, linked), count, helper)


def native(monkeypatch, **kw):
    template, state = prior.prior.native_backend(monkeypatch, True, **kw)
    shapes = {}
    original_bpf, original_syscall = template._bpf, template.libc.syscall
    original_rw = m._RW
    trace = m.RMGenerationTrace(lambda: None, 77, 4)

    def bpf(command, raw):
        if command == 0:
            shape = struct.unpack("=IIIII", raw)
            assert shape in {
                (2, 4, 8, 1, 0),
                (1, 8, 16, 1024, 0),
                (1, 8, 32, 64, 0),
                (2, 4, 64, 1, 0),
                (1, 8, 24, 64, 0),
                (2, 4, 32, 64, 0),
            }
            fd = original_bpf(command, struct.pack("=IIIII", 2, 4, 64, 1, 0))
            shapes[fd] = shape
            return fd
        if command == 1 and struct.unpack_from("=I", raw)[0] == trace.os_blocks.failure_fd:
            _, _, _, ptr, _ = struct.unpack("=IIQQQ", raw)
            c.memmove(ptr, b"\0" * 32, 32)
            return 0
        return original_bpf(command, raw)

    def syscall(*args):
        raw = c.string_at(args[1], 128)
        name = c.string_at(struct.unpack_from("=Q", raw, 56)[0])
        create, destroy = (
            (b"os_alloc_rwlock\0", b"os_free_rwlock\0")
            if b"rwlock" in name
            else (b"os_alloc_mem\0", b"os_free_mem\0")
        )
        monkeypatch.setattr(prior.prior.original_tests.m, "CREATE", create)
        monkeypatch.setattr(prior.prior.original_tests.m, "DESTROY", destroy)
        return original_syscall(*args)

    def bind(obj):
        obj._bpf = bpf
        obj.libc = SimpleNamespace(syscall=syscall)
        return obj

    def rw(*args):
        return bind(original_rw(*args))

    class Path(prior.prior.original_tests.m.Path):
        def open(self):
            return StringIO(
                "os_alloc_mem [nvidia]\nos_free_mem [nvidia]\nos_alloc_rwlock [nvidia]\nos_free_rwlock [nvidia]\n"
            )

    monkeypatch.setattr(prior.prior.original_tests.m, "Path", Path)
    monkeypatch.setattr(m, "_RW", rw)
    bind(trace.os_blocks)
    return trace, state, shapes


def test_composite_owns_shared_maps_once_and_32_FDs_close_in_owner_order(monkeypatch):
    trace, state, shapes = native(monkeypatch)
    with trace:
        assert len(trace.coverage()) == 8
        r = trace.failures()
        assert r["errors_accounted"] == 0 and r["RW_counter_guards_clean"]
        assert r["generation_link_is_whole_GPU_return_or_authority"] is False
        assert len(trace.os_blocks.fds) == 19 and len(trace.locks.fds) == 13
        assert not set(trace.os_blocks.fds) & set(trace.locks.fds)
        assert shapes[trace.os_blocks.link[0]] == (2, 4, 8, 1, 0)
    expected = list(reversed(trace.locks.fds)) + list(reversed(trace.os_blocks.fds))
    assert trace.closed and state["closed"] == expected and len(set(expected)) == 32
    with pytest.raises(ValueError):
        trace.__enter__()
    with pytest.raises(ValueError):
        trace.failures()


@pytest.mark.parametrize("step", range(1, 59))
def test_each_partial_prepare_map_hook_or_second_trace_failure_closes_original_FDs(
    monkeypatch, step
):
    trace, state, _ = native(monkeypatch, fail_at=step)
    with pytest.raises(OSError):
        trace.__enter__()
    expected = ([] if trace.locks is None else list(reversed(trace.locks.fds))) + list(
        reversed(trace.os_blocks.fds)
    )
    assert trace.closed and state["closed"] == expected and len(expected) == len(set(expected))


@pytest.mark.parametrize("fault", ["recursion", "probe-miss", "cookie", "foreign-prog"])
def test_either_original_hook_coverage_error_remains_denial(monkeypatch, fault):
    trace, state, _ = native(monkeypatch)
    with trace:
        state["fault"] = fault
        with pytest.raises(ValueError):
            trace.coverage()


@pytest.mark.parametrize("role", ["OS", "RW"])
@pytest.mark.parametrize("field", ["link", "objects_fd", "threads_fd", "map_fd"])
def test_borrowed_map_drift_denies_read_but_not_original_cleanup(monkeypatch, role, field):
    trace, state, _ = native(monkeypatch)
    trace.__enter__()
    obj = trace.os_blocks if role == "OS" else trace.locks
    field = "link_pin" if role == "RW" and field == "link" else field
    setattr(obj, field, (1, 2, 3, 4) if field in {"link", "link_pin"} else 999)
    with pytest.raises(ValueError):
        trace.failures()
    trace.__exit__(None, None, None)
    assert trace.closed and len(state["closed"]) == 32
