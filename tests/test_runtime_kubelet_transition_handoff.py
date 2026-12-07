"""REAL /tmp route/child pidfd/Unix custody; root/HTTPS/execution positives TEST.

No actual kubelet, node transition, source, native/GPU/fence or settlement.
"""

import copy
import json
import os
import socket
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from contextlib import ExitStack
from dataclasses import asdict
from pathlib import Path
from types import SimpleNamespace
from uuid import uuid4

import pytest
from gpu_platform_agent import runtime_gpu_host_bootstrap as bootstrap
from gpu_platform_agent import runtime_gpu_host_environment as environment
from gpu_platform_agent import runtime_gpu_host_runtime as runtime
from gpu_platform_agent import runtime_kubelet_command as command
from gpu_platform_agent import runtime_kubelet_route as route
from gpu_platform_agent import runtime_kubelet_transition as module
from gpu_platform_agent.runtime_cri_peer import KernelProcessHandle, ShimIdentity
from gpu_platform_agent.runtime_gpu_host_execution import _target
from test_nri_s1_review import pilot_target
from test_runtime_kubelet_command import (
    test_official_supervision_prepares_never_eagerly_executes_and_drains_originals as supervise,
)
from test_runtime_kubelet_whole_resources import (
    bound as bound,
)
from test_runtime_kubelet_whole_resources import (
    bridge_binary as bridge_binary,
)
from test_runtime_kubelet_whole_resources import (
    coordinator as coordinator,
)
from test_runtime_kubelet_whole_resources import (
    custody,
)
from test_runtime_kubelet_whole_resources import (
    declaration as declaration,
)
from test_runtime_kubelet_whole_resources import (
    envelope as envelope,
)
from test_runtime_kubelet_whole_resources import (
    prepared as prepared,
)
from test_runtime_kubelet_whole_resources import (
    target as target,
)
from test_runtime_kubelet_whole_resources import (
    test_new_whole_listener_real_Go_primary_and_scoped_restart_no_fallback as whole_packets,
)
from test_runtime_kubelet_whole_resources import (
    whole as whole,
)


@pytest.fixture
def handoff(whole, prepared, tmp_path, monkeypatch):
    value, write, primary, calls = whole
    startup = value["startup"]
    scope = asdict(_target(startup["execution"]).scope)
    host = tmp_path / "kubelet.conf.d"
    host.mkdir(mode=0o700)
    default = host / route.DEFAULT
    default.write_bytes(b"TEST original defaults\n")
    default.chmod(0o600)
    own = tmp_path / "route"
    real_body = route.body
    endpoint = "unix://" + value["listener"]["path"]

    def TEST_body(wire):
        if wire == endpoint:
            return real_body("unix:///var/lib/gpu-platform/TEST/whole.sock").replace(
                b"unix:///var/lib/gpu-platform/TEST/whole.sock", wire.encode()
            )
        return real_body(wire)

    # TEST-only /tmp path mapping; production fixed /var/lib prefix stays strict.
    monkeypatch.setattr(route, "body", TEST_body)
    route.prepare(own, host, route.snapshot(host), "unix://" + value["listener"]["path"], **scope)
    monkeypatch.setattr(route, "HOST", host)  # TEST exact host directory, not real host permission.
    monkeypatch.setattr(module, "root", lambda: None)  # Actual kernel checks remain intact.
    declared = dict(
        profile=bootstrap.PROFILE,
        target=pilot_target(dict(registration=dict(scope=scope))),
        expected_subject="TEST-operator",
        **{k: startup[k] for k in ("manager", "daemon", "link_pin")},
    )
    token = tmp_path / "TEST.token"
    token.write_text("TEST-not-a-credential")
    token.chmod(0o600)
    startup.update(
        profile=runtime.BOOTSTRAP_STARTUP_PROFILE,
        journal=dict(
            directory=startup["journal"]["directory"],
            attempt_id=str(uuid4()),
            host_bootstrap=declared,
        ),
        bootstrap_credentials=dict(ca_file="/TEST/ca.pem", token_file=str(token)),
    )
    original = subprocess.Popen(
        [sys.executable, "-I", "-B", "-c", 'import sys; print("TEST",flush=True);sys.stdin.read()'],
        stdin=subprocess.PIPE,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
    )
    held = None
    try:
        assert original.stdout.readline() == b"TEST\n"
        held = KernelProcessHandle(ShimIdentity.inspect_kernel(original.pid))
        fake = object.__new__(bootstrap.OriginalGPUNodeBootstrap)
        fake.declared = declared
        fake.transport = SimpleNamespace(
            request=lambda *_: dict(
                kubeletconfig=dict(containerRuntimeEndpoint="unix:///TEST/primary.sock")
            )
        )
        fixture_path = Path(value["listener"]["path"])
        with socket.socket(socket.AF_UNIX, socket.SOCK_STREAM) as listener:
            listener.bind(str(fixture_path))
            fixture_path.chmod(0o600)
            listener.listen(1)
            try:
                with monkeypatch.context() as patch:
                    patch.setattr(bootstrap.OriginalGPUNodeBootstrap, "current", lambda self: None)
                    module.activate(own, fake, held)
            finally:
                # Later tests bind their own frontend. Remove only this test socket.
                fixture_path.unlink()
        original.wait(timeout=5)
        assert module.observe(own, "activate", held.fd)["original_process_exited"]
        yield SimpleNamespace(
            value=value,
            write=write,
            primary=primary,
            own=own,
            host=host,
            declared=declared,
            startup=startup,
            old=held,
            fresh=prepared["values"]["kubelet"],
            token=token,
            calls=calls,
        )
    finally:
        if original.poll() is None:
            original.terminate()  # Exact local child created above only.
        original.wait(timeout=5)
        for stream in (original.stdin, original.stdout, original.stderr):
            stream.close()
        if held is not None:
            held.close()


