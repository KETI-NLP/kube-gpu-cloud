"""Real /tmp child pidfds/route/Unix. Root/bootstrap/current positives TEST.

No actual node restart, GPU, fence, physical return or central settlement.
"""

import copy
import json
import os
import select
import signal
import sys
from concurrent.futures import ThreadPoolExecutor
from dataclasses import asdict
from pathlib import Path
from types import SimpleNamespace

import pytest
from gpu_platform_agent import runtime_gpu_host_bootstrap as bootstrap
from gpu_platform_agent import runtime_kubelet_command as command
from gpu_platform_agent import runtime_kubelet_route as route
from gpu_platform_agent import runtime_kubelet_transition as transition
from gpu_platform_agent.runtime_cri_peer import KernelProcessHandle
from gpu_platform_agent.runtime_gpu_host_execution import _target
from test_runtime_kubelet_preflight import (
    bound as bound,
)
from test_runtime_kubelet_preflight import (
    bridge_binary as bridge_binary,
)
from test_runtime_kubelet_preflight import (
    coordinator as coordinator,
)
from test_runtime_kubelet_preflight import (
    declaration as declaration,
)
from test_runtime_kubelet_preflight import (
    envelope as envelope,
)
from test_runtime_kubelet_preflight import (
    first as first,
)
from test_runtime_kubelet_preflight import (
    prepared as prepared,
)
from test_runtime_kubelet_preflight import (
    target as target,
)
from test_runtime_kubelet_preflight import (
    whole as whole,
)


@pytest.fixture
def activation(first, prepared, tmp_path, monkeypatch):
    value, write, primary, calls, events = first
    held = prepared["values"]["kubelet"]
    startup = value["startup"]
    real_bootstrap = transition.OriginalGPUNodeBootstrap

    def initialize(self, declared, credentials):
        assert declared == startup["journal"]["host_bootstrap"]
        assert credentials == startup["bootstrap_credentials"]
        self.declared = declared
        self.transport = SimpleNamespace(
            request=lambda *_: dict(
                kubeletconfig=dict(containerRuntimeEndpoint="unix:///TEST/original.sock")
            )
        )
        self.current()

    def current(self):
        events.append("current")

    monkeypatch.setattr(bootstrap, "OriginalGPUNodeBootstrap", real_bootstrap)
    monkeypatch.setattr(real_bootstrap, "__init__", initialize)
    monkeypatch.setattr(real_bootstrap, "current", current)
    monkeypatch.setattr(
        transition, "root", lambda: None
    )  # TEST root, actual kernel checks retained.
    host = tmp_path / "kubelet.conf.d"
    host.mkdir(mode=0o700)
    defaults = host / route.DEFAULT
    defaults.write_bytes(b"TEST original defaults\n")
    defaults.chmod(0o600)
    directory = tmp_path / "route"
    endpoint = "unix://" + value["listener"]["path"]
    # Exercise the transition and pidfd handoff without starting another CRI frontend.
    monkeypatch.setattr(transition, "require_route_socket", lambda _: None)
    original_body = route.body

    def TEST_body(wire):
        if wire == endpoint:
            return original_body("unix:///var/lib/gpu-platform/TEST/whole.sock").replace(
                b"unix:///var/lib/gpu-platform/TEST/whole.sock", wire.encode()
            )
        return original_body(wire)

    monkeypatch.setattr(route, "body", TEST_body)  # TEST exact /tmp mapping, no host permission.
    monkeypatch.setattr(route, "HOST", host)
    route.prepare(
        directory,
        host,
        route.snapshot(host),
        endpoint,
        **asdict(_target(startup["execution"]).scope),
    )
    return SimpleNamespace(
        value=value,
        write=write,
        primary=primary,
        calls=calls,
        events=events,
        held=held,
        host=host,
        directory=directory,
        before=route.snapshot(host),
    )


def run(case, **changes):
    args = dict(
        route_directory=case.directory,
        kubelet_fd=case.held.fd,
        kubelet_identity=asdict(case.held.original),
    )
    args.update(changes)
    return command.run(command.ACTIVATE_CHECKED, case.write(case.value), **args)


def exited(fd):
    poll = select.poll()
    poll.register(fd, select.POLLIN)
    return bool(poll.poll(5000))


