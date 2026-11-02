from concurrent.futures import ThreadPoolExecutor
from datetime import UTC, datetime
from uuid import uuid4

import psycopg
import pytest
from gpu_platform.adapters.postgres.bootstrap import ALICE, BOB, PROJECT, TENANT
from gpu_platform.adapters.postgres.credit_management import CreditManagement
from gpu_platform.adapters.postgres.repositories import Operations
from gpu_platform.application.scheduler import Scheduler
from gpu_platform.application.serving import ServingDeployments
from test_credit_execution import budget, setup
from test_credit_management import configure, headers
from test_quota_accounting import prepared, query
from test_serving_plans import snapshot

PATH = "/api/v1/serving-deployments"
POOL = "33333333-3333-4333-8333-333333333333"  # Local policy fixture, not live placement.


def body(h, **extra):
    return {"project_id": h.project, "name": "test inference", "pool_id": POOL, **extra}


def create(h, key="create", **extra):
    return h.client.post(PATH, json=body(h, **extra), headers={**h.headers, "Idempotency-Key": key})


def preflight(h, row):
    return h.client.post(f"{PATH}/{row['id']}:preflight", headers=h.headers)


def stop(h, row, key="stop", revision=1, credential=None):
    return h.client.post(
        f"{PATH}/{row['id']}:stop",
        json={"reason": "stop draft"},
        headers={
            "Authorization": "Bearer " + (credential or h.token),
            "Idempotency-Key": key,
            "If-Match": f'"{revision}"',
        },
    )


def bind_serving(h, values):
    r = h.client.put(
        f"/api/v1/credit/rate-bindings/{h.project}/serving-lws",
        json=values,
        headers=headers(h, "serving-bind"),
    )
    assert r.status_code == 200, r.text


def configure_serving(h, amount="2000000"):
    setup(h, amount=amount)
    values = h.client.get(
        "/api/v1/credit/rates",
        params={"project_id": h.project, "kind": "training"},
        headers=h.headers,
    )
    # Read the configured binding through the same public API used by operators.
    assert values.status_code == 200, values.text
    rate = values.json()
    bind_serving(
        h,
        {k: rate[k] for k in ["version_id", "tier", "classes", "cleanup_margin_ms"]}
        | {"reason": "serving quote fixture"},
    )


def test_draft_journey_is_durable_idempotent_and_never_dispatches(h):
    before = snapshot(h)
    result = create(h)
    assert result.status_code == 201, result.text
    row = result.json()
    assert row["state"] == "Draft" and result.headers["etag"] == '"1"'
    assert row["execution_enabled"] is False and row["endpoint"] is None
    assert create(h).json() == row
    assert create(h, name="changed").status_code == 409
    # A new application instance reads persisted state, not process memory.
    assert ServingDeployments(h.db.uow).get(h.token, row["id"]) == row
    assert h.client.get(f"{PATH}/{row['id']}", headers=h.headers).json() == row
    assert h.client.get(PATH, params={"project_id": h.project}, headers=h.headers).json()[
        "items"
    ] == [row]
    assert preflight(h, row).json()["credit"]["reason"] == "Unpriced"
    stopped = stop(h, row)
    assert stopped.status_code == 200 and stopped.headers["etag"] == '"2"'
    assert stopped.json()["state"] == "Stopped" and stopped.json()["stopped_at"]
    assert stop(h, row).json() == stopped.json()
    assert stop(h, row, "stale").status_code == 412
    assert stop(h, row, "already", 2).status_code == 409
    assert preflight(h, row).status_code == 409
    after = snapshot(h)
    assert {
        t: n for t, n in after.items() if t not in {"serving_deployments", "idempotency", "audit"}
    } == {
        t: n for t, n in before.items() if t not in {"serving_deployments", "idempotency", "audit"}
    }
    assert after["audit"] - before["audit"] == 2
    assert after["idempotency"] - before["idempotency"] == 2


def test_concurrent_create_and_stop_have_one_effect(h):
    with ThreadPoolExecutor(max_workers=6) as pool:
        results = list(pool.map(lambda _: create(h), range(12)))
    assert all(r.status_code == 201 for r in results)
    assert len({r.json()["id"] for r in results}) == 1
    row = results[0].json()
    with ThreadPoolExecutor(max_workers=6) as pool:
        results = list(pool.map(lambda _: stop(h, row), range(12)))
    assert all(r.status_code == 200 for r in results)
    assert (
        len(
            query(
                h, "SELECT * FROM control.audit WHERE action IN ('serving.create','serving.stop')"
            )
        )
        == 2
    )


