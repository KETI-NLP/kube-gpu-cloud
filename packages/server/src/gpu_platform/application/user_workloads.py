"""Durable submissions and nonbinding preflight; cancel also closes safe budget holds."""

import hashlib
from datetime import timedelta

from gpu_platform_contracts.planning import DraftError, canonical, plan_workload, revision_document
from gpu_platform_contracts.workloads import PolicySnapshot, WorkloadSpec

from gpu_platform.application.admission import release_unissued_user
from gpu_platform.application.budget_preview import credit_preview
from gpu_platform.application.credits import public
from gpu_platform.application.service import Service
from gpu_platform.domain.models import Problem


def view(row):
    return public(
        {
            **{
                k: row[k]
                for k in (
                    "id",
                    "position",
                    "project_id",
                    "owner_id",
                    "pool_id",
                    "policy_revision",
                    "revision_sha256",
                    "state",
                    "revision",
                    "created_at",
                    "cancelled_at",
                )
            },
            "plan": row["plan"],
            "execution_enabled": row.get("execution") is not None,
            "execution": row.get("execution"),
            "reservation_created": row.get("reservation") is not None
            or row.get("execution") is not None,
            "reservation_active": (
                row["execution"]["release_state"] != "ReleaseVerified"
                if row.get("execution")
                else row["state"] in {"Reserved", "ReservationUnknown"}
            ),
            "reservation": row.get("reservation"),
            "admission_required": row["state"] == "AwaitingAdmission",
        }
    )


def policy_view(row):
    return public(
        {
            k: row[k]
            for k in (
                "project_id",
                "pool_id",
                "revision",
                "enabled",
                "policy",
                "policy_sha256",
                "created_at",
            )
        }
    )


