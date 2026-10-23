"""Owned capture ports only; no actual BPF/perf/helper or GPU effects."""

import io
import os
import struct
import threading
from types import SimpleNamespace

import pytest
from gpu_platform_agent import rm_vma_custody_capture as m
from gpu_platform_evidence import runtime_gsp_diagnostic as wire
from test_joint_history_transport import coverage
from test_rm_task_page_origins import tracescope

REAL_TRACE = m._VMATrace


def fake(monkeypatch, fault=None, *, mapping_context=True, joint=True):
    events = []
    state = bytearray(328)
    struct.pack_into("<Q", state, 8, 2)
    control = dict(context_reads=0, map_ids={201: 1201, 202: 1202, 203: 1203})

    class Resource:
        def __init__(self, native, fd):
            self.native, self.objects_fd = native, fd
            self.owner, self.cpus, self.closed = native.owner, native.cpus, False

        def _fresh(self):
            if self.closed:
                raise ValueError("TEST closed resource")

    class System(Resource):
        pass

    class Contiguous(Resource):
        pass

    class Import(Resource):
        pass

    class Root:
        def __init__(self, current, scope):
            self.owner = (os.getpid(), threading.get_native_id())
            self.current = current
            self.closed = False
            self.native = SimpleNamespace(
                owner=self.owner,
                cpus=(0, 1),
                _map=lambda: bytes(state),
                _fresh=current,
                _identity=self.identity,
            )
            self.graph = SimpleNamespace(
                native=self.native,
                traces=[
                    cls(self.native, fd)
                    for cls, fd in zip(
                        (System, Contiguous, Import, Resource, Resource),
                        (201, 202, 203, 204, 205),
                        strict=True,
                    )
                ],
            )

        def identity(self, fd, shape):
            assert shape == (1, 8, 8, 1024, 0)
            return fd, control["map_ids"][fd]

        def _owned(self):
            assert self.owner == (os.getpid(), threading.get_native_id())

        def _current(self):
            return self.current()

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
                raise ValueError("TEST parent read")
            return dict(
                mode=wire.ROOT_FREE_MODE,
                frames=tuple(bytes(n) for n in wire.frame_sizes(wire.ROOT_FREE_MODE)),
                status=dict(stable=True),
            ), self.final_links()

        def final_links(self):
            return coverage(wire.ROOT_FREE_MODE)

        def close(self):
            self.closed = True
            for resource in self.graph.traces:
                resource.closed = True
            events.append("root-close")

    class Trace:
        def __init__(self, capture, event, shared):
            self.capture, self.event, self.shared, self.native = (
                capture,
                event,
                shared,
                capture.native,
            )
            self.extra = (
                tuple(range(40, 40 + len(capture.extra_shapes))) if event == "mmap" else None
            )

        def __enter__(self):
            events.append(self.event + "-enter")
            if fault == self.event:
                raise ValueError("TEST partial attach")
            return self

        def close(self):
            events.append(self.event + "-close")
            if fault == "close-error" and self.event == "resolver":
                raise OSError("TEST close failure")

        def _fresh(self):
            self.capture._owned()
            self.capture.upstream()

        def _coverage_rows(self):
            base = coverage(wire.VMA_JOINT_MODE)[48:50]
            return [
                dict(row, kind=kind) for row, kind in zip(base, ("return", "entry"), strict=True)
            ]

        def read(self, fd, index, size):
            if fd == 52:
                control["context_reads"] += 1
                if fault == "counter-change" and control["context_reads"] > 1:
                    return b"\x01" + bytes(size - 1)
            if fault == "read" and fd == 53:
                raise ValueError("TEST context row read")
            if fault == "native-change" and fd == 53 and index == 0:
                state[0] ^= 1
            return bytes(size)

    def abi(current, **kw):
        assert kw == (dict(joint=True) if joint else {})
        events.append("ABI")
        return m.LAYOUT

    def context_abi(current):
        events.append("CTX-ABI")
        if fault == "context-ABI":
            raise ValueError("TEST ABI")

    monkeypatch.setattr(m, "_RootFreeCapture", Root)
    monkeypatch.setattr(m, "_VMATrace", Trace)
    monkeypatch.setattr(m, "RESOURCE_TYPES", (System, Contiguous, Import))
    monkeypatch.setattr(m, "public_layout", abi)
    monkeypatch.setattr(m, "_context_abi", context_abi)
    value = m._VMACapture(lambda: None, tracescope(), joint=joint, mapping_context=mapping_context)
    return value, events, state, control


