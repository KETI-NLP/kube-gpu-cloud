from concurrent.futures import ThreadPoolExecutor
from uuid import uuid4

import psycopg
import pytest
from gpu_platform.adapters.postgres.bootstrap import ALICE, PROJECT, TENANT
from gpu_platform.adapters.postgres.repositories import Operations
from gpu_platform.application.scheduler import Scheduler
from test_credit_management import configure, grant, headers
from test_quota_accounting import prepared, query


def budget(h, scope, target, limit="10000000", revision=0, key=None):
    r = h.client.put(
        f"/api/v1/credit/budgets/{scope}/{target}",
        json={"limit_microcredits": limit, "reason": "execution test"},
        headers=headers(h, key or str(uuid4()), revision),
    )
    assert r.status_code == 200, r.text


def setup(h, amount="2000000", principal="10000000"):
    configure(h)
    assert grant(h, amount=amount).status_code == 200
    for scope, target in [
        ("tenant", TENANT),
        ("principal", ALICE),
        ("team", PROJECT),
        ("project", PROJECT),
    ]:
        budget(h, scope, target, principal if scope == "principal" else "10000000")
    r = h.client.post(
        "/api/v1/credit/enforcement:enable",
        json={"reason": "explicit cutover"},
        headers=headers(h, "enable"),
    )
    assert r.status_code == 200, r.text


def balance(h):
    r = h.client.get(
        "/api/v1/credit/balances", params={"project_id": h.project}, headers=headers(h)
    )
    assert r.status_code == 200, r.text
    return r.json()


def hold(h):
    return query(h, "SELECT * FROM control.credit_holds")[0]


def test_fifty_admissions_share_one_wallet_and_retries_are_atomic(h, submit):
    setup(h, amount="660000")
    jobs = [prepared(h, submit, str(i)) for i in range(50)]
    scheduler = Scheduler(h.db.uow, h.runtime)
    with ThreadPoolExecutor(max_workers=20) as pool:
        admitted = list(pool.map(scheduler.admit, jobs))
    assert sum(admitted) == 1
    for table in ("credit_holds", "credit_snapshots", "reservations", "grants"):
        assert query(h, f"SELECT count(*) AS n FROM control.{table}")[0]["n"] == 1
    assert hold(h)["initial_microcredits"] == 660000
    assert balance(h)["available_microcredits"] == "0"
    assert balance(h)["held_microcredits"] == "660000"
    assert (
        query(h, "SELECT count(*) AS n FROM control.outbox WHERE action='Authorize'")[0]["n"] == 1
    )
    assert query(h, "SELECT max(reserved_gpu) AS n FROM control.quota_buckets")[0]["n"] == 1
    with ThreadPoolExecutor(max_workers=10) as pool:
        assert not any(pool.map(scheduler.admit, [jobs[admitted.index(True)]] * 20))
    assert query(h, "SELECT count(*) AS n FROM control.credit_holds")[0]["n"] == 1


@pytest.mark.parametrize("failure", ["budget", "quota", "missing"])
def test_admission_denials_roll_back_price_hold_and_quota(h, submit, failure):
    setup(h, principal="1" if failure == "budget" else "10000000")
    if failure == "missing":
        query(
            h,
            "DELETE FROM control.credit_budget_periods WHERE policy_id IN (SELECT id FROM control.credit_budget_policies WHERE scope_type='team')",
        )
        query(h, "DELETE FROM control.credit_budget_policies WHERE scope_type='team'")
    w = prepared(h, submit)
    scheduler = Scheduler(h.db.uow, h.runtime)
    if failure == "quota":
        query(h, "UPDATE control.quota_buckets SET gpu_cap=0 WHERE scope_type='physical'")
        # Static cap violation is a policy error, also rolled back.
        with pytest.raises(Exception, match="QuotaRequestTooLarge"):
            scheduler.admit(w)
    else:
        assert not scheduler.admit(w)
        reason = query(h, "SELECT wait_reason FROM control.attempts")[0]["wait_reason"]
        assert reason == ("BudgetExceeded" if failure == "budget" else "CreditConfigurationMissing")
    for table in ("credit_holds", "credit_snapshots", "reservations", "grants"):
        assert not query(h, f"SELECT * FROM control.{table}")


