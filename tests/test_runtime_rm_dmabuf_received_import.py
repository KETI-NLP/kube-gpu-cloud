"""Closed TEST received-FD/importer/child trace ports; NOT native acceptance."""

import json
import os
import stat
from types import SimpleNamespace

import pytest
from gpu_platform_agent import runtime_rm_dmabuf_received_import as m
from gpu_platform_agent import runtime_rm_dmabuf_recipient as recipient
from gpu_platform_agent import runtime_rm_shared_probe as shared

GPU = "GPU-217a6f07-bd96-2280-dd89-46bf9f274bab"


@pytest.fixture
def received(monkeypatch):
    state = SimpleNamespace(fault=None, opened=[], closed=[], freed=[], imports=[], allocs=[])

    def current():
        if state.fault == "current":
            raise PermissionError
        if state.fault == "root-during-import" and state.imports:
            obj.session.root = 0xDEAD

    monkeypatch.setattr(m, "_identity", lambda fd: (1, 2, 16384))
    obj = m.ReceivedDMABufImport(19, (1, 2, 16384), GPU, current)

    def open_(path, flags):
        assert flags & os.O_CLOEXEC and flags & os.O_NOFOLLOW
        if state.fault == "open-control" or state.fault == "open-GPU" and state.opened:
            raise OSError
        fd = 17 if not state.opened else 18
        state.opened.append(fd)
        return fd

    def fstat(fd):
        return SimpleNamespace(
            st_mode=stat.S_IFREG if state.fault == "device-kind" else stat.S_IFCHR,
            st_uid=1 if state.fault == "device-owner" else 0,
            st_rdev=os.makedev(
                194 if state.fault == "device-major" else 195, 255 if fd == 17 else 0
            ),
        )

    def close(fd):
        state.closed.append(fd)
        if state.fault == "close":
            raise OSError

    class Session:
        def __init__(self, fd, current):
            self.fd, self.current, self.root = fd, current, 0

        def alloc(self, parent, new, kind, body):
            self.current()
            state.allocs.append(kind)
            if kind == 0x41:
                self.root = 0x9000
            if state.fault == "alloc-" + str(kind):
                raise OSError
            self.current()

        def get(self, handle, cmd, body):
            self.current()
            if cmd == 0x201:
                body.ids[0] = 0
            if cmd == 0x205 and state.fault == "device-id":
                body.device = 1
            if cmd == 0x2080014A:
                raw = (
                    GPU if state.fault != "GPU-UUID" else "GPU-00000000-0000-0000-0000-000000000000"
                ).encode()
                body.length = len(raw)
                body.data[: len(raw)] = raw
            if cmd == 0x20800102:
                body.rows[0].data = 1 if state.fault == "mode" else 2
            if state.fault == "metadata":
                raise OSError
            self.current()

    def allocate(fd, root, incoming, current):
        assert (fd, root, incoming) == (17, 0x9000, 19)
        current()
        state.imports.append(1)
        if state.fault == "import-loss":
            raise OSError
        current()

    def ioctl(fd, number, value):
        assert (
            (fd, number) == (17, 0x29)
            and value.root == value.object == 0x9000
            and value.parent == 0
        )
        assert obj.session.root == 0 and obj.root_identity is None
        state.freed.append(value.root)
        if state.fault == "free-loss":
            raise OSError

    monkeypatch.setattr(
        m,
        "os",
        SimpleNamespace(
            getpid=os.getpid,
            open=open_,
            fstat=fstat,
            major=os.major,
            minor=os.minor,
            close=close,
            O_RDWR=os.O_RDWR,
            O_NOFOLLOW=os.O_NOFOLLOW,
            O_CLOEXEC=os.O_CLOEXEC,
        ),
    )
    monkeypatch.setattr(m, "_Session", Session)
    monkeypatch.setattr(m, "_allocate_import", allocate)
    monkeypatch.setattr(m, "_ioctl", ioctl)
    return obj, state


