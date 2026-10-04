"""Real retained listener/peer/threads/journal; native authority remains fixtures."""

import multiprocessing
import os
import socket
import tempfile
import threading
import time
from concurrent.futures import ThreadPoolExecutor
from contextlib import contextmanager
from dataclasses import asdict, replace
from pathlib import Path

import pytest
import test_runtime_cri as f
from gpu_platform_agent import runtime_bootstrap as bootstrap
from gpu_platform_agent import runtime_cri_owner as service
from gpu_platform_agent import runtime_cri_transport as ipc
from gpu_platform_agent.allocation_outbox import AllocationOutbox
from gpu_platform_agent.runtime_allocation_head import RuntimeAllocationHeadReader
from gpu_platform_agent.scoped_runc import DirectoryPin
from gpu_platform_evidence import canonical

target = f.target
elf = f.elf
native_setup = f.native_setup
native_os = f.native_os
head = f.head
cri_elf = f.cri_elf
setup = f.setup


@contextmanager
def installed(h, *, workers=4, authorize=None):
    with tempfile.TemporaryDirectory(prefix="gowner-", dir="/tmp") as directory:
        path = directory + "/ipc"
        with socket.socket(socket.AF_UNIX, socket.SOCK_SEQPACKET) as listener:
            listener.bind(path)
            os.chmod(path, 0o600)
            listener.listen(64)
            listener.setblocking(False)
            parent, pin = DirectoryPin.capture(directory), ipc.SocketPin.capture(path)
            auth = authorize or (lambda *_: None)  # TEST ONLY, never installed authority.
            owner = service.CRIOwner(
                listener,
                path,
                parent,
                pin,
                resolve_handler=lambda _: h,
                authorize=auth,
                workers=workers,
            )
            receipt = Path(directory) / "client.json"
            raw = canonical(owner.client_record())
            receipt.write_bytes(raw)
            receipt.chmod(0o600)
            client = ipc.client_from_receipt(str(receipt))
            try:
                yield owner, listener, client, receipt, raw
            finally:
                owner.close()


@contextmanager
def running(owner):
    stop = threading.Event()
    with ThreadPoolExecutor(max_workers=1) as pool:
        task = pool.submit(owner.run, stop)
        try:
            until = time.monotonic() + 5
            while not owner.running.locked():
                assert not task.done() and time.monotonic() < until
                time.sleep(0.005)
            yield stop, task
        finally:
            stop.set()
            task.result(timeout=20)


def null_create(client, h):
    with open(os.devnull, "rb+") as null:
        return client.invoke(f.args(h), stdio=(null.fileno(),) * 3)


@pytest.mark.parametrize("loss", ["none", "response", "receipt"])
def test_retained_listener_same_receipt_and_bootstrap_restart_without_reexecution(
    setup, tmp_path, monkeypatch, loss
):
    h = setup[0]
    sha, directory = f.retained(setup, tmp_path)
    original_send, original_append = ipc.send, setup[1].journal.append
    if loss == "response":

        def send(channel, value, limit, fds=()):
            if "result" in value:
                raise OSError("private response loss")
            return original_send(channel, value, limit, fds)

        monkeypatch.setattr(ipc, "send", send)
    elif loss == "receipt":

        def append(kind, *args):
            if kind == "Receipt":
                raise OSError("private native receipt loss")
            return original_append(kind, *args)

        setup[1].journal.append = append
    with installed(h) as (owner, listener, client, receipt, raw):
        with running(owner):
            if loss == "none":
                assert null_create(client, h)[0]["native_invoked"]
            else:
                with pytest.raises(ipc.CRITransportError):
                    null_create(client, h)
        assert owner.active == 0 and owner.completed == 1
        owner.close()
        monkeypatch.setattr(ipc, "send", original_send)
        setup[1].journal.append = original_append
        assert listener.fileno() >= 0 and receipt.read_bytes() == raw
        setup[1].close()
        with bootstrap.restore(
            directory,
            sha,
            current_reader=lambda *_: setup[5][0],
            head_reader=setup[4],
            os_reader=setup[3].reader,
            clock=lambda: setup[6][0],
        ) as restored:
            record = ipc.client_from_receipt(str(receipt))
            again = service.CRIOwner(
                listener,
                client.path,
                client.parent_pin,
                client.socket_pin,
                resolve_handler=lambda _: restored,
                authorize=lambda *_: None,
            )
            try:
                with running(again):
                    if loss == "receipt":
                        with pytest.raises(ipc.CRITransportError):
                            null_create(record, restored)
                    else:
                        assert not null_create(record, restored)[0]["native_invoked"]
                    assert record.invoke(f.args(restored, "kill"))[0]["native_invoked"]
                assert receipt.read_bytes() == raw
            finally:
                again.close()
    assert f.calls(setup) == ["create", "kill"]


