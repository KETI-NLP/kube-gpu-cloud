"""Prospective maintenance pin and independent kernel-transition history review.

No hardware calls inside DB transactions. No accounting/release authority:
new-launch quarantine and current driver ownership reacceptance are separate.
"""

from uuid import uuid4

from cryptography.exceptions import InvalidSignature
from gpu_platform_contracts.serving_incidents import (
    ServingIncidentMaintenanceInput,
    ServingIncidentMaintenanceObserveInput,
    ServingIncidentMaintenanceReviewInput,
    pending_authority,
)
from gpu_platform_evidence import canonical, digest
from gpu_platform_evidence import incident_maintenance as evidence

from gpu_platform.application.credits import public
from gpu_platform.application.serving_incidents import ServingIncidentService
from gpu_platform.application.user_serving_recovery import UserServingRecoveryService
from gpu_platform.domain.models import Problem


def check(value):
    if not value:
        raise Problem(
            "ServingIncidentMaintenanceChanged", 409, "현재 사고·장치·유지보수 원문을 확인하세요."
        )


def stable_target(target):
    # Only expected source/boot changes may occur during maintenance. Financial,
    # command, logical binding and unrelated observation changes remain CAS cuts.
    return {k: v for k, v in target.items() if k != "registered_device_scope"}