def test_new_own_root_exact_received_FD_and_root_cleanup_not_exporter_adoption(received):
    obj, s = received
    with obj:
        assert obj.created and obj.attempted and s.imports == [1]
        with pytest.raises(ValueError):
            obj.__enter__()
    obj.close()
    assert s.closed == [18, 17] and s.freed == [0x9000]
    assert 19 not in s.closed  # Original receiver, not this root, owns received FD.


@pytest.mark.parametrize(
    "fault",
    [
        "current",
        "open-control",
        "open-GPU",
        "device-kind",
        "device-owner",
        "device-major",
        "alloc-65",
        "alloc-128",
        "alloc-8320",
        "metadata",
        "device-id",
        "GPU-UUID",
        "mode",
        "import-loss",
        "root-during-import",
    ],
)
def test_partial_or_ambiguous_import_no_second_effect_and_only_own_cleanup(received, fault):
    obj, s = received
    s.fault = fault
    with pytest.raises((ValueError, OSError)):
        obj.__enter__()
    s.fault = None
    with pytest.raises(ValueError):
        obj.__enter__()
    obj.close()
    assert len(s.imports) <= 1 and len(s.freed) <= 1
    assert not obj.created and len(s.closed) == len(set(s.closed))


@pytest.mark.parametrize("fault", ["free-loss", "close"])
def test_cleanup_ambiguity_consumed_without_retry(received, fault):
    obj, s = received
    obj.__enter__()
    s.fault = fault
    with pytest.raises(RuntimeError):
        obj.close()
    obj.close()
    assert obj.cleanup_failed and s.freed == [0x9000] and s.closed == [18, 17]


@pytest.mark.parametrize("field", ["root", "fd", "current"])
def test_binding_drift_rejects_and_cleans_original_root_only(received, field):
    obj, s = received
    obj.__enter__()
    setattr(obj.session, field, 0xDEAD if field != "current" else lambda: None)
    with pytest.raises(ValueError):
        obj._fresh()
    obj.close()
    assert s.freed == [0x9000]


@pytest.mark.parametrize("thread", [False, True])
def test_child_importer_cannot_be_adopted_by_other_owner(received, thread):
    obj, s = received
    p, t = obj.owner
    obj.owner = (p, t + 1) if thread else (p + 1, t)
    for method in (obj.__enter__, obj.close):
        with pytest.raises(ValueError):
            method()
    assert not s.opened


def sources():
    return {n: "# TEST reviewed provider" for n in recipient.IMPORT_PROVIDERS}


@pytest.mark.parametrize(
    "fault", ["type", "missing", "extra", "nontext", "empty", "nul", "oversize", "aggregate"]
)
def test_child_sources_closed_before_effect(fault):
    value = sources()
    if fault == "type":
        value = []
    elif fault == "missing":
        value.pop(next(iter(value)))
    elif fault == "extra":
        value["foreign.module"] = "x"
    elif fault == "nontext":
        value[next(iter(value))] = b"x"
    elif fault == "empty":
        value[next(iter(value))] = ""
    elif fault == "nul":
        value[next(iter(value))] = "\0"
    elif fault == "oversize":
        value[next(iter(value))] = "x" * (128 * 1024 + 1)
    else:
        value = {n: "x" * (17 * 1024) for n in value}
    with pytest.raises(ValueError):
        recipient._sources(value)


