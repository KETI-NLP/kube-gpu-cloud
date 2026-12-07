"""Explicit operator-borne lost-evidence disposition, NOT normal settlement.

Original signed operating returns can cover a completed local invocation.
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
    ServingGpuQuotaReleaseInput,
    ServingIncidentReadmitInput,
    ServingIncidentResolveInput,
    pending_authority,
)
from gpu_platform_evidence import digest

from gpu_platform.adapters.incident_current import current
from gpu_platform.application.credits import public
from gpu_platform.application.serving_incident_driver import ServingIncidentDriverService
from gpu_platform.application.serving_incident_maintenance import ServingIncidentMaintenanceService
from gpu_platform.application.serving_incident_pre_native import ServingIncidentPreNativeService
from gpu_platform.application.serving_incidents import ServingIncidentService
from gpu_platform.application.user_serving_recovery import UserServingRecoveryService
from gpu_platform.domain.models import Problem
from gpu_platform.domain.serving_metering import timestamp


def require(value, code="IncidentDispositionChanged"):
    if not value:
        raise Problem(code, 409, "현재 사고 대상·증거·독립 심사 권한을 다시 확인하세요.")


def original_operating_return(u, g, plan, incident):
    """Review only prospectively pinned, replayed ownership returns on the original boot."""
    target = plan["target"]
    counts = target["evidence_counts"]
    if counts["runtime_operating_pins"] != 2 or counts["runtime_operating_returns"] < 2:
        raise Problem(
            "IncidentOriginalOperatingHistoryRequired",
            409,
            "두 노드의 실행 전 서명 원본과 해당 원본에 이어지는 GPU 소유권 반환 기록이 필요합니다.",
        )
    require(incident["plan_sha256"] == plan["plan_sha256"], "IncidentDispositionChanged")
    require(target["invocation_exposure"]["slot"] is None, "IncidentInvocationNotCovered")
    devices = target["registered_device_scope"]
    candidates = devices["candidates"]
    require(
        devices["ready_for_host_verification"]
        and len(candidates) == 2
        and set(candidates[0]["device_uuids"]).isdisjoint(candidates[1]["device_uuids"])
        and incident.get("registered_device_baseline") == candidates,
        "IncidentDeviceBaselineChanged",
    )
    histories = u.serving_metering.operating_histories_current(g)
    require(len(histories) == 2, "OperatingOriginalHistoryRequired")
    require(
        u.serving_incidents.has_only_original_allocations(g), "IncidentAllocationHistoryChanged"
    )
    identities = u.serving_incidents.original_source_identities(candidates)
    journal_keys = {history["journal_key"] for history in histories}
    require(
        len(identities) == 4
        and all(len({r[k] for r in identities if r[k]}) == 4 for k in ("id", "principal", "key"))
        and len(journal_keys) == 2
        and journal_keys.isdisjoint(r["key"] for r in identities),
        "IncidentIndependentSourcesRequired",
    )
    nodes, pods, starts, ends = [], [], [], []
    generations = set()
    for rank, (candidate, history) in enumerate(zip(candidates, histories, strict=True)):
        allocation = history["allocation"]
        ref = history["reference"]
        require(
            history["rank"] == candidate["rank"] == ref["rank"] == allocation["rank"] == rank
            and ref["group_id"] == str(g["id"])
            and ref["attempt_id"] == str(g["attempt_id"])
            and ref["cluster_uid"] == target["cluster_uid"]
            and candidate["node_uid"] == ref["node_uid"] == allocation["node_uid"]
            and candidate["boot_id"] == ref["boot_id"] == allocation["boot_id"]
            and set(candidate["device_uuids"]) == set(allocation["device_uuids"])
            and allocation["gpu"] > 0,
            "IncidentOperatingScopeChanged",
        )
        nodes.append(
            dict(
                node_uid=ref["node_uid"],
                boot_id=ref["boot_id"],
                pin_sha256=history["pin_sha256"],
                return_sha256=history["operating_journal_sha256"],
                fact_sha256=digest(history["fact"]),
            )
        )
        generations.add(allocation["generation"])
        pods.append(allocation["pod_uid"])
        starts.append(timestamp(allocation["started_at"]))
        ends.append(timestamp(allocation["ended_at"]))
    require(
        len(generations) == 1
        and len(set(pods)) == 2
        and len({n["node_uid"] for n in nodes}) == 2
        and u.serving_invocations.completed_on_members(g, pods, max(starts), min(ends)),
        "IncidentInvocationNotCovered",
    )
    return dict(
        profile="incident-original-operating-return/v1",
        plan_sha256=plan["plan_sha256"],
        nodes=nodes,
        device_ownership_return_verified=True,
        **pending_authority(),
    ), [{"scope": {"node_uid": n["node_uid"], "boot_id": n["boot_id"]}} for n in nodes]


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
        maintenance = u.serving_incidents.maintenance(g["id"])
        prepared = None
        if maintenance is not None:
            receipt = maintenance["body"]
            if (
                receipt["state"] == "Prepared"
                and ServingIncidentMaintenanceService.current(plan, receipt)
                and all(
                    u.serving_incidents.reboot(g["id"], node["before"]["scope"]["node_uid"]) is None
                    for node in receipt["nodes"]
                )
            ):
                prepared = receipt
        # Preparing checkpoints alone does not dispatch a reboot. Once a ticket
        # is consumed, even a lost or revoked outcome precludes this branch.
        pre_native = (maintenance is None or prepared is not None) and u.serving_incidents.custody(
            g["id"]
        ) is not None
        same_boot = (
            maintenance is None or prepared is not None
        ) and u.serving_invocations.ever_issued(g["id"])
        if same_boot:
            quarantine = u.serving_incidents.launch_quarantine(g["binding"]["user_runtime"])
            previous = u.serving_incidents.readmission(g["id"])
            require(
                quarantine["blocked"]
                or (
                    previous is not None
                    and previous["body"]["incident_id"] == retired["incident_id"]
                )
            )
            readmission, inputs = original_operating_return(u, g, plan, incident["body"])
        elif pre_native:
            inputs = ServingIncidentPreNativeService.inputs(u, d, g, w)
            probe = u.serving_incidents.pre_native_probe(g["id"])
            require(probe is not None)
            readmission = ServingIncidentPreNativeService.readmission_cut(
                inputs, probe["body"], plan["target"]
            )
            require(all(row["count"] == 0 for row in u.serving_incidents.financial_cut(g).values()))
        else:
            inputs = ServingIncidentDriverService.inputs(u, d, g, w, review_original=True)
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
            **(
                {"undispatched_maintenance_sha256": digest(prepared)}
                if (pre_native or same_boot) and prepared is not None
                else {}
            ),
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

    def readmission_review(self, u, d, g, w):
        from gpu_platform.application import serving_incident_claim_cancel as cancellation

        incident = u.serving_incidents.latest(g["id"])
        if incident:
            path = cancellation.evidence_path(incident["body"]["id"])
            if path.is_file():
                return cancellation.review(u, self.catalog, d, g, w, path)
        try:
            cut, inputs = self.cut(u, d, g, w)
        except Problem as original:
            if original.code != "IncidentOriginalOperatingHistoryRequired":
                raise
            if u.serving_incidents.invocation_exposure(g)["slot"] is not None:
                from gpu_platform.application.serving_incident_task_return import (
                    review as task_review,
                )

                return task_review(u, self.catalog, d, g, w)
            from gpu_platform.application.serving_incident_device_epoch import review

            try:
                return review(u, self.catalog, d, g, w)
            except Problem as error:
                if error.code == "IncidentDeviceEpochEvidenceRequired":
                    raise original from error
                raise
        proof = cut["readmission"]
        require(
            proof["profile"]
            in {
                "incident-original-operating-return/v1",
                "incident-readmission-input-cut/v1",
            },
            "IncidentDriverRevocationRequired",
        )
        decision_review = dict(
            profile="incident-future-allocations/v1",
            incident_id=cut["incident_id"],
            attempt_id=str(g["attempt_id"]),
            original_request_sha256=cut["original_request_sha256"],
            plan_sha256=cut["plan_sha256"],
            driver_evidence=proof,
            current_identity=cut["current_identity"],
            credit_hold=cut["target"]["credit_hold"],
        )
        return decision_review, inputs

    def read_readmission(self, credential, deployment_id):
        with self.uow() as u:
            _, d, g, w = UserServingRecoveryService.locked(u, credential, deployment_id)
            previous = u.serving_incidents.readmission(g["id"])
            if previous:
                return dict(readmission=previous["body"], historical_receipt=True)
            review, _ = self.readmission_review(u, d, g, w)
            return dict(readmission=None, review=review, review_sha256=digest(review))

    def readmit(self, credential, deployment_id, values, revision, key):
        body = ServingIncidentReadmitInput.model_validate(values)
        action = f"user-serving.incident-readmit:{deployment_id}"
        operation = digest(dict(revision=revision, body=body.model_dump(mode="json")))
        started = time.monotonic()
        with self.uow() as u:
            actor, d, g, w = UserServingRecoveryService.locked(u, credential, deployment_id)
            cached = u.operations.replay(actor, d["project_id"], action, key, operation)
            if cached is not None:
                return cached
            require(d["revision"] == revision, "RevisionMismatch")
            require(
                str(actor.id) != str(w["submitter_id"])
                and str(actor.id) not in u.serving_incidents.resolution_contributors(g),
                "IndependentIncidentReviewerRequired",
            )
            u.serving_incidents.lock_launch_scope(g["binding"]["user_runtime"])
            require(u.serving_incidents.readmission(g["id"]) is None, "IncidentAlreadyReadmitted")
            review, inputs = self.readmission_review(u, d, g, w)
            require(
                str(actor.id) != review["driver_evidence"].get("evidence_actor_id"),
                "IndependentIncidentReviewerRequired",
            )
            require(
                str(body.incident_id) == review["incident_id"]
                and body.review_sha256 == digest(review),
                "IncidentReadmissionChanged",
            )
            require(
                current(self.catalog, g, inputs) == review["current_identity"],
                "IncidentCurrentChanged",
            )
            receipt = public(
                dict(
                    **review,
                    id=uuid4(),
                    reviewer_id=actor.id,
                    reason=body.reason,
                    review_sha256=body.review_sha256,
                    future_allocations_only=True,
                    original_attempt_permanently_retired=True,
                    credit_hold_released=False,
                    reservation_released=False,
                    settlement_approved=False,
                )
            )
            u.serving_incidents.record_readmission(g["id"], receipt)
            u.operations.audit(
                actor,
                d["project_id"],
                action,
                g["id"],
                dict(
                    readmission_id=receipt["id"],
                    receipt=receipt,
                    review_sha256=body.review_sha256,
                    receipt_sha256=digest(receipt),
                ),
            )
            u.operations.remember(actor, d["project_id"], action, key, operation, receipt)
            require(time.monotonic() - started <= 60, "IncidentCurrentExpired")
            u.commit()
            return receipt

    def release_gpu_quota(self, credential, deployment_id, values, revision, key):
        body = ServingGpuQuotaReleaseInput.model_validate(values)
        action = f"user-serving.release-gpu-quota:{deployment_id}"
        operation = digest(dict(revision=revision, body=body.model_dump(mode="json")))
        with self.uow() as u:
            actor, d, g, w = UserServingRecoveryService.locked(u, credential, deployment_id)
            cached = u.operations.replay(actor, d["project_id"], action, key, operation)
            if cached is not None:
                return cached
            require(d["revision"] == revision, "RevisionMismatch")
            require(
                str(actor.id) != str(w["submitter_id"])
                and str(actor.id) not in u.serving_incidents.resolution_contributors(g),
                "IndependentIncidentReviewerRequired",
            )
            u.serving_incidents.lock_launch_scope(g["binding"]["user_runtime"])
            readmission = u.serving_incidents.readmission(g["id"])
            require(readmission is not None, "IncidentReadmissionRequired")
            decision = readmission["body"]
            require(
                decision["id"] == str(body.readmission_id)
                and digest(decision) == body.readmission_sha256
                and decision["future_allocations_only"] is True
                and decision["original_attempt_permanently_retired"] is True
                and decision["credit_hold_released"] is False
                and decision["attempt_id"] == str(g["attempt_id"]),
                "IncidentReadmissionChanged",
            )
            plan = ServingIncidentService.plan(u, d, g, w)
            target = plan["target"]
            reservation = target["reservation"]
            require(
                u.serving_incidents.resolution(g["id"]) is None
                and plan["plan_sha256"] == decision["plan_sha256"]
                and target["credit_hold"] == decision["credit_hold"]
                and reservation["state"] == "Unknown"
                and reservation["gpu"] == 2
                and (
                    target["invocation_exposure"]["slot"] is None
                    or (
                        decision["driver_evidence"]["profile"]
                        == "incident-original-task-and-claim-return/v1"
                        and decision["driver_evidence"]["slot_sha256"]
                        == digest(target["invocation_exposure"]["slot"])
                    )
                )
                and u.serving_incidents.execution_retirement(g)["retired"],
                "IncidentGpuQuotaChanged",
            )
            previous = u.serving_incidents.gpu_quota_release(g["id"], action)
            if previous:
                receipt = previous["detail"]
                u.operations.remember(actor, d["project_id"], action, key, operation, receipt)
                u.commit()
                return receipt
            inputs = [{"scope": node} for node in decision["current_identity"]["nodes"]]
            require(
                current(self.catalog, g, inputs) == decision["current_identity"],
                "IncidentCurrentChanged",
            )
            receipt = dict(
                profile="incident-gpu-quota-release/v1",
                readmission_id=decision["id"],
                reservation_id=reservation["id"],
                gpu=reservation["gpu"],
                incident_id=decision["incident_id"],
                attempt_id=decision["attempt_id"],
                readmission_sha256=body.readmission_sha256,
                credit_hold_released=False,
                settlement_approved=False,
                reason=body.reason,
            )
            u.operations.audit(actor, d["project_id"], action, g["id"], receipt)
            u.operations.remember(actor, d["project_id"], action, key, operation, receipt)
            u.commit()
            return receipt

    def _review_inherited_cpu(self, u, actor, d, g, w, decision, body):
        """Verify the chain of completed attempts that reserved the same CPU allowance."""
        from gpu_platform.application import serving_incident_claim_cancel as cancelled
        from gpu_platform.application import serving_incident_task_return as returned

        require(body.predecessor_cpu_review_sha256)
        require(str(body.predecessor_deployment_id) != str(d["id"]))
        child_cut, _ = cancelled.review(
            u,
            self.catalog,
            d,
            g,
            w,
            cancelled.evidence_path(decision["incident_id"]),
            recorded_decision=decision,
        )
        require(digest(child_cut) == decision["review_sha256"])

        repo = u.serving_incidents
        seen = {str(d["id"])}
        cur_dep_id = body.predecessor_deployment_id
        expected_successor = str(d["id"])
        expected_review_sha = body.predecessor_cpu_review_sha256
        expected_readmission_sha = None
        first_transfer = None
        first_original = None
        predecessor_reservation_ids = []

        for _ in range(16):
            require(str(cur_dep_id) not in seen, "IncidentCpuReuseReviewChanged")
            seen.add(str(cur_dep_id))
            _, parent, group, work = UserServingRecoveryService.locked_actor(u, actor, cur_dep_id)
            require(
                all(parent[k] == d[k] for k in ("tenant_id", "owner_id", "project_id", "pool_id"))
            )
            prev = repo.readmission(group["id"])
            require(prev and prev["body"]["future_allocations_only"])
            original = prev["body"]
            if expected_readmission_sha is not None:
                require(
                    digest(original) == expected_readmission_sha, "IncidentCpuReuseReviewChanged"
                )
            require(
                str(actor.id)
                not in {
                    str(work["submitter_id"]),
                    original["driver_evidence"].get("evidence_actor_id"),
                    *repo.resolution_contributors(group),
                },
                "IndependentIncidentReviewerRequired",
            )
            transfers = repo.current_cpu_reviews(
                group["id"], f"user-serving.approve-cpu-reuse:{parent['id']}"
            )
            require(len(transfers) == 1, "IncidentCpuReuseReviewChanged")
            transfer = transfers[0]["detail"]
            require(
                digest(transfer) == expected_review_sha
                and transfer["profile"] == "incident-successor-cpu-reuse/v1"
                and transfer["successor_deployment_id"] == expected_successor
                and transfer["readmission_sha256"] == digest(original)
                and transfer["attempt_id"] == str(group["attempt_id"])
                and body.cpu_millicores <= transfer["cpu_millicores"]
            )
            if first_transfer is None:
                first_transfer, first_original = transfer, original
            predecessor_reservation_ids.append(transfer["reservation_id"])
            profile = original["driver_evidence"]["profile"]
            if profile == "incident-fenced-claim-cancellation/v1":
                parent_cut, _ = cancelled.review(
                    u,
                    self.catalog,
                    parent,
                    group,
                    work,
                    cancelled.evidence_path(original["incident_id"]),
                    recorded_decision=original,
                )
                require(
                    digest(parent_cut) == original["review_sha256"]
                    and parent_cut["current_identity"]["nodes"]
                    == child_cut["current_identity"]["nodes"]
                )
                next_res = transfer.get("predecessor_reservation_id")
                next_sha = transfer.get("predecessor_cpu_review_sha256")
                next_readmit = transfer.get("predecessor_readmission_sha256")
                require(next_res and next_sha and next_readmit, "IncidentCpuReuseReviewChanged")
                next_dep = repo.deployment_for_reservation(next_res)
                require(next_dep is not None, "IncidentCpuReuseReviewChanged")
                expected_successor = str(parent["id"])
                expected_review_sha = next_sha
                expected_readmission_sha = next_readmit
                cur_dep_id = next_dep
            else:
                parent_cut, _ = returned.review(u, self.catalog, parent, group, work)
                require(
                    digest(parent_cut) == original["review_sha256"]
                    and parent_cut["current_identity"]["nodes"]
                    == child_cut["current_identity"]["nodes"]
                )
                break
        else:
            raise Problem(
                "IncidentCpuReuseReviewChanged", 409, "CPU 재사용 체인 한도를 넘었습니다."
            )

        result = dict(
            predecessor_reservation_id=first_transfer["reservation_id"],
            predecessor_cpu_review_sha256=digest(first_transfer),
            predecessor_readmission_sha256=digest(first_original),
        )
        if len(predecessor_reservation_ids) > 1:
            result["predecessor_reservation_ids"] = predecessor_reservation_ids
        return result

    def approve_cpu_reuse(self, credential, deployment_id, values, revision, key):
        from gpu_platform_contracts.serving_incidents import ServingCpuReuseInput

        from gpu_platform.application.serving_incident_task_return import PROFILE as TASK_RETURN

        body = ServingCpuReuseInput.model_validate(values)
        action = f"user-serving.approve-cpu-reuse:{deployment_id}"
        operation = digest(
            dict(revision=revision, body=body.model_dump(mode="json", exclude_none=True))
        )
        with self.uow() as u:
            actor, d, g, w = UserServingRecoveryService.locked(u, credential, deployment_id)
            previous = u.operations.replay(actor, d["project_id"], action, key, operation)
            if previous is not None:
                return previous
            require(d["revision"] == revision, "RevisionMismatch")
            u.serving_incidents.lock_launch_scope(g["binding"]["user_runtime"])
            row = u.serving_incidents.readmission(g["id"])
            require(row is not None, "IncidentReadmissionRequired")
            decision = row["body"]
            proof = decision["driver_evidence"]
            require(
                str(actor.id) not in {str(w["submitter_id"]), proof.get("evidence_actor_id")}
                and str(actor.id) not in u.serving_incidents.resolution_contributors(g),
                "IndependentIncidentReviewerRequired",
            )
            plan = ServingIncidentService.plan(u, d, g, w)
            target = plan["target"]
            reservation = target["reservation"]
            slot = target["invocation_exposure"]["slot"]
            inherited = {}
            if body.predecessor_deployment_id is not None:
                require(
                    proof["profile"] == "incident-fenced-claim-cancellation/v1" and slot is None
                )
                inherited = self._review_inherited_cpu(u, actor, d, g, w, decision, body)
            else:
                require(body.predecessor_cpu_review_sha256 is None)
                require(
                    proof["profile"] == TASK_RETURN
                    and slot
                    and proof["slot_sha256"] == digest(slot)
                )
            require(
                decision["future_allocations_only"]
                and decision["id"] == str(body.readmission_id)
                and digest(decision) == body.readmission_sha256
                and decision["credit_hold"] == target["credit_hold"]
                and decision["plan_sha256"] == plan["plan_sha256"]
                and reservation["state"] == "Unknown"
                and u.serving_incidents.execution_retirement(g)["retired"]
                and u.serving_incidents.gpu_quota_release(
                    g["id"], f"user-serving.release-gpu-quota:{deployment_id}"
                )
                is not None
            )
            dst = u.serving.get(actor, body.successor_deployment_id, lock=True)
            require(
                dst["state"] == "Draft"
                and not dst["reservation_created"]
                and dst["id"] != d["id"]
                and dst["profile"] == d["profile"] == "user-lws-v1"
                and dst["pool_id"] == d["pool_id"]
                and dst["owner_id"] == d["owner_id"]
                and dst["project_id"] == d["project_id"]
            )
            res = dst["plan"]["resources"]
            requested = (
                res["cpu_millicores_per_node"] * res["nodes_per_group"] * res["replica_groups"]
            )
            require(body.cpu_millicores <= min(requested, reservation["cpu"]))
            if inherited:
                require(requested == body.cpu_millicores)
            reviews = u.serving_incidents.current_cpu_reviews(g["id"], action)
            supersedes = {}
            if body.supersedes_receipt_sha256 is None:
                require(not reviews, "IncidentCpuReuseAlreadyAssigned")
            else:
                require(len(reviews) == 1, "IncidentCpuReuseReviewChanged")
                prior = reviews[0]["detail"]
                require(
                    digest(prior) == body.supersedes_receipt_sha256
                    and prior["readmission_id"] == decision["id"]
                    and prior["reservation_id"] == reservation["id"]
                    and body.cpu_millicores <= prior["cpu_millicores"],
                    "IncidentCpuReuseReviewChanged",
                )
                require(
                    u.serving_incidents.unused_cpu_successor(prior["successor_deployment_id"]),
                    "IncidentPriorSuccessorNotReleased",
                )
                supersedes = dict(
                    supersedes_receipt_sha256=body.supersedes_receipt_sha256,
                    supersedes_deployment_id=prior["successor_deployment_id"],
                )
            require(not u.policy.cpu_reuse(dst["id"]), "IncidentCpuReuseAlreadyAssigned")
            inputs = [{"scope": n} for n in decision["current_identity"]["nodes"]]
            require(
                current(self.catalog, g, inputs) == decision["current_identity"],
                "IncidentCurrentChanged",
            )
            receipt = dict(
                **supersedes,
                **inherited,
                profile="incident-successor-cpu-reuse/v1",
                successor_deployment_id=str(dst["id"]),
                reservation_id=reservation["id"],
                readmission_id=decision["id"],
                readmission_sha256=digest(decision),
                cpu_millicores=body.cpu_millicores,
                attempt_id=str(g["attempt_id"]),
                incident_id=decision["incident_id"],
                credit_hold_released=False,
                settlement_approved=False,
                reason=body.reason,
            )
            u.operations.audit(actor, d["project_id"], action, g["id"], receipt)
            u.operations.remember(actor, d["project_id"], action, key, operation, receipt)
            u.commit()
            return receipt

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
                        if cut["readmission"].get("pre_native_non_acquisition_verified") is True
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