def test_concurrent_distinct_stops_require_current_revision(h):
    row = create(h).json()
    with ThreadPoolExecutor(max_workers=4) as pool:
        results = list(pool.map(lambda i: stop(h, row, str(i)), range(4)))
    assert sorted(r.status_code for r in results) == [200, 412, 412, 412]


@pytest.mark.parametrize("action", ["create", "stop"])
def test_audit_failure_rolls_back_intent_and_idempotency(h, monkeypatch, action):
    row = create(h).json() if action == "stop" else None
    before = snapshot(h)

    def fail(*args, **kwargs):
        raise RuntimeError("audit storage unavailable")

    monkeypatch.setattr(Operations, "audit", fail)
    with pytest.raises(RuntimeError, match="audit storage unavailable"):
        stop(h, row) if row else create(h)
    assert snapshot(h) == before
    if row:
        assert h.client.get(f"{PATH}/{row['id']}", headers=h.headers).json()["state"] == "Draft"


@pytest.mark.parametrize("fault", ["other-project", "revoked", "disabled", "no-token"])
def test_authority_rechecked_before_read_and_replay(h, fault):
    row = create(h).json()
    if fault == "revoked":
        query(h, "UPDATE control.memberships SET active=false WHERE principal_id=%s", (ALICE,))
    if fault == "disabled":
        query(h, "UPDATE control.principals SET disabled=true WHERE id=%s", (ALICE,))
    hdr = (
        {}
        if fault == "no-token"
        else ({"Authorization": "Bearer " + h.bob} if fault == "other-project" else h.headers)
    )
    for method, path, kwargs in [
        ("GET", f"{PATH}/{row['id']}", {}),
        ("GET", PATH, {"params": {"project_id": h.project}}),
        ("POST", f"{PATH}/{row['id']}:preflight", {}),
        ("POST", PATH, {"json": body(h)}),
        ("POST", f"{PATH}/{row['id']}:stop", {"json": {"reason": "x"}}),
    ]:
        r = h.client.request(
            method, path, headers={**hdr, "Idempotency-Key": "create", "If-Match": '"1"'}, **kwargs
        )
        assert r.status_code in {401, 403, 404}, r.text


def test_manager_preflight_uses_owner_budget_and_stop_permissions(h):
    row = create(h).json()
    query(
        h,
        "INSERT INTO control.memberships(tenant_id,project_id,principal_id,role) VALUES (%s,%s,%s,'researcher')",
        (TENANT, PROJECT, BOB),
    )
    assert stop(h, row, credential=h.bob).status_code == 403
    assert (
        h.client.post(
            f"{PATH}/{row['id']}:preflight", headers={"Authorization": "Bearer " + h.bob}
        ).status_code
        == 403
    )
    query(
        h,
        "UPDATE control.memberships SET role='manager' WHERE principal_id=%s AND project_id=%s",
        (BOB, PROJECT),
    )
    configure_serving(h)
    r = h.client.post(f"{PATH}/{row['id']}:preflight", headers={"Authorization": "Bearer " + h.bob})
    assert r.json()["owner_id"] == str(ALICE) and r.json()["credit"]["fits"]
    query(
        h,
        "UPDATE control.memberships SET role='manager' WHERE principal_id=%s AND project_id=%s",
        (BOB, PROJECT),
    )
    assert stop(h, row, credential=h.bob).status_code == 200


def test_owner_revocation_blocks_other_members_preflight(h):
    row = create(h).json()
    query(
        h,
        "INSERT INTO control.memberships(tenant_id,project_id,principal_id,role) VALUES (%s,%s,%s,'manager')",
        (TENANT, PROJECT, BOB),
    )
    query(h, "UPDATE control.principals SET disabled=true WHERE id=%s", (ALICE,))
    assert (
        h.client.post(
            f"{PATH}/{row['id']}:preflight", headers={"Authorization": "Bearer " + h.bob}
        ).status_code
        == 403
    )
    assert stop(h, row, credential=h.bob).status_code == 200  # cleanup remains possible


