"""Official preparation ordering with real signed fixture; GPU/BPF are TEST."""

from types import SimpleNamespace

import pytest
import test_runtime_gpu_host_prepare_native as fixture
from gpu_platform_agent import runtime_gpu_host_execution as execution
from gpu_platform_agent import runtime_target_driver as driver
from gpu_platform_evidence import canonical
from gpu_platform_evidence.runtime_target_driver import PROFILE, V2, V3, V4, V5, V6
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


@pytest.mark.parametrize(
    "value", [PROFILE, V2, V3, V4, V5, V6, None, True, False, {}, "unknown", ""]
)
def test_closed_installer_observation_profile(declaration, value):
    declaration["target_driver_observation"] = value
    if value in (PROFILE, V2, V3, V4, V5, V6):
        result = execution.inputs(declaration)
        assert result["target_driver_observation"] == value
        declaration["target_driver_observation"] = "changed"
        assert result["target_driver_observation"] == value
    else:
        with pytest.raises(ValueError):
            execution.inputs(declaration)


@pytest.mark.parametrize("profile", [PROFILE, V2, V3, V4, V5, V6])
def test_pending_and_bound_official_resolution_preserve_same_observation_declaration(
    declaration, monkeypatch, profile
):
    from gpu_platform_agent import runtime_member_resolution as resolution
    from runtime_member_fixture import member_fixture
    from test_runtime_member_resolution_startup import pending, reader

    declaration["target_driver_observation"] = profile
    value, member = pending(declaration)
    assert resolution.declaration(value)["target_driver_observation"] == profile
    independent = {k: v for k, v in value.items() if k != "member_selector"}
    independent["rpc"] = {k: v for k, v in independent["rpc"].items() if k != "pod_name"}
    assert resolution.independent_declaration(independent)["target_driver_observation"] == profile
    remote, _ = reader(member)
    monkeypatch.setattr(resolution, "KubernetesHTTPS", lambda _: member_fixture(member)[0].upstream)
    bound = resolution.bind_execution(value, remote, current=lambda: None)
    assert bound["target_driver_observation"] == profile
    assert execution.inputs(bound) == bound
    independent["target_driver_observation"] = True
    with pytest.raises(ValueError):
        resolution.independent_declaration(independent)


def test_terminal_metadata_close_does_not_close_capture_during_worker_restart(
    declaration, monkeypatch
):
    from test_runtime_gpu_host_execution import coordinator

    declaration["target_driver_observation"] = PROFILE
    fixture = coordinator.__wrapped__(declaration, monkeypatch)
    frame, runtime, events, *_ = next(fixture)
    try:
        frame.start()
        closes = []
        frame.gpu_lease.owner = runtime.owner
        runtime.owner.gpu_driver_captures = {
            "own": SimpleNamespace(
                issuer=SimpleNamespace(creation_lease=frame.gpu_lease),
                close=lambda: closes.append(tuple(events)),
            ),
            "other": SimpleNamespace(
                issuer=SimpleNamespace(creation_lease=object()),
                close=lambda: pytest.fail("another original capture must remain untouched"),
            ),
        }
        frame.restart_workers()
        assert not closes
        frame.close()
        assert len(closes) == 1 and "gpu.close" in closes[0] and "sandbox.close" in closes[0]
        assert frame.closed and "own" in runtime.owner.gpu_driver_captures
    finally:
        next(fixture, None)


