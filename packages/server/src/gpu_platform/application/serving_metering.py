"""Signed serving metering and independently reviewed settlement; never launches work."""

from datetime import datetime
from uuid import UUID

from gpu_platform_evidence import digest
from gpu_platform_evidence.serving import verify

from gpu_platform.application.credits import CreditService, public
from gpu_platform.application.investigations import recovered
from gpu_platform.application.service import Service
from gpu_platform.domain.models import Problem, RuntimeResult
from gpu_platform.domain.serving_metering import (
    bounded,
    context,
    release,
    require,
    resources,
    usage,
)


class ServingMeteringService(CreditService):
    def __init__(self, uow, usage_candidates=None, release_candidates=None):
        super().__init__(uow)
        self.usage_candidates = usage_candidates
        self.release_candidates = release_candidates

    @staticmethod
    def active(u, actor, source):
        owner = u.identity.principal(actor, source["owner_id"])
        require(not source["disabled"] and not owner["disabled"], "ServingSourceRevoked")

    @staticmethod
    def signature(source, kind, body, signature):
        bounded(body)
        try:
            verify(source["public_key"], kind, body, signature)
        except ValueError:
            raise Problem(
                "InvalidServingSignature", 422, "추론 증거 서명이 유효하지 않습니다."
            ) from None

    def read(self, credential, deployment_id, *, request_id=None, page=False, after=None, limit=50):
        with self.uow() as u:
            u.credit_management.read_snapshot()
            actor = self.actor(u, credential)
            deployment = u.serving.get(actor, deployment_id)
            self.project(u, actor, deployment["project_id"])
            group = u.serving_groups.get(actor.tenant_id, deployment_id)
            if request_id:
                return public(u.serving_metering.get(group["id"], request_id))
            if page:
                rows = u.serving_metering.page(group["id"], after, limit + 1)
                return public(
                    {
                        "items": rows[:limit],
                        "next_after_id": rows[limit - 1]["id"] if len(rows) > limit else None,
                    }
                )
            return public(
                {
                    "group_id": group["id"],
                    "context_hash": context(group),
                    "sources": u.serving_metering.sources(group["id"]),
                    "latest_report": u.serving_metering.latest(group["id"]),
                    "hold": u.credit_execution.hold(group["attempt_id"]),
                    "release_verified": group["state"] == "Settled",
                    "endpoint_ready": False,
                    "evidence_contract": "serving-node-journal-v1",
                    "resources_per_rank": resources(group, deployment),
                }
            )

    def incident_evidence(self, credential, deployment_id, incident_id, lws_uid):
        """Inventory current signed heads in this project's custody for the original attempt."""
        with self.uow() as u:
            u.credit_management.read_snapshot()
            actor = self.actor(u, credential)
            u.identity.require_admin(actor)
            deployment = u.serving.get(actor, deployment_id)
            self.project(u, actor, deployment["project_id"])
            group = u.serving_groups.get(actor.tenant_id, deployment_id)
            incident = u.serving_incidents.latest(group["id"])
            require(
                incident
                and incident["body"]["id"] == str(incident_id)
                and group["lws_uid"] == lws_uid
                and deployment["profile"] == "user-lws-v1",
                "ServingEvidenceScopeMismatch",
            )
            ranks = [{"rank": i, "allocation_heads": [], "release_facts": []} for i in (0, 1)]
            for row, _ in u.allocation_authority.project_heads(group):
                ranks[row["rank"]]["allocation_heads"].append(
                    {
                        "receipt_hash": row["raw"]["receipt_hash"],
                        "ended_at": row["ended_at"],
                    }
                )
            for fact in u.release_authority.current(group, project_only=True):
                ranks[fact["allocation"]["rank"]]["release_facts"].append(
                    {
                        "receipt_hash": fact["raw"]["receipt_hash"],
                        "capability": fact["capability"],
                    }
                )
            return public(
                dict(
                    incident_id=incident_id,
                    lws_uid=lws_uid,
                    group_id=group["id"],
                    attempt_id=group["attempt_id"],
                    ranks=ranks,
                    physical_return_verified=False,
                    settlement_authorized=False,
                )
            )

    def usage_draft(self, credential, deployment_id, group_id, lws_uid, publisher_id=None):
        """Prepare a repeatable unsigned report from the two original signed node heads."""
        with self.uow() as u:
            u.credit_management.read_snapshot()
            actor = self.actor(u, credential)
            deployment = u.serving.get(actor, deployment_id)
            group = u.serving_groups.get(actor.tenant_id, deployment_id)
            sources = u.serving_metering.sources(group["id"])
            publisher = next((s for s in sources if s["kind"] == "usage"), None)
            if publisher_id is not None and (
                publisher is None
                or publisher["id"] != publisher_id
                or actor.id != publisher["owner_id"]
            ):
                raise Problem(
                    "ServingObserverRequired", 403, "등록된 사용량 발행자 자격이 필요합니다."
                )
            if publisher is None or actor.id != publisher["owner_id"]:
                u.identity.require_admin(actor)
                self.project(u, actor, deployment["project_id"])
            require(
                deployment["profile"] == "user-lws-v1"
                and group["id"] == group_id
                and group["lws_uid"] == lws_uid,
                "ServingEvidenceScopeMismatch",
            )
            require(self.usage_candidates is not None, "ServingUsageAuthorityUnavailable")
            heads = u.allocation_authority.project_heads(group)
            rank_counts = [sum(row["rank"] == rank for row, _ in heads) for rank in (0, 1)]
            pending = []
            if publisher is None:
                pending.append("UsagePublisherMissing")
            else:
                self.active(u, actor, publisher)
            for rank, count in enumerate(rank_counts):
                if count != 1:
                    pending.append(f"Allocation{'Missing' if count == 0 else 'Ambiguous'}:{rank}")
            if pending:
                return {"group_id": str(group_id), "reason_codes": pending, "draft": None}

            require(
                group["state"] not in {"Pending", "Stopped", "Settled"}, "ServingMeteringClosed"
            )
            require(u.serving_incidents.resolution(group_id) is None, "ServingIncidentResolved")
            require(
                not u.serving_incidents.execution_retirement(group)["retired"],
                "ServingIncidentInProgress",
            )
            previous = u.serving_metering.latest(group_id)
            ranks = []
            open_observations = []
            for allocation, observed_at in heads:
                row = {
                    k: allocation[k]
                    for k in (
                        "rank",
                        "node_uid",
                        "pod_uid",
                        "gpu",
                        "cpu",
                        "memory",
                        "started_at",
                        "ended_at",
                    )
                }
                row["container_id"] = "containerd://" + allocation["container_id"]
                ranks.append(row)
                if row["ended_at"] is None:
                    open_observations.append(datetime.fromisoformat(observed_at))
            # An open interval is supported only through its node's actual sample.
            observed = (
                min(open_observations)
                if open_observations
                else max(datetime.fromisoformat(t) for _, t in heads)
            )
            assert publisher is not None
            body = dict(
                schema_version=1,
                kind="serving-usage",
                group_id=str(group_id),
                source_id=str(publisher["id"]),
                source_revision=publisher["revision"],
                sequence=previous["sequence"] + 1 if previous else 1,
                previous_hash=previous["body_hash"] if previous else "0" * 64,
                context_hash=context(group),
                observed_at=observed.isoformat(),
                ranks=ranks,
            )
            if previous and all(previous["body"][k] == body[k] for k in ("observed_at", "ranks")):
                return {
                    "group_id": str(group_id),
                    "draft": None,
                    "reason_codes": ["AlreadyReported"],
                }
            assessment = self.usage_candidates.assess(
                u, group, deployment, publisher, body, previous, u.credit_management.now()
            )
            return {
                "group_id": str(group_id),
                "reason_codes": assessment["reason_codes"],
                "draft": assessment["usage_projection"]
                if assessment["state"] == "EligibleForMeteringValidation"
                else None,
            }

    def mutate(self, credential, deployment_id, action, values, revision, key, target=None):
        with self.uow() as u:
            actor = self.actor(u, credential, write=action not in {"report", "attest"})
            deployment = u.serving.get(actor, deployment_id)
            if action not in {"report", "attest"}:
                self.project(u, actor, deployment["project_id"])
            u.credit_execution.lock(actor.tenant_id)
            deployment = u.serving.get(actor, deployment_id, lock=True)
            group = u.serving_groups.get(actor.tenant_id, deployment_id, lock=True)
            w = u.workloads.get(actor, group["workload_id"], lock=True)
            name = f"serving-metering.{action}:{deployment_id}:{target}"
            fingerprint = Service.digest({"values": values, "revision": revision})
            # Source ownership is checked even before returning an idempotent upload response.
            source = None
            if action in {"report", "attest"}:
                bounded(values["body"])
                try:
                    source_id = UUID(values["body"]["source_id"])
                except (ValueError, TypeError, KeyError, AttributeError):
                    raise Problem(
                        "ServingEvidenceInvalid", 422, "관측자 식별자가 필요합니다."
                    ) from None
                source = u.serving_metering.source(group["id"], source_id, lock=True)
                require(
                    actor.policy_admin or actor.id == source["owner_id"], "ServingObserverRequired"
                )
                self.active(u, actor, source)
                require(
                    source["kind"] == ("usage" if action == "report" else "release"),
                    "ServingEvidenceDomainMismatch",
                )
                self.signature(source, source["kind"], values["body"], values["signature"])
            replay = u.operations.replay(actor, group["project_id"], name, key, fingerprint)
            if replay is not None:
                return replay
            if action != "revoke":
                require(
                    u.serving_incidents.resolution(group["id"]) is None,
                    "ServingIncidentResolved",
                )
                require(
                    not u.serving_incidents.execution_retirement(group)["retired"],
                    "ServingIncidentInProgress",
                )
            now = u.credit_management.now()
            if action == "register":
                require(revision == 0, "RevisionMismatch")
                require(group["state"] not in {"Stopped", "Settled"}, "ServingMeteringClosed")
                owner = u.identity.principal(actor, UUID(values["owner_id"]))
                require(
                    not owner["disabled"] and owner["id"] not in {actor.id, w["submitter_id"]},
                    "IndependentServingObserverRequired",
                )
                require(
                    all(
                        str(s["owner_id"]) != values["owner_id"]
                        and s["public_key"] != values["public_key"]
                        for s in u.serving_metering.sources(group["id"])
                    ),
                    "IndependentServingObserverRequired",
                )
                result = u.serving_metering.register(actor, group, values)
            elif action == "revoke":
                source = u.serving_metering.source(group["id"], target, lock=True)
                require(
                    source["revision"] == revision and not source["disabled"], "RevisionMismatch"
                )
                result = u.serving_metering.revoke(source)
            elif action == "report":
                result = self.report(u, group, w, source, values, revision, now, deployment)
            elif action == "challenge":
                require(deployment["revision"] == revision, "RevisionMismatch")
                snapshot = u.serving_metering.snapshot(group, w)
                sources = u.serving_metering.sources(group["id"])
                for s in sources:
                    self.active(u, actor, s)
                require(
                    actor.id not in {w["submitter_id"], *(s["owner_id"] for s in sources)},
                    "SeparationRequired",
                )
                result = u.serving_metering.challenge(
                    actor, group, w, snapshot, values["reason"], now
                )
            elif action in {"attest", "decide"}:
                row = u.serving_metering.get(group["id"], target)
                require(
                    row["revision"] == revision and row["state"] not in {"Approved", "Rejected"},
                    "RevisionMismatch",
                )
                if action == "attest":
                    require(row["state"] == "Pending", "RevisionMismatch")
                    self.validate_release(
                        u, actor, group, w, row, values["body"], values["signature"], now
                    )
                    u.serving_metering.attach(row, values["body"], values["signature"])
                else:
                    sources = u.serving_metering.sources(group["id"])
                    require(
                        actor.id
                        not in {
                            row["requester_id"],
                            w["submitter_id"],
                            *(s["owner_id"] for s in sources),
                        },
                        "SeparationRequired",
                    )
                    if values["decision"] == "Approved":
                        requester = u.identity.principal(actor, row["requester_id"])
                        require(
                            not requester["disabled"] and requester["policy_admin"],
                            "RequesterRevoked",
                        )
                        evidence = u.serving_metering.evidence(row)
                        require(evidence is not None, "ServingReleaseEvidenceRequired")
                        self.validate_release(
                            u, actor, group, w, row, evidence["body"], evidence["signature"], now
                        )
                        self.settle(u, actor, group, w, row, values["reason"])
                    else:
                        u.serving_metering.decide(actor, row, "Rejected", values["reason"])
                result = u.serving_metering.get(group["id"], target)
            else:
                raise ValueError("Unknown serving metering action")
            response = public(result)
            u.operations.remember(actor, group["project_id"], name, key, fingerprint, response)
            u.operations.audit(
                actor,
                group["project_id"],
                "serving-metering." + action,
                group["deployment_id"],
                {
                    "reason": values["reason"],
                    "request_hash": fingerprint,
                    "group_id": str(group["id"]),
                },
            )
            u.commit()
            return response

    def report(self, u, group, w, source, values, revision, now, deployment):
        body = values["body"]
        require(type(body.get("sequence")) is int and 1 <= body["sequence"] <= 10000)
        require(revision == body["sequence"] - 1, "RevisionMismatch")
        old = u.serving_metering.report(group["id"], body["sequence"])
        if old:
            require(
                old["body_hash"] == digest(body) and old["signature"] == values["signature"],
                "ServingEvidenceConflict",
            )
            return self.receipt(old)
        require(
            group["lws_uid"] is not None
            and group["state"] not in {"Stopped", "Settled", "Pending"},
            "ServingMeteringClosed",
        )
        previous = u.serving_metering.latest(group["id"])
        candidate = None
        if self.usage_candidates is not None:
            expected_head = u.serving_metering.candidate_head(group["id"])
            assessment = self.usage_candidates.assess(
                u, group, deployment, source, body, previous, now
            )
            if assessment["state"] != "EligibleForMeteringValidation":
                raise Problem(
                    "ServingUsageCandidateIneligible",
                    409,
                    "사용 후보 증거가 부적격입니다.",
                    details={"reason_codes": assessment.get("reason_codes", ["Unknown"])},
                )
            candidate = u.serving_metering.pin_candidate(group, source, assessment, expected_head)
        allocations, observed = usage(
            body,
            group,
            source,
            previous,
            u.serving_metering.graph(group["id"]),
            u.serving_metering.grant_start(group["attempt_id"]),
            now,
            resources(group, deployment),
        )
        reservation = u.policy.lock_reservation(w["attempt_id"])
        require(
            reservation is not None and reservation["state"] != "Released", "ServingMeteringClosed"
        )
        proof = RuntimeResult(
            w["generation"],
            w["desired"],
            False,
            "signed-serving-node-journal-v1",
            allocations,
            observed,
        )
        u.accounting.record(w, proof, reservation)
        u.credit_execution.sync(w, unknown=True)
        row = u.serving_metering.append(group, source, body, values["signature"])
        event = {"sequence": row["sequence"], "body_hash": row["body_hash"]}
        if candidate:
            event["candidate_digest"] = candidate["candidate_digest"]
        u.serving_groups.event(group["id"], "UsageEvidenceAccepted", event)
        return self.receipt(row)

    @staticmethod
    def receipt(row):
        return {
            "group_id": row["group_id"],
            "sequence": row["sequence"],
            "revision": row["sequence"],
            "body_hash": row["body_hash"],
            "release_verified": False,
        }

    def validate_release(self, u, actor, group, w, row, body, signature, now):
        snapshot = u.serving_metering.snapshot(group, w)
        require(digest(snapshot) == row["source_hash"], "ServingSettlementSourceChanged")
        expected = resources(group, u.serving.get(actor, group["deployment_id"]))
        require(
            all(
                type(rank[k]) is int and rank[k] == value
                for rank in snapshot["allocations"]
                for k, value in expected.items()
            ),
            "ServingResourcePlanMismatch",
        )
        for s in u.serving_metering.sources(group["id"]):
            self.active(u, actor, s)
        source = u.serving_metering.source(group["id"], row["release_source_id"], lock=True)
        self.signature(source, "release", body, signature)
        from gpu_platform.domain.serving_dra_release import KIND as DRA_KIND
        from gpu_platform.domain.serving_dra_release import release as dra_release
        from gpu_platform.domain.serving_operating_release import KIND
        from gpu_platform.domain.serving_operating_release import release as operating_release

        if body.get("kind") == KIND:
            # No permissive legacy/test-mode bypass for an operating settlement.
            require(self.release_candidates is not None, "OperatingCurrentReviewRequired")
            operating_release(body, row, source, now)
        elif body.get("kind") == DRA_KIND:
            require(self.release_candidates is not None, "DRACurrentReviewRequired")
            dra_release(body, row, source, now)
        else:
            release(body, row, source, now)
        if self.release_candidates is not None:
            deployment = u.serving.get(actor, group["deployment_id"])
            assessment = self.release_candidates.assess(
                u, group, deployment, row, source, body, now
            )
            if assessment["state"] != "EligibleForSettlementReview":
                raise Problem(
                    "ServingReleaseCandidateIneligible",
                    409,
                    "반환 후보 증거가 부적격입니다.",
                    details={"reason_codes": assessment.get("reason_codes", ["Unknown"])},
                )
            u.serving_metering.pin_release_candidate(group, row, source, assessment)

    def settle(self, u, actor, group, w, row, reason):
        require(u.serving_incidents.resolution(group["id"]) is None, "ServingIncidentResolved")
        require(
            not u.serving_incidents.execution_retirement(group)["retired"],
            "ServingIncidentInProgress",
        )
        # All measurements are already in the common ledger; absence cannot invent intervals.
        latest = u.serving_metering.latest(group["id"])
        from gpu_platform.domain.models import AllocationEvidence
        from gpu_platform.domain.serving_metering import timestamp

        allocations = tuple(
            AllocationEvidence(
                UUID(r["pod_uid"]),
                r["gpu"],
                r["cpu"],
                r["memory"],
                timestamp(r["started_at"]),
                timestamp(r["ended_at"]),
            )
            for r in latest["body"]["ranks"]
        )
        evidence_kind = u.serving_metering.evidence(row)["body"].get("kind")
        proof = RuntimeResult(
            w["generation"],
            "Cancel",
            True,
            (
                "signed-serving-operating-release-v1"
                if evidence_kind == "serving-operating-release"
                else "signed-serving-dra-release-v1"
                if evidence_kind == "serving-dra-release"
                else "signed-serving-release-v1"
            ),
            allocations,
            timestamp(latest["body"]["observed_at"]),
        )
        reservation = u.policy.lock_reservation(w["attempt_id"])
        require(
            reservation is not None and reservation["state"] != "Released", "ServingMeteringClosed"
        )
        require(u.accounting.record(w, proof, reservation), "ServingEvidenceIncomplete")
        u.credit_execution.sync(w)
        u.policy.release(w["attempt_id"])
        u.credit_execution.sync(w, release=True)
        u.workloads.observe(w["id"], w["generation"], True)
        u.serving_metering.decide(actor, row, "Approved", reason)
        u.serving_groups.transition(group, "Settled", "Stopped")
        u.serving_groups.event(
            group["id"],
            "SettlementApproved",
            {"settlement_id": str(row["id"]), "report_hash": latest["body_hash"]},
        )
        recovered(u, w, actor)