def test_running_cancel_settles_once_and_releases_only_unused_hold(h, submit):
    setup(h)
    w = prepared(h, submit)
    assert Scheduler(h.db.uow, h.runtime).admit(w)
    assert h.worker.once()
    first = hold(h)
    assert first["state"] == "Consuming"
    assert first["unconsumed_microcredits"] + first["provisional_microcredits"] == 660000
    result = h.client.post(
        f"/api/v1/workloads/{w['id']}:cancel",
        json={"reason": "done"},
        headers={**h.headers, "If-Match": '"1"', "Idempotency-Key": "cancel"},
    )
    assert result.status_code == 202
    assert h.worker.once()
    final = hold(h)
    assert (
        final["state"] == "Released"
        and final["unconsumed_microcredits"] == 0
        and final["provisional_microcredits"] == 0
    )
    charges = query(
        h, "SELECT sum(amount_microcredits) AS n FROM control.credit_postings WHERE kind='Charge'"
    )[0]["n"]
    assert charges > 0 and final["finalized_microcredits"] == charges
    assert balance(h)["available_microcredits"] == str(2000000 - int(charges))
    assert query(h, "SELECT state FROM control.reservations")[0]["state"] == "Released"
    h.worker.cycle()
    assert hold(h) == final
    diag = h.client.get(f"/api/v1/workloads/{w['id']}/diagnostics", headers=h.headers).json()
    assert diag["credit_hold"]["state"] == "Released"
    caps = h.client.get("/api/v1/capabilities", headers=h.headers).json()
    assert caps["credit_budget"] and caps["period_budget"] and not caps["physical_spending_ceiling"]


def test_stop_before_authorize_returns_hold_without_charge(h, submit):
    setup(h)
    w = prepared(h, submit)
    assert Scheduler(h.db.uow, h.runtime).admit(w)
    h.service.cancel(h.token, w["id"], "before start", 1, "cancel")
    assert h.worker.once()
    assert hold(h)["state"] == "Released" and hold(h)["finalized_microcredits"] == 0
    assert balance(h)["available_microcredits"] == "2000000"
    assert h.worker.once()  # late Authorize cannot recreate quota/credit use
    assert hold(h)["state"] == "Released"


def test_unknown_and_expired_holds_block_new_work_without_refund(h, submit, monkeypatch):
    setup(h)
    w = prepared(h, submit)
    scheduler = Scheduler(h.db.uow, h.runtime)
    assert scheduler.admit(w)
    h.worker.once()

    def unavailable(_):
        raise RuntimeError("observation lost")

    with monkeypatch.context() as m:
        m.setattr(h.runtime, "observe", unavailable)
        scheduler.observe(w)
    assert hold(h)["state"] == "Unknown"
    assert balance(h)["exposure_blocked"] and balance(h)["available_microcredits"] is None
    next_job = prepared(h, submit, "waiting")
    assert not scheduler.admit(next_job)
    assert (
        query(h, "SELECT wait_reason FROM control.attempts WHERE id=%s", (next_job["attempt_id"],))[
            0
        ]["wait_reason"]
        == "CreditExposureUncertain"
    )
    h.service.cancel(h.token, w["id"], "recover", 1, "cancel")
    h.worker.once()
    assert hold(h)["state"] == "Released"
    assert scheduler.admit(next_job)
    query(
        h,
        "UPDATE control.credit_holds SET valid_until=clock_timestamp()-interval '1 second' WHERE state<>'Released'",
    )
    assert balance(h)["exposure_blocked"]
    assert (
        query(
            h, "SELECT unconsumed_microcredits FROM control.credit_holds WHERE state<>'Released'"
        )[0]["unconsumed_microcredits"]
        == 660000
    )


@pytest.mark.parametrize("other_project", [False, True])
@pytest.mark.parametrize("unconsumed", [180, 630000])
def test_unknown_exposure_survives_topup_and_project_change(h, submit, other_project, unconsumed):
    """Local policy fixture: a small Unknown is not a spendable budget deficit."""
    setup(h)
    first = prepared(h, submit)
    scheduler = Scheduler(h.db.uow, h.runtime)
    assert scheduler.admit(first)
    assert h.worker.once()
    # Synthetic loss, never a live release or physical-return claim.
    query(
        h,
        "UPDATE control.credit_holds SET state='Unknown',unconsumed_microcredits=%s",
        (unconsumed,),
    )
    assert grant(h, key="topup", revision=1, amount="3000000").status_code == 200
    target = h.other_project if other_project else h.project
    if other_project:
        query(
            h,
            "INSERT INTO control.memberships VALUES (%s,%s,%s,'researcher')",
            (TENANT, target, ALICE),
        )
        query(
            h,
            "INSERT INTO control.credit_rate_bindings SELECT tenant_id,%s,kind,version_id,tier,classes,cleanup_margin_ms,revision,start_window_ms FROM control.credit_rate_bindings WHERE project_id=%s",
            (target, h.project),
        )
        for scope in ("project", "team"):
            budget(h, scope, target)
        response = h.client.post(
            "/api/v1/credit/grants",
            json={
                "project_id": target,
                "amount_microcredits": "3000000",
                "source": "test",
                "reason": "separate project does not erase tenant exposure",
            },
            headers=headers(h, "other-grant"),
        )
        assert response.status_code == 200, response.text
    waiting = prepared(h, submit, "waiting-after-topup", project_id=target)
    tables = (
        "credit_holds",
        "credit_hold_budgets",
        "credit_snapshots",
        "credit_postings",
        "credit_grants",
        "reservations",
        "grants",
    )

    def accounting():
        return {
            table: query(
                h, f"SELECT to_jsonb(t) AS row FROM control.{table} t ORDER BY to_jsonb(t)::text"
            )
            for table in tables
        }

    before = accounting()
    for _ in range(2):
        assert not scheduler.admit(waiting)
        assert (
            query(
                h, "SELECT wait_reason FROM control.attempts WHERE id=%s", (waiting["attempt_id"],)
            )[0]["wait_reason"]
            == "CreditExposureUncertain"
        )
        assert accounting() == before
    assert hold(h)["state"] == "Unknown"
    assert hold(h)["unconsumed_microcredits"] == unconsumed
    assert balance(h)["exposure_blocked"]
    assert balance(h)["available_microcredits"] is None


