from concurrent.futures import ThreadPoolExecutor
from datetime import UTC, datetime, timedelta
from uuid import UUID, uuid4

import psycopg
import pytest
from gpu_platform.adapters.postgres.bootstrap import ALICE, BOB, PROJECT, TENANT
from gpu_platform.adapters.postgres.repositories import Operations
from gpu_platform.application.credit_corrections import CreditCorrectionService
from gpu_platform.application.scheduler import Scheduler
from gpu_platform.domain.credits import utc_month
from gpu_platform.domain.models import AllocationEvidence, RuntimeResult
from test_credit_execution import balance, hold, setup
from test_credit_management import grant, headers
from test_quota_accounting import prepared, query


def approver(h):
    # Explicit test-only second identity; no real developer account is changed.
    r = h.client.patch(
        f"/api/v1/principals/{BOB}",
        json={"disabled": False, "policy_admin": True, "reason": "second test reviewer"},
        headers=headers(h, "reviewer", 1),
    )
    assert r.status_code == 200, r.text


def settled(h, submit, monkeypatch=None, past=False):
    setup(h)
    approver(h)
    w = prepared(h, submit)
    scheduler = Scheduler(h.db.uow, h.runtime)
    assert scheduler.admit(w)
    if past:
        boundary = utc_month(datetime.now(UTC))[0]
        result = RuntimeResult(
            1,
            "Run",
            True,
            "synthetic terminal evidence",
            (
                AllocationEvidence(
                    uuid4(),
                    1,
                    1000,
                    1073741824,
                    boundary - timedelta(minutes=60),
                    boundary - timedelta(minutes=10),
                ),
            ),
            datetime.now(UTC),
            outcome="Succeeded",
        )
        monkeypatch.setattr(h.runtime, "observe", lambda _: result)
        scheduler.observe(w)
    else:
        h.worker.once()
        h.service.cancel(h.token, w["id"], "finished test", 1, "cancel-test")
        h.worker.once()
    assert hold(h)["state"] == "Released"
    return query(h, "SELECT * FROM control.credit_rounding_groups")[0]


def values(group, direction="Credit", amount="1"):
    return {
        "group_id": str(group["id"]),
        "direction": direction,
        "amount_microcredits": amount,
        "reason": "verified financial correction",
        "evidence_ref": "evidence:fixture-1",
        "evidence_sha256": "a" * 64,
    }


def request(h, group, direction="Credit", amount="1", key=None):
    return h.client.post(
        "/api/v1/credit/corrections",
        json=values(group, direction, amount),
        headers=headers(h, key or str(uuid4())),
    )


def decide(h, row, decision="Approved", key="decision", token=None):
    return h.client.post(
        f"/api/v1/credit/corrections/{row['id']}:decide",
        json={"decision": decision, "reason": "independent review"},
        headers={**headers(h, key, 1), "Authorization": "Bearer " + (token or h.bob)},
    )


def report(h, start=None, allocations=False, **extra):
    return h.client.get(
        "/api/v1/credit/" + ("grant-allocations" if allocations else "periods"),
        params={
            "project_id": h.project,
            "period_start": (start or utc_month(datetime.now(UTC))[0]).astimezone(UTC).isoformat(),
            **extra,
        },
        headers=headers(h),
    )


