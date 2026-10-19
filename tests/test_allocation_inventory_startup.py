"""Closed opt-in declaration only; it does NOT qualify a physical backend."""

import pytest
from gpu_platform_agent import runtime_gpu_host_execution as execution
from gpu_platform_agent import runtime_gsp_origin as origin
from gpu_platform_agent import runtime_rm_history_capture as history
from gpu_platform_evidence.runtime_target_driver import V6
from test_runtime_gpu_host_execution import declaration as declaration
from test_runtime_gpu_host_execution import target as target


def test_native_inventory_option_is_explicit_and_keeps_original_actor_declaration(declaration):
    declaration.update(
        target_driver_observation=V6,
        gsp_origin_observation=origin.PROFILE,
        rm_history_observation=history.ALLOCATION_INVENTORY_PROFILE,
    )
    assert (
        execution.inputs(declaration)["rm_history_observation"]
        == history.ALLOCATION_INVENTORY_PROFILE
    )
    del declaration["gsp_origin_observation"]
    with pytest.raises(ValueError):
        execution.inputs(declaration)
