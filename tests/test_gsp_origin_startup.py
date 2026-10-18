"""Closed official declaration and before-Create ordering; kernel actor TEST."""

from types import SimpleNamespace

import pytest
import test_runtime_target_driver_startup as fixture
from gpu_platform_agent import runtime_gpu_host_execution as execution
from gpu_platform_agent import runtime_gsp_origin as origin
from gpu_platform_agent import runtime_target_driver as driver
from gpu_platform_evidence import canonical
from gpu_platform_evidence.runtime_target_driver import PROFILE, V6
from test_runtime_gpu_host_execution import declaration as declaration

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


@pytest.mark.parametrize("value", [origin.PROFILE, None, True, False, {}, [], "unknown", ""])
def test_gsp_origin_is_one_closed_startup_option_not_a_provider_or_false_flag(declaration, value):
    declaration.update(target_driver_observation=V6, gsp_origin_observation=value)
    if value == origin.PROFILE:
        assert execution.inputs(declaration)["gsp_origin_observation"] == value
    else:
        with pytest.raises(ValueError):
            execution.inputs(declaration)


def test_gsp_cannot_start_without_original_actor_observation_declaration(declaration):
    declaration["gsp_origin_observation"] = origin.PROFILE
    with pytest.raises(ValueError):
        execution.inputs(declaration)


@pytest.mark.parametrize("profile", [PROFILE, V6])
def test_pending_independent_and_bound_resolutions_preserve_same_explicit_option(
    declaration, monkeypatch, profile
):
    from gpu_platform_agent import runtime_member_resolution as resolution
    from runtime_member_fixture import member_fixture
    from test_runtime_member_resolution_startup import pending, reader

    declaration.update(target_driver_observation=profile, gsp_origin_observation=origin.PROFILE)
    value, member = pending(declaration)
    assert resolution.declaration(value)["gsp_origin_observation"] == origin.PROFILE
    independent = {k: v for k, v in value.items() if k != "member_selector"}
    independent["rpc"] = {k: v for k, v in independent["rpc"].items() if k != "pod_name"}
    assert (
        resolution.independent_declaration(independent)["gsp_origin_observation"] == origin.PROFILE
    )
    remote, _ = reader(member)
    monkeypatch.setattr(resolution, "KubernetesHTTPS", lambda _: member_fixture(member)[0].upstream)
    result = resolution.bind_execution(value, remote, current=lambda: None)
    assert result["gsp_origin_observation"] == origin.PROFILE
    assert execution.inputs(result) == result


@pytest.mark.parametrize("fault", [None, "start", "closed", "slot-loss"])
@pytest.mark.parametrize("observer", [False, True])
def test_official_installer_retains_same_diagnostic_after_Open_before_Create_no_eager_sample(
    native, monkeypatch, fault, observer
):
    n, s, events = native, native.s, []
    frame = object.__new__(execution.OriginalGPUHostExecution)
    frame.runtime = n.runtime
    frame.value = dict(target_driver_observation=PROFILE, gsp_origin_observation=origin.PROFILE)
    if observer:
        from test_gsp_official_observer import descriptor

        frame.value["gsp_observer"] = descriptor()
    frame.raw = canonical(frame.value)
    frame._local = lambda: None
    n.runtime.execution = n.runtime.execution_pin = frame

    class Capture:
        def __init__(self, node, *, threaded):
            self.issuer = node.handler.authority.gpu_allocation_issuer
            self.authority = node.handler.authority
            assert self.authority.journal.state().get("gpu_allocation_open") is None
            assert threaded
            self.profile, self.threaded, self.closed, self.failed = PROFILE, True, False, False
            self.gsp_origin = self.gsp_origin_pin = None
            self.gsp_relay = self.gsp_relay_pin = None
            self.issuer.driver_lifecycle = self
            s.owner.gpu_driver_captures[node.target_sha256] = self
            events.append("capture-before-grant")

        def _current(self):
            assert not self.closed and not self.failed

        _ready = _current

        def retain(self):
            events.append("old-retain")

    class Diagnostic:
        def __init__(self, capture):
            self.recorder = SimpleNamespace(capture=capture, _entry=lambda _: {})
            self.started = self.closed = False

        def start(self, *, expected_head):
            state = self.recorder.capture.authority.journal.state()
            assert state["head"] == expected_head and state["gpu_allocation_open"]
            assert "create" not in state["operations"] and "start" not in state["operations"]
            if observer:
                assert self.recorder.capture.gsp_relay.bound is not None
            self.started = True
            events.append("gsp-after-Open-before-native")
            if fault == "start":
                self.closed = True
                raise OSError("TEST uncertain GSP install")

        def _current(self):
            assert not self.closed

        def retain(self, **_):
            pytest.fail("not an eager empty sample or polling loop")

    monkeypatch.setattr(driver, "OriginalTargetDriverLifecycle", Capture)
    monkeypatch.setattr(origin, "OriginalGSPOriginCapture", Diagnostic)
    if observer:
        from gpu_platform_agent import runtime_gsp_observer as relay_module

        class Relay:
            def __init__(self, recorder, value, bootstrap_sha256):
                assert bootstrap_sha256 == s.receipt
                self.recorder, self.value, self.bound = recorder, value, None

            def bind(self, *, expected_head):
                state = self.recorder.capture.authority.journal.state()
                assert state["head"] == expected_head and state["gpu_allocation_open"]
                assert "create" not in state["operations"]
                self.bound = b"TEST wiring, not a native/source authority proof"
                events.append("relay-before-attach")

            def _owned(self):
                assert self.bound is not None

            def copy(self):
                self._owned()
                return {"physical_authority": False}  # TEST wiring only.

        monkeypatch.setattr(relay_module, "OriginalGSPObserverRelay", Relay)
    if fault == "start":
        with pytest.raises(OSError):
            fixture.fixture.invoke(n)
    else:
        fixture.fixture.invoke(n)
    issuer = s.node.handler.authority.gpu_allocation_issuer
    capture, diagnostic = issuer.driver_lifecycle, issuer.driver_lifecycle.gsp_origin
    assert events[: 3 if observer else 2] == ["capture-before-grant"] + (
        ["relay-before-attach"] if observer else []
    ) + ["gsp-after-Open-before-native"]
    if fault == "closed":
        diagnostic.closed = True
    if fault == "slot-loss":
        capture.gsp_origin = None
    before = list(events)
    if fault is None:
        fixture.fixture.invoke(n)
        assert events == before + ["old-retain"]
        assert capture.gsp_origin is diagnostic
    else:
        with pytest.raises(ValueError):
            fixture.fixture.invoke(n)
        assert events == before
    assert s.owner.gpu_claims
    assert issuer.authority.journal.state()["gpu_allocation_open"]
    assert "create" not in issuer.authority.journal.state()["operations"]
