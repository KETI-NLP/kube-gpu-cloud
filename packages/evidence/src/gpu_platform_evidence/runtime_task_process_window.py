"""Original held-user cut in an already-ready task/file window; no authority."""

from gpu_platform_evidence import digest
from gpu_platform_evidence.node_observation import require, sha, shape
from gpu_platform_evidence.runtime_gsp_diagnostic import TASK_FILE_MODE

PROFILE = "original-task-process-window/v1"
COUNTERS = "native_calls native_clock task_count observer_worker observer_start_ticks"
FIELDS = "profile mode begin_sha256 ready_sha256 " + COUNTERS


def window(value):
    shape(value, FIELDS)
    require(value["profile"] == PROFILE and value["mode"] == TASK_FILE_MODE)
    for n in ("begin_sha256", "ready_sha256"):
        sha(value[n])
    require(all(type(value[n]) is int for n in COUNTERS.split()))
    require(
        0 <= value["native_calls"] <= 256 and value["native_clock"] == value["native_calls"] * 2
    )
    require(0 <= value["task_count"] <= 256)
    require(1 < value["observer_worker"] >> 32 < 2**31)
    require(0 < value["observer_worker"] & 0xFFFFFFFF < 2**31)
    require(0 < value["observer_start_ticks"] < 2**64)


def before_create(value, diagnostics):
    window(value)
    require(type(diagnostics) is dict)
    entry = diagnostics.get(TASK_FILE_MODE)
    require(type(entry) is dict and set(entry) == {"begin", "ready"})
    require(value["begin_sha256"] == digest(entry["begin"]))
    require(value["ready_sha256"] == digest(entry["ready"]))
