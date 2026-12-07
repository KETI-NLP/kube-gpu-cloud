"""Actual Unix/SCM_RIGHTS/kernel PID objects; bootstrap/native ports TEST.

Publication ACK and retained FD copies are NOT signed/native/GPU authority.
"""

import json
import os
import select
import signal
import socket
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from contextlib import ExitStack
from dataclasses import asdict
from uuid import uuid4

import pytest
import test_runtime_kubelet_whole_resources as fixtures
from gpu_platform_agent import runtime_kubelet_command as command
from gpu_platform_agent import runtime_kubelet_fd_custody as module
from gpu_platform_agent.runtime_cri_peer import KernelProcessHandle, ShimIdentity
from gpu_platform_agent.runtime_cri_transport import send
from test_runtime_kubelet_resources import custody

target = fixtures.target
declaration = fixtures.declaration
coordinator = fixtures.coordinator
prepared = fixtures.prepared
bridge_binary = fixtures.bridge_binary
envelope = fixtures.envelope
bound = fixtures.bound
whole = fixtures.whole


@pytest.fixture
def original(whole, monkeypatch):
    value, write, primary, _ = whole
    os.chmod(primary[0].getpeername(), 0o600)
    with ExitStack() as stack:
        guard = custody(stack, value, write)
        resources = stack.enter_context(
            command.OriginalKubeletResources(value, guard, primary=primary)
        )
        manager = stack.enter_context(KernelProcessHandle(ShimIdentity.inspect_kernel(os.getpid())))
        receiver = module.OriginalFrontendCustodian(
            guard,
            manager,
            kubelet=resources.kubelet,
            primary=primary,
            path=resources.path,
            parent_pin=resources.parent,
        )
        # Same SELF direct API test. Actual external producer process test is
        # separate; official private configuration requires distinct manager.
        a, b = socket.socketpair(socket.AF_UNIX, socket.SOCK_SEQPACKET)
        stack.callback(a.close)
        stack.callback(b.close)
        yield dict(
            guard=guard,
            resources=resources,
            manager=manager,
            receiver=receiver,
            a=a,
            b=b,
            primary=primary,
            value=value,
        )
        if receiver.resources is not None:
            receiver.resources.close()


@pytest.mark.parametrize("mode", [0o700, 0o711])
def test_original_publication_retains_exact_copies_not_creation_authority(original, mode):
    s = original
    resources = s["resources"]
    # Only the external runtime directory can be searchable. Keep the
    # installer's private listener in its separate 0700 directory.
    origin = os.path.dirname(s["primary"][0].getpeername())
    os.chmod(origin, mode)
    fd = resources.listener.fileno()
    before = os.fstat(fd)
    with ThreadPoolExecutor(max_workers=1) as pool:
        pending = pool.submit(s["receiver"].accept, s["b"])
        sha = module.publish_resources(resources, s["guard"], s["a"], s["manager"])
        held = pending.result(10)
    assert sha == module.digest(held.record)
    answer = held.inherited()
    assert set(answer) == {"listener", "kubelet", "primary_origin"}
    assert answer["listener"]["fd"] != fd
    assert os.fstat(answer["listener"]["fd"]) == before
    assert module.identity(answer["kubelet"]["identity"]) == resources.kubelet.inspect()
    assert module.identity(answer["primary_origin"]["identity"]) == s["primary"][1].inspect()
    held.close()
    assert os.fstat(fd) == before and resources.kubelet.inspect()
    assert os.path.exists(resources.path)


def test_primary_publication_denies_group_writable_directory(original):
    path = original["primary"][0].getpeername()
    pins = module.primary_socket_pins(path)
    os.chmod(os.path.dirname(path), 0o731)
    try:
        with pytest.raises(ValueError):
            module.resource_record(original["resources"])
        assert original["receiver"].resources is None
    finally:
        os.chmod(os.path.dirname(path), pins[0].mode & 0o777)