def test_exact_owned_original_resources_and_new39_capture_once(monkeypatch):
    c, events, _, _ = fake(monkeypatch)
    c.__enter__()
    c.arm()
    c.seal()
    assert events[:4] == ["ABI", "CTX-ABI", "root-enter", "mmap-enter"]
    assert tuple(row[1] for row in c.resource_pin) == (201, 202, 203)
    assert tuple(t.event for t in c.traces) == m.CONTEXT_EVENTS
    assert len(c.extra_shapes) == 14 and c.extra_shapes[-4:] == m.context.SHAPES
    assert c.boundary(init_pid=101) == dict(cut=dict(init_pid=101))
    raw, links = c.sample()
    assert raw["mode"] == m.CONTEXT_MODE and len(raw["frames"]) == 39
    assert sum(map(len, raw["frames"])) == 358992 and raw["status"]["stable"]
    assert len(links) == 62 and events.count("root-read") == 1
    with pytest.raises(ValueError):
        c.sample()
    c.close()
    c.close()
    assert events[-8:] == [
        "resolver-close",
        "setter-close",
        "free-close",
        "dup-close",
        "open-close",
        "close-close",
        "mmap-close",
        "root-close",
    ]


@pytest.mark.parametrize("fault", ["context-ABI", "mmap", "setter", "resolver"])
def test_ABI_precedes_any_effect_and_partial_attach_closes_owned_parts(monkeypatch, fault):
    c, events, _, _ = fake(monkeypatch, fault)
    with pytest.raises(ValueError):
        c.__enter__()
    assert c.closed and c.close_result
    with pytest.raises(ValueError):
        c.__enter__()
    if fault == "context-ABI":
        assert events == ["ABI", "CTX-ABI"]
    else:
        assert events[-1] == "root-close"


@pytest.mark.parametrize("fault", ["counter-change", "native-change"])
def test_original_before_after_change_keeps_Raw_but_not_stability(monkeypatch, fault):
    c, _, _, _ = fake(monkeypatch, fault)
    c.__enter__()
    raw, _ = c.sample()
    assert not raw["status"]["stable"] and len(raw["frames"]) == 39
    c.close()


@pytest.mark.parametrize("fault", ["read", "parent"])
def test_partial_read_cannot_resample_or_rearm(monkeypatch, fault):
    c, _, _, _ = fake(monkeypatch, fault)
    c.__enter__()
    with pytest.raises(ValueError):
        c.sample()
    with pytest.raises(ValueError):
        c.sample()
    with pytest.raises(ValueError):
        c.arm()
    c.close()


@pytest.mark.parametrize("fault", ["fd", "map-id", "closed", "native", "owner", "reorder"])
def test_original_resource_map_or_owner_substitution_is_rejected(monkeypatch, fault):
    c, _, _, control = fake(monkeypatch)
    c.__enter__()
    resource = c.inner.graph.traces[0]
    if fault == "fd":
        resource.objects_fd += 20
    elif fault == "map-id":
        control["map_ids"][201] += 1
    elif fault == "closed":
        resource.closed = True
    elif fault == "native":
        resource.native = object()
    elif fault == "owner":
        resource.owner = (0, 0)
    else:
        c.inner.graph.traces[:2] = c.inner.graph.traces[1::-1]
    with pytest.raises((ValueError, AssertionError)):
        c.arm()


