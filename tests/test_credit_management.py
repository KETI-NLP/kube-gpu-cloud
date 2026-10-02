from concurrent.futures import ThreadPoolExecutor
from datetime import UTC, datetime, timedelta
from uuid import UUID, uuid4

import psycopg
import pytest
from conftest import query
from gpu_platform.adapters.postgres.bootstrap import ALICE, BOB, PROJECT, TENANT
from gpu_platform.adapters.postgres.credit_management import CreditManagement
from gpu_platform.adapters.postgres.repositories import Operations


def headers(h, key="test", revision=0):
    return {
        "Authorization": "Bearer " + h.operator,
        "If-Match": f'"{revision}"',
        "Idempotency-Key": key,
    }


def rate_body(price="3600000"):
    return {
        "effective_at": "2020-01-01T00:00:00Z",
        "reason": "test-only price",
        "rates": [
            {
                "tier": "test",
                "resource_class": m,
                "meter": m,
                "basis_quantity": "1",
                "basis_ms": "3600000",
                "price_microcredits": price if m == "gpu" else "0",
            }
            for m in ("gpu", "cpu", "memory")
        ],
    }


def configure(h):
    version = str(uuid4())
    result = h.client.post(
        f"/api/v1/credit/rates/{version}:publish", json=rate_body(), headers=headers(h)
    )
    assert result.status_code == 200, result.text
    body = {
        "version_id": version,
        "tier": "test",
        "classes": {"gpu": "gpu", "cpu": "cpu", "memory": "memory"},
        "cleanup_margin_ms": 30000,
        "reason": "local profile",
    }
    result = h.client.put(
        f"/api/v1/credit/rate-bindings/{h.project}/training", json=body, headers=headers(h)
    )
    assert result.status_code == 200, result.text
    return version, body


def grant(h, key="grant", revision=0, amount="1000000", credential=None):
    hdr = headers(h, key, revision)
    if credential:
        hdr["Authorization"] = "Bearer " + credential
    return h.client.post(
        "/api/v1/credit/grants",
        json={
            "project_id": h.project,
            "amount_microcredits": amount,
            "source": "test",
            "reason": "internal allowance",
        },
        headers=hdr,
    )


def test_credit_api_journey_and_read_only_quote(h):
    version, _ = configure(h)
    assert grant(h).status_code == 200
    admin = headers(h)
    for scope, target in [
        ("tenant", TENANT),
        ("principal", ALICE),
        ("team", PROJECT),
        ("project", PROJECT),
    ]:
        result = h.client.put(
            f"/api/v1/credit/budgets/{scope}/{target}",
            json={
                "limit_microcredits": "99999999999999999999999999999999999999",
                "reason": "monthly cap",
            },
            headers=admin,
        )
        assert result.status_code == 200, result.text
        assert result.json()["limit_microcredits"] == "99999999999999999999999999999999999999"
        assert result.json()["enforced"] is False
        assert result.json()["materialized"] is True
    tables = (
        "workloads",
        "credit_periods",
        "credit_snapshots",
        "credit_postings",
        "reservations",
        "admin_commands",
        "audit",
    )
    before = {t: query(h, f"SELECT count(*) AS n FROM control.{t}")[0]["n"] for t in tables}
    q = h.client.post("/api/v1/credit/quotes", json={"project_id": h.project}, headers=h.headers)
    assert q.status_code == 200, q.text
    assert q.json()["estimated_hold_microcredits"] == "630000"
    assert (
        q.json()["version_id"] == version
        and q.json()["enforced"] is False
        and q.json()["binding"] is False
    )
    own = h.client.get(
        "/api/v1/credit/balances", params={"project_id": h.project}, headers=h.headers
    ).json()
    assert own["scope"] == "self" and own["granted_microcredits"] is None
    assert own["available_microcredits"] is None and own["held_microcredits"] is None
    full = h.client.get(
        "/api/v1/credit/balances", params={"project_id": h.project}, headers=admin
    ).json()
    assert full["granted_microcredits"] == "1000000" and full["revision"] == 1
    assert (
        full["unreserved_net_microcredits"] == "1000000" and full["available_microcredits"] is None
    )
    assert (
        h.client.get(
            "/api/v1/credit/entries", params={"project_id": h.project}, headers=h.headers
        ).json()["items"]
        == []
    )
    assert (
        h.client.get(f"/api/v1/credit/budgets/principal/{ALICE}", headers=h.headers).json()[
            "revision"
        ]
        == 1
    )
    assert before == {t: query(h, f"SELECT count(*) AS n FROM control.{t}")[0]["n"] for t in tables}
    caps = h.client.get("/api/v1/capabilities", headers=h.headers).json()
    assert caps["credit_management"] and not caps["credit_budget"] and not caps["period_budget"]


