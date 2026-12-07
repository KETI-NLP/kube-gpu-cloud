"""Audited user-LWS observation pins with current ACL and immutable provenance."""

from uuid import UUID

from gpu_platform.application.credits import CreditService, public
from gpu_platform.application.service import Service
from gpu_platform.domain.models import Problem


class ServingObservationService(CreditService):
    def create(self, credential, deployment_id, values, revision, key):
        with self.uow() as u:
            actor = self.actor(u, credential, write=True)
            deployment = u.serving.get(actor, deployment_id, lock=True)
            self.project(u, actor, deployment["project_id"])
            group = u.serving_groups.get(actor.tenant_id, deployment_id, lock=True)
            source = u.observations.source(actor, UUID(values["source_id"]))
            fingerprint = Service.digest({"values": values, "revision": revision})
            name = f"serving-observation.create:{deployment_id}"
            if deployment["revision"] != revision:
                raise Problem("RevisionMismatch", 412, "배포 revision이 변경되었습니다.")
            if source["revoked"]:
                raise Problem("ServingObservationSourceRevoked", 409, "현재 source가 필요합니다.")
            if (source["tenant_id"], source["project_id"]) != (
                group["tenant_id"],
                group["project_id"],
            ):
                raise Problem(
                    "ServingObservationScopeMismatch", 409, "관측 source 범위가 다릅니다."
                )
            u.observations.source_session(source, UUID(values["session_id"]))
            if group["state"] != "Submitted" or group["lws_uid"] is None:
                raise Problem(
                    "ServingObservationNotReady", 409, "실행 중인 사용자 LWS가 필요합니다."
                )
            previous = u.operations.replay(actor, group["project_id"], name, key, fingerprint)
            if previous is not None:
                return previous
            row = u.serving_observations.create(actor, deployment, group, source, values)
            response = public(u.serving_observations.view(row))
            u.operations.audit(
                actor,
                group["project_id"],
                "serving-observation.create",
                deployment_id,
                {
                    "reason": values["reason"],
                    "link_id": response["id"],
                    "group_id": str(group["id"]),
                    "source_id": values["source_id"],
                },
            )
            u.operations.remember(actor, group["project_id"], name, key, fingerprint, response)
            u.commit()
            return response

    def revoke(self, credential, deployment_id, link_id, reason, revision, key):
        with self.uow() as u:
            actor = self.actor(u, credential, write=True)
            deployment = u.serving.get(actor, deployment_id, lock=True)
            self.project(u, actor, deployment["project_id"])
            group = u.serving_groups.get(actor.tenant_id, deployment_id, lock=True)
            row = u.serving_observations.link(link_id, group["id"])
            fingerprint = Service.digest(
                {"link_id": str(link_id), "reason": reason, "revision": revision}
            )
            name = f"serving-observation.revoke:{deployment_id}:{link_id}"
            previous = u.operations.replay(actor, group["project_id"], name, key, fingerprint)
            if previous is not None:
                return previous
            response = public(u.serving_observations.revoke(actor, row, reason, revision))
            u.operations.audit(
                actor,
                group["project_id"],
                "serving-observation.revoke",
                deployment_id,
                {"reason": reason, "link_id": str(link_id), "group_id": str(group["id"])},
            )
            u.operations.remember(actor, group["project_id"], name, key, fingerprint, response)
            u.commit()
            return response

    def live_candidate(
        self, credential, deployment_id, group_id, lws_uid, rank, pod_uid, container_id, boot_id
    ):
        with self.uow() as u:
            u.credit_management.read_snapshot()
            actor = self.actor(u, credential)
            u.identity.require_admin(actor)
            deployment = u.serving.get(actor, deployment_id)
            self.project(u, actor, deployment["project_id"])
            group = u.serving_groups.get(actor.tenant_id, deployment_id)
            if (
                deployment["profile"] != "user-lws-v1"
                or group["id"] != group_id
                or group["lws_uid"] != lws_uid
                or group["state"] != "Submitted"
            ):
                raise Problem("ServingObservationNotReady", 409, "현재 실행 그룹이 변경되었습니다.")
            return {
                "revision": deployment["revision"],
                "candidate": u.serving_observations.live_link_candidate(
                    group, rank, str(pod_uid), container_id, str(boot_id)
                ),
            }

    def read(self, credential, deployment_id, *, link_id=None, after=None, limit=50):
        with self.uow() as u:
            # Pin source/link/graph/head to one database view, before auth's
            # first query. A new request still rechecks current permissions.
            u.credit_management.read_snapshot()
            actor = self.actor(u, credential)
            deployment = u.serving.get(actor, deployment_id)
            self.project(u, actor, deployment["project_id"])
            group = u.serving_groups.get(actor.tenant_id, deployment_id)
            if link_id is not None:
                row = u.serving_observations.link(link_id, group["id"])
                return public(u.serving_observations.evidence(row))
            return public(u.serving_observations.page(group["id"], after, limit))

    def assess(self, credential, deployment_id):
        with self.uow() as u:
            u.credit_management.read_snapshot()
            actor = self.actor(u, credential)
            deployment = u.serving.get(actor, deployment_id)
            self.project(u, actor, deployment["project_id"])
            group = u.serving_groups.get(actor.tenant_id, deployment_id)
            return public(u.serving_observations.assessment(group))
