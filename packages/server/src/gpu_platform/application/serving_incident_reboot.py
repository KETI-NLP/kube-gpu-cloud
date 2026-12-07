"""One central consumption per maintenance/node; lost replies never regrant."""

import hashlib
import hmac
import secrets
from datetime import UTC, timedelta
from uuid import uuid4

from gpu_platform_contracts.serving_incidents import (
    ServingIncidentRebootCheckInput,
    ServingIncidentRebootInput,
    ServingIncidentRebootRevokeInput,
    pending_authority,
)
from gpu_platform_evidence import canonical, digest
from gpu_platform_evidence import incident_maintenance as maintenance
from gpu_platform_evidence import incident_reboot as contract

from gpu_platform.application.credits import public
from gpu_platform.application.serving_incident_maintenance import (
    ServingIncidentMaintenanceService,
    check,
)
from gpu_platform.application.serving_incidents import ServingIncidentService
from gpu_platform.application.user_serving_recovery import UserServingRecoveryService
from gpu_platform.domain.models import Problem


class ServingIncidentRebootService:
    def __init__(self, uow):
        self.uow = uow

    @staticmethod
    def current(u, deployment, group, workload, expected=None):
        check(u.serving_incidents.resolution(group["id"]) is None)
        row = u.serving_incidents.maintenance(group["id"])
        check(row is not None and row["body"]["state"] == "Prepared")
        receipt = row["body"]
        plan = ServingIncidentService.plan(u, deployment, group, workload)
        check(ServingIncidentMaintenanceService.current(plan, receipt))
        if expected is not None:
            check(expected["maintenance_id"] == receipt["id"])
            check(expected["maintenance_sha256"] == digest(receipt))
            check(expected["plan_sha256"] == plan["plan_sha256"])
        return receipt, plan

    def read(self, credential, deployment_id, node_uid):
        with self.uow() as u:
            actor, deployment, group, workload = UserServingRecoveryService.locked(
                u, credential, deployment_id
            )
            row = u.serving_incidents.reboot(group["id"], node_uid)
            command = row["body"] if row else None
            return dict(
                command=command,
                revoked=bool(
                    command and u.serving_incidents.reboot_revoked(group["id"], command["id"])
                ),
                ticket_issued=False,
                dispatch_authorized=False,
                **pending_authority(),
            )

    def consume(self, credential, deployment_id, values, revision, key):
        body = ServingIncidentRebootInput.model_validate(values)
        check(len(canonical(values)) <= maintenance.MAX_BYTES + 4096)
        action = f"user-serving.incident-reboot-consume:{deployment_id}"
        operation = digest(dict(revision=revision, body=body.model_dump(mode="json")))
        with self.uow() as u:
            actor, deployment, group, workload = UserServingRecoveryService.locked(
                u, credential, deployment_id
            )
            cached = u.operations.replay(actor, deployment["project_id"], action, key, operation)
            if cached is not None:
                # Receipt is idempotent; transient execution ticket is NOT.
                return dict(
                    command=cached,
                    ticket=None,
                    ticket_issued=False,
                    nonce=str(body.nonce),
                    request_sha256=digest(body.model_dump(mode="json")),
                )
            check(deployment["revision"] == revision)
            receipt, plan = self.current(u, deployment, group, workload)
            check(
                receipt["id"] == str(body.maintenance_id) and digest(receipt) == body.receipt_sha256
            )
            check(receipt["impact_sha256"] == body.impact_sha256)
            nodes = [
                node
                for node in receipt["nodes"]
                if node["before"]["scope"]["node_uid"] == str(body.node_uid)
            ]
            check(len(nodes) == 1)
            node = nodes[0]
            journal = body.journal
            state = ServingIncidentMaintenanceService.journal(
                journal, node["before"]["scope"], node["public_key"], 2
            )
            check(journal["records"][:1] == node["before"]["records"])
            check(
                state["dispatch"]
                == dict(
                    maintenance_id=receipt["id"],
                    receipt_sha256=digest(receipt),
                    before_head=node["before_head"],
                )
            )
            if u.serving_incidents.reboot(group["id"], body.node_uid) is not None:
                raise Problem(
                    "ServingIncidentRebootAlreadyConsumed",
                    409,
                    "원래 단회 명령을 조회해야 합니다. 재발행할 수 없습니다.",
                )
            now = u.serving_incidents.now().astimezone(UTC)
            ticket = secrets.token_urlsafe(32)
            command = public(
                dict(
                    profile=contract.PROFILE,
                    id=uuid4(),
                    actor_id=actor.id,
                    maintenance_id=receipt["id"],
                    maintenance_sha256=digest(receipt),
                    node_uid=body.node_uid,
                    scope_sha256=digest(journal["scope"]),
                    journal_sha256=digest(journal),
                    dispatch_head=state["head"],
                    systemctl_sha256=body.systemctl_sha256,
                    impact_sha256=body.impact_sha256,
                    plan_sha256=plan["plan_sha256"],
                    issued_at=now,
                    expires_at=now + timedelta(seconds=contract.LEASE_SECONDS),
                    ticket_sha256=hashlib.sha256(ticket.encode()).hexdigest(),
                    reason=body.reason,
                    **pending_authority(),
                )
            )
            contract.command(command)
            u.serving_groups.event(group["id"], contract.CONSUMED, command)
            u.operations.audit(
                actor,
                deployment["project_id"],
                action,
                group["id"],
                dict(command_id=command["id"], command_sha256=digest(command)),
            )
            # No plaintext ticket in history, audit, idempotency or GET output.
            u.operations.remember(actor, deployment["project_id"], action, key, operation, command)
            u.commit()
            return dict(
                command=command,
                ticket=ticket,
                ticket_issued=True,
                nonce=str(body.nonce),
                request_sha256=digest(body.model_dump(mode="json")),
            )

    def check(self, credential, deployment_id, values):
        body = ServingIncidentRebootCheckInput.model_validate(values)
        with self.uow() as u:
            actor, deployment, group, workload = UserServingRecoveryService.locked(
                u, credential, deployment_id
            )
            row = u.serving_incidents.reboot(group["id"], body.node_uid)
            check(row is not None)
            command = row["body"]
            contract.command(command)
            check(command["id"] == str(body.command_id) and command["actor_id"] == str(actor.id))
            check(
                hmac.compare_digest(
                    command["ticket_sha256"], hashlib.sha256(body.ticket.encode()).hexdigest()
                )
            )
            check(not u.serving_incidents.reboot_revoked(group["id"], command["id"]))
            self.current(u, deployment, group, workload, command)
            now = u.serving_incidents.now().astimezone(UTC)
            check(
                contract.timestamp(command["issued_at"])
                <= now
                < contract.timestamp(command["expires_at"])
            )
            return dict(
                profile=contract.PROFILE,
                nonce=str(body.nonce),
                command_sha256=digest(command),
                observed_at=now.isoformat(),
                expires_at=command["expires_at"],
                dispatch_authorized=True,
            )

    def revoke(self, credential, deployment_id, values, revision, key):
        body = ServingIncidentRebootRevokeInput.model_validate(values)
        action = f"user-serving.incident-reboot-revoke:{deployment_id}"
        operation = digest(dict(revision=revision, body=body.model_dump(mode="json")))
        with self.uow() as u:
            actor, deployment, group, workload = UserServingRecoveryService.locked(
                u, credential, deployment_id
            )
            cached = u.operations.replay(actor, deployment["project_id"], action, key, operation)
            if cached is not None:
                return cached
            check(deployment["revision"] == revision)
            row = u.serving_incidents.reboot(group["id"], body.node_uid)
            check(row is not None)
            command = row["body"]
            check(command["id"] == str(body.command_id) and digest(command) == body.command_sha256)
            response = dict(
                command_id=command["id"],
                node_uid=command["node_uid"],
                command_sha256=digest(command),
                actor_id=str(actor.id),
                reason=body.reason,
                revoked=True,
                reboot_undone=False,
                **pending_authority(),
            )
            if not u.serving_incidents.reboot_revoked(group["id"], command["id"]):
                u.serving_groups.event(group["id"], contract.REVOKED, response)
                u.operations.audit(
                    actor,
                    deployment["project_id"],
                    action,
                    group["id"],
                    dict(command_id=command["id"], reason=body.reason),
                )
            u.operations.remember(actor, deployment["project_id"], action, key, operation, response)
            u.commit()
            return response