def guard(case):
    return module.OriginalKubeletRouteHandoff(case.own, case.value, case.startup, case.fresh.fd)


def test_legacy_shared_pidfd_inode_accepts_only_the_replacement(handoff, monkeypatch):
    pin = module.fd_pin(handoff.old.fd)
    assert handoff.old.original.pid != handoff.fresh.original.pid
    monkeypatch.setattr(module, "fd_pin", lambda _: pin)
    with ExitStack() as stack:
        frame = guard(handoff)
        bind(stack, handoff, frame)
        frame.current()
    with pytest.raises(ValueError):
        module.OriginalKubeletRouteHandoff(
            handoff.own, handoff.value, handoff.startup, handoff.old.fd
        )


def bind(stack, case, frame):
    stack.callback(frame.close)
    original = custody(stack, case.value, case.write)
    fresh = stack.enter_context(KernelProcessHandle(case.fresh.original, kernel_fd=frame.fd))
    frame.bind(original, fresh, case.primary)
    return original, fresh


@pytest.fixture
def https(handoff, monkeypatch):
    state = dict(ready="False", denied=None, calls=[])
    declared = handoff.declared
    target = declared["target"]

    def constructor(self, config):
        self.config, self.target, self.http = config, copy.deepcopy(config.target), object()
        self.scope_verified = False

    def request(self, method, path, body=None, **_):
        state["calls"].append((method, path))
        denied = state["denied"]
        if path.endswith("/selfsubjectreviews"):
            return dict(
                apiVersion=body["apiVersion"],
                kind=body["kind"],
                status=dict(
                    userInfo=dict(
                        username="TEST-other"
                        if denied == "subject"
                        else declared["expected_subject"]
                    )
                ),
            )
        if path.endswith("/selfsubjectaccessreviews"):
            return dict(
                apiVersion=body["apiVersion"],
                kind=body["kind"],
                spec=body["spec"],
                status=dict(allowed=denied != "rights"),
            )
        if path.startswith("/api/v1/namespaces/"):
            name = path.rsplit("/", 1)[1]
            key = (
                "cluster_uid"
                if name == "kube-system"
                else "system_namespace_uid"
                if name == target["system_namespace"]
                else "trial_namespace_uid"
            )
            return dict(
                apiVersion="v1", kind="Namespace", metadata=dict(name=name, uid=target[key])
            )
        assert method == "GET" and path == "/api/v1/nodes/" + target["node"]
        return dict(
            apiVersion="v1",
            kind="Node",
            metadata=dict(
                name=target["node"], uid=str(uuid4()) if denied == "UID" else target["node_uid"]
            ),
            spec=dict(unschedulable=denied == "cordoned"),
            status=dict(
                nodeInfo=dict(bootID=str(uuid4()) if denied == "boot" else target["boot_id"]),
                conditions=[dict(type="Ready", status=state["ready"])],
            ),
        )

    monkeypatch.setattr(bootstrap.PilotKubernetesHTTPS, "__init__", constructor)
    monkeypatch.setattr(bootstrap.KubernetesHTTPS, "request", request)
    return state


