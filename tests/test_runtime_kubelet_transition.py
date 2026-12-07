"""Local /tmp files + REAL child pidfds/SIGTERM; bootstrap/root positives TEST.

No kubelet, RKE2 restart, actual node permission or GPU/accounting authority.
"""

import json
import os
import signal
import socket
import subprocess
import sys
import tempfile
from concurrent.futures import ThreadPoolExecutor
from contextlib import ExitStack
from dataclasses import asdict, replace
from pathlib import Path
from types import SimpleNamespace
from uuid import uuid4

import pytest
from gpu_platform_agent import runtime_kubelet_route as route
from gpu_platform_agent import runtime_kubelet_transition as module
from gpu_platform_agent.runtime_cri_peer import KernelProcessHandle, ShimIdentity
from gpu_platform_agent.runtime_gpu_host_bootstrap import OriginalGPUNodeBootstrap
from gpu_platform_agent.runtime_kubelet_command import OriginalRouteListener
from gpu_platform_agent.scoped_runc import DirectoryPin
from gpu_platform_evidence import canonical, digest

PRODUCTION_ROOT = module.root
REQUIRE_ROUTE_SOCKET = module.require_route_socket


@pytest.fixture
def case(tmp_path, monkeypatch):
    tmp_path.chmod(0o700)
    host = tmp_path / "kubelet.conf.d"
    host.mkdir(mode=0o700)
    leaf = host / route.DEFAULT
    leaf.write_bytes(b"TEST unchanged defaults\n")
    leaf.chmod(0o600)
    own = tmp_path / "operation"
    args = dict(
        cluster_uid=str(uuid4()),
        node_uid=str(uuid4()),
        boot_id=Path("/proc/sys/kernel/random/boot_id").read_text().strip(),
    )
    target_endpoint = "unix:///var/lib/gpu-platform/TEST/whole.sock"
    route.prepare(own, host, route.snapshot(host), target_endpoint, **args)
    state = dict(endpoint="unix:///TEST/original.sock", ready=True, permission=True, calls=0)
    bootstrap = object.__new__(OriginalGPUNodeBootstrap)
    bootstrap.declared = dict(target=dict(**args, node="TEST-node"))

    def current(self):
        assert self is bootstrap
        state["calls"] += 1
        if not state["ready"] or not state["permission"]:
            raise ValueError("TEST current permission/Ready denied")

    def request(method, path):
        assert (method, path) == ("GET", "/api/v1/nodes/TEST-node/proxy/configz")
        return dict(kubeletconfig=dict(containerRuntimeEndpoint=state["endpoint"]))

    monkeypatch.setattr(OriginalGPUNodeBootstrap, "current", current)  # TEST HTTP port.
    bootstrap.transport = SimpleNamespace(request=request)
    monkeypatch.setattr(module, "root", lambda: None)  # TEST root approval, not host permission.
    monkeypatch.setattr(module, "require_route_socket", lambda endpoint: None)
    children, handles = [], []

    def child():
        p = subprocess.Popen(
            [
                sys.executable,
                "-I",
                "-B",
                "-c",
                'import sys; print("TEST-ready",flush=True); sys.stdin.buffer.read()',
            ],
            stdin=subprocess.PIPE,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
        )
        children.append(p)
        assert p.stdout.readline() == b"TEST-ready\n"
        held = KernelProcessHandle(ShimIdentity.inspect_kernel(p.pid))
        handles.append(held)
        return p, held

    value = SimpleNamespace(
        host=host, own=own, bootstrap=bootstrap, state=state, endpoint=target_endpoint, child=child
    )
    try:
        yield value
    finally:
        for p in children:
            if p.poll() is None:
                p.terminate()  # Only the exact local fixture child created above.
            p.wait(timeout=5)
            for stream in (p.stdin, p.stdout, p.stderr):
                stream.close()
        for h in handles:
            h.close()


def activate(case):
    child, held = case.child()
    value = module.activate(case.own, case.bootstrap, held)
    assert value["signal_intent_durable"] and not value["supervisor_restart_verified"]
    assert not value["native_whole_route_verified"]
    child.wait(timeout=5)
    observed = module.observe(case.own, "activate", held.fd)
    assert observed["original_process_exited"]
    return held


