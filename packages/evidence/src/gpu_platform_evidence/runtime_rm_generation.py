"""Closed pointer-free generation snapshot bytes, never GPU/fence authority."""

from gpu_platform_evidence.node_observation import require, shape
from gpu_platform_evidence.runtime_gpu_driver import number

PROFILE = "runtime-target-rm-generation-snapshot/v1"
COUNTS = "created_entries created_returns destroy_entries destroy_returns errors"
NUMBERS = "generations retained_address_rows retained_prior_generations positive_ordinary_free_returns positive_RW_free_returns pending_generations"
FALSE = "whole_GPU_or_fence_or_accounting_or_execution_authority"


def validate(value):
    shape(value, "profile OS RW " + NUMBERS + " metadata_history_verified " + FALSE)
    require(value["profile"] == PROFILE and value["metadata_history_verified"] is True)
    require(value[FALSE] is False)
    for key in NUMBERS.split():
        number(value[key], 0, 1024)
    for key in ("OS", "RW"):
        counts = value[key]
        shape(counts, COUNTS)
        for field in COUNTS.split():
            number(counts[field], 0, 1024)
        require(counts["errors"] == 0 and counts["created_entries"] == counts["created_returns"])
        require(counts["destroy_returns"] <= counts["destroy_entries"] <= counts["created_returns"])
    os, rw = value["OS"], value["RW"]
    n = value["generations"]
    require(n == os["created_returns"] and rw["created_returns"] <= n)
    require(rw["destroy_entries"] <= os["destroy_entries"])
    require(value["retained_address_rows"] + value["retained_prior_generations"] == n)
    require((value["retained_address_rows"] > 0) == (n > 0))
    require(value["positive_RW_free_returns"] == rw["destroy_returns"])
    require(value["positive_ordinary_free_returns"] <= n - rw["created_returns"])
    require(
        value["positive_ordinary_free_returns"] + value["positive_RW_free_returns"]
        == os["destroy_returns"]
    )
    require(value["pending_generations"] == n - os["destroy_returns"])


def advances(old, new):
    validate(old)
    validate(new)
    for scope in ("OS", "RW"):
        require(all(new[scope][k] >= old[scope][k] for k in COUNTS.split()))
    for key in NUMBERS.split():
        if key != "pending_generations":
            require(new[key] >= old[key])
