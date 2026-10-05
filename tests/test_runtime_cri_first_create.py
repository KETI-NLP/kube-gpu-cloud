"""Actual kernel/IPC and original factory; manager/current/GPU are fixtures."""

import hashlib
import json
import os
import select
import socket
from concurrent.futures import ThreadPoolExecutor
from contextlib import contextmanager
from dataclasses import replace
from pathlib import Path
from threading import Event
from uuid import uuid4

import pytest
import test_runtime_cri_genesis as g
import test_runtime_cri_origin as origin_f
import test_runtime_cri_peer as peer_f
import test_runtime_provision as provision_f
from gpu_platform_agent import runtime_bootstrap as bootstrap
from gpu_platform_agent import runtime_cri_peer as peer
from gpu_platform_agent import runtime_cri_transport as ipc
from gpu_platform_agent.runtime_cri import CRIInvocation
from gpu_platform_agent.runtime_handler import RuntimeHandlerError
from gpu_platform_agent.runtime_permission_reader import CentralRuntimePermissions
from gpu_platform_evidence import canonical

target = g.target
elf = g.elf
native_setup = g.native_setup
native_os = g.native_os
head = g.head
handler_setup = g.handler_setup
gpu_setup = g.gpu_setup
image_native = g.image_native
inputs = g.inputs
incoming = g.incoming
genesis = g.genesis


@pytest.fixture(autouse=True)
def original_manager_children(monkeypatch):
    # The SAME disposable Connect service spawns native callers. No fake parent
    # PID or SO_PEERPIDFD; parentage/argv/FD/proc are actual kernel observations.
    script = origin_f.SERVER.replace(
        "import json,os,socket,struct,sys,threading",
        "import json,os,socket,struct,sys,threading,subprocess\nchildren=[]",
    ).replace(
        " if command=='stop':break",
        """ if command.startswith('{'):
  v=json.loads(command)
  c=subprocess.Popen([sys.executable,'-I','-c',v['code'],*v['argv']],stdin=subprocess.DEVNULL,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
  children.append(c);print(json.dumps({'child':c.pid}),flush=True);continue
 if command=='stop':
  for c in children:
   if c.poll() is None:c.kill()
   c.wait(timeout=5)
  break""",
    )
    assert script != origin_f.SERVER
    monkeypatch.setattr(origin_f, "SERVER", script)


def argv(genesis, operation="create"):
    target, options, factory, *_ = genesis
    args = ["--root", factory["cri"].shim_root, operation]
    if operation == "create":
        args += ["--bundle", options["directory"], "--pid-file", options["directory"] + "/init.pid"]
    return [*args, target.container_id]


@contextmanager
def child(genesis, *, code=peer_f.SLEEP, args=None):
    args = argv(genesis) if args is None else args
    p = genesis[4]
    pid = origin_f.command(p, json.dumps({"code": code, "argv": args}))["child"]
    prefix = (origin_f.PYTHON, "-I", "-c", code)
    expected = b"\0".join(v.encode() for v in (*prefix, *args)) + b"\0"
    for _ in range(200):
        if peer.bounded_read(f"/proc/{pid}/cmdline") == expected:
            break
        select.select([], [], [], 0.005)
    else:
        pytest.fail("original child did not exec")
    try:
        yield pid, prefix
    finally:
        try:
            os.kill(pid, 9)  # Exact disposable TEST child only; never runtime cleanup.
        except ProcessLookupError:
            pass


def first(genesis, prefix, **changes):
    target, handoff, factory, origin, *_ = genesis
    args = (
        dict(
            origin=origin,
            caller_executable_sha256=origin.identity.executable_sha256,
            argv_prefix=prefix,
            target=target,
            handoff=handoff,
            factory=factory,
        )
        | changes
    )
    return peer.CRIFirstCreateAuthorizer(**args)


@contextmanager
def scope(a, pid, call, *, resolve=None, identity=None):
    with peer.ProcessHandle(peer.ShimIdentity.inspect(pid)) as handle:
        with a.resolve_scope(
            (pid, os.getuid(), os.getgid()) if identity is None else identity,
            call,
            a.resolve_handler if resolve is None else resolve,
            peer_fd=handle.fd,
        ) as resolved:
            yield resolved