def test_approval_separation_atomic_posting_and_no_physical_changes(h, submit):
    group = settled(h, submit)
    before = {
        t: query(h, f"SELECT * FROM control.{t}")
        for t in (
            "ledger",
            "priced_usage",
            "credit_rounding_groups",
            "credit_holds",
            "reservations",
        )
    }
    original = int(balance(h)["charged_microcredits"])
    r = request(h, group)
    assert r.status_code == 200, r.text
    pending = r.json()
    assert pending["revision"] == 1 and pending["state"] == "Pending"
    assert decide(h, pending, token=h.operator).status_code == 403
    with ThreadPoolExecutor(max_workers=8) as pool:
        results = list(pool.map(lambda _: decide(h, pending), range(20)))
    assert all(r.status_code == 200 for r in results), [r.text for r in results]
    assert all(r.json() == results[0].json() for r in results)
    assert int(balance(h)["charged_microcredits"]) == original - 1
    assert all(query(h, f"SELECT * FROM control.{t}") == rows for t, rows in before.items())
    assert len(query(h, "SELECT * FROM control.credit_correction_decisions")) == 1
    assert (
        len(query(h, "SELECT * FROM control.credit_postings WHERE correction_id IS NOT NULL")) == 1
    )
    for scope, target in (
        ("account", group["account_id"]),
        ("tenant", TENANT),
        ("principal", ALICE),
        ("team", PROJECT),
        ("project", PROJECT),
    ):
        with h.db.uow() as u:
            assert (
                u.credit_execution.charges(TENANT, utc_month(datetime.now(UTC))[0], scope, target)
                == original - 1
            )
    self_entries = h.client.get(
        "/api/v1/credit/entries", params={"project_id": h.project}, headers=h.headers
    ).json()
    assert self_entries["items"][0]["kind"] == "CreditAdjustment"
    assert self_entries["items"][0]["correction_id"] == pending["id"]
    assert "evidence_ref" not in self_entries["items"][0]


def test_competing_refunds_source_change_and_refund_bound(h, submit):
    group = settled(h, submit)
    amount = str(group["posted_microcredits"])
    assert request(h, group, amount=str(int(amount) + 1)).status_code == 409
    first, second = request(h, group, amount=amount).json(), request(h, group, amount=amount).json()
    with ThreadPoolExecutor(max_workers=2) as pool:
        results = list(pool.map(lambda row: decide(h, row, key=row["id"]), (first, second)))
    assert sorted(r.status_code for r in results) == [200, 409]
    assert balance(h)["charged_microcredits"] == "0"
    pending = first if results[0].status_code == 409 else second
    assert decide(h, pending, "Rejected", key="reject").json()["state"] == "Rejected"
    assert (
        len(query(h, "SELECT * FROM control.credit_postings WHERE correction_id IS NOT NULL")) == 1
    )
    assert request(h, group).status_code == 409


def test_requester_and_decider_current_authorization_on_replay(h, submit):
    group = settled(h, submit)
    pending = request(h, group).json()
    query(h, "UPDATE control.principals SET disabled=true WHERE subject='local-operator'")
    rejected = decide(h, pending)
    assert rejected.status_code == 409 and rejected.json()["error"]["code"] == "RequesterRevoked"
    query(h, "UPDATE control.principals SET disabled=false WHERE subject='local-operator'")
    assert decide(h, pending).status_code == 200
    query(h, "UPDATE control.principals SET policy_admin=false WHERE id=%s", (BOB,))
    assert decide(h, pending).status_code == 403


@pytest.mark.parametrize("stage", ["request", "decision"])
def test_correction_audit_failure_rolls_back_all_writes(h, submit, monkeypatch, stage):
    group = settled(h, submit)
    pending = request(h, group).json() if stage == "decision" else None
    tables = (
        "credit_corrections",
        "credit_correction_decisions",
        "credit_postings",
        "admin_commands",
        "audit",
    )
    before = {t: query(h, f"SELECT * FROM control.{t}") for t in tables}
    original = Operations.audit

    def fail(self, *args, **kwargs):
        original(self, *args, **kwargs)
        raise RuntimeError("audit injected failure")

    monkeypatch.setattr(Operations, "audit", fail)
    svc = CreditCorrectionService(h.db.uow)
    with pytest.raises(RuntimeError, match="injected"):
        if pending:
            svc.change_correction(
                h.bob, UUID(pending["id"]), {"decision": "Approved", "reason": "review"}, 1, "fault"
            )
        else:
            svc.change_correction(h.operator, None, values(group), 0, "fault")
    assert all(query(h, f"SELECT * FROM control.{t}") == rows for t, rows in before.items())