def test_checked_activation_same_original_pidfd_after_whole_preflight(activation, capfd):
    case = activation
    socket_pin = os.fstat(case.primary[0].fileno())
    assert run(case) == 0
    report = json.loads(capfd.readouterr().out)
    assert report["direction"] == "activate" and report["signal_intent_durable"]
    assert all(
        report[k] is False
        for k in (
            "supervisor_restart_verified",
            "native_whole_route_verified",
            "runtime_or_GPU_or_accounting_authority",
            "automatic_signal_retry",
        )
    )
    assert exited(case.held.fd)  # ORIGINAL local child only, never node Ready/GPU return.
    assert route.snapshot(case.host) == case.before
    assert not os.path.lexists(case.value["listener"]["path"]) and not case.calls
    assert os.fstat(case.primary[0].fileno()) == socket_pin
    case.primary[1].inspect()
    event = json.loads((case.directory / "activate-signal-intent.json").read_bytes())
    assert event["original"]["pid"] == case.held.original.pid
    assert event["pidfd_pin"] == transition.fd_pin(case.held.fd)


@pytest.mark.parametrize(
    "change",
    [
        "actor",
        "kubelet",
        "held-fd",
        "primary-fd",
        "primary-peer",
        "ELF",
        "leaf",
        "execution",
        "endpoint",
        "defaults",
    ],
)
def test_predictable_invalid_first_inputs_never_publish_or_signal(activation, capfd, change):
    case = activation
    args = {}
    if change == "actor":
        case.value["actor"]["start_ticks"] += 1
    elif change == "kubelet":
        case.value["kubelet"]["identity"]["start_ticks"] += 1
    elif change == "held-fd":
        args["kubelet_fd"] = case.primary[1].fd
    elif change == "primary-fd":
        case.value["primary"]["fd"] = 900000
    elif change == "primary-peer":
        case.value["primary"]["identity"]["start_ticks"] += 1
    elif change == "ELF":
        case.value["frontend"]["binary_sha256"] = "0" * 64
    elif change == "leaf":
        Path(case.value["listener"]["path"]).write_bytes(b"TEST never repair")
    elif change == "execution":
        case.value["startup"]["execution"] = None
    elif change == "endpoint":
        # A valid independent route plan may not activate a DIFFERENT ingress.
        case.value["listener"]["path"] += "-different"
    else:
        (case.host / route.DEFAULT).write_bytes(b"TEST intervening defaults")
    assert run(case, **args) == 1
    assert capfd.readouterr().err == "RuntimeOriginalKubeletStartupRejected\n"
    assert not (case.host / route.LEAF).exists()
    assert not (case.directory / "activate-signal-intent.json").exists()
    case.held.inspect()
    case.primary[1].inspect()
    os.fstat(case.primary[0].fileno())
    assert not case.calls


@pytest.mark.parametrize("stage", ["constructor", "late", "before-publish", "after-publish"])
def test_current_authority_denial_never_signals_and_preserves_published_bytes(
    activation, monkeypatch, capfd, stage
):
    case = activation
    calls = []
    threshold = {"constructor": 1, "late": 2, "before-publish": 3, "after-publish": 6}[stage]

    def current(self):
        calls.append("current")
        if len(calls) == threshold:
            raise ValueError("TEST secret must not print")

    monkeypatch.setattr(transition.OriginalGPUNodeBootstrap, "current", current)
    assert run(case) == 1
    result = capfd.readouterr()
    assert result.out == "" and result.err == "RuntimeOriginalKubeletStartupRejected\n"
    case.held.inspect()
    assert not (case.directory / "activate-signal-intent.json").exists()
    assert (case.host / route.LEAF).exists() == (stage == "after-publish")
    assert route.snapshot(case.host) == case.before


def test_existing_signal_intent_never_reissues_even_with_live_original(
    activation, monkeypatch, capfd
):
    case = activation
    sends = []
    monkeypatch.setattr(transition.signal, "pidfd_send_signal", lambda *a: sends.append(a))
    assert run(case) == 0
    capfd.readouterr()
    assert len(sends) == 1
    case.held.inspect()
    # The same ORIGINAL private input and borrowed FD, not new custody/identity.
    original = next(p for p in case.directory.parent.iterdir() if p.name == "kubelet.json")
    assert (
        command.run(
            command.ACTIVATE_CHECKED,
            str(original),
            route_directory=case.directory,
            kubelet_fd=case.held.fd,
            kubelet_identity=asdict(case.held.original),
        )
        == 0
    )
    assert len(sends) == 1
    assert not json.loads(capfd.readouterr().out)["automatic_signal_retry"]


@pytest.mark.parametrize("missing", ["directory", "fd", "identity"])
def test_checked_activation_requires_complete_original_live_arguments(activation, capfd, missing):
    case = activation
    key = {"directory": "route_directory", "fd": "kubelet_fd", "identity": "kubelet_identity"}[
        missing
    ]
    assert run(case, **{key: None}) == 1
    assert not case.events
    assert capfd.readouterr().out == "" and not (case.host / route.LEAF).exists()