def finish(a):
    a.close()
    if a.node is not None:
        a.node.handler.authority.close()


def unclaimed(genesis):
    assert not Path(genesis[1]["directory"], "initial-custody.json").exists()
    assert not genesis[2]["journal_directory"].exists()
    assert provision_f.fixtures.calls(genesis[-1][-1]) == []


def test_first_authenticated_creation_same_factory_then_original_journal_bound_auth(genesis):
    before = len(os.listdir("/proc/self/fd"))
    with child(genesis) as (pid, prefix):
        a = first(genesis, prefix)
        external = []
        try:
            unclaimed(genesis)
            with scope(a, pid, CRIInvocation.parse(argv(genesis)), resolve=external.append) as (
                h,
                again,
            ):
                assert h is a.node.handler and a.bound.permissions is h.authority.current_reader
                assert h.original_shim is a.original
                assert (
                    bootstrap.shim_identity(
                        bootstrap.load(str(genesis[2]["journal_directory"]), a.receipt)[0]
                    )
                    == a.original
                )
                assert h.authority.journal.state()["sequence"] == 0
                with pytest.raises(RuntimeHandlerError):
                    h.invoke("create")  # Auth/custody is NOT positive allocation/head/deadline.
                again()
            assert external == []  # No arbitrary resolver invoked for first genesis.
            history = canonical(a.node.handler.authority.journal.state())
            with scope(a, pid, CRIInvocation.parse(argv(genesis))) as (same, again):
                assert same is a.node.handler
                again()
            assert canonical(same.authority.journal.state()) == history
            assert provision_f.fixtures.calls(genesis[-1][-1]) == []
            assert origin_f.command(genesis[4], "count")["calls"] == 1
        finally:
            finish(a)
    assert len(os.listdir("/proc/self/fd")) == before


@pytest.mark.parametrize(
    "bad", ["uid", "gid", "parent", "cid", "argv", "prefix", "ELF", "closed", "origin", "policy"]
)
def test_untrusted_first_caller_never_hardens_config_or_creates_claim(genesis, bad):
    path = Path(genesis[1]["directory"], "config.json")
    path.chmod(0o644)
    original = path.stat()
    with child(genesis) as (pid, prefix):
        a = first(genesis, prefix)
        identity = pid, os.getuid(), os.getgid()
        call = CRIInvocation.parse(argv(genesis))
        if bad == "uid":
            identity = pid, os.getuid() + 1, os.getgid()
        elif bad == "gid":
            identity = pid, os.getuid(), os.getgid() + 1
        elif bad == "parent":
            identity = genesis[4].pid, os.getuid(), os.getgid()
        elif bad == "cid":
            call = CRIInvocation.parse([*argv(genesis)[:-1], "f" * 64])
        elif bad == "argv":
            call = CRIInvocation.parse(argv(genesis, "state"))
        elif bad == "prefix":
            a.argv_prefix = ("/not-original",)
        elif bad == "ELF":
            a.caller_sha256 = "f" * 64
        elif bad == "closed":
            a.close()
        elif bad == "origin":
            genesis[3].close()
        else:
            a.factory["current_reader"] = lambda *_: True
        before = len(os.listdir("/proc/self/fd"))
        try:
            with pytest.raises(peer.CRIPeerError), scope(a, pid, call, identity=identity):
                pytest.fail("first invalid peer was adopted")
            unclaimed(genesis)
            after = path.stat()
            assert (after.st_ino, after.st_mode, after.st_mtime_ns, after.st_ctime_ns) == (
                original.st_ino,
                original.st_mode,
                original.st_mtime_ns,
                original.st_ctime_ns,
            )
            assert not a.started
            assert len(os.listdir("/proc/self/fd")) == before
        finally:
            finish(a)


