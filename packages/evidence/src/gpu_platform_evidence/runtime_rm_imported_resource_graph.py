"""Five original typed lifetimes, not exporter/firmware/fence authority."""

from gpu_platform_evidence.node_observation import require, shape
from gpu_platform_evidence.runtime_gpu_driver import number
from gpu_platform_evidence.runtime_rm_resource_graph import MONOTONIC, validate_resource

PROFILE = "runtime-target-typed-resource-graph/v2"
MODES = ("rm_system_pages", "rm_system_pages", "rm_dma", "rm_dmabuf_import", "rm_imported_sgt")
COUNTS = (
    "prospective_page_DMA_edges positive_unmap_and_same_generation_page_free "
    "prospective_SGT_DMA_edges positive_unmap_and_same_generation_unregister "
    "unresolved_or_preexisting_DMA_inputs prospective_import_SGT_edges "
    "positive_unregister_and_import_release unresolved_SGT_inputs "
    "positive_complete_import_SGT_DMA_chains"
)
FALSE = (
    "exporter_peer_pool_firmware_completeness_verified "
    "whole_GPU_or_fence_or_accounting_or_execution_authority "
    "physical_release_verified settlement_authorized"
)


def validate(value):
    shape(value, "profile resources " + COUNTS + " " + FALSE)
    require(value["profile"] == PROFILE and all(value[k] is False for k in FALSE.split()))
    rows = value["resources"]
    require(type(rows) is list and len(rows) == 5)
    for mode, row in zip(MODES, rows, strict=True):
        validate_resource(row, mode)
    for key in COUNTS.split():
        number(value[key], 0, 1024)
    page, page_done, sgt, sgt_done, unknown, imported, import_done, import_unknown, chain = (
        value[k] for k in COUNTS.split()
    )
    require(page + sgt + unknown == rows[2]["retained_generations"])
    require(imported + import_unknown == rows[4]["retained_generations"])
    require(page_done <= page and sgt_done <= sgt and import_done <= imported)
    require(page_done + sgt_done <= rows[2]["positive_free_returns"])
    require(import_done <= rows[4]["positive_free_returns"])
    require(chain <= sgt_done)
    require(
        page_done == 0 or rows[0]["positive_free_returns"] + rows[1]["positive_free_returns"] > 0
    )
    require(sgt_done == 0 or rows[4]["positive_free_returns"] > 0)
    require(import_done == 0 or rows[3]["positive_free_returns"] > 0)
    require(chain == 0 or import_done > 0)


def advances(previous, value):
    validate(previous)
    validate(value)
    for old, new in zip(previous["resources"], value["resources"], strict=True):
        require(all(new[k] >= old[k] for k in MONOTONIC.split()))
    require(all(value[k] >= previous[k] for k in COUNTS.split()))


def tracked_drained(value):
    """Only tracked metadata ends; unknown/completeness flags remain unchanged."""
    validate(value)
    return all(row["pending_blocks"] == 0 for row in value["resources"])