def test_original_fresh_FD_custody_primary_and_first_listener(handoff, monkeypatch):
    borrowed = handoff.fresh.fd
    with ExitStack() as stack:
        frame = guard(handoff)
        actor, fresh = bind(stack, handoff, frame)
        monkeypatch.setattr(command.KernelProcessHandle, "__init__", duplicate_only())
        with command.OriginalKubeletResources(
            handoff.value, actor, primary=handoff.primary, kubelet_handle=fresh
        ) as resource:
            frame.current()
            assert resource.kubelet.inspect() == fresh.original
            assert resource.inherited()["profile"] == command.WHOLE_PROFILE
        frame.current()
    assert frame.closed and handoff.fresh.inspect() == handoff.fresh.original
    assert os.fstat(borrowed)
    assert Path(handoff.value["listener"]["path"]).exists()  # NEVER unlink/adopt on close.


def duplicate_only():
    original = command.KernelProcessHandle.__init__

    def create(self, identity, *, kernel_fd=None):
        assert kernel_fd is not None, "No pidfd_open/discovery during fresh handoff"
        return original(self, identity, kernel_fd=kernel_fd)

    return create


@pytest.mark.parametrize("ready", ["False", "Unknown", "True"])
def test_health_not_transport_authority_but_normal_bootstrap_is_strict(handoff, https, ready):
    https["ready"] = ready
    if ready != "True":
        with pytest.raises(ValueError):
            bootstrap.OriginalGPUNodeBootstrap(
                handoff.declared, handoff.startup["bootstrap_credentials"]
            )
    with ExitStack() as stack:
        frame = guard(handoff)
        stack.callback(frame.close)
        entry = bootstrap.OriginalGPUNodeBootstrap(
            handoff.declared,
            handoff.startup["bootstrap_credentials"],
            transport_handoff=frame,
            transport_entry_only=True,
        )
        assert entry.transport_entry_only
        with pytest.raises(ValueError):
            bootstrap.OriginalGPUNodeBootstrap(
                handoff.declared, handoff.startup["bootstrap_credentials"], transport_handoff=frame
            )  # Unbound entry guard cannot authorize a writable bootstrap.
        bind(stack, handoff, frame)
        admitted = bootstrap.OriginalGPUNodeBootstrap(
            handoff.declared, handoff.startup["bootstrap_credentials"], transport_handoff=frame
        )
        result = admitted.current()
        assert not any(result[k] for k in result if k != "node_bootstrap_scope_current")
        assert all(
            m == "GET" or p.endswith(("/selfsubjectreviews", "/selfsubjectaccessreviews"))
            for m, p in https["calls"]
        )


@pytest.mark.parametrize("denied", ["subject", "rights", "UID", "boot", "cordoned"])
def test_NotReady_never_bypasses_current_permissions_or_scope(handoff, https, denied):
    with ExitStack() as stack:
        frame = guard(handoff)
        bind(stack, handoff, frame)
        port = bootstrap.OriginalGPUNodeBootstrap(
            handoff.declared, handoff.startup["bootstrap_credentials"], transport_handoff=frame
        )
        https["denied"] = denied
        with pytest.raises(ValueError):
            port.current()
        frame.current()  # Local transport proof cannot repair/regrant HTTP rights.


@pytest.mark.parametrize(
    "change",
    [
        "retire",
        "defaults",
        "foreign",
        "deleted",
        "wire",
        "closed",
        "scope",
        "primary",
        "directory",
        "bound",
    ],
)
def test_bound_handoff_revocation_stops_without_repair(handoff, change):
    with ExitStack() as stack:
        frame = guard(handoff)
        bind(stack, handoff, frame)
        before = handoff.own.joinpath("activate-signal-intent.json").read_bytes()
        leaf = handoff.host / route.LEAF
        if change == "retire":
            route.retire(handoff.own)
        elif change == "defaults":
            (handoff.host / route.DEFAULT).write_bytes(b"TEST changed")
        elif change == "foreign":
            leaf.unlink()
            leaf.write_bytes(b"TEST foreign retained")
            leaf.chmod(0o600)
        elif change == "deleted":
            leaf.unlink()
        elif change == "wire":
            frame.value["actor"]["start_ticks"] += 1
        elif change == "closed":
            frame.close()
        elif change == "scope":
            frame.declared["target"]["node_uid"] = str(uuid4())
        elif change == "primary":
            handoff.primary[0].close()
        elif change == "directory":
            handoff.own.rename(handoff.own.with_name("retained-original"))
            handoff.own.mkdir(mode=0o700)
        else:
            frame.bound = tuple([*frame.bound])
        with pytest.raises((ValueError, OSError, KeyError)):
            frame.current()
        if change != "directory":
            assert handoff.own.joinpath("activate-signal-intent.json").read_bytes() == before
        if change == "foreign":
            assert leaf.read_bytes() == b"TEST foreign retained"
        if change == "deleted":
            assert not leaf.exists()