@pytest.mark.parametrize(
    "bad",
    [
        "count",
        "swapped",
        "listener",
        "path",
        "kernel",
        "primary-path",
        "blocking",
        "nonce",
        "profile",
        "extra",
    ],
)
def test_rejected_publication_closes_only_received_copies_never_repins(original, bad):
    s = original
    record = module.resource_record(s["resources"])
    query = dict(profile=module.PROFILE, nonce=str(uuid4()), resources=record)
    fds = (s["resources"].listener.fileno(), s["resources"].kubelet.fd, s["primary"][1].fd)
    if bad == "count":
        fds = fds[:2]
    elif bad == "swapped":
        fds = (fds[0], fds[2], fds[1])
    elif bad == "listener":
        record["listener"]["descriptor_pin"]["inode"] += 1
    elif bad == "path":
        record["listener"]["path"] += "-foreign"
    elif bad == "kernel":
        record["kubelet"]["identity"]["start_ticks"] += 1
    elif bad == "primary-path":
        record["primary_origin"]["path"] += "-foreign"
    elif bad == "blocking":
        s["resources"].listener.setblocking(True)
    elif bad == "nonce":
        query["nonce"] = "bad"
    elif bad == "profile":
        query["profile"] = "foreign"
    else:
        query["authority"] = True
    before = {fd: os.fstat(fd) for fd in fds}
    send(s["a"], query, module.LIMIT, fds)
    with pytest.raises((ValueError, OSError)):
        s["receiver"].accept(s["b"])
    assert s["receiver"].resources is None and s["receiver"].attempted
    for fd, pin in before.items():
        assert os.fstat(fd) == pin
    assert os.path.exists(s["resources"].path)
    if bad == "blocking":
        assert os.get_blocking(s["resources"].listener.fileno())


def test_ACK_loss_retains_original_copies_and_denies_second_publication(original, monkeypatch):
    s = original
    record = module.resource_record(s["resources"])
    query = dict(profile=module.PROFILE, nonce=str(uuid4()), resources=record)
    send(
        s["a"],
        query,
        module.LIMIT,
        (s["resources"].listener.fileno(), s["resources"].kubelet.fd, s["primary"][1].fd),
    )
    monkeypatch.setattr(
        module, "send", lambda *a, **kw: (_ for _ in ()).throw(OSError("TEST lost ACK"))
    )
    with pytest.raises(OSError):
        s["receiver"].accept(s["b"])
    held = s["receiver"].resources
    assert held is not None
    held.current()
    with pytest.raises(ValueError):
        s["receiver"].accept(s["b"])
    assert held.inherited()["listener"]["path"] == s["resources"].path


@pytest.mark.parametrize("bad", ["integer", "nonce", "sha", "rights"])
def test_invalid_ACK_never_accepts_and_manager_preserves_original_copies(
    original, monkeypatch, bad
):
    s = original
    original_send = module.send

    def changed(channel, value, limit, fds=()):
        if "metadata_only" in value:
            value = dict(value)
            if bad == "integer":
                value["metadata_only"] = 1  # Python True == 1 is NOT an exact wire contract.
            elif bad == "nonce":
                value["nonce"] = str(uuid4())
            elif bad == "sha":
                value["resources_sha256"] = "0" * 64
            else:
                fds = (s["resources"].kubelet.fd,)
        return original_send(channel, value, limit, fds)

    monkeypatch.setattr(module, "send", changed)
    with ThreadPoolExecutor(max_workers=1) as pool:
        pending = pool.submit(s["receiver"].accept, s["b"])
        with pytest.raises(ValueError):
            module.publish_resources(s["resources"], s["guard"], s["a"], s["manager"])
        held = pending.result(10)
    held.current()
    s["resources"].current()
    assert s["receiver"].resources is held
    with pytest.raises(ValueError):
        s["receiver"].accept(s["b"])


@pytest.mark.parametrize("bad", ["record", "closed", "socket"])
def test_retained_metadata_tamper_or_loss_never_adopts_a_replacement(original, bad):
    s = original
    with ThreadPoolExecutor(max_workers=1) as pool:
        pending = pool.submit(s["receiver"].accept, s["b"])
        module.publish_resources(s["resources"], s["guard"], s["a"], s["manager"])
        held = pending.result(10)
    if bad == "record":
        held.record["listener"]["path"] += "-foreign"
    elif bad == "closed":
        held.close()
    else:
        os.unlink(s["resources"].path)
    with pytest.raises((ValueError, OSError)):
        held.inherited()
    assert s["resources"].listener.fileno() >= 0


