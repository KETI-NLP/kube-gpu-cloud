from concurrent.futures import ThreadPoolExecutor
from datetime import timedelta

import psycopg
import pytest
from gpu_platform.adapters.postgres.bootstrap import ALICE, BOB, PROJECT, TENANT
from gpu_platform.adapters.postgres.credit_management import CreditManagement
from gpu_platform.adapters.postgres.repositories import Operations
from gpu_platform.application.scheduler import Scheduler
from gpu_platform.application.serving_reservations import ServingReservations
from gpu_platform.domain.models import Problem
from test_credit_execution import budget
from test_quota_accounting import prepared, query
from test_serving_deployments import PATH, configure_serving, create, preflight, stop
from test_serving_plans import snapshot


def reserve(h, row, key="reserve", revision=1, credential=None):
    return ServingReservations(h.db.uow).reserve(credential or h.token, row["id"], revision, key)


def subject(h, row):
    link = query(
        h, "SELECT * FROM control.serving_reservations WHERE deployment_id=%s", (row["id"],)
    )[0]
    with h.db.uow() as u:
        actor = u.identity.for_admission(TENANT, ALICE)
        return u.workloads.get(actor, link["workload_id"])


def test_atomic_reservation_uses_shared_quota_credit_but_no_runtime(h):
    configure_serving(h)
    draft = create(h).json()
    assert preflight(h, draft).json()["credit"]["estimated_hold_microcredits"] == "720000"
    row = reserve(h, draft)
    assert row["state"] == "Reserved" and row["revision"] == 2
    assert row["reservation_created"] and not row["execution_enabled"] and row["endpoint"] is None
    assert reserve(h, draft) == row
    w = subject(h, row)
    assert (
        w["coordinator"] == "serving-reservation"
        and w["execution_mode"] == "serving-reservation-only"
    )
    assert w["phase"] == "Preparing" and w["release_state"] == "Held"
    assert query(h, "SELECT agent_id FROM control.attempts")[0]["agent_id"] is None
    assert (
        int(query(h, "SELECT initial_microcredits AS n FROM control.credit_holds")[0]["n"])
        == 720000
    )
    assert len(query(h, "SELECT * FROM control.credit_hold_budgets")) == 4
    assert len(query(h, "SELECT * FROM control.reservation_buckets")) == 6
    assert all(
        r["reserved_gpu"] == 2
        for r in query(h, "SELECT * FROM control.quota_buckets WHERE reserved_gpu>0")
    )
    for table in (
        "outbox",
        "operations",
        "agent_commands",
        "usage_intervals",
        "ledger",
        "execution_objects",
    ):
        assert query(h, f"SELECT count(*) AS n FROM control.{table}")[0]["n"] == 0
    assert not h.worker.cycle()
    assert query(h, "SELECT count(*) AS n FROM fake_runtime.executions")[0]["n"] == 0
    assert h.client.get(f"{PATH}/{row['id']}", headers=h.headers).json() == row
    result = stop(h, row, revision=2)
    assert result.status_code == 200, result.text
    assert result.json()["state"] == "Stopped" and result.json()["revision"] == 3
    assert result.json()["reservation_created"] and not result.json()["reservation_active"]
    assert h.client.get(f"{PATH}/{row['id']}", headers=h.headers).json() == result.json()
    assert stop(h, row, revision=2).json() == result.json()
    assert subject(h, row)["release_state"] == "ReleaseVerified"
    assert query(h, "SELECT state FROM control.credit_holds")[0]["state"] == "Released"
    assert all(r["reserved_gpu"] == 0 for r in query(h, "SELECT * FROM control.quota_buckets"))
    assert query(h, "SELECT count(*) AS n FROM control.ledger")[0]["n"] == 0


def test_concurrent_replay_and_stop_have_one_effect(h):
    configure_serving(h)
    draft = create(h).json()
    with ThreadPoolExecutor(max_workers=6) as pool:
        rows = list(pool.map(lambda _: reserve(h, draft), range(12)))
    assert all(r == rows[0] for r in rows)
    assert len(query(h, "SELECT * FROM control.workloads")) == 1
    with ThreadPoolExecutor(max_workers=6) as pool:
        results = list(pool.map(lambda _: stop(h, rows[0], revision=2), range(12)))
    assert all(r.status_code == 200 for r in results)
    assert len(query(h, "SELECT * FROM control.audit WHERE action='serving.reserve'")) == 1