@pytest.mark.parametrize("loss", ["child", "policy", "closed", "permission"])
def test_first_central_IO_rechecks_original_caller_before_claim(genesis, loss):
    with child(genesis) as (pid, prefix):
        a = first(genesis, prefix)

        def hook(_):
            if loss == "child":
                os.kill(pid, 9)
            elif loss == "policy":
                a.argv_prefix = ("/changed-during-IO",)
            elif loss == "closed":
                a.close()
            else:
                raise ValueError("sensitive operator credential must not escape")

        genesis[5].hook = hook
        try:
            with (
                pytest.raises(peer.CRIPeerError, match="^RuntimeCRIShimPeerRejected$"),
                scope(a, pid, CRIInvocation.parse(argv(genesis))),
            ):
                pytest.fail("stale caller created claim")
            unclaimed(genesis)
            assert a.started and a.bound is None
            genesis[5].hook = None
            with (
                pytest.raises(peer.CRIPeerError),
                scope(a, pid, CRIInvocation.parse(argv(genesis))),
            ):
                pytest.fail("uncertain first admission repeated")
            unclaimed(genesis)
        finally:
            finish(a)


def test_32_competing_authenticated_calls_use_one_original_genesis(genesis):
    with child(genesis) as (pid, prefix):
        a = first(genesis, prefix)

        def call(_):
            with scope(a, pid, CRIInvocation.parse(argv(genesis))) as (h, again):
                again()
                return h

        try:
            with ThreadPoolExecutor(max_workers=16) as pool:
                results = list(pool.map(call, range(32)))
            assert all(h is a.node.handler for h in results)
            assert a.node.handler.authority.journal.state()["sequence"] == 0
            assert provision_f.fixtures.calls(genesis[-1][-1]) == []
            assert origin_f.command(genesis[4], "count")["calls"] == 1
        finally:
            finish(a)


def test_first_lease_remains_held_through_factory_and_scoped_effect(genesis):
    entered, acquired = Event(), Event()
    with child(genesis) as (pid, prefix):
        a = first(genesis, prefix)

        def writer():
            entered.set()
            with genesis[2]["creation_lease"](genesis[0]):
                acquired.set()

        try:
            with ThreadPoolExecutor(max_workers=1) as pool:
                with scope(a, pid, CRIInvocation.parse(argv(genesis))) as (_, again):
                    task = pool.submit(writer)
                    assert entered.wait(5) and not acquired.wait(0.05)
                    again()
                    assert not acquired.is_set()
                task.result(timeout=5)
                assert acquired.is_set()
        finally:
            finish(a)


def test_normal_later_calls_use_retained_auth_not_closed_first_origin(genesis):
    with child(genesis) as (pid, prefix):
        a = first(genesis, prefix)
        try:
            with scope(a, pid, CRIInvocation.parse(argv(genesis))):
                pass
            history = canonical(a.node.handler.authority.journal.state())
            genesis[3].close()  # Manager finishes its pre-Create handoff scope.
            with child(genesis, args=argv(genesis, "state")) as (later, later_prefix):
                assert later_prefix == prefix
                with scope(a, later, CRIInvocation.parse(argv(genesis, "state"))) as (h, again):
                    assert h is a.node.handler
                    again()
            assert canonical(a.node.handler.authority.journal.state()) == history
            assert origin_f.command(genesis[4], "count")["calls"] == 1
        finally:
            finish(a)


@pytest.mark.parametrize("loss", ["child", "closed"])
def test_failure_after_bootstrap_keeps_uncertain_original_bytes_no_new_genesis(genesis, loss):
    path = Path(genesis[2]["journal_directory"], "runtime-bootstrap.json")
    key = Path(genesis[2]["key_file"]).read_bytes()
    with child(genesis) as (pid, prefix):
        a = first(genesis, prefix)

        def hook(_):
            if path.exists():
                if loss == "child":
                    os.kill(pid, 9)
                else:
                    a.close()

        genesis[5].hook = hook
        try:
            with (
                pytest.raises(peer.CRIPeerError),
                scope(a, pid, CRIInvocation.parse(argv(genesis))),
            ):
                pytest.fail("first caller lost after bootstrap was accepted")
            assert path.exists() and Path(genesis[1]["directory"], "initial-custody.json").exists()
            raw = path.read_bytes()
            assert Path(genesis[2]["key_file"]).read_bytes() == key
            # Local fixture checks retained immutable signed bytes. This digest
            # is not a production replacement for the manager's original receipt.
            body = bootstrap.load(str(path.parent), hashlib.sha256(raw).hexdigest())[0]
            assert bootstrap.shim_identity(body) == a.original
            genesis[5].hook = lambda *_: None
            with child(genesis) as (later, _):
                with (
                    pytest.raises(peer.CRIPeerError),
                    scope(a, later, CRIInvocation.parse(argv(genesis))),
                ):
                    pytest.fail("lost first call retried with new genesis")
            assert path.read_bytes() == raw
            assert provision_f.fixtures.calls(genesis[-1][-1]) == []
        finally:
            finish(a)


