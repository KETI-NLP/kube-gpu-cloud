"""Actual collector code over TEST syscalls/parent ports; no BPF/kernel/GPU."""

import ctypes as c
import io
import os
import struct
import threading
from concurrent.futures import ThreadPoolExecutor
from dataclasses import replace
from types import SimpleNamespace

import pytest
from gpu_platform_agent import rm_client_context_capture as context
from gpu_platform_agent import rm_client_storage_trace as m
from gpu_platform_agent import runtime_rm_cleanup_probe as base
from gpu_platform_agent import runtime_uvm_lifecycle_probe as shared
from gpu_platform_agent.rm_dispatch_windows import initial_state
from test_rm_client_context_program import RETURNS
from test_rm_dispatch_completion import scope


def native(monkeypatch):
    n = object.__new__(m._ClientContextNative)
    n.scope, n.current = scope(), lambda: None
    n.owner, n.cpus = (os.getpid(), threading.get_native_id()), (0, 19)
    n.map_fd, n.records_fd, n.active_fd = 17, 18, 19
    state = bytearray(initial_state(n.scope))
    ids = {17: 2017, 18: 2018, 19: 2019}
    n._identity = lambda fd, shape: (fd, ids[fd])
    n._fresh = lambda: n.current()
    n._map = lambda: bytes(state)
    monkeypatch.setattr(shared, "_cpus", lambda: (0, 19))
    monkeypatch.setattr(m, "_loaded_profile", lambda current: current())
    return n, state, ids


def backend(monkeypatch, *, failure=None):
    n, raw_native, native_ids = native(monkeypatch)
    trace = m._ClientStorageTrace(n)
    s = dict(maps={}, programs={}, links={}, events={}, closed=[], ops=[], hits={}, failure=failure)

    def op(kind):
        s["ops"].append(kind)
        s["hits"][kind] = s["hits"].get(kind, 0) + 1
        if failure == (kind, s["hits"][kind]):
            raise OSError("TEST operation failure")

    def fd():
        return 100 + len(s["maps"]) + len(s["programs"]) + len(s["events"]) + len(s["links"])

    def bpf(command, raw):
        trace._owned()
        op({0: "map", 1: "read", 5: "program", 15: "info", 28: "link"}[command])
        if command == 0:
            value = fd()
            shape = struct.unpack("=5I", raw)
            assert shape in m.program.SHAPES
            s["maps"][value] = dict(shape=shape, id=value + 1000, data=bytes(shape[2] * shape[3]))
            return value
        if command == 5:
            value = fd()
            assert struct.unpack_from("=I", raw)[0] == 2
            s["programs"][value] = struct.pack("=Q", value)
            return value
        if command == 28:
            program, event, attach, flags, cookie = struct.unpack("=IIIIQ", raw)
            assert attach == 41 and flags == 0
            value = fd()
            s["links"][value] = (program, event, cookie)
            return value
        if command == 1:
            which, _, key, ptr, _ = struct.unpack("=IIQQQ", raw)
            row = s["maps"][which]
            index = c.c_uint32.from_address(key).value
            width = row["shape"][2]
            c.memmove(ptr, row["data"][index * width : (index + 1) * width], width)
            return 0
        which, size, ptr = struct.unpack("=IIQ", raw)
        data = bytearray(size)
        if which in s["maps"]:
            row = s["maps"][which]
            struct.pack_into("=6I", data, 0, row["shape"][0], row["id"], *row["shape"][1:])
        elif which in s["programs"]:
            assert size == 216
            struct.pack_into("=II8s", data, 0, 2, which, s["programs"][which])
            struct.pack_into("=I", data, 48, os.getuid())
            struct.pack_into("=Q", data, 208, int(s.get("recursion", False)))
        else:
            assert size == 64
            nameptr = struct.unpack_from("=Q", c.string_at(ptr, size), 24)[0]
            program, event, cookie = s["links"][which]
            symbol, returning = s["events"][event]
            c.memmove(nameptr, symbol + b"\0", len(symbol) + 1)
            struct.pack_into("=III", data, 0, 7, which, program)
            struct.pack_into("=I", data, 16, 4 if returning else 3)
            struct.pack_into("=Q", data, 48, int(s.get("miss", False)))
            struct.pack_into("=Q", data, 56, cookie)
        c.memmove(ptr, bytes(data), size)
        return 0

    class Path:
        def __init__(self, path):
            self.path = path

        def read_text(self):
            return "config:0" if self.path.endswith("retprobe") else "8"

        def open(self):
            return io.StringIO("os_free_mem [nvidia]\n")

    def syscall(*args):
        trace._owned()
        op("perf")
        raw = c.string_at(args[1], 128)
        assert args[2].value == -1 and args[3].value == 0  # one GLOBAL event per hook
        symbol = c.string_at(struct.unpack_from("=Q", raw, 56)[0])
        assert symbol + b"\0" == m.program.SYMBOL
        value = fd()
        s["events"][value] = symbol, bool(struct.unpack_from("=Q", raw, 8)[0])
        return value

    def ioctl(which, command, _):
        assert which in s["events"]
        op("enable" if command == 0x2400 else "disable")

    monkeypatch.setattr(shared, "Path", Path)
    monkeypatch.setattr(shared.fcntl, "ioctl", ioctl)
    monkeypatch.setattr(base, "os", SimpleNamespace(getpid=os.getpid, close=s["closed"].append))
    trace._bpf = bpf
    trace.libc = SimpleNamespace(syscall=syscall)
    return trace, s, raw_native, native_ids