def test_bounded_workers_kernel_backlog_and_stop_drain_does_not_cancel_native(setup):
    entered, release = threading.Event(), threading.Event()

    def authorize(*_):
        entered.set()
        assert release.wait(10)

    h = setup[0]
    with installed(h, workers=1, authorize=authorize) as (owner, _, client, receipt, raw):
        with ThreadPoolExecutor(max_workers=3) as pool:
            stop = threading.Event()
            task = pool.submit(owner.run, stop)
            first = pool.submit(null_create, client, h)
            assert entered.wait(5)
            with socket.socket(socket.AF_UNIX, socket.SOCK_SEQPACKET) as queued:
                queued.connect(client.path)
                # New connection sits in kernel backlog, not an unbounded work queue.
                stop.set()
                with pytest.raises(service.CRIOwnerError):
                    owner.close()
                assert not task.done() and owner.active == owner.peak == 1
                release.set()
                assert first.result(timeout=10)[0]["native_invoked"]
                task.result(timeout=10)
        assert owner.completed == 1 and owner.active == owner.rejected == 0
        assert receipt.read_bytes() == raw
    assert f.calls(setup) == ["create"]


def test_32_calls_one_original_effect_with_bounded_service_workers(setup):
    h = setup[0]
    with installed(h, workers=3) as (owner, _, client, _, _), running(owner):
        with ThreadPoolExecutor(max_workers=32) as pool:
            values = [pool.submit(null_create, client, h) for _ in range(32)]
            assert sum(v.result(timeout=20)[0]["native_invoked"] for v in values) == 1
    assert owner.peak <= 3 and owner.completed == 32 and owner.active == owner.rejected == 0
    assert f.calls(setup) == ["create"]


def test_rejected_peer_does_not_crash_service_or_erase_native_receipt(setup):
    calls = []

    def authorize(*_):
        calls.append(1)
        if len(calls) == 1:
            raise ValueError("private detail")

    h = setup[0]
    with installed(h, authorize=authorize) as (owner, _, client, _, _), running(owner):
        with pytest.raises(ipc.CRITransportError):
            null_create(client, h)
        assert null_create(client, h)[0]["native_invoked"]
    assert owner.completed == 2 and owner.rejected == 1
    assert f.calls(setup) == ["create"]


@pytest.mark.parametrize("change", ["socket", "parent", "nonblocking", "pid", "closed"])
def test_runtime_listener_drift_not_recaptured_or_dispatched(setup, change):
    h = setup[0]
    with installed(h) as (owner, listener, client, receipt, raw):
        if change == "socket":
            Path(client.path).chmod(0o666)
        elif change == "parent":
            Path(client.path).parent.chmod(0o755)
        elif change == "nonblocking":
            listener.setblocking(True)
        elif change == "pid":
            owner.owner_pid = -1
        else:
            owner.close()
        try:
            with pytest.raises(service.CRIOwnerError):
                owner.run(threading.Event())
            with pytest.raises(service.CRIOwnerError):
                owner.client_record()
            assert receipt.read_bytes() == raw
            assert Path(client.path).exists()
        finally:
            owner.owner_pid = os.getpid()
    assert not f.calls(setup)


@pytest.mark.parametrize("workers", [0, 33, True, 1.5])
def test_bad_capacity_has_no_descriptor_leak(setup, workers):
    with installed(setup[0]) as (_, listener, client, _, _):
        count = len(os.listdir("/proc/self/fd"))
        with pytest.raises(service.CRIOwnerError):
            service.CRIOwner(
                listener,
                client.path,
                client.parent_pin,
                client.socket_pin,
                resolve_handler=lambda _: setup[0],
                authorize=lambda *_: None,
                workers=workers,
            )
        assert len(os.listdir("/proc/self/fd")) == count


