from concurrent.futures import ThreadPoolExecutor
from dataclasses import replace
from datetime import UTC, datetime, timedelta
from uuid import UUID, uuid4

import psycopg
import pytest
from gpu_platform.adapters.postgres.bootstrap import ALICE, TENANT
from gpu_platform.application.scheduler import Scheduler
from gpu_platform.domain.models import Actor, AllocationEvidence, Problem, RuntimeResult
from psycopg.rows import dict_row


def query(h, statement, args=()):
    with psycopg.connect(h.dsn, row_factory=dict_row) as c:
        cursor = c.execute(statement, args)
        return cursor.fetchall() if cursor.description else []


def prepared(h, submit, key="one", **body):
    response = submit(key, {"project_id": h.project, **body})
    assert response.status_code == 202, response.text
    assert h.worker.once()
    wid = UUID(response.json()["workload_id"])
    with h.db.uow() as u:
        return u.workloads.get(Actor(TENANT, ALICE, "alice"), wid)


def running(h, submit, **body):
    w = prepared(h, submit, **body)
    assert Scheduler(h.db.uow, h.runtime).admit(w)
    assert h.worker.once()
    return w


def record(h, w, result, *, rollback=False, release=False):
    with h.db.uow() as u:
        w = u.workloads.get(Actor(TENANT, ALICE, "alice"), w["id"], lock=True)
        reservation = u.policy.lock_reservation(w["attempt_id"])
        proof = u.accounting.record(w, result, reservation)
        if release and proof:
            u.policy.release(w["attempt_id"])
        if not rollback:
            u.commit()
        return proof


def test_fifty_concurrent_admissions_cannot_oversubscribe(h, submit):
    jobs = [prepared(h, submit, str(i)) for i in range(50)]
    query(h, "UPDATE control.quota_buckets SET gpu_cap=1 WHERE scope_type='physical'")
    scheduler = Scheduler(h.db.uow, h.runtime)
    with ThreadPoolExecutor(max_workers=50) as pool:
        accepted = list(pool.map(scheduler.admit, jobs))
    assert sum(accepted) == 1
    assert query(h, "SELECT count(*) AS n FROM control.grants")[0]["n"] == 1
    assert query(h, "SELECT max(reserved_gpu) AS n FROM control.quota_buckets")[0]["n"] == 1
    winner = jobs[accepted.index(True)]
    with ThreadPoolExecutor(max_workers=20) as pool:
        assert not any(pool.map(scheduler.admit, [winner] * 50))
    assert query(h, "SELECT count(*) AS n FROM control.reservations")[0]["n"] == 1


def test_personal_limit_is_shared_between_projects(h, submit):
    query(
        h,
        "INSERT INTO control.memberships VALUES (%s,%s,%s,'researcher')",
        (TENANT, h.other_project, ALICE),
    )
    first = prepared(h, submit)
    second = prepared(h, submit, "second", project_id=h.other_project)
    query(
        h,
        "UPDATE control.quota_buckets SET gpu_cap=1 WHERE scope_type='principal' AND scope_id=%s",
        (ALICE,),
    )
    scheduler = Scheduler(h.db.uow, h.runtime)
    assert scheduler.admit(first)
    assert not scheduler.admit(second)


def test_pool_aliases_share_physical_capacity(h, submit):
    first = prepared(h, submit)
    second = prepared(
        h, submit, "alias", resources={"pool_id": "33333333-3333-4333-8333-333333333334"}
    )
    query(h, "UPDATE control.quota_buckets SET gpu_cap=1 WHERE scope_type='physical'")
    scheduler = Scheduler(h.db.uow, h.runtime)
    assert scheduler.admit(first)
    assert not scheduler.admit(second)


@pytest.mark.parametrize(
    "column,value,code",
    [
        ("cpu_cap", 999, "QuotaRequestTooLarge"),
        ("memory_cap", 1000, "QuotaRequestTooLarge"),
        ("max_elapsed_ms", 100, "TimeLimitExceeded"),
    ],
)
def test_submit_rejects_resource_and_time_caps(h, submit, column, value, code):
    # Column is from the static test parameter list, never an API input.
    query(h, f"UPDATE control.quota_buckets SET {column}=%s WHERE scope_type='project'", (value,))
    response = submit()
    assert response.status_code == 422
    assert response.json()["error"]["code"] == code
    assert query(h, "SELECT count(*) AS n FROM control.workloads")[0]["n"] == 0