def test_six_owned_maps_two_global_links_and_cleanup_never_close_original_native(monkeypatch):
    t, s, _, _ = backend(monkeypatch)
    with t:
        assert len(s["maps"]) == 6 and len(s["events"]) == len(t.coverage()) == 2
        assert len(t.fds) == 12 and set(t.fds).isdisjoint(t.native_fds)
        assert t.state() == t.initial_state()
    assert s["closed"] == list(reversed(t.fds)) and t.closed
    t.close()
    assert len(s["closed"]) == 12


@pytest.mark.parametrize(
    "kind,nth",
    [("map", i) for i in range(1, 7)]
    + [(k, i) for k in ("program", "perf", "link", "enable") for i in range(1, 3)]
    + [("info", i) for i in (1, 6, 12, 18)],
)
def test_partial_failure_closes_every_retained_own_FD_without_native_adoption(
    monkeypatch, kind, nth
):
    t, s, _, _ = backend(monkeypatch, failure=(kind, nth))
    with pytest.raises(OSError):
        t.__enter__()
    assert t.closed and s["closed"] == list(reversed(t.fds))
    assert set(s["closed"]).isdisjoint(t.native_fds)
    with pytest.raises(ValueError):
        t.__enter__()


@pytest.mark.parametrize("which", range(9))
def test_same_number_FD_with_new_map_id_rejected_before_read(monkeypatch, which):
    t, s, state, ids = backend(monkeypatch)
    t.__enter__()
    struct.pack_into("<Q", state, 8, 2)
    if which < 3:
        ids[t.native_fds[which]] += 1
    else:
        s["maps"][t._maps()[which - 3]]["id"] += 1
    reads = s["hits"].get("read", 0)
    with pytest.raises(ValueError):
        t.begin_read()
    assert s["hits"].get("read", 0) == reads and t.read_attempted
    with pytest.raises(ValueError):
        t.begin_read()
    t.close()


