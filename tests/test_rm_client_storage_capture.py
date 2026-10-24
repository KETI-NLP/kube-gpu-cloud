"""TEST stack ports execute real composition/ordering, not BPF or source custody."""

import os
import threading
from contextlib import ExitStack
from types import SimpleNamespace

import pytest
from gpu_platform_agent import rm_client_context_capture as client
from gpu_platform_agent import rm_client_storage_capture as m
from gpu_platform_agent import rm_client_storage_trace as traces
from gpu_platform_agent import rm_vma_custody_capture as vma
from gpu_platform_agent import runtime_uvm_lifecycle_probe as shared
from test_joint_history_transport import coverage
from test_rm_task_page_origins import tracescope


def context_port(monkeypatch, failure=None, *, enabled=True):
    events = []

    class Storage:
        def __init__(self, native):
            self.native = native

        def __enter__(self):
            events.append("storage-enter")
            if failure == "storage":
                raise ValueError("TEST partial storage")

        def _fresh(self):
            events.append("storage-current")
            if failure == "current":
                raise ValueError("TEST current loss")

        def _coverage_rows(self):
            return [dict(kind=k) for k in traces.program.KINDS]

        def close(self):
            events.append("storage-close")

    class Getter:
        def __init__(self, native, storage=None):
            self.native, self.storage = native, storage
            if enabled:
                assert storage is not None
                assert "storage-enter" in events

        def __enter__(self):
            events.append("getter-enter")
            if failure == "getter":
                raise ValueError("TEST partial getter")

        def _fresh(self):
            events.append("getter-current")

        def _coverage_rows(self):
            return [dict(kind=k) for k in traces.getter.KINDS]

        def close(self):
            events.append("getter-close")

    def initialize(self, current, scope):
        self.owner = os.getpid(), threading.get_native_id()
        self.native = object()
        self.stack, self.closed = ExitStack(), False

    def enter(self):
        events.append("original-enter")
        self.stack.callback(lambda: events.append("original-close"))
        self.final_links()  # real parent uses dynamic coverage BEFORE storage exists

    def close(self):
        self.stack.close()
        self.closed = True

    parent = client._UnixFileCapture
    monkeypatch.setattr(parent, "__init__", initialize)
    monkeypatch.setattr(parent, "__enter__", enter)
    monkeypatch.setattr(parent, "final_links", lambda _: [])
    monkeypatch.setattr(parent, "arm", lambda _: events.append("arm"))
    monkeypatch.setattr(parent, "sample", lambda _: events.append("sample"))
    monkeypatch.setattr(parent, "close", close)
    monkeypatch.setattr(traces, "_ClientStorageTrace", Storage)
    monkeypatch.setattr(traces, "_StorageGetterTrace", Getter)
    monkeypatch.setattr(client, "_ClientTrace", Getter)
    value = client._ClientContextCapture(lambda: None, object(), client_storage=enabled)
    return value, events


@pytest.mark.parametrize("enabled", [False, True])
def test_storage_before_single_getter_reverse_cleanup_and_default_unchanged(monkeypatch, enabled):
    value, events = context_port(monkeypatch, enabled=enabled)
    value.__enter__()
    assert events.count("getter-enter") == 1
    assert events.count("storage-enter") == int(enabled)
    assert len(value.final_links()) == 4 + 2 * enabled
    value.arm()
    value.sample()
    value.close()
    assert events[-3:] == (
        ["getter-close", "storage-close", "original-close"]
        if enabled
        else ["sample", "getter-close", "original-close"]
    )


@pytest.mark.parametrize("failure", ["storage", "getter", "current"])
def test_partial_install_or_current_loss_cleans_each_constructed_layer(monkeypatch, failure):
    value, events = context_port(monkeypatch, failure)
    with pytest.raises(ValueError):
        value.__enter__()
    assert value.closed and events[-1] == "original-close"
    assert events.count("storage-close") == 1
    assert events.count("getter-close") == int(failure in {"getter", "current"})
    value.close()
    assert events.count("storage-close") == 1


def test_option_mutation_rejected_before_any_parent_effect(monkeypatch):
    value, events = context_port(monkeypatch)
    value.client_storage = False
    with pytest.raises(ValueError):
        value.__enter__()
    assert not events and value.closed


