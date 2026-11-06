"""Short current-input delegation to an existing release source, not an admin token.

The existing source bearer stays in node custody. Every read rechecks its
issuer, exact source generation, latest immutable delegation, current input and
expiry. No execution/retention/review/accounting capability is delegated.
"""

import hashlib
from datetime import datetime, timedelta
from uuid import UUID, uuid4

from gpu_platform_contracts import incident_pre_native as pre_native_contract
from gpu_platform_contracts.serving_incidents import (
    DRIVER_READ_EVENT,
    DRIVER_SOURCE_READ_PROFILE,
    ServingIncidentDriverDelegateInput,
    pending_authority,
)
from gpu_platform_evidence import digest

from gpu_platform.application.credits import public
from gpu_platform.application.serving_incident_driver import ServingIncidentDriverService
from gpu_platform.application.serving_incident_maintenance import check
from gpu_platform.application.user_serving_recovery import UserServingRecoveryService
from gpu_platform.domain.models import Problem


class ServingIncidentDriverSourceService:
    def __init__(self, uow, *, pre_native=False):
        if type(pre_native) is not bool:
            raise ValueError("InvalidIncidentReader")
        self.uow = uow
        self.pre_native = pre_native
        self.profile = (
            pre_native_contract.READ_PROFILE if pre_native else DRIVER_SOURCE_READ_PROFILE
        )
        self.event = pre_native_contract.READ_EVENT if pre_native else DRIVER_READ_EVENT
        self.purpose = (
            "current-own-node-pre-native-inputs-only"
            if pre_native
            else "current-own-node-driver-inputs-only"
        )
        if pre_native:
            from gpu_platform.application.serving_incident_pre_native import (
                ServingIncidentPreNativeService,
            )

            self.inputs = ServingIncidentPreNativeService.inputs
        else:
            self.inputs = ServingIncidentDriverService.inputs

    def delegate(self, credential, deployment_id, values, revision, key):
        body = ServingIncidentDriverDelegateInput.model_validate(values)
        kind = "pre-native" if self.pre_native else "driver"
        action = f"user-serving.incident-{kind}-delegate:{deployment_id}"
        operation = digest(dict(revision=revision, body=body.model_dump(mode="json")))
        with self.uow() as u:
            actor, d, g, w = UserServingRecoveryService.locked(u, credential, deployment_id)
            cached = u.operations.replay(actor, d["project_id"], action, key, operation)
            if cached is not None:
                return cached  # Historical receipt; source reads still revalidate everything.
            if d["revision"] != revision:
                raise Problem("RevisionMismatch", 412, "배포 revision이 변경되었습니다.")
            inputs = self.inputs(u, d, g, w)
            nodes = [n for n in inputs if n["scope"]["node_uid"] == str(body.node_uid)]
            check(len(nodes) == 1 and nodes[0]["scope"]["plan_sha256"] == body.plan_sha256)
            node = nodes[0]
            principal = u.identity.principal(actor, actor.id)
            now = u.serving_incidents.now()
            response = public(
                dict(
                    id=uuid4(),
                    profile=self.profile,
                    state="SourceReadDelegated",
                    requester_id=actor.id,
                    requester_revision=principal["revision"],
                    deployment_id=d["id"],
                    group_id=g["id"],
                    node_uid=body.node_uid,
                    source_id=node["scope"]["source_id"],
                    source_epoch=node["scope"]["source_epoch"],
                    source_revision=node["scope"]["source_revision"],
                    input_sha256=digest(node),
                    created_at=now,
                    expires_at=now + timedelta(minutes=5),
                    purpose=self.purpose,
                    reason=body.reason,
                    **pending_authority(),
                )
            )
            u.serving_groups.event(g["id"], self.event, response)
            u.operations.audit(
                actor,
                d["project_id"],
                action,
                g["id"],
                dict(
                    delegation_id=response["id"],
                    node_uid=str(body.node_uid),
                    source_id=response["source_id"],
                    input_sha256=response["input_sha256"],
                    reason=body.reason,
                ),
            )
            u.operations.remember(actor, d["project_id"], action, key, operation, response)
            u.commit()
            return response

    def read(self, credential, deployment_id):
        token_hash = hashlib.sha256(credential.encode()).hexdigest()
        with self.uow() as u:
            discovered, delegation = u.serving_incidents.driver_read_context(
                token_hash, deployment_id, pre_native_read=self.pre_native
            )
            # Discovery is never authorization. Follow the original tenant →
            # issuer → credit → deployment/group/workload/reservation order.
            u.serving_incidents.lock_driver_read_tenant(discovered["tenant_id"])
            actor = u.identity.for_admission(
                discovered["tenant_id"], UUID(delegation["requester_id"])
            )
            actor, d, g, w = UserServingRecoveryService.locked_actor(u, actor, deployment_id)
            check(d["project_id"] == discovered["project_id"])
            issuer = u.identity.principal(actor, actor.id)
            check(issuer["revision"] == delegation["requester_revision"])
            latest = u.serving_incidents.driver_read_delegation(
                g["id"], discovered["id"], pre_native_read=self.pre_native
            )
            check(latest is not None and latest["body"] == delegation)
            now = u.serving_incidents.now()
            check(
                datetime.fromisoformat(delegation["created_at"])
                <= now
                < datetime.fromisoformat(delegation["expires_at"])
            )
            # inputs takes the existing source-registration shared advisory
            # locks and source SHARE locks before authenticate's UPDATE lock.
            inputs = self.inputs(u, d, g, w)
            source = u.release_authority.authenticate(token_hash)
            check(
                source["id"] == discovered["id"]
                and source["tenant_id"] == actor.tenant_id
                and source["project_id"] == d["project_id"]
            )
            nodes = [n for n in inputs if n["scope"]["source_id"] == str(source["id"])]
            check(len(nodes) == 1)
            node = nodes[0]
            check(
                node["scope"]["node_uid"] == delegation["node_uid"]
                and str(source["epoch"]) == delegation["source_epoch"]
                and source["revision"] == delegation["source_revision"]
                and digest(node) == delegation["input_sha256"]
            )
            # A slow source/plan lock must not extend the bounded read window.
            check(u.serving_incidents.now() < datetime.fromisoformat(delegation["expires_at"]))
            return dict(
                profile=self.profile,
                delegation=dict(
                    id=delegation["id"],
                    receipt_sha256=digest(delegation),
                    expires_at=delegation["expires_at"],
                ),
                inputs=[node],
                **pending_authority(),
            )
