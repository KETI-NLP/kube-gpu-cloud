"""Quota/Credit preparation. User-profile reservation is public; activation stays gated."""

from gpu_platform_contracts.user_serving import PROFILE

from gpu_platform.application.admission import release_unissued_serving, reserve_resources
from gpu_platform.application.service import Service
from gpu_platform.application.serving import ServingDeployments, draft_view
from gpu_platform.domain.models import Actor, Problem
from gpu_platform.domain.serving import plan


class ServingReservations:
    def __init__(self, uow):
        self.uow = uow

    def reserve(self, credential, deployment_id, revision, key):
        with self.uow() as u:
            actor = ServingDeployments.actor(u, credential)
            row = u.serving.get(actor, deployment_id)
            u.identity.authorize(actor, row["project_id"], "cancel", row["owner_id"])
            owner = u.identity.for_admission(actor.tenant_id, row["owner_id"])
            u.identity.authorize(owner, row["project_id"], "submit")
            u.credit_execution.lock(actor.tenant_id)
            action = f"serving.reserve:{deployment_id}"
            digest = Service.digest({"revision": revision})
            previous = u.operations.replay(actor, row["project_id"], action, key, digest)
            if previous is not None:
                return (
                    draft_view(u.serving.get(actor, deployment_id))
                    if row["profile"] == PROFILE
                    else previous
                )
            row = u.serving.get(actor, deployment_id, lock=True)
            if row["revision"] != revision:
                raise Problem("RevisionMismatch", 412, "배포 revision이 변경되었습니다.")
            if row["state"] != "Draft":
                raise Problem("ServingNotDraft", 409, "초안만 예약할 수 있습니다.")
            if row["profile"] == PROFILE:
                from gpu_platform.application.user_serving import current_intent

                current_intent(u, owner, row)
            elif row["plan"] != plan(row["project_id"], row["max_allocated_seconds"]):
                raise Problem("ServingPlanChanged", 409, "지원되는 고정 계획과 다릅니다.")
            if not u.credit_execution.mode(actor.tenant_id)["enabled"]:
                raise Problem("CreditEnforcementDisabled", 409, "Credit 집행 설정이 필요합니다.")
            resource = row["plan"]["resources"]
            spec = {
                "project_id": str(row["project_id"]),
                "kind": "user-lws" if row["profile"] == PROFILE else "serving-lws",
                "serving_plan": row["plan"],
                "resources": {
                    "nodes": resource["replica_groups"] * resource["nodes_per_group"],
                    "pool_id": str(row["pool_id"]),
                    **{
                        k: resource[k]
                        for k in (
                            "gpu_per_node",
                            "cpu_millicores_per_node",
                            "memory_bytes_per_node",
                        )
                    },
                },
                "limits": {"max_allocated_ms": row["max_allocated_seconds"] * 1000},
            }
            wid, _ = u.workloads.create(owner, spec, coordinator="serving-reservation")
            w = u.workloads.get(owner, wid, lock=True)
            grant = reserve_resources(
                u,
                owner,
                w,
                spec["limits"]["max_allocated_ms"],
                successor_id=row["id"] if row["profile"] == PROFILE else None,
            )
            row = u.serving.reserve(row, w, grant)
            response = draft_view(row)
            u.operations.remember(actor, row["project_id"], action, key, digest, response)
            u.operations.audit(
                actor,
                row["project_id"],
                "serving.reserve",
                row["id"],
                {
                    "workload_id": str(wid),
                    "grant_id": grant["grant_id"],
                    "dispatch_enabled": False,
                },
            )
            u.commit()
            return response

    def reconcile(self, limit=50):
        """Release expired/revoked *unissued* reservations without the owner's credential."""
        if not 1 <= limit <= 200:
            raise ValueError("limit must be 1..200")
        with self.uow() as u:
            rows = u.serving.pending_reservations(limit)
        changed = 0
        for candidate in rows:
            with self.uow() as u:
                actor = Actor(candidate["tenant_id"], candidate["owner_id"], "serving-reservations")
                # Lock authority before Credit, then deployment/workload/buckets.
                revoked = False
                try:
                    owner = u.identity.for_admission(actor.tenant_id, actor.id)
                    u.identity.authorize(owner, candidate["project_id"], "submit")
                except Problem as error:
                    if error.code not in {"PermissionRevoked", "NotFound"}:
                        raise
                    revoked = True
                u.credit_execution.lock(actor.tenant_id)
                row = u.serving.get(actor, candidate["id"], lock=True)
                if row["state"] != "Reserved":
                    continue
                if not revoked:
                    from gpu_platform.application.user_serving import user_intent_revoked

                    revoked = user_intent_revoked(u, owner, row)
                link = u.serving.reservation(row["id"])
                w = u.workloads.get(actor, link["workload_id"], lock=True)
                revoked = revoked or u.identity.workload_revoked(w)
                if not revoked and link["expires_at"] > u.credit_management.now():
                    continue
                reason = "PermissionRevoked" if revoked else "StartWindowExpired"
                row = release_unissued_serving(u, actor, row, reason)
                u.operations.audit(
                    actor,
                    row["project_id"],
                    "serving.reservation-reconcile",
                    row["id"],
                    {"reason": reason, "state": row["state"]},
                )
                u.commit()
                changed += 1
        return changed
