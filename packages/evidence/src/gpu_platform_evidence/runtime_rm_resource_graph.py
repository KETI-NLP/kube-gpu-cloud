"""Pure wire check for original typed-resource metadata, NOT authority.

Producer addresses/tokens never cross this contract. Counts can reject an
impossible report but cannot prove the hidden graph, firmware or GPU return.
The original S1 wrapper must bind creator/build/cgroup/source/coverage.
"""

from gpu_platform_evidence.node_observation import require, shape
from gpu_platform_evidence.runtime_gpu_driver import number
from gpu_platform_evidence.runtime_target_driver import COUNTS, counts

PROFILE = "runtime-target-typed-resource-graph/v1"
RESOURCE = "runtime-target-typed-resource-generations/v1"
MODES = ("rm_system_pages", "rm_system_pages", "rm_dma", "rm_dmabuf_import")
FALSE = (
    "exporter_peer_pool_firmware_completeness_verified "
    "whole_GPU_or_fence_or_accounting_or_execution_authority"
)
ROW_FALSE = "physical_release_verified accounting_or_execution_authority whole_GPU_return_verified"
GRAPH_COUNTS = (
    "prospective_page_DMA_edges positive_unmap_and_same_generation_page_free "
    "unresolved_or_preexisting_DMA_inputs"
)
MONOTONIC = (
    COUNTS + " captured_blocks retained_generations reused_generations positive_free_returns"
)


def validate_resource(row, mode):
    require(type(mode) is str and mode in (*MODES, "rm_imported_sgt"))
    shape(
        row,
        "profile resource_kind captured_blocks pending_blocks retained_generations "
        "reused_generations positive_free_returns " + COUNTS + " " + ROW_FALSE,
    )
    require(row["profile"] == RESOURCE and row["resource_kind"] == mode)
    require(all(row[key] is False for key in ROW_FALSE.split()))
    counts({key: row[key] for key in COUNTS.split()})
    for key in (
        "captured_blocks",
        "pending_blocks",
        "retained_generations",
        "reused_generations",
        "positive_free_returns",
    ):
        number(row[key], 0, 1024)
    require(
        row["created_entries"]
        == row["created_returns"]
        == row["captured_blocks"]
        == row["retained_generations"]
    )
    require(row["positive_free_returns"] == row["destroy_returns"])
    require(row["pending_blocks"] == row["retained_generations"] - row["destroy_returns"])
    require(row["reused_generations"] <= max(0, row["retained_generations"] - 1))


def validate(value):
    shape(value, "profile resources " + GRAPH_COUNTS + " " + FALSE)
    require(value["profile"] == PROFILE)
    require(all(value[key] is False for key in FALSE.split()))
    rows = value["resources"]
    require(type(rows) is list and len(rows) == 4)
    for mode, row in zip(MODES, rows, strict=True):
        validate_resource(row, mode)
    for key in GRAPH_COUNTS.split():
        number(value[key], 0, 1024)
    edge, complete, unknown = (value[key] for key in GRAPH_COUNTS.split())
    require(edge + unknown == rows[2]["retained_generations"])
    require(complete <= edge and complete <= rows[2]["positive_free_returns"])
    # One page generation may back MANY DMA mappings. Never cap edges by the
    # page count/free count, or reject real shared last-reference lifetimes.
    require(
        complete == 0 or rows[0]["positive_free_returns"] + rows[1]["positive_free_returns"] > 0
    )


def advances(previous, value):
    validate(previous)
    validate(value)
    for old, new in zip(previous["resources"], value["resources"], strict=True):
        require(all(new[key] >= old[key] for key in MONOTONIC.split()))
    require(all(value[key] >= previous[key] for key in GRAPH_COUNTS.split()))


def tracked_drained(value):
    """Only tracked public metadata completion, NEVER all-target/return truth."""
    validate(value)
    return all(row["pending_blocks"] == 0 for row in value["resources"])
