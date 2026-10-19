"""Prospective target-subtree lifecycle bytes in existing S1, NOT authority."""

from gpu_platform_evidence import digest
from gpu_platform_evidence.node_observation import ZERO, require, sha, shape
from gpu_platform_evidence.runtime_gpu_driver import number
from gpu_platform_evidence.runtime_rm_driver import record_id as record_id

PROFILE = "runtime-original-target-driver-lifecycle/v1"
V2 = "runtime-original-target-driver-lifecycle/v2"
V3 = "runtime-original-target-driver-lifecycle/v3"
V4 = "runtime-original-target-driver-lifecycle/v4"
V5 = "runtime-original-target-driver-lifecycle/v5"
V6 = "runtime-original-target-driver-lifecycle/v6"
PROFILES = frozenset({PROFILE, V2, V3, V4, V5, V6})
RESOURCE_COVERAGE = "resource_system_coverage resource_contiguous_coverage resource_DMA_coverage resource_import_coverage"
IMPORTED_COVERAGE = RESOURCE_COVERAGE + " resource_SGT_coverage"
START = "runtime-original-target-driver-start/v1"
READY = "runtime-original-target-driver-ready/v1"
IDENTITY = (
    "creator_sha256 mapping_sha256 device_uuids cgroup ancestor_level start_sequence start_head"
)
COUNTS = "created_entries created_returns destroy_entries destroy_returns errors"
RELEASE_COUNTS = "deferred_entries deferred_returns retired_objects"
FALSE = "accounting_eligible release_verified settlement_authorized execution_enabled physical_release_verified all_target_GPU_resources_proven"


def coverage(rows, *, release=False):
    require(type(release) is bool)
    kinds = ["destroy-return", "destroy-entry"]
    if release:
        kinds += ["deferred-return", "deferred-entry"]
    kinds += ["create-return", "create-entry"]
    require(type(rows) is list and len(rows) == len(kinds))
    require(all(type(r) is dict for r in rows))
    require([r.get("kind") for r in rows] == kinds)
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
    require(type(value) is dict)
    exported = value.get("profile") == V6
    imported = value.get("profile") in {V5, V6}
    resources = value.get("profile") in {V4, V5, V6}
    generations = resources or value.get("profile") == V3
    v2 = generations or value.get("profile") == V2
    shape(
        value,
        "profile target_sha256 capture capture_sha256 RM_candidates UVM capture_closed "
        + FALSE
        + (" UVM_release" if v2 else "")
        + (" RM_generations" if generations else "")
        + (" RM_resources" if resources else "")
        + (" RM_exports" if exported else "")
        + (" process_binding_sha256" if "process_binding_sha256" in value else ""),
    )
    require(
        type(value["profile"]) is str
        and value["profile"] in PROFILES
        and value["target_sha256"] == binding["target_sha256"]
    )
    require(all(value[k] is False for k in FALSE.split()))
    if "process_binding_sha256" in value:
        sha(value["process_binding_sha256"])
    require(type(value["capture_closed"]) is bool and opened is not None and deadline is not None)
    capture = value["capture"]
    shape(
        capture,
        IDENTITY
        + " compiled_profile RM_coverage UVM_coverage"
        + (" generation_OS_coverage generation_RW_coverage" if generations else "")
        + (" " + (IMPORTED_COVERAGE if imported else RESOURCE_COVERAGE) if resources else "")
        + (" export_private_coverage" if exported else ""),
    )
    validate_capture(
        capture,
        deadline,
        records,
        first_anchor,
        v2=v2,
        generations=generations,
        resources=resources,
        imported=imported,
        exported=exported,
    )
    require(value["capture_sha256"] == digest(capture))
    require(capture["creator_sha256"] == opened["boundary"]["creator_sha256"])
    require(capture["device_uuids"] == sorted(opened["snapshot"]["allocation"]["device_uuids"]))
    require(capture["cgroup"] == deadline["cgroup"])
    require({k: v for k, v in capture["cgroup"].items() if k != "group"} == opened["cgroup"])
    start = capture["start_sequence"]
    require(type(first_effect) is int and start < first_effect)
    for k in ("RM_candidates", "UVM"):
        counts(value[k])
    if v2:
        release_counts(value["UVM_release"], value["UVM"])
    if generations:
        from gpu_platform_evidence.runtime_rm_generation import validate

        validate(value["RM_generations"])
    if resources:
        if imported:
            from gpu_platform_evidence import runtime_rm_imported_resource_graph as imported_graph

            imported_graph.validate(value["RM_resources"])
        else:
            from gpu_platform_evidence import runtime_rm_resource_graph as graph

            graph.validate(value["RM_resources"])
    if exported:
        from gpu_platform_evidence import runtime_rm_export_private as exports

        exports.validate(value["RM_exports"])
    old = [r for r in previous if r.get("profile") in PROFILES]
    if old:
        last = old[-1]
        require(last["profile"] == value["profile"])
        require(not last["capture_closed"])
        require(capture == last["capture"] and value["capture_sha256"] == last["capture_sha256"])
        for key in ("RM_candidates", "UVM"):
            require(all(value[key][k] >= last[key][k] for k in COUNTS.split()))
        if v2:
            require(
                all(
                    value["UVM_release"][k] >= last["UVM_release"][k]
                    for k in RELEASE_COUNTS.split()
                )
            )
        if generations:
            from gpu_platform_evidence.runtime_rm_generation import advances

            advances(last["RM_generations"], value["RM_generations"])
        if resources:
            if imported:
                imported_graph.advances(last["RM_resources"], value["RM_resources"])
            else:
                graph.advances(last["RM_resources"], value["RM_resources"])
        if exported:
            exports.advances(last["RM_exports"], value["RM_exports"])


