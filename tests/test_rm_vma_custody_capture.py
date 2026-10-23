"""LOCAL composed capture ports; no actual BPF/perf or kernel calls."""

import os
import struct
import threading
from types import SimpleNamespace

import pytest
from gpu_platform_agent import rm_vma_custody_capture as m
from gpu_platform_agent import runtime_rm_history_capture as history
from gpu_platform_evidence import runtime_gsp_diagnostic as wire
from test_joint_history_transport import coverage
from test_rm_task_page_origins import tracescope


def fake(monkeypatch, fault=None, *, joint=False):
    events = []
    state = bytearray(328)
    struct.pack_into("<Q", state, 8, 2)
    control = dict(reads=0)

    class Root:
        def __init__(self, current, scope):
            self.owner = (os.getpid(), threading.get_native_id())
            self.current = current
            self.closed = False
            self.native = SimpleNamespace(
                _map=lambda: bytes(state), _fresh=lambda: current(), owner=self.owner, cpus=(0, 1)
            )

        def _owned(self):
            assert self.owner == (os.getpid(), threading.get_native_id())

        def _current(self):
            self.current()

        def __enter__(self):
            events.append("root-enter")
            return self

        def arm(self):
            events.append("arm")

        def seal(self):
            events.append("seal")

        def boundary(self, **kw):
            return dict(cut=kw)

        def sample(self):
            events.append("root-read")
            if fault == "parent":
                raise ValueError("TEST original read")
            return dict(
                mode=wire.ROOT_FREE_MODE,
                frames=tuple(bytes(n) for n in wire.frame_sizes(wire.ROOT_FREE_MODE)),
                status=dict(stable=True),
            ), self.final_links()

        def final_links(self):
            return coverage(wire.ROOT_FREE_MODE)

        def close(self):
            self.closed = True
            events.append("root-close")

    class Trace:
        def __init__(self, capture, event, shared):
            self.capture, self.event, self.shared, self.native = (
                capture,
                event,
                shared,
                capture.native,
            )
            self.extra = tuple(range(40, 50 if joint else 46)) if event == "mmap" else None

        def __enter__(self):
            events.append(self.event + "-enter")
            if fault == self.event:
                raise ValueError("TEST partial attach")
            return self

        def close(self):
            events.append(self.event + "-close")
            if fault == "close-error" and self.event == "open":
                raise OSError("TEST close syscall")

        def _fresh(self):
            self.capture._owned()

        def _coverage_rows(self):
            event = {"mmap": 0, "close": 2, "open": 4, "dup": 6, "free": 8}[self.event]
            return [
                dict(row, kind=kind)
                for row, kind in zip(
                    coverage(wire.VMA_JOINT_MODE if joint else wire.VMA_CUSTODY_MODE)[
                        48 + event : 50 + event
                    ],
                    ("return", "entry"),
                    strict=True,
                )
            ]

        def read(self, fd, index, size):
            control["reads"] += 1
            if fault == "read" and control["reads"] == 5:
                raise ValueError("TEST table read")
            if fault == "native-change" and control["reads"] == 5:
                state[0] ^= 1
            if fault == "counter-change" and control["reads"] > 130:
                return b"\x01" + bytes(size - 1)
            return bytes(size)

    monkeypatch.setattr(m, "_RootFreeCapture", Root)
    monkeypatch.setattr(m, "_VMATrace", Trace)

    def abi(current, **kw):
        assert kw == (dict(joint=True) if joint else {})
        events.append("ABI")
        if fault == "ABI":
            raise ValueError("TEST ABI")
        return m.LAYOUT

    monkeypatch.setattr(m, "public_layout", abi)
    value = m._VMACapture(lambda: None, tracescope(), joint=joint)
    return value, events, state


def test_exact_new_factory_composes_original_Root_and_declares_six_global_links():
    h = object.__new__(history.OriginalRMHistoryCapture)
    h.MODE = wire.VMA_CUSTODY_MODE
    assert (
        h._trace_factory() is m._VMACapture
        and history.PROFILES[history.VMA_CUSTODY_PROFILE] == h.MODE
    )
    assert len(wire.frame_sizes(h.MODE)) == 35
    assert m.EXTRA_SHAPES == (
        (1, 8, 64, 64, 0),
        (2, 4, 32, 1, 0),
        (2, 4, 32, 64, 0),
        (1, 8, 88, 64, 0),
        (2, 4, 32, 1, 0),
        (2, 4, 32, 64, 0),
    )


def test_ABI_before_maps_shared_native_and_frame_owner_reverse_cleanup(monkeypatch):
    c, events, _ = fake(monkeypatch)
    c.__enter__()
    c.arm()
    c.seal()
    assert events[:4] == ["ABI", "root-enter", "mmap-enter", "close-enter"]
    assert c.traces[1].shared is c.traces[2].shared is c.traces[0]
    assert c.boundary(init_pid=200) == dict(cut=dict(init_pid=200))
    raw, links = c.sample()
    assert tuple(map(len, raw["frames"])) == wire.frame_sizes(wire.VMA_CUSTODY_MODE)
    assert raw["status"]["stable"] and len(links) == 54
    wire.links(links, mode=wire.VMA_CUSTODY_MODE)
    with pytest.raises(ValueError):
        c.sample()
    c.close()
    c.close()
    assert events[-4:] == ["open-close", "close-close", "mmap-close", "root-close"]
    assert c.close_result is True