def test_cleanup_failure_is_not_success_but_all_other_owned_parts_close(monkeypatch):
    c, events, _, _ = fake(monkeypatch, "close-error")
    c.__enter__()
    with pytest.raises(OSError):
        c.close()
    assert c.closed and not c.close_result and events[-1] == "root-close"
    with pytest.raises(ValueError):
        c.close()


@pytest.mark.parametrize("joint", [False, True])
def test_default35_37_mode_and_shapes_unchanged(monkeypatch, joint):
    c, events, _, _ = fake(monkeypatch, mapping_context=False, joint=joint)
    c.__enter__()
    raw, _ = c.sample()
    assert raw["mode"] == (wire.VMA_JOINT_MODE if joint else wire.VMA_CUSTODY_MODE)
    assert tuple(map(len, raw["frames"])) == wire.frame_sizes(raw["mode"])
    assert "CTX-ABI" not in events and not c.resource_pin
    c.close()


@pytest.mark.parametrize("joint,context", [(False, True), (True, 1), (1, True)])
def test_invalid_new_option_rejected_before_parent_construction(joint, context):
    with pytest.raises(ValueError):
        m._VMACapture(lambda: None, tracescope(), joint=joint, mapping_context=context)


@pytest.mark.parametrize("event", ["setter", "resolver"])
@pytest.mark.parametrize("kind", ["entry", "return"])
def test_real_trace_builder_uses_original_owned_resource_fds_without_BPF_calls(
    monkeypatch, event, kind
):
    c, _, _, _ = fake(monkeypatch)
    c.__enter__()
    n = c.native
    n.scope = c.scope
    n.map_fd = 17
    n.records_fd = 18
    n.active_fd = 19
    n.file_maps = (30, 31, 32)
    n.task_binding = (21, 22, 23)
    monkeypatch.setattr(m, "_VMATrace", REAL_TRACE)
    shared = object.__new__(REAL_TRACE)
    shared.event = "mmap"
    shared.extra = tuple(range(40, 54))
    shared.capture = c
    shared.native = n
    trace = object.__new__(REAL_TRACE)
    trace.capture = c
    trace.native = n
    trace.event = event
    trace.shared = shared
    actual = trace.instructions(kind)
    expected = m.context.instructions(
        50,
        51,
        52,
        53,
        c.scope,
        (17, 18, 19),
        (201, 202, 203),
        (30, 31, 32),
        (21, 22, 23),
        event,
        kind == "return",
    )
    assert actual == expected and m._thread_bytes(event, True) == 104


def test_default_thread_shapes_and_new_mmap_shape_are_distinct():
    assert m._thread_bytes("mmap", False) == 48 and m._thread_bytes("mmap", True) == 56
    assert m._thread_bytes("free", True) == 96 and m._thread_bytes("open", True) == 88


@pytest.mark.parametrize(
    "fault", [None, "missing", "foreign-module", "duplicate", "changed-build", "revoked"]
)
def test_real_context_ABI_gate_requires_exact_symbols_same_module_and_live_current(
    monkeypatch, fault
):
    rows = "nv_add_mapping_context_to_file [nvidia]\nnv_get_file_private [nvidia]\n"
    if fault == "missing":
        rows = rows.splitlines()[0] + "\n"
    elif fault == "foreign-module":
        rows = rows.replace("[nvidia]", "[other]", 1)
    elif fault == "duplicate":
        rows += "nv_get_file_private [nvidia]\n"

    class File:
        def open(self):
            return io.StringIO(rows)

    monkeypatch.setattr(
        m,
        "Path",
        lambda path: File() if path == "/sys/kernel/tracing/available_filter_functions" else None,
    )
    calls = []

    def profile(current):
        calls.append("profile")
        return dict(build="changed" if fault == "changed-build" and len(calls) > 1 else "fixed")

    monkeypatch.setattr(m, "_compiled_profile", profile)

    def current():
        if fault == "revoked":
            raise ValueError("TEST revoked")

    if fault:
        with pytest.raises(ValueError):
            m._context_abi(current)
    else:
        assert m._context_abi(current) is None and calls == ["profile", "profile"]