@pytest.mark.parametrize("change", ["old", "identity", "endpoint", "scope", "profile", "fd"])
def test_bad_fresh_original_denied_before_listener(handoff, change):
    fd = handoff.fresh.fd
    if change == "old":
        fd = handoff.old.fd
        handoff.value["kubelet"]["identity"] = asdict(handoff.old.original)
    elif change == "identity":
        handoff.value["kubelet"]["identity"]["pid"] += 9999
    elif change == "endpoint":
        handoff.value["listener"]["path"] += ".foreign"
    elif change == "scope":
        handoff.declared["target"]["node_uid"] = str(uuid4())
    elif change == "profile":
        handoff.value["profile"] = command.BOUND_PROFILE
    else:
        fd = handoff.primary[0].fileno()
    with pytest.raises((ValueError, OSError)):
        module.OriginalKubeletRouteHandoff(handoff.own, handoff.value, handoff.startup, fd)
    assert not Path(handoff.value["listener"]["path"]).exists()
    assert handoff.fresh.inspect() == handoff.fresh.original


def test_current_parallel_and_reopen_never_adopts_existing_listener(handoff):
    with ExitStack() as stack:
        frame = guard(handoff)
        actor, fresh = bind(stack, handoff, frame)
        with ThreadPoolExecutor(max_workers=8) as pool:
            assert list(pool.map(lambda _: frame.current(), range(16))) == [None] * 16
        resource = stack.enter_context(
            command.OriginalKubeletResources(
                handoff.value, actor, primary=handoff.primary, kubelet_handle=fresh
            )
        )
        original_inode = Path(resource.path).stat().st_ino
        reopened = guard(handoff)
        stack.callback(reopened.close)
        reopened.bind(actor, fresh, handoff.primary)  # Reuse wire, NEVER rewrite retained custody.
        with pytest.raises(OSError):
            command.OriginalKubeletResources(
                handoff.value, actor, primary=handoff.primary, kubelet_handle=fresh
            )
        assert Path(resource.path).stat().st_ino == original_inode
        frame.current()


@pytest.mark.parametrize(
    "failure",
    [
        None,
        "constructor",
        "runtime.start",
        "prepare",
        "frontend.construct",
        "frontend.start",
        "frontend.stop",
    ],
)
def test_same_command_drains_or_retains_original_handoff(
    handoff, prepared, monkeypatch, capfd, failure
):
    original_run = command.run
    frames = []

    def run(action, path):
        configured = command._configured  # Existing TEST lifecycle harness only.

        def current_config(value, *, readonly, transport_handoff):
            transport_handoff.current()
            assert transport_handoff.bound is not None
            frames.append(transport_handoff)
            return configured(value, readonly=readonly)

        monkeypatch.setattr(command, "_configured", current_config)
        code = original_run(
            action,
            path,
            route_directory=handoff.own,
            kubelet_fd=handoff.fresh.fd,
            kubelet_identity=asdict(handoff.fresh.original),
        )
        assert len(frames) == 1
        if failure == "frontend.stop":
            assert not frames[0].closed
            frames[0].current()  # Uncertain pop_all holds fresh FD/custody/primary.
        else:
            assert frames[0].closed
        assert handoff.fresh.inspect() == handoff.fresh.original
        return code

    monkeypatch.setattr(command, "run", run)
    supervise((handoff.value, handoff.write), prepared, monkeypatch, capfd, failure)
    assert frames[0].closed  # Harness explicitly closes only TEST uncertain stack.


