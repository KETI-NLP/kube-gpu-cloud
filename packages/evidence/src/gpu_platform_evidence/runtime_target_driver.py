"""Prospective target-subtree lifecycle bytes in existing S1, NOT authority."""

from gpu_platform_evidence import digest
from gpu_platform_evidence.node_observation import ZERO, require, sha, shape
from gpu_platform_evidence.runtime_gpu_driver import number
from gpu_platform_evidence.runtime_rm_driver import record_id as record_id

PROFILE = "runtime-original-target-driver-lifecycle/v1"
COUNTS = "created_entries created_returns destroy_entries destroy_returns errors"
FALSE = "accounting_eligible release_verified settlement_authorized execution_enabled physical_release_verified all_target_GPU_resources_proven"


def coverage(rows):
    require(type(rows) is list and len(rows) == 4)
    require(all(type(r) is dict for r in rows))
    require(
        [r.get("kind") for r in rows]
        == ["destroy-return", "destroy-entry", "create-return", "create-entry"]
    )
    for row in rows:
        shape(row, "kind link_id program_id program_tag kernel_probe_missed BPF_recursion_missed")
        number(row["link_id"], 1, 2**32 - 1)
        number(row["program_id"], 1, 2**32 - 1)
        require(type(row["program_tag"]) is str and len(row["program_tag"]) == 16)
        require(all(c in "0123456789abcdef" for c in row["program_tag"]))
        for k in ("kernel_probe_missed", "BPF_recursion_missed"):
            require(type(row[k]) is int and row[k] == 0)


def counts(value):
    shape(value, COUNTS)
    for k in COUNTS.split():
        number(value[k], 0, 1024)
    require(value["errors"] == 0)
    require(
        value["destroy_returns"]
        <= value["destroy_entries"]
        <= value["created_returns"]
        <= value["created_entries"]
    )


def validate_record(
    value, binding, opened, deadline, previous, records, first_effect, first_anchor
):
    shape(
        value,
        "profile target_sha256 capture capture_sha256 RM_candidates UVM capture_closed " + FALSE,
    )
    require(value["profile"] == PROFILE and value["target_sha256"] == binding["target_sha256"])
    require(all(value[k] is False for k in FALSE.split()))
    require(type(value["capture_closed"]) is bool and opened is not None and deadline is not None)
    capture = value["capture"]
    shape(
        capture,
        "creator_sha256 mapping_sha256 device_uuids cgroup ancestor_level compiled_profile start_sequence start_head RM_coverage UVM_coverage",
    )
    for k in ("creator_sha256", "mapping_sha256", "start_head"):
        sha(capture[k])
    require(value["capture_sha256"] == digest(capture))
    require(capture["creator_sha256"] == opened["boundary"]["creator_sha256"])
    require(capture["device_uuids"] == sorted(opened["snapshot"]["allocation"]["device_uuids"]))
    require(capture["cgroup"] == deadline["cgroup"])
    require({k: v for k, v in capture["cgroup"].items() if k != "group"} == opened["cgroup"])
    number(capture["ancestor_level"], 1, 32)
    require(capture["ancestor_level"] == len(deadline["anchor"]["cgroup"].split("/")) - 1)
    compiled = capture["compiled_profile"]
    shape(compiled, "kernel module_sha256 build_id srcversion object_bytes")
    sha(compiled["module_sha256"])
    require(
        compiled["kernel"] == "7.0.0-1019-nvidia"
        and compiled["object_bytes"] == 624
        and type(compiled["object_bytes"]) is int
    )
    require(
        type(compiled["build_id"]) is str
        and len(compiled["build_id"]) == 40
        and all(c in "0123456789abcdef" for c in compiled["build_id"])
    )
    require(
        type(compiled["srcversion"]) is str
        and compiled["srcversion"] == "B9F87D2C66AEAE721A6DFF6"
        and all(c in "0123456789ABCDEF" for c in compiled["srcversion"])
    )
    for k in ("RM_coverage", "UVM_coverage"):
        coverage(capture[k])
    rows = capture["RM_coverage"] + capture["UVM_coverage"]
    require(len({r["link_id"] for r in rows}) == len({r["program_id"] for r in rows}) == 8)
    start = capture["start_sequence"]
    number(start, 0, len(records) - 1)
    require(type(first_anchor) is int and first_anchor <= start)
    require(type(first_effect) is int and start < first_effect)
    require(capture["start_head"] == (ZERO if start == 0 else digest(records[start - 1])))
    for k in ("RM_candidates", "UVM"):
        counts(value[k])
    old = [r for r in previous if r.get("profile") == PROFILE]
    if old:
        last = old[-1]
        require(not last["capture_closed"])
        require(capture == last["capture"] and value["capture_sha256"] == last["capture_sha256"])
        for key in ("RM_candidates", "UVM"):
            require(all(value[key][k] >= last[key][k] for k in COUNTS.split()))