@pytest.mark.parametrize("nonblocking", [False, True])
def test_publication_dup_wrapper_preserves_original_shared_OFD_flags(original, nonblocking):
    import fcntl

    s = original
    s["a"].setblocking(not nonblocking)
    flags = fcntl.fcntl(s["a"].fileno(), fcntl.F_GETFL)
    with socket.socket(fileno=os.dup(s["a"].fileno())) as borrowed:
        assert borrowed.gettimeout() is None
        with ThreadPoolExecutor(max_workers=1) as pool:
            pending = pool.submit(s["receiver"].accept, s["b"])
            module.publish_resources(s["resources"], s["guard"], borrowed, s["manager"])
            pending.result(10)
    assert fcntl.fcntl(s["a"].fileno(), fcntl.F_GETFL) == flags


def test_32_competing_accepts_publish_once_and_preserve_originals(original):
    s = original

    def attempt():
        try:
            return s["receiver"].accept(s["b"])
        except ValueError:
            return None

    with ThreadPoolExecutor(max_workers=32) as pool:
        pending = [pool.submit(attempt) for _ in range(32)]
        sha = module.publish_resources(s["resources"], s["guard"], s["a"], s["manager"])
        held = [p.result(10) for p in pending]
    assert len([h for h in held if h is not None]) == 1
    assert sha == module.digest(s["receiver"].resources.record)
    s["resources"].current()
    s["receiver"].resources.current()


def test_foreign_kernel_peer_rejected_before_receive(original, monkeypatch):
    s = original
    # Independently held known kubelet process is NOT this channel's SELF peer.
    receiver = module.OriginalFrontendCustodian(
        s["guard"], s["resources"].kubelet, **s["receiver"].expected
    )
    monkeypatch.setattr(module, "receive", lambda *a: pytest.fail("unauthenticated receive"))
    with pytest.raises(ValueError):
        receiver.accept(s["b"])
    assert receiver.resources is None and receiver.attempted
    s["resources"].current()


@pytest.mark.parametrize("bad", ["regular", "stream"])
def test_publication_socket_constructor_failure_closes_own_duplicate_only(
    tmp_path, monkeypatch, bad
):
    copied = []
    dup = os.dup

    def tracked(fd):
        new = dup(fd)
        copied.append(new)
        return new

    monkeypatch.setattr(module.os, "dup", tracked)
    with ExitStack() as stack:
        if bad == "regular":
            file = stack.enter_context((tmp_path / "regular").open("w+b"))
            borrowed = file.fileno()
        else:
            a, b = socket.socketpair(socket.AF_UNIX, socket.SOCK_STREAM)
            stack.callback(a.close)
            stack.callback(b.close)
            borrowed = a.fileno()
        before = os.fstat(borrowed)
        with pytest.raises((ValueError, OSError)):
            module.publication_channel(borrowed)
        assert len(copied) == 1
        with pytest.raises(OSError):
            os.fstat(copied[0])
        assert os.fstat(borrowed) == before


def test_regular_file_cannot_become_retained_listener(original, tmp_path):
    s = original
    record = module.resource_record(s["resources"])
    with (tmp_path / "regular").open("w+b") as file:
        info = os.fstat(file.fileno())
        record["listener"]["descriptor_pin"] = dict(
            device=info.st_dev, inode=info.st_ino, mode=info.st_mode
        )
        send(
            s["a"],
            dict(profile=module.PROFILE, nonce=str(uuid4()), resources=record),
            module.LIMIT,
            (file.fileno(), s["resources"].kubelet.fd, s["primary"][1].fd),
        )
        with pytest.raises(ValueError):
            s["receiver"].accept(s["b"])
        assert s["receiver"].resources is None and os.fstat(file.fileno()) == info
    s["resources"].current()


def publication_value(value, prepared):
    value["resource_publication"] = dict(
        fd=900000,
        manager_fd=900001,
        manager_identity=asdict(prepared["values"]["kubelet"].original),
    )
    return value


