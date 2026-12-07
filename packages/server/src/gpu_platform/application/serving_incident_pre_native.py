"""Retain signed same-boot file/probe facts; no final decision or accounting."""

from uuid import uuid4

from cryptography.exceptions import InvalidSignature
from gpu_platform_contracts.incident_custody import LOST_PROFILE as LOSS_CUSTODY_PROFILE
from gpu_platform_contracts.incident_custody import PROFILE as TERMINAL_CUSTODY_PROFILE
from gpu_platform_contracts.incident_pre_native import (
    LOSS_PROFILE,
    MAX_REQUEST_BYTES,
    PROFILE,
    RETAINED,
    REVIEWED,
    PreNativeProbeInput,
)
from gpu_platform_contracts.serving_incidents import (
    ServingIncidentDriverReviewInput,
    pending_authority,
)
from gpu_platform_evidence import canonical, digest
from gpu_platform_evidence import incident_pre_native as evidence

from gpu_platform.application.credits import public
from gpu_platform.application.serving_incident_custody import ServingIncidentCustodyService
from gpu_platform.application.serving_incidents import ServingIncidentService
from gpu_platform.application.user_serving_recovery import UserServingRecoveryService
from gpu_platform.domain.models import Problem


def check(value):
    if not value:
        raise Problem(
            "IncidentPreNativeChanged", 409, "원래 사고·source·S1 차단·현재 장치 입력을 확인하세요."
        )


