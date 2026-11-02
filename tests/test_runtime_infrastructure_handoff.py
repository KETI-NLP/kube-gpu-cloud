"""Original execution ordering with TEST ports, never live GPU/fence authority."""

import base64
from concurrent.futures import ThreadPoolExecutor
from dataclasses import asdict

import pytest
import test_runtime_gpu_host_execution as fixtures
from gpu_platform_agent import runtime_gpu_host_execution as module
from gpu_platform_evidence import canonical
from test_runtime_gpu_infrastructure import declared

coordinator = fixtures.coordinator
target = fixtures.target


@pytest.fixture
def declaration(target):
    value = fixtures.declaration.__wrapped__(target)
    raw = declared()
    raw["scope"] = asdict(module._target(value).scope)
    for member in raw["participants"]:
        member["process"]["boot_id"] = raw["scope"]["boot_id"]
    value.update(profile=module.INFRASTRUCTURE_PROFILE, infrastructure=raw)
    return module.inputs(value)


@pytest.fixture
def handoff(coordinator, monkeypatch):
    frame, runtime, events, objects, port = coordinator
    state = dict(live=True, fault=None)
    member, application_plan = runtime.owner.member, runtime.owner.application_plan

    def sandbox_member(*args):
        events.append("sandbox-member")
        assert frame.infrastructure is runtime.owner.gpu_infrastructure
        return member(*args)

    def gpu_member(*args):
        events.append("gpu-member")
        assert frame.infrastructure is runtime.owner.gpu_infrastructure
        return application_plan(*args)

    runtime.owner.member, runtime.owner.application_plan = sandbox_member, gpu_member

    class Infrastructure(port):
        def __init__(self, owner, raw, **kwargs):
            assert owner is runtime.owner and owner.gpu_infrastructure is None
            assert raw == frame.value["infrastructure"]
            assert kwargs == dict(
                kubernetes=frame.upstream,
                manager=runtime.host.manager,
                node_name=frame.target.binding.nodes[frame.target.rank].name,
            )
            assert "sandbox-member" not in events and "gpu-member" not in events
            super().__init__("infrastructure", owner=owner)
            if state["fault"] == "construct":
                raise ValueError("TEST original infrastructure unavailable")
            owner.gpu_infrastructure = self

        def current(self):
            super().current()
            if not state["live"] or state["fault"] == "current":
                raise ValueError("TEST original participant changed")

        def policy(self, majors, ancestor):
            self.current()
            events.append("infrastructure.policy")
            return (majors, ancestor)  # TEST policy only, no kernel installation.

    monkeypatch.setattr(module, "OriginalGPUInfrastructure", Infrastructure)
    yield frame, runtime, events, objects, state


def test_same_original_infrastructure_precedes_all_member_and_service_preparation(handoff):
    frame, runtime, events, objects, _ = handoff
    frame.start()
    infra = frame.infrastructure
    assert infra is runtime.owner.gpu_infrastructure
    assert objects["infrastructure"] == [infra]
    assert events.index("infrastructure.current") < events.index("sandbox-member")
    for effect in (
        "preparation.construct",
        "network.construct",
        "sandbox.construct",
        "gpu-member",
        "gpu.install",
        "sandbox-rpc.run",
        "create.run",
        "start.run",
    ):
        assert events.index("infrastructure.current") < events.index(effect)
    frame.restart_workers()
    assert frame.infrastructure is infra and objects["infrastructure"] == [infra]
    assert events.count("sandbox-rpc.run") == events.count("create.run") == 1


@pytest.mark.parametrize("fault", ["construct", "current"])
def test_infrastructure_failure_latches_before_any_member_or_native_setup(handoff, fault):
    frame, _, events, objects, state = handoff
    state["fault"] = fault
    with pytest.raises(module.GPUHostExecutionError):
        frame.prepare()
    assert frame.failed and frame.attempted
    assert not any(
        name in events
        for name in (
            "sandbox-member",
            "gpu-member",
            "preparation.construct",
            "network.construct",
            "sandbox.construct",
            "sandbox-rpc.run",
            "create.run",
        )
    )
    retained, before = frame.resources_pin, list(events)
    for method in (frame.prepare, frame.start, frame.restart_workers):
        with pytest.raises(module.GPUHostExecutionError):
            method()
    assert frame.resources_pin == retained and events == before
    assert len(objects["infrastructure"]) == 1


def test_competing_preparations_retain_exactly_one_original_infrastructure(handoff):
    frame, _, _, objects, _ = handoff

    def prepare(_):
        try:
            frame.prepare()
            return True
        except module.GPUHostExecutionError:
            return False

    with ThreadPoolExecutor(max_workers=8) as pool:
        assert sum(pool.map(prepare, range(32))) == 1
    assert not frame.failed and objects["infrastructure"] == [frame.infrastructure]


def test_loss_after_preparation_keeps_same_handles_and_denies_next_rpc(handoff):
    frame, _, events, objects, state = handoff
    frame.prepare()
    original = frame.infrastructure
    before = list(events)
    state["live"] = False
    with pytest.raises(module.GPUHostExecutionError):
        frame.run_sandbox(base64.b64decode(frame.value["rpc"]["sandbox_request_base64"]))
    assert objects["infrastructure"] == [original] and frame.infrastructure is original
    assert not any(event.endswith(".run") for event in events[len(before) :])


@pytest.mark.parametrize("failure_type", [OSError, KeyboardInterrupt])
def test_infrastructure_close_error_does_not_strand_drained_source_metadata(handoff, failure_type):
    frame, runtime, events, _, _ = handoff
    frame.prepare()
    infrastructure = frame.infrastructure
    port = type(frame.source)
    frame.release_sources = port("release-sources")
    frame._retain("release_sources", frame.release_sources)
    frame.driver = port("driver")
    frame._retain("driver", frame.driver)
    failure = failure_type("TEST read-only close failure")

    def fail_close():
        events.append("infrastructure.close-failed")
        infrastructure.closed = True
        raise failure

    infrastructure.close = fail_close
    with pytest.raises(failure_type) as raised:
        frame.close()
    assert raised.value is failure and frame.closed and frame.closed_pin
    assert frame.source.closed and runtime.owner.gpu_infrastructure is infrastructure
    assert frame.release_sources.closed and frame.driver.closed
    assert events.index("infrastructure.close-failed") < events.index("release-sources.close")
    assert events.index("release-sources.close") < events.index("driver.close")
    assert events.index("driver.close") < events.index("source.close")
    before = list(events)
    frame.close()
    assert events == before and events.count("infrastructure.close-failed") == 1
    assert not any("runtime.stop" in event for event in events)


def test_legacy_cannot_drop_a_bound_infrastructure_before_member_preparation(handoff):
    frame, runtime, events, _, _ = handoff
    # Explicit TEST closed input variant; not a production runtime mutation API.
    frame.value["profile"] = module.PROFILE
    del frame.value["infrastructure"]
    frame.raw = canonical(frame.value)
    runtime.owner.gpu_infrastructure = object()
    with pytest.raises(module.GPUHostExecutionError):
        frame.prepare()
    assert "sandbox-member" not in events and "gpu-member" not in events
