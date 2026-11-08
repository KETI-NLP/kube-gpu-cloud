"""Retain forensic custody in the existing incident journal, never authorize release."""

from uuid import uuid4

from gpu_platform_contracts.incident_custody import (
    EVENT,
    LOST_EVENT,
    LOST_PROFILE,
    IncidentCustodyInput,
)
from gpu_platform_contracts.serving_incidents import pending_authority
from gpu_platform_evidence import canonical, digest

from gpu_platform.application.credits import public
from gpu_platform.application.serving_incidents import ServingIncidentService
from gpu_platform.application.user_serving_recovery import UserServingRecoveryService
from gpu_platform.domain.models import Problem


def require(value):
    if not value:
        raise Problem("IncidentCustodyChanged", 409, "원래 사고·실행·보존 참조를 다시 확인하세요.")


class ServingIncidentCustodyService:
    def __init__(self, uow):
        self.uow = uow

    @staticmethod
    def current(plan, incident, receipt):
        return bool(
            incident
            and receipt
            and receipt["incident_id"] == incident["id"]
            and receipt["request_sha256"] == digest(incident)
            and receipt["plan_sha256"] == incident["plan_sha256"] == plan["plan_sha256"]
        )

    def read(self, credential, deployment_id):
        with self.uow() as u:
            _, d, g, w = UserServingRecoveryService.locked(u, credential, deployment_id)
            row = u.serving_incidents.custody(g["id"])
            receipt = row["body"] if row else None
            incident = u.serving_incidents.latest(g["id"])
            incident = incident["body"] if incident else None
            if u.serving_incidents.resolution(g["id"]) is not None:
                return dict(
                    custody=receipt,
                    target_snapshot_current=False,
                    historical_reference_only=True,
                    artifact_bytes_verified=False,
                    **pending_authority(),
                )
            plan = ServingIncidentService.plan(u, d, g, w)
            return dict(
                custody=receipt,
                target_snapshot_current=self.current(plan, incident, receipt),
                plan_sha256=plan["plan_sha256"],
                historical_reference_only=True,
                artifact_bytes_verified=False,
                **pending_authority(),
            )

    def retain(self, credential, deployment_id, values, revision, key):
        body = IncidentCustodyInput.model_validate(values)
        require(len(canonical(body.model_dump(mode="json"))) <= 65536)
        action = f"user-serving.incident-custody:{deployment_id}"
        operation = digest(dict(revision=revision, body=body.model_dump(mode="json")))
        with self.uow() as u:
            actor, d, g, w = UserServingRecoveryService.locked(u, credential, deployment_id)
            replay = u.operations.replay(actor, d["project_id"], action, key, operation)
            if replay is not None:
                return replay  # Historical references, not current authority or raw-byte proof.
            if d["revision"] != revision:
                raise Problem("RevisionMismatch", 412, "배포 revision이 변경되었습니다.")
            plan = ServingIncidentService.plan(u, d, g, w)
            incident = u.serving_incidents.latest(g["id"])
            require(incident is not None and u.serving_incidents.resolution(g["id"]) is None)
            incident = incident["body"]
            require(
                incident["id"] == str(body.incident_id) and digest(incident) == body.request_sha256
            )
            require(plan["plan_sha256"] == body.plan_sha256 == incident["plan_sha256"])
            require(u.serving_incidents.custody(g["id"]) is None)
            custody = body.custody.model_dump(mode="json")
            target = plan["target"]
            require(all(custody[k] == target[k] for k in ("cluster_uid", "group_id", "attempt_id")))
            require([n["node"] for n in custody["nodes"]] == target["nodes"])
            # A hash reference, empty S1 or claimed exit is NOT independent kernel
            # evidence. Preserve historical boot identities without calling them current.
            response = public(
                dict(
                    id=uuid4(),
                    incident_id=incident["id"],
                    request_sha256=digest(incident),
                    plan_sha256=plan["plan_sha256"],
                    state="ForensicReferencesRetained",
                    actor_id=actor.id,
                    custody=custody,
                    custody_sha256=digest(custody),
                    reason=body.reason,
                    historical_reference_only=True,
                    artifact_bytes_verified=False,
                    **pending_authority(),
                )
            )
            u.serving_groups.event(
                g["id"], LOST_EVENT if custody["profile"] == LOST_PROFILE else EVENT, response
            )
            u.operations.audit(
                actor,
                d["project_id"],
                action,
                g["id"],
                dict(
                    incident_id=incident["id"],
                    custody_id=response["id"],
                    custody_sha256=digest(custody),
                ),
            )
            u.operations.remember(actor, d["project_id"], action, key, operation, response)
            u.commit()
            return response