@pytest.mark.parametrize("bad", [1, True, "-1", "1.5", "1e6", "01", "NaN", "1" * 39, "0"])
def test_grant_amount_requires_canonical_positive_integer_string(h, bad):
    assert grant(h, amount=bad).status_code == 422
    assert not query(h, "SELECT * FROM control.credit_grants")
    assert not query(h, "SELECT * FROM control.admin_commands")


@pytest.mark.parametrize("same_key", [True, False])
def test_concurrent_grants_idempotency_and_account_revision(h, same_key):
    with ThreadPoolExecutor(max_workers=10) as pool:
        results = list(pool.map(lambda i: grant(h, key="same" if same_key else str(i)), range(20)))
    assert sum(r.status_code == 200 for r in results) == (20 if same_key else 1)
    assert all(r.status_code in {200, 412} for r in results)
    assert query(h, "SELECT count(*) AS n FROM control.credit_grants")[0]["n"] == 1
    assert (
        query(h, "SELECT count(*) AS n FROM control.credit_postings WHERE kind='Grant'")[0]["n"]
        == 1
    )
    assert (
        grant(
            h,
            key="same"
            if same_key
            else next(str(i) for i, r in enumerate(results) if r.status_code == 200),
            amount="2",
        ).status_code
        == 409
    )


def test_current_authorization_scope_and_cursor_rechecked(h):
    configure(h)
    assert grant(h).status_code == 200
    assert grant(h, key="g2", revision=1).status_code == 200
    for path in ("rates", "balances", "entries"):
        assert (
            h.client.get(
                "/api/v1/credit/" + path, params={"project_id": h.other_project}, headers=h.headers
            ).status_code
            == 404
        )
    assert grant(h, credential=h.token).status_code == 403
    for scope, target in [("principal", BOB), ("project", PROJECT), ("tenant", TENANT)]:
        assert (
            h.client.get(f"/api/v1/credit/budgets/{scope}/{target}", headers=h.headers).status_code
            == 404
        )
    result = h.client.get(
        "/api/v1/credit/entries", params={"project_id": h.project, "limit": 1}, headers=headers(h)
    ).json()
    cursor = result["next_cursor"]
    assert cursor and len(result["items"]) == 1
    last = h.client.get(
        "/api/v1/credit/entries",
        params={"project_id": h.project, "limit": 1, "cursor": cursor},
        headers=headers(h),
    ).json()
    assert last["items"][0]["id"] != result["items"][0]["id"] and last["next_cursor"] is None
    for hdr, project, value in [
        (h.headers, h.project, cursor),
        (headers(h), h.other_project, cursor),
        (headers(h), h.project, cursor[:-3] + "abc"),
    ]:
        assert (
            h.client.get(
                "/api/v1/credit/entries",
                params={"project_id": project, "cursor": value},
                headers=hdr,
            ).status_code
            == 400
        )
    with psycopg.connect(h.dsn) as c:
        c.execute("UPDATE control.principals SET policy_admin=false WHERE subject='local-operator'")
    assert grant(h).status_code == 403  # cannot retrieve cached successful mutation after demotion
    with psycopg.connect(h.dsn) as c:
        c.execute(
            "UPDATE control.memberships SET active=false WHERE principal_id=(SELECT id FROM control.principals WHERE subject='local-operator')"
        )
    assert (
        h.client.get(
            "/api/v1/credit/entries",
            params={"project_id": h.project, "cursor": cursor},
            headers=headers(h),
        ).status_code
        == 404
    )


@pytest.mark.parametrize("action", ["publish", "bind", "grant", "budget"])
def test_admin_audit_failure_rolls_back_every_credit_write(h, monkeypatch, action):
    version, binding = configure(h)
    original = Operations.audit

    def fail(self, *args, **kwargs):
        original(self, *args, **kwargs)
        raise RuntimeError("injected audit failure")

    monkeypatch.setattr(Operations, "audit", fail)
    tables = (
        "credit_grants",
        "credit_postings",
        "credit_budget_policies",
        "credit_budget_periods",
        "admin_commands",
        "audit",
        "billing_accounts",
        "credit_periods",
        "rate_versions",
    )
    before = {t: query(h, f"SELECT count(*) AS n FROM control.{t}")[0]["n"] for t in tables}
    with pytest.raises(RuntimeError, match="injected"):
        if action == "publish":
            h.client.post(
                f"/api/v1/credit/rates/{uuid4()}:publish",
                json=rate_body(),
                headers=headers(h, "failure"),
            )
        elif action == "bind":
            h.client.put(
                f"/api/v1/credit/rate-bindings/{h.project}/training",
                json={**binding, "cleanup_margin_ms": 0},
                headers=headers(h, "failure", 1),
            )
        elif action == "grant":
            grant(h, key="failure")
        else:
            h.client.put(
                f"/api/v1/credit/budgets/principal/{ALICE}",
                json={"limit_microcredits": "5", "reason": "test"},
                headers=headers(h, "failure"),
            )
    assert before == {t: query(h, f"SELECT count(*) AS n FROM control.{t}")[0]["n"] for t in tables}
    assert query(h, "SELECT revision FROM control.credit_rate_bindings")[0]["revision"] == 1