@pytest.mark.parametrize(
    "bad", ["profile", "actor", "boot", "uid", "gid", "boolean", "samefd", "extra"]
)
def test_private_publication_contract_rejects_before_descriptor_use(whole, prepared, bad):
    value, _, _, _ = whole
    publication = publication_value(value, prepared)["resource_publication"]
    if bad == "profile":
        value["profile"] = command.WHOLE_PROFILE
    elif bad == "actor":
        publication["manager_identity"] = dict(value["actor"])
    elif bad == "boot":
        publication["manager_identity"]["boot_id"] = "00000000-0000-4000-8000-000000000000"
    elif bad in {"uid", "gid"}:
        publication["manager_identity"][bad] += 1
    elif bad == "boolean":
        publication["fd"] = True
    elif bad == "samefd":
        publication["manager_fd"] = publication["fd"]
    else:
        publication["authority"] = True
    with pytest.raises(ValueError):
        command.inputs(value)


def test_private_inspect_does_not_use_publication_descriptors(whole, prepared, monkeypatch, capfd):
    value, write, _, _ = whole
    publication_value(value, prepared)
    monkeypatch.setattr(module, "publish_resources", lambda *a: pytest.fail("publication"))
    monkeypatch.setattr(command, "KernelProcessHandle", lambda *a, **k: pytest.fail("pidfd"))
    monkeypatch.setattr(command, "_configured", lambda *a, **k: pytest.fail("S1"))
    assert command.run("--inspect-kubelet", write(value)) == 0
    report = json.loads(capfd.readouterr().out)
    assert not report["inherited_descriptors_validated"]
    assert not os.path.exists(value["listener"]["path"])


def test_official_publication_failure_precedes_first_writable_S1(
    whole, prepared, monkeypatch, capfd
):
    value, write, _, _ = whole
    publication_value(value, prepared)
    a, b = socket.socketpair(socket.AF_UNIX, socket.SOCK_SEQPACKET)
    with a, b:
        publication = value["resource_publication"]
        publication["fd"] = a.fileno()
        publication["manager_fd"] = prepared["values"]["kubelet"].fd
        calls = []

        def reject(resources, guard, channel, manager):
            resources.current()
            guard.current()
            manager.inspect()
            assert "resource_publication" not in resources.inherited()
            calls.append("publish")
            raise OSError("TEST lost publication ACK")

        monkeypatch.setattr(module, "publish_resources", reject)
        monkeypatch.setattr(command, "_configured", lambda *a, **k: pytest.fail("writable S1"))
        assert command.run("--serve-kubelet", write(value)) == 1
        assert calls == ["publish"]
        assert capfd.readouterr().err == "RuntimeOriginalKubeletStartupRejected\n"
        assert os.path.exists(value["listener"]["path"])
        os.fstat(a.fileno())
        prepared["values"]["kubelet"].inspect()


def test_official_successful_publication_precedes_first_writable_S1(
    whole, prepared, monkeypatch, capfd
):
    # Official command and kernel/descriptor custody real; native lifecycle and
    # publication success ports TEST. Actual SCM_RIGHTS handshake is separate.
    value, write, primary, _ = whole
    os.chmod(
        primary[0].getpeername(), 0o600
    )  # Explicit private TEST primary, same real pin policy.
    publication_value(value, prepared)
    events = []
    from gpu_platform_agent import runtime_kubelet_manager as managers
    from gpu_platform_agent import runtime_native_fd_custody as native

    # This orchestration port already fakes publication/peer and all native
    # runtime construction. Keep the new native publisher port TEST too;
    # production peer authentication is exercised by the real-wire tests.
    monkeypatch.setattr(native, "OriginalNativePublisher", lambda *_: object())

    class TESTManagerLifetime:
        """This helper fakes Event/Thread globally; real watcher tests are separate."""

        def __init__(self, manager, stop):
            manager.inspect()
            self.manager = manager
            self.closed = False
            events.append("watch")

        def current(self):
            assert not self.closed
            self.manager.inspect()

        def __enter__(self):
            return self

        def __exit__(self, *_):
            self.current()
            self.closed = True
            events.append("watch.close")

    monkeypatch.setattr(managers, "OriginalManagerLifetime", TESTManagerLifetime)
    a, b = socket.socketpair(socket.AF_UNIX, socket.SOCK_SEQPACKET)
    with a, b:
        value["resource_publication"].update(
            fd=a.fileno(), manager_fd=prepared["values"]["kubelet"].fd
        )

        def publish(resources, guard, channel, manager):
            resources.current()
            guard.current()
            manager.inspect()
            events.append("publish")
            return module.digest(module.resource_record(resources))

        monkeypatch.setattr(module, "publish_resources", publish)

        class Ports:
            def setattr(self, target, name, port):
                if target is command and name == "_configured":
                    original_port = port

                    def port(*args, **kwargs):
                        assert events == ["publish", "watch"]
                        events.append("configured")
                        return original_port(*args, **kwargs)

                monkeypatch.setattr(target, name, port)

        fixtures.supervise((value, write), prepared, Ports(), capfd, None)
        assert events == ["publish", "watch", "configured", "watch.close"]
        os.fstat(a.fileno())