class ServingIncidentMaintenanceService:
    def __init__(self, uow):
        self.uow = uow

    @staticmethod
    def current(plan, receipt):
        if receipt is None or stable_target(plan["target"]) != stable_target(receipt["target"]):
            return False
        scope = plan["target"]["registered_device_scope"]
        if not scope["ready_for_host_verification"]:
            return False
        if receipt["state"] == "Prepared":
            return plan["plan_sha256"] == receipt["plan_sha256"]
        return plan["plan_sha256"] == receipt["observed_plan_sha256"]

    def read(self, credential, deployment_id):
        with self.uow() as u:
            _, deployment, group, workload = UserServingRecoveryService.locked(
                u, credential, deployment_id
            )
            row = u.serving_incidents.maintenance(group["id"])
            receipt = row["body"] if row else None
            resolution = u.serving_incidents.resolution(group["id"])
            if receipt is not None and resolution is not None:
                return dict(
                    maintenance=receipt,
                    maintenance_current=False,
                    historical_receipt=True,
                    plan_sha256=resolution["body"]["plan_sha256"],
                    launch_quarantine=u.serving_incidents.launch_quarantine(
                        group["binding"]["user_runtime"]
                    ),
                    **pending_authority(),
                )
            plan = ServingIncidentService.plan(u, deployment, group, workload)
            return dict(
                maintenance=receipt,
                maintenance_current=self.current(plan, receipt),
                plan_sha256=plan["plan_sha256"],
                launch_quarantine=u.serving_incidents.launch_quarantine(
                    group["binding"]["user_runtime"]
                ),
                **pending_authority(),
            )

    @staticmethod
    def journal(bundle, binding, key, sequence):
        try:
            state = evidence.replay(bundle, binding, key)
            check(state["sequence"] == sequence)
            return state
        except (ValueError, TypeError, KeyError, InvalidSignature):
            raise Problem(
                "ServingIncidentMaintenanceEvidenceInvalid",
                409,
                "고정된 전체 유지보수 journal이 필요합니다.",
            ) from None

    @staticmethod
    def save(u, actor, deployment, group, action, key, operation, event, response):
        u.serving_groups.event(group["id"], event, response)
        u.operations.audit(
            actor,
            deployment["project_id"],
            action,
            group["id"],
            dict(maintenance_id=response["id"], receipt_sha256=digest(response)),
        )
        u.operations.remember(actor, deployment["project_id"], action, key, operation, response)
        u.commit()
        return response

    def prepare(self, credential, deployment_id, values, revision, key):
        body = ServingIncidentMaintenanceInput.model_validate(values)
        action = f"user-serving.incident-maintenance-prepare:{deployment_id}"
        operation = digest(dict(revision=revision, body=body.model_dump(mode="json")))
        check(len(canonical(values)) <= 256 * 1024)
        with self.uow() as u:
            actor, deployment, group, workload = UserServingRecoveryService.locked(
                u, credential, deployment_id
            )
            cached = u.operations.replay(actor, deployment["project_id"], action, key, operation)
            if cached is not None:
                return cached
            check(deployment["revision"] == revision)
            plan = ServingIncidentService.plan(u, deployment, group, workload)
            request = u.serving_incidents.latest(group["id"])
            check(request is not None)
            request = request["body"]
            check(request["id"] == str(body.incident_id) and digest(request) == body.request_sha256)
            check(request["plan_sha256"] == plan["plan_sha256"] == body.plan_sha256)
            check(request["registered_device_baseline"] is not None)
            check(u.serving_incidents.maintenance(group["id"]) is None)
            scope = plan["target"]["registered_device_scope"]
            check(scope["ready_for_host_verification"])
            candidates = scope["candidates"]
            check(len(body.checkpoints) == len(candidates))
            all_devices = [device for c in candidates for device in c["device_uuids"]]
            check(len(all_devices) == len(set(all_devices)))
            nodes = []
            for candidate, bundle in zip(candidates, body.checkpoints, strict=True):
                binding = dict(
                    profile=evidence.PROFILE,
                    incident_id=request["id"],
                    request_sha256=digest(request),
                    cluster_uid=plan["target"]["cluster_uid"],
                    node_uid=candidate["node_uid"],
                    before_boot_id=candidate["boot_id"],
                    devices=sorted(candidate["device_uuids"]),
                )
                source = candidate["release_source"]
                signer = u.serving_incidents.release_key(source["source_id"])
                state = self.journal(bundle, binding, signer, 1)
                nodes.append(
                    dict(
                        rank=candidate["rank"],
                        source=source,
                        public_key=signer,
                        before=bundle,
                        before_head=state["head"],
                    )
                )
            response = public(
                dict(
                    id=uuid4(),
                    incident_id=request["id"],
                    request_sha256=digest(request),
                    creator_id=actor.id,
                    state="Prepared",
                    method=evidence.PROFILE,
                    plan_sha256=plan["plan_sha256"],
                    target=plan["target"],
                    impact_sha256=body.impact_sha256,
                    reason=body.reason,
                    nodes=nodes,
                    **pending_authority(),
                )
            )
            return self.save(
                u, actor, deployment, group, action, key, operation, evidence.PREPARED, response
            )

    def observe(self, credential, deployment_id, values, revision, key):
        body = ServingIncidentMaintenanceObserveInput.model_validate(values)
        action = f"user-serving.incident-maintenance-observe:{deployment_id}"
        operation = digest(dict(revision=revision, body=body.model_dump(mode="json")))
        check(len(canonical(values)) <= 512 * 1024)
        with self.uow() as u:
            actor, deployment, group, workload = UserServingRecoveryService.locked(
                u, credential, deployment_id
            )
            cached = u.operations.replay(actor, deployment["project_id"], action, key, operation)
            if cached is not None:
                return cached
            check(deployment["revision"] == revision)
            row = u.serving_incidents.maintenance(group["id"])
            check(row is not None)
            old = row["body"]
            check(
                old["id"] == str(body.maintenance_id)
                and digest(old) == body.receipt_sha256
                and old["state"] == "Prepared"
            )
            plan = ServingIncidentService.plan(u, deployment, group, workload)
            check(stable_target(plan["target"]) == stable_target(old["target"]))
            scope = plan["target"]["registered_device_scope"]
            check(scope["ready_for_host_verification"])
            check(len(body.journals) == len(old["nodes"]) == len(scope["candidates"]))
            nodes = []
            for node, bundle, candidate in zip(
                old["nodes"], body.journals, scope["candidates"], strict=True
            ):
                before = node["before"]
                state = self.journal(bundle, before["scope"], node["public_key"], 3)
                try:
                    evidence.extends(before, bundle)
                except (ValueError, TypeError, KeyError):
                    raise Problem(
                        "ServingIncidentMaintenancePrefixChanged",
                        409,
                        "사전 고정 원문을 연장해야 합니다.",
                    ) from None
                check(
                    state["dispatch"]
                    == dict(
                        maintenance_id=old["id"],
                        receipt_sha256=digest(old),
                        before_head=node["before_head"],
                    )
                )
                check(
                    candidate["node_uid"] == before["scope"]["node_uid"]
                    and candidate["rank"] == node["rank"]
                )
                check(
                    sorted(candidate["device_uuids"]) == before["scope"]["devices"]
                    and candidate["boot_id"] == state["after"]["boot_id"]
                )
                nodes.append({**node, "journal": bundle, "head": state["head"]})
            response = {
                **old,
                "state": "KernelTransitionsRetained",
                "observer_id": str(actor.id),
                "previous_receipt_sha256": digest(old),
                "observed_plan_sha256": plan["plan_sha256"],
                "nodes": nodes,
            }
            return self.save(
                u, actor, deployment, group, action, key, operation, evidence.OBSERVED, response
            )

    def review(self, credential, deployment_id, values, revision, key):
        body = ServingIncidentMaintenanceReviewInput.model_validate(values)
        action = f"user-serving.incident-maintenance-review:{deployment_id}"
        operation = digest(dict(revision=revision, body=body.model_dump(mode="json")))
        with self.uow() as u:
            actor, deployment, group, workload = UserServingRecoveryService.locked(
                u, credential, deployment_id
            )
            # Current authentication precedes replay. Every NEW decision excludes
            # all original/replan/maintenance contributors, even revoked actors.
            contributors = u.serving_incidents.contributors(group["id"])
            cached = u.operations.replay(actor, deployment["project_id"], action, key, operation)
            if cached is not None:
                return cached  # Current actor authentication above; historical receipt only.
            check(str(actor.id) not in contributors)
            check(deployment["revision"] == revision)
            row = u.serving_incidents.maintenance(group["id"])
            check(row is not None)
            old = row["body"]
            check(
                old["id"] == str(body.maintenance_id)
                and digest(old) == body.receipt_sha256
                and old["state"] == "KernelTransitionsRetained"
            )
            plan = ServingIncidentService.plan(u, deployment, group, workload)
            check(plan["plan_sha256"] == body.plan_sha256 and self.current(plan, old))
            response = {
                **old,
                "state": "KernelTransitionsReviewed",
                "reviewer_id": str(actor.id),
                "review_reason": body.reason,
                "previous_receipt_sha256": digest(old),
            }
            return self.save(
                u, actor, deployment, group, action, key, operation, evidence.REVIEWED, response
            )