def test_rate_versions_bindings_etags_and_invalid_quotes(h, submit):
    version, binding = configure(h)
    wid = UUID(submit().json()["workload_id"])
    with h.db.uow() as u:
        snapshot = u.credits.pin(TENANT, wid, UUID(version), "test", binding["classes"])
        u.commit()
    newer = str(uuid4())
    assert (
        h.client.post(
            f"/api/v1/credit/rates/{newer}:publish", json=rate_body("7200000"), headers=headers(h)
        ).status_code
        == 200
    )
    assert (
        h.client.put(
            f"/api/v1/credit/rate-bindings/{h.project}/training",
            json={**binding, "version_id": newer},
            headers=headers(h, "new", 1),
        ).status_code
        == 200
    )
    assert (
        h.client.post(
            "/api/v1/credit/quotes", json={"project_id": h.project}, headers=h.headers
        ).json()["estimated_hold_microcredits"]
        == "1260000"
    )
    assert (
        query(h, "SELECT version_id FROM control.credit_snapshots")[0]["version_id"]
        == snapshot["version_id"]
    )
    assert (
        h.client.put(
            f"/api/v1/credit/rate-bindings/{h.project}/training",
            json=binding,
            headers=headers(h, "stale", 1),
        ).status_code
        == 412
    )
    assert (
        h.client.put(
            f"/api/v1/credit/rate-bindings/{h.project}/training",
            json=binding,
            headers={"Authorization": "Bearer " + h.operator, "Idempotency-Key": "no-revision"},
        ).status_code
        == 428
    )
    assert (
        h.client.put(
            f"/api/v1/credit/rate-bindings/{h.project}/training",
            json={**binding, "classes": {**binding["classes"], "gpu": "missing"}},
            headers=headers(h, "bad", 2),
        ).status_code
        == 409
    )
    assert (
        h.client.post(
            "/api/v1/credit/quotes",
            json={"project_id": h.project, "tier": "cheap"},
            headers=h.headers,
        ).status_code
        == 422
    )
    duplicate = rate_body()
    duplicate["rates"].append(duplicate["rates"][0])
    assert (
        h.client.post(
            f"/api/v1/credit/rates/{uuid4()}:publish", json=duplicate, headers=headers(h)
        ).status_code
        == 422
    )
    assert (
        h.client.post(
            "/api/v1/credit/quotes",
            json={"project_id": h.other_project},
            headers={"Authorization": "Bearer " + h.bob},
        ).status_code
        == 409
    )


def test_period_rollover_quotes_and_no_implicit_bucket_writes(h, monkeypatch):
    configure(h)
    path = f"/api/v1/credit/budgets/principal/{ALICE}"
    monkeypatch.setattr(
        CreditManagement, "now", lambda _: datetime(2028, 2, 29, 23, 59, 59, tzinfo=UTC)
    )
    assert (
        h.client.put(
            path, json={"limit_microcredits": "5", "reason": "monthly"}, headers=headers(h)
        ).status_code
        == 200
    )
    quote = h.client.post(
        "/api/v1/credit/quotes", json={"project_id": h.project}, headers=h.headers
    ).json()
    assert quote["fits_current_period"] is False and quote["reason"] == "PeriodBoundary"
    monkeypatch.setattr(CreditManagement, "now", lambda _: datetime(2028, 3, 1, tzinfo=UTC))
    value = h.client.get(path, headers=h.headers).json()
    assert value["materialized"] is False and value["limit_microcredits"] == "5"
    assert len(query(h, "SELECT * FROM control.credit_budget_periods")) == 1
    assert (
        h.client.put(
            path,
            json={"limit_microcredits": "3", "reason": "lower"},
            headers=headers(h, "march", 1),
        ).status_code
        == 200
    )
    rows = query(
        h, "SELECT limit_microcredits FROM control.credit_budget_periods ORDER BY starts_at"
    )
    assert [int(r["limit_microcredits"]) for r in rows] == [5, 3]


