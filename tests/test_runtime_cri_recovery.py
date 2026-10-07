"""Actual local pidfd/IPC/history; creator/current/OS/GPU remain fixtures."""

import hashlib
import json
import os
import socket
import sys
import tempfile
import time
from concurrent.futures import ThreadPoolExecutor
from contextlib import contextmanager
from pathlib import Path
from threading import Event

import pytest
import test_runtime_cri as cri_f
import test_runtime_cri_first_create as f
import test_runtime_cri_genesis as g
import test_runtime_cri_origin as origin_f
import test_runtime_provision as provision_f
from gpu_platform_agent import runtime_cri as cri
from gpu_platform_agent import runtime_cri_recovery as recovery
from gpu_platform_agent import runtime_cri_transport as ipc
from gpu_platform_agent.runtime_cri_origin import CRIOriginError
from gpu_platform_agent.runtime_cri_peer import CRIPeerError, CRIShimAuthorizer, ProcessHandle
from gpu_platform_agent.runtime_handler import RuntimeHandlerError
from gpu_platform_agent.scoped_runc import DirectoryPin
from gpu_platform_evidence import canonical

target = f.target
elf = f.elf
native_setup = f.native_setup
native_os = f.native_os
head = f.head
handler_setup = f.handler_setup
gpu_setup = f.gpu_setup
image_native = f.image_native
inputs = f.inputs
incoming = f.incoming
cri_elf = cri_f.cri_elf
original_manager_children = f.original_manager_children


@pytest.fixture
def genesis(incoming, tmp_path, monkeypatch, cri_elf):
    # Existing CRI ABI fixture supports --all/--force; this is not actual runc.
    value = None
    try:
        with contextmanager(g.genesis.__wrapped__)(incoming, tmp_path, monkeypatch) as value:
            value[2]["binary"] = str(cri_elf)
            value[2]["binary_sha256"] = hashlib.sha256(cri_elf.read_bytes()).hexdigest()
            yield value
    except CRIOriginError:
        # The original pre-Create scope correctly rejects a dead shim at exit.
        # Only the explicitly marked death test expects this fixture teardown.
        assert value is not None
        assert getattr(value[4], "recovery_test_expected_origin_exit", False)
        assert value[4].poll() is not None


@contextmanager
def prepared(genesis, *, operation=None, unresolved=False):
    node, receipt, identity = g.create(genesis)
    try:
        with ProcessHandle(identity) as original:
            if operation is not None:
                if operation == "create":
                    # Explicit journal uncertainty fixture, never native allocation.
                    with node.handler.authority.lease(
                        node.handler.native.target, operation
                    ) as lease:
                        lease.intent()
                elif unresolved:
                    old = node.handler.authority.journal.append

                    def lost(kind, *args):
                        if kind == "Receipt":
                            raise OSError("fixture response loss")
                        return old(kind, *args)

                    node.handler.authority.journal.append = lost
                    with pytest.raises(RuntimeHandlerError):
                        node.handler.invoke(operation)
                    node.handler.authority.journal.append = old
                else:
                    result = node.handler.invoke(operation)
                    assert result["native_invoked"] and result["native_exit_code"] == 0
            history = node.handler.authority.journal.bundle()
            node.handler.authority.close()
            yield node, receipt, original, history
    finally:
        node.handler.authority.close()


@contextmanager
def retained_listener():
    with tempfile.TemporaryDirectory(prefix="gprec-", dir="/tmp") as directory:
        path = directory + "/native"
        with socket.socket(socket.AF_UNIX, socket.SOCK_SEQPACKET) as listener:
            listener.bind(path)
            os.chmod(path, 0o600)
            listener.listen(64)
            listener.setblocking(False)
            yield listener, path, DirectoryPin.capture(directory), ipc.SocketPin.capture(path)


def restored(genesis, prepared, installed, prefix, **changes):
    _, receipt, original, _ = prepared
    factory = genesis[2]
    listener, path, parent_pin, socket_pin = installed
    values = (
        dict(
            original_handle=original,
            permission_remote=factory["permission_remote"],
            caller_executable_sha256=original.original.executable_sha256,
            argv_prefix=prefix,
            listener=listener,
            path=path,
            parent_pin=parent_pin,
            socket_pin=socket_pin,
            current_reader=factory["current_reader"],
            head_reader=factory["head_reader"],
            os_reader=factory["os_reader"],
            clock=factory["clock"],
        )
        | changes
    )
    return recovery.restore(str(factory["journal_directory"]), receipt, **values)


@contextmanager
def running(owner):
    with ThreadPoolExecutor(max_workers=1) as pool:
        task = pool.submit(owner.serve)
        try:
            until = time.monotonic() + 5
            while not owner.running.locked():
                assert not task.done() and time.monotonic() < until
                time.sleep(0.005)
            yield task
        finally:
            owner.stop.set()
            task.result(timeout=20)