def test_cli_closed_inputs_delegate_same_process_not_subprocess(
    activation, tmp_path, monkeypatch, capfd
):
    case = activation
    startup_file = case.write(case.value)
    wire = dict(
        profile=transition.PROFILE,
        kubelet=dict(fd=case.held.fd, identity=asdict(case.held.original)),
        startup_file=startup_file,
    )
    private = tmp_path / "transition.json"
    private.write_text(json.dumps(wire))
    private.chmod(0o600)
    monkeypatch.setattr(
        sys,
        "argv",
        [
            "transition",
            "activate-checked",
            "--directory",
            str(case.directory),
            "--inputs",
            str(private),
        ],
    )
    with pytest.raises(SystemExit) as result:
        transition.main()
    assert result.value.code == 0 and exited(case.held.fd)
    assert json.loads(capfd.readouterr().out)["direction"] == "activate"


def test_readonly_check_does_not_accept_activation_arguments(activation, capfd):
    case = activation
    assert (
        command.run(
            "--check-kubelet",
            case.write(case.value),
            route_directory=case.directory,
            kubelet_fd=case.held.fd,
            kubelet_identity=copy.deepcopy(case.value["kubelet"]["identity"]),
        )
        == 1
    )
    assert not case.events and not (case.host / route.LEAF).exists()
    case.held.inspect()
    assert capfd.readouterr().out == ""


@pytest.mark.parametrize("really_exits", [True, False])
def test_original_pidfd_exit_racing_live_identity_is_observed_only_if_real(
    activation, monkeypatch, capfd, really_exits
):
    case = activation
    with monkeypatch.context() as patch:
        patch.setattr(transition.signal, "pidfd_send_signal", lambda *a: None)
        assert run(case) == 0  # TEST preserve live child after durable intent.
    capfd.readouterr()
    case.held.inspect()

    def racing_identity(self, *args, **kwargs):
        if really_exits:
            signal.pidfd_send_signal(case.held.fd, signal.SIGTERM, None, 0)
            assert exited(case.held.fd)
        raise ValueError("TEST live identity unavailable")

    with monkeypatch.context() as patch:
        patch.setattr(KernelProcessHandle, "__init__", racing_identity)
        if really_exits:
            report = transition.observe(case.directory, "activate", case.held.fd)
            assert report["original_process_exited"] and not report["automatic_signal_retry"]
            assert not report["runtime_or_GPU_or_accounting_authority"]
        else:
            with pytest.raises(ValueError, match="TEST live identity unavailable"):
                transition.observe(case.directory, "activate", case.held.fd)
    assert (case.directory / "activate-signal-exited.json").exists() == really_exits


def test_sixteen_checked_callers_share_one_original_signal_intent(activation, monkeypatch, capfd):
    case = activation
    path = case.write(case.value)
    sends = []
    monkeypatch.setattr(transition.signal, "pidfd_send_signal", lambda *a: sends.append(a))

    def invoke(_):
        return command.run(
            command.ACTIVATE_CHECKED,
            path,
            route_directory=case.directory,
            kubelet_fd=case.held.fd,
            kubelet_identity=asdict(case.held.original),
        )

    with ThreadPoolExecutor(max_workers=8) as pool:
        assert list(pool.map(invoke, range(16))) == [0] * 16
    assert len(sends) == 1 and not capfd.readouterr().err
    case.held.inspect()
    assert route.snapshot(case.host) == case.before
    assert not os.path.lexists(case.value["listener"]["path"]) and not case.calls


@pytest.mark.parametrize("change", ["leaf", "primary-flags"])
def test_successful_preflight_is_not_a_lease_before_activation(
    activation, monkeypatch, capfd, change
):
    case = activation
    original = command.check_first_inputs
    calls = []

    def check_then_intervene(*args, **kwargs):
        original(*args, **kwargs)
        calls.append("check")
        if len(calls) == 1:
            if change == "leaf":
                Path(case.value["listener"]["path"]).write_bytes(b"TEST intervening inode")
            else:
                case.primary[0].setblocking(True)  # TEST caller owns its borrowed FD.

    monkeypatch.setattr(command, "check_first_inputs", check_then_intervene)
    try:
        assert run(case) == 1
        case.held.inspect()
        assert not (case.host / route.LEAF).exists()
        assert not (case.directory / "activate-signal-intent.json").exists()
        assert capfd.readouterr().err == "RuntimeOriginalKubeletStartupRejected\n"
    finally:
        case.primary[0].setblocking(False)
