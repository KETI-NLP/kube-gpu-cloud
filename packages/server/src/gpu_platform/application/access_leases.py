"""Identity-owned approval lifecycle; no Kubernetes credentials or workload effects."""

import hashlib
from collections.abc import Callable

from gpu_platform.application.ports import UnitOfWork
from gpu_platform.application.service import Service
from gpu_platform.domain.models import Actor, Problem


class AccessLeaseService:
    def __init__(self, uow: Callable[[], UnitOfWork]):
        self.uow = uow

    @staticmethod
    def actor(u: UnitOfWork, token: str, write=False) -> Actor:
        return u.identity.authenticate(hashlib.sha256(token.encode()).hexdigest(), exclusive=write)

    def read(self, token, *, lease_id=None, project_id=None, events=False, after=0, limit=50):
        with self.uow() as u:
            actor = self.actor(u, token)
            if lease_id is not None:
                row = u.access_leases.get(actor, lease_id)
                return (
                    u.access_leases.events(lease_id, after, limit)
                    if events
                    else u.access_leases.view(row)
                )
            u.identity.project_exists(actor, project_id)
            # Former members can still inspect/revoke their own lease metadata.
            return u.access_leases.page(actor, project_id, after, limit)

    def request(self, token, values, key):
        with self.uow() as u:
            actor = self.actor(u, token, True)
            if "serving_group_id" in values:
                return self.request_serving(u, actor, values, key)
            agent = u.agents.get(actor, values["agent_id"])
            if str(agent["project_id"]) != values["project_id"]:
                raise Problem("NotFound", 404, "해당 project의 agent가 아닙니다.")
            authority = u.access_leases.authority(actor, agent["project_id"], actor.id)
            scope = u.inventory.get(agent["id"])
            if agent["disabled"]:
                raise Problem("AgentUnavailable", 409, "비활성 agent입니다.")
            if any(
                str(scope[k]) != values[k] for k in ("source_id", "cluster_uid", "namespace_uid")
            ):
                raise Problem("AccessTargetMismatch", 409, "실행 대상 pin이 다릅니다.")
            action = "access.request"
            old = u.identity.admin_replay(actor, action, key, Service.digest(values))
            if old is not None:
                return u.access_leases.view(u.access_leases.get(actor, old["id"]))
            row = u.access_leases.create(actor, scope, agent, authority, values)
            self.record(u, actor, row, action, key, values["reason"])
            result = u.access_leases.view(row)
            u.commit()
            return result

    def request_serving(self, u, actor, values, key):
        u.identity.project_exists(actor, values["project_id"])
        authority = u.access_leases.authority(actor, values["project_id"], actor.id)
        group = u.access_leases.serving_target(actor, values)
        if (
            any(str(group["binding"][k]) != values[k] for k in ("cluster_uid", "namespace_uid"))
            or values["profile"] == "workload-observer"
            and group["owner_id"] != actor.id
        ):
            raise Problem("AccessTargetMismatch", 409, "현재 사용자 LWS 대상 pin이 다릅니다.")
        action = "access.request"
        old = u.identity.admin_replay(actor, action, key, Service.digest(values))
        if old is not None:
            return u.access_leases.view(u.access_leases.get(actor, old["id"]))
        row = u.access_leases.create_serving(actor, group, authority, values)
        self.record(u, actor, row, action, key, values["reason"])
        result = u.access_leases.view(row)
        u.commit()
        return result

    @staticmethod
    def record(u, actor, row, action, key, reason):
        u.identity.admin_remember(actor, action, key, {"id": str(row["id"])})
        u.operations.audit(
            actor,
            row["project_id"],
            action,
            row["id"],
            {
                "lease_id": str(row["id"]),
                "serving_group_id": str(row["serving_group_id"])
                if row.get("serving_group_id")
                else None,
                "serving_lws_uid": str(row["serving_lws_uid"])
                if row.get("serving_lws_uid")
                else None,
                "profile": row["profile"],
                "profile_version": row["profile_version"],
                "revision": row["revision"],
                "reason": reason,
                "revocation_generation": row["revocation_generation"],
            },
        )
        # Caller computes the current projection before releasing the authority lock.

    def change(self, token, lease_id, action, values, revision, key):
        with self.uow() as u:
            actor = self.actor(u, token, True)
            if action in ("approve", "deny"):
                u.identity.require_admin(actor)
            row = u.access_leases.get(actor, lease_id)
            if action == "renew" and row["principal_id"] != actor.id:
                raise Problem("Forbidden", 403, "소유자만 갱신을 요청할 수 있습니다.")
            command = f"access.{action}:{lease_id}"
            old = u.identity.admin_replay(
                actor, command, key, Service.digest({"values": values, "revision": revision})
            )
            if old is not None:
                return u.access_leases.view(row)
            if row["revision"] != revision:
                raise Problem("RevisionMismatch", 412, "lease revision이 변경되었습니다.")
            view = u.access_leases.view(row)
            allowed = {
                "approve": ("Requested",),
                "deny": ("Requested",),
                "renew": ("Requested", "Approved"),
                "revoke": ("Requested", "Approved", "Expired", "Invalidated"),
            }
            if view["effective_state"] not in allowed[action]:
                raise Problem(
                    "AccessLeaseStateConflict", 409, "현재 lease 상태에서는 허용되지 않습니다."
                )
            row = u.access_leases.change(row, actor, action, values)
            self.record(u, actor, row, command, key, values["reason"])
            result = u.access_leases.view(row)
            u.commit()
            return result