@pytest.mark.parametrize("path_state", ["missing", "file", "bound"])
def test_unavailable_socket_keeps_route_and_kubelet_unchanged(case, monkeypatch, path_state):
    child, held = case.child()
    before = route.snapshot(case.host)
    with (
        tempfile.TemporaryDirectory(prefix="gp-cri-") as temp,
        socket.socket(socket.AF_UNIX, socket.SOCK_STREAM) as listener,
    ):
        path = Path(temp) / "cri.sock"
        if path_state == "file":
            path.touch()
        elif path_state == "bound":
            listener.bind(str(path))
        monkeypatch.setattr(
            module, "require_route_socket", lambda endpoint: REQUIRE_ROUTE_SOCKET(f"unix://{path}")
        )
        with pytest.raises(ValueError, match="KubeletRouteSocketUnavailable"):
            module.activate(case.own, case.bootstrap, held)
        assert route.snapshot(case.host) == before
        assert not (case.own / "transition.json").exists()
        assert not (case.own / "publish-intent.json").exists()
        assert not (case.own / "activate-signal-intent.json").exists()
        assert child.poll() is None


def test_route_socket_probe_accepts_listening_unix_socket():
    with (
        tempfile.TemporaryDirectory(prefix="gp-cri-") as temp,
        socket.socket(socket.AF_UNIX, socket.SOCK_STREAM) as listener,
    ):
        path = Path(temp) / "cri.sock"
        listener.bind(str(path))
        listener.listen(1)
        REQUIRE_ROUTE_SOCKET(f"unix://{path}")


def test_first_client_can_connect_before_frontend_inherits_listener():
    with tempfile.TemporaryDirectory(prefix="gp-cri-") as temp, ExitStack() as stack:
        inputs = {"path": temp + "/cri.sock", "parent_pin": asdict(DirectoryPin.capture(temp))}
        original = OriginalRouteListener(stack, inputs)
        client = stack.enter_context(socket.socket(socket.AF_UNIX, socket.SOCK_STREAM))
        client.settimeout(1)
        client.connect(inputs["path"])
        client.sendall(b"first request")
        worker = OriginalRouteListener(stack, inputs, inherited=original.inherited(inputs))
        assert worker.socket_pin == original.socket_pin
        accepted, _ = worker.socket.accept()
        with accepted:
            accepted.settimeout(1)
            assert accepted.recv(32) == b"first request"
            accepted.sendall(b"first response")
        assert client.recv(32) == b"first response"


@pytest.mark.parametrize("legacy_shared_pidfd_pin", [False, True])
def test_activate_restore_requires_fresh_process_actual_endpoint_and_Ready(
    case, monkeypatch, legacy_shared_pidfd_pin
):
    before = route.snapshot(case.host)
    original = activate(case)
    if legacy_shared_pidfd_pin:
        pin = module.fd_pin(original.fd)
        monkeypatch.setattr(module, "fd_pin", lambda _: pin)
    inode = (case.host / route.LEAF).stat().st_ino
    second, held = case.child()
    case.state["endpoint"] = case.endpoint
    report = module.check_ready(case.own, "activate", case.bootstrap, held)
    assert report["metadata_route_and_Ready_checked"]
    assert not report["runtime_or_GPU_or_accounting_authority"]
    value = module.restore(case.own, held)
    assert not value["supervisor_restart_verified"]
    assert not (case.host / route.LEAF).exists()
    assert (case.own / "retained").stat().st_ino == inode
    second.wait(timeout=5)
    assert module.observe(case.own, "restore", held.fd)["original_process_exited"]
    _, fresh = case.child()
    case.state["endpoint"] = "unix:///TEST/original.sock"
    assert module.check_ready(case.own, "restore", case.bootstrap, fresh)[
        "metadata_route_and_Ready_checked"
    ]
    assert route.snapshot(case.host) == before


