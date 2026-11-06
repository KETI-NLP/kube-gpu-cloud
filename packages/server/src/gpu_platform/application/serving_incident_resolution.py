"""Explicit operator-borne lost-evidence disposition, NOT normal settlement.

Original signed kernel transitions terminate the old kernel's processes. New
source custody and own-context driver journals establish the bounded readmission
input. Live fixed-transport identity rejects later boot replacement. No API404,
deadline, fixture label or client-supplied boolean supplies these proofs.
"""

import time
from uuid import uuid4

from gpu_platform_contracts.serving_incidents import (
    POLICY,
    RESOLUTION_PROFILE,
    ServingIncidentResolveInput,
)
from gpu_platform_evidence import digest

from gpu_platform.adapters.incident_current import current
from gpu_platform.application.credits import public
from gpu_platform.application.serving_incident_driver import ServingIncidentDriverService
from gpu_platform.application.serving_incident_pre_native import ServingIncidentPreNativeService
from gpu_platform.application.serving_incidents import ServingIncidentService
from gpu_platform.application.user_serving_recovery import UserServingRecoveryService
from gpu_platform.domain.models import Problem


def require(value, code="IncidentDispositionChanged"):
    if not value:
        raise Problem(code, 409, "현재 사고 대상·증거·독립 심사 권한을 다시 확인하세요.")


class ServingIncidentResolutionService:
    def __init__(self, uow, catalog):
        self.uow, self.catalog = uow, catalog

    def cut(self, u, d, g, w):
        require(u.serving_incidents.resolution(g["id"]) is None, "IncidentAlreadyResolved")
        plan = ServingIncidentService.plan(u, d, g, w)
        incident = u.serving_incidents.latest(g["id"])
        require(incident is not None)
        retired = u.serving_incidents.execution_retirement(g)
        require(retired["retired"] and retired["incident_id"] == incident["body"]["id"])
        # Select by retained original custody, never catch-and-fallback after
        # a failed maintenance proof. Old three-record diagnostic probes cannot
        # satisfy this branch or claim a kernel transition.
        pre_native = (
            u.serving_incidents.maintenance(g["id"]) is None
            and u.serving_incidents.custody(g["id"]) is not None
        )
        if pre_native:
            inputs = ServingIncidentPreNativeService.inputs(u, d, g, w)
            probe = u.serving_incidents.pre_native_probe(g["id"])
            require(probe is not None)
            readmission = ServingIncidentPreNativeService.readmission_cut(
                inputs, probe["body"], plan["target"]
            )
            require(all(row["count"] == 0 for row in u.serving_incidents.financial_cut(g).values()))
        else:
            inputs = ServingIncidentDriverService.inputs(u, d, g, w)
            probe = u.serving_incidents.driver_probe(g["id"])
            require(probe is not None)
            readmission = ServingIncidentDriverService.readmission_cut(inputs, probe["body"])
        require(readmission is not None)
        require(
            u.serving_incidents.slot_covered(g, plan["target"]["invocation_exposure"]),
            "IncidentInvocationNotCovered",
        )
        identity = current(self.catalog, g, inputs)
        value = dict(
            profile=RESOLUTION_PROFILE,
            policy=POLICY,
            incident_id=retired["incident_id"],
            original_request_sha256=retired["incident_request_sha256"],
            plan_sha256=plan["plan_sha256"],
            target=plan["target"],
            readmission=readmission,
            current_identity=identity,
            financial_cut=u.serving_incidents.financial_cut(g),
            original_attempt_permanently_retired=True,
            unmeasured_usage="Unknown",
            operator_loss_microcredits=None,
            loss_cap_microcredits=None,
            historical_usage_verified=False,
            settlement_approved=False,
            physical_return_verified=False,
            current_native_fence_verified=False,
        )
        return public(value), inputs

    def read(self, credential, deployment_id):
        with self.uow() as u:
            _, d, g, w = UserServingRecoveryService.locked(u, credential, deployment_id)
            row = u.serving_incidents.resolution(g["id"])
            if row:
                return dict(
                    resolution=row["body"], historical_receipt=True, execution_enabled=False
                )
            value, _ = self.cut(u, d, g, w)
            return dict(
                resolution=None, cut=value, resolution_sha256=digest(value), execution_enabled=False
            )

    def resolve(self, credential, deployment_id, values, revision, key):
        body = ServingIncidentResolveInput.model_validate(values)
        action = f"user-serving.incident-resolve:{deployment_id}"
        operation = digest(dict(revision=revision, body=body.model_dump(mode="json")))
        started = time.monotonic()
        with self.uow() as u:
            actor, d, g, w = UserServingRecoveryService.locked(u, credential, deployment_id)
            # Current administrator is checked before historical idempotent replay.
            replay = u.operations.replay(actor, d["project_id"], action, key, operation)
            if replay is not None:
                return replay
            require(d["revision"] == revision, "RevisionMismatch")
            require(
                str(actor.id) != str(w["submitter_id"])
                and str(actor.id) not in u.serving_incidents.resolution_contributors(g),
                "IndependentIncidentReviewerRequired",
            )
            cut, inputs = self.cut(u, d, g, w)
            require(str(body.incident_id) == cut["incident_id"] and body.policy == POLICY)
            require(
                body.plan_sha256 == cut["plan_sha256"] and body.resolution_sha256 == digest(cut)
            )
            # Same source row/advisory guards remain held across the final current
            # identity read and commit. GET success is not the termination proof.
            require(
                current(self.catalog, g, inputs) == cut["current_identity"],
                "IncidentCurrentChanged",
            )
            require(time.monotonic() - started <= 60, "IncidentCurrentExpired")
            posting_id = uuid4()
            response = public(
                dict(
                    **cut,
                    id=uuid4(),
                    state="ResolvedOperatorBorneUnmeasured",
                    reviewer_id=actor.id,
                    reviewer_revision=u.identity.principal(actor, actor.id)["revision"],
                    reason=body.reason,
                    credit_posting_id=posting_id,
                    reservation_released=True,
                    credit_hold_released=True,
                    invocation_slot_released=cut["target"]["invocation_exposure"]["slot"]
                    is not None,
                    kernel_transition_verified=cut["readmission"]["profile"]
                    == "incident-readmission-input-cut/v1",
                    **(
                        {"pre_native_non_acquisition_verified": True}
                        if cut["readmission"]["profile"]
                        == "incident-pre-native-readmission-input-cut/v1"
                        else {}
                    ),
                    device_reaccepted=True,
                    execution_enabled=False,
                )
            )
            position = u.serving_incidents.record_resolution(g["id"], response)
            u.credit_execution.incident_disposition(w, position, posting_id)
            u.policy.release(g["attempt_id"])
            slot = cut["target"]["invocation_exposure"]["slot"]
            if slot:
                u.serving_incidents.release_resolved_slot(g["id"], slot["invocation_id"])
            # Keep original workload/attempt Unknown, usage gaps and invocation
            # outcomes intact. Do not call observe(cancelled=True) or settle().
            u.operations.audit(
                actor,
                d["project_id"],
                action,
                g["id"],
                dict(
                    resolution_id=response["id"],
                    receipt_sha256=digest(response),
                    reason=body.reason,
                ),
            )
            u.operations.remember(actor, d["project_id"], action, key, operation, response)
            require(time.monotonic() - started <= 60, "IncidentCurrentExpired")
            u.commit()
            return response