def composed(monkeypatch, failure=None):
    events = []

    class Trace:
        def __init__(self, native):
            self.native, self.read_attempted = native, False

        def _fresh(self):
            pass

        def begin_read(self):
            self.read_attempted = True
            events.append("begin")
            if failure == "begin":
                raise ValueError("TEST begin")

        def finish_read(self):
            events.append("finish")
            if failure == "finish":
                raise ValueError("TEST finish")
            return (bytes(64), bytes(2048)), failure != "extra-drift"

    class Parent:
        def __init__(self, current, scope, *, joint, mapping_context, client_storage):
            assert joint is mapping_context is client_storage is True
            self.upstream, self.scope = current, scope
            self.joint, self.mapping_context, self.client_storage = (
                joint,
                mapping_context,
                client_storage,
            )
            self.MODE, self.native = m.CONTEXT_MODE, object()
            self.inner = SimpleNamespace(storage_trace=Trace(self.native))

        def _owned(self):
            pass

        def _fresh(self):
            if failure == "current":
                raise ValueError("TEST current")

        def __enter__(self):
            events.append("parent-enter")
            if failure == "install":
                raise ValueError("TEST install")

        def final_links(self):
            return coverage(m.CONTEXT_MODE) + [dict(kind=k) for k in traces.program.KINDS]

        def sample(self):
            events.append("original39")
            if failure == "original":
                raise ValueError("TEST original")
            frames = tuple(bytes(n) for n in m.decoder.FRAME_SIZES[:39])
            if failure == "frame-shape":
                frames = frames[:-1]
            return dict(
                mode=m.CONTEXT_MODE, frames=frames, status=dict(stable=failure != "original-drift")
            ), []

        def arm(self):
            events.append("arm")

        def seal(self):
            events.append("seal")

        def boundary(self, **kw):
            return kw

        def close(self):
            events.append("parent-close")

    monkeypatch.setattr(m, "_VMACapture", Parent)
    monkeypatch.setattr(m, "_ClientStorageTrace", Trace)
    return m._ClientStorageCapture(lambda: None, object()), events


@pytest.mark.parametrize(
    "failure", [None, "begin", "original", "finish", "frame-shape", "original-drift", "extra-drift"]
)
def test_same39_bracketed_by_public2_read_once_no_separate_getter(monkeypatch, failure):
    value, events = composed(monkeypatch, failure)
    with value:
        value.arm()
        value.seal()
        assert value.boundary(init_pid=17) == dict(init_pid=17)
        if failure in {"begin", "original", "finish", "frame-shape"}:
            with pytest.raises(ValueError):
                value.sample()
        else:
            raw, links = value.sample()
            assert len(raw["frames"]) == 41 and sum(map(len, raw["frames"])) == 361104
            assert len(links) == 64
            assert raw["status"]["stable"] is (failure is None)
            assert events.index("begin") < events.index("original39") < events.index("finish")
        with pytest.raises(ValueError):
            value.sample()
        with pytest.raises(ValueError):
            value.arm()
    assert events[-1] == "parent-close"


@pytest.mark.parametrize("failure", ["install", "current"])
def test_original_stack_is_registered_before_partial_install_and_entry_consumed(
    monkeypatch, failure
):
    value, events = composed(monkeypatch, failure)
    with pytest.raises(ValueError):
        value.__enter__()
    assert value.closed and events == ["parent-enter", "parent-close"]
    with pytest.raises(ValueError):
        value.__enter__()


def test_original_VMA_forwards_storage_option_only_with_joint_context(monkeypatch):
    calls = []

    class Root:
        def __init__(self, current, scope, *, client_storage=False):
            self.native, self.client_storage = object(), client_storage
            calls.append(client_storage)

        def _owned(self):
            pass

        def _storage_current(self):
            pass

    monkeypatch.setattr(vma, "_RootFreeCapture", Root)
    value = vma._VMACapture(
        lambda: None, object(), joint=True, mapping_context=True, client_storage=True
    )
    value._owned()
    assert calls == [True] and value.MODE == vma.CONTEXT_MODE
    value.client_storage = False
    with pytest.raises(ValueError):
        value._owned()
    for options in (
        dict(client_storage=1),
        dict(client_storage=True),
        dict(joint=True, client_storage=True),
    ):
        with pytest.raises(ValueError):
            vma._VMACapture(lambda: None, object(), **options)
    assert calls == [True]


def test_real_constructor_MRO_uses_original_native_and_getter_without_syscalls(monkeypatch):
    monkeypatch.setattr(shared, "_cpus", lambda: (0, 19))
    value = m._ClientStorageCapture(lambda: None, tracescope())
    value._owned()
    root = value.inner.inner
    assert type(value.inner) is vma._VMACapture and type(root) is vma._RootFreeCapture
    assert type(value.native) is client._ClientContextNative and root.native is value.native
    assert root.client_storage is True and root._context_trace_type() is traces._StorageGetterTrace
    assert root.storage_trace is root.context_trace is None
    assert not value.native.started and not value.native.fds and not root.started
    value.close()
    assert value.closed and not value.native.fds


def test_VMA_own_cleanup_does_not_call_live_storage_current_or_read_closed_child(monkeypatch):
    # Real VMA/Root constructor and close methods; no enter/syscall or owned kernel FDs.
    monkeypatch.setattr(shared, "_cpus", lambda: (0, 19))
    value = m._ClientStorageCapture(lambda: None, tracescope())
    inner = value.inner
    checks, closed = [], []

    def revoked():
        checks.append(1)
        raise ValueError("TEST permission lost or child closed")

    inner.inner._storage_current = revoked
    inner.stack.callback(lambda: closed.append("owned-child-close"))
    with pytest.raises(ValueError):
        inner._fresh()
    assert checks == [1]
    inner.close()
    inner.close()
    assert closed == ["owned-child-close"] and checks == [1]
    value.close()
    value.close()
