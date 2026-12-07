"""Retain/review a current own-context probe. No release or accounting mutation."""

from uuid import uuid4

from cryptography.exceptions import InvalidSignature
from gpu_platform_contracts.serving_incidents import (
    ServingIncidentDriverInput,
    ServingIncidentDriverReviewInput,
    pending_authority,
)
from gpu_platform_evidence import canonical, digest
from gpu_platform_evidence import incident_driver as evidence
from gpu_platform_evidence import incident_maintenance as maintenance

from gpu_platform.application.credits import public
from gpu_platform.application.serving_incident_maintenance import (
    ServingIncidentMaintenanceService,
    check,
)
from gpu_platform.application.serving_incidents import ServingIncidentService
from gpu_platform.application.user_serving_recovery import UserServingRecoveryService


class ServingIncidentDriverService:
    def __init__(self, uow):
        self.uow = uow

    @staticmethod
    def inputs(u, deployment, group, workload, *, review_original=False):
        plan = ServingIncidentService.plan(u, deployment, group, workload)
        row = u.serving_incidents.maintenance(group["id"])
        check(row is not None and row["body"]["state"] != "Prepared")
        check(ServingIncidentMaintenanceService.current(plan, row["body"]))
        anchor = u.serving_incidents.driver_anchor(group["id"])
        check(anchor is not None)
        anchor = anchor["body"]
        check(anchor["id"] == row["body"]["id"] and anchor["state"] == "KernelTransitionsRetained")
        # Original signatures cover the quarantine at the time of the driver probe.
        # A subsequent readmission for this group changes only the launch decision.
        quarantine = u.serving_incidents.launch_quarantine(
            group["binding"]["user_runtime"],
            review_original_group=group["id"] if review_original else None,
        )
        check(quarantine["blocked"])
        candidates = plan["target"]["registered_device_scope"]["candidates"]
        original = anchor["target"]["registered_device_scope"]["candidates"]
        nodes = []
        for node, candidate, before_candidate in zip(
            anchor["nodes"], candidates, original, strict=True
        ):
            old = node["journal"]
            state = maintenance.replay(old, old["scope"], node["public_key"])
            check(state["sequence"] == 3 and state["after"] is not None)
            after = state["after"]
            check(candidate["boot_id"] == after["boot_id"])
            source = candidate["release_source"]
            signer = u.serving_incidents.release_key(source["source_id"])
            scope = dict(
                profile=evidence.PROFILE,
                maintenance_id=anchor["id"],
                maintenance_sha256=digest(anchor),
                plan_sha256=plan["plan_sha256"],
                quarantine_sha256=digest(quarantine),
                cluster_uid=old["scope"]["cluster_uid"],
                node_uid=old["scope"]["node_uid"],
                boot_id=after["boot_id"],
                after_sha256=digest(after),
                maintenance_head=state["head"],
                source_id=source["source_id"],
                source_epoch=source["epoch"],
                source_revision=source["revision"],
                source_registration_sha256=source["registration_sha256"],
                public_key=signer,
                devices=after["devices"],
            )
            handover = u.serving_incidents.source_handover(group, before_candidate, candidate)
            nodes.append(
                dict(
                    scope=scope,
                    maintenance_scope=old["scope"],
                    host=after,
                    source_handover=handover,
                )
            )
        return nodes

    @staticmethod
    def current(inputs, receipt):
        return bool(
            receipt
            and len(inputs) == len(receipt["journals"])
            and all(
                {
                    k: v
                    for k, v in journal["scope"].items()
                    if k not in {"library", "library_sha256"}
                }
                == node["scope"]
                for node, journal in zip(inputs, receipt["journals"], strict=True)
            )
        )

    @classmethod
    def readmission_cut(cls, inputs, receipt):
        """A recomputed final-consumer input, NEVER a native/final approval."""
        if not cls.current(inputs, receipt) or not all(
            node["source_handover"]["ready"] for node in inputs
        ):
            return None
        nodes = []
        for node, journal in zip(inputs, receipt["journals"], strict=True):
            state = evidence.replay(journal, journal["scope"], node["scope"]["public_key"])
            check(state["sequence"] == 2 and state["probe"] is not None)
            nodes.append(
                dict(
                    node_uid=node["scope"]["node_uid"],
                    boot_id=node["scope"]["boot_id"],
                    source_handover_sha256=digest(node["source_handover"]),
                    driver_head=state["head"],
                    host_sha256=node["scope"]["after_sha256"],
                )
            )
        return dict(
            profile="incident-readmission-input-cut/v1",
            plan_sha256=inputs[0]["scope"]["plan_sha256"],
            maintenance_sha256=inputs[0]["scope"]["maintenance_sha256"],
            probe_id=receipt["id"],
            probe_receipt_sha256=digest(receipt),
            nodes=nodes,
            source_and_driver_cut_ready=True,
            current_native_fence_verified=False,
            **pending_authority(),
        )

    def read(self, credential, deployment_id):
        from gpu_platform.domain.models import Problem

        with self.uow() as u:
            _, d, g, w = UserServingRecoveryService.locked(u, credential, deployment_id)
            row = u.serving_incidents.driver_probe(g["id"])
            receipt = row["body"] if row else None
            try:
                inputs = self.inputs(u, d, g, w)
            except Problem:
                inputs = []  # History remains readable; absence is NEVER permission.
            return dict(
                inputs=inputs,
                probe=receipt,
                probe_current=self.current(inputs, receipt),
                source_handover_ready=bool(
                    inputs and all(n["source_handover"]["ready"] for n in inputs)
                ),
                readmission_cut=self.readmission_cut(inputs, receipt),
                **pending_authority(),
            )

    @staticmethod
    def save(u, actor, deployment, group, action, key, operation, event, response):
        u.serving_groups.event(group["id"], event, response)
        u.operations.audit(
            actor,
            deployment["project_id"],
            action,
            group["id"],
            dict(driver_probe_id=response["id"], receipt_sha256=digest(response)),
        )
        u.operations.remember(actor, deployment["project_id"], action, key, operation, response)
        u.commit()
        return response

    def retain(self, credential, deployment_id, values, revision, key):
        body = ServingIncidentDriverInput.model_validate(values)
        check(len(canonical(values)) <= 2 * evidence.MAX_BYTES + 4096)
        action = f"user-serving.incident-driver-retain:{deployment_id}"
        operation = digest(dict(revision=revision, body=body.model_dump(mode="json")))
        with self.uow() as u:
            actor, d, g, w = UserServingRecoveryService.locked(u, credential, deployment_id)
            cached = u.operations.replay(actor, d["project_id"], action, key, operation)
            if cached is not None:
                return cached  # Immutable historical receipt, not a current probe permit.
            check(d["revision"] == revision and u.serving_incidents.driver_probe(g["id"]) is None)
            inputs = self.inputs(u, d, g, w)
            check(len(body.journals) == len(inputs))
            for node, journal in zip(inputs, body.journals, strict=True):
                try:
                    scope = journal["scope"]
                    check(
                        {k: v for k, v in scope.items() if k not in {"library", "library_sha256"}}
                        == node["scope"]
                    )
                    state = evidence.replay(journal, scope, node["scope"]["public_key"])
                    check(state["sequence"] == 2 and state["probe"] is not None)
                except (ValueError, TypeError, KeyError, InvalidSignature):
                    check(False)
            response = public(
                dict(
                    id=uuid4(),
                    state="DriverProbeRetained",
                    observer_id=actor.id,
                    journals=body.journals,
                    reason=body.reason,
                    **pending_authority(),
                )
            )
            return self.save(u, actor, d, g, action, key, operation, evidence.RETAINED, response)

    def review(self, credential, deployment_id, values, revision, key):
        body = ServingIncidentDriverReviewInput.model_validate(values)
        action = f"user-serving.incident-driver-review:{deployment_id}"
        operation = digest(dict(revision=revision, body=body.model_dump(mode="json")))
        with self.uow() as u:
            actor, d, g, w = UserServingRecoveryService.locked(u, credential, deployment_id)
            cached = u.operations.replay(actor, d["project_id"], action, key, operation)
            if cached is not None:
                return cached
            check(str(actor.id) not in u.serving_incidents.contributors(g["id"]))
            check(d["revision"] == revision)
            row = u.serving_incidents.driver_probe(g["id"])
            check(row is not None)
            old = row["body"]
            check(old["state"] == "DriverProbeRetained" and old["id"] == str(body.probe_id))
            check(digest(old) == body.receipt_sha256 and self.current(self.inputs(u, d, g, w), old))
            response = {
                **old,
                "state": "DriverProbeReviewed",
                "reviewer_id": str(actor.id),
                "review_reason": body.reason,
                "previous_receipt_sha256": digest(old),
            }
            return self.save(u, actor, d, g, action, key, operation, evidence.REVIEWED, response)
