"""Public import/SGT metadata only, never complete DMA or GPU authority."""

from gpu_platform_evidence.node_observation import require, shape
from gpu_platform_evidence.runtime_gpu_driver import number
from gpu_platform_evidence.runtime_rm_resource_graph import MONOTONIC, validate_resource

PROFILE = "runtime-target-imported-sgt-graph/v1"
COUNTS = "prospective_import_SGT_edges positive_unregister_and_import_release unresolved_SGT_inputs"
FALSE = "whole_target_completeness_verified physical_release_verified settlement_authorized"


def validate(value):
    shape(value, "profile resources " + COUNTS + " " + FALSE)
    require(value["profile"] == PROFILE and all(value[k] is False for k in FALSE.split()))
    rows = value["resources"]
    require(type(rows) is list and len(rows) == 2)
    validate_resource(rows[0], "rm_dmabuf_import")
    validate_resource(rows[1], "rm_imported_sgt")
    for key in COUNTS.split():
        number(value[key], 0, 1024)
    edges, complete, unknown = (value[key] for key in COUNTS.split())
    require(edges + unknown == rows[1]["retained_generations"])
    require(complete <= edges and complete <= rows[1]["positive_free_returns"])
    require(complete == 0 or rows[0]["positive_free_returns"] > 0)


def advances(previous, value):
    validate(previous)
    validate(value)
    for old, new in zip(previous["resources"], value["resources"], strict=True):
        require(all(new[k] >= old[k] for k in MONOTONIC.split()))
    require(all(value[k] >= previous[k] for k in COUNTS.split()))