def test_manager_supervision_must_arm_after_publication_before_first_writable_S1(
    whole, prepared, monkeypatch, capfd
):
    from gpu_platform_agent import runtime_kubelet_manager as managers
    from gpu_platform_agent import runtime_native_fd_custody as native

    monkeypatch.setattr(native, "OriginalNativePublisher", lambda *_: object())

    value, write, _, _ = whole
    publication_value(value, prepared)
    calls = []
    a, b = socket.socketpair(socket.AF_UNIX, socket.SOCK_SEQPACKET)
    with a, b:
        value["resource_publication"].update(
            fd=a.fileno(), manager_fd=prepared["values"]["kubelet"].fd
        )

        def published(resources, guard, channel, manager):
            manager.inspect()
            calls.append("publish")

        def rejected(manager, stop):
            manager.inspect()
            calls.append("watch")
            raise OSError("TEST private supervision failure")

        monkeypatch.setattr(module, "publish_resources", published)
        monkeypatch.setattr(managers, "OriginalManagerLifetime", rejected)
        monkeypatch.setattr(command, "_configured", lambda *a, **k: pytest.fail("writable S1"))
        assert command.run("--serve-kubelet", write(value)) == 1
        assert calls == ["publish", "watch"]
        assert capfd.readouterr().err == "RuntimeOriginalKubeletStartupRejected\n"
        prepared["values"]["kubelet"].inspect()


PRODUCER = r"""import json,os,socket,sys
from contextlib import ExitStack
from dataclasses import asdict
from gpu_platform_agent.runtime_cri_peer import KernelProcessHandle,ShimIdentity
from gpu_platform_agent.runtime_host_owned_command import _Custody
from gpu_platform_agent.runtime_kubelet_command import OriginalKubeletResources
from gpu_platform_agent import runtime_kubelet_command as TEST_first
# Metadata-only local producer; no native/S1 authority. Root floor is TEST.
TEST_first._validate_launch_envelope=lambda _:None
from gpu_platform_agent.runtime_gpu_host_plan import identity
from gpu_platform_agent import runtime_kubelet_fd_custody as m
v=json.load(open(sys.argv[1]))
with ExitStack() as stack:
 c=_Custody(stack);c.approve(ShimIdentity.inspect_kernel(os.getpid()))
 value=v['value'];value['actor']=asdict(c.actor)
 # Original startup metadata fixture; no S1/native/authority invocation.
 primary=stack.enter_context(socket.socket(fileno=os.dup(value['primary']['fd'])))
 primary.setblocking(False) # Original already nonblocking, no repair.
 peer=stack.enter_context(KernelProcessHandle(identity(value['primary']['identity']),kernel_fd=value['primary']['peer_fd']))
 k=stack.enter_context(KernelProcessHandle(identity(value['kubelet']['identity']),kernel_fd=v['kubelet_fd']))
 resources=stack.enter_context(OriginalKubeletResources(value,c,primary=(primary,peer),kubelet_handle=k))
 manager=stack.enter_context(KernelProcessHandle(identity(v['manager']),kernel_fd=v['manager_fd']))
 print(json.dumps({'ready':True,'actor':asdict(c.actor)}),flush=True)
 sys.stdin.readline()
 with socket.socket(socket.AF_UNIX,socket.SOCK_SEQPACKET) as channel:
  channel.connect(v['control_path'])
  sha=m.publish_resources(resources,c,channel,manager)
  print(json.dumps({'published':sha}),flush=True)
 sys.stdin.readline()
"""