def test_admission_audit_failure_rolls_back_all_reservations(h, submit, monkeypatch):
    setup(h)
    w = prepared(h, submit)
    original = Operations.audit

    def fail(self, *args, **kwargs):
        original(self, *args, **kwargs)
        raise RuntimeError("admission rollback")

    monkeypatch.setattr(Operations, "audit", fail)
    with pytest.raises(RuntimeError, match="admission rollback"):
        Scheduler(h.db.uow, h.runtime).admit(w)
    for table in ("credit_holds", "credit_snapshots", "reservations", "grants"):
        assert not query(h, f"SELECT * FROM control.{table}")
    assert query(h, "SELECT max(reserved_gpu) AS n FROM control.quota_buckets")[0]["n"] == 0
    assert not query(h, "SELECT * FROM control.outbox WHERE action='Authorize'")


def test_settlement_db_failure_preserves_quota_credit_and_retry(h, submit):
    setup(h)
    w = prepared(h, submit)
    assert Scheduler(h.db.uow, h.runtime).admit(w)
    h.worker.once()
    h.service.cancel(h.token, w["id"], "stop", 1, "cancel")
    query(
        h,
        "CREATE TRIGGER fail_charge BEFORE INSERT ON control.credit_postings FOR EACH ROW EXECUTE FUNCTION control.forbid_history_mutation()",
    )
    with pytest.raises(psycopg.errors.RaiseException):
        h.worker.once()
    assert hold(h)["state"] == "Consuming"
    assert query(h, "SELECT state FROM control.reservations")[0]["state"] == "Bound"
    assert not query(h, "SELECT * FROM control.ledger")
    query(h, "DROP TRIGGER fail_charge ON control.credit_postings")
    query(
        h,
        "UPDATE control.outbox SET lease_until=clock_timestamp()-interval '1 second' WHERE state='Claimed'",
    )
    assert h.worker.once()
    assert hold(h)["state"] == "Released"
    assert len(query(h, "SELECT * FROM control.credit_postings WHERE kind='Charge'")) == 1


def test_enable_refuses_pending_legacy_and_keeps_historical_work_unpriced(h, submit):
    w = prepared(h, submit)
    body = {"reason": "explicit enable"}
    path = "/api/v1/credit/enforcement:enable"
    assert h.client.post(path, json=body, headers=headers(h, "enable")).status_code == 409
    assert not query(h, "SELECT * FROM control.credit_enforcement")
    h.service.cancel(h.token, w["id"], "clear legacy", 1, "cancel")
    h.worker.once()
    r = h.client.post(path, json=body, headers=headers(h, "enable"))
    assert r.status_code == 200, r.text
    assert h.client.post(path, json=body, headers=headers(h, "enable")).json() == r.json()
    assert query(h, "SELECT credit_enforced FROM control.workloads")[0]["credit_enforced"] is False
    new = prepared(h, submit, "new")
    assert new["credit_enforced"] is True
    assert not Scheduler(h.db.uow, h.runtime).admit(new)  # missing prices are not free
    with psycopg.connect(h.dsn) as c:
        c.execute("UPDATE control.principals SET policy_admin=false WHERE subject='local-operator'")
    assert h.client.post(path, json=body, headers=headers(h, "enable")).status_code == 403


