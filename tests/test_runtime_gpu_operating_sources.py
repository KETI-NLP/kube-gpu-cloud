"""Official operating declaration/source wiring; GPU/root execution ports TEST."""

from copy import deepcopy
from pathlib import Path

import pytest
import test_runtime_gpu_operating_policy as fixtures
from gpu_platform_agent import runtime_bootstrap as bootstrap
from gpu_platform_agent import runtime_gpu_host_execution as execution
from gpu_platform_agent import runtime_gpu_operating_sources as module
from gpu_platform_agent.runtime_gpu_driver import OriginalGPUDriverInventory
from gpu_platform_agent.runtime_gpu_operational_fact import OriginalGPUOperationalReleaseFactIssuer
from gpu_platform_evidence import canonical
from test_runtime_gpu_host_execution import declaration as declaration
from test_runtime_gpu_release_sources import v3

target = fixtures.target
elf = fixtures.elf
native_setup = fixtures.native_setup
native_os = fixtures.native_os
head = fixtures.head
handler_setup = fixtures.handler_setup
gpu_setup = fixtures.gpu_setup
image_native = fixtures.image_native
inputs = fixtures.inputs
prepared = fixtures.prepared
setup = fixtures.setup
selected_source = fixtures.selected_source


def v4(value):
    value = v3(value)
    value["profile"] = execution.OPERATING_PROFILE
    source = value.pop("release_sources")["physical_release"]
    value.pop("driver")
    value["operating_release"] = dict(profile=module.PROFILE, **source)
    return value


def test_official_v4_declares_operating_source_not_ALL_driver(declaration, monkeypatch):
    monkeypatch.setattr(
        OriginalGPUDriverInventory, "inventory", lambda *_: pytest.fail("no ALL inventory")
    )
    value = v4(declaration)
    assert canonical(execution.inputs(value)) == canonical(value)
    assert "driver" not in value and "release_sources" not in value
    assert execution.inputs(v3(declaration))["profile"] == execution.RELEASE_PROFILE


@pytest.mark.parametrize(
    "fault",
    [
        "driver",
        "old-sources",
        "capture",
        "gsp",
        "source-profile",
        "session",
        "relative-key",
        "scope",
        "fallback",
    ],
)
def test_closed_operating_startup_no_implicit_physical_fallback(declaration, fault):
    value = v4(declaration)
    if fault == "driver":
        value["driver"] = {}
    elif fault == "old-sources":
        value["release_sources"] = {}
    elif fault == "capture":
        value["target_driver_observation"] = (
            "runtime-original-rm-client-storage-context-candidate-1024/v1"
        )
    elif fault == "gsp":
        value["gsp_observer"] = {}
    elif fault == "source-profile":
        value["operating_release"]["profile"] = "runtime-gpu-original-release-sources/v1"
    elif fault == "session":
        value["operating_release"]["session_id"] = "invalid"
    elif fault == "relative-key":
        value["operating_release"]["source"]["key_file"] = "relative"
    elif fault == "scope":
        value["infrastructure"]["scope"]["node_uid"] = "ffffffff-ffff-4fff-8fff-ffffffffffff"
    else:
        value["profile"] = execution.RELEASE_PROFILE
    with pytest.raises(execution.GPUHostExecutionError):
        execution.inputs(value)


def registry_inputs(selected_source):
    source, session, _, _, declared, _ = selected_source
    source.close()
    Path(declared["transport"]["token_file"]).write_bytes(b"TEST-operating-original-source-token")
    return dict(profile=module.PROFILE, session_id=session, source=deepcopy(declared))


def test_original_registry_selects_before_grant_binds_once_without_inventory(
    setup, selected_source, monkeypatch
):
    _, node, issuer, owner, _, calls, *_ = setup
    issuer.reader.remote.token = "TEST-original-allocation-token"
    value = registry_inputs(selected_source)
    monkeypatch.setattr(
        OriginalGPUDriverInventory,
        "inventory",
        lambda *_: pytest.fail("operating install cannot query ALL"),
    )
    registry = module.OriginalGPUOperatingSources(owner, value)
    monkeypatch.setattr(registry.source.remote, "get_registration", selected_source[-1])
    actual = bootstrap.receipt(str(node.handler.authority.journal.directory), setup[-1])
    monkeypatch.setattr(
        bootstrap,
        "receipt",
        lambda *_: (
            actual
            | {
                "gpu_managed": True,
                "gpu_native_installation": {
                    "TEST_ONLY_original_installation": True,
                    "target_sha256": issuer.target.sha256,
                },
            }
        ),
    )
    try:
        registry.select(node, setup[-1])
        assert calls == [] and owner.gpu_claims == {}
        state = node.handler.authority.journal.state()
        assert state["gpu_operating_policy"]["release_session_id"] == value["session_id"]
        issuer.allocate()
        registry.bind(node, setup[-1])
        original = node.handler.authority.gpu_operational_fact_issuer
        assert type(original) is OriginalGPUOperationalReleaseFactIssuer
        registry.bind(node, setup[-1])
        assert node.handler.authority.gpu_operational_fact_issuer is original
        assert registry.source.box.status()["retained"] == 0 and len(calls) == 2
        assert owner.gpu_claims and owner.gpu_driver_inventory is None
    finally:
        registry.close()


def test_registry_cannot_adopt_an_already_launched_legacy_run(setup, selected_source, monkeypatch):
    _, node, issuer, owner, _, calls, *_ = setup
    issuer.reader.remote.token = "TEST-original-allocation-token"
    issuer.allocate()
    before = canonical(node.handler.authority.journal.bundle())
    registry = module.OriginalGPUOperatingSources(owner, registry_inputs(selected_source))
    monkeypatch.setattr(registry.source.remote, "get_registration", selected_source[-1])
    try:
        with pytest.raises(ValueError):
            registry.select(node, setup[-1])
        assert canonical(node.handler.authority.journal.bundle()) == before
        assert len(calls) == 2 and owner.gpu_claims
    finally:
        registry.close()


def test_partial_operating_source_install_retains_original_slot_no_regeneration(
    setup, selected_source
):
    owner = setup[3]
    value = registry_inputs(selected_source)
    value["source"]["registration_file"] = "/TEST/unavailable-registration"
    with pytest.raises(ValueError):
        module.OriginalGPUOperatingSources(owner, value)
    original = owner.gpu_release_sources
    assert type(original) is module.OriginalGPUOperatingSources
    with pytest.raises(ValueError):
        module.OriginalGPUOperatingSources(owner, value)
    assert owner.gpu_release_sources is original and setup[5] == []
    original.close()
