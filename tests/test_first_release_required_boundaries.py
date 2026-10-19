"""First-release critical path: optional GSP research is NOT a new gate.

Declarations/TEST ELF only. These tests do not qualify R580 inventory or grant
physical release, source continuity, GPU execution or central settlement.
"""

import os

import pytest
from gpu_platform_agent import runtime_gpu_host_execution as execution
from gpu_platform_agent import runtime_target_driver_preflight as capture
from gpu_platform_evidence import runtime_gpu_driver as driver
from gpu_platform_evidence import runtime_rm_driver as rm
from gpu_platform_evidence.runtime_target_driver import V6
from test_runtime_first_driver_probe import probe as probe
from test_runtime_gpu_driver import backend as backend
from test_runtime_gpu_host_execution import declaration as declaration
from test_runtime_gpu_host_execution import target as target
from test_runtime_gpu_infrastructure import SCOPE
from test_runtime_gpu_release_sources import v3

from scripts import runtime_first_driver_probe as first


@pytest.mark.parametrize("selected", [None, V6])
def test_official_release_declaration_does_not_require_optional_global_queue_birth(
    declaration, selected
):
    value = v3(declaration)
    if selected is not None:
        value["target_driver_observation"] = selected
    accepted = execution.inputs(value)
    assert (
        not {"gsp_origin_observation", "rm_history_observation", "gsp_observer"} & accepted.keys()
    )
    assert accepted["profile"] == execution.RELEASE_PROFILE
    assert accepted["driver"]["profile"] == driver.PROFILE
    assert set(accepted["release_sources"]) == {
        "profile",
        "physical_release",
        "independent_deadline",
        "launch_fence",
    }


@pytest.mark.parametrize("selected", [None, V6])
def test_omitting_optional_queue_research_does_not_bypass_mandatory_ALL(
    probe, monkeypatch, selected
):
    declared, current, library, _, _ = probe
    value = {"driver": declared}
    if selected is not None:
        value["target_driver_observation"] = selected
        monkeypatch.setattr(capture, "preflight", lambda **_: {"readonly": True})
    library.TEST_set(18, os.getpid())  # Named local TEST ELF rejects ALL mode3.
    with pytest.raises(first.NVMLCallRejected) as rejected:
        first.probe_execution(value, SCOPE, current)
    assert rejected.value.operation == "nvmlDeviceGetRunningProcessDetailList"
    assert rejected.value.status == 2
    assert library.TEST_starts() == library.TEST_stops() == 1


def test_RM_census_contract_remains_diagnostic_after_critical_path_correction(declaration):
    value = v3(declaration)
    value["driver"] = dict(
        profile=rm.PROFILE,
        scope=value["driver"]["scope"],
        driver_version=rm.DRIVER,
        probe_sha256="a" * 64,
        gpu_uuid=value["gpu"]["mapping"]["gpus"][0][0],
    )
    driver.declaration(value["driver"])
    with pytest.raises(ValueError):
        driver.physical_declaration(value["driver"])
    with pytest.raises(ValueError):
        execution.inputs(value)