def capture_record_id(binding, kind, value):
    require(kind in {"GPUDriverCaptureStart", "GPUDriverCaptureReady"})
    return digest(dict(scope=binding, kind=kind, payload=value))


def validate_identity(value, deadline, records, first_anchor):
    require(deadline is not None)
    for k in ("creator_sha256", "mapping_sha256", "start_head"):
        sha(value[k])
    devices = value["device_uuids"]
    require(type(devices) is list and 0 < len(devices) <= 16)
    require(all(type(d) is str and d.startswith("GPU-") for d in devices))
    require(devices == sorted(set(devices)))
    require(value["cgroup"] == deadline["cgroup"])
    number(value["ancestor_level"], 1, 32)
    require(value["ancestor_level"] == len(deadline["anchor"]["cgroup"].split("/")) - 1)
    start = value["start_sequence"]
    number(start, 0, len(records) - 1)
    require(type(first_anchor) is int and first_anchor <= start)
    require(value["start_head"] == (ZERO if start == 0 else digest(records[start - 1])))


def validate_capture(
    capture,
    deadline,
    records,
    first_anchor,
    *,
    v2,
    generations=False,
    resources=False,
    imported=False,
    exported=False,
):
    require(
        type(v2) is type(generations) is type(resources) is type(imported) is type(exported) is bool
    )
    require(
        (not generations or v2)
        and (not resources or generations)
        and (not imported or resources)
        and (not exported or imported)
    )
    shape(
        capture,
        IDENTITY
        + " compiled_profile RM_coverage UVM_coverage"
        + (" generation_OS_coverage generation_RW_coverage" if generations else "")
        + (" " + (IMPORTED_COVERAGE if imported else RESOURCE_COVERAGE) if resources else "")
        + (" export_private_coverage" if exported else ""),
    )
    validate_identity(capture, deadline, records, first_anchor)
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
        coverage(capture[k], release=v2 and k == "UVM_coverage")
    rows = capture["RM_coverage"] + capture["UVM_coverage"]
    if generations:
        for key in ("generation_OS_coverage", "generation_RW_coverage"):
            coverage(capture[key])
            rows += capture[key]
    if resources:
        for key in (IMPORTED_COVERAGE if imported else RESOURCE_COVERAGE).split():
            coverage(capture[key])
            rows += capture[key]
    if exported:
        coverage(capture["export_private_coverage"])
        rows += capture["export_private_coverage"]
    require(
        len({r["link_id"] for r in rows})
        == len({r["program_id"] for r in rows})
        == (
            42
            if exported
            else 38
            if imported
            else 34
            if resources
            else 18
            if generations
            else 10
            if v2
            else 8
        )
    )


def validate_start(value, binding, deadline, records, first_anchor):
    pinned = "trace_pins_required" in value
    shape(
        value,
        "profile observation_profile target_sha256 identity "
        + FALSE
        + (" trace_pins_required" if pinned else ""),
    )
    require(not pinned or value["trace_pins_required"] is True)
    require(
        value["profile"] == START
        and type(value["observation_profile"]) is str
        and value["observation_profile"] in PROFILES
    )
    require(value["target_sha256"] == binding["target_sha256"])
    require(all(value[k] is False for k in FALSE.split()))
    shape(value["identity"], IDENTITY)
    validate_identity(value["identity"], deadline, records, first_anchor)
    require(value["identity"]["start_sequence"] == len(records) - 1)