@pytest.mark.parametrize(
    "failure", [None, "read", "drift", "native-drift", "foreign-pending", "native-gap"]
)
def test_fixed_rows_single_read_preserves_opaque_Gap_not_normalized_success(monkeypatch, failure):
    t, s, state, _ = backend(monkeypatch)
    t.__enter__()
    struct.pack_into("<Q", state, 8, 2)
    if failure == "native-gap":
        struct.pack_into("<Q", state, 48, 1)  # keep parent's original error, don't repair it
    t.begin_read()
    counters = t._maps()[0]
    if failure in {"drift", "foreign-pending"}:
        s["maps"][counters]["data"] = struct.pack("<4Q", 0, 0, 0, 1)
    if failure == "native-drift":
        state[40] ^= 1
    if failure == "read":
        old = t.read
        t.read = lambda *args: (_ for _ in ()).throw(OSError("TEST read"))
        with pytest.raises(OSError):
            t.finish_read()
        t.read = old
    else:
        frames, stable = t.finish_read()
        assert tuple(map(len, frames)) == (64, 2048)
        assert stable is (failure not in {"drift", "foreign-pending", "native-drift"})
        if failure == "native-gap":
            assert struct.unpack_from("<Q", state, 48)[0] == 1
    with pytest.raises(ValueError):
        t.finish_read()
    with pytest.raises(ValueError):
        t.begin_read()
    t.close()


@pytest.mark.parametrize(
    "failure", ["armed", "callbacks", "epoch", "scope", "current", "thread", "closed-parent"]
)
def test_pre_read_loss_consumes_reader_without_effects_and_cleanup_remains_owned(
    monkeypatch, failure
):
    t, s, state, _ = backend(monkeypatch)
    t.__enter__()
    struct.pack_into("<Q", state, 8, 2)
    if failure in {"armed", "callbacks", "epoch", "scope"}:
        offset = {"armed": 8, "callbacks": 32, "epoch": 0, "scope": 64}[failure]
        state[offset] ^= 1
    elif failure == "current":
        t.native._fresh = lambda: (_ for _ in ()).throw(ValueError("TEST revoked"))
    elif failure == "thread":
        t.native.owner = (t.owner[0], t.owner[1] + 1)
    else:
        t.native._fresh = lambda: (_ for _ in ()).throw(ValueError("TEST parent closed"))
    with pytest.raises(ValueError):
        t.begin_read()
    assert t.read_attempted
    with pytest.raises(ValueError):
        t.begin_read()
    t.close()  # own cleanup does NOT require a current permission/parent
    assert len(s["closed"]) == 12


@pytest.mark.parametrize("miss", ["miss", "recursion"])
def test_coverage_misses_never_become_zero_success(monkeypatch, miss):
    t, s, _, _ = backend(monkeypatch)
    t.__enter__()
    s[miss] = True
    rows = t._coverage_rows()
    assert any(r["kernel_probe_missed"] or r["BPF_recursion_missed"] for r in rows)
    with pytest.raises(ValueError):
        t.coverage()
    t.close()


def test_private_hash_reads_and_out_of_range_ARRAY_reads_rejected(monkeypatch):
    t, _, _, _ = backend(monkeypatch)
    with t:
        for fd, index, size in (
            (t._maps()[1], 0, 8),
            (t._maps()[3], 0, 8),
            (t._maps()[4], 0, 40),
            (t._maps()[5], 0, 48),
            (t._maps()[2], 64, 32),
            (t._maps()[0], 0, 64),
        ):
            with pytest.raises(ValueError):
                t.read(fd, index, size)


@pytest.mark.parametrize("change", ["parent-armed", "parent-scope", "not-native-type"])
def test_constructor_does_not_adopt_armed_changed_or_substituted_parent(monkeypatch, change):
    n, state, _ = native(monkeypatch)
    if change == "parent-armed":
        struct.pack_into("<Q", state, 8, 1)
    elif change == "parent-scope":
        n.scope = replace(n.scope, epoch=n.scope.epoch + 1)
    else:
        n = SimpleNamespace(**vars(n))
    with pytest.raises(ValueError):
        m._ClientStorageTrace(n)


def test_foreign_thread_cannot_consume_or_read_original_owner_snapshot(monkeypatch):
    t, s, state, _ = backend(monkeypatch)
    with t:
        struct.pack_into("<Q", state, 8, 2)
        before = s["hits"].get("read", 0)
        with ThreadPoolExecutor(max_workers=1) as pool:
            result = pool.submit(t.begin_read)
            with pytest.raises(ValueError):
                result.result(timeout=5)
        assert not t.read_attempted and s["hits"].get("read", 0) == before
        t.begin_read()
        t.finish_read()