class ServingIncidentPreNativeService:
    def __init__(self, uow):
        self.uow = uow

    @staticmethod
    def inputs(u, d, g, w):
        plan = ServingIncidentService.plan(u, d, g, w)
        incident = u.serving_incidents.latest(g["id"])
        custody = u.serving_incidents.custody(g["id"])
        check(incident is not None and u.serving_incidents.resolution(g["id"]) is None)
        # Finishing an invocation frees its slot. Its recorded issue still rules
        # out non-acquisition, including workloads using the stock NVIDIA runtime.
        if u.serving_invocations.ever_issued(g["id"]):
            raise Problem(
                "IncidentHasIssuedInvocation",
                409,
                "호출 이력이 있는 그룹은 실행 전 복구 대상이 아닙니다.",
            )
        check(custody is not None)
        incident, custody = incident["body"], custody["body"]
        # Distinct closed loss scope; never coerce transport exit0 to terminal.
        check(custody["custody"]["profile"] in {TERMINAL_CUSTODY_PROFILE, LOSS_CUSTODY_PROFILE})
        check(ServingIncidentCustodyService.current(plan, incident, custody))
        retired = u.serving_incidents.execution_retirement(g)
        quarantine = u.serving_incidents.launch_quarantine(g["binding"]["user_runtime"])
        check(
            retired["retired"]
            and retired["incident_id"] == incident["id"]
            and quarantine["blocked"]
        )
        devices = plan["target"]["registered_device_scope"]
        check(devices["ready_for_host_verification"] and len(devices["candidates"]) <= 2)
        baseline = incident["registered_device_baseline"]
        check(baseline is not None)
        check(ServingIncidentService.device_baseline(plan, baseline) == baseline)
        nodes = []
        originals = custody["custody"]["nodes"]
        check([n["node"] for n in originals] == plan["target"]["nodes"])
        for original, candidate in zip(originals, devices["candidates"], strict=True):
            check(
                original["node"]["uid"] == candidate["node_uid"]
                and original["boot_id"] == candidate["boot_id"]
            )
            source = candidate["release_source"]
            scope = dict(
                profile=LOSS_PROFILE if "terminal_status" in original else PROFILE,
                incident_id=incident["id"],
                request_sha256=digest(incident),
                plan_sha256=plan["plan_sha256"],
                custody_id=custody["id"],
                custody_sha256=custody["custody_sha256"],
                retirement_sha256=digest(retired),
                quarantine_sha256=digest(quarantine),
                cluster_uid=plan["target"]["cluster_uid"],
                node_uid=candidate["node_uid"],
                boot_id=candidate["boot_id"],
                original=original,
                source_id=source["source_id"],
                source_epoch=source["epoch"],
                source_revision=source["revision"],
                source_registration_sha256=source["registration_sha256"],
                public_key=u.serving_incidents.release_key(source["source_id"]),
                device_uuids=candidate["device_uuids"],
            )
            evidence.inputs(scope)
            nodes.append(dict(scope=scope))
        return nodes

    @staticmethod
    def current(inputs, receipt):
        return bool(
            inputs
            and receipt
            and len(inputs) == len(receipt["journals"])
            and all(
                {k: journal["scope"][k] for k in evidence.BASE.split()} == node["scope"]
                for node, journal in zip(inputs, receipt["journals"], strict=True)
            )
        )

    @classmethod
    def readmission_cut(cls, inputs, receipt, target):
        """Bounded non-acquisition, never termination inferred from absence.

        Complete original pre-effect bytes + positive write exclusion + original
        terminal (or separate original-terminal-loss qualification), original
        root and own-context result must ALL be present.
        A runtime effect/slot cannot use this branch, regardless of Pod state.
        """
        check(cls.current(inputs, receipt))
        check(all(n == 0 for n in target["evidence_counts"].values()))
        check(target["invocation_exposure"]["slot"] is None)
        nodes = []
        for node, journal in zip(inputs, receipt["journals"], strict=True):
            try:
                state = evidence.replay(journal, journal["scope"], node["scope"]["public_key"])
                check(state["sequence"] == 4 and state["qualification"] is not None)
                qualified = state["qualification"]
                bootstrap = qualified["bootstrap_target"]
                check(bootstrap["trial_namespace"] == target["namespace"]["name"])
                check(bootstrap["trial_namespace_uid"] == target["namespace"]["uid"])
            except (ValueError, TypeError, KeyError, InvalidSignature):
                check(False)
            nodes.append(
                dict(
                    node_uid=node["scope"]["node_uid"],
                    boot_id=node["scope"]["boot_id"],
                    original_qualification=qualified,
                    driver_head=state["head"],
                    host_sha256=digest(journal["scope"]["host"]),
                )
            )
        lost = any(n["scope"]["profile"] == LOSS_PROFILE for n in inputs)
        return dict(
            profile="incident-original-terminal-loss-readmission-input-cut/v1"
            if lost
            else "incident-pre-native-readmission-input-cut/v1",
            plan_sha256=inputs[0]["scope"]["plan_sha256"],
            probe_id=receipt["id"],
            probe_receipt_sha256=digest(receipt),
            nodes=nodes,
            pre_native_non_acquisition_verified=True,
            **(
                {"original_terminal_loss": True, "original_terminal_verified": False}
                if lost
                else {}
            ),
            kernel_transition_verified=False,
            current_native_fence_verified=False,
            **pending_authority(),
        )

    def read(self, credential, deployment_id):
        with self.uow() as u:
            _, d, g, w = UserServingRecoveryService.locked(u, credential, deployment_id)
            row = u.serving_incidents.pre_native_probe(g["id"])
            receipt = row["body"] if row else None
            reason = {}
            try:
                inputs = self.inputs(u, d, g, w)
            except Problem as error:
                inputs = []
                if error.code == "IncidentHasIssuedInvocation":
                    reason = {"ineligible_reason": error.code}
            return dict(
                inputs=inputs,
                probe=receipt,
                probe_current=self.current(inputs, receipt),
                termination_verified=False,
                **reason,
                **pending_authority(),
            )

    @staticmethod
    def save(u, actor, d, g, action, key, operation, event, response):
        u.serving_groups.event(g["id"], event, response)
        u.operations.audit(
            actor,
            d["project_id"],
            action,
            g["id"],
            dict(probe_id=response["id"], receipt_sha256=digest(response)),
        )
        u.operations.remember(actor, d["project_id"], action, key, operation, response)
        u.commit()
        return response

    def retain(self, credential, deployment_id, values, revision, key):
        body = PreNativeProbeInput.model_validate(values)
        check(len(canonical(values)) <= MAX_REQUEST_BYTES)
        action = f"user-serving.incident-pre-native-retain:{deployment_id}"
        operation = digest(dict(revision=revision, body=body.model_dump(mode="json")))
        with self.uow() as u:
            actor, d, g, w = UserServingRecoveryService.locked(u, credential, deployment_id)
            replay = u.operations.replay(actor, d["project_id"], action, key, operation)
            if replay is not None:
                return replay
            check(d["revision"] == revision)
            prior = u.serving_incidents.pre_native_probe(g["id"])
            inputs = self.inputs(u, d, g, w)
            check(len(body.journals) == len(inputs))
            for node, journal in zip(inputs, body.journals, strict=True):
                try:
                    scope = journal["scope"]
                    check({k: scope[k] for k in evidence.BASE.split()} == node["scope"])
                    state = evidence.replay(journal, scope, node["scope"]["public_key"])
                    check(
                        state["sequence"] in {3, 4}
                        and state["fence"] is not None
                        and state["probe"] is not None
                    )
                except (ValueError, TypeError, KeyError, InvalidSignature):
                    check(False)
            if prior is not None:
                old = prior["body"]
                check(self.current(inputs, old))
                check(len(old["journals"]) == len(body.journals))
                # Only append the qualified fourth record to EXACT retained
                # originals. No replacement/rebase/new probe or source epoch.
                check(any(len(j["records"]) == 3 for j in old["journals"]))
                for previous, journal in zip(old["journals"], body.journals, strict=True):
                    check(len(journal["records"]) == 4 and len(previous["records"]) in {3, 4})
                    check(
                        dict(journal, records=journal["records"][: len(previous["records"])])
                        == previous
                    )
            response = public(
                dict(
                    id=uuid4(),
                    state="PreNativeProbeRetained",
                    observer_id=actor.id,
                    journals=body.journals,
                    reason=body.reason,
                    termination_verified=False,
                    **(
                        {"previous_receipt_sha256": digest(prior["body"])}
                        if prior is not None
                        else {}
                    ),
                    **pending_authority(),
                )
            )
            return self.save(u, actor, d, g, action, key, operation, RETAINED, response)

    def review(self, credential, deployment_id, values, revision, key):
        body = ServingIncidentDriverReviewInput.model_validate(values)
        action = f"user-serving.incident-pre-native-review:{deployment_id}"
        operation = digest(dict(revision=revision, body=body.model_dump(mode="json")))
        with self.uow() as u:
            actor, d, g, w = UserServingRecoveryService.locked(u, credential, deployment_id)
            replay = u.operations.replay(actor, d["project_id"], action, key, operation)
            if replay is not None:
                return replay
            check(
                str(actor.id) not in u.serving_incidents.contributors(g["id"])
                and d["revision"] == revision
            )
            row = u.serving_incidents.pre_native_probe(g["id"])
            check(row is not None)
            old = row["body"]
            check(old["state"] == "PreNativeProbeRetained" and old["id"] == str(body.probe_id))
            check(digest(old) == body.receipt_sha256 and self.current(self.inputs(u, d, g, w), old))
            response = dict(
                old,
                state="PreNativeProbeReviewed",
                reviewer_id=str(actor.id),
                review_reason=body.reason,
                previous_receipt_sha256=digest(old),
            )
            return self.save(u, actor, d, g, action, key, operation, REVIEWED, response)