def test_no_second_accept_loop_and_close_keeps_original_listener(setup):
    with installed(setup[0]) as (owner, listener, _, _, _):
        with running(owner):
            # Hold the same service's original running lock; second loop rejected.
            with pytest.raises(service.CRIOwnerError):
                owner.run(threading.Event())
        owner.close()
        owner.close()
        assert listener.fileno() >= 0 and not listener.getblocking()


@pytest.mark.parametrize("port", ["resolve_handler", "authorize"])
def test_no_optional_provider_or_authorizer(setup, port):
    with installed(setup[0]) as (_, listener, client, _, _):
        values = {"resolve_handler": lambda _: setup[0], "authorize": lambda *_: None}
        values[port] = None
        with pytest.raises(service.CRIOwnerError):
            service.CRIOwner(listener, client.path, client.parent_pin, client.socket_pin, **values)


def test_receipt_is_same_existing_protocol_no_new_authority_fields(setup):
    with installed(setup[0]) as (owner, _, client, _, _):
        assert owner.client_record() == {
            "profile": ipc.PROFILE,
            "socket_path": client.path,
            "parent_pin": asdict(client.parent_pin),
            "socket_pin": asdict(client.socket_pin),
            "peer_uid": os.getuid(),
            "peer_gid": os.getgid(),
        }


def test_duplicate_owner_instance_cannot_double_capacity_or_steal_listener(setup):
    with installed(setup[0]) as (owner, listener, client, _, _):
        before = len(os.listdir("/proc/self/fd"))
        with pytest.raises(service.CRIOwnerError):
            service.CRIOwner(
                listener,
                client.path,
                client.parent_pin,
                client.socket_pin,
                resolve_handler=lambda _: setup[0],
                authorize=lambda *_: None,
            )
        assert len(os.listdir("/proc/self/fd")) == before
        assert owner.client_record()["socket_pin"] == asdict(client.socket_pin)


@pytest.mark.parametrize(
    "change", ["blocking", "path", "parent-pin", "socket-pin", "unlistening", "protocol"]
)
def test_listener_installation_contract_never_auto_binds_or_recaptures(setup, change):
    with installed(setup[0]) as (_, listener, client, receipt, raw):
        path, parent, pin = client.path, client.parent_pin, client.socket_pin
        other = None
        if change == "blocking":
            listener.setblocking(True)
        elif change == "path":
            path += "-not-original"
        elif change == "parent-pin":
            parent = replace(parent, inode=parent.inode + 1)
        elif change == "socket-pin":
            pin = replace(pin, inode=pin.inode + 1)
        else:
            other = socket.socket(
                socket.AF_UNIX,
                socket.SOCK_STREAM if change == "protocol" else socket.SOCK_SEQPACKET,
            )
            listener = other
        before = len(os.listdir("/proc/self/fd"))
        try:
            with pytest.raises(service.CRIOwnerError):
                service.CRIOwner(
                    listener,
                    path,
                    parent,
                    pin,
                    resolve_handler=lambda _: setup[0],
                    authorize=lambda *_: None,
                )
            assert len(os.listdir("/proc/self/fd")) == before
            assert receipt.read_bytes() == raw
            assert not Path(client.path + "-not-original").exists()
        finally:
            if other is not None:
                other.close()


def test_submission_failure_closes_accepted_channel_and_releases_capacity(setup, monkeypatch):
    class FailedExecutor(ThreadPoolExecutor):
        def submit(self, *_args, **_kwargs):
            raise RuntimeError("private scheduler failure")

    monkeypatch.setattr(service, "ThreadPoolExecutor", FailedExecutor)
    with installed(setup[0]) as (owner, _, client, _, _):
        before = len(os.listdir("/proc/self/fd"))
        with (
            ThreadPoolExecutor(max_workers=1) as pool,
            socket.socket(socket.AF_UNIX, socket.SOCK_SEQPACKET) as channel,
        ):
            task = pool.submit(owner.run, threading.Event())
            channel.connect(client.path)
            with pytest.raises(service.CRIOwnerError):
                task.result(timeout=5)
        assert owner.active == owner.completed == 0
        assert len(os.listdir("/proc/self/fd")) == before
    assert not f.calls(setup)