def query(genesis, installed, output, operation):
    # Original managed shim spawns this actual BinaryName caller. Keep it alive
    # through before/after SO_PEERPIDFD/current checks, without a success grant.
    paths = [str(p / "src") for p in (Path(__file__).parents[1] / "packages").iterdir()]
    code = (
        "import sys,socket,time,json;sys.path[:0]="
        + repr(paths + [p for p in sys.path if "site-packages" in p])
        + ";from gpu_platform_agent.runtime_cri_transport import send,PROFILE,REQUEST_LIMIT;"
        "from uuid import uuid4;"
        "c=socket.socket(socket.AF_UNIX,socket.SOCK_SEQPACKET);c.connect("
        + repr(installed[1])
        + ");send(c,{'profile':PROFILE,'nonce':str(uuid4()),'argv':sys.argv[1:]},REQUEST_LIMIT,"
        + ("(0,1,2)" if operation == "create" else "()")
        + ");raw=c.recv(65537);open("
        + repr(str(output))
        + ",'wb').write(raw);time.sleep(60)"
    )
    # Handoff's final typed target is now in the original signed bootstrap.
    args = ["--root", genesis[2]["cri"].shim_root, operation]
    if operation == "create":
        args += [
            "--bundle",
            genesis[1]["directory"],
            "--pid-file",
            genesis[1]["directory"] + "/init.pid",
        ]
    elif operation == "kill" and genesis[2]["cri"].kill_all:
        args += ["--all"]
    args += [genesis[0].container_id]
    if operation == "kill":
        args += ["9"]
    return f.child(genesis, code=code, args=args)


def completed(owner, number=1):
    until = time.monotonic() + 10
    while owner.completed < number:
        assert time.monotonic() < until
        time.sleep(0.005)


def received(path):
    until = time.monotonic() + 5
    while not path.exists():
        assert time.monotonic() < until
        time.sleep(0.005)
    return path.read_bytes()


@pytest.mark.parametrize("unresolved", [False, True])
def test_actual_accepted_child_recovers_original_Known_Unknown_without_retry(
    genesis, tmp_path, unresolved
):
    before = len(os.listdir("/proc/self/fd"))
    with prepared(genesis, operation="kill", unresolved=unresolved) as p, retained_listener() as i:
        original_file = Path(genesis[2]["journal_directory"], "runtime-bootstrap.json")
        raw = original_file.read_bytes()
        output = tmp_path / "reply"
        with query(genesis, i, output, "kill") as (_, prefix):
            with restored(genesis, p, i, prefix) as owner:
                assert owner.authorizer.shim.fd != p[2].fd
                assert owner.authorizer.original_handle is p[2]
                assert owner.node.handler.authority.device_gate is owner.node.device
                with running(owner):
                    completed(owner)
                if unresolved:
                    assert owner.rejected == 1 and received(output) == b""
                else:
                    reply = json.loads(received(output))
                    assert not reply["result"]["native_invoked"]
                    assert reply["result"]["native_exit_code"] == 0
                    assert not reply["result"]["physical_release_verified"]
                assert owner.node.handler.authority.journal.bundle() == p[3]
            assert p[2].inspect() is not None and i[0].fileno() >= 0
        assert original_file.read_bytes() == raw
        assert provision_f.fixtures.calls(genesis[-1][-1]) == ["kill"]
        assert origin_f.command(genesis[4], "count")["calls"] == 1
    assert len(os.listdir("/proc/self/fd")) == before


@pytest.mark.parametrize("pending", [False, True])
def test_source_disconnected_recovery_keeps_Unknown_create_and_allows_owned_cleanup(
    genesis, pending
):
    with prepared(genesis, operation="create" if pending else None) as p, retained_listener() as i:
        with f.child(genesis) as (pid, prefix):
            with restored(genesis, p, i, prefix, head_reader=None, recovery_only=True) as owner:
                h = owner.node.handler
                create = cri.CRIInvocation.parse(f.argv(genesis))
                with f.scope(owner.authorizer, pid, create, resolve=owner._resolve) as (same, _):
                    assert same is h
                    with pytest.raises(RuntimeHandlerError):
                        h.invoke("create")
                assert h.authority.journal.bundle() == p[3]
                result = h.invoke("kill")  # original owned provider, TEST native
                assert result["native_invoked"] and result["native_exit_code"] == 0
                if pending:
                    assert h.authority.journal.state()["operations"]["create"]["exit_code"] is None
        assert provision_f.fixtures.calls(genesis[-1][-1]) == ["kill"]