def test_posting_failure_restarts_without_partial_decision(h, submit):
    group = settled(h, submit)
    pending = request(h, group).json()
    query(
        h,
        """CREATE FUNCTION control.fail_correction() RETURNS trigger LANGUAGE plpgsql AS $$ BEGIN IF NEW.correction_id IS NOT NULL THEN RAISE EXCEPTION 'injected'; END IF; RETURN NEW; END; $$""",
    )
    query(
        h,
        "CREATE TRIGGER fail_correction BEFORE INSERT ON control.credit_postings FOR EACH ROW EXECUTE FUNCTION control.fail_correction()",
    )
    failed = decide(h, pending)
    assert failed.status_code == 503 and failed.json()["error"]["code"] == "DatabaseUnavailable"
    assert not query(h, "SELECT * FROM control.credit_correction_decisions")
    query(h, "DROP TRIGGER fail_correction ON control.credit_postings")
    assert decide(h, pending).json()["state"] == "Approved"
    assert decide(h, pending).json()["state"] == "Approved"
    assert (
        len(query(h, "SELECT * FROM control.credit_postings WHERE correction_id IS NOT NULL")) == 1
    )


def test_old_period_debt_resolved_without_minting_current_credit(h, submit, monkeypatch):
    group = settled(h, submit, monkeypatch, past=True)
    before = balance(h)
    assert before["prior_debt_microcredits"] == "3000000" and before["exposure_blocked"]
    start = query(
        h, "SELECT starts_at FROM control.credit_periods WHERE id=%s", (group["period_id"],)
    )[0]["starts_at"]
    assert report(h, start).json()["debt_microcredits"] == "3000000"
    assert grant(h, amount="123", revision=1, key="new-month-grant").status_code == 200
    assert balance(h)["exposure_blocked"]
    pending = request(h, group, amount="3000000").json()
    assert decide(h, pending).status_code == 200
    after = balance(h)
    assert after["prior_debt_microcredits"] == "0" and not after["exposure_blocked"]
    assert after["available_microcredits"] == "2000123"
    assert hold(h)["finalized_microcredits"] == 3000000
    assert report(h, start).json()["net_charged_microcredits"] == "0"


def test_unknown_reservation_blocks_correction_and_is_never_released(h, submit):
    group = settled(h, submit)
    pending = request(h, group).json()
    query(h, "UPDATE control.reservations SET state='Unknown'")
    before = query(h, "SELECT * FROM control.reservations")
    r = decide(h, pending)
    assert r.status_code == 409 and r.json()["error"]["code"] == "CreditSourceUnsettled"
    assert request(h, group).status_code == 409
    assert query(h, "SELECT * FROM control.reservations") == before
    assert not query(h, "SELECT * FROM control.credit_correction_decisions")


def test_fifo_allocation_projection_and_large_integer_debit(h, submit):
    group = settled(h, submit)
    assert grant(h, amount="3000000", revision=1, key="second-grant").status_code == 200
    debit = request(h, group, "Debit", "2500000").json()
    assert decide(h, debit).status_code == 200
    rows = report(h, allocations=True).json()["items"]
    assert len(rows) == 2
    ordered = sorted(rows, key=lambda r: (r["valid_from"], r["id"]))
    assert ordered[0]["consumed_microcredits"] == "2000000"
    net = int(group["posted_microcredits"]) + 2500000
    assert int(ordered[1]["consumed_microcredits"]) == net - 2000000
    assert report(h).json()["net_charged_microcredits"] == str(net)
    huge = "99999999999999999999999999999999999999"
    more = request(h, group, "Debit", huge).json()
    assert decide(h, more, key="huge").status_code == 200
    assert int(balance(h)["debt_microcredits"]) == int(huge) + net - 5000000