@pytest.mark.parametrize(
    "fault,code",
    [
        ("disabled", "CreditEnforcementDisabled"),
        ("price", "Unpriced"),
        ("account", "CreditInsufficient"),
        ("budget", "BudgetExceeded"),
        ("quota", "QuotaUnavailable"),
        ("cap", "QuotaRequestTooLarge"),
        ("time", "TimeLimitExceeded"),
        ("revoked", "NotFound"),
    ],
)
def test_revalidates_and_fully_rolls_back_failed_reservation(h, fault, code):
    if fault != "disabled":
        configure_serving(h, amount="1" if fault == "account" else "2000000")
    draft = create(h).json()
    if fault == "price":
        query(h, "DELETE FROM control.credit_rate_bindings WHERE kind='serving-lws'")
    elif fault == "budget":
        budget(h, "principal", ALICE, limit="659999", revision=1)
    elif fault == "quota":
        query(h, "UPDATE control.quota_buckets SET reserved_gpu=1 WHERE scope_type='physical'")
    elif fault == "cap":
        query(h, "UPDATE control.quota_buckets SET memory_cap=1 WHERE scope_type='principal'")
    elif fault == "time":
        query(h, "UPDATE control.quota_buckets SET max_elapsed_ms=1 WHERE scope_type='tenant'")
    elif fault == "revoked":
        query(h, "UPDATE control.memberships SET active=false WHERE principal_id=%s", (ALICE,))
    before = snapshot(h)
    with pytest.raises(Problem, match=code):
        reserve(h, draft)
    assert snapshot(h) == before
    assert query(h, "SELECT state FROM control.serving_deployments")[0]["state"] == "Draft"


def test_audit_failure_rolls_back_quota_hold_price_link_and_idempotency(h, monkeypatch):
    configure_serving(h)
    row = create(h).json()
    before = snapshot(h)

    def fail(*args, **kwargs):
        raise RuntimeError("audit unavailable")

    monkeypatch.setattr(Operations, "audit", fail)
    with pytest.raises(RuntimeError, match="audit unavailable"):
        reserve(h, row)
    assert snapshot(h) == before
    assert all(r["reserved_gpu"] == 0 for r in query(h, "SELECT * FROM control.quota_buckets"))


@pytest.mark.parametrize("direction", ["training-first", "serving-first"])
def test_training_and_serving_compete_for_same_capacity(h, submit, direction):
    configure_serving(h)
    w = prepared(h, submit)
    draft = create(h).json()
    if direction == "training-first":
        assert Scheduler(h.db.uow, h.runtime).admit(w)
        before = snapshot(h)
        with pytest.raises(Problem, match="QuotaUnavailable"):
            reserve(h, draft)
        assert snapshot(h) == before
    else:
        reserve(h, draft)
        assert not Scheduler(h.db.uow, h.runtime).admit(w)
    assert len(query(h, "SELECT * FROM control.reservations")) == 1


@pytest.mark.parametrize("cause", ["deadline", "principal", "membership"])
def test_reconcile_releases_only_unissued_expired_or_revoked_reservation(h, monkeypatch, cause):
    configure_serving(h)
    reserve(h, create(h).json())
    service = ServingReservations(h.db.uow)
    assert service.reconcile() == 0
    if cause == "deadline":
        expires = query(h, "SELECT expires_at FROM control.serving_reservations")[0]["expires_at"]
        monkeypatch.setattr(CreditManagement, "now", lambda _: expires + timedelta(seconds=1))
    elif cause == "principal":
        query(h, "UPDATE control.principals SET disabled=true WHERE id=%s", (ALICE,))
    else:
        query(h, "UPDATE control.memberships SET active=false WHERE principal_id=%s", (ALICE,))
    assert service.reconcile() == 1
    assert service.reconcile() == 0
    assert query(h, "SELECT state FROM control.serving_deployments")[0]["state"] == "Stopped"
    assert query(h, "SELECT state FROM control.credit_holds")[0]["state"] == "Released"
    assert query(h, "SELECT count(*) AS n FROM control.ledger")[0]["n"] == 0


