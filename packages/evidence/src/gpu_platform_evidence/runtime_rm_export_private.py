"""NVIDIA exporter-private metadata lifetime, never whole GPU authority.

Creation is a successful Linux dma_buf_export with the original nvidia ops and
public priv argument. Completion is the SAME private generation's kfree return,
not FD absence, exporter process exit or nv_dma_buf_release callback return.
It does not prove backing/client/device/firmware cleanup or every export path.
"""

from gpu_platform_evidence.node_observation import require, shape
from gpu_platform_evidence.runtime_gpu_driver import number
from gpu_platform_evidence.runtime_target_driver import COUNTS, counts

PROFILE = "runtime-original-nvidia-export-private-lifecycle/v1"
FALSE = "backing_or_client_device_cleanup_verified whole_target_completeness_verified physical_release_verified accounting_or_execution_authority"
TOTALS = "retained_generations reused_generations pending_private_generations positive_same_generation_private_free_returns"


def validate(value):
    shape(value, "profile " + COUNTS + " " + TOTALS + " " + FALSE)
    require(value["profile"] == PROFILE and all(value[key] is False for key in FALSE.split()))
    counts({key: value[key] for key in COUNTS.split()})
    for key in TOTALS.split():
        number(value[key], 0, 1024)
    require(value["created_entries"] == value["created_returns"] == value["retained_generations"])
    require(value["positive_same_generation_private_free_returns"] == value["destroy_returns"])
    require(
        value["pending_private_generations"]
        == value["retained_generations"] - value["destroy_returns"]
    )
    require(value["reused_generations"] <= max(0, value["retained_generations"] - 1))


def advances(previous, value):
    validate(previous)
    validate(value)
    for key in (
        COUNTS
        + " retained_generations reused_generations positive_same_generation_private_free_returns"
    ).split():
        require(value[key] >= previous[key])