def test_period_expiry_projection_preserves_unknown_hold(h, submit):
    setup(h)
    w = prepared(h, submit)
    assert Scheduler(h.db.uow, h.runtime).admit(w)
    current = utc_month(datetime.now(UTC))[0]
    prior = utc_month(current - timedelta(days=1))[0]
    account = query(h, "SELECT id FROM control.billing_accounts")[0]["id"]
    pid, gid = uuid4(), uuid4()
    query(
        h,
        "INSERT INTO control.credit_periods VALUES (%s,%s,%s,%s,%s)",
        (pid, TENANT, account, prior, current),
    )
    query(
        h,
        "INSERT INTO control.credit_grants(id,tenant_id,project_id,account_id,period_id,amount_microcredits,valid_from,expires_at,actor_id,source,reason) VALUES (%s,%s,%s,%s,%s,700000,%s,%s,%s,'fixture','expired fixture')",
        (gid, TENANT, PROJECT, account, pid, prior, current, ALICE),
    )
    query(
        h,
        "UPDATE control.credit_holds SET period_id=%s,state='Unknown',valid_until=%s",
        (pid, current),
    )
    before = hold(h)
    for _ in range(2):
        summary = report(h, prior).json()
        assert summary["expired_unused_microcredits"] == "70000"
        assert (
            summary["exposure_microcredits"] == "630000"
            and summary["unreserved_microcredits"] == "0"
        )
        allocation = report(h, prior, allocations=True).json()["items"][0]
        assert (
            allocation["reserved_microcredits"] == "630000"
            and allocation["expired_unused_microcredits"] == "70000"
        )
        assert balance(h)["exposure_blocked"]
    assert hold(h) == before


def test_read_scope_cursor_and_invalid_input(h, submit):
    group = settled(h, submit)
    for i in range(3):
        assert request(h, group, key=str(i)).status_code == 200
    path = "/api/v1/credit/corrections"
    first = h.client.get(
        path, params={"project_id": h.project, "limit": 1}, headers=headers(h)
    ).json()
    cursor = first["next_cursor"]
    second = h.client.get(
        path, params={"project_id": h.project, "limit": 1, "cursor": cursor}, headers=headers(h)
    )
    assert second.status_code == 200 and second.json()["items"][0]["id"] != first["items"][0]["id"]
    assert (
        h.client.get(
            path, params={"project_id": h.other_project, "cursor": cursor}, headers=headers(h)
        ).status_code
        == 400
    )
    target = first["items"][0]["id"]
    assert h.client.get(path + "/" + target, headers=h.headers).status_code == 403
    query(h, "UPDATE control.principals SET policy_admin=false WHERE id=%s", (BOB,))
    assert (
        h.client.get(path + "/" + target, headers={"Authorization": "Bearer " + h.bob}).status_code
        == 404
    )
    assert report(h, datetime.now(UTC)).status_code == 422
    assert report(h, datetime(9999, 12, 1, tzinfo=UTC)).status_code == 422
    for amount in (True, 1, "-1", "1.0", "0"):
        r = h.client.post(path, json=values(group, amount=amount), headers=headers(h, str(uuid4())))
        assert r.status_code == 422
    assert not query(h, "SELECT * FROM control.credit_correction_decisions")


def test_history_guards_and_rejected_posting(h, submit):
    group = settled(h, submit)
    row = request(h, group).json()
    assert decide(h, row, "Rejected").status_code == 200
    for table in ("credit_corrections", "credit_correction_decisions"):
        with pytest.raises(psycopg.errors.RaiseException):
            query(h, f"DELETE FROM control.{table}")
    with pytest.raises(psycopg.errors.RaiseException):
        query(
            h,
            "INSERT INTO control.credit_postings(id,tenant_id,project_id,group_id,kind,amount_microcredits,correction_id) VALUES (%s,%s,%s,%s,'CreditAdjustment',1,%s)",
            (uuid4(), TENANT, PROJECT, group["id"], UUID(row["id"])),
        )


def test_budget_wait_details_are_admin_only_and_clear_on_admission(h, submit):
    from test_credit_execution import budget

    setup(h, principal="1")
    w = prepared(h, submit)
    scheduler = Scheduler(h.db.uow, h.runtime)
    assert not scheduler.admit(w)
    path = f"/api/v1/workloads/{w['id']}/diagnostics"
    detail = h.client.get(path, headers=headers(h)).json()["credit_wait_detail"]
    assert (
        detail["scope"] == "principal"
        and detail["needed_microcredits"] == "630000"
        and detail["available_microcredits"] == "1"
    )
    assert h.client.get(path, headers=h.headers).json()["credit_wait_detail"] is None
    budget(h, "principal", ALICE, "10000000", 1)
    assert scheduler.admit(w)
    assert h.client.get(path, headers=headers(h)).json()["credit_wait_detail"] is None
