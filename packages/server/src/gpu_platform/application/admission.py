"""Common atomic quota/Credit reservation; caller owns authorization, locks and commit."""

from gpu_platform.domain.execution_window import DEFAULT_START_WINDOW_MS
from gpu_platform.domain.models import Problem


def reserve_resources(
    u, actor, workload, remaining_ms, *, successor_id=None, replacing_attempt_id=None
):
    plan = u.credit_execution.prepare(actor, workload, remaining_ms)
    window = (
        plan.get("start_window_ms", DEFAULT_START_WINDOW_MS) if plan else DEFAULT_START_WINDOW_MS
    )
    options = {}
    if window != DEFAULT_START_WINDOW_MS:
        options["start_window_ms"] = window
    if successor_id is not None:
        options["successor_id"] = successor_id
    if replacing_attempt_id is not None:
        options["replacing_attempt_id"] = replacing_attempt_id
    grant = u.policy.admit(actor, workload, remaining_ms, **options)
    if grant is None:
        raise Problem("QuotaUnavailable", 409, "자원 quota가 부족합니다.")
    u.credit_execution.reserve(actor, workload, plan, grant)
    u.workloads.held(workload["id"])
    return grant


def require_batch(workload):
    if workload["coordinator"] != "batch":
        raise Problem("CoordinatorMismatch", 409, "전용 coordinator로 처리해야 하는 작업입니다.")


def release_unissued_serving(u, actor, row, reason):
    """Caller holds tenant Credit guard and deployment lock. Unknown is never refunded."""
    link = u.serving.reservation(row["id"])
    if link is None:
        raise Problem("ServingReservationMissing", 409, "예약 회계 연결을 확인해야 합니다.")
    w = u.workloads.get(actor, link["workload_id"], lock=True)
    if w["attempt_id"] != link["attempt_id"]:
        raise Problem("ServingReservationMismatch", 409, "예약 attempt 연결을 확인해야 합니다.")
    u.policy.lock_reservation(w["attempt_id"])
    if not u.serving.unissued(w):
        if w["desired"] != "Cancel" and w["phase"] != "Finished":
            u.workloads.cancel(w["id"], reason)
        u.policy.unknown(w["attempt_id"])
        u.credit_execution.unknown(w["attempt_id"])
        u.workloads.release_unknown(w["id"])
        row = u.serving.unknown(row["id"])
        u.operations.audit(actor, row["project_id"], "serving.reservation-unknown", row["id"])
        return row
    w = u.workloads.cancel(w["id"], reason)
    u.policy.release(w["attempt_id"])
    u.credit_execution.sync(w, release=True)
    u.workloads.observe(w["id"], w["generation"], True)
    return u.serving.stop(row["id"])


def release_unissued_user(u, actor, row, reason):
    """Caller holds authority, Credit and submission locks; uncertainty retains both holds."""
    # The generic workload stop enum treats policy denial as revoked permission.
    stop_reason = "PermissionRevoked" if reason == "PolicyChanged" else reason
    link = row["reservation"]
    if link is None:
        raise Problem("UserReservationMissing", 409, "예약 회계 연결을 확인해야 합니다.")
    w = u.workloads.get(actor, link["workload_id"], lock=True)
    if str(w["attempt_id"]) != link["attempt_id"]:
        raise Problem("UserReservationMismatch", 409, "예약 attempt 연결을 확인해야 합니다.")
    u.policy.lock_reservation(w["attempt_id"])
    if not u.user_workloads.unissued(w):
        if w["desired"] != "Cancel" and w["phase"] != "Finished":
            u.workloads.cancel(w["id"], stop_reason)
        u.policy.unknown(w["attempt_id"])
        u.credit_execution.unknown(w["attempt_id"])
        u.workloads.release_unknown(w["id"])
        return u.user_workloads.unknown(actor, row["id"])
    w = u.workloads.cancel(w["id"], stop_reason)
    u.policy.release(w["attempt_id"])
    u.credit_execution.sync(w, release=True)
    u.workloads.observe(w["id"], w["generation"], True)
    return u.user_workloads.cancel(actor, row["id"])


def require_dispatchable(workload):
    if workload["coordinator"] not in {"batch", "user-cpu", "user-training"}:
        raise Problem("CoordinatorMismatch", 409, "실행 가능한 coordinator가 필요합니다.")