def test_cleanup_failure_still_attempts_all_owned_closes_and_is_not_success(monkeypatch):
    c, events, _ = fake(monkeypatch, "close-error")
    c.__enter__()
    with pytest.raises(OSError):
        c.close()
    assert events[-4:] == ["open-close", "close-close", "mmap-close", "root-close"]
    assert c.closed and c.close_result is False
    with pytest.raises(ValueError):
        c.close()


@pytest.mark.parametrize("fault", ["ABI", "mmap", "close", "open"])
def test_partial_install_consumes_attempt_and_closes_only_owned_parts(monkeypatch, fault):
    c, events, _ = fake(monkeypatch, fault)
    with pytest.raises(ValueError):
        c.__enter__()
    assert c.closed and c.close_result
    with pytest.raises(ValueError):
        c.__enter__()
    if fault == "ABI":
        assert events == ["ABI"]
    else:
        assert events[-1] == "root-close"


@pytest.mark.parametrize(
    "fault", ["active", "unsealed", "parent", "read", "native-change", "counter-change"]
)
def test_one_sealed_cut_partial_read_never_retried_changed_tables_marked_unstable(
    monkeypatch, fault
):
    c, events, state = fake(monkeypatch, fault)
    c.__enter__()
    if fault == "active":
        struct.pack_into("<Q", state, 32, 1)
    elif fault == "unsealed":
        struct.pack_into("<Q", state, 8, 1)
    if fault in {"native-change", "counter-change"}:
        raw, _ = c.sample()
        assert not raw["status"]["stable"]
    else:
        with pytest.raises(ValueError):
            c.sample()
    with pytest.raises(ValueError):
        c.sample()
    c.close()
    assert c.closed and events[-1] == "root-close"


@pytest.mark.parametrize("fault", ["mode", "owner", "inner", "native", "traces"])
def test_closed_identity_and_original_owner_not_replaceable(monkeypatch, fault):
    c, _, _ = fake(monkeypatch)
    c.__enter__()
    if fault == "mode":
        c.MODE = wire.ROOT_FREE_MODE
    elif fault == "owner":
        c.owner = (0, 0)
    elif fault == "inner":
        c.inner = object()
    elif fault == "native":
        c.native = object()
    else:
        c.traces = tuple(reversed(c.traces))
    with pytest.raises(ValueError):
        c.arm()


@pytest.mark.parametrize("event", ["mmap", "close", "open"])
def test_builder_routes_same_original_native_file_maps_and_shared_callback_frame(event):
    t = object.__new__(m._VMATrace)
    t.event = event
    t.capture = SimpleNamespace(joint=False, mapping_context=False)
    t.threads_fd = 39
    t.native = SimpleNamespace(
        scope=tracescope(),
        map_fd=17,
        records_fd=18,
        active_fd=19,
        file_maps=(30, 31, 32),
        task_binding=(21, 22, 23),
    )
    if event == "mmap":
        t.extra = (40, 41, 42, 43, 44, 45)
        t.shared = None
    else:
        owner = object.__new__(m._VMATrace)
        owner.extra = (40, 41, 42, 43, 44, 45)
        t.shared = owner
    for kind in t.kinds():
        raw = t.instructions(kind)
        assert type(raw) is bytes and 0 < len(raw) < 8192 and len(raw) % 8 == 0
        assert t.probe_offset(kind) == 0


@pytest.mark.parametrize("fault", [None, "map-id", "native", "cpus", "owner"])
def test_trace_refresh_checks_original_native_owner_CPUs_and_map_pins(monkeypatch, fault):
    t = object.__new__(m._VMATrace)
    t.owner, t.cpus = (os.getpid(), threading.get_native_id()), (0, 1)
    t.native = SimpleNamespace(owner=t.owner, cpus=t.cpus, _fresh=lambda: None)
    t.capture = SimpleNamespace(native=t.native, _owned=lambda: None, mapping_context=False)
    t.event, t.shared = "mmap", None
    t.THREAD_VALUE_BYTES, t.KERNEL_MODULE = 48, "nvidia"
    t.pin = (
        t.capture,
        t.native,
        t.event,
        t.shared,
        t.owner,
        t.cpus,
        t.THREAD_VALUE_BYTES,
        t.KERNEL_MODULE,
    )
    t.maps_pin = ((1, 101),)
    t._identities = lambda: ((1, 102 if fault == "map-id" else 101),)
    monkeypatch.setattr(m._UVMTrace, "_fresh", lambda _: None)
    if fault == "native":
        t.capture.native = object()
    elif fault == "cpus":
        t.native.cpus = (1, 2)
    elif fault == "owner":
        t.native.owner = (0, 0)
    if fault:
        with pytest.raises(ValueError):
            t._fresh()
    else:
        t._fresh()