@pytest.mark.parametrize(
    "bad", ["closed", "wrong-shim", "remote", "unsigned", "policy", "central-loss"]
)
def test_restore_failure_preserves_original_files_and_releases_owned_resources(genesis, bad):
    with prepared(genesis) as p, retained_listener() as i, f.child(genesis) as (pid, prefix):
        path = Path(genesis[2]["journal_directory"], "runtime-bootstrap.json")
        raw = path.read_bytes()
        changes = {}
        other = None
        if bad == "closed":
            p[2].close()
        elif bad == "wrong-shim":
            other = ProcessHandle(f.peer.ShimIdentity.inspect(pid))
            changes["original_handle"] = other
        elif bad == "remote":
            changes["permission_remote"] = lambda *_: True
        elif bad == "unsigned":
            path.write_bytes(raw + b"\n")  # private corrupt retained fixture; no recovery overwrite
        elif bad == "policy":
            changes["argv_prefix"] = ("relative",)
        else:
            genesis[5].hook = lambda _: (_ for _ in ()).throw(OSError("private policy failure"))
        before = len(os.listdir("/proc/self/fd"))
        try:
            with (
                pytest.raises(recovery.CRIRecoveryError),
                restored(genesis, p, i, prefix, **changes),
            ):
                pytest.fail("invalid recovery installed")
            assert len(os.listdir("/proc/self/fd")) == before
            assert path.read_bytes() == (raw + b"\n" if bad == "unsigned" else raw)
            assert i[0].fileno() >= 0
            assert provision_f.fixtures.calls(genesis[-1][-1]) == []
        finally:
            if other is not None:
                other.close()


@pytest.mark.parametrize("mutation", ["handle", "reader", "remote", "bootstrap"])
def test_loss_during_central_io_denies_before_resolution_effect_or_new_history(genesis, mutation):
    with prepared(genesis) as p, retained_listener() as i, f.child(genesis) as (pid, prefix):
        with restored(genesis, p, i, prefix) as owner:
            calls = []

            def lost(_):
                if mutation == "handle":
                    p[2].close()
                elif mutation == "reader":
                    owner.authorizer.permissions.original_reader = lambda *_: True
                elif mutation == "remote":
                    owner.authorizer.permissions.remote = None
                else:
                    path = Path(genesis[2]["journal_directory"], "runtime-bootstrap.json")
                    path.write_bytes(path.read_bytes() + b"\n")

            genesis[5].hook = lost
            with (
                pytest.raises(CRIPeerError),
                f.scope(
                    owner.authorizer,
                    pid,
                    cri.CRIInvocation.parse(f.argv(genesis)),
                    resolve=lambda cid: calls.append(cid) or owner._resolve(cid),
                ),
            ):
                pytest.fail("stale recovery reached effect")
            # bootstrap is checked by the owner resolver, after kernel/policy checks.
            assert calls == ([genesis[0].container_id] if mutation == "bootstrap" else [])
            assert owner.node.handler.authority.journal.bundle() == p[3]
        assert provision_f.fixtures.calls(genesis[-1][-1]) == []


def test_32_recovery_competitors_one_owner_same_original_journal_and_listener(genesis):
    with prepared(genesis) as p, retained_listener() as i, f.child(genesis) as (_, prefix):
        before = len(os.listdir("/proc/self/fd"))

        def attempt(_):
            context = restored(genesis, p, i, prefix)
            try:
                return context, context.__enter__()
            except recovery.CRIRecoveryError:
                return None

        with ThreadPoolExecutor(max_workers=16) as pool:
            values = list(pool.map(attempt, range(32)))
        winners = [v for v in values if v is not None]
        assert len(winners) == 1
        context, owner = winners[0]
        assert owner.node.handler.authority.journal.bundle() == p[3]
        context.__exit__(None, None, None)
        assert len(os.listdir("/proc/self/fd")) == before
        assert p[2].inspect() == genesis[3].identity and i[0].fileno() >= 0


def test_context_exit_drains_pending_call_before_closing_restored_authority(genesis, tmp_path):
    entered, release = Event(), Event()
    with prepared(genesis) as p, retained_listener() as i:
        output = tmp_path / "drain"
        with (
            query(genesis, i, output, "kill") as (_, prefix),
            ThreadPoolExecutor(max_workers=2) as pool,
        ):
            context = restored(genesis, p, i, prefix)
            owner = context.__enter__()
            task = pool.submit(owner.serve)

            def wait(query):
                if query["operation"] == "kill":
                    entered.set()
                    assert release.wait(10)

            genesis[5].hook = wait
            try:
                assert entered.wait(10)
                closing = pool.submit(context.__exit__, None, None, None)
                assert not closing.done() and not owner.node.handler.authority.closed
                assert not owner.closed and owner.active == 1
                release.set()
                closing.result(timeout=20)
                task.result(timeout=20)
                assert owner.closed and owner.node.handler.authority.closed
                assert owner.completed == 1 and owner.rejected == 0
            finally:
                release.set()
                owner.stop.set()
                task.result(timeout=20)
                owner.close()
        assert provision_f.fixtures.calls(genesis[-1][-1]) == ["kill"]
        assert p[2].inspect() == genesis[3].identity and i[0].fileno() >= 0


