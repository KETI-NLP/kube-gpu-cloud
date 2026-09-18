"""Additional observation boundaries for the explicit Volcano training profile."""

from gpu_platform.domain.models import Problem

RUNTIME = "kubernetes-ddp-volcano-experimental"

CHECKPOINT_PROFILE = "ddp-volcano-checkpoint-report-v1"
CHECKPOINT_CAPABILITY = "rank-pvc-report-v1"


def checkpoint_spec(spec):
    return spec.get("kind") == "ddp-volcano-smoke" and spec.get("template", {}).get("version") == 3


def validate_observation(runtime, result):
    group = result.get("group")
    volcano = group and group["scope"].get("volcano")
    if runtime != RUNTIME:
        if volcano or group and group.get("podgroup_uid"):
            raise Problem("EvidenceRuntimeMismatch", 409, "Volcano 전용 그룹 증거입니다.")
        return
    checkpoint = bool(volcano and volcano.get("profile") == CHECKPOINT_PROFILE)
    if checkpoint and (
        not group["scope"].get("checkpoint_storage")
        or not group["scope"].get("checkpoint_execution")
        or group["scope"].get("report_profile") != "pod-log-v2"
        or group["scope"].get("rendezvous_profile") != "cluster-ip-v1"
    ):
        raise Problem("GroupIdentityConflict", 409, "Volcano checkpoint 전체 scope가 필요합니다.")
    if (
        result.get("execution")
        or group
        and (
            not volcano
            or group["scope"].get("hold_seconds", 0)
            or not checkpoint
            and any(
                group["scope"].get(k)
                for k in (
                    "checkpoint_storage",
                    "checkpoint_execution",
                    "report_profile",
                    "rendezvous_profile",
                )
            )
        )
    ):
        raise Problem("GroupIdentityConflict", 409, "Volcano smoke 그룹 범위가 필요합니다.")
    allocations = result.get("allocations", [])
    if allocations and (not group or not group.get("podgroup_uid")):
        raise Problem("GroupIdentityConflict", 409, "PodGroup UID가 없는 사용 증거입니다.")
    if not group:
        return
    refs = [group.get("podgroup_uid"), group.get("service_uid")]
    pods = set()
    for rank in group["ranks"]:
        if rank["pod_uids"] and not rank["job_uid"]:
            raise Problem("GroupIdentityConflict", 409, "Pod의 Job UID가 필요합니다.")
        refs.extend([rank["job_uid"], *rank["pod_uids"]])
        pods.update(rank["pod_uids"])
    present = [uid for uid in refs if uid]
    if len(set(present)) != len(present) or not {a["id"] for a in allocations}.issubset(pods):
        raise Problem("GroupIdentityConflict", 409, "그룹 객체 식별자가 중복되거나 다릅니다.")
    if any(r["job_uid"] for r in group["ranks"]) and (
        not group.get("podgroup_uid") or not group.get("service_uid")
    ):
        raise Problem("GroupIdentityConflict", 409, "rank 생성 이전의 그룹 식별자가 필요합니다.")


def validate_checkpoint_scope(scope, spec):
    context = scope.get("checkpoint_execution") or {}
    selection = spec.get("checkpoint") or {}
    if context.get("mode") != selection.get("mode") or (
        selection.get("mode") == "restore"
        and str((context.get("restore") or {}).get("source_attempt"))
        != selection.get("checkpoint_id")
    ):
        raise Problem("GroupIdentityConflict", 409, "승인된 checkpoint 실행과 다릅니다.")
