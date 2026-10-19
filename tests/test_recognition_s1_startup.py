"""Official declarations/original actor ordering; TEST driver only."""

# ruff: noqa: F401, F811
import pytest
import test_joint_history_startup as prior
from gpu_platform_agent import runtime_gpu_host_execution as execution
from gpu_platform_agent import runtime_gsp_origin as origin
from gpu_platform_agent import runtime_rm_history_capture as history
from gpu_platform_evidence.runtime_target_driver import PROFILE, V6
from test_joint_history_startup import (
    declaration,
    elf,
    gpu_setup,
    handler_setup,
    head,
    image_native,
    inputs,
    native,
    native_os,
    native_setup,
    prepared,
    setup,
    target,
)


def test_new_profile_is_explicit_and_same_original_GSP_capture_required(declaration):
    declaration.update(
        target_driver_observation=V6, rm_history_observation=history.RECOGNITION_PROFILE
    )
    with pytest.raises(ValueError):
        execution.inputs(declaration)
    declaration["gsp_origin_observation"] = origin.PROFILE
    assert execution.inputs(declaration)["rm_history_observation"] == history.RECOGNITION_PROFILE
    assert history.PROFILES[history.RECOGNITION_PROFILE] == history.recognition.MODE


@pytest.mark.parametrize("profile", [PROFILE, V6])
def test_member_resolution_preserves_same_explicit_profile(declaration, monkeypatch, profile):
    monkeypatch.setattr(history, "JOINT_PROFILE", history.RECOGNITION_PROFILE)
    prior.test_member_pending_independent_and_bound_declarations_keep_same_option(
        declaration, monkeypatch, profile
    )


@pytest.mark.parametrize("enabled", [False, True])
@pytest.mark.parametrize("fault", [None, "start", "closed", "slot-loss"])
def test_startup_before_Create_same_actor_no_eager_sample(native, monkeypatch, enabled, fault):
    monkeypatch.setattr(history, "JOINT_PROFILE", history.RECOGNITION_PROFILE)
    prior.test_official_startup_reuses_original_actor_starts_only_opt_in_before_native_Create(
        native, monkeypatch, enabled, fault
    )