def test_grant_and_budget_tenant_integrity_append_only(h):
    assert grant(h).status_code == 200
    for statement in (
        "UPDATE control.credit_grants SET amount_microcredits=1",
        "DELETE FROM control.credit_grants",
        "DELETE FROM control.credit_postings WHERE kind='Grant'",
    ):
        with pytest.raises(psycopg.errors.RaiseException), psycopg.connect(h.dsn) as c:
            c.execute(statement)
    with pytest.raises(psycopg.errors.RaiseException), psycopg.connect(h.dsn) as c:
        c.execute(
            """INSERT INTO control.credit_grants(id,tenant_id,project_id,account_id,period_id,amount_microcredits,valid_from,expires_at,actor_id,source,reason)
                     SELECT %s,tenant_id,project_id,account_id,period_id,1,valid_from,expires_at+interval '1 day',actor_id,source,reason
                     FROM control.credit_grants LIMIT 1""",
            (uuid4(),),
        )
    path = f"/api/v1/credit/budgets/principal/{uuid4()}"
    assert (
        h.client.put(
            path, json={"limit_microcredits": "0", "reason": "scope test"}, headers=headers(h)
        ).status_code
        == 404
    )
    with pytest.raises(psycopg.errors.ForeignKeyViolation), psycopg.connect(h.dsn) as c:
        c.execute(
            "INSERT INTO control.credit_budget_policies(id,tenant_id,scope_type,principal_id,limit_microcredits,revision) VALUES (%s,%s,'principal',%s,0,1)",
            (uuid4(), TENANT, uuid4()),
        )


@pytest.mark.parametrize("previous_period", [False, True], ids=["current-month", "previous-month"])
def test_large_balances_exact_and_repeatable_snapshot_isolation(h, submit, previous_period):
    from gpu_platform.domain.credits import utc_month
    from gpu_platform.domain.models import Actor
    from test_credits import setup_credit, source

    _, aid, _, _ = setup_credit(h, submit)
    amount = 10**38 - 1
    assert grant(h, amount=str(amount)).status_code == 200
    # The grant's durable timestamp, not the helper's fixed September fixture, selects
    # the charge period. A previous-month posting remains in history but must not
    # reduce this month's allowance.
    granted_at = query(h, "SELECT valid_from FROM control.credit_grants")[0]["valid_from"]
    period_start = utc_month(granted_at)[0]
    charge_start = period_start - timedelta(milliseconds=1) if previous_period else granted_at
    lid = source(h, aid, start=charge_start)
    actor = Actor(TENANT, ALICE, "fixture", True)
    with h.db.uow() as reader:
        reader.credit_management.read_snapshot()
        first = reader.credit_management.balances(actor, PROJECT, True)
        with h.db.uow() as writer:
            posting = writer.credits.price(TENANT, lid)
            assert int(posting["amount_microcredits"]) == 1
            writer.commit()
        again = reader.credit_management.balances(actor, PROJECT, True)
        assert first == again and first["charged_microcredits"] == "0"
    view = h.client.get(
        "/api/v1/credit/balances", params={"project_id": h.project}, headers=headers(h)
    ).json()
    expected_charge = 0 if previous_period else 1
    assert view["charged_microcredits"] == str(expected_charge)
    assert view["unreserved_net_microcredits"] == str(amount - expected_charge)
    own = h.client.get(
        "/api/v1/credit/entries", params={"project_id": h.project}, headers=h.headers
    ).json()
    assert len(own["items"]) == 1 and own["items"][0]["kind"] == "Charge"
    with psycopg.connect(h.dsn) as c:
        c.execute(
            "INSERT INTO control.memberships(tenant_id,project_id,principal_id,role) VALUES (%s,%s,%s,'researcher')",
            (TENANT, PROJECT, BOB),
        )
    assert (
        h.client.get(
            "/api/v1/credit/entries",
            params={"project_id": h.project},
            headers={"Authorization": "Bearer " + h.bob},
        ).json()["items"]
        == []
    )


def test_expired_grants_are_not_available_in_new_month(h, monkeypatch):
    with monkeypatch.context() as old_clock:
        old_clock.setattr(CreditManagement, "now", lambda _: datetime(2020, 1, 2, tzinfo=UTC))
        assert grant(h, amount="500").status_code == 200
    assert grant(h, key="current", revision=1, amount="3").status_code == 200
    view = h.client.get(
        "/api/v1/credit/balances", params={"project_id": h.project}, headers=headers(h)
    ).json()
    assert view["granted_microcredits"] == "3" and view["revision"] == 2
    assert len(query(h, "SELECT * FROM control.credit_grants")) == 2