def test_quota_admin_revision_idempotency_and_shrink(h, submit):
    running(h, submit)
    items = h.client.get(
        "/api/v1/quotas", params={"project_id": h.project}, headers=h.headers
    ).json()["items"]
    project = next(i for i in items if i["scope_type"] == "project")
    path = "/api/v1/quota-buckets/" + project["id"]
    body = {
        "project_id": h.project,
        "gpu_cap": 0,
        "cpu_cap": 32000,
        "memory_cap": 68719476736,
        "max_elapsed_ms": 3600000,
        "reason": "maintenance",
    }
    headers = {**h.headers, "If-Match": '"1"', "Idempotency-Key": "shrink"}
    assert h.client.patch(path, json=body, headers=headers).status_code == 403
    headers["Authorization"] = "Bearer " + h.operator
    result = h.client.patch(path, json=body, headers=headers)
    assert result.status_code == 200, result.text
    assert h.client.patch(path, json=body, headers=headers).json() == result.json()
    headers["Idempotency-Key"] = "stale"
    assert h.client.patch(path, json=body, headers=headers).status_code == 412
    assert (
        query(h, "SELECT reserved_gpu FROM control.quota_buckets WHERE id=%s", (project["id"],))[0][
            "reserved_gpu"
        ]
        == 1
    )
    assert submit("new").status_code == 422
    assert (
        query(h, "SELECT detail FROM control.audit WHERE action='quota.update'")[0]["detail"][
            "reason"
        ]
        == "maintenance"
    )
    physical = next(i for i in items if i["scope_type"] == "physical")
    assert (
        h.client.patch(
            "/api/v1/quota-buckets/" + physical["id"], json=body, headers=headers
        ).status_code
        == 404
    )


def test_unknown_retains_quota_then_reconciles(h, submit):
    w = running(h, submit)

    class Disconnected:
        def observe(self, attempt):
            raise ConnectionError("injected outage")

    Scheduler(h.db.uow, Disconnected()).observe(w)
    assert query(h, "SELECT state FROM control.reservations")[0]["state"] == "Unknown"
    assert h.service.usage(h.token, UUID(h.project))["reserved_gpu_units"] == 1
    Scheduler(h.db.uow, h.runtime).observe(w)
    assert query(h, "SELECT state FROM control.reservations")[0]["state"] == "Bound"
    h.service.cancel(h.token, w["id"], "done", 1, "cancel")
    assert h.worker.once()
    usage = h.service.usage(h.token, UUID(h.project))
    assert usage["reserved_gpu_units"] == 0
    assert int(usage["settled_gpu_ms"]) > 0
    assert usage["provisional_gpu_ms"] == "0"


def test_timeout_requires_release_and_preserves_overrun(h, submit, monkeypatch):
    w = running(h, submit, limits={"max_allocated_ms": 10000})
    deadline = query(h, "SELECT deadline FROM fake_runtime.executions")[0]["deadline"]
    monkeypatch.setattr(h.runtime, "_clock", lambda c: deadline + timedelta(seconds=2))
    Scheduler(h.db.uow, h.runtime).observe(w)
    assert h.service.usage(h.token, UUID(h.project))["reserved_gpu_units"] == 1
    assert h.worker.once()
    view = h.service.workload(h.token, w["id"])
    assert view["outcome"] == "TimedOut"
    assert view["time"]["consumed_ms"] == 12000
    assert view["time"]["overrun_ms"] == 2000
    assert h.service.usage(h.token, UUID(h.project))["reserved_gpu_units"] == 0