def test_page_is_project_scoped_and_bounded(h):
    ids = [create(h, str(i)).json()["id"] for i in range(3)]
    first = h.client.get(
        PATH, params={"project_id": h.project, "limit": 2}, headers=h.headers
    ).json()
    last = h.client.get(
        PATH,
        params={
            "project_id": h.project,
            "limit": 2,
            "after_position": first["next_after_position"],
        },
        headers=h.headers,
    ).json()
    assert [r["id"] for r in first["items"] + last["items"]] == ids
    assert last["next_after_position"] is None
    assert (
        h.client.get(
            PATH, params={"project_id": h.project, "limit": 201}, headers=h.headers
        ).status_code
        == 422
    )


@pytest.mark.parametrize(
    "extra",
    [
        {"max_allocated_seconds": True},
        {"name": " "},
        {"pool_id": str(uuid4())},
        {"desired": "Active"},
        {"profile": "other"},
        {"image": "arbitrary"},
    ],
)
def test_invalid_draft_does_not_create_audit_or_intent(h, extra):
    before = snapshot(h)
    assert create(h, **extra).status_code == 422
    assert snapshot(h) == before


def test_credit_quote_accounts_for_two_ranks_cleanup_and_no_reservations(h):
    configure_serving(h)
    row = create(h).json()
    before = snapshot(h)
    for _ in range(2):
        r = preflight(h, row)
        assert r.status_code == 200, r.text
        value = r.json()
        assert value["quota"]["fits"] and value["known_policy_checks_pass"]
        assert value["credit"]["estimated_hold_microcredits"] == "720000"
        assert value["credit"]["binding"] is False
        assert not value["admission_ready"] and not value["reservation_created"]
    assert snapshot(h) == before
    assert query(h, "SELECT sum(reserved_gpu) AS n FROM control.quota_buckets")[0]["n"] == 0


@pytest.mark.parametrize(
    "scope,target",
    [("tenant", TENANT), ("principal", ALICE), ("team", PROJECT), ("project", PROJECT)],
)
def test_all_four_credit_scopes_are_revalidated(h, scope, target):
    configure_serving(h)
    row = create(h).json()
    budget(h, scope, target, limit="659999", revision=1)
    result = preflight(h, row).json()
    assert not result["known_policy_checks_pass"]
    assert result["credit"]["reason"] == "BudgetExceeded"
    scopes = result["credit"]["scopes"]
    assert next(s for s in scopes if s["scope"] == scope)["fits"] is False
    assert all(set(s) == {"scope", "configured", "fits"} for s in scopes)


@pytest.mark.parametrize(
    "fault,reason",
    [
        ("quota", "QuotaCapacityUnavailable"),
        ("cap", "QuotaRequestTooLarge"),
        ("time", "TimeLimitExceeded"),
        ("missing", "MissingQuotaPolicy"),
    ],
)
def test_quota_preview_revalidates_six_scopes(h, fault, reason):
    row = create(h).json()
    if fault == "quota":
        query(h, "UPDATE control.quota_buckets SET reserved_gpu=1 WHERE scope_type='physical'")
    elif fault == "cap":
        query(h, "UPDATE control.quota_buckets SET memory_cap=1 WHERE scope_type='principal'")
    elif fault == "time":
        query(h, "UPDATE control.quota_buckets SET max_elapsed_ms=1000 WHERE scope_type='tenant'")
    else:
        query(h, "DELETE FROM control.quota_buckets WHERE scope_type='team'")
    before = snapshot(h)
    value = preflight(h, row).json()
    assert not value["quota"]["fits"] and value["quota"]["reason"] == reason
    assert snapshot(h) == before