def test_reviewed_sources_immutable_copy_and_exact_digest():
    value = sources()
    copied, digest = recipient._sources(value)
    value[next(iter(value))] = "changed"
    import hashlib

    assert (
        copied != value
        and digest
        == hashlib.sha256(
            json.dumps(copied, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode()
        ).hexdigest()
    )


@pytest.mark.parametrize("fault", ["none", "fd", "tid", "missing", "not-closed", "unexpected"])
def test_original_child_import_ACK_private_identity_or_rejection(monkeypatch, fault):
    from test_runtime_rm_dmabuf_recipient import recipient as fixture

    obj, ref, s = fixture.__wrapped__(monkeypatch)
    obj.import_packet = dict(TEST=True)
    # Wrap each private socket's original TEST recvmsg, never a native FD.
    make = recipient.socket.socketpair

    def pair(*args):
        a, b = make(*args)
        base = a.recvmsg

        def recv(size):
            raw, anc, flags, addr = base(size)
            v = json.loads(raw)
            if v["phase"] == "held":
                v.update(import_input_fd=29, import_creator_tid=71, input_FD_closed=True)
                if fault == "fd":
                    v["import_input_fd"] = True
                if fault == "tid":
                    v["import_creator_tid"] = 72
                if fault == "missing":
                    del v["import_input_fd"]
                if fault == "not-closed":
                    v["input_FD_closed"] = False
                if fault == "unexpected":
                    v["extra"] = 1
            return json.dumps(v).encode(), anc, flags, addr

        a.recvmsg = recv
        return a, b

    monkeypatch.setattr(recipient.socket, "socketpair", pair)
    if fault == "none":
        with obj:
            assert obj.import_identity == (71, 71, 29)
            obj.finish("normal")
    else:
        with pytest.raises(ValueError):
            obj.__enter__()
        assert obj.import_identity is None and not obj.held
    assert s.sends.count(b"FD") == 1


@pytest.mark.parametrize(
    "fault",
    [
        "none",
        "fd",
        "creator",
        "owner",
        "current",
        "not-held",
        "no-import",
        "wrong-pid",
        "wrong-type",
    ],
)
def test_parent_trace_original_child_namespace_not_parent_FD_or_owner(monkeypatch, fault):
    from test_runtime_rm_dmabuf_import_trace import reader

    trace, _, state = reader.__wrapped__(monkeypatch)
    obj = object.__new__(recipient.OwnDMABufRecipient)
    obj.held = True
    obj.owner = trace.owner
    obj.current = trace.current
    obj._fresh = lambda: None
    obj.child = SimpleNamespace(pid=71)
    obj.import_packet = dict(TEST=True)
    obj.import_identity = (71, 71, 29)
    state.rows = {0x7000: (3, 0x8000, 29, 71 << 32 | 71)}
    if fault == "fd":
        obj.import_identity = (71, 71, 30)
    if fault == "creator":
        state.rows[0x7000] = (3, 0x8000, 29, 41 << 32 | 41)
    if fault == "owner":
        obj.owner = (99, 99)
    if fault == "current":
        obj.current = lambda: None
    if fault == "not-held":
        obj.held = False
    if fault == "no-import":
        obj.import_packet = None
    if fault == "wrong-pid":
        obj.child.pid = 72
    if fault == "wrong-type":
        obj = SimpleNamespace()
    if fault == "none":
        value = trace.sample_for_recipient(obj)
        assert (
            value["positive_same_import_release_returns"] == 1
            and not value["exporter_or_peer_or_whole_return_verified"]
        )
    else:
        with pytest.raises(ValueError):
            trace.sample_for_recipient(obj)


@pytest.mark.parametrize("mode", ["normal", "kill"])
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
        "trace-enter5",
        "reference-enter",
        "reference-original",
        "reference-duplicate",
        "recipient-enter",
        "recipient-finish",
        "recipient-close",
        "recipient-report",
        "import-sample",
        "sample7",
        "errors7",
        "coverage",
    ],
)
def test_cross_process_import_probe_ports_failure_cleanup(monkeypatch, mode, fault):
    from test_runtime_rm_shared_probe import (
        test_whole_own_probe_partial_failure_closes_each_root_and_fd_once as run,
    )

    run(
        monkeypatch,
        fault,
        True,
        dma=True,
        dmabuf=True,
        recipient_exit=mode,
        recipient_import_sources=sources(),
    )


@pytest.mark.parametrize("value", [{}, [], False, sources()])
def test_child_import_sources_without_recipient_rejected_before_context(monkeypatch, value):
    monkeypatch.setattr(shared, "_context", lambda *a, **k: pytest.fail("no native IO"))
    with pytest.raises(ValueError):
        shared.probe(
            boot_id="TEST", gpu_uuid="TEST", current=lambda: None, recipient_import_sources=value
        )