@pytest.mark.parametrize("loss", ["before", "after"])
def test_durable_signal_intent_never_resends_ambiguous_request(case, monkeypatch, loss):
    p, held = case.child()
    actual = module.signal.pidfd_send_signal
    calls = []

    def lost(*a):
        calls.append(a)
        if loss == "after":
            actual(*a)
        raise OSError("TEST lost return")

    monkeypatch.setattr(module.signal, "pidfd_send_signal", lost)
    with pytest.raises(OSError):
        module.activate(case.own, case.bootstrap, held)
    monkeypatch.setattr(module.signal, "pidfd_send_signal", lambda *a: pytest.fail("resend"))
    if loss == "before":
        result = module.activate(case.own, case.bootstrap, held)
        assert not result["original_process_exited"]
    else:
        p.wait(timeout=5)
        result = module.observe(case.own, "activate", held.fd)
        assert result["original_process_exited"]
    assert not result["signal_return_recorded"]
    assert len(calls) == 1 and calls[0] == (held.fd, signal.SIGTERM, None, 0)


def test_concurrent_operators_send_once_without_retry(case, monkeypatch):
    _, held = case.child()
    calls = []
    monkeypatch.setattr(module.signal, "pidfd_send_signal", lambda *a: calls.append(a))
    with ThreadPoolExecutor(max_workers=8) as pool:
        results = list(
            pool.map(lambda _: module.activate(case.own, case.bootstrap, held), range(16))
        )
    assert len(calls) == 1 and all(r["signal_return_recorded"] for r in results)
    assert all(not r["original_process_exited"] for r in results)


@pytest.mark.parametrize("phase", ["before_publish", "after_publish"])
def test_current_permission_loss_prevents_signal_and_restore_needs_no_admission(
    case, monkeypatch, phase
):
    _, held = case.child()
    actual = route.publish

    def publish(directory):
        if phase == "before_publish":
            raise ValueError("TEST publish not attempted")
        result = actual(directory)
        case.state["permission"] = False
        return result

    monkeypatch.setattr(route, "publish", publish)
    with pytest.raises(ValueError):
        module.activate(case.own, case.bootstrap, held)
    assert not (case.own / "activate-signal-intent.json").exists()
    case.state.update(permission=False, ready=False)
    calls = []
    monkeypatch.setattr(module.signal, "pidfd_send_signal", lambda *a: calls.append(a))
    result = module.restore(case.own, held)
    assert len(calls) == (phase == "after_publish")
    assert result["direction"] == "restore" and not (case.host / route.LEAF).exists()


@pytest.mark.parametrize("change", ["defaults", "foreign", "removed", "boot", "FD", "permission"])
def test_late_change_before_signal_denies_effect_and_preserves_unknown(case, monkeypatch, change):
    _, held = case.child()
    original = route.record

    def record(directory, name, value):
        original(directory, name, value)
        if name == "activate-signal-intent.json":
            if change == "defaults":
                (case.host / route.DEFAULT).write_bytes(b"TEST changed\n")
            elif change == "foreign":
                (case.host / route.LEAF).rename(case.host / "saved")
                leaf = case.host / route.LEAF
                leaf.write_bytes(b"TEST foreign\n")
                leaf.chmod(0o600)
            elif change == "removed":
                (case.host / route.LEAF).rename(case.host / "saved")
            elif change == "FD":
                held.close()
            elif change == "permission":
                case.state["permission"] = False
            else:
                old = held.original
                held.original = replace(old, boot_id=str(uuid4()))

    monkeypatch.setattr(route, "record", record)
    monkeypatch.setattr(module.signal, "pidfd_send_signal", lambda *a: pytest.fail("signal"))
    with pytest.raises((ValueError, OSError, TypeError)):
        module.activate(case.own, case.bootstrap, held)
    assert (case.own / "activate-signal-intent.json").exists()
    assert not (case.own / "activate-signal-returned.json").exists()