def test_actual_original_producer_death_manager_retains_transferred_kernel_objects(
    original, tmp_path
):
    from gpu_platform_agent.runtime_kubelet_recovery import inherited_values

    s = original
    value = json.loads(module.canonical(s["value"]))
    value["listener"]["path"] = str(tmp_path / "producer.sock")
    control_path = str(tmp_path / "control.sock")
    config = tmp_path / "producer-TEST.json"
    config.write_text(
        json.dumps(
            dict(
                value=value,
                control_path=control_path,
                manager=asdict(s["manager"].original),
                manager_fd=s["manager"].fd,
                kubelet_fd=s["resources"].kubelet.fd,
            )
        )
    )
    config.chmod(0o600)
    with socket.socket(socket.AF_UNIX, socket.SOCK_SEQPACKET) as control:
        control.bind(control_path)
        os.chmod(control_path, 0o600)
        control.listen(1)
        p = subprocess.Popen(
            [sys.executable, "-B", "-c", PRODUCER, str(config)],
            stdin=subprocess.PIPE,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            pass_fds=(
                s["primary"][0].fileno(),
                s["primary"][1].fd,
                s["manager"].fd,
                s["resources"].kubelet.fd,
            ),
            env=dict(os.environ, PYTHONPATH=os.pathsep.join(sys.path)),
        )
        actor, held = None, None
        try:
            assert select.select([p.stdout], [], [], 15)[0]
            raw = p.stdout.readline()
            assert raw, p.stderr.read().decode()
            ready = json.loads(raw)
            expected = ShimIdentity.inspect_kernel(
                p.pid
            )  # Parent-created known child, no first-peer adoption.
            assert module.identity(ready["actor"]) == expected
            actor = KernelProcessHandle(expected)
            receiver = module.OriginalFrontendCustodian(
                s["guard"],
                actor,
                kubelet=s["resources"].kubelet,
                primary=s["primary"],
                path=value["listener"]["path"],
                parent_pin=s["resources"].parent,
            )
            p.stdin.write(b"publish\n")
            p.stdin.flush()
            control.settimeout(10)
            channel, _ = control.accept()
            with channel:
                held = receiver.accept(channel)
            assert select.select([p.stdout], [], [], 10)[0]
            assert json.loads(p.stdout.readline())["published"] == module.digest(held.record)
            original_socket = os.fstat(held.listener.fileno())
            signal.pidfd_send_signal(
                actor.fd, signal.SIGKILL
            )  # Only this disposable TEST producer.
            assert p.wait(10) < 0
            held.current()  # No live-producer dependency or discovery of a new one.
            record = held.inherited()
            record.update(
                rpc=dict(
                    parent_pin=asdict(s["resources"].parent),
                    socket_pin=held.record["listener"]["socket_pin"],
                    sandbox_image="TEST/sandbox",
                    timeout=5,
                ),
                frontend=dict(s["value"]["frontend"]),
            )
            with ExitStack() as stack:
                inherited = inherited_values(stack, record)
                assert os.fstat(inherited["listener"].fileno()) == original_socket
                assert inherited["kubelet"].inspect() == s["resources"].kubelet.inspect()
                assert inherited["primary"][1].inspect() == s["primary"][1].inspect()
            assert os.fstat(held.listener.fileno()) == original_socket
            with pytest.raises(ValueError):
                receiver.accept(s["b"])
        finally:
            if p.poll() is None:
                if actor is not None:
                    signal.pidfd_send_signal(actor.fd, signal.SIGTERM)
                else:
                    p.terminate()  # Only known Popen test child before pidfd capture.
                p.wait(10)
            if held is not None:
                held.close()
            if actor is not None:
                actor.close()
            for stream in (p.stdin, p.stdout, p.stderr):
                stream.close()
    assert os.path.exists(value["listener"]["path"])  # Original leaf preserved, never rebind.