def test_cancel_before_authorize_releases_without_allocations(h, submit):
    w = prepared(h, submit)
    assert Scheduler(h.db.uow, h.runtime).admit(w)
    h.service.cancel(h.token, w["id"], "cancel before allocation", 1, "cancel")
    assert h.worker.once()  # Stop has higher priority than Authorize.
    assert h.worker.once()  # Stale Authorize cannot escape the cancellation fence.
    assert query(h, "SELECT count(*) AS n FROM fake_runtime.allocations")[0]["n"] == 0
    assert h.service.usage(h.token, UUID(h.project))["settled_gpu_ms"] == "0"
    assert query(h, "SELECT state FROM control.reservations")[0]["state"] == "Released"


def test_disabled_submitter_is_rechecked_before_admission(h, submit):
    w = prepared(h, submit)
    query(h, "UPDATE control.principals SET disabled=true WHERE id=%s", (ALICE,))
    with pytest.raises(Problem):
        Scheduler(h.db.uow, h.runtime).admit(w)
    assert query(h, "SELECT count(*) AS n FROM control.reservations")[0]["n"] == 0


def test_revocation_stops_running_work_but_cleanup_remains_authorized(h, submit):
    w = running(h, submit)
    query(h, "UPDATE control.principals SET disabled=true WHERE id=%s", (ALICE,))
    Scheduler(h.db.uow, h.runtime).observe(w)
    assert (
        query(h, "SELECT stop_reason FROM control.workloads")[0]["stop_reason"]
        == "PermissionRevoked"
    )
    assert h.worker.once()
    assert query(h, "SELECT state FROM control.reservations")[0]["state"] == "Released"


def test_month_split_duplicate_evidence_atomic_rollback_and_append_only(h, submit):
    w = prepared(h, submit)
    assert Scheduler(h.db.uow, h.runtime).admit(w)
    start = datetime(2026, 9, 30, 23, 59, 59, tzinfo=UTC)
    evidence = AllocationEvidence(uuid4(), 1, 1000, 1024, start, start + timedelta(seconds=2))
    result = RuntimeResult(1, "Cancel", True, "test-proof", (evidence,), evidence.ended_at)
    assert record(h, w, result, rollback=True, release=True)
    assert query(h, "SELECT count(*) AS n FROM control.ledger")[0]["n"] == 0
    assert query(h, "SELECT state FROM control.reservations")[0]["state"] == "Held"
    assert record(h, w, result, release=True)
    assert record(h, w, result, release=True)
    ledger = query(h, "SELECT * FROM control.ledger ORDER BY segment_start")
    assert len(ledger) == 2
    assert [r["gpu_ms"] for r in ledger] == [1000, 1000]
    assert sum(r["cpu_millicore_ms"] for r in ledger) == 2000000
    assert h.service.usage(h.token, UUID(h.project))["settled_gpu_ms"] == "2000"
    with pytest.raises(psycopg.Error):
        query(h, "DELETE FROM control.ledger")
    with pytest.raises(psycopg.Error):
        query(h, "UPDATE control.ledger SET gpu_ms=0")
    with pytest.raises(Problem, match="AllocationConflict"):
        record(
            h,
            w,
            replace(
                result, allocations=(replace(evidence, ended_at=start + timedelta(seconds=1)),)
            ),
        )


def test_old_snapshot_cannot_reopen_interval_or_regress_observed_time(h, submit):
    w = prepared(h, submit)
    assert Scheduler(h.db.uow, h.runtime).admit(w)
    start = datetime(2026, 9, 1, tzinfo=UTC)
    evidence = AllocationEvidence(uuid4(), 1, 1000, 1024, start, None)
    result = RuntimeResult(1, "Run", False, "test", (evidence,), start + timedelta(seconds=10))
    record(h, w, result)
    record(h, w, replace(result, observed_at=start + timedelta(seconds=5)))
    assert (
        query(h, "SELECT observed_until FROM control.usage_intervals")[0]["observed_until"]
        == result.observed_at
    )
    closed = replace(
        result, allocations=(replace(evidence, ended_at=result.observed_at),), release_verified=True
    )
    assert record(h, w, closed)
    assert not record(h, w, result)  # no release flag in older snapshot
    assert (
        query(h, "SELECT ended_at FROM control.usage_intervals")[0]["ended_at"]
        == result.observed_at
    )
    assert query(h, "SELECT count(*) AS n FROM control.ledger")[0]["n"] == 1