def test_truthy_callback_cannot_make_held_kernel_factory_guard(genesis):
    with pytest.raises(peer.CRIPeerError):
        peer.CRICallerScope(genesis[3].identity, CRIInvocation.parse(argv(genesis)), lambda: True)
    unclaimed(genesis)


@pytest.mark.parametrize("bad", ["closed", "reader", "fork"])
def test_original_kernel_guard_expiration_and_policy_not_serializable(genesis, bad, monkeypatch):
    with child(genesis) as (pid, _):
        with peer.ProcessHandle(genesis[3].identity) as parent:
            with peer.ProcessHandle(peer.ShimIdentity.inspect(pid)) as handle:
                with peer._caller_scope(
                    parent,
                    (pid, os.getuid(), os.getgid()),
                    CRIInvocation.parse(argv(genesis)),
                    genesis[3].identity.executable_sha256,
                    (origin_f.PYTHON, "-I", "-c", peer_f.SLEEP),
                    peer_fd=handle.fd,
                ) as guard:
                    guard()
                    with monkeypatch.context() as m:
                        if bad == "closed":
                            guard.close()
                        elif bad == "reader":
                            guard.reader = lambda: True
                        else:
                            m.setattr(peer.os, "getpid", lambda: guard.owner_pid + 1)
                        with pytest.raises(peer.CRIPeerError):
                            guard()
            # Restore getpid before the original parent handle is closed.
    unclaimed(genesis)


@pytest.mark.parametrize(
    "bad",
    [
        "origin",
        "target",
        "snapshot",
        "spec",
        "lease",
        "directory",
        "cri",
        "central",
        "prefix",
        "caller-guard",
    ],
)
def test_first_manager_closed_inputs_not_client_flags(genesis, bad):
    prefix = (origin_f.PYTHON, "-I", "-c", peer_f.SLEEP)
    changes = {}
    if bad == "origin":
        changes["origin"] = lambda: True
    elif bad == "target":
        changes["target"] = replace(genesis[0], container_id="f" * 64)
    elif bad == "snapshot":
        changes["target"] = replace(genesis[0], allocation_binding_profile="snapshot-v1")
    elif bad == "spec":
        changes["target"] = replace(genesis[0], spec_sha256="f" * 64)
    elif bad == "prefix":
        changes["argv_prefix"] = ()
    elif bad in {"lease", "cri", "central", "caller-guard"}:
        key = {
            "lease": "creation_lease",
            "cri": "cri",
            "central": "permission_remote",
            "caller-guard": "caller_scope",
        }[bad]
        changes["factory"] = genesis[2] | {key: lambda *_: True}
    else:
        changes["handoff"] = genesis[1] | {"directory": "/not-original"}
    before = len(os.listdir("/proc/self/fd"))
    with pytest.raises(peer.CRIPeerError):
        first(genesis, prefix, **changes)
    unclaimed(genesis)
    assert len(os.listdir("/proc/self/fd")) == before


@pytest.mark.parametrize("bad", ["root", "bundle", "pid-file", "new-keyring", "log", "options"])
def test_first_closed_routing_precedes_handoff_writes(genesis, bad):
    args = argv(genesis)
    if bad == "root":
        args[1] = "/other-root"
    elif bad == "bundle":
        args[4] = "/other-bundle"
    elif bad == "pid-file":
        args[6] = "/other-pid"
    elif bad == "new-keyring":
        args.insert(-1, "--no-new-keyring")
    elif bad == "log":
        args[2:2] = ["--log", "/other-log", "--log-format", "json"]
    else:
        args.insert(-1, "--no-pivot")
    with child(genesis, args=args) as (pid, prefix):
        a = first(genesis, prefix)
        try:
            with pytest.raises(peer.CRIPeerError), scope(a, pid, CRIInvocation.parse(args)):
                pytest.fail("unapproved routing reached factory")
            unclaimed(genesis)
            assert not a.started
        finally:
            finish(a)


