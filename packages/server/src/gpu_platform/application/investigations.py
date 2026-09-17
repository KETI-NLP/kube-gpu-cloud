import hashlib
import json
from dataclasses import asdict

from gpu_platform.application.service import Service
from gpu_platform.domain.models import Actor, Problem

EVIDENCE_ERRORS = frozenset(
    {
        "InvalidRuntimeObservation",
        "InvalidAllocationEvidence",
        "DuplicateAllocationIdentity",
        "AllocationConflict",
        "LateAllocationAfterRelease",
        "AllocationEnvelopeExceeded",
    }
)


def record_issue(u, workload, actor, code, result=None):
    fingerprint = (
        Service.digest(json.loads(json.dumps(asdict(result), default=str)))
        if result is not None
        else None
    )
    case, changed = u.investigations.open(workload, actor, code, fingerprint)
    if changed:
        u.operations.audit(
            actor,
            workload["project_id"],
            "investigation.opened",
            workload["id"],
            {"case_id": str(case["id"]), "error_code": code, "revision": case["revision"]},
        )
    return case


def recovered(u, workload, actor):
    case = u.investigations.recover(workload, actor)
    if case:
        u.operations.audit(
            actor,
            workload["project_id"],
            "investigation.recovered",
            workload["id"],
            {"case_id": str(case["id"]), "revision": case["revision"]},
        )


def quarantine(uow, candidate, code, *, delivery=None, result=None):
    """Called after the failing transaction has rolled back; never clears reservations."""
    actor = Actor(candidate["tenant_id"], candidate["submitter_id"], "observation-worker")
    with uow() as u:
        u.credit_execution.lock(actor.tenant_id)
        workload = u.workloads.get(actor, candidate["id"], lock=True)
        if workload["attempt_id"] != candidate["attempt_id"]:
            return
        reservation = u.policy.lock_reservation(workload["attempt_id"])
        if delivery and not u.operations.owned(delivery):
            return
        # Preserve an already verified release; a late invalid snapshot cannot reopen quota.
        if reservation is None or reservation["state"] != "Released":
            u.policy.unknown(workload["attempt_id"])
            u.credit_execution.unknown(workload["attempt_id"])
            u.workloads.release_unknown(workload["id"])
            u.workloads.waiting(workload["id"], code)
        record_issue(u, workload, actor, code, result)
        if delivery:
            u.operations.retry(delivery, code)
        u.commit()


class Investigations:
    def __init__(self, uow):
        self.uow = uow

    @staticmethod
    def actor(u, token, write=False):
        actor = u.identity.authenticate(hashlib.sha256(token.encode()).hexdigest())
        if write:
            u.identity.require_admin(actor)
        return actor

    @staticmethod
    def access(u, actor, project):
        if actor.policy_admin:
            u.identity.project_exists(actor, project)
        else:
            u.identity.authorize(actor, project, "view")

    def read(self, token, workload_id, *, limit=None, after=0):
        with self.uow() as u:
            actor = self.actor(u, token)
            workload = u.workloads.get(actor, workload_id)
            self.access(u, actor, workload["project_id"])
            case = u.investigations.get(workload)
            if case is None:
                raise Problem("NotFound", 404, "이 작업의 조사 사건이 없습니다.")
            if limit is None:
                return case
            rows = u.investigations.events(case, limit + 1, after)
            return {
                "items": rows[:limit],
                "next_after_revision": rows[limit - 1]["revision"] if len(rows) > limit else None,
            }

    def page(self, token, project, limit, after):
        with self.uow() as u:
            actor = self.actor(u, token)
            self.access(u, actor, project)
            rows = u.investigations.page(actor, project, limit + 1, after)
            return {
                "items": rows[:limit],
                "next_after_id": rows[limit - 1]["id"] if len(rows) > limit else None,
            }

    def change(self, token, workload_id, values, key, revision=None):
        with self.uow() as u:
            actor = self.actor(u, token, write=True)
            workload = u.workloads.get(actor, workload_id)
            self.access(u, actor, workload["project_id"])
            action = f"investigation:{'open' if revision is None else 'review'}:{workload_id}"
            digest = Service.digest({"revision": revision, "values": values})
            previous = u.identity.admin_replay(actor, action, key, digest)
            if previous is not None:
                return previous
            workload = u.workloads.get(actor, workload_id, lock=True)
            case = u.investigations.get(workload)
            if revision is None:
                if workload["health"] != "Unknown" or workload["release_state"] != "ReleaseUnknown":
                    raise Problem(
                        "InvestigationNotRequired",
                        409,
                        "반환 미확인 작업만 조사 개설할 수 있습니다.",
                    )
                if case is None or case["state"] != "Open":
                    case = record_issue(u, workload, actor, "OperatorReviewRequested")
            else:
                if case is None:
                    raise Problem("NotFound", 404, "조사 사건이 없습니다.")
                case = u.investigations.review(case, actor, revision, values)
            response = json.loads(json.dumps(case, default=str))
            u.identity.admin_remember(actor, action, key, response)
            u.operations.audit(
                actor,
                workload["project_id"],
                "investigation.review" if revision is not None else "investigation.open_requested",
                workload_id,
                {"case_id": str(case["id"]), "revision": case["revision"], **values},
            )
            u.commit()
            return response
