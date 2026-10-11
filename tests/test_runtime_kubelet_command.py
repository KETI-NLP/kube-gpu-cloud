"""Private CLI custody/kernel preflight real; host/lifecycle ports explicit TEST."""

import hashlib
import json
import os
from dataclasses import asdict
from pathlib import Path
from types import SimpleNamespace

import pytest
from gpu_platform_agent import runtime_gpu_host_runtime as runtime_module
from gpu_platform_agent import runtime_kubelet_command as module
from test_runtime_gpu_host_execution_startup import startup
from test_runtime_kubelet_frontend import (
    bridge_binary as bridge_binary,
)
from test_runtime_kubelet_frontend import (
    coordinator as coordinator,
)
from test_runtime_kubelet_frontend import (
    declaration as declaration,
)
from test_runtime_kubelet_frontend import (
    prepared as prepared,
)
from test_runtime_kubelet_frontend import (
    target as target,
)


@pytest.fixture
def envelope(prepared, declaration, tmp_path, monkeypatch):
    # Existing local root/native lifecycle positives are TEST. The first-stage
    # capability timing tests restore the REAL product validator explicitly.
    # Real invoking-thread kernel coverage is in the launch-envelope suite.
    monkeypatch.setattr(module, "_validate_launch_envelope", lambda _: None)
    values = prepared["values"]
    info = os.fstat(values["listener"].fileno())
    value = dict(
        profile=module.PROFILE,
        startup=startup(tmp_path, declaration),
        actor=asdict(values["creator"].original),
        kubelet=dict(fd=values["kubelet"].fd, identity=asdict(values["kubelet"].original)),
        listener=dict(
            fd=values["listener"].fileno(),
            descriptor_pin=dict(device=info.st_dev, inode=info.st_ino, mode=info.st_mode),
            path=values["path"],
            parent_pin=asdict(values["parent_pin"]),
            socket_pin=asdict(values["socket_pin"]),
        ),
        frontend={k: values[k] for k in ("binary", "binary_sha256", "timeout")},
    )
    # Independent TEST daemon config, not a positive native/backend provider.
    # Private config bytes and custody are real; root/startup ports stay TEST.
    prefix = str(tmp_path / "runtime")
    Path(prefix).mkdir(mode=0o700)
    daemon, execution = value["startup"]["daemon"], value["startup"]["execution"]
    daemon.update(prefix=prefix, binary=prefix + "/bin/containerd", config=prefix + "/runtime.toml")
    execution["rpc"]["path"] = prefix + "/state/containerd.sock"
    execution["network"]["directory"] = prefix + "/state/netns"
    handler = execution["binding"]["runtime_class"]["handler"]
    body = (
        '[plugins."io.containerd.cri.v1.runtime".containerd]\ndefault_runtime_name="gpu-platform"\n'
    )
    for name in ("gpu-platform", "runc", handler):
        table = 'plugins."io.containerd.cri.v1.runtime".containerd.runtimes.' + name
        body += f'''[{table}]
runtime_type="io.containerd.gpu-platform.v1"
runtime_path="{prefix}/bin/containerd-shim-gpu-platform-v1"
sandboxer="podsandbox"
snapshotter="native"
[{table}.options]
BinaryName="{prefix}/python/bin/gpu-platform-runtime-cri"
Root="{prefix}/native"
SystemdCgroup=false
NoNewKeyring=true
NoPivotRoot=true
IoUid=0
IoGid=0
'''
    config = Path(daemon["config"])
    config.write_text(body)
    config.chmod(0o600)
    daemon["config_sha256"] = hashlib.sha256(config.read_bytes()).hexdigest()
    path = tmp_path / "kubelet.json"

    def write(value):
        path.write_text(json.dumps(value))
        path.chmod(0o600)
        return str(path)

    return value, write


def test_inspect_is_metadata_only_not_descriptor_host_or_permission_acceptance(
    envelope, monkeypatch, capsys
):
    value, write = envelope
    value["kubelet"]["fd"] = 900000  # Closed descriptor is not opened by inspect.
    monkeypatch.setattr(module, "_configured", lambda *_a, **_kw: pytest.fail("S1"))
    monkeypatch.setattr(module, "KernelProcessHandle", lambda *_a, **_kw: pytest.fail("pidfd"))
    monkeypatch.setattr(module, "enter", lambda *_a, **_kw: pytest.fail("host entry"))
    assert runtime_module.main(["--inspect-kubelet", write(value)]) == 0
    result = json.loads(capsys.readouterr().out)
    assert result["inherited_descriptors_validated"] is False
    assert result["execution_authority_verified"] is False
    assert result["physical_release_verified"] is False
    assert result["settlement_authorized"] is False