class UserWorkloadService:
    def __init__(self, uow):
        self.uow = uow

    @staticmethod
    def actor(u, token, exclusive=False):
        return u.identity.authenticate(
            hashlib.sha256(token.encode()).hexdigest(), exclusive=exclusive
        )

    @staticmethod
    def evaluate(u, actor, spec):
        row = u.user_workloads.policy(actor, spec.project_id, spec.resources.pool_id)
        if row is None or not row["enabled"]:
            raise Problem(
                "UserWorkloadPolicyUnavailable", 409, "현재 활성 사용자 작업 정책이 필요합니다."
            )
        try:
            plan = plan_workload(spec, row["policy"], now=u.credit_management.now())
        except DraftError as error:
            raise Problem(error.code, 422, "현재 사용자 작업 정책에 맞지 않습니다.") from None
        return row, plan

    def publish_policy(self, token, values, revision, key):
        policy = PolicySnapshot.model_validate(values["policy"])
        project = policy.project_id
        with self.uow() as u:
            actor = self.actor(u, token, exclusive=True)
            u.identity.require_admin(actor)
            u.identity.project_exists(actor, project)
            action = f"user-policy:{policy.pool_id}"
            digest = Service.digest({"values": values, "revision": revision})
            cached = u.operations.replay(actor, project, action, key, digest)
            if cached is not None:
                return cached
            old = u.user_workloads.policy(actor, project, policy.pool_id)
            if (old["revision"] if old else 0) != revision:
                raise Problem("RevisionMismatch", 412, "정책 revision이 변경되었습니다.")
            if policy.revision != revision + 1 or policy.revision > 2**63 - 1:
                raise Problem("PolicyRevisionMismatch", 422, "다음 정책 revision을 명시하세요.")
            if values["enabled"] and policy.expires_at <= u.credit_management.now():
                raise Problem("PolicyExpired", 422, "활성 정책은 미래 만료 시각이 필요합니다.")
            document = policy.model_dump(mode="json")
            row = u.user_workloads.publish(
                actor, document, values["enabled"], hashlib.sha256(canonical(document)).hexdigest()
            )
            response = policy_view(row)
            u.operations.remember(actor, project, action, key, digest, response)
            u.operations.audit(
                actor,
                project,
                "user-policy.publish",
                project,
                {
                    "pool_id": str(policy.pool_id),
                    "revision": policy.revision,
                    "enabled": values["enabled"],
                    "reason": values["reason"],
                },
            )
            u.commit()
            return response

    def policy(self, token, project, pool):
        with self.uow() as u:
            actor = self.actor(u, token)
            if actor.policy_admin:
                u.identity.project_exists(actor, project)
            else:
                u.identity.authorize(actor, project, "view")
            row = u.user_workloads.policy(actor, project, pool)
            if row is None:
                raise Problem("NotFound", 404, "등록된 사용자 작업 정책이 없습니다.")
            return policy_view(row)

    def submit(self, token, values, key):
        spec = WorkloadSpec.model_validate(values)
        document = revision_document(spec)
        with self.uow() as u:
            actor = self.actor(u, token)
            u.identity.authorize(actor, spec.project_id, "submit")
            digest = Service.digest(document)
            cached = u.operations.replay(
                actor, spec.project_id, "user-workload.submit", key, digest
            )
            if cached is not None:
                # This is the receipt for a prior write, never renewed execution permission.
                return cached
            policy, plan = self.evaluate(u, actor, spec)
            row = u.user_workloads.create(actor, document, plan, policy["revision"])
            response = view(row)
            u.operations.remember(
                actor, spec.project_id, "user-workload.submit", key, digest, response
            )
            u.operations.audit(
                actor,
                spec.project_id,
                "user-workload.submit",
                row["id"],
                {"revision_sha256": plan["revision_sha256"], "policy_revision": policy["revision"]},
            )
            u.commit()
            return response

    def get(self, token, identity, raw=False):
        with self.uow() as u:
            actor = self.actor(u, token)
            row = u.user_workloads.get(actor, identity)
            u.identity.authorize(
                actor, row["project_id"], "cancel" if raw else "view", row["owner_id"]
            )
            if raw:
                return {
                    "id": str(row["id"]),
                    "revision_sha256": row["revision_sha256"],
                    "spec": row["spec"],
                }
            return view(row)

    def page(self, token, project, after, limit):
        with self.uow() as u:
            actor = self.actor(u, token)
            u.identity.authorize(actor, project, "view")
            rows = u.user_workloads.page(actor, project, after, limit + 1)
            return {
                "items": [view(row) for row in rows[:limit]],
                "next_after_position": rows[limit - 1]["position"] if len(rows) > limit else None,
            }

    def cancel(self, token, identity, revision, reason, key):
        with self.uow() as u:
            actor = self.actor(u, token)
            row = u.user_workloads.get(actor, identity)
            project = row["project_id"]
            u.identity.authorize(actor, project, "cancel", row["owner_id"])
            u.credit_execution.lock(actor.tenant_id)
            action = f"user-workload.cancel:{identity}"
            digest = Service.digest({"revision": revision, "reason": reason})
            cached = u.operations.replay(actor, project, action, key, digest)
            if cached is not None:
                return cached
            row = u.user_workloads.get(actor, identity, lock=True)
            if row["revision"] != revision:
                raise Problem("RevisionMismatch", 412, "작업 revision이 변경되었습니다.")
            if row["state"] not in {"AwaitingAdmission", "Reserved", "ExecutionRequested"}:
                raise Problem(
                    "AlreadyCancelled"
                    if row["state"] == "Cancelled"
                    else "UserWorkloadNotCancellable",
                    409,
                    "취소 또는 미확정 상태를 확인하세요.",
                )
            if row["state"] == "ExecutionRequested":
                w = u.workloads.get(actor, row["execution"]["workload_id"], lock=True)
                if w["phase"] == "Finished" or w["desired"] == "Cancel":
                    raise Problem(
                        "UserExecutionAlreadyStopping", 409, "종료 또는 중지 중인 작업입니다."
                    )
                w = u.workloads.cancel(w["id"])
                u.operations.create(
                    actor, project, w["id"], w["attempt_id"], "Stop", w["generation"]
                )
                row = u.user_workloads.execution_changed(actor, identity)
            elif row["state"] == "Reserved":
                row = release_unissued_user(u, actor, row, "Cancelled")
            else:
                row = u.user_workloads.cancel(actor, identity)
            response = view(row)
            u.operations.remember(actor, project, action, key, digest, response)
            u.operations.audit(actor, project, "user-workload.cancel", identity, {"reason": reason})
            u.commit()
            return response

    def preflight(self, token, identity):
        with self.uow() as u:
            u.credit_management.read_snapshot()
            actor = self.actor(u, token)
            row = u.user_workloads.get(actor, identity)
            u.identity.authorize(actor, row["project_id"], "cancel", row["owner_id"])
            owner = u.identity.for_admission(actor.tenant_id, row["owner_id"])
            u.identity.authorize(owner, row["project_id"], "submit")
            if row["state"] != "AwaitingAdmission":
                raise Problem(
                    "AlreadyCancelled"
                    if row["state"] == "Cancelled"
                    else "UserWorkloadNotAwaitingAdmission",
                    409,
                    "미예약 작업만 점검할 수 있습니다.",
                )
            if u.identity.workload_revoked({**row, "submitter_id": row["owner_id"]}):
                raise Problem("PermissionRevoked", 403, "제출 후 권한 철회가 기록되었습니다.")
            spec = WorkloadSpec.model_validate(row["spec"])
            policy, _ = self.evaluate(u, owner, spec)
            now = u.credit_management.now()
            resources = spec.resources.model_dump(mode="json")
            legacy_request = {
                "resources": resources,
                "limits": {"max_allocated_ms": spec.max_allocated_seconds * 1000},
            }
            quota: dict = {"fits": False, "reason": None}
            try:
                buckets = u.policy.scopes(owner, row["project_id"], legacy_request)
                request = u.policy.check_caps(buckets, legacy_request)
                quota["fits"] = all(
                    b["reserved_" + meter] + quantity <= b[meter + "_cap"]
                    for b in buckets
                    for meter, quantity in request.items()
                )
                quota["reason"] = None if quota["fits"] else "QuotaCapacityUnavailable"
            except Problem as error:
                if error.code not in {
                    "UnsupportedPool",
                    "MissingQuotaPolicy",
                    "QuotaRequestTooLarge",
                    "TimeLimitExceeded",
                }:
                    raise
                quota["reason"] = error.code
            kind = {
                "container-v1": "user-container",
                "torchrun-v1": "user-torchrun",
                "lws-v1": "user-lws",
            }[spec.adapter]
            credit = credit_preview(
                u,
                owner,
                row["project_id"],
                resources,
                spec.resources.nodes,
                spec.max_allocated_seconds,
                kind,
                now,
            )
            return public(
                {
                    "submission_id": row["id"],
                    "revision": row["revision"],
                    "revision_sha256": row["revision_sha256"],
                    "policy_revision": policy["revision"],
                    "as_of": now,
                    "expires_at": min(
                        now + timedelta(seconds=30),
                        PolicySnapshot.model_validate(policy["policy"]).expires_at,
                        credit.get("expires_at", now + timedelta(seconds=30)),
                    ),
                    "quota": quota,
                    "credit": credit,
                    "known_policy_checks_pass": bool(quota["fits"] and credit["fits"]),
                    "execution_enabled": False,
                    "reservation_created": False,
                    "admission_ready": False,
                    "eta": {"state": "unknown", "reason": "NoRuntimeReports"},
                    "remaining_checks": [
                        "AuthenticatedLiveReferenceBindings",
                        "ImageAndRuntimeCapability",
                        "AtomicQuotaCreditAdmission",
                        "DurableDispatchDeadlineAndAllRankRelease",
                    ],
                }
            )
