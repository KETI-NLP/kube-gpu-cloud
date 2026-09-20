"""Resolve report authority from immutable execution and independently observed ranks."""

from gpu_platform_sdk.user_reporting import CONTRACT, PROFILE, identity

from gpu_platform.domain.models import Problem


def report_contract(conn, agent, attempt, values):
    row = conn.execute(
        "SELECT p.body,r.spec FROM control.user_training_pins p "
        "JOIN control.user_workload_executions e ON e.attempt_id=p.attempt_id "
        "JOIN control.user_workload_revisions r ON r.id=e.submission_id WHERE p.attempt_id=%s",
        (attempt["id"],),
    ).fetchone()
    # Policy hash is pinned in the observation; lookup also binds the submitted revision.
    if (
        not row
        or row["spec"]["reporting"]["mode"] != "sdk-v1"
        or agent["routing"].get("report_profile") != PROFILE
    ):
        raise Problem("UnsupportedReportProfile", 422, "사용자 SDK 보고 capability가 필요합니다.")
    pins = row["body"]
    rank = pins["ranks"][values["rank"]]
    expected = identity(str(attempt["id"]), values["pod_uid"], values["rank"])
    if (
        not rank["job_uid"]
        or rank["pod_uids"] != [values["pod_uid"]]
        or values["id"] != expected["producer_id"]
        or values["boot_id"] != expected["producer_boot_id"]
    ):
        raise Problem("ReportScopeMismatch", 409, "관측된 사용자 rank 신원과 다릅니다.")
    return {
        **CONTRACT,
        **{
            k: pins[k]
            for k in (
                "revision_sha256",
                "policy_sha256",
                "compiled_sha256",
                "configuration_sha256",
                "namespace_uid",
            )
        },
        "job_uid": rank["job_uid"],
        "pod_uid": values["pod_uid"],
    }
