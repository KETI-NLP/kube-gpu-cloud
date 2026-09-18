"""Authorized serving plans, durable drafts, and nonbinding admission assessment."""

import hashlib
from datetime import timedelta
from uuid import UUID

from gpu_platform.application.admission import release_unissued_serving
from gpu_platform.application.credits import public
from gpu_platform.application.service import Service
from gpu_platform.domain.credits import price_usage, rounded, selected_rates, utc_month
from gpu_platform.domain.models import Problem
from gpu_platform.domain.serving import plan


class ServingPlans:
    def __init__(self, uow):
        self.uow = uow

    def validate(self, credential, project, seconds):
        with self.uow() as u:
            actor = u.identity.authenticate(hashlib.sha256(credential.encode()).hexdigest())
            u.identity.authorize(actor, project, "submit")
            return plan(project, seconds)


def draft_view(row):
    return public(
        {
            **row,
            "execution_enabled": False,
            "reservation_created": row.get("reservation_created", False),
            "reservation_active": row["state"] not in {"Draft", "Stopped"},
            "endpoint": None,
        }
    )


class ServingDeployments:
    def __init__(self, uow):
        self.uow = uow

    @staticmethod
    def actor(u, credential):
        return u.identity.authenticate(hashlib.sha256(credential.encode()).hexdigest())

    def create(self, credential, values, key):
        with self.uow() as u:
            actor = self.actor(u, credential)
            project = UUID(values["project_id"])
            u.identity.authorize(actor, project, "submit")
            digest = Service.digest(values)
            previous = u.operations.replay(actor, project, "serving.create", key, digest)
            if previous is not None:
                return previous
            pinned = plan(project, values["max_allocated_seconds"])
            row = u.serving.create(actor, values, pinned)
            response = draft_view(row)
            u.operations.remember(actor, project, "serving.create", key, digest, response)
            u.operations.audit(
                actor,
                project,
                "serving.create",
                row["id"],
                {"profile": row["profile"], "revision": row["revision"]},
            )
            u.commit()
            return response

    def get(self, credential, deployment_id):
        with self.uow() as u:
            actor = self.actor(u, credential)
            row = u.serving.get(actor, deployment_id)
            u.identity.authorize(actor, row["project_id"], "view")
            return draft_view(row)

    def page(self, credential, project, after, limit):
        with self.uow() as u:
            actor = self.actor(u, credential)
            u.identity.authorize(actor, project, "view")
            rows = u.serving.page(actor, project, after, limit + 1)
            return {
                "items": [draft_view(r) for r in rows[:limit]],
                "next_after_position": rows[limit - 1]["position"] if len(rows) > limit else None,
            }

    def stop(self, credential, deployment_id, revision, reason, key):
        with self.uow() as u:
            actor = self.actor(u, credential)
            row = u.serving.get(actor, deployment_id)
            project = row["project_id"]
            u.identity.authorize(actor, project, "cancel", row["owner_id"])
            u.credit_execution.lock(actor.tenant_id)
            action = f"serving.stop:{deployment_id}"
            digest = Service.digest({"revision": revision, "reason": reason})
            previous = u.operations.replay(actor, project, action, key, digest)
            if previous is not None:
                return previous
            row = u.serving.get(actor, deployment_id, lock=True)
            if row["revision"] != revision:
                raise Problem("RevisionMismatch", 412, "배포 revision이 변경되었습니다.")
            if row["state"] == "ReservationUnknown":
                raise Problem(
                    "ServingReleaseUnverified", 409, "미확정 예약의 반환 증거가 필요합니다."
                )
            if row["state"] == "Stopped":
                raise Problem("AlreadyStopped", 409, "이미 중지된 배포입니다.")
            if row["state"] in {"ExecutionPending", "Submitted", "Stopping", "ExecutionUnknown"}:
                from gpu_platform.application.serving_groups import stop_group

                row = stop_group(u, actor, row)
            else:
                row = (
                    release_unissued_serving(u, actor, row, "Cancelled")
                    if row["state"] == "Reserved"
                    else u.serving.stop(deployment_id)
                )
            response = draft_view(row)
            u.operations.remember(actor, project, action, key, digest, response)
            u.operations.audit(
                actor,
                project,
                "serving.stop" if row["state"] == "Stopped" else "serving.stop-unverified",
                deployment_id,
                {"reason": reason, "revision": row["revision"]},
            )
            u.commit()
            return response

    def preflight(self, credential, deployment_id):
        with self.uow() as u:
            u.credit_management.read_snapshot()
            actor = self.actor(u, credential)
            row = u.serving.get(actor, deployment_id)
            # Budget eligibility concerns the owner; only owner/project manager can inspect it.
            u.identity.authorize(actor, row["project_id"], "cancel", row["owner_id"])
            owner = u.identity.for_admission(actor.tenant_id, row["owner_id"])
            u.identity.authorize(owner, row["project_id"], "submit")
            if row["state"] != "Draft":
                raise Problem(
                    "AlreadyStopped" if row["state"] == "Stopped" else "ServingNotDraft",
                    409,
                    "초안 상태에서만 사전 점검할 수 있습니다.",
                )
            now = u.credit_management.now()
            spec = {
                "resources": {
                    **row["plan"]["resources"],
                    "nodes": row["plan"]["resources"]["nodes_per_group"],
                    "pool_id": str(row["pool_id"]),
                },
                "limits": {"max_allocated_ms": row["max_allocated_seconds"] * 1000},
            }
            quota: dict = {"fits": False, "reason": None}
            try:
                buckets = u.policy.scopes(owner, row["project_id"], spec)
                request = u.policy.check_caps(buckets, spec)
                quota["fits"] = all(
                    b["reserved_" + m] + q <= b[m + "_cap"]
                    for b in buckets
                    for m, q in request.items()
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
            credit = self.credit_preview(u, owner, row, now)
            return public(
                {
                    "deployment_id": row["id"],
                    "revision": row["revision"],
                    "owner_id": row["owner_id"],
                    "as_of": now,
                    "expires_at": credit.get("expires_at", now + timedelta(seconds=30)),
                    "quota": quota,
                    "credit": credit,
                    "known_policy_checks_pass": bool(quota["fits"] and credit["fits"]),
                    "admission_ready": False,
                    "reservation_created": False,
                    "execution_enabled": False,
                    "remaining_checks": [
                        "CurrentClusterAndNodeIdentity",
                        "ImageAndModelCapacity",
                        "DistributedEngineCompatibility",
                        "AtomicQuotaAndCreditAdmission",
                        "DurableGroupDeadlineAndRelease",
                        "AuthenticatedInferenceGateway",
                    ],
                }
            )

    @staticmethod
    def credit_preview(u, actor, row, now):
        enabled = u.credit_execution.mode(actor.tenant_id)["enabled"]
        result = {
            "fits": False,
            "enforced": enabled,
            "binding": False,
            "estimated_hold_microcredits": None,
            "reason": "Unpriced",
        }
        binding = u.credit_management.binding(actor, row["project_id"], "serving-lws")
        if binding is None:
            return result
        header, rates = u.credits.rates(actor.tenant_id, binding["version_id"])
        if header["effective_at"] > now:
            return result
        resources = row["plan"]["resources"]
        count = resources["replica_groups"] * resources["nodes_per_group"]
        duration = row["max_allocated_seconds"] * 1000 + binding["cleanup_margin_ms"]
        quantities = {
            "gpu": count * resources["gpu_per_node"],
            "cpu": count * resources["cpu_millicores_per_node"],
            "memory": count * resources["memory_bytes_per_node"],
        }
        needed = rounded(
            price_usage(
                selected_rates(rates, binding["tier"], binding["classes"]),
                {m: q * duration for m, q in quantities.items()},
            )
        )
        start, end = utc_month(now)
        capacity = u.serving.credit_capacity(actor, row["project_id"], needed, start)
        within = now + timedelta(milliseconds=duration + 30000) < end
        reasons = []
        if not enabled:
            reasons.append("CreditEnforcementDisabled")
        if not within:
            reasons.append("PeriodBoundary")
        if capacity["exposure_blocked"]:
            reasons.append("CreditExposureUncertain")
        if not capacity["account_fits"]:
            reasons.append("CreditInsufficient")
        if any(not s["configured"] for s in capacity["scopes"]):
            reasons.append("CreditConfigurationMissing")
        if any(s["fits"] is False for s in capacity["scopes"]):
            reasons.append("BudgetExceeded")
        return {
            **result,
            **capacity,
            "fits": not reasons,
            "reason": reasons[0] if reasons else "AdmissionRevalidationRequired",
            "reasons": reasons,
            "estimated_hold_microcredits": str(needed),
            "version_id": str(binding["version_id"]),
            "binding_revision": binding["revision"],
            "cleanup_margin_ms": binding["cleanup_margin_ms"],
            "start_window_ms": 30000,
            "period_start": start,
            "period_end": end,
            "fits_current_period": within,
            "expires_at": min(now + timedelta(seconds=30), end),
        }