def validate_ready(value, binding, start, deadline, records, first_anchor, pins=None):
    pinned = start is not None and start.get("trace_pins_required") is True
    shape(
        value,
        "profile observation_profile target_sha256 start_sha256 capture capture_sha256 "
        + FALSE
        + (" pins_sha256" if pinned else ""),
    )
    require(start is not None and value["profile"] == READY)
    require(value["target_sha256"] == binding["target_sha256"])
    require(value["observation_profile"] == start["observation_profile"])
    require(value["start_sha256"] == digest(start))
    require(all(value[k] is False for k in FALSE.split()))
    capture = value["capture"]
    validate_capture(
        capture,
        deadline,
        records,
        first_anchor,
        v2=value["observation_profile"] in {V2, V3, V4, V5, V6},
        generations=value["observation_profile"] in {V3, V4, V5, V6},
        resources=value["observation_profile"] in {V4, V5, V6},
        imported=value["observation_profile"] in {V5, V6},
        exported=value["observation_profile"] == V6,
    )
    require(value["capture_sha256"] == digest(capture))
    require({k: capture[k] for k in IDENTITY.split()} == start["identity"])
    if pinned:
        require(pins is not None and value["pins_sha256"] == digest(pins))
        from gpu_platform_evidence.runtime_target_trace_pins import EXPORTED as P5
        from gpu_platform_evidence.runtime_target_trace_pins import GENERATIONS as P2
        from gpu_platform_evidence.runtime_target_trace_pins import IMPORTED as P4
        from gpu_platform_evidence.runtime_target_trace_pins import PROFILE as P1
        from gpu_platform_evidence.runtime_target_trace_pins import RESOURCES as P3

        require(
            pins["receipt"]["declaration"]["release"]
            == (value["observation_profile"] in {V2, V3, V4, V5, V6})
        )
        require(
            pins["receipt"]["declaration"]["profile"]
            == (
                P5
                if value["observation_profile"] == V6
                else P4
                if value["observation_profile"] == V5
                else P3
                if value["observation_profile"] == V4
                else P2
                if value["observation_profile"] == V3
                else P1
            )
        )
    else:
        require(pins is None)


def release_counts(value, uvm):
    shape(value, RELEASE_COUNTS)
    for k in RELEASE_COUNTS.split():
        number(value[k], 0, 1024)
    require(value["deferred_returns"] <= value["deferred_entries"] <= uvm["created_returns"])
    require(value["deferred_returns"] <= uvm["destroy_returns"])
    require(value["retired_objects"] <= uvm["destroy_returns"])


def objects_drained(value):
    """Observation-map completion only; never physical/return authority."""
    require(
        type(value) is dict and type(value.get("profile")) is str and value["profile"] in PROFILES
    )
    for key in ("RM_candidates", "UVM"):
        counts(value[key])
        row = value[key]
        if len({row[k] for k in COUNTS.split() if k != "errors"}) != 1:
            return False
    if value["profile"] in {V2, V3, V4, V5, V6}:
        row = value["UVM_release"]
        release_counts(row, value["UVM"])
        uvm_drained = (
            row["deferred_entries"] == row["deferred_returns"]
            and row["retired_objects"] == value["UVM"]["created_returns"]
        )
        if value["profile"] in {V3, V4, V5, V6}:
            from gpu_platform_evidence.runtime_rm_generation import validate

            validate(value["RM_generations"])
            if value["profile"] in {V4, V5, V6}:
                if value["profile"] in {V5, V6}:
                    from gpu_platform_evidence.runtime_rm_imported_resource_graph import (
                        tracked_drained,
                    )
                else:
                    from gpu_platform_evidence.runtime_rm_resource_graph import tracked_drained

                uvm_drained = uvm_drained and tracked_drained(value["RM_resources"])
            if value["profile"] == V6:
                from gpu_platform_evidence.runtime_rm_export_private import validate as exports

                exports(value["RM_exports"])
                uvm_drained = (
                    uvm_drained and value["RM_exports"]["pending_private_generations"] == 0
                )
            return uvm_drained and value["RM_generations"]["pending_generations"] == 0
        return uvm_drained
    return True