@pytest.mark.parametrize("fault", [None, "start", "after-grant", "dead", "metadata-loss"])
@pytest.mark.parametrize("profile", [PROFILE, V2, V3, V4, V5, V6])
def test_official_prepare_before_grant_retains_one_capture_no_native_or_refund(
    native, monkeypatch, fault, profile
):
    n, s, events = native, native.s, []
    # TEST exact execution declaration port; full immutable input decoding above.
    frame = object.__new__(execution.OriginalGPUHostExecution)
    frame.runtime = n.runtime
    frame.value = {"target_driver_observation": profile}
    frame.raw = canonical(frame.value)
    frame._local = lambda: None
    n.runtime.execution = n.runtime.execution_pin = frame

    class Capture:
        def __init__(self, node, *, threaded, profile=PROFILE):
            assert threaded and node is s.node
            self.issuer = node.handler.authority.gpu_allocation_issuer
            state = node.handler.authority.journal.state()
            assert state["operations"]["deadline-anchor"]["exit_code"] == 0
            assert state["operations"]["deadline-timer"]["exit_code"] == 0
            assert state.get("gpu_allocation_open") is None
            assert not self.issuer.attempted and "device-allow" not in state["operations"]
            assert node.target_sha256 not in s.owner.gpu_driver_captures
            self.issuer.driver_lifecycle = self
            s.owner.gpu_driver_captures[node.target_sha256] = self
            self.threaded, self.failed, self.closed = True, False, False
            self.profile = profile
            events.append("capture-before-grant")
            if fault == "start":
                self.failed = self.closed = True
                raise OSError("TEST setup uncertain")

        def _current(self):
            assert not self.failed and not self.closed

        def _ready(self):
            # TEST capture port only. Real start/ready durability is covered by
            # test_runtime_target_driver_capture with the signed S1 replay.
            self._current()

        def retain(self):
            assert s.node.handler.authority.journal.state()["gpu_allocation_open"]
            events.append("S1-after-open")
            if fault == "after-grant":
                self.failed = self.closed = True
                raise OSError("TEST journal response lost")

    monkeypatch.setattr(driver, "OriginalTargetDriverLifecycle", Capture)
    if fault in {"start", "after-grant"}:
        with pytest.raises((ValueError, OSError)):
            fixture.invoke(n)
    else:
        fixture.invoke(n)
    issuer = s.node.handler.authority.gpu_allocation_issuer
    capture = issuer.driver_lifecycle
    if fault == "dead":
        capture.failed = capture.closed = True
    elif fault == "metadata-loss":
        issuer.driver_lifecycle = None
    before = list(events)
    if fault is None:
        fixture.invoke(n)
        assert issuer.driver_lifecycle is capture and events == before + ["S1-after-open"]
    else:
        with pytest.raises((ValueError, OSError, AssertionError)):
            fixture.invoke(n)
        assert events == before
    state = s.node.handler.authority.journal.state()
    assert "create" not in state["operations"]
    assert bool(state.get("gpu_allocation_open")) == (fault != "start")
    assert bool(s.owner.gpu_claims) == (fault != "start")
    assert s.owner.gpu_driver_captures[s.node.target_sha256] is capture


@pytest.mark.parametrize("fault", [None, "directory", "inode", "missing", "slot-loss"])
@pytest.mark.parametrize("profile", [V2, V6])
def test_configured_original_root_pin_destination_supplied_not_RPC_selected(
    native, monkeypatch, fault, profile
):
    from gpu_platform_agent.runtime_gpu_host_runtime import OriginalGPUHostRuntime

    # Complete existing TEST setup once, then isolate startup provider selection.
    # This does NOT claim actual bpffs/S1; the signed S1 integration has separate tests.
    fixture.invoke(native)
    node = native.s.node
    issuer = node.handler.authority.gpu_allocation_issuer
    runtime = object.__new__(OriginalGPUHostRuntime)
    runtime._local = lambda: None
    runtime.link_pin_directory = "/TEST-existing-private-bpffs"
    runtime.link_pin_directory_pin = object()
    root = SimpleNamespace(
        directory=runtime.link_pin_directory, directory_pin=runtime.link_pin_directory_pin
    )
    runtime.boundary = SimpleNamespace(link_pin_port=root)
    frame = object.__new__(execution.OriginalGPUHostExecution)
    frame.runtime, frame.value = runtime, {"target_driver_observation": profile}
    frame._local = lambda: None
    runtime.execution = frame
    seen = []
    expected_profile = profile

    class Capture:
        def __init__(self, supplied, *, threaded, profile, trace_pin_port):
            assert supplied is node and threaded and profile == expected_profile
            assert trace_pin_port is root
            self.issuer, self.profile = issuer, profile
            self.trace_pin_port = root
            self.threaded, self.closed, self.failed = True, False, False
            issuer.driver_lifecycle = self
            seen.append(self)

        def _current(self):
            pass

    monkeypatch.setattr(driver, "OriginalTargetDriverLifecycle", Capture)
    issuer.driver_lifecycle = None  # TEST before constructing this isolated selector.
    if fault == "directory":
        root.directory += "-changed"
    elif fault == "inode":
        root.directory_pin = object()
    elif fault == "missing":
        runtime.boundary.link_pin_port = None
    if fault in {"directory", "inode", "missing"}:
        with pytest.raises(ValueError):
            runtime._prepare_driver_lifecycle(node, issuer)
        assert not seen
    else:
        capture = runtime._prepare_driver_lifecycle(node, issuer)
        if fault == "slot-loss":
            capture.trace_pin_port = object()
            with pytest.raises(ValueError):
                runtime._prepare_driver_lifecycle(node, issuer)
        else:
            assert runtime._prepare_driver_lifecycle(node, issuer) is capture
        assert len(seen) == 1
