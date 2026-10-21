"""Existing central group identity, not inventory/source/allocation authority."""

from gpu_platform.domain.models import Problem


def target(connection, tenant, project, group_id, lws_uid=None):
    row = connection.execute(
        "SELECT g.*,d.owner_id,w.submitter_id FROM control.serving_groups g "
        "JOIN control.serving_deployments d ON d.id=g.deployment_id "
        "JOIN control.workloads w ON w.id=g.workload_id "
        "JOIN control.attempts a ON a.id=g.attempt_id AND a.workload_id=w.id "
        "WHERE g.id=%s AND g.tenant_id=%s AND g.project_id=%s "
        "AND d.profile='user-lws-v1' AND w.coordinator='serving-lws' "
        "AND a.agent_id IS NULL AND d.owner_id=w.submitter_id",
        (group_id, tenant, project),
    ).fetchone()
    if not row:
        raise Problem("NotFound", 404, "현재 프로젝트의 사용자 LWS 대상이 없습니다.")
    if row["lws_uid"] is None or (lws_uid is not None and str(row["lws_uid"]) != str(lws_uid)):
        raise Problem("AccessTargetMismatch", 409, "기록된 사용자 LWS 실행 UID가 필요합니다.")
    # Group/binding/LWS UID are immutable. Read-only diagnostics remain possible
    # after admission/scope deadlines and API absence, without releasing anything.
    return row


def current(connection, lease):
    row = target(
        connection,
        lease["tenant_id"],
        lease["project_id"],
        lease["serving_group_id"],
        lease["serving_lws_uid"],
    )
    if any(
        str(row["binding"][k]) != str(lease[k])
        for k in ("cluster_uid", "namespace", "namespace_uid")
    ):
        raise Problem("AccessTargetMismatch", 409, "LWS 대상 namespace pin이 변경되었습니다.")
    if lease["profile"] == "workload-observer" and row["owner_id"] != lease["principal_id"]:
        raise Problem("AccessTargetMismatch", 409, "소유한 LWS 실행이 아닙니다.")
    return row
