from collections.abc import Callable
from uuid import UUID

from gpu_platform.application.ports import Runtime, UnitOfWork
from gpu_platform.domain.models import Actor


class Worker:
    def __init__(self, uow: Callable[[], UnitOfWork], runtime: Runtime, lease_seconds: int = 30):
        self.uow, self.runtime, self.lease_seconds = uow, runtime, lease_seconds

    def once(self, after_effect: Callable | None = None) -> bool:
        with self.uow() as u:
            delivery = u.operations.claim(self.lease_seconds)
            u.commit()
        if delivery is None:
            return False
        try:
            result = self.runtime.apply(delivery)
        except Exception as error:
            with self.uow() as u:
                u.operations.retry(delivery, type(error).__name__)
                u.commit()
            return True
        if after_effect:
            after_effect()  # fault-injection point: external effect succeeded, local ACK absent
        with self.uow() as u:
            # Same order as user mutations: workload before outbox row.
            actor = Actor(delivery.tenant_id, UUID(delivery.payload["submitter_id"]), "worker")
            current = u.workloads.get(actor, delivery.workload_id, lock=True)
            if not u.operations.owned(delivery):
                return True
            if current["generation"] != delivery.generation:
                u.operations.complete(delivery, False)
                u.commit()
                return True
            expected = "Cancel" if delivery.action == "Stop" else "Run"
            if result.applied_generation != delivery.generation or result.desired != expected:
                u.operations.retry(delivery, "RuntimeNotApplied")
                u.commit()
                return True
            if delivery.action == "Stop" and not result.release_verified:
                u.workloads.release_unknown(delivery.workload_id)
                u.operations.retry(delivery, "ReleaseUnverified")
                u.commit()
                return True
            applied = u.workloads.observe(
                delivery.workload_id, delivery.generation, delivery.action == "Stop"
            )
            u.operations.complete(delivery, applied)
            u.commit()
        return True

    def reconcile(self) -> int:
        with self.uow() as u:
            n = u.operations.reconcile()
            u.commit()
            return n
