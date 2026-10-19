"""Original held-user cut in an already-ready task/file window; no authority."""

from gpu_platform_evidence import digest
from gpu_platform_evidence.node_observation import require, sha, shape
from gpu_platform_evidence.runtime_gsp_diagnostic import (
    TASK_FILE_MODE,
    TASK_LINEAGE_LARGE_MODE,
    TASK_LINEAGE_MODE,
)

PROFILE = "original-task-process-window/v1"
LINEAGE_PROFILE = "original-task-process-window/v2"
LARGE_LINEAGE_PROFILE = "original-task-process-window/v3"
COUNTERS = "native_calls native_clock task_count observer_worker observer_start_ticks"
FIELDS = "profile mode begin_sha256 ready_sha256 " + COUNTERS


def window(value):
    large = type(value) is dict and value.get("profile") == LARGE_LINEAGE_PROFILE
    lineage = large or type(value) is dict and value.get("profile") == LINEAGE_PROFILE
    shape(value, FIELDS + (" origin_task" if lineage else ""))
    require(
        (value["profile"], value["mode"])
        == (
            (LARGE_LINEAGE_PROFILE, TASK_LINEAGE_LARGE_MODE)
            if large
            else (LINEAGE_PROFILE, TASK_LINEAGE_MODE)
            if lineage
            else (PROFILE, TASK_FILE_MODE)
        )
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