@pytest.mark.parametrize(
    "change", ["Ready", "endpoint", "permission", "scope", "defaults", "foreign", "closed"]
)
def test_fresh_check_is_readonly_and_never_trusts_historical_ready(case, change):
    activate(case)
    _, held = case.child()
    case.state["endpoint"] = case.endpoint
    assert module.check_ready(case.own, "activate", case.bootstrap, held)[
        "metadata_route_and_Ready_checked"
    ]
    if change in {"Ready", "permission", "endpoint"}:
        case.state[{"Ready": "ready"}.get(change, change)] = (
            False if change != "endpoint" else "unix:///TEST/other.sock"
        )
    elif change == "scope":
        case.bootstrap.declared["target"]["node_uid"] = str(uuid4())
    elif change == "defaults":
        (case.host / route.DEFAULT).write_bytes(b"TEST changed\n")
    elif change == "closed":
        held.close()
    else:
        (case.host / route.LEAF).rename(case.host / "saved")
        leaf = case.host / route.LEAF
        leaf.write_bytes((case.own / "body").read_bytes())
        leaf.chmod(0o600)
    with pytest.raises((ValueError, OSError)):
        module.check_ready(case.own, "activate", case.bootstrap, held)
    assert not (case.own / "ready.json").exists()


def test_foreign_matching_pidfd_and_stale_incarnation_are_not_adopted(case):
    activate(case)
    _, other = case.child()
    with pytest.raises(ValueError):
        module.observe(case.own, "activate", other.fd)
    with pytest.raises(ValueError):
        module.activate(case.own, case.bootstrap, other)


@pytest.mark.parametrize(
    "file,change",
    [
        ("transition.json", "baseline"),
        ("activate-signal-intent.json", "pin"),
        ("activate-signal-returned.json", "bool"),
        ("activate-signal-exited.json", "bool"),
    ],
)
def test_corrupt_or_boolean_substituted_records_deny(case, file, change):
    held = activate(case)
    path = case.own / file
    value = json.loads(path.read_bytes())
    if change == "baseline":
        value["baseline_endpoint"] = "unix:///TEST/evil.sock"
        value["sha256"] = digest({k: v for k, v in value.items() if k != "sha256"})
    elif change == "pin":
        value["pidfd_pin"]["inode"] += 1
    else:
        value["signal_" + ("returned" if "returned" in file else "exited")] = 1
    path.write_bytes(canonical(value) + b"\n")
    with pytest.raises(ValueError):
        module.observe(case.own, "activate", held.fd)


def test_restore_retires_file_even_when_default_reload_is_unsafe(case, monkeypatch):
    activate(case)
    _, held = case.child()
    (case.host / route.DEFAULT).write_bytes(b"TEST changed config\n")
    monkeypatch.setattr(module.signal, "pidfd_send_signal", lambda *a: pytest.fail("reload"))
    with pytest.raises(ValueError):
        module.restore(case.own, held)
    assert not (case.host / route.LEAF).exists()
    assert (case.own / "retained").exists()
    assert not (case.own / "restore-signal-intent.json").exists()


@pytest.mark.parametrize("phase", ["before", "after"])
def test_real_operator_process_loss_after_durable_intent_never_resends(case, monkeypatch, phase):
    p, held = case.child()
    # Parent retains the original kernel FD across actual separate controller death.
    code = """import json,os,sys
from pathlib import Path
from gpu_platform_agent import runtime_kubelet_transition as m
from gpu_platform_agent.runtime_cri_peer import KernelProcessHandle,ShimIdentity
from gpu_platform_agent.runtime_gpu_host_bootstrap import OriginalGPUNodeBootstrap
from gpu_platform_agent.runtime_gpu_host_plan import identity
from types import SimpleNamespace
v=json.loads(sys.argv[1]);b=object.__new__(OriginalGPUNodeBootstrap);b.declared=v['bootstrap']
OriginalGPUNodeBootstrap.current=lambda self:None
b.transport=SimpleNamespace(request=lambda *a:dict(kubeletconfig=dict(containerRuntimeEndpoint='unix:///TEST/original.sock')))
m.root=lambda:None
m.require_route_socket=lambda endpoint:None
actual=m.signal.pidfd_send_signal
def die(*a):
 if v['phase']=='after':actual(*a)
 os._exit(79 if v['phase']=='before' else 80)
m.signal.pidfd_send_signal=die
with KernelProcessHandle(identity(v['identity']),kernel_fd=int(sys.argv[2])) as h:m.activate(Path(v['directory']),b,h)
"""
    wire = dict(
        directory=str(case.own),
        identity=asdict(held.original),
        bootstrap=case.bootstrap.declared,
        phase=phase,
    )
    result = subprocess.run(
        [sys.executable, "-B", "-c", code, json.dumps(wire), str(held.fd)],
        pass_fds=(held.fd,),
        capture_output=True,
        timeout=15,
    )
    assert result.returncode == (79 if phase == "before" else 80), result.stderr
    monkeypatch.setattr(module.signal, "pidfd_send_signal", lambda *a: pytest.fail("retry"))
    if phase == "before":
        assert p.poll() is None
        report = module.activate(case.own, case.bootstrap, held)
    else:
        p.wait(timeout=5)
        report = module.observe(case.own, "activate", held.fd)
    assert report["signal_intent_durable"] and not report["signal_return_recorded"]


