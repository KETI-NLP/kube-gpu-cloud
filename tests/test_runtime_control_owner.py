"""Real loopback mTLS/listener/drain; native/kernel/GPU inputs are TEST only."""

# ruff: noqa: F401,F811
import multiprocessing
import os
import socket
import threading
import time
from concurrent.futures import ThreadPoolExecutor
from contextlib import contextmanager

import pytest
import test_runtime_gpu_node as nodes
from gpu_platform_agent import runtime_control_transport as control
from gpu_platform_agent.runtime_control_owner import RuntimeControlOwner
from test_runtime_control_transport import certificates, contexts
from test_runtime_cri_owner import running

target = nodes.target
elf = nodes.elf
native_setup = nodes.native_setup
native_os = nodes.native_os
head = nodes.head
handler_setup = nodes.handler_setup
gpu_setup = nodes.gpu_setup
prepared = nodes.prepared


@contextmanager
def installed(prepared, certificates, *, workers=2):
    with nodes.reopened(prepared) as node:
        server_context, client_context = contexts(certificates)
        calls = []

        def authorize(identity, target, custody, operation):
            assert identity == certificates["controller"][2]
            assert node.handler.authority.mutex._is_owned()
            calls.append(operation)

        server = control.RuntimeControlServer(node, server_context, authorize=authorize)
        with socket.socket() as listener:
            listener.bind(("127.0.0.1", 0))  # TEST installer, never production owner.
            listener.listen(16)
            listener.setblocking(False)
            owner = RuntimeControlOwner(listener, server, workers=workers)
            client = control.RuntimeControlClient(
                listener.getsockname(), "node.invalid", certificates["server"][2], client_context
            )
            try:
                yield owner, listener, client, node, calls
            finally:
                owner.close()


def wait_for(predicate):
    until = time.monotonic() + 5
    while not predicate():
        assert time.monotonic() < until
        threading.Event().wait(0.005)


def test_original_socket_server_TLS_and_same_owner_restart_keep_known_effect(
    prepared, certificates
):
    with installed(prepared, certificates) as (owner, listener, client, node, calls):
        pin = owner.listener_identity, listener.getsockname()
        assert owner.channel.fileno() != listener.fileno()
        with running(owner):
            assert client.dispatch(nodes.request(node, "create"))["native_invoked"]
        assert owner.active == 0 and owner.completed == 1
        before = node.handler.authority.journal.bundle()
        with running(owner):
            assert not client.dispatch(nodes.request(node, "create"))["native_invoked"]
        assert node.handler.authority.journal.bundle() == before
        assert (owner.listener_identity, listener.getsockname()) == pin
        assert calls == ["create", "create"] and owner.completed == 2
        owner.close()
        assert listener.fileno() >= 0 and listener.getsockname() == pin[1]


def test_bounded_workers_stop_and_close_wait_for_accepted_calls_not_native_cancellation(
    prepared, certificates, monkeypatch
):
    with installed(prepared, certificates) as (owner, listener, client, node, _):
        entered, release = threading.Event(), threading.Event()
        effects = []

        def dispatch(request):
            # Explicit TEST Node port; no physical/native effect here.
            entered.set()
            assert release.wait(10)
            effects.append(request["operation"])
            return dict(
                target_sha256=node.target_sha256,
                operation=request["operation"],
                native_invoked=False,
            )

        with monkeypatch.context() as patch, ThreadPoolExecutor(2) as pool:
            patch.setattr(node, "dispatch", dispatch)
            with running(owner) as (stop, task):
                jobs = [
                    pool.submit(client.dispatch, nodes.request(node, "state")) for _ in range(2)
                ]
                try:
                    assert entered.wait(5)
                    wait_for(lambda: owner.active == 2)
                    stop.set()
                    with pytest.raises(ValueError):
                        owner.close()
                    assert not task.done() and owner.peak == 2 and not effects
                finally:
                    release.set()
                assert all(job.result(timeout=10)["native_invoked"] is False for job in jobs)
            assert owner.active == 0 and owner.completed == 2 and effects == ["state", "state"]
        assert listener.fileno() >= 0


