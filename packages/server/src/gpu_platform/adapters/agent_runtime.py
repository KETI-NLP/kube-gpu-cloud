from datetime import datetime
from uuid import UUID

from gpu_platform.domain.models import AllocationEvidence, Problem, RuntimeResult


def decode_result(body):
    try:
        return _decode_result(body)
    except (KeyError, ValueError, TypeError, OverflowError):
        raise Problem(
            "InvalidRuntimeObservation", 409, "Runtime 관측 형식이 잘못되었습니다."
        ) from None


def _decode_result(body):
    if body is None:
        return None
    allocations = tuple(
        AllocationEvidence(
            UUID(r["id"]),
            r["gpu"],
            r["cpu"],
            r["memory"],
            datetime.fromisoformat(r["started_at"]),
            datetime.fromisoformat(r["ended_at"]) if r["ended_at"] else None,
        )
        for r in body["allocations"]
    )
    return RuntimeResult(
        body["applied_generation"],
        body["desired"],
        body["release_verified"],
        body["evidence"],
        allocations,
        datetime.fromisoformat(body["observed_at"]),
        body["stop_reason"],
        body.get("outcome"),
    )


class RoutedRuntime:
    def __init__(self, uow, local):
        self.uow, self.local = uow, local

    def apply(self, delivery):
        with self.uow() as u:
            agent = u.agents.binding(delivery.attempt_id)
            if agent:
                result = u.agents.enqueue(delivery)
                u.commit()
                return decode_result(result)
        return self.local.apply(delivery)

    def observe(self, attempt_id):
        with self.uow() as u:
            if u.agents.binding(attempt_id):
                return decode_result(u.agents.snapshot(attempt_id))
        return self.local.observe(attempt_id)
