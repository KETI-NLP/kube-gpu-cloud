"""Official closed declaration/before-Create ordering; kernel actor TEST only."""

# ruff: noqa: F811

from types import SimpleNamespace

import pytest
import test_runtime_target_driver_startup as fixture
from gpu_platform_agent import runtime_gpu_host_execution as execution
from gpu_platform_agent import runtime_gsp_origin as origin
from gpu_platform_agent import runtime_rm_history_capture as history
from gpu_platform_agent import runtime_target_driver as driver
from gpu_platform_evidence import canonical
from gpu_platform_evidence.runtime_target_driver import PROFILE, V6
from test_runtime_gpu_host_execution import declaration  # noqa: F401

elf = fixture.elf
target = fixture.target
native_setup = fixture.native_setup
native_os = fixture.native_os
head = fixture.head
handler_setup = fixture.handler_setup
gpu_setup = fixture.gpu_setup
image_native = fixture.image_native
inputs = fixture.inputs
prepared = fixture.prepared
setup = fixture.setup
native = fixture.native


@pytest.mark.parametrize("value", [history.JOINT_PROFILE, None, True, False, {}, [], "unknown", ""])
def test_history_is_explicit_closed_option_not_default_or_provider(declaration, value):
    declaration.update(
        target_driver_observation=V6,
        gsp_origin_observation=origin.PROFILE,
        rm_history_observation=value,
    )
    if value == history.JOINT_PROFILE:
        assert execution.inputs(declaration)["rm_history_observation"] == value
    else:
        with pytest.raises(ValueError):
            execution.inputs(declaration)


def test_history_requires_same_original_GSP_actor_not_independent_reconstructed_capture(
    declaration,
):
    declaration.update(target_driver_observation=V6, rm_history_observation=history.JOINT_PROFILE)
    with pytest.raises(ValueError):
        execution.inputs(declaration)


@pytest.mark.parametrize("profile", [PROFILE, V6])
def test_member_pending_independent_and_bound_declarations_keep_same_option(
    declaration, monkeypatch, profile
):
    from gpu_platform_agent import runtime_member_resolution as resolution
    from runtime_member_fixture import member_fixture
    from test_runtime_member_resolution_startup import pending, reader

    declaration.update(
        target_driver_observation=profile,
        gsp_origin_observation=origin.PROFILE,
        rm_history_observation=history.JOINT_PROFILE,
    )
    value, member = pending(declaration)
    assert resolution.declaration(value)["rm_history_observation"] == history.JOINT_PROFILE
    independent = {k: v for k, v in value.items() if k != "member_selector"}
    independent["rpc"] = {k: v for k, v in independent["rpc"].items() if k != "pod_name"}
    assert (
        resolution.independent_declaration(independent)["rm_history_observation"]
        == history.JOINT_PROFILE
    )
    remote, _ = reader(member)
    monkeypatch.setattr(resolution, "KubernetesHTTPS", lambda _: member_fixture(member)[0].upstream)
    result = resolution.bind_execution(value, remote, current=lambda: None)
    assert execution.inputs(result)["rm_history_observation"] == history.JOINT_PROFILE


@pytest.mark.parametrize("enabled", [False, True])
@pytest.mark.parametrize("fault", [None, "start", "closed", "slot-loss"])
def test_official_startup_reuses_original_actor_starts_only_opt_in_before_native_Create(
    native, monkeypatch, enabled, fault
):
    n, s, events = native, native.s, []
    frame = object.__new__(execution.OriginalGPUHostExecution)
    frame.runtime = n.runtime
    frame.value = dict(target_driver_observation=PROFILE, gsp_origin_observation=origin.PROFILE)
    if enabled:
        frame.value["rm_history_observation"] = history.JOINT_PROFILE
    frame.raw, frame._local = canonical(frame.value), lambda: None
    n.runtime.execution = n.runtime.execution_pin = frame

    class Capture:
        def __init__(self, node, *, threaded):
            assert threaded
            self.issuer = node.handler.authority.gpu_allocation_issuer
            self.authority = node.handler.authority
            assert self.authority.journal.state().get("gpu_allocation_open") is None
            self.profile, self.threaded, self.closed, self.failed = PROFILE, True, False, False
            self.gsp_origin = self.gsp_origin_pin = None
            self.gsp_relay = self.gsp_relay_pin = None
            self.rm_history = self.rm_history_pin = None
            node.handler.authority.gpu_allocation_issuer.driver_lifecycle = self
            s.owner.gpu_driver_captures[node.target_sha256] = self

        def _current(self):
            assert not self.closed and not self.failed

        _ready = _current

        def retain(self):
            events.append("old-retain")

    class Origin:
        def __init__(self, capture):
            self.recorder = SimpleNamespace(capture=capture, _entry=lambda _: {})
            self.started = self.closed = False

        def start(self, *, expected_head):
            assert self.recorder.capture.authority.journal.state()["gpu_allocation_open"]
            self.started = True
            events.append("original-origin-before-Create")

        def _current(self):
            assert not self.closed

    class History(Origin):
        MODE = history.PROFILES[history.JOINT_PROFILE]

        def __init__(self, capture, *, profile):
            assert profile == history.JOINT_PROFILE
            super().__init__(capture)

        def start(self, *, expected_head):
            state = self.recorder.capture.authority.journal.state()
            assert state["head"] == expected_head and state["gpu_allocation_open"]
            assert "create" not in state["operations"] and "start" not in state["operations"]
            assert self.recorder.capture.gsp_origin.started
            events.append("history-before-Create")
            self.started = True
            if fault == "start":
                self.closed = True
                raise OSError("TEST ambiguous install")

        def retain(self, **kwargs):
            pytest.fail("not an eager sample before the workload")

    monkeypatch.setattr(driver, "OriginalTargetDriverLifecycle", Capture)
    monkeypatch.setattr(origin, "OriginalGSPOriginCapture", Origin)
    monkeypatch.setattr(history, "OriginalRMHistoryCapture", History)
    if enabled and fault == "start":
        with pytest.raises(OSError):
            fixture.fixture.invoke(n)
        return
    fixture.fixture.invoke(n)
    capture = s.node.handler.authority.gpu_allocation_issuer.driver_lifecycle
    assert events == (
        ["original-origin-before-Create"]
        + (["history-before-Create"] if enabled else [])
        + ["old-retain"]
    )
    if not enabled:
        assert capture.rm_history is None
    elif fault == "closed":
        capture.rm_history.closed = True
    elif fault == "slot-loss":
        capture.rm_history = None
    before = list(events)
    if enabled and fault in {"closed", "slot-loss"}:
        with pytest.raises(ValueError):
            fixture.fixture.invoke(n)
        assert events == before
    else:
        fixture.fixture.invoke(n)
        assert events == before + ["old-retain"]