def test_real_local_fork_cannot_adopt_TEST_owned_FDs_or_consume_parent_reader(monkeypatch):
    # Real process boundary, but native/maps/perf FDs are still TEST values.
    t, s, state, _ = backend(monkeypatch)
    t.__enter__()
    struct.pack_into("<Q", state, 8, 2)
    before = len(s["ops"])
    reader, writer = os.pipe()
    child = os.fork()
    if child == 0:
        os.close(reader)
        result = b"failed"
        try:
            try:
                t.begin_read()
            except ValueError:
                try:
                    t.close()
                except ValueError:
                    if len(s["ops"]) == before and not s["closed"] and not t.read_attempted:
                        result = b"denied"
            os.write(writer, result)
        finally:
            os._exit(0)
    os.close(writer)
    try:
        assert os.read(reader, 32) == b"denied"
    finally:
        os.close(reader)
        assert os.waitpid(child, 0) == (child, 0)
    assert not t.read_attempted and len(s["ops"]) == before
    t.begin_read()
    t.finish_read()
    t.close()


def test_same_getter_uses_owned_storage_FDs_not_second_getter_observer(monkeypatch):
    t, s, _, _ = backend(monkeypatch)
    n = t.native
    n.task_binding, n.file_maps = (21, 22, 23), (30, 31, 32)
    monkeypatch.setattr(context, "resolve", lambda current: RETURNS)
    with t:
        trace = m._StorageGetterTrace(n, t)
        maps = t._maps()
        for kind in m.getter.KINDS:
            assert trace.instructions(kind) == m.getter.instructions(
                n.scope,
                (17, 18, 19),
                n.task_binding,
                30,
                kind,
                RETURNS,
                storage_binding=(maps[0], maps[1], maps[2], maps[5]),
            )
        assert not trace.started and not trace.fds
        original = trace.storage
        trace.storage = object()
        with pytest.raises(ValueError):
            trace.instructions("name-return")
        trace.storage = original
        s["maps"][maps[5]]["id"] += 1
        with pytest.raises(ValueError):
            trace.instructions("name-return")
    trace.close()


def test_fresh_instance_never_adopts_old_closed_map_generation(monkeypatch):
    old, s, _, _ = backend(monkeypatch)
    with old:
        original_maps = old._maps()
    new = m._ClientStorageTrace(old.native)
    assert not new.started and new.extra is new.maps_pin is None and not new.fds
    with pytest.raises(ValueError):
        new._maps()
    new.close()
    assert len(s["closed"]) == 12 and all(fd in old.fds for fd in original_maps)


@pytest.mark.parametrize(
    "listing", ["", "os_free_mem [other]\n", "os_free_mem [nvidia]\nos_free_mem [nvidia]\n"]
)
def test_original_ftrace_policy_rejects_unqualified_site_before_map_effects(monkeypatch, listing):
    t, s, _, _ = backend(monkeypatch)
    path = shared.Path

    class BadPath(path):
        def open(self):
            return io.StringIO(listing)

    monkeypatch.setattr(shared, "Path", BadPath)
    with pytest.raises(ValueError):
        t.__enter__()
    assert t.entry_attempted and t.started and t.closed and not t.fds
    assert not s["maps"] and not s["closed"]
    with pytest.raises(ValueError):
        t.__enter__()


@pytest.mark.parametrize("fault", ["pin", "cpus", "owner", "native", "closed"])
def test_getter_never_switches_to_another_storage_owner_or_scope(monkeypatch, fault):
    t, _, _, _ = backend(monkeypatch)
    n = t.native
    monkeypatch.setattr(context, "resolve", lambda current: RETURNS)
    with t:
        getter = m._StorageGetterTrace(n, t)
        if fault == "pin":
            getter.storage_pin = object()
        elif fault == "cpus":
            getter.cpus = (0,)
        elif fault == "owner":
            getter.owner = (getter.owner[0], getter.owner[1] + 1)
        elif fault == "native":
            getter.native = object()
        else:
            t.close()
        with pytest.raises((ValueError, AttributeError)):
            getter.instructions("name-return")
        assert not getter.fds and not getter.started