def test_no_competing_accept_owner_and_no_duplicate_FD_leak(prepared, certificates):
    with installed(prepared, certificates) as (owner, listener, _, _, _):
        before = set(os.listdir("/proc/self/fd"))
        with pytest.raises(ValueError):
            RuntimeControlOwner(listener, owner.server)
        assert set(os.listdir("/proc/self/fd")) == before
        with running(owner):
            wait_for(lambda: owner.accept_ready.is_set())
            with pytest.raises(ValueError):
                owner.run(threading.Event())
            assert owner.accept_ready.is_set()
        owner.close()
        replacement = RuntimeControlOwner(listener, owner.server)
        replacement.close()  # Same retained original socket, no bind/recreation.


@pytest.mark.parametrize("workers", [0, 33, True, 1.5])
def test_bad_capacity_does_not_duplicate_or_modify_shared_socket(prepared, certificates, workers):
    with installed(prepared, certificates) as (owner, listener, _, _, _):
        before, address = set(os.listdir("/proc/self/fd")), listener.getsockname()
        with pytest.raises(ValueError):
            RuntimeControlOwner(listener, owner.server, workers=workers)
        assert set(os.listdir("/proc/self/fd")) == before
        assert not listener.getblocking() and listener.getsockname() == address


@pytest.mark.parametrize("fault", ["node", "context", "authorize", "target", "pid", "blocking"])
def test_transport_policy_drift_is_rejected_not_recaptured(
    prepared, certificates, monkeypatch, fault
):
    with installed(prepared, certificates) as (owner, listener, _, _, _):
        with monkeypatch.context() as patch:
            if fault == "node":
                patch.setattr(owner.server, "node", object())
            elif fault == "context":
                patch.setattr(owner.server, "context", contexts(certificates)[0])
            elif fault == "authorize":
                patch.setattr(owner.server, "authorize", lambda *_: None)
            elif fault == "target":
                patch.setattr(owner.server, "target_sha256", "f" * 64)
            elif fault == "pid":
                patch.setattr(owner, "owner_pid", os.getpid() + 1)
            else:
                listener.setblocking(True)  # The duplicate shares the OFD flag.
            try:
                with pytest.raises(ValueError):
                    owner._current()
            finally:
                listener.setblocking(False)
        owner._current()


def test_handler_failure_is_sanitized_and_releases_capacity(prepared, certificates, monkeypatch):
    with installed(prepared, certificates) as (owner, _, client, node, _):
        with running(owner):
            with monkeypatch.context() as patch:
                patch.setattr(
                    node,
                    "dispatch",
                    lambda *_: (_ for _ in ()).throw(ValueError("TEST private error")),
                )
                with pytest.raises(
                    control.RuntimeControlError, match="RuntimeControlOutcomeUnavailable"
                ):
                    client.dispatch(nodes.request(node, "create"))
                wait_for(lambda: owner.completed == 1)
            assert owner.rejected == 1 and owner.active == 0
            assert client.dispatch(nodes.request(node, "create"))["native_invoked"]
        assert owner.completed == 2 and owner.rejected == 1


def test_fork_rejected_before_parent_running_mutex_and_parent_remains_usable(
    prepared, certificates
):
    with installed(prepared, certificates) as (owner, _, client, node, _):
        receiver, sender = multiprocessing.get_context("fork").Pipe(duplex=False)

        def child():
            try:
                owner.run(threading.Event())
            except ValueError:
                sender.send(True)

        proc = multiprocessing.get_context("fork").Process(target=child)
        try:
            with running(owner):
                proc.start()
                assert receiver.poll(5) and receiver.recv() is True
                proc.join(5)
                assert proc.exitcode == 0
                assert client.dispatch(nodes.request(node, "create"))["native_invoked"]
        finally:
            if proc.is_alive():
                proc.terminate()  # This TEST's CPU child only.
                proc.join(5)
            receiver.close()
            sender.close()