@pytest.mark.parametrize("kernel", [False, True])
def test_first_IPC_kernel_or_same_uid_stranger_cannot_reach_factory(genesis, monkeypatch, kernel):
    a = first(genesis, (origin_f.PYTHON, "-I", "-c", peer_f.SLEEP))
    if kernel:
        monkeypatch.setattr(
            peer,
            "_socket_pidfd",
            lambda _: (_ for _ in ()).throw(OSError(92, "private kernel detail")),
        )
    server = ipc.CRIServer(resolve_handler=a.resolve_handler, authorize=a)
    before = len(os.listdir("/proc/self/fd"))
    try:
        client, accepted = socket.socketpair(socket.AF_UNIX, socket.SOCK_SEQPACKET)
        with client, open(os.devnull, "rb+") as null:
            ipc.send(
                client,
                {"profile": ipc.PROFILE, "nonce": str(uuid4()), "argv": argv(genesis)},
                ipc.REQUEST_LIMIT,
                (null.fileno(),) * 3,
            )
            with pytest.raises(ipc.CRITransportError):
                server.handle(accepted)
            assert accepted.fileno() == -1
        unclaimed(genesis)
        assert not a.started and len(os.listdir("/proc/self/fd")) == before
    finally:
        finish(a)


def test_real_accepted_child_first_factory_then_GPU_gate_and_warm_original_restore(
    genesis, tmp_path
):
    directory = tmp_path / "first-ipc"
    directory.mkdir(mode=0o700)
    path = str(directory / "sock")
    paths = [str(p / "src") for p in (Path(__file__).parents[1] / "packages").iterdir()]
    import sys

    code = (
        "import sys,socket,time;sys.path[:0]="
        + repr(paths + [p for p in sys.path if "site-packages" in p])
        + ";"
        "from gpu_platform_agent.runtime_cri_transport import send,PROFILE,REQUEST_LIMIT;"
        "from uuid import uuid4;"
        "c=socket.socket(socket.AF_UNIX,socket.SOCK_SEQPACKET);c.connect(" + repr(path) + ");"
        "send(c,{'profile':PROFILE,'nonce':str(uuid4()),'argv':sys.argv[1:]},REQUEST_LIMIT,(0,1,2));"
        "c.recv(65536);time.sleep(60)"
    )
    with socket.socket(socket.AF_UNIX, socket.SOCK_SEQPACKET) as listener:
        listener.bind(path)
        os.chmod(path, 0o600)
        listener.listen(4)
        listener.settimeout(10)
        with child(genesis, code=code) as (pid, prefix):
            a = first(genesis, prefix)
            try:
                server = ipc.CRIServer(resolve_handler=a.resolve_handler, authorize=a)
                accepted, _ = listener.accept()
                assert ipc.peer(accepted) == (pid, os.getuid(), os.getgid())
                with pytest.raises(ipc.CRITransportError):
                    server.handle(accepted)  # No actual allocation: native never called.
                assert accepted.fileno() == -1 and a.bound is not None
                h, receipt = a.node.handler, a.receipt
                history = canonical(h.authority.journal.state())
                assert h.authority.journal.state()["sequence"] == 0
                original = h.original_shim
                a.close()
                h.authority.close()
                with bootstrap.restore(
                    str(genesis[2]["journal_directory"]),
                    receipt,
                    current_reader=genesis[2]["current_reader"],
                    head_reader=genesis[2]["head_reader"],
                    os_reader=genesis[2]["os_reader"],
                    clock=genesis[2]["clock"],
                ) as restored:
                    permissions = CentralRuntimePermissions(
                        restored.authority,
                        restored.native.target,
                        genesis[2]["permission_remote"],
                        original.sha256,
                        program=restored.native.gpu_spec.program,
                    )
                    b = peer.CRIShimAuthorizer(
                        restored.original_shim,
                        original.executable_sha256,
                        prefix,
                        permissions=permissions,
                    )
                    b.close()
                    assert canonical(restored.authority.journal.state()) == history
                    assert bootstrap.retain(restored, key_file=genesis[2]["key_file"]) == receipt
                assert provision_f.fixtures.calls(genesis[-1][-1]) == []
                assert origin_f.command(genesis[4], "count")["calls"] == 1
            finally:
                finish(a)