@pytest.mark.parametrize("argument", ["directory", "fd", "identity", "inspect"])
def test_partial_or_inspection_handoff_denied_without_S1(handoff, monkeypatch, capfd, argument):
    kwargs = dict(
        route_directory=handoff.own,
        kubelet_fd=handoff.fresh.fd,
        kubelet_identity=asdict(handoff.fresh.original),
    )
    action = "--serve-kubelet"
    if argument == "inspect":
        action = "--inspect-kubelet"
    else:
        kwargs[
            {"directory": "route_directory", "fd": "kubelet_fd", "identity": "kubelet_identity"}[
                argument
            ]
        ] = None
    monkeypatch.setattr(command, "_configured", lambda *a, **k: pytest.fail("writable S1"))
    assert command.run(action, handoff.write(handoff.value), **kwargs) == 1
    assert capfd.readouterr().err == "RuntimeOriginalKubeletStartupRejected\n"
    assert not Path(handoff.value["listener"]["path"]).exists()


def test_unbound_guard_rejected_before_writable_S1(handoff, https, monkeypatch):
    import gpu_platform_agent.nri_s1_install_journal as engine

    frame = guard(handoff)
    try:
        monkeypatch.setattr(runtime, "_link_pin_inputs", lambda *a, **k: {})
        monkeypatch.setattr(engine, "S1InstallJournal", lambda **k: pytest.fail("writable S1"))
        with pytest.raises(ValueError):
            runtime._configured(handoff.startup, readonly=False, transport_handoff=frame)
        assert not Path(handoff.value["listener"]["path"]).exists()
    finally:
        frame.close()


def test_entry_checks_current_auth_before_namespace_and_never_serves(handoff, https, monkeypatch):
    from gpu_platform_agent.runtime_cgroup_view import OriginalCgroupViewPolicy

    events = []

    class View:
        def __init__(self, policy):
            events.append("constructed")

        def __enter__(self):
            events.append("entered")

    monkeypatch.setattr(environment, "OriginalCgroupView", View)  # TEST namespace positive.
    policy = OriginalCgroupViewPolicy(handoff.declared["target"]["boot_id"], "a" * 64, (1, 2))
    frame = guard(handoff)
    try:
        https["denied"] = "rights"
        with pytest.raises(ValueError):
            environment.enter(handoff.startup, policy, admission=True, transport_handoff=frame)
        assert events == []
        https["denied"] = None
        environment.enter(handoff.startup, policy, admission=True, transport_handoff=frame)
        assert events == ["constructed", "entered"]
        with pytest.raises(ValueError):
            environment.enter(handoff.startup, policy, admission=False, transport_handoff=frame)
    finally:
        frame.close()


def test_dead_fresh_original_never_reopens_or_signals(handoff, prepared, monkeypatch):
    with ExitStack() as stack:
        frame = guard(handoff)
        bind(stack, handoff, frame)
        prepared["client"].terminate()  # Exact local fixture child only, not kubelet.
        prepared["client"].wait(timeout=5)
        monkeypatch.setattr(module.signal, "pidfd_send_signal", lambda *a: pytest.fail("signal"))
        with pytest.raises(ValueError):
            frame.current()


def test_entry_only_port_cannot_become_host_installer(handoff, https):
    from gpu_platform_agent.nri_s1_install_journal import S1InstallJournal
    from gpu_platform_agent.runtime_gpu_host_install import OriginalGPUHostInstaller
    from gpu_platform_agent.systemd_private_manager import PrivateSystemdManager
    from test_runtime_gpu_host_bootstrap import plan

    frame = guard(handoff)
    try:
        port = bootstrap.OriginalGPUNodeBootstrap(
            handoff.declared,
            handoff.startup["bootstrap_credentials"],
            transport_handoff=frame,
            transport_entry_only=True,
        )
        store = S1InstallJournal(**runtime._journal_inputs(handoff.startup))
        try:
            manager = object.__new__(PrivateSystemdManager)  # TEST positive type/plan only.
            manager.plan = plan(store)
            with pytest.raises(ValueError):
                OriginalGPUHostInstaller(store, manager, bootstrap=port)
            assert store.host_status()["event_head"] == "0" * 64
        finally:
            store.close()
    finally:
        frame.close()


