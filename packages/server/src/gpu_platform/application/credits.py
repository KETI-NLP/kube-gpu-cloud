import hashlib
from datetime import datetime, timedelta
from decimal import Decimal
from uuid import UUID

from gpu_platform.application.service import Service
from gpu_platform.domain.accounting import resource_request
from gpu_platform.domain.credits import Rate, price_usage, rounded, selected_rates, utc_month
from gpu_platform.domain.execution_window import (
    DEFAULT_START_WINDOW_MS,
    funded_duration,
    require_serving_window,
    start_window,
)
from gpu_platform.domain.models import Problem


def public(value):
    if isinstance(value, dict):
        return {k: public(v) for k, v in value.items()}
    if isinstance(value, (tuple, list)):
        return [public(v) for v in value]
    if isinstance(value, (UUID, Decimal)):
        return str(value)
    if isinstance(value, datetime):
        return value.isoformat()
    return value


class CreditService:
    def __init__(self, uow):
        self.uow = uow

    @staticmethod
    def actor(u, token, write=False):
        actor = u.identity.authenticate(hashlib.sha256(token.encode()).hexdigest(), exclusive=write)
        if write:
            u.identity.require_admin(actor)
        return actor

    @staticmethod
    def project(u, actor, project):
        if actor.policy_admin:
            u.identity.project_exists(actor, project)
        else:
            u.identity.authorize(actor, project, "view")

    def change(self, token, action, target, values, revision, key, kind=None):
        with self.uow() as u:
            actor = self.actor(u, token, write=True)
            if action == "enable":
                target = actor.tenant_id
            if action in {"bind", "grant"}:
                self.project(u, actor, target)
            if action == "budget":
                u.credit_management.scope_exists(actor, kind, target)
            name = f"credit.{action}:{kind}:{target}"
            # Preserve the pre-067 command digest when the new allowance is defaulted.
            digest_values = dict(values)
            if action == "bind" and start_window(values) == DEFAULT_START_WINDOW_MS:
                digest_values.pop("start_window_ms", None)
            digest = Service.digest({"values": digest_values, "revision": revision})
            replay = u.identity.admin_replay(actor, name, key, digest)
            if replay is not None:
                return replay
            if action == "enable":
                result = u.credit_execution.enable(actor, revision, values["reason"])
            elif action == "publish":
                if revision != 0 or u.credit_management.version_exists(actor.tenant_id, target):
                    raise Problem(
                        "RevisionMismatch", 412, "새 가격 version은 revision 0으로 게시합니다."
                    )
                rates = tuple(
                    Rate(
                        r["tier"],
                        r["resource_class"],
                        r["meter"],
                        int(r["basis_quantity"]),
                        int(r["basis_ms"]),
                        int(r["price_microcredits"]),
                    )
                    for r in values["rates"]
                )
                try:
                    result = {
                        **u.credits.publish(
                            actor.tenant_id,
                            target,
                            datetime.fromisoformat(values["effective_at"]),
                            rates,
                        ),
                        "revision": 1,
                    }
                except ValueError:
                    raise Problem("InvalidRate", 422, "가격 row는 유일해야 합니다.") from None
            elif action == "bind":
                _, rates = u.credits.rates(actor.tenant_id, UUID(values["version_id"]))
                selected_rates(rates, values["tier"], values["classes"])
                result = u.credit_management.set_binding(actor, target, kind, revision, values)
            elif action == "grant":
                account = u.credits.account(actor.tenant_id, target)
                result = u.credit_management.grant(actor, account, revision, values)
            elif action == "budget":
                result = u.credit_management.set_budget(
                    actor, kind, target, revision, int(values["limit_microcredits"])
                )
                result["enforced"] = u.credit_execution.mode(actor.tenant_id)["enabled"]
            else:
                raise ValueError("Unknown internal credit command")
            response = public(result)
            u.identity.admin_remember(actor, name, key, response)
            u.operations.audit(
                actor,
                target if action in {"bind", "grant"} else None,
                "credit." + action,
                target,
                {
                    "reason": values["reason"],
                    "revision": response["revision"],
                    "request_hash": digest,
                },
            )
            u.commit()
            return response

    def rates(self, token, project, kind):
        with self.uow() as u:
            u.credit_management.read_snapshot()
            actor = self.actor(u, token)
            self.project(u, actor, project)
            binding = u.credit_management.binding(actor, project, kind)
            if binding is None:
                return {
                    "project_id": project,
                    "kind": kind,
                    "revision": 0,
                    "configured": False,
                    "version_id": None,
                    "tier": None,
                    "classes": None,
                    "cleanup_margin_ms": None,
                    "rates": [],
                    "effective_at": None,
                }
            header, rates = u.credits.rates(actor.tenant_id, binding["version_id"])
            selected = selected_rates(rates, binding["tier"], binding["classes"])
            return public(
                {
                    **binding,
                    "configured": True,
                    "effective_at": header["effective_at"],
                    "rates": [
                        {
                            "meter": r.meter,
                            "resource_class": r.resource_class,
                            "tier": r.tier,
                            "basis_quantity": str(r.basis_quantity),
                            "basis_ms": str(r.basis_ms),
                            "price_microcredits": str(r.price_microcredits),
                        }
                        for r in selected.values()
                    ],
                }
            )

    def budget(self, token, scope, target):
        with self.uow() as u:
            u.credit_management.read_snapshot()
            actor = self.actor(u, token)
            if not actor.policy_admin and (scope != "principal" or target != actor.id):
                raise Problem("NotFound", 404, "조회 가능한 예산 scope가 아닙니다.")
            u.credit_management.scope_exists(actor, scope, target)
            result = u.credit_management.budget(actor, scope, target)
            if result is None:
                start, end = utc_month(u.credit_management.now())
                result = {
                    "id": None,
                    "scope_type": scope,
                    "scope_id": target,
                    "revision": 0,
                    "limit_microcredits": None,
                    "period_start": start,
                    "period_end": end,
                    "materialized": False,
                }
            return public(
                {**result, "enforced": u.credit_execution.mode(actor.tenant_id)["enabled"]}
            )

    def mode(self, token):
        with self.uow() as u:
            actor = self.actor(u, token)
            return public(u.credit_execution.mode(actor.tenant_id))

    def balances(self, token, project):
        with self.uow() as u:
            u.credit_management.read_snapshot()
            actor = self.actor(u, token)
            self.project(u, actor, project)
            full = u.credit_management.manager(actor, project)
            result = u.credit_management.balances(actor, project, full)
            enabled = u.credit_execution.mode(actor.tenant_id)["enabled"]
            result.update(
                enforced=enabled,
                exposure_blocked=False,
                exposure_as_of=None,
                debt_microcredits=None,
                prior_debt_microcredits=u.credit_periods.prior_debt(actor.tenant_id, project)
                if full
                else None,
            )
            if enabled:
                exposure = u.credit_execution.balance(actor, project, full)
                result.update(exposure)
                if full:
                    net = (
                        int(result["unreserved_net_microcredits"])
                        - int(exposure["held_microcredits"])
                        - int(exposure["provisional_microcredits"])
                    )
                    result["available_microcredits"] = (
                        str(max(0, net)) if not exposure["exposure_blocked"] else None
                    )
                    result["debt_microcredits"] = str(max(0, -net))
            return public(result)

    def entries(self, token, project, limit, after):
        with self.uow() as u:
            u.credit_management.read_snapshot()
            actor = self.actor(u, token)
            self.project(u, actor, project)
            return u.credit_management.entries(
                actor, project, u.credit_management.manager(actor, project), limit, after
            )

    def quote(self, token, spec):
        with self.uow() as u:
            u.credit_management.read_snapshot()
            actor = self.actor(u, token)
            project = UUID(spec["project_id"])
            # A quote has exactly the submit authorization and static quota/spec validation.
            u.identity.authorize(actor, project, "submit")
            u.policy.validate(actor, project, spec)
            binding = u.credit_management.binding(actor, project, spec["kind"])
            if binding is None:
                raise Problem("Unpriced", 409, "프로젝트 실행 profile의 가격을 설정해야 합니다.")
            header, rates = u.credits.rates(actor.tenant_id, binding["version_id"])
            now = u.credit_management.now()
            if header["effective_at"] > now:
                raise Problem("Unpriced", 409, "가격 적용 시각 전입니다.")
            window = start_window(binding)
            require_serving_window(spec["kind"], spec["limits"]["max_allocated_ms"], window)
            duration = funded_duration(binding, spec["limits"]["max_allocated_ms"])
            resources = resource_request(spec)
            usage = {m: q * duration for m, q in resources.items()}
            estimate = rounded(
                price_usage(selected_rates(rates, binding["tier"], binding["classes"]), usage)
            )
            start, end = utc_month(now)
            within = now + timedelta(milliseconds=duration) < end
            return public(
                {
                    "project_id": project,
                    "version_id": binding["version_id"],
                    "binding_revision": binding["revision"],
                    "tier": binding["tier"],
                    "estimated_hold_microcredits": str(estimate),
                    "cleanup_margin_ms": binding["cleanup_margin_ms"],
                    "start_window_ms": window,
                    "period_start": start,
                    "period_end": end,
                    "fits_current_period": within,
                    "reason": (
                        "AdmissionRevalidationRequired"
                        if u.credit_execution.mode(actor.tenant_id)["enabled"]
                        else "BudgetEnforcementNotImplemented"
                    )
                    if within
                    else "PeriodBoundary",
                    "binding": False,
                    "enforced": u.credit_execution.mode(actor.tenant_id)["enabled"],
                    "as_of": now,
                    "expires_at": min(now + timedelta(seconds=30), end),
                }
            )
