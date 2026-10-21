"""Project original central receipts; never infer Job ownership or physical return."""

from uuid import UUID

from gpu_platform.adapters.postgres.serving_access_targets import current
from gpu_platform.domain.models import Problem


def read(connection, lease, attempt_id):
    group = current(connection, lease)
    if str(group["attempt_id"]) != str(attempt_id):
        raise Problem("NotFound", 404, "승인된 LWS attempt가 아닙니다.")
    receipt = connection.execute(
        "SELECT position,kind,body,created_at FROM control.serving_group_events "
        "WHERE group_id=%s AND kind IN ('CommandReceipt','ObjectUidRecovered') "
        "AND body->>'lws_uid'=%s ORDER BY position LIMIT 1",
        (group["id"], str(group["lws_uid"])),
    ).fetchone()
    observation = connection.execute(
        "SELECT position,kind,body,created_at FROM control.serving_group_events "
        "WHERE group_id=%s AND kind='UidGraphObserved' ORDER BY position DESC LIMIT 1",
        (group["id"],),
    ).fetchone()
    items = []

    def item(resource, uid, event):
        return dict(
            resource=resource,
            object_uid=uid,
            lws_uid=group["lws_uid"],
            group_id=group["id"],
            observation_position=event["position"],
            event_kind=event["kind"],
            received_at=event["created_at"],
        )

    if receipt:
        items.append(item("leaderworkersets", group["lws_uid"], receipt))
    if observation and receipt:
        body = observation["body"]
        pods = body.get("pod_uids")
        if (
            body.get("lws_uid") != str(group["lws_uid"])
            or not isinstance(pods, list)
            or len(pods) > 16
            or any(not isinstance(uid, str) for uid in pods)
            or len(set(pods)) != len(pods)
        ):
            raise Problem("ObjectIdentityConflict", 409, "원래 LWS UID 관측과 다릅니다.")
        try:
            normalized = [UUID(uid) for uid in pods]
            if any(str(uid) != original for uid, original in zip(normalized, pods, strict=True)):
                raise ValueError("canonical UID required")
        except (ValueError, TypeError, AttributeError):
            raise Problem("ObjectIdentityConflict", 409, "Pod UID 관측 형식과 다릅니다.") from None
        items.extend(item("pods", uid, observation) for uid in normalized)
    return dict(
        lease_id=lease["id"],
        lease_revision=lease["revision"],
        attempt_id=group["attempt_id"],
        workload_id=group["workload_id"],
        project_id=lease["project_id"],
        principal_id=lease["principal_id"],
        source_id=None,
        cluster_uid=lease["cluster_uid"],
        namespace=lease["namespace"],
        namespace_uid=lease["namespace_uid"],
        serving_group_id=group["id"],
        serving_lws_uid=group["lws_uid"],
        target_kind="serving-group",
        evidence_state="Recorded" if items else "Unavailable",
        live_observation=False,
        accounting_authority=False,
        items=items,
    )