def test_personal_budget_rolls_up_projects_and_alias_without_double_debit(h, submit):
    setup(h, principal="660000")
    first = prepared(h, submit)
    scheduler = Scheduler(h.db.uow, h.runtime)
    assert scheduler.admit(first)
    query(
        h,
        "INSERT INTO control.memberships(tenant_id,project_id,principal_id,role) VALUES (%s,%s,%s,'researcher')",
        (TENANT, h.other_project, ALICE),
    )
    query(
        h,
        "INSERT INTO control.credit_rate_bindings SELECT tenant_id,%s,kind,version_id,tier,classes,cleanup_margin_ms,revision,start_window_ms FROM control.credit_rate_bindings WHERE project_id=%s",
        (h.other_project, h.project),
    )
    for scope in ("project", "team"):
        budget(h, scope, h.other_project)
    response = h.client.post(
        "/api/v1/credit/grants",
        json={
            "project_id": h.other_project,
            "amount_microcredits": "2000000",
            "source": "test",
            "reason": "second project",
        },
        headers=headers(h, "other"),
    )
    assert response.status_code == 200
    # Process the first Authorize before preparing another workload.
    h.worker.once()
    other = prepared(
        h,
        submit,
        "other",
        project_id=h.other_project,
        resources={"pool_id": "33333333-3333-4333-8333-333333333334"},
    )
    assert not scheduler.admit(other)
    assert (
        query(h, "SELECT wait_reason FROM control.attempts WHERE id=%s", (other["attempt_id"],))[0][
            "wait_reason"
        ]
        == "BudgetExceeded"
    )
    assert len(query(h, "SELECT * FROM control.credit_holds")) == 1
    assert len(query(h, "SELECT * FROM control.credit_hold_budgets")) == 4
    assert not query(h, "SELECT * FROM control.credit_postings WHERE kind='Charge'")
    assert len(query(h, "SELECT * FROM control.reservations")) == 1


def test_policy_change_keeps_existing_hold_and_billing_snapshot(h, submit):
    setup(h)
    w = prepared(h, submit)
    assert Scheduler(h.db.uow, h.runtime).admit(w)
    before = hold(h)
    budget(h, "principal", ALICE, "1", 1)
    assert hold(h) == before
    new_team = uuid4()
    query(h, "INSERT INTO control.teams(id,tenant_id) VALUES (%s,%s)", (new_team, TENANT))
    query(h, "UPDATE control.projects SET billing_team_id=%s WHERE id=%s", (new_team, PROJECT))
    assert (
        query(h, "SELECT billing_team_id FROM control.credit_snapshots")[0]["billing_team_id"]
        == PROJECT
    )
    assert (
        str(
            query(h, "SELECT id FROM control.credit_budget_policies WHERE scope_type='principal'")[
                0
            ]["id"]
        )
        in before["budget_snapshot"]
    )
    h.worker.once()
    h.service.cancel(h.token, w["id"], "finish", 1, "cancel")
    h.worker.once()
    assert hold(h)["state"] == "Released"


def test_month_boundary_rejects_without_partial_admission(h, submit, monkeypatch):
    from datetime import UTC, datetime, timedelta

    import gpu_platform.adapters.postgres.credit_execution as module

    setup(h)
    w = prepared(h, submit)
    now = datetime.now(UTC)
    monkeypatch.setattr(
        module, "utc_month", lambda _: (now.replace(day=1), now + timedelta(seconds=1))
    )
    assert not Scheduler(h.db.uow, h.runtime).admit(w)
    assert (
        query(h, "SELECT wait_reason FROM control.attempts")[0]["wait_reason"] == "PeriodBoundary"
    )
    assert not query(h, "SELECT * FROM control.credit_holds")
    assert not query(h, "SELECT * FROM control.credit_snapshots")
    assert not query(h, "SELECT * FROM control.reservations")


def test_late_prior_month_charge_is_not_forgiven_at_rollover(h, submit, monkeypatch):
    from datetime import UTC, datetime, timedelta

    from gpu_platform.domain.credits import utc_month
    from gpu_platform.domain.models import AllocationEvidence, RuntimeResult

    setup(h)
    w = prepared(h, submit)
    scheduler = Scheduler(h.db.uow, h.runtime)
    assert scheduler.admit(w)
    boundary = utc_month(datetime.now(UTC))[0]
    start, end = boundary - timedelta(minutes=60), boundary - timedelta(minutes=10)
    # Synthetic late terminal evidence; no GPU or cluster execution is performed.
    result = RuntimeResult(
        1,
        "Run",
        True,
        "fixture",
        (AllocationEvidence(uuid4(), 1, 1000, 1073741824, start, end),),
        datetime.now(UTC),
        outcome="Succeeded",
    )
    monkeypatch.setattr(h.runtime, "observe", lambda _: result)
    scheduler.observe(w)
    assert hold(h)["state"] == "Released"
    assert hold(h)["finalized_microcredits"] == 3000000
    assert balance(h)["exposure_blocked"] and balance(h)["available_microcredits"] is None
    assert (
        query(h, "SELECT count(*) AS n FROM control.credit_postings WHERE kind='Charge'")[0]["n"]
        == 1
    )