def test_closed_serve_CLI_keeps_original_wire_and_FD(handoff, monkeypatch):
    path = handoff.own / "serve.json"
    wire = dict(
        profile=module.PROFILE,
        kubelet=dict(fd=handoff.fresh.fd, identity=asdict(handoff.fresh.original)),
        startup_file=handoff.write(handoff.value),
    )
    path.write_text(json.dumps(wire))
    path.chmod(0o600)
    calls = []

    def serve(action, source, **kw):
        calls.append((action, source, kw))
        assert kw["route_directory"] == handoff.own and kw["kubelet_fd"] == handoff.fresh.fd
        assert command.identity(kw["kubelet_identity"]) == handoff.fresh.original
        return 1  # Lost/rejected serve must not be printed as a positive receipt.

    monkeypatch.setattr(command, "run", serve)
    monkeypatch.setattr(
        sys, "argv", ["transition", "serve", "--directory", str(handoff.own), "--inputs", str(path)]
    )
    with pytest.raises(SystemExit) as error:
        module.main()
    assert error.value.code == 1 and len(calls) == 1
    assert handoff.fresh.inspect() == handoff.fresh.original


def test_production_handoff_root_check_not_silently_disabled(handoff, monkeypatch):
    monkeypatch.setattr(module, "root", lambda: module.check(os.getuid() == os.getgid() == 0))
    monkeypatch.setattr(module.os, "getuid", lambda: 10001)
    with pytest.raises(ValueError):
        guard(handoff)


@pytest.mark.parametrize("loss", ["before-listener", "after-listener"])
def test_controller_exit_retains_original_leaf_no_listener_adoption(handoff, loss):
    listener = Path(handoff.value["listener"]["path"])
    source = handoff.own / "child-source.json"
    source.write_text(json.dumps(handoff.value))
    source.chmod(0o600)
    # New clean interpreter, not fork-inherited Python/gRPC locks/opaque ports.
    result = subprocess.run(
        [
            sys.executable,
            "-B",
            "-c",
            TEST_CONTROLLER,
            str(source),
            str(handoff.own),
            str(handoff.host),
            str(handoff.fresh.fd),
            loss,
        ],
        pass_fds=(handoff.fresh.fd, handoff.primary[0].fileno(), handoff.primary[1].fd),
        capture_output=True,
        timeout=20,
    )
    assert result.returncode == (79 if loss == "before-listener" else 80), result.stderr.decode()
    with ExitStack() as stack:
        frame = guard(handoff)
        actor, fresh = bind(stack, handoff, frame)
        if loss == "after-listener":
            inode = listener.stat().st_ino
            with pytest.raises(OSError):
                command.OriginalKubeletResources(
                    handoff.value, actor, primary=handoff.primary, kubelet_handle=fresh
                )
            assert listener.stat().st_ino == inode
        else:
            assert not listener.exists()
            stack.enter_context(
                command.OriginalKubeletResources(
                    handoff.value, actor, primary=handoff.primary, kubelet_handle=fresh
                )
            )
        frame.current()


TEST_CONTROLLER = """
import json,os,socket,sys
from contextlib import ExitStack
from dataclasses import asdict
from pathlib import Path
from gpu_platform_agent import runtime_kubelet_command as command
command._validate_launch_envelope=lambda _:None # TEST metadata-only crash producer, no native/S1
from gpu_platform_agent import runtime_kubelet_route as route
from gpu_platform_agent import runtime_kubelet_transition as module
from gpu_platform_agent.runtime_cri_peer import KernelProcessHandle,ShimIdentity
value=json.loads(Path(sys.argv[1]).read_bytes());own=Path(sys.argv[2])
route.HOST=Path(sys.argv[3]);fd=int(sys.argv[4]);loss=sys.argv[5]
original_body=route.body;endpoint='unix://'+value['listener']['path']
def TEST_body(wire):
 if wire==endpoint:return original_body('unix:///var/lib/gpu-platform/TEST/whole.sock').replace(b'unix:///var/lib/gpu-platform/TEST/whole.sock',wire.encode())
 return original_body(wire)
route.body=TEST_body;module.root=lambda:None # TEST-only path/root, kernel ports remain real.
value['actor']=asdict(ShimIdentity.inspect_kernel(os.getpid()))
wire=own/'controller-wire.json';wire.write_text(json.dumps(value));wire.chmod(0o600)
with ExitStack() as stack:
 frame=module.OriginalKubeletRouteHandoff(own,value,value['startup'],fd);stack.callback(frame.close)
 actor=command._Custody(stack);actor.retain(str(wire),2*1024**2);actor.approve(command.identity(value['actor']))
 fresh=stack.enter_context(KernelProcessHandle(command.identity(value['kubelet']['identity']),kernel_fd=frame.fd))
 peer=stack.enter_context(KernelProcessHandle(command.identity(value['primary']['identity']),kernel_fd=value['primary']['peer_fd']))
 channel=stack.enter_context(socket.socket(fileno=os.dup(value['primary']['fd'])))
 primary=channel,peer;frame.bind(actor,fresh,primary)
 if loss=='before-listener':os._exit(79)
 stack.enter_context(command.OriginalKubeletResources(value,actor,primary=primary,kubelet_handle=fresh))
 os._exit(80) # Real loss: no ExitStack/guard cleanup.
"""


