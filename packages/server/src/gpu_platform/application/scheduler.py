"""Local fake admission and observation coordinator; all writes through owned ports."""

from gpu_platform.application.admission import require_dispatchable, reserve_resources
from gpu_platform.application.investigations import EVIDENCE_ERRORS, quarantine, recovered
from gpu_platform.domain.models import Actor, Problem


class Scheduler:
    def __init__(self, uow, runtime):
        self.uow, self.runtime = uow, runtime

    def admit(self, candidate: dict) -> bool:
        try:
            return self._admit(candidate)
        except Problem as error:
            if error.code not in {
                "QuotaUnavailable",
                "CreditConfigurationMissing",
                "CreditExposureUncertain",
                "Unpriced",
                "PeriodBoundary",
                "CreditInsufficient",
                "BudgetExceeded",
            }:
                raise
            # Failed quota/credit admission has fully rolled back, including price pin/hold.
            with self.uow() as u:
                u.credit_execution.lock(candidate["tenant_id"])
                actor = Actor(candidate["tenant_id"], candidate["submitter_id"], "scheduler")
                w = u.workloads.get(actor, candidate["id"], lock=True)
                if w["phase"] == "Preparing" and w["release_state"] == "NotAllocated":
                    u.workloads.waiting(
                        w["id"],
                        error.code,
                        {**error.details, "as_of": u.credit_management.now().isoformat()}
                        if error.details
                        else None,
                    )
                    u.commit()
            return False

    def _admit(self, candidate: dict) -> bool:
        with self.uow() as u:
            actor = u.identity.for_admission(candidate["tenant_id"], candidate["submitter_id"])
            u.credit_execution.lock(actor.tenant_id)
            w = u.workloads.get(actor, candidate["id"])
            require_dispatchable(w)
            u.identity.authorize(actor, w["project_id"], "submit")
            w = u.workloads.get(actor, candidate["id"], lock=True)
            if (
                w["desired"] != "Run"
                or w["phase"] != "Preparing"
                or w["health"] != "Healthy"
                or w["release_state"] != "NotAllocated"
            ):
                return False
            if u.identity.workload_revoked(w):
                raise Problem("PermissionRevoked", 403, "제출 이후 권한 철회 기록이 있습니다.")
            remaining = u.accounting.workload_time(w)["remaining_ms"]
            grant = reserve_resources(u, actor, w, remaining)
            u.operations.create(
                actor,
                w["project_id"],
                w["id"],
                w["attempt_id"],
                "Authorize",
                w["generation"],
                grant,
            )
            u.operations.audit(
                actor, w["project_id"], "admit", w["id"], {"grant_id": grant["grant_id"]}
            )
            u.commit()
            return True

    def stop(self, candidate, reason):
        actor = Actor(candidate["tenant_id"], candidate["submitter_id"], "scheduler")
        with self.uow() as u:
            u.credit_execution.lock(actor.tenant_id)
            w = u.workloads.get(actor, candidate["id"], lock=True)
            require_dispatchable(w)
            if w["desired"] == "Cancel" or w["phase"] == "Finished":
                return False
            w = u.workloads.cancel(w["id"], reason)
            u.operations.create(
                actor, w["project_id"], w["id"], w["attempt_id"], "Stop", w["generation"]
            )
            u.operations.audit(actor, w["project_id"], "system-stop", w["id"], {"reason": reason})
            u.commit()
            return True

    def observe(self, candidate):
        # Admission credentials may be revoked; cleanup must remain possible without them.
        with self.uow() as u:
            actor = Actor(candidate["tenant_id"], candidate["submitter_id"], "scheduler")
            require_dispatchable(u.workloads.get(actor, candidate["id"]))
        revoked = False
        with self.uow() as u:
            try:
                actor = u.identity.for_admission(candidate["tenant_id"], candidate["submitter_id"])
                w = u.workloads.get(actor, candidate["id"])
                u.identity.authorize(actor, w["project_id"], "submit")
                revoked = u.identity.workload_revoked(w)
                from gpu_platform.application.user_execution import check_execution_policy

                check_execution_policy(u, actor, w)
            except Problem:
                revoked = True
            expired_start = u.policy.start_expired(candidate["attempt_id"])
        if revoked:
            self.stop(candidate, "PermissionRevoked")
        elif expired_start:
            self.stop(candidate, "StartWindowExpired")
        actor = Actor(candidate["tenant_id"], candidate["submitter_id"], "scheduler")
        try:
            result = self.runtime.observe(candidate["attempt_id"])
        except Exception as error:
            code = (
                error.code
                if isinstance(error, Problem) and error.code in EVIDENCE_ERRORS
                else "RuntimeObservationUnavailable"
            )
            quarantine(self.uow, candidate, code)
            return
        with self.uow() as u:
            u.credit_execution.lock(actor.tenant_id)
            w = u.workloads.get(actor, candidate["id"], lock=True)
            reservation = u.policy.lock_reservation(w["attempt_id"])
            if reservation is None or reservation["state"] == "Released":
                return
            released = u.accounting.record(w, result, reservation)
            u.credit_execution.sync(w)
            if (
                result.outcome
                and released
                and w["desired"] == "Run"
                and result.desired == "Run"
                and result.applied_generation == w["generation"]
            ):
                u.policy.release(w["attempt_id"])
                u.credit_execution.sync(w, release=True)
                u.workloads.finish(w["id"], w["generation"], result.outcome)
                recovered(u, w, actor)
                u.operations.audit(
                    actor, w["project_id"], "runtime.finished", w["id"], {"outcome": result.outcome}
                )
                u.commit()
                return
            if result.allocations:
                u.policy.bind(w["attempt_id"])
                u.workloads.running(w["id"])
            u.commit()
        reason = result.stop_reason
        # Fake start rejection and timeout both require central Stop/fence before quota release.
        if reason in {"TimedOut", "StartWindowExpired"}:
            self.stop(candidate, reason)
        else:
            with self.uow() as u:
                w = u.workloads.get(actor, candidate["id"])
                expired = u.accounting.workload_time(w)["remaining_ms"] == 0
            if expired:
                self.stop(candidate, "TimedOut")

    def tick(self):
        with self.uow() as u:
            revoked = u.identity.revoked_workloads()
        for candidate in revoked:
            self.stop(candidate, "PermissionRevoked")
        with self.uow() as u:
            active = u.workloads.candidates(active=True)
            waiting = u.workloads.candidates()
            u.commit()
        for candidate in active:
            try:
                self.observe(candidate)
            except Problem as error:
                quarantine(self.uow, candidate, error.code)
        for candidate in waiting:
            try:
                self.admit(candidate)
            except Problem as error:
                with self.uow() as u:
                    actor = Actor(candidate["tenant_id"], candidate["submitter_id"], "scheduler")
                    w = u.workloads.get(actor, candidate["id"], lock=True)
                    u.workloads.waiting(
                        w["id"],
                        error.code,
                        {**error.details, "as_of": u.credit_management.now().isoformat()}
                        if error.details
                        else None,
                    )
                    u.commit()
