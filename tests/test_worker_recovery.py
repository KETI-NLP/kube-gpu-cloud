from dataclasses import replace
from uuid import UUID

import psycopg
import pytest
from conftest import query
from gpu_platform.application.worker import Worker
from gpu_platform.domain.models import Problem


def expire(h):
    with psycopg.connect(h.dsn) as c:
        c.execute(
            "UPDATE control.outbox SET lease_until=clock_timestamp()-interval '1 second' WHERE state='Claimed'"
        )


def test_cancel_before_prepare_tombstone(h, submit):
    item = submit().json()
    stop = h.service.cancel(h.token, UUID(item["workload_id"]), "test", 1, "cancel")
    assert h.worker.once()
    assert query(h, "SELECT desired,effect_count FROM fake_runtime.executions")[0] == {
        "desired": "Cancel",
        "effect_count": 1,
    }
    assert h.worker.once()
    assert h.service.operation(h.token, UUID(item["operation_id"]))["state"] == "Superseded"
    assert h.service.operation(h.token, UUID(stop["operation_id"]))["state"] == "Succeeded"
    assert query(h, "SELECT effect_count FROM fake_runtime.executions")[0]["effect_count"] == 1


def test_effect_then_crash_reclaims_without_duplicate(h, submit):
    item = submit().json()

    def crash():
        raise RuntimeError("injected after external commit")

    with pytest.raises(RuntimeError, match="injected"):
        h.worker.once(after_effect=crash)
    assert h.service.operation(h.token, UUID(item["operation_id"]))["state"] == "Accepted"
    expire(h)
    assert h.worker.once()
    assert h.service.operation(h.token, UUID(item["operation_id"]))["state"] == "Succeeded"
    assert query(h, "SELECT effect_count FROM fake_runtime.executions")[0]["effect_count"] == 1
    assert query(h, "SELECT lease_epoch FROM control.outbox")[0]["lease_epoch"] == 2


def test_late_worker_cannot_complete_new_claim(h, submit):
    submit()

    def takeover():
        expire(h)
        Worker(h.db.uow, h.runtime).once()

    h.worker.once(after_effect=takeover)
    row = query(h, "SELECT state,lease_epoch FROM control.outbox")[0]
    assert row == {"state": "Done", "lease_epoch": 2}
    assert query(h, "SELECT effect_count FROM fake_runtime.executions")[0]["effect_count"] == 1


def test_command_hash_conflict(h, submit):
    submit()
    with h.db.uow() as u:
        delivery = u.operations.claim(30)
        u.commit()
    h.runtime.apply(delivery)
    with pytest.raises(Problem, match="CommandConflict"):
        h.runtime.apply(replace(delivery, payload={"changed": True}))


def test_deadletter_is_not_success_and_reconcile_recovers(h, submit):
    item = submit().json()

    class Broken:
        def apply(self, delivery):
            raise OSError("injected")

    worker = Worker(h.db.uow, Broken())
    for _ in range(5):
        assert worker.once()
        with psycopg.connect(h.dsn) as c:
            c.execute(
                "UPDATE control.outbox SET available_at=clock_timestamp()-interval '10 minutes'"
            )
    assert query(h, "SELECT state FROM control.outbox")[0]["state"] == "DeadLetter"
    assert h.service.operation(h.token, UUID(item["operation_id"]))["state"] == "Accepted"
    assert h.worker.reconcile() == 1
    with psycopg.connect(h.dsn) as c:
        c.execute("UPDATE control.outbox SET available_at=clock_timestamp()")
    h.worker.once()
    assert h.service.operation(h.token, UUID(item["operation_id"]))["state"] == "Succeeded"


def test_unverified_release_stays_pending(h, submit):
    from gpu_platform.domain.models import RuntimeResult

    item = submit().json()
    stopped = h.service.cancel(h.token, UUID(item["workload_id"]), "test", 1, "cancel")

    class Uncertain:
        def apply(self, delivery):
            return RuntimeResult(delivery.generation, "Cancel", False, "unknown")

    Worker(h.db.uow, Uncertain()).once()
    assert h.service.operation(h.token, UUID(stopped["operation_id"]))["state"] == "Accepted"
    view = h.service.workload(h.token, UUID(item["workload_id"]))
    assert (view["phase"], view["health"], view["release_state"]) == (
        "Stopping",
        "Unknown",
        "ReleaseUnknown",
    )
    assert query(h, "SELECT state FROM control.outbox WHERE action='Stop'")[0]["state"] == "Ready"