@pytest.mark.parametrize("fault", ["quota-unknown", "credit-unknown", "runtime", "allocation"])
def test_unexpected_evidence_never_releases_or_manufactures_usage(h, fault):
    configure_serving(h)
    row = reserve(h, create(h).json())
    w = subject(h, row)
    if fault == "quota-unknown":
        query(h, "UPDATE control.reservations SET state='Unknown'")
    elif fault == "credit-unknown":
        query(h, "UPDATE control.credit_holds SET state='Unknown'")
    elif fault == "allocation":
        query(
            h,
            "INSERT INTO control.usage_intervals(id,tenant_id,project_id,attempt_id,gpu,cpu,memory,started_at,observed_until) VALUES (gen_random_uuid(),%s,%s,%s,1,2000,8589934592,clock_timestamp(),clock_timestamp())",
            (TENANT, PROJECT, w["attempt_id"]),
        )
    else:
        query(
            h,
            "INSERT INTO fake_runtime.executions(attempt_id,epoch,generation,desired) VALUES (%s,1,1,'Run')",
            (w["attempt_id"],),
        )
    result = stop(h, row, revision=2)
    assert result.status_code == 200, result.text
    assert result.json()["state"] == "ReservationUnknown"
    assert subject(h, row)["desired"] == "Cancel"
    assert stop(h, row, key="again", revision=3).status_code == 409
    assert query(h, "SELECT state FROM control.credit_holds")[0]["state"] == "Unknown"
    assert query(h, "SELECT state FROM control.reservations")[0]["state"] == "Unknown"
    assert all(
        r["reserved_gpu"] == 2
        for r in query(h, "SELECT * FROM control.quota_buckets WHERE reserved_gpu>0")
    )
    assert query(h, "SELECT count(*) AS n FROM control.ledger")[0]["n"] == 0
    if fault == "allocation":
        assert query(h, "SELECT ended_at FROM control.usage_intervals")[0]["ended_at"] is None


def test_batch_entry_points_cannot_handle_serving_subject(h):
    configure_serving(h)
    row = reserve(h, create(h).json())
    w = subject(h, row)
    scheduler = Scheduler(h.db.uow, h.runtime)
    for action in (
        lambda: scheduler.admit(w),
        lambda: scheduler.observe(w),
        lambda: scheduler.stop(w, "Cancelled"),
    ):
        with pytest.raises(Problem, match="CoordinatorMismatch"):
            action()
    with h.db.uow() as u:
        actor = u.identity.for_admission(TENANT, ALICE)
        assert u.workloads.candidates() == [] and u.workloads.candidates(active=True) == []
        with pytest.raises(Problem, match="CoordinatorMismatch"):
            u.operations.create(actor, PROJECT, w["id"], w["attempt_id"], "Authorize", 1)
    assert h.client.get(f"/api/v1/workloads/{w['id']}", headers=h.headers).status_code == 409
    assert (
        h.client.get(
            "/api/v1/workloads", params={"project_id": h.project}, headers=h.headers
        ).json()["items"]
        == []
    )
    with psycopg.connect(h.dsn) as c:
        with pytest.raises(psycopg.errors.RaiseException):
            c.execute(
                "UPDATE control.workloads SET coordinator='batch',execution_mode='fake' WHERE id=%s",
                (w["id"],),
            )
    assert h.client.post(f"{PATH}/{row['id']}:activate", headers=h.headers).status_code in {
        404,
        405,
    }
    assert h.client.get("/api/v1/capabilities", headers=h.headers).json()["serving"] is False


def test_manager_reserves_owner_budget_and_replay_rechecks_authority(h):
    configure_serving(h)
    draft = create(h).json()
    query(
        h,
        "INSERT INTO control.memberships(tenant_id,project_id,principal_id,role) VALUES (%s,%s,%s,'researcher')",
        (TENANT, PROJECT, BOB),
    )
    with pytest.raises(Problem, match="Forbidden"):
        reserve(h, draft, credential=h.bob)
    query(
        h,
        "UPDATE control.memberships SET role='manager' WHERE principal_id=%s AND project_id=%s",
        (BOB, PROJECT),
    )
    reserve(h, draft, credential=h.bob)
    assert query(h, "SELECT principal_id FROM control.credit_snapshots")[0]["principal_id"] == ALICE
    query(h, "UPDATE control.principals SET disabled=true WHERE id=%s", (ALICE,))
    with pytest.raises(Problem, match="PermissionRevoked"):
        reserve(h, draft, credential=h.bob)
    assert stop(h, draft, revision=2, credential=h.bob).status_code == 200


@pytest.mark.parametrize(
    "scope,target",
    [
        ("tenant", TENANT),
        ("principal", ALICE),
        ("team", PROJECT),
        ("project", PROJECT),
    ],
)
def test_all_shared_budget_scopes_block_actual_reservation(h, scope, target):
    configure_serving(h)
    row = create(h).json()
    budget(h, scope, target, limit="659999", revision=1)
    before = snapshot(h)
    with pytest.raises(Problem, match="BudgetExceeded"):
        reserve(h, row)
    assert snapshot(h) == before


