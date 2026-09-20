"""Atomic budget preparation for user programs. This cannot authorize runtime execution."""

from datetime import datetime

from gpu_platform_contracts.workloads import PolicySnapshot, WorkloadSpec

from gpu_platform.application.admission import release_unissued_user, reserve_resources
from gpu_platform.application.service import Service
from gpu_platform.application.user_workloads import UserWorkloadService, view
from gpu_platform.domain.models import Actor, Problem


class UserReservations:
    def __init__(self, uow):
        self.uow = uow
        self.after = 0

    def reserve(self, token, identity, revision, key):
        with self.uow() as u:
            actor = UserWorkloadService.actor(u, token)
            row = u.user_workloads.get(actor, identity)
            project = row["project_id"]
            u.identity.authorize(actor, project, "cancel", row["owner_id"])
            owner = u.identity.for_admission(actor.tenant_id, row["owner_id"])
            u.identity.authorize(owner, project, "submit")
            u.credit_execution.lock(actor.tenant_id)
            action = f"user-workload.reserve:{identity}"
            digest = Service.digest({"revision": revision})
            previous = u.operations.replay(actor, project, action, key, digest)
            if previous is not None:
                return previous  # Historical receipt only; never renews a hold or deadline.
            row = u.user_workloads.get(actor, identity, lock=True)
            if row["revision"] != revision:
                raise Problem("RevisionMismatch", 412, "작업 revision이 변경되었습니다.")
            if row["state"] != "AwaitingAdmission":
                raise Problem(
                    "UserWorkloadNotAwaitingAdmission", 409, "미예약 작업만 예약할 수 있습니다."
                )
            if u.identity.workload_revoked({**row, "submitter_id": row["owner_id"]}):
                raise Problem("PermissionRevoked", 403, "제출 후 권한 철회가 기록되었습니다.")
            spec = WorkloadSpec.model_validate(row["spec"])
            policy, _ = UserWorkloadService.evaluate(u, owner, spec)
            if not u.credit_execution.mode(actor.tenant_id)["enabled"]:
                raise Problem("CreditEnforcementDisabled", 409, "Credit 집행 설정이 필요합니다.")
            accounting = {
                "project_id": str(project),
                "kind": {
                    "container-v1": "user-container",
                    "torchrun-v1": "user-torchrun",
                    "lws-v1": "user-lws",
                }[spec.adapter],
                "submission_id": str(identity),
                "revision_sha256": row["revision_sha256"],
                "policy_sha256": policy["policy_sha256"],
                "resources": spec.resources.model_dump(mode="json"),
                "limits": {"max_allocated_ms": spec.max_allocated_seconds * 1000},
            }
            wid, _ = u.workloads.create(owner, accounting, coordinator="user-reservation")
            w = u.workloads.get(owner, wid, lock=True)
            grant = reserve_resources(u, owner, w, accounting["limits"]["max_allocated_ms"])
            if (
                datetime.fromisoformat(grant["start_before"])
                > PolicySnapshot.model_validate(policy["policy"]).expires_at
            ):
                raise Problem(
                    "PolicyWindowTooShort", 409, "예약 유효기간을 포함하는 정책이 필요합니다."
                )
            row = u.user_workloads.reserve(actor, row, w, grant, policy)
            response = view(row)
            u.operations.remember(actor, project, action, key, digest, response)
            u.operations.audit(
                actor,
                project,
                "user-workload.reserve",
                identity,
                {
                    "workload_id": str(wid),
                    "policy_revision": policy["revision"],
                    "grant_id": grant["grant_id"],
                    "execution_enabled": False,
                },
            )
            u.commit()
            return response

    def reconcile(self, limit=50):
        """Bounded rotating scan; restart safely rescans, never extends the original window."""
        if not 1 <= limit <= 200:
            raise ValueError("limit must be 1..200")
        with self.uow() as u:
            rows = u.user_workloads.pending_reservations(self.after, limit)
        changed = 0
        for candidate in rows:
            with self.uow() as u:
                actor = Actor(candidate["tenant_id"], candidate["owner_id"], "user-reservations")
                revoked = False
                try:
                    owner = u.identity.for_admission(actor.tenant_id, actor.id)
                    u.identity.authorize(owner, candidate["project_id"], "submit")
                except Problem as error:
                    if error.code not in {"PermissionRevoked", "NotFound"}:
                        raise
                    revoked = True
                u.credit_execution.lock(actor.tenant_id)
                row = u.user_workloads.get(actor, candidate["id"], lock=True)
                if row["state"] == "Reserved":
                    revoked = revoked or u.identity.workload_revoked(
                        {**row, "submitter_id": row["owner_id"]}
                    )
                    policy_invalid = False
                    try:
                        UserWorkloadService.evaluate(
                            u, actor, WorkloadSpec.model_validate(row["spec"])
                        )
                    except Problem as error:
                        if error.status not in {409, 422}:
                            raise
                        policy_invalid = True
                    expired = (
                        datetime.fromisoformat(row["reservation"]["expires_at"])
                        <= u.credit_management.now()
                    )
                    if revoked or policy_invalid or expired:
                        reason = (
                            "PermissionRevoked"
                            if revoked
                            else "PolicyChanged"
                            if policy_invalid
                            else "StartWindowExpired"
                        )
                        row = release_unissued_user(u, actor, row, reason)
                        u.operations.audit(
                            actor,
                            row["project_id"],
                            "user-workload.reservation-reconcile",
                            row["id"],
                            {"reason": reason, "state": row["state"]},
                        )
                        u.commit()
                        changed += 1
            self.after = candidate["position"]
        if len(rows) < limit:
            self.after = 0
        return changed
