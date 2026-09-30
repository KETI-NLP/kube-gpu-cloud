"""Read-only user-LWS progress on fresh PostgreSQL and synthetic I/O, not GPU evidence."""

from uuid import uuid4

import pytest
from gpu_platform.adapters.postgres.bootstrap import ALICE
from gpu_platform.application.serving_groups import ServingGroupWorker
from test_quota_accounting import query
from test_serving_deployments import PATH, stop
from test_serving_groups import FixtureLaunch, group_row
from test_serving_plans import snapshot
from test_user_serving import prepare


class SyntheticRuntime:
    def create(self, group):
        return {"lws_uid": str(uuid4())}

    def delete(self, group):
        return {"api_absent": True}


def accounts(h):
    return {
        table: query(h, "SELECT * FROM control." + table)
        for table in ("reservations", "credit_holds", "usage_intervals", "ledger", "attempts")
    }


@pytest.mark.parametrize("state", ["Pending", "Submitted", "ApiAbsent"])
def test_existing_progress_and_history_work_without_batch_query_or_refund(h, state):
    row, _, _, _ = prepare(h)
    worker = ServingGroupWorker(h.db.uow, SyntheticRuntime(), FixtureLaunch())
    if state != "Pending":
        assert worker.once()
    if state == "ApiAbsent":
        current = h.client.get(f"{PATH}/{row['id']}", headers=h.headers).json()
        assert stop(h, row, revision=current["revision"]).status_code == 200
        assert worker.once()
    group = group_row(h, row)
    assert group["state"] == state
    before, balances = snapshot(h), accounts(h)
    base = f"/api/v1/workloads/{group['workload_id']}"
    ordinary = h.client.get(base, headers=h.headers)
    assert ordinary.status_code == 409
    assert ordinary.json()["error"]["code"] == "CoordinatorMismatch"
    for _ in range(2):
        response = h.client.get(base + "/progress", headers=h.headers)
        assert response.status_code == 200, response.text
        view = response.json()
        assert view["workload_id"] == str(group["workload_id"])
        assert view["attempt_id"] == str(group["attempt_id"])
        assert [r["rank"] for r in view["ranks"]] == [0, 1]
        assert all(r["health"] == "missing" and r["latest"] is None for r in view["ranks"])
        assert view["progress"] is None and view["eta"]["seconds"] is None
        assert view["eta"]["reason"] == "missing-report"
        assert view["affects_deadline"] is view["affects_accounting"] is False
        history = h.client.get(base + "/reports", params={"rank": 0}, headers=h.headers)
        assert history.status_code == 200 and history.json() == {
            "items": [],
            "next_after_seq": None,
        }
    assert snapshot(h) == before and accounts(h) == balances
    if state == "ApiAbsent":
        assert sorted(r["state"] for r in balances["reservations"]) == ["Released", "Unknown"]
        assert sorted(r["state"] for r in balances["credit_holds"]) == ["Released", "Unknown"]
        assert not balances["usage_intervals"] and not balances["ledger"]


@pytest.mark.parametrize(
    "fault", ["revoked", "disabled", "no-token", "other-project", "foreign-id"]
)
def test_progress_reads_recheck_current_authority_without_accounting_changes(h, fault):
    row, _, _, _ = prepare(h)
    group = group_row(h, row)
    if fault == "revoked":
        query(h, "UPDATE control.memberships SET active=false WHERE principal_id=%s", (ALICE,))
    elif fault == "disabled":
        query(h, "UPDATE control.principals SET disabled=true WHERE id=%s", (ALICE,))
    headers = (
        {}
        if fault == "no-token"
        else {"Authorization": "Bearer " + h.bob}
        if fault == "other-project"
        else h.headers
    )
    identity = uuid4() if fault == "foreign-id" else group["workload_id"]
    before, balances = snapshot(h), accounts(h)
    for suffix in ("progress", "reports"):
        response = h.client.get(f"/api/v1/workloads/{identity}/{suffix}", headers=headers)
        assert response.status_code in {401, 403, 404}, response.text
        assert b"private-worker" not in response.content
    assert snapshot(h) == before and accounts(h) == balances