def test_concurrent_training_and_serving_cannot_overspend_account(h, submit):
    configure_serving(h, amount="1000000")
    # Remove quota as the competing limit: the shared Credit account must serialize admission.
    query(h, "UPDATE control.quota_buckets SET gpu_cap=20,cpu_cap=100000,memory_cap=1000000000000")
    w = prepared(h, submit)
    row = create(h).json()

    def serving():
        try:
            reserve(h, row)
            return True
        except Problem as error:
            assert error.code == "CreditInsufficient"
            return False

    with ThreadPoolExecutor(max_workers=2) as pool:
        a = pool.submit(serving)
        b = pool.submit(Scheduler(h.db.uow, h.runtime).admit, w)
        assert sorted([a.result(), b.result()]) == [False, True]
    assert len(query(h, "SELECT * FROM control.reservations")) == 1
    assert len(query(h, "SELECT * FROM control.credit_holds")) == 1
    assert (
        int(query(h, "SELECT sum(initial_microcredits) AS n FROM control.credit_holds")[0]["n"])
        <= 1000000
    )


def test_stop_and_expiry_race_refund_only_once(h, monkeypatch):
    configure_serving(h)
    row = reserve(h, create(h).json())
    expires = query(h, "SELECT expires_at FROM control.serving_reservations")[0]["expires_at"]
    monkeypatch.setattr(CreditManagement, "now", lambda _: expires + timedelta(seconds=1))
    with ThreadPoolExecutor(max_workers=2) as pool:
        a = pool.submit(stop, h, row, revision=2)
        b = pool.submit(ServingReservations(h.db.uow).reconcile)
        assert a.result().status_code in {200, 412}
        assert b.result() in {0, 1}
    assert query(h, "SELECT state FROM control.credit_holds")[0]["state"] == "Released"
    assert all(r["reserved_gpu"] == 0 for r in query(h, "SELECT * FROM control.quota_buckets"))


def test_stop_audit_failure_keeps_original_hold_and_retry_is_safe(h, monkeypatch):
    configure_serving(h)
    row = reserve(h, create(h).json())
    before = snapshot(h)
    original = Operations.audit

    def fail(*args, **kwargs):
        raise RuntimeError("audit unavailable")

    monkeypatch.setattr(Operations, "audit", fail)
    with pytest.raises(RuntimeError, match="audit unavailable"):
        stop(h, row, revision=2)
    assert snapshot(h) == before
    assert query(h, "SELECT state FROM control.credit_holds")[0]["state"] == "Held"
    assert query(h, "SELECT state FROM control.serving_deployments")[0]["state"] == "Reserved"
    monkeypatch.setattr(Operations, "audit", original)
    assert stop(h, row, revision=2).status_code == 200


def test_database_rejects_raw_batch_dispatch_and_link_mutation(h):
    from uuid import uuid4

    configure_serving(h)
    row = reserve(h, create(h).json())
    w = subject(h, row)
    with psycopg.connect(h.dsn) as c:
        with pytest.raises(psycopg.errors.RaiseException, match="batch dispatch"):
            op = uuid4()
            c.execute(
                "INSERT INTO control.operations(id,tenant_id,project_id,workload_id,action,generation) VALUES (%s,%s,%s,%s,'Authorize',1)",
                (op, TENANT, PROJECT, w["id"]),
            )
            c.execute(
                "INSERT INTO control.outbox(id,command_id,tenant_id,project_id,workload_id,attempt_id,operation_id,action,generation,payload) VALUES (%s,%s,%s,%s,%s,%s,%s,'Authorize',1,'{}')",
                (uuid4(), uuid4(), TENANT, PROJECT, w["id"], w["attempt_id"], op),
            )
    with psycopg.connect(h.dsn) as c:
        with pytest.raises(psycopg.errors.RaiseException, match="append-only"):
            c.execute(
                "UPDATE control.serving_reservations SET expires_at=expires_at+interval '1 hour'"
            )
    with pytest.raises(Problem, match="CoordinatorMismatch"):
        h.service.submit(h.token, {"project_id": h.project, "kind": "serving-lws"}, "bypass")


def test_worker_cycle_releases_expired_reservation_without_runtime_call(h, monkeypatch):
    configure_serving(h)
    reserve(h, create(h).json())
    expires = query(h, "SELECT expires_at FROM control.serving_reservations")[0]["expires_at"]
    monkeypatch.setattr(CreditManagement, "now", lambda _: expires + timedelta(seconds=1))

    def forbidden(*args, **kwargs):
        raise AssertionError("runtime must never see a serving reservation")

    monkeypatch.setattr(h.runtime, "apply", forbidden)
    monkeypatch.setattr(h.runtime, "observe", forbidden)
    assert h.worker.cycle()
    assert not h.worker.cycle()


