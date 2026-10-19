"""Original Create process -> original capture references, not event ownership."""

from gpu_platform_evidence import digest
from gpu_platform_evidence.node_observation import require, sha, shape

PROFILE = "original-gpu-observation-process/v1"
KIND = "GPUDriverProcess"
FALSE = "process_birth_verified complete_FD_VMA_history physical_authority accounting_eligible"


def record_id(binding, value):
    return digest(dict(scope=binding, kind=KIND, payload=value))


def validate(value, binding, started, ready, process, create, deadline, diagnostics=None):
    require(type(value) is dict)
    shape(
        value,
        "profile target_sha256 capture_start_sha256 capture_ready_sha256 process_sha256 "
        + FALSE
        + (" task_window" if "task_window" in value else ""),
    )
    require(value["profile"] == PROFILE and value["target_sha256"] == binding["target_sha256"])
    require(all(value[k] is False for k in FALSE.split()))
    require(all(type(v) is dict for v in (started, ready, process, create, deadline)))
    require(create.get("process_observation_required") is True and create["exit_code"] is None)
    for key, raw in (
        ("capture_start_sha256", started),
        ("capture_ready_sha256", ready),
        ("process_sha256", process),
    ):
        sha(value[key])
        require(value[key] == digest(raw))
    require(ready["start_sha256"] == digest(started))
    require(process["target_sha256"] == binding["target_sha256"])
    require(process["custody_sha256"] == binding["custody_sha256"])
    # The live producer additionally pins the exact OCI CID and retained
    # handles. A signed reference alone cannot attest those OS facts.
    parent = deadline["anchor"]["cgroup"]
    path = process["process"]["cgroup"]
    prefix = parent + "/container-"
    require(path.startswith(prefix))
    cid = path[len(prefix) :]
    require(len(cid) == 64 and all(c in "0123456789abcdef" for c in cid))
    require(process["cgroup"]["device"] == deadline["cgroup"]["device"])
    require(process["cgroup"]["inode"] != deadline["cgroup"]["inode"])
    from gpu_platform_evidence.runtime_gsp_diagnostic import (
        TASK_LINEAGE_LARGE_MODE,
        TASK_LINEAGE_MODE,
    )

    if type(diagnostics) is dict and TASK_LINEAGE_MODE in diagnostics:
        require(type(value.get("task_window")) is dict)
        require(value["task_window"].get("mode") == TASK_LINEAGE_MODE)
    if type(diagnostics) is dict and TASK_LINEAGE_LARGE_MODE in diagnostics:
        require(type(value.get("task_window")) is dict)
        require(value["task_window"].get("mode") == TASK_LINEAGE_LARGE_MODE)
    if "task_window" in value:
        from gpu_platform_evidence.runtime_task_process_window import before_create

        before_create(value["task_window"], diagnostics)
        if "origin_task" in value["task_window"]:
            pid = process["process"]["pid"]
            require(value["task_window"]["origin_task"]["worker"] == pid << 32 | pid)
