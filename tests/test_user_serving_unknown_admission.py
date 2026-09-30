"""Fresh PostgreSQL/synthetic LWS: uncertain exposure is not an admission bypass."""

from concurrent.futures import ThreadPoolExecutor

import pytest
from gpu_platform.application.serving_groups import ServingGroupWorker
from gpu_platform.application.serving_reservations import ServingReservations
from gpu_platform.domain.models import Problem
from test_quota_accounting import query
from test_serving_deployments import PATH, preflight, stop
from test_serving_groups import FixtureLaunch, group_row
from test_serving_plans import snapshot
from test_serving_progress_read_paths import SyntheticRuntime, accounts
from test_user_serving import create, draft, prepare, reserve


def uncertain_prior_group(h):
    row, _, _, _ = prepare(h)
    worker = ServingGroupWorker(h.db.uow, SyntheticRuntime(), FixtureLaunch())
    assert worker.once()
    current = h.client.get(f"{PATH}/{row['id']}", headers=h.headers).json()
    assert stop(h, row, revision=current["revision"]).status_code == 200
    assert worker.once()
    assert group_row(h, row)["state"] == "ApiAbsent"
    return row


@pytest.mark.parametrize("gpu", [0, 1])
def test_uncertain_previous_group_blocks_fresh_user_draft_atomically(h, gpu):
    old = uncertain_prior_group(h)
    values = draft(h)
    values["spec"]["resources"]["gpu_per_node"] = gpu
    if not gpu:
        values["spec"]["resources"]["gpu_class"] = None
    response = create(h, values, key="fresh-after-unknown")
    assert response.status_code == 201, response.text
    row = response.json()
    before, balances = snapshot(h), accounts(h)
    preview = preflight(h, row)
    assert preview.status_code == 200, preview.text
    assert preview.json()["credit"]["reason"] == "CreditExposureUncertain"
    assert preview.json()["credit"]["fits"] is False
    for key in ("reserve", "reserve", "fresh-key"):
        denied = reserve(h, row, key=key)
        assert denied.status_code == 409, denied.text
        assert denied.json()["error"]["code"] == "CreditExposureUncertain"
        assert snapshot(h) == before and accounts(h) == balances
    # Reopening the application service cannot forget another group's durable Unknown.
    with pytest.raises(Problem, match="CreditExposureUncertain"):
        ServingReservations(h.db.uow).reserve(h.token, row["id"], 1, "reopened")
    assert snapshot(h) == before and accounts(h) == balances
    stopped = stop(h, row)
    assert stopped.status_code == 200, stopped.text
    assert stopped.json()["state"] == "Stopped"
    assert not stopped.json()["reservation_created"]
    assert not stopped.json()["reservation_active"]
    assert accounts(h) == balances
    assert group_row(h, old)["state"] == "ApiAbsent"
    assert not query(h, "SELECT * FROM control.serving_groups WHERE deployment_id=%s", (row["id"],))


@pytest.mark.parametrize("same_draft", [False, True])
def test_concurrent_user_reserves_do_not_bypass_previous_unknown(h, same_draft):
    uncertain_prior_group(h)
    rows = [create(h, key=f"new-{i}").json() for i in range(2)]
    targets = [rows[0], rows[0] if same_draft else rows[1]]
    before, balances = snapshot(h), accounts(h)

    def attempt(index):
        # Independent service/UoW per thread, sharing only the durable database.
        try:
            ServingReservations(h.db.uow).reserve(
                h.token, targets[index]["id"], 1, f"concurrent-{index}"
            )
        except Problem as error:
            return error.code
        return "unexpected-admission"

    with ThreadPoolExecutor(max_workers=2) as pool:
        assert list(pool.map(attempt, range(2))) == ["CreditExposureUncertain"] * 2
    assert snapshot(h) == before and accounts(h) == balances
    assert all(
        h.client.get(f"{PATH}/{row['id']}", headers=h.headers).json()["state"] == "Draft"
        for row in rows
    )