def test_two_recovery_instances_keep_exact_custody_no_Connect_or_launch_reset(genesis):
    with prepared(genesis, operation="kill") as p, retained_listener() as i:
        raw = Path(genesis[2]["journal_directory"], "runtime-bootstrap.json").read_bytes()
        record = None
        for _ in range(2):
            with restored(genesis, p, i, (origin_f.PYTHON,)) as owner:
                assert owner.node.handler.authority.journal.bundle() == p[3]
                if record is None:
                    record = canonical(owner.client_record())
                assert canonical(owner.client_record()) == record
        assert Path(genesis[2]["journal_directory"], "runtime-bootstrap.json").read_bytes() == raw
        assert provision_f.fixtures.calls(genesis[-1][-1]) == ["kill"]
        assert origin_f.command(genesis[4], "count")["calls"] == 1


def test_original_shim_exit_is_not_readopted_or_interpreted_as_return(genesis):
    with prepared(genesis, operation="create") as p, retained_listener() as i:
        with restored(genesis, p, i, (origin_f.PYTHON,)) as owner:
            genesis[4].recovery_test_expected_origin_exit = True
            genesis[4].terminate()  # Exact disposable TEST shim only.
            genesis[4].wait(timeout=5)
            with pytest.raises(CRIPeerError):
                owner._resolve(genesis[0].container_id)
            assert owner.node.handler.authority.journal.bundle() == p[3]
            assert (
                owner.node.handler.authority.journal.state()["operations"]["create"]["exit_code"]
                is None
            )
            assert provision_f.fixtures.calls(genesis[-1][-1]) == []


def test_service_shutdown_uses_owned_stop_not_untracked_external_event(genesis):
    with prepared(genesis) as p, retained_listener() as i:
        with restored(genesis, p, i, (origin_f.PYTHON,)) as owner:
            with pytest.raises(recovery.CRIRecoveryError):
                owner.run(Event())
            assert not owner.running.locked() and owner.active == 0
            owner.stop.set()
            owner.run(owner.stop)


def test_handle_closed_between_inspect_and_dup_never_falls_back_to_pidfd_open(genesis, monkeypatch):
    with prepared(genesis) as p, retained_listener() as i:
        with restored(genesis, p, i, (origin_f.PYTHON,)) as owner:
            held = p[2]
            identity = held.original
            opened = []
            old_init = ProcessHandle.__init__

            def inspected_then_closed():
                held.close()
                return identity  # Explicit race TEST, not a production positive reader.

            def observed(self, original, *, kernel_fd=None):
                opened.append(kernel_fd)
                old_init(self, original, kernel_fd=kernel_fd)

            monkeypatch.setattr(held, "inspect", inspected_then_closed)
            monkeypatch.setattr(ProcessHandle, "__init__", observed)
            with pytest.raises(CRIPeerError):
                CRIShimAuthorizer(
                    identity,
                    identity.executable_sha256,
                    (origin_f.PYTHON,),
                    permissions=owner.authorizer.permissions,
                    original_handle=held,
                )
            assert opened == []
            assert owner.node.handler.authority.journal.bundle() == p[3]


@pytest.mark.parametrize("mutation", ["reader", "peer", "remote"])
def test_legacy_activation_IO_does_not_retain_mutated_policy_as_original(
    genesis, monkeypatch, mutation
):
    with prepared(genesis) as p, retained_listener() as i:
        original = recovery.CentralRuntimePermissions.authorize

        def inspected_then_mutated(self, *args):
            original(self, *args)
            if mutation == "reader":
                self.original_reader = lambda *_: True
            elif mutation == "peer":
                self.peer_sha256 = "f" * 64
            else:
                self.remote = None

        monkeypatch.setattr(recovery.CentralRuntimePermissions, "authorize", inspected_then_mutated)
        before = len(os.listdir("/proc/self/fd"))
        with pytest.raises(recovery.CRIRecoveryError), restored(genesis, p, i, (origin_f.PYTHON,)):
            pytest.fail("activation retained a policy changed during current authorization")
        assert len(os.listdir("/proc/self/fd")) == before
        assert p[2].inspect() is not None and i[0].fileno() >= 0
        assert provision_f.fixtures.calls(genesis[-1][-1]) == []