def test_path_loss_after_accept_prevents_dispatch_and_closes_kernel_queued_rights(
    setup, monkeypatch
):
    with installed(setup[0]) as (owner, _, client, receipt, raw), open(os.devnull, "rb+") as null:
        original = owner._current
        stages = []

        def current():
            stages.append(1)
            if len(stages) == 4:  # run, loop, before accept, AFTER accept
                Path(client.path).chmod(0o666)
            original()

        monkeypatch.setattr(owner, "_current", current)
        before = len(os.listdir("/proc/self/fd"))
        with (
            ThreadPoolExecutor(max_workers=1) as pool,
            socket.socket(socket.AF_UNIX, socket.SOCK_SEQPACKET) as channel,
        ):
            channel.connect(client.path)
            ipc.send(
                channel,
                {
                    "profile": ipc.PROFILE,
                    "nonce": "11111111-1111-4111-8111-111111111111",
                    "argv": f.args(setup[0]),
                },
                ipc.REQUEST_LIMIT,
                (null.fileno(),) * 3,
            )
            task = pool.submit(owner.run, threading.Event())
            with pytest.raises(service.CRIOwnerError):
                task.result(timeout=5)
        assert len(os.listdir("/proc/self/fd")) == before
        assert owner.active == owner.completed == 0 and receipt.read_bytes() == raw
    assert not f.calls(setup)


def test_distinct_owner_processes_restore_same_journal_and_retained_manager_socket(setup, tmp_path):
    h = setup[0]
    sha, directory = f.retained(setup, tmp_path)
    setup[1].close()
    with installed(h) as (owner, listener, client, receipt, raw):
        owner.close()

        def child(control):
            stop = threading.Event()
            box = None
            try:
                # A fork-inherited reader correctly rejects its old owner PID.
                # Reopen the SAME outbox without a signing key, then build this
                # process' reader; never overwrite owner_pid or mint new state.
                original = setup[4]
                original.box.close()
                box = AllocationOutbox(
                    original.box.directory, original.box.registered, threadsafe=True
                )
                current_head = RuntimeAllocationHeadReader(
                    box,
                    original.remote,
                    h.native.target,
                    registration_sha256=original.registration_sha256,
                    session_id=original.session_id,
                    max_age=original.max_age,
                    clock=lambda: setup[6][0],
                )
                with bootstrap.restore(
                    directory,
                    sha,
                    current_reader=lambda *_: setup[5][0],
                    head_reader=current_head,
                    os_reader=setup[3].reader,
                    clock=lambda: setup[6][0],
                ) as restored:
                    node = service.CRIOwner(
                        listener,
                        client.path,
                        client.parent_pin,
                        client.socket_pin,
                        resolve_handler=lambda _: restored,
                        authorize=lambda *_: None,
                    )

                    def stopping():
                        control.recv()
                        stop.set()

                    monitor = threading.Thread(target=stopping, daemon=True)
                    monitor.start()
                    control.send(("ready", os.getpid()))
                    try:
                        node.run(stop)
                    finally:
                        node.close()
                    monitor.join(timeout=5)
                control.send(("finished", os.getpid()))
            except Exception:
                control.send(("failed", os.getpid()))
                raise RuntimeError("local owner process failure") from None
            finally:
                if box is not None:
                    box.close()
                control.close()

        context = multiprocessing.get_context("fork")
        pids = []
        for repeat in range(2):
            parent, worker = context.Pipe()
            process = context.Process(target=child, args=(worker,))
            process.start()
            worker.close()
            try:
                assert parent.poll(10)
                assert parent.recv() == ("ready", process.pid)
                pids.append(process.pid)
                assert null_create(client, h)[0]["native_invoked"] is (repeat == 0)
                parent.send("stop")
                assert parent.poll(10)
                assert parent.recv() == ("finished", process.pid)
                process.join(timeout=10)
                assert process.exitcode == 0
            finally:
                if process.is_alive():
                    process.terminate()  # This exact disposable fixture child only.
                    process.join(timeout=10)
                parent.close()
        assert len(set(pids)) == 2 and os.getpid() not in pids
        assert receipt.read_bytes() == raw and listener.fileno() >= 0
    assert f.calls(setup) == ["create"]