def test_reviewed_cpu_is_available_only_to_the_named_unreserved_successor(h):
    from test_serving_groups import group_row, prepared_group

    source, _, _ = prepared_group(h)
    group = group_row(h, source)
    successor = create(h, key="successor").json()
    unrelated = create(h, key="unrelated").json()
    reservation = query(
        h, "SELECT id, cpu FROM control.reservations WHERE attempt_id=%s", (group["attempt_id"],)
    )[0]
    with h.db.uow() as u:
        actor = u.identity.for_admission(TENANT, ALICE)
        u.operations.audit(
            actor,
            source["project_id"],
            "user-serving.approve-cpu-reuse:" + source["id"],
            group["id"],
            dict(
                profile="incident-successor-cpu-reuse/v1",
                successor_deployment_id=successor["id"],
                reservation_id=str(reservation["id"]),
                cpu_millicores=100,
            ),
        )
        u.commit()
    with h.db.uow() as u:
        assert not u.policy.cpu_reuse(successor["id"])

    query(h, "UPDATE control.reservations SET state='Unknown' WHERE id=%s", (reservation["id"],))
    with h.db.uow() as u:
        allowance = u.policy.cpu_reuse(successor["id"])
        assert allowance and set(allowance.values()) == {100}
        assert not u.policy.cpu_reuse(unrelated["id"])
        bucket = dict(id=next(iter(allowance)), reserved_cpu=2000, reserved_gpu=1)
        assert u.policy.successor_buckets([bucket], successor["id"]) == [
            dict(bucket, reserved_cpu=1900)
        ]
        assert u.policy.successor_buckets([bucket], unrelated["id"]) == [bucket]
    assert stop(h, successor, key="stop-successor").status_code == 200
    with h.db.uow() as u:
        assert not u.policy.cpu_reuse(successor["id"])
    assert query(h, "SELECT state FROM control.reservations WHERE id=%s", (reservation["id"],)) == [
        {"state": "Unknown"}
    ]


def test_inherited_cpu_counts_two_distinct_unknown_bookings_only_for_exact_successor(h):
    from test_serving_groups import group_row, prepared_group

    source, _, _ = prepared_group(h)
    group = group_row(h, source)
    # Two historical bookings shared the same two-core allowance.
    query(
        h,
        "UPDATE control.quota_buckets SET cpu_cap=cpu_cap*2, gpu_cap=gpu_cap*2, memory_cap=memory_cap*2",
    )
    parent = reserve(h, create(h, key="other-booking").json(), key="other-reservation")
    successor = create(h, key="cpu-chain-successor").json()
    unrelated = create(h, key="another-successor").json()
    records = query(
        h,
        """SELECT s.deployment_id,r.id,r.cpu FROM control.serving_reservations s
                         JOIN control.reservations r ON r.attempt_id=s.attempt_id""",
    )
    by_deployment = {str(r["deployment_id"]): r for r in records}
    child = query(
        h, "SELECT id,cpu FROM control.reservations WHERE attempt_id=%s", (group["attempt_id"],)
    )[0]
    old = by_deployment[parent["id"]]
    query(
        h,
        "UPDATE control.reservations SET state='Unknown' WHERE id=ANY(%s)",
        ([old["id"], child["id"]],),
    )
    with h.db.uow() as u:
        actor = u.identity.for_admission(TENANT, ALICE)
        u.operations.audit(
            actor,
            source["project_id"],
            "user-serving.approve-cpu-reuse:" + source["id"],
            group["id"],
            dict(
                profile="incident-successor-cpu-reuse/v1",
                successor_deployment_id=successor["id"],
                reservation_id=str(child["id"]),
                cpu_millicores=child["cpu"],
                predecessor_reservation_id=str(old["id"]),
            ),
        )
        u.commit()
    with h.db.uow() as u:
        assert set(u.policy.cpu_reuse(successor["id"]).values()) == {child["cpu"] + old["cpu"]}
        assert not u.policy.cpu_reuse(unrelated["id"])
    query(h, "UPDATE control.reservations SET state='Released' WHERE id=%s", (old["id"],))
    with h.db.uow() as u:
        assert set(u.policy.cpu_reuse(successor["id"]).values()) == {child["cpu"]}