@pytest.mark.parametrize(
    "change",
    [
        "profile",
        "extra",
        "startup",
        "execution",
        "fd",
        "identity",
        "pin",
        "path",
        "binary",
        "mode",
        "timeout",
        "actor",
    ],
)
def test_rejected_input_before_writable_S1_and_borrowed_descriptor_survives(
    envelope, prepared, monkeypatch, capfd, change
):
    value, write = envelope
    if change == "profile":
        value["profile"] += "-foreign"
    elif change == "extra":
        value["provider"] = "foreign"
    elif change == "startup":
        value["startup"]["profile"] = runtime_module.STARTUP_PROFILE
    elif change == "execution":
        value["startup"]["execution"] = None
    elif change == "fd":
        value["kubelet"]["fd"] = 900000
    elif change == "identity":
        value["kubelet"]["identity"]["start_ticks"] += 1
    elif change == "pin":
        value["listener"]["descriptor_pin"]["inode"] += 1
    elif change == "path":
        value["listener"]["path"] += ".foreign"
    elif change == "binary":
        value["frontend"]["binary_sha256"] = "0" * 64
    elif change == "mode":
        value["listener"]["parent_pin"]["mode"] = True
    elif change == "actor":
        value["actor"]["start_ticks"] += 1
    else:
        value["frontend"]["timeout"] = 31
    monkeypatch.setattr(module, "_configured", lambda *_a, **_kw: pytest.fail("writable S1"))
    assert module.run("--serve-kubelet", write(value)) == 1
    assert capfd.readouterr().err == "RuntimeOriginalKubeletStartupRejected\n"
    values = prepared["values"]
    assert values["creator"].inspect() == values["creator"].original
    assert values["kubelet"].inspect() == values["kubelet"].original
    os.fstat(values["listener"].fileno())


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
def test_official_supervision_prepares_never_eagerly_executes_and_drains_originals(
    envelope, prepared, monkeypatch, capfd, failure
):
    value, write = envelope
    events = []
    monkeypatch.setattr(module, "_uncertain_originals", [])

    def TEST_retention(retained):
        assert retained is module._uncertain_originals[-1]
        raise ValueError("TEST disposable ports only; real process retention tested separately")

    monkeypatch.setattr(module, "_retain_uncertain_originals", TEST_retention)

    def step(name):
        events.append(name)
        if failure == name:
            raise ValueError("TEST private diagnostic must not print")

    def closeable(name):
        return SimpleNamespace(close=lambda: step(name + ".close"))

    def configured(_value, *, readonly):
        assert readonly is False
        step("configured")
        return closeable("journal"), closeable("manager"), closeable("host"), {}

    class Runtime:
        def __init__(self, host, **options):
            self.execution = self.process = None
            self.owner = SimpleNamespace(creator=prepared["values"]["creator"])

        def start(self, **options):
            self.process = SimpleNamespace(child=object())
            step("runtime.start")

        def stop(self):
            step("runtime.stop")

        def close(self):
            step("runtime.close")

    class Execution:
        def __init__(self, runtime, declaration):
            runtime.execution = self
            step("constructor")

        def prepare(self):
            step("prepare")

        def start(self):
            pytest.fail("No eager native Run/Create/Start on behalf of kubelet")

        def close(self):
            step("execution.close")

    class Frontend:
        def __init__(self, execution, **values):
            assert values["kubelet"].inspect() == prepared["values"]["kubelet"].original
            assert values["listener"].fileno() != prepared["values"]["listener"].fileno()
            self.child = None
            step("frontend.construct")

        def start(self):
            self.child = object()
            step("frontend.start")
            return SimpleNamespace(handle_once=lambda: step("handle_once"))

        def current(self):
            step("frontend.current")

        def stop(self):
            step("frontend.stop")

        def close(self):
            step("frontend.close")

    class Stop:
        def wait(self, seconds):
            return True

        def set(self):
            pass

        def is_set(self):
            return False

    class Thread:
        def __init__(self, **options):
            pass  # TEST orchestration only; real frontend dispatch has separate integration tests.

        def start(self):
            step("thread.start")

        def join(self, *, timeout):
            step("thread.join")

        def is_alive(self):
            return False

    for name, port in (
        ("_configured", configured),
        ("OriginalGPUHostRuntime", Runtime),
        ("OriginalGPUHostExecution", Execution),
        ("OriginalKubeletFrontend", Frontend),
    ):
        monkeypatch.setattr(module, name, port)
    monkeypatch.setattr(module.threading, "Event", Stop)
    monkeypatch.setattr(module.threading, "Thread", Thread)
    assert module.run("--serve-kubelet", write(value)) == (0 if failure is None else 1)
    output = capfd.readouterr()
    assert "private diagnostic" not in output.err + output.out
    if failure is None:
        result = json.loads(output.out)
        assert result["profile"] == value["profile"]
        assert not result["execution_authority_verified"] and not result["settlement_authorized"]
        assert events.index("prepare") < events.index("frontend.start")
        assert (
            events.index("frontend.stop")
            < events.index("frontend.close")
            < events.index("thread.join")
            < events.index("execution.close")
            < events.index("runtime.stop")
        )
    if failure != "frontend.stop":
        assert "execution.close" in events
    else:
        assert "execution.close" not in events  # Do not dispose uncertain live original child.
    assert events.count("runtime.start") <= 1 and events.count("frontend.start") <= 1
    if failure == "frontend.stop":
        assert len(module._uncertain_originals) == 1
        assert not any(name in events for name in ("host.close", "manager.close", "journal.close"))
        module._uncertain_originals[0][
            -1
        ].close()  # Only explicit TEST ports/disposable descriptors.
    else:
        assert not module._uncertain_originals
        assert events[-3:] == ["host.close", "manager.close", "journal.close"]


def test_inputs_detached_and_no_callback_extension(envelope):
    value, _write = envelope
    original = json.loads(json.dumps(value))
    result, *_ = module.inputs(value)
    value["frontend"]["timeout"] += 1
    assert result == original
