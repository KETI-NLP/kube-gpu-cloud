"""Synthetic LWS on fresh /tmp PG; no physical release or pilot authority."""

from concurrent.futures import ThreadPoolExecutor
from uuid import uuid4

import psycopg
import pytest
import test_user_serving_metering as metering_fixtures
from gpu_platform.adapters.postgres.credit_execution import CreditExecution
from gpu_platform.application.serving_reservations import ServingReservations
from gpu_platform.application.user_serving_routes import RegisteredUserServingWorker
from gpu_platform.domain.models import Actor, Problem
from psycopg.rows import dict_row
from test_credit_management import headers
from test_quota_accounting import query
from test_serving_deployments import PATH, stop
from test_serving_groups import group_row
from test_serving_plans import snapshot
from test_user_serving import create

metered_user = metering_fixtures.metered_user


def unknown(h, f):
    current = h.client.get(f"{PATH}/{f['row']['id']}", headers=h.headers).json()
    result = stop(h, f["row"], revision=current["revision"])
    assert result.status_code == 200, result.text
    assert f["worker"].once()
    assert group_row(h, f["row"])["state"] == "ApiAbsent"
    assert query(h, "SELECT state FROM control.credit_holds WHERE state='Unknown'")
    assert query(h, "SELECT state FROM control.reservations WHERE state='Unknown'")
    assert not query(h, "SELECT * FROM control.ledger")


def protected(h):
    # Count ALL central tables; also compare complete holds/quota instead of counts only.
    return {
        "tables": snapshot(h),
        "holds": query(h, "SELECT * FROM control.credit_holds ORDER BY id"),
        "reservations": query(h, "SELECT * FROM control.reservations ORDER BY id"),
        "quota": query(h, "SELECT * FROM control.quota_buckets ORDER BY id"),
    }


@pytest.mark.parametrize("replay", [True, False])
def test_new_user_lws_reserve_race_recreates_service_but_never_refunds_unknown(
    h, metered_user, replay
):
    unknown(h, metered_user)
    response = create(h, key="next-LWS-not-a-new-tenant")
    assert response.status_code == 201, response.text
    row = response.json()
    before = protected(h)

    def attempt(index):
        # Recreate the application service on every attempt; no cached denial/grant.
        manager = ServingReservations(h.db.uow)
        key = "same-denied-request" if replay else f"distinct-denied-request-{index}"
        try:
            manager.reserve(h.token, row["id"], 1, key)
        except Problem as error:
            return error.code, error.status
        raise AssertionError("Unknown tenant exposure must block this new reservation")

    with ThreadPoolExecutor(max_workers=4) as pool:
        assert list(pool.map(attempt, range(32))) == [("CreditExposureUncertain", 409)] * 32
    assert protected(h) == before
    assert h.client.get(f"{PATH}/{row['id']}", headers=h.headers).json()["state"] == "Draft"


def test_read_only_credit_guard_matches_reserve_without_price_or_history_writes(h, metered_user):
    unknown(h, metered_user)
    before = protected(h)
    with psycopg.connect(h.dsn, autocommit=True, row_factory=dict_row) as conn:
        with conn.transaction():
            conn.execute("SET TRANSACTION ISOLATION LEVEL REPEATABLE READ, READ ONLY")
            row = conn.execute(
                "SELECT w.tenant_id,w.submitter_id,w.credit_enforced FROM control.workloads w "
                "JOIN control.reservations r ON r.workload_id=w.id WHERE r.state='Unknown'"
            ).fetchone()
            assert row and row["credit_enforced"]
            credit = CreditExecution(conn)
            assert credit.mode(row["tenant_id"])["enabled"]
            assert credit.uncertain(row["tenant_id"])
            # Diagnostic Actor is NOT authentication. Only the guaranteed pre-DML
            # uncertainty rejection is called inside the read-only transaction.
            actor = Actor(row["tenant_id"], row["submitter_id"], "TEST-read-only-NOT-auth")
            with pytest.raises(Problem, match="CreditExposureUncertain") as denied:
                credit.prepare(actor, {"credit_enforced": True}, 0)
            assert denied.value.status == 409
            assert conn.execute("SHOW transaction_read_only").fetchone() == {
                "transaction_read_only": "on"
            }
    assert protected(h) == before


def test_worker_restart_and_batch_recovery_cannot_release_user_lws_unknown(h, metered_user):
    f = metered_user
    unknown(h, f)
    restarted = RegisteredUserServingWorker(
        h.db.uow, f["worker"].runtime, authority=f["worker"].runtime
    )
    assert not restarted.once()
    restarted.reconcile()
    before = protected(h)
    response = h.client.post(
        f"/api/v1/workloads/{f['group']['workload_id']}/recovery",
        json={"issuer_id": str(uuid4()), "reason": "TEST wrong batch recovery, NOT LWS proof"},
        headers=headers(h, "wrong-batch-recovery", 1),
    )
    assert response.status_code == 409, response.text
    assert response.json()["error"]["code"] == "CoordinatorMismatch"
    assert protected(h) == before
    assert group_row(h, f["row"])["state"] == "ApiAbsent"
