from datetime import datetime
from uuid import UUID

from gpu_platform.application.admission import require_batch
from gpu_platform.application.credits import CreditService, public
from gpu_platform.application.investigations import recovered
from gpu_platform.application.service import Service
from gpu_platform.domain.models import AllocationEvidence, Problem, RuntimeResult


class RecoveryService(CreditService):
    def read(self, token, kind, target, limit=50, after=None):
        with self.uow() as u:
            u.credit_management.read_snapshot()
            actor = self.actor(u, token)
            u.identity.require_admin(actor)
            if kind == "challenge":
                result = u.recovery.get(actor.tenant_id, target)
                self.project(u, actor, result["project_id"])
            elif kind == "requests":
                workload = u.workloads.get(actor, target)
                self.project(u, actor, workload["project_id"])
                rows = u.recovery.page(actor.tenant_id, target, limit + 1, after)
                result = {
                    "items": rows[:limit],
                    "next_after_id": rows[limit - 1]["id"] if len(rows) > limit else None,
                }
            else:
                self.project(u, actor, target)
                if kind == "reconcile":
                    result = u.recovery.reconciliation(actor, target)
                else:
                    rows = u.recovery.issuers(actor.tenant_id, target, limit + 1, after)
                    result = {
                        "items": rows[:limit],
                        "next_after_id": rows[limit - 1]["id"] if len(rows) > limit else None,
                    }
            return public(result)

    def mutate(self, token, action, target, values, revision, key):
        with self.uow() as u:
            actor = self.actor(u, token, write=True)
            if action == "register":
                project = UUID(values["project_id"])
                existing = {}
            elif action == "revoke":
                existing = u.recovery.issuer(actor.tenant_id, target)
                project = existing["project_id"]
            elif action == "challenge":
                existing = u.workloads.get(actor, target, lock=True)
                require_batch(existing)
                project = existing["project_id"]
            else:
                existing = u.recovery.get(actor.tenant_id, target)
                project = existing["project_id"]
            self.project(u, actor, project)
            name = f"recovery.{action}:{target or values.get('id')}"
            fingerprint = Service.digest({"values": values, "revision": revision})
            replay = u.identity.admin_replay(actor, name, key, fingerprint)
            if replay is not None:
                return replay
            if action == "register":
                if revision != 0:
                    raise Problem("RevisionMismatch", 412, "새 키 revision은0입니다.")
                result = u.recovery.register(actor, values)
            elif action == "revoke":
                result = u.recovery.revoke(actor, target, revision)
            elif action == "challenge":
                if revision != existing["revision"]:
                    raise Problem("RevisionMismatch", 412, "작업 revision이 다릅니다.")
                issuer = u.recovery.issuer(actor.tenant_id, values["issuer_id"])
                result = u.recovery.challenge(actor, existing, issuer, values["reason"])
            else:
                if revision != existing["revision"] or existing["state"] in {
                    "Approved",
                    "Rejected",
                }:
                    raise Problem("RevisionMismatch", 412, "복구 요청 revision이 다릅니다.")
                w = u.workloads.get(actor, existing["workload_id"], lock=True)
                require_batch(w)
                if action == "evidence":
                    if existing["state"] != "Pending":
                        raise Problem("RevisionMismatch", 412, "증거는 한 번만 제출할 수 있습니다.")
                    u.recovery.validate(w, existing, values["body"], values["signature"])
                    u.recovery.attach(existing, values["body"], values["signature"])
                else:
                    issuer = u.recovery.issuer(actor.tenant_id, existing["issuer_id"])
                    if actor.id in {existing["requester_id"], issuer["owner_id"]}:
                        raise Problem(
                            "SeparationRequired",
                            403,
                            "요청자/관측자와 다른 관리자가 승인해야 합니다.",
                        )
                    if values["decision"] == "Approved":
                        requester = u.identity.principal(actor, existing["requester_id"])
                        if requester["disabled"] or not requester["policy_admin"]:
                            raise Problem(
                                "RequesterRevoked", 409, "요청자의 현재 권한이 철회됐습니다."
                            )
                        evidence = u.recovery.evidence(existing)
                        if evidence is None:
                            raise Problem("EvidenceRequired", 409, "서명된 종료 증거가 필요합니다.")
                        body = evidence["body"]
                        u.recovery.validate(w, existing, body, evidence["signature"])
                        reservation = u.policy.lock_reservation(w["attempt_id"])
                        allocations = tuple(
                            AllocationEvidence(
                                UUID(a["id"]),
                                a["gpu"],
                                a["cpu"],
                                a["memory"],
                                datetime.fromisoformat(a["started_at"]),
                                datetime.fromisoformat(a["ended_at"]),
                            )
                            for a in body["allocations"]
                        )
                        proof = RuntimeResult(
                            w["generation"],
                            "Cancel",
                            True,
                            "signed-independent-observer",
                            allocations,
                            datetime.fromisoformat(body["observed_at"]),
                        )
                        if not u.accounting.record(w, proof, reservation):
                            raise Problem(
                                "IncompleteReleaseEvidence", 409, "전체 반환 증거가 부족합니다."
                            )
                        u.credit_execution.sync(w)
                        u.policy.release(w["attempt_id"])
                        u.credit_execution.sync(w, release=True)
                        u.workloads.observe(w["id"], w["generation"], True)
                        u.recovery.finish_operations(w)
                        recovered(u, w, actor)
                    u.recovery.decide(actor, existing, values["decision"], values["reason"])
                result = u.recovery.get(actor.tenant_id, target)
            response = public(result)
            u.identity.admin_remember(actor, name, key, response)
            u.operations.audit(
                actor,
                project,
                "recovery." + action,
                result["id"],
                {
                    "reason": values["reason"],
                    "revision": response.get("revision"),
                    "request_hash": fingerprint,
                },
            )
            u.commit()
            return response