@pytest.mark.parametrize(
    "fault,reason",
    [
        ("disabled", "CreditEnforcementDisabled"),
        ("account", "CreditInsufficient"),
        ("missing", "CreditConfigurationMissing"),
        ("future", "Unpriced"),
        ("month", "PeriodBoundary"),
    ],
)
def test_credit_preflight_fail_closed(h, monkeypatch, fault, reason):
    if fault in {"disabled", "account"}:
        _, values = configure(h)
        bind_serving(h, values)
        if fault == "account":
            r = h.client.post(
                "/api/v1/credit/enforcement:enable",
                json={"reason": "fixture"},
                headers=headers(h, "enable"),
            )
            assert r.status_code == 200
    else:
        configure_serving(h)
    if fault == "missing":
        query(
            h,
            "DELETE FROM control.credit_budget_periods WHERE policy_id IN (SELECT id FROM control.credit_budget_policies WHERE scope_type='team')",
        )
        query(h, "DELETE FROM control.credit_budget_policies WHERE scope_type='team'")
    elif fault == "future":
        monkeypatch.setattr(CreditManagement, "now", lambda _: datetime(2019, 1, 1, tzinfo=UTC))
    elif fault == "month":
        monkeypatch.setattr(
            CreditManagement, "now", lambda _: datetime(2026, 9, 30, 23, 59, tzinfo=UTC)
        )
    row = create(h).json()
    before = snapshot(h)
    result = preflight(h, row)
    assert result.status_code == 200, result.text
    assert result.json()["credit"]["reason"] == reason
    assert not result.json()["known_policy_checks_pass"]
    assert snapshot(h) == before


def test_database_rejects_modification_of_pinned_intent(h):
    row = create(h).json()
    with psycopg.connect(h.dsn) as c:
        with pytest.raises(psycopg.errors.RaiseException):
            c.execute(
                "UPDATE control.serving_deployments SET max_allocated_seconds=60 WHERE id=%s",
                (row["id"],),
            )


def test_executable_serving_stays_unavailable(h):
    row = create(h).json()
    assert h.client.get("/api/v1/capabilities", headers=h.headers).json()["serving"] is False
    assert h.client.post(f"{PATH}/{row['id']}:activate", headers=h.headers).status_code in {
        404,
        405,
    }


@pytest.mark.parametrize("uncertain", [False, True])
def test_existing_training_reservations_and_unknown_credit_block_preview(h, submit, uncertain):
    configure_serving(h, amount="1000000")
    workload = prepared(h, submit)
    assert Scheduler(h.db.uow, h.runtime).admit(workload)
    if uncertain:
        query(h, "UPDATE control.credit_holds SET state='Unknown'")
    row = create(h).json()
    before = snapshot(h)
    result = preflight(h, row).json()
    assert not result["quota"]["fits"]
    assert not result["credit"]["account_fits"]
    assert result["credit"]["reason"] == (
        "CreditExposureUncertain" if uncertain else "CreditInsufficient"
    )
    assert not result["known_policy_checks_pass"]
    assert snapshot(h) == before


@pytest.mark.parametrize("match,status", [(None, 428), ("1", 400), ('"0"', 400), ('"2"', 412)])
def test_stop_preconditions(h, match, status):
    row = create(h).json()
    hdr = {**h.headers, "Idempotency-Key": "stop"}
    if match:
        hdr["If-Match"] = match
    assert (
        h.client.post(f"{PATH}/{row['id']}:stop", json={"reason": "x"}, headers=hdr).status_code
        == status
    )
    assert h.client.get(f"{PATH}/{row['id']}", headers=h.headers).json()["state"] == "Draft"


def test_quote_prices_cpu_memory_and_fractional_gpu_once(h):
    from test_credit_management import rate_body

    version = str(uuid4())
    prices = rate_body()
    prices["rates"] = [
        {
            "tier": "test",
            "resource_class": m,
            "meter": m,
            "basis_quantity": str(quantity),
            "basis_ms": "1000",
            "price_microcredits": str(price),
        }
        for m, quantity, price in [("gpu", 3, 1), ("cpu", 1000, 3), ("memory", 1073741824, 5)]
    ]
    assert (
        h.client.post(
            f"/api/v1/credit/rates/{version}:publish", json=prices, headers=headers(h, "mixed-rate")
        ).status_code
        == 200
    )
    bind_serving(
        h,
        {
            "version_id": version,
            "tier": "test",
            "cleanup_margin_ms": 30000,
            "classes": {m: m for m in ["gpu", "cpu", "memory"]},
            "reason": "three meters",
        },
    )
    row = create(h, max_allocated_seconds=61).json()
    before = snapshot(h)
    credit = preflight(h, row).json()["credit"]
    assert credit["estimated_hold_microcredits"] == "11213"  # ceil(242/3 + 1452 + 9680)
    assert not credit["enforced"] and not credit["fits"]
    assert snapshot(h) == before
