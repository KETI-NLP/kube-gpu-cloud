from collections.abc import Callable
from uuid import UUID

from gpu_platform.application.admission import require_dispatchable
from gpu_platform.application.investigations import (
    EVIDENCE_ERRORS,
    quarantine,
    record_issue,
    recovered,
)
from gpu_platform.application.ports import Runtime, UnitOfWork
from gpu_platform.application.scheduler import Scheduler
from gpu_platform.application.serving_groups import ServingGroupWorker
from gpu_platform.application.serving_reservations import ServingReservations
from gpu_platform.application.user_reservations import UserReservations
from gpu_platform.domain.models import Actor, Problem


class Worker:
    def __init__(self, uow: Callable[[], UnitOfWork], runtime: Runtime, lease_seconds: int = 30):
        self.uow, self.runtime, self.lease_seconds = uow, runtime, lease_seconds
        self.user_reservations = UserReservations(uow)

    def once(self, after_effect: Callable | None = None) -> bool:
        with self.uow() as u:
            delivery = u.operations.claim(self.lease_seconds)
            u.commit()
        if delivery is None:
            return False
        try:
            from gpu_platform.application.user_execution import before_dispatch

            if not before_dispatch(self.uow, delivery):
                with self.uow() as u:
                    u.operations.complete(delivery, False)
                    u.commit()
                return True
            result = self.runtime.apply(delivery)
        except Exception as error:
            if isinstance(error, Problem) and error.code in EVIDENCE_ERRORS:
                quarantine(self.uow, self.candidate(delivery), error.code, delivery=delivery)
                return True
            with self.uow() as u:
                # Keep a typed domain code for operator diagnostics; never store
                # exception text, which may contain credentials or remote responses.
                u.operations.retry(
                    delivery, error.code if isinstance(error, Problem) else type(error).__name__
                )
                u.commit()
            return True
        if result is None:
            with self.uow() as u:
                u.operations.defer(delivery)
                u.commit()
            return True
        if after_effect:
            after_effect()  # fault-injection point: external effect succeeded, local ACK absent
        try:
            return self.accept(delivery, result)
        except Problem as error:
            if error.code not in EVIDENCE_ERRORS:
                raise
            quarantine(
                self.uow, self.candidate(delivery), error.code, delivery=delivery, result=result
            )
            return True

    @staticmethod
    def candidate(delivery):
        return {
            "id": delivery.workload_id,
            "attempt_id": delivery.attempt_id,
            "tenant_id": delivery.tenant_id,
            "submitter_id": UUID(delivery.payload["submitter_id"]),
        }

    def accept(self, delivery, result):
        with self.uow() as u:
            # Same order as user mutations: workload before outbox row.
            actor = Actor(delivery.tenant_id, UUID(delivery.payload["submitter_id"]), "worker")
            u.credit_execution.lock(actor.tenant_id)
            current = u.workloads.get(actor, delivery.workload_id, lock=True)
            require_dispatchable(current)
            reservation = u.policy.lock_reservation(delivery.attempt_id)
            if not u.operations.owned(delivery):
                return True
            released = u.accounting.record(current, result, reservation)
            u.credit_execution.sync(current)
            if result.allocations and reservation and reservation["state"] != "Released":
                u.policy.bind(delivery.attempt_id)
            if current["generation"] != delivery.generation:
                u.operations.complete(delivery, False)
                u.commit()
                return True
            expected = "Cancel" if delivery.action == "Stop" else "Run"
            if result.applied_generation != delivery.generation or result.desired != expected:
                u.operations.retry(delivery, "RuntimeNotApplied")
                u.commit()
                return True
            if delivery.action == "Stop" and not released:
                u.policy.unknown(delivery.attempt_id)
                u.credit_execution.unknown(delivery.attempt_id)
                u.workloads.release_unknown(delivery.workload_id)
                u.workloads.waiting(delivery.workload_id, "ReleaseUnverified")
                record_issue(u, current, actor, "ReleaseUnverified", result)
                u.operations.retry(delivery, "ReleaseUnverified")
                u.commit()
                return True
            if result.outcome and released and current["desired"] == "Run":
                u.policy.release(delivery.attempt_id)
                u.credit_execution.sync(current, release=True)
                u.workloads.finish(current["id"], delivery.generation, result.outcome)
                recovered(u, current, actor)
                u.operations.complete(delivery, True)
                u.operations.audit(
                    actor,
                    current["project_id"],
                    "runtime.finished",
                    current["id"],
                    {"outcome": result.outcome},
                )
                u.commit()
                return True
            if delivery.action == "Authorize":
                if not result.allocations:
                    u.operations.retry(delivery, "AllocationNotStarted")
                    u.commit()
                    return True
                u.workloads.running(delivery.workload_id)
                applied = True
            else:
                if delivery.action == "Stop":
                    u.policy.release(delivery.attempt_id)
                    u.credit_execution.sync(current, release=True)
                applied = u.workloads.observe(
                    delivery.workload_id, delivery.generation, delivery.action == "Stop"
                )
            if delivery.action == "Stop" and applied:
                recovered(u, current, actor)
            u.operations.complete(delivery, applied)
            if applied:
                u.operations.audit(
                    actor,
                    current["project_id"],
                    "runtime." + delivery.action.lower(),
                    delivery.workload_id,
                    {
                        "command_id": str(delivery.command_id),
                        "generation": delivery.generation,
                        "execution_mode": current["execution_mode"],
                    },
                )
            u.commit()
        return True

    def reconcile(self) -> int:
        with self.uow() as u:
            n = u.operations.reconcile()
            u.commit()
            return n

    def cycle(self) -> bool:
        changed = self.user_reservations.reconcile()
        changed += ServingReservations(self.uow).reconcile()
        changed += ServingGroupWorker(self.uow, None).reconcile()
        Scheduler(self.uow, self.runtime).tick()
        applied = self.once()
        return bool(changed) or applied
