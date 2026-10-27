"""Explicit execution CLI/declaration; lifecycle ports are TEST, not host proof."""

import json
from types import SimpleNamespace

import pytest
from gpu_platform_agent import nri_s1_install_journal as journal_module
from gpu_platform_agent import nri_s1_pilot_admission as admission
from gpu_platform_agent import runtime_gpu_host_execution as execution
from gpu_platform_agent import runtime_gpu_host_runtime as runtime
from test_runtime_gpu_host_execution import declaration as declaration
from test_runtime_gpu_host_execution import target as target
from test_runtime_gpu_host_startup import declaration as legacy


def startup(tmp_path, declaration):
    value = legacy(tmp_path)
    value["daemon"]["execution_profile"] = "rootful-cni-v1"
    value["profile"] = runtime.EXECUTION_STARTUP_PROFILE
    value["execution"] = declaration
    value["link_pin"] = dict(
        directory="/TEST/installed/pins",
        directory_pin=dict(device=1, inode=2, owner=0, mode=0o40700),
    )
    return value


def test_closed_v3_detached_original_execution_and_link_pin(tmp_path, declaration):
    value = startup(tmp_path, declaration)
    result, options = runtime._startup_inputs(value)
    assert result["profile"] == runtime.EXECUTION_STARTUP_PROFILE
    assert options["link_pin_directory_pin"].inode == 2
    value["execution"]["rpc"]["timeout"] += 1
    assert result["execution"]["rpc"]["timeout"] == 5


@pytest.mark.parametrize(
    "change", ["missing", "callback", "metadata", "path", "network", "pin", "v2", "foreign"]
)
def test_bad_v3_before_writable_S1_or_host_io(tmp_path, declaration, monkeypatch, change):
    value = startup(tmp_path, declaration)
    if change == "missing":
        del value["execution"]
    elif change == "callback":
        value["execution"]["factory"] = "module.provider"
    elif change == "metadata":
        value["daemon"]["execution_profile"] = "metadata-only-v1"
    elif change == "path":
        value["execution"]["rpc"]["path"] = "/TEST/foreign.sock"
    elif change == "network":
        value["execution"]["network"]["directory"] = "/TEST/foreign-netns"
    elif change == "pin":
        del value["link_pin"]
    elif change == "v2":
        value["profile"] = runtime.STARTUP_PROFILE
    else:
        value["execution"]["kubernetes"]["namespace"] = "other"
    monkeypatch.setattr(journal_module, "S1InstallJournal", lambda **_: pytest.fail("journal"))
    with pytest.raises((ValueError, TypeError)):
        runtime._configured(value, readonly=False)


@pytest.mark.parametrize(
    "flag,v3",
    [
        ("--serve", True),
        ("--serve-execution", False),
        ("--inspect", True),
        ("--inspect-execution", False),
    ],
)
def test_legacy_and_execution_commands_not_silently_interchanged(
    tmp_path, declaration, monkeypatch, flag, v3
):
    value = startup(tmp_path, declaration) if v3 else legacy(tmp_path)
    monkeypatch.setattr(admission, "_private_json", lambda *_: value)
    monkeypatch.setattr(runtime, "_configured", lambda *_a, **_kw: pytest.fail("host IO"))
    assert runtime.main([flag, "/TEST/private.json"]) == 1


def test_inspect_execution_keeps_readonly_and_does_not_open_source(
    tmp_path, declaration, monkeypatch, capsys
):
    value = startup(tmp_path, declaration)
    limits, modes = [], []

    def private(_path, maximum, _what):
        limits.append(maximum)
        return value

    monkeypatch.setattr(admission, "_private_json", private)

    def configured(_value, *, readonly):
        modes.append(readonly)
        return (
            SimpleNamespace(host_status=lambda: {"TEST": True}, close=lambda: None),
            None,
            None,
            None,
        )

    monkeypatch.setattr(runtime, "_configured", configured)
    monkeypatch.setattr(execution, "RuntimeAllocationSource", lambda *_: pytest.fail("source IO"))
    assert runtime.main(["--inspect-execution", "/TEST/private.json"]) == 0
    assert json.loads(capsys.readouterr().out) == {"TEST": True}
    assert limits == [1048576] and modes == [True]


@pytest.mark.parametrize("failure", [None, "constructor", "execution.start", "owned-stop"])
def test_original_cli_order_and_partial_failure_drain_without_replay(
    tmp_path, declaration, monkeypatch, capsys, failure
):
    value = startup(tmp_path, declaration)
    events, frames, runtimes = [], [], []
    monkeypatch.setattr(admission, "_private_json", lambda *_: value)

    def closeable(name):
        return SimpleNamespace(close=lambda: events.append(name + ".close"))

    monkeypatch.setattr(
        runtime,
        "_configured",
        lambda *_a, **_kw: (closeable("journal"), closeable("manager"), closeable("host"), {}),
    )

    class Runtime:
        def __init__(self, host, **kwargs):
            events.append("runtime.construct")
            self.execution = self.process = None
            runtimes.append(self)

        def start(self, **kwargs):
            events.append("runtime.start")
            self.process = SimpleNamespace(child=object())

        def current(self):
            events.append("runtime.current")

        def status(self):
            return {"allocation_authority_verified": False}

        def stop(self):
            events.append("runtime.stop")
            if failure == "owned-stop":
                raise ValueError("TEST Unknown retained")

        def close(self):
            events.append("runtime.close")

    class Frame:
        def __init__(self, original, config):
            events.append("execution.construct")
            original.execution = self
            self.closed = False
            self.drained = False
            frames.append(self)
            if failure == "constructor":
                raise ValueError("TEST private credential")

        def start(self):
            events.append("execution.start")
            if failure == "execution.start":
                raise ValueError("TEST uncertain effect")

        def current(self):
            events.append("execution.current")

        def status(self):
            return {"execution_authority_verified": False}

        def drain_observation(self):
            if not self.drained:
                events.append("observation.drain")
                self.drained = True

        def close(self):
            if not self.closed:
                self.drain_observation()
                events.append("execution.close")
            self.closed = True

    monkeypatch.setattr(runtime, "OriginalGPUHostRuntime", Runtime)
    monkeypatch.setattr(execution, "OriginalGPUHostExecution", Frame)

    class Stop:
        def wait(self, _seconds):
            return True

        def set(self):
            pass

    monkeypatch.setattr(runtime.threading, "Event", Stop)
    assert runtime.main(["--serve-execution", "/TEST/private.json"]) == (
        0 if failure is None else 1
    )
    assert len(frames) == len(runtimes) == 1 and frames[0].closed
    assert events.count("observation.drain") == 1
    assert events.index("observation.drain") < events.index("execution.close")
    assert events.index("execution.construct") < events.index("execution.close")
    if failure != "constructor":
        assert (
            events.index("execution.construct")
            < events.index("runtime.start")
            < events.index("execution.start")
        )
        assert events.index("execution.close") < events.index("runtime.stop")
    else:
        assert "runtime.start" not in events and "runtime.stop" not in events
    if failure is None:
        status = json.loads(capsys.readouterr().out)
        assert not status["execution"]["execution_authority_verified"]
    if failure == "owned-stop":
        assert "runtime.close" not in events  # Existing ownership guard remains, no forced cancel.