def test_self_original_process_and_nonroot_gate_are_rejected(case, monkeypatch):
    with KernelProcessHandle(ShimIdentity.inspect_kernel(os.getpid())) as held:
        with pytest.raises(ValueError):
            module.activate(case.own, case.bootstrap, held)
    assert not (case.host / route.LEAF).exists()
    monkeypatch.setattr(module.os, "getuid", lambda: 123)
    monkeypatch.setattr(module.os, "getgid", lambda: 123)
    with pytest.raises(ValueError):
        PRODUCTION_ROOT()


@pytest.mark.parametrize("change", ["extra", "boolean", "identity", "direction", "fixed_host"])
def test_official_cli_closed_shape_fixed_target_and_safe_errors(case, monkeypatch, capsys, change):
    held = activate(case)
    raw = dict(profile=module.PROFILE, kubelet=dict(fd=held.fd, identity=asdict(held.original)))
    if change == "extra":
        raw["credentials"] = "TEST-private-never-print"
    elif change == "boolean":
        raw["kubelet"]["fd"] = True
    elif change == "identity":
        raw["kubelet"]["identity"]["start_ticks"] += 1
    args = [
        "transition",
        "observe",
        "--directory",
        str(case.own),
        "--inputs",
        str(case.own / "inputs.json"),
    ]
    if change != "direction":
        args += ["--direction", "activate"]
    if change != "fixed_host":
        monkeypatch.setattr(route, "HOST", case.host)  # TEST host, never actual production target.
    path = case.own / "inputs.json"
    path.write_bytes(canonical(raw) + b"\n")
    path.chmod(0o600)
    monkeypatch.setattr(sys, "argv", args)
    with pytest.raises(SystemExit) as error:
        module.main()
    assert error.value.code == 2
    output = capsys.readouterr()
    assert not output.out and "TEST-private-never-print" not in output.err


def test_official_cli_observes_original_inherited_dead_pidfd_without_reopening_PID(
    case, monkeypatch, capsys
):
    held = activate(case)
    path = case.own / "inputs.json"
    path.write_bytes(
        canonical(
            dict(profile=module.PROFILE, kubelet=dict(fd=held.fd, identity=asdict(held.original)))
        )
        + b"\n"
    )
    path.chmod(0o600)
    monkeypatch.setattr(route, "HOST", case.host)
    monkeypatch.setattr(
        sys,
        "argv",
        [
            "transition",
            "observe",
            "--directory",
            str(case.own),
            "--inputs",
            str(path),
            "--direction",
            "activate",
        ],
    )
    module.main()
    assert json.loads(capsys.readouterr().out)["original_process_exited"]


def test_restore_reply_loss_keeps_retained_bytes_and_never_resends(case, monkeypatch):
    activate(case)
    _, held = case.child()
    calls = []

    def loss(*a):
        calls.append(a)
        raise OSError("TEST before request")

    monkeypatch.setattr(module.signal, "pidfd_send_signal", loss)
    with pytest.raises(OSError):
        module.restore(case.own, held)
    inode = (case.own / "retained").stat().st_ino
    monkeypatch.setattr(module.signal, "pidfd_send_signal", lambda *a: pytest.fail("restore retry"))
    assert not module.restore(case.own, held)["original_process_exited"]
    assert len(calls) == 1 and (case.own / "retained").stat().st_ino == inode