def test_full_kernel_identity_failure_before_listener_and_writable_S1(handoff, monkeypatch, capfd):
    handoff.value["kubelet"]["identity"]["start_ticks"] += 1
    monkeypatch.setattr(command, "_configured", lambda *a, **k: pytest.fail("writable S1"))
    assert (
        command.run(
            "--serve-kubelet",
            handoff.write(handoff.value),
            route_directory=handoff.own,
            kubelet_fd=handoff.fresh.fd,
            kubelet_identity=handoff.value["kubelet"]["identity"],
        )
        == 1
    )
    assert capfd.readouterr().err == "RuntimeOriginalKubeletStartupRejected\n"
    assert not Path(handoff.value["listener"]["path"]).exists()


@pytest.mark.parametrize("prebound", [False, True])
def test_real_Go_CRI_primary_and_scoped_restart_with_original_handoff(
    handoff, prepared, monkeypatch, prebound
):
    original_resources = command.OriginalKubeletResources
    frames = []

    def provision(value, actor, *, primary, route_listener=None):
        # Caller fixture explicitly holds its NEW local client once. Product
        # receives this already held FD and must only duplicate/check it.
        caller = KernelProcessHandle(command.identity(value["kubelet"]["identity"]))
        frame = None
        try:
            frame = module.OriginalKubeletRouteHandoff(
                handoff.own, value, handoff.startup, caller.fd
            )
            frame.bind(actor, caller, primary)
            owner = original_resources(
                value, actor, primary=primary, kubelet_handle=caller, route_listener=route_listener
            )
        except BaseException:
            if frame is not None:
                frame.close()
            caller.close()
            raise
        frames.append(frame)
        current, close = owner.current, owner.close

        def checked():
            frame.current()
            current()

        def closed():
            close()
            frame.close()
            caller.close()

        owner.current, owner.close = checked, closed  # TEST orchestration, real product checks.
        return owner

    monkeypatch.setattr(command, "OriginalKubeletResources", provision)
    # Concrete sealed Go/Unix request/primary pass-through + scoped three
    # stages/restart. Native execution/source/domain positives remain TEST.
    whole_packets(
        (handoff.value, handoff.write, handoff.primary, handoff.calls),
        prepared,
        monkeypatch,
        prebound=prebound,
    )
    assert len(frames) == 1 and frames[0].closed


def test_missing_original_directory_does_not_leak_new_duplicate(handoff, monkeypatch):
    original = module.os.dup
    opened = []

    def duplicate(fd):
        owned = original(fd)
        opened.append(owned)
        return owned

    monkeypatch.setattr(module.os, "dup", duplicate)
    try:
        with pytest.raises((ValueError, OSError)):
            module.OriginalKubeletRouteHandoff(
                handoff.own.with_name("missing"), handoff.value, handoff.startup, handoff.fresh.fd
            )
        assert not opened  # Failure occurs BEFORE dup; no torn-constructor leak.
        assert handoff.fresh.inspect() == handoff.fresh.original
    finally:
        for fd in opened:
            os.close(fd)  # Only this TEST's own duplicate if the regression fails.


def test_transport_health_exception_never_becomes_operational_Ready_proof(handoff, https):
    with ExitStack() as stack:
        frame = guard(handoff)
        bind(stack, handoff, frame)
        port = bootstrap.OriginalGPUNodeBootstrap(
            handoff.declared, handoff.startup["bootstrap_credentials"], transport_handoff=frame
        )
        port.current()  # TEST NotReady transport is permitted, never Ready proof.
        with module.locked(handoff.own) as (_, value):
            with pytest.raises(ValueError):
                module.bootstrap_current(port, value)
        # The old check CLI constructs its own STRICT normal concrete port.
        with pytest.raises(ValueError):
            bootstrap.OriginalGPUNodeBootstrap(
                handoff.declared, handoff.startup["bootstrap_credentials"]
            )
