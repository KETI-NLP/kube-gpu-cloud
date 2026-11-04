import hashlib
from collections.abc import Callable

from gpu_platform_contracts.principals import PrincipalCreate

from gpu_platform.application.credits import public
from gpu_platform.application.ports import UnitOfWork
from gpu_platform.application.service import Service


class Administration:
    def __init__(self, uow: Callable[[], UnitOfWork]):
        self.uow = uow

    @staticmethod
    def actor(u, token, write=False):
        actor = u.identity.authenticate(hashlib.sha256(token.encode()).hexdigest(), exclusive=write)
        u.identity.require_admin(actor)
        return actor

    def principals(self, token, limit, after):
        with self.uow() as u:
            actor = self.actor(u, token)
            rows = u.identity.principals(actor, limit + 1, after)
            return {
                "items": rows[:limit],
                "next_after_id": str(rows[limit - 1]["id"]) if len(rows) > limit else None,
            }

    def principal(self, token, target):
        with self.uow() as u:
            return u.identity.principal(self.actor(u, token), target)

    def create_principal(self, token, values, key):
        body = PrincipalCreate.model_validate(values)
        action = "principal.create"
        values = body.model_dump(mode="json")
        request = Service.digest(dict(action=action, values=values))
        with self.uow() as u:
            actor = self.actor(u, token, write=True)
            previous = u.identity.admin_replay(actor, action, key, request)
            if previous is not None:
                return previous
            result = public(u.identity.create_principal(actor, body.subject))
            u.identity.admin_remember(actor, action, key, result)
            u.operations.audit(
                actor,
                None,
                action,
                result["id"],
                dict(
                    reason=body.reason,
                    subject=body.subject,
                    revision=result["revision"],
                    credentials_issued=False,
                    external_identity_bound=False,
                    automatic_role_or_membership_grants=False,
                ),
            )
            u.commit()
            return result

    def memberships(self, token, project, limit, after):
        with self.uow() as u:
            rows = u.identity.memberships(self.actor(u, token), project, limit + 1, after)
            return {
                "items": rows[:limit],
                "next_after_id": str(rows[limit - 1]["principal_id"])
                if len(rows) > limit
                else None,
            }

    def change(self, token, target, project, revision, values, key):
        with self.uow() as u:
            actor = self.actor(u, token, write=True)
            action = f"membership:{project}:{target}" if project else f"principal:{target}"
            digest = Service.digest({"action": action, "revision": revision, "values": values})
            previous = u.identity.admin_replay(actor, action, key, digest)
            if previous is not None:
                return previous
            if project:
                result = u.identity.update_membership(actor, project, target, revision, values)
            else:
                result = u.identity.update_principal(actor, target, revision, values)
            response = {
                k: str(v) if k in {"id", "tenant_id", "project_id", "principal_id"} else v
                for k, v in result.items()
            }
            u.identity.admin_remember(actor, action, key, response)
            u.operations.audit(
                actor,
                project,
                "membership.update" if project else "principal.update",
                target,
                {
                    "reason": values["reason"],
                    "revision": response["revision"],
                    **{k: v for k, v in values.items() if k != "reason"},
                },
            )
            u.commit()
            return response

    def audit(self, token, project, target, limit, after):
        with self.uow() as u:
            actor = u.identity.authenticate(hashlib.sha256(token.encode()).hexdigest())
            u.identity.audit_access(actor, project)
            return u.operations.audit_page(actor, project, target, limit, after)

    def events(self, token, workload_id, limit, after):
        with self.uow() as u:
            actor = u.identity.authenticate(hashlib.sha256(token.encode()).hexdigest())
            workload = u.workloads.get(actor, workload_id)
            u.identity.authorize(actor, workload["project_id"], "view")
            return u.operations.audit_page(actor, workload["project_id"], workload_id, limit, after)

    def diagnostics(self, token, workload_id):
        with self.uow() as u:
            actor = u.identity.authenticate(hashlib.sha256(token.encode()).hexdigest())
            workload = u.workloads.get(actor, workload_id)
            u.identity.authorize(actor, workload["project_id"], "view")
            # Serialize with workload mutation while gathering bounded facts.
            workload = u.workloads.get(actor, workload_id, lock=True)
            result = u.workloads.diagnostics(workload)
            revoked = u.identity.workload_revoked(workload)
            reasons = []
            if workload["wait_reason"]:
                reasons.append(workload["wait_reason"])
            if revoked and workload["phase"] != "Finished":
                reasons.append("PermissionRevoked")
            if workload["release_state"] == "ReleaseUnknown":
                reasons.append("ReleaseUnverified")
            if any(result["command_counts"].get(s, 0) for s in ("Ready", "Claimed", "DeadLetter")):
                reasons.append("CommandPending")
            return {
                **result,
                "workload_id": workload_id,
                "phase": workload["phase"],
                "health": workload["health"],
                "release_state": workload["release_state"],
                "stop_reason": workload["stop_reason"],
                "authorization_revoked": revoked,
                "reasons": list(dict.fromkeys(reasons)),
                "time": u.accounting.workload_time(workload),
                "eta": {"state": "unknown", "reason": "EstimatorNotImplemented"},
                "worker_liveness": "unknown",
                "execution_mode": workload["execution_mode"],
                "investigation": u.investigations.get(workload),
                "inventory_links": u.inventory_links.page(actor, workload_id=workload_id, limit=10),
                "credit_wait_detail": workload.get("credit_wait_detail")
                if actor.policy_admin
                else None,
                "credit_hold": public(u.credit_execution.hold(workload["attempt_id"])),
            }
