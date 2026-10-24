"""Original held-user cut in an already-ready task/file window; no authority."""

from gpu_platform_evidence import digest
from gpu_platform_evidence.node_observation import require, sha, shape
from gpu_platform_evidence.runtime_gsp_diagnostic import (
    CLIENT_CONTEXT_MODE,
    CLIENT_STORAGE_MODE,
    CLOSE_SPAN_MODE,
    CONTROL_COPY_MODE,
    CONTROL_QUEUE_COMPACT_MODE,
    CONTROL_QUEUE_MODE,
    FIRMWARE_CONTROL_MODE,
    OUTER_CLOSE_MODE,
    PAGE_GUARD_MODE,
    POLICY_COPY_MODE,
    ROOT_FREE_MODE,
    TASK_FILE_MODE,
    TASK_LINEAGE_LARGE_MODE,
    TASK_LINEAGE_MODE,
    TASK_PAGE_MODE,
    UNIX_FILE_MODE,
    UNIX_REGISTRATION_MODE,
    VMA_CONTEXT_MODE,
    VMA_CUSTODY_MODE,
    VMA_JOINT_MODE,
)

PROFILE = "original-task-process-window/v1"
LINEAGE_PROFILE = "original-task-process-window/v2"
LARGE_LINEAGE_PROFILE = "original-task-process-window/v3"
DERIVED_LINEAGE_PROFILE = "original-task-process-window/v4"
# Explicit, closed inherited 1024-native/256-task layouts. Never extend v1..v3
# acceptance or label a new capture with an old signed window's mode.
DERIVED_MODES = frozenset(
    {
        PAGE_GUARD_MODE,
        TASK_PAGE_MODE,
        POLICY_COPY_MODE,
        UNIX_REGISTRATION_MODE,
        UNIX_FILE_MODE,
        CLIENT_CONTEXT_MODE,
        CLIENT_STORAGE_MODE,
        CLOSE_SPAN_MODE,
        OUTER_CLOSE_MODE,
        ROOT_FREE_MODE,
        VMA_CUSTODY_MODE,
        VMA_JOINT_MODE,
        VMA_CONTEXT_MODE,
        FIRMWARE_CONTROL_MODE,
        CONTROL_COPY_MODE,
        CONTROL_QUEUE_MODE,
        CONTROL_QUEUE_COMPACT_MODE,
    }
)
WINDOW_PROFILES = {
    TASK_FILE_MODE: PROFILE,
    TASK_LINEAGE_MODE: LINEAGE_PROFILE,
    TASK_LINEAGE_LARGE_MODE: LARGE_LINEAGE_PROFILE,
    **dict.fromkeys(DERIVED_MODES, DERIVED_LINEAGE_PROFILE),
}
DESCENDANT_MODES = frozenset(WINDOW_PROFILES) - {TASK_FILE_MODE}
COUNTERS = "native_calls native_clock task_count observer_worker observer_start_ticks"
FIELDS = "profile mode begin_sha256 ready_sha256 " + COUNTERS


def window(value):
    large = (
        type(value) is dict
        and type(value.get("profile")) is str
        and value["profile"]
        in {
            LARGE_LINEAGE_PROFILE,
            DERIVED_LINEAGE_PROFILE,
        }
    )
    lineage = large or type(value) is dict and value.get("profile") == LINEAGE_PROFILE
    shape(value, FIELDS + (" origin_task" if lineage else ""))
    require(
        type(value["mode"]) is str
        and type(value["profile"]) is str
        and value["mode"] in WINDOW_PROFILES
        and value["profile"] == WINDOW_PROFILES[value["mode"]]
    )
    for n in ("begin_sha256", "ready_sha256"):
        sha(value[n])
    require(all(type(value[n]) is int for n in COUNTERS.split()))
    require(
        0 <= value["native_calls"] <= (1024 if large else 256)
        and value["native_clock"] == value["native_calls"] * 2
    )
    require(0 <= value["task_count"] <= 256)
    require(1 < value["observer_worker"] >> 32 < 2**31)
    require(0 < value["observer_worker"] & 0xFFFFFFFF < 2**31)
    require(0 < value["observer_start_ticks"] < 2**64)
    if lineage:
        task = value["origin_task"]
        shape(task, "ordinal worker start_boottime_ns")
        require(all(type(task[n]) is int for n in task))
        require(1 <= task["ordinal"] <= value["task_count"])
        require(1 < task["worker"] >> 32 < 2**31)
        require(task["worker"] & 0xFFFFFFFF == task["worker"] >> 32)
        require(task["worker"] >> 32 != value["observer_worker"] >> 32)
        require(0 < task["start_boottime_ns"] < 2**64)


def before_create(value, diagnostics):
    window(value)
    require(type(diagnostics) is dict)
    entry = diagnostics.get(value["mode"])
    require(type(entry) is dict and set(entry) == {"begin", "ready"})
    require(value["begin_sha256"] == digest(entry["begin"]))
    require(value["ready_sha256"] == digest(entry["ready"]))