def test_incomplete_release_snapshot_cannot_free_known_allocation(h, submit):
    w = running(h, submit)
    result = RuntimeResult(2, "Cancel", True, "incomplete", (), datetime.now(UTC))
    assert not record(h, w, result, release=True)
    assert query(h, "SELECT state FROM control.reservations")[0]["state"] == "Bound"


def test_authorize_crash_restart_does_not_extend_deadline_or_duplicate_usage(h, submit):
    from gpu_platform.application.worker import Worker

    w = prepared(h, submit)
    assert Scheduler(h.db.uow, h.runtime).admit(w)

    def crash():
        raise RuntimeError("after allocation commit")

    with pytest.raises(RuntimeError):
        h.worker.once(after_effect=crash)
    before = query(h, "SELECT deadline FROM fake_runtime.executions")[0]["deadline"]
    query(
        h,
        "UPDATE control.outbox SET lease_until=clock_timestamp()-interval '1 second' WHERE state='Claimed'",
    )
    assert Worker(h.db.uow, h.runtime).once()
    assert query(h, "SELECT deadline FROM fake_runtime.executions")[0]["deadline"] == before
    assert query(h, "SELECT count(*) AS n FROM fake_runtime.allocations")[0]["n"] == 1
    h.service.cancel(h.token, w["id"], "finish", 1, "cancel")
    assert h.worker.once()
    assert query(h, "SELECT count(*) AS n FROM control.ledger")[0]["n"] == 1
    assert h.service.usage(h.token, UUID(h.project))["reserved_gpu_units"] == 0


def test_expired_start_is_fenced_before_reservation_is_released(h, submit, monkeypatch):
    w = prepared(h, submit)
    assert Scheduler(h.db.uow, h.runtime).admit(w)
    start_before = query(h, "SELECT start_before FROM control.grants")[0]["start_before"]
    monkeypatch.setattr(h.runtime, "_clock", lambda c: start_before + timedelta(seconds=1))
    assert h.worker.once()  # Authorize refused by the runtime, not yet fenced by Stop.
    assert query(h, "SELECT state FROM control.reservations")[0]["state"] == "Held"
    Scheduler(h.db.uow, h.runtime).observe(w)
    assert query(h, "SELECT state FROM control.reservations")[0]["state"] == "Held"
    assert h.worker.once()
    assert query(h, "SELECT state FROM control.reservations")[0]["state"] == "Released"
    assert query(h, "SELECT count(*) AS n FROM fake_runtime.allocations")[0]["n"] == 0
    assert (
        query(h, "SELECT stop_reason FROM control.workloads")[0]["stop_reason"]
        == "StartWindowExpired"
    )


def test_unverified_stop_keeps_allocated_reservation_and_pending_operation(h, submit):
    from gpu_platform.application.worker import Worker

    w = running(h, submit)
    operation = h.service.cancel(h.token, w["id"], "finish", 1, "cancel")

    class Uncertain:
        def apply(self, delivery):
            return RuntimeResult(delivery.generation, "Cancel", False, "unverified")

    assert Worker(h.db.uow, Uncertain()).once()
    assert query(h, "SELECT state FROM control.reservations")[0]["state"] == "Unknown"
    assert h.service.usage(h.token, UUID(h.project))["reserved_gpu_units"] == 1
    assert h.service.operation(h.token, UUID(operation["operation_id"]))["state"] == "Accepted"
    query(h, "UPDATE control.outbox SET available_at=clock_timestamp() WHERE action='Stop'")
    assert h.worker.once()
    assert h.service.usage(h.token, UUID(h.project))["reserved_gpu_units"] == 0


def test_bounded_candidate_scan_rotates_past_unadmittable_work(h, submit):
    jobs = [prepared(h, submit, str(i)) for i in range(4)]
    with h.db.uow() as u:
        first = u.workloads.candidates(limit=2)
        u.commit()
    with h.db.uow() as u:
        second = u.workloads.candidates(limit=2)
        u.commit()
    assert {r["id"] for r in first}.isdisjoint({r["id"] for r in second})
    assert {r["id"] for r in first + second} == {w["id"] for w in jobs}
