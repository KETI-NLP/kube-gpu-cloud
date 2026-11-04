"""New admission may budget cold startup; existing issued windows never extend."""

from concurrent.futures import ThreadPoolExecutor
from datetime import timedelta
from uuid import uuid4

import pytest
from gpu_platform.adapters.postgres.bootstrap import ALICE, PROJECT, TENANT
from gpu_platform.adapters.postgres.credit_execution import CreditExecution
from gpu_platform.adapters.postgres.repositories import Operations
from gpu_platform.application.budget_preview import credit_preview
from gpu_platform.application.scheduler import Scheduler
from gpu_platform.domain.execution_window import require_serving_window, start_window
from gpu_platform.domain.models import Problem
from test_cpu_jobs import cpu as cpu
from test_credit_execution import budget, hold, setup
from test_credit_management import configure, headers
from test_ddp_jobs import ddp as ddp
from test_operating_bootstrap import empty_db as empty_db
from test_quota_accounting import prepared, query


def binding(h, window, *, revision=1, key=None, credential=None):
    row = query(h, "SELECT * FROM control.credit_rate_bindings WHERE kind='training'")[0]
    hdr = headers(h, key or str(uuid4()), revision)
    if credential:
        hdr["Authorization"] = "Bearer " + credential
    return h.client.put(
        f"/api/v1/credit/rate-bindings/{h.project}/training",
        headers=hdr,
        json={
            "version_id": str(row["version_id"]),
            "tier": row["tier"],
            "classes": row["classes"],
            "cleanup_margin_ms": row["cleanup_margin_ms"],
            "reason": "funded cold start",
            "start_window_ms": window,
        },
    )


def effects(h):
    return {
        table: query(
            h,
            f"SELECT (to_jsonb(t)-'incident_position') AS row FROM control.{table} t ORDER BY (to_jsonb(t)-'incident_position')::text",
        )
        for table in (
            "grants",
            "reservations",
            "reservation_buckets",
            "quota_buckets",
            "credit_holds",
            "credit_hold_budgets",
            "credit_snapshots",
            "credit_periods",
            "credit_budget_periods",
            "credit_postings",
            "ledger",
            "usage_intervals",
        )
    }


def test_operator_can_explicitly_budget_a_new_cold_start_window(h):
    _, body = configure(h)
    body["start_window_ms"] = 300000
    response = h.client.put(
        f"/api/v1/credit/rate-bindings/{h.project}/training",
        json=body,
        headers=headers(h, str(uuid4()), 1),
    )
    assert response.status_code == 200, response.text
    assert response.json()["start_window_ms"] == 300000


def test_default_start_window_is_inside_the_reserved_worst_case_cost(h, submit):
    setup(h)
    job = prepared(h, submit)
    assert Scheduler(h.db.uow, h.runtime).admit(job)
    # GPU1 * (600s execution + 30s startup + 30s cleanup), at 1000 microcredits/s.
    assert hold(h)["initial_microcredits"] == 660000


def test_new_window_preview_quote_hold_and_persisted_deadline_agree(h, submit):
    setup(h)
    assert binding(h, 300000).status_code == 200
    before = effects(h)
    quote = h.client.post(
        "/api/v1/credit/quotes", json={"project_id": h.project}, headers=h.headers
    )
    assert quote.status_code == 200, quote.text
    assert quote.json()["estimated_hold_microcredits"] == "930000"
    assert quote.json()["start_window_ms"] == 300000
    with h.db.uow() as u:
        actor = u.identity.for_admission(TENANT, ALICE)
        preview = credit_preview(
            u,
            actor,
            PROJECT,
            {
                "gpu_per_node": 1,
                "cpu_millicores_per_node": 1000,
                "memory_bytes_per_node": 1024**3,
            },
            1,
            600,
            "training",
            u.credit_management.now(),
        )
    assert preview["estimated_hold_microcredits"] == "930000" and preview["fits"]
    assert preview["start_window_ms"] == 300000
    assert effects(h) == before  # previews never reserve or pin prices
    job = prepared(h, submit)
    now = query(h, "SELECT clock_timestamp() AS t")[0]["t"]
    assert Scheduler(h.db.uow, h.runtime).admit(job)
    grant = query(h, "SELECT * FROM control.grants")[0]
    assert 299 < (grant["start_before"] - now).total_seconds() < 302
    assert now + timedelta(seconds=120) < grant["start_before"]
    reserved = hold(h)
    assert reserved["initial_microcredits"] == 930000 and reserved["binding_revision"] == 2
    assert reserved["valid_until"] == grant["start_before"] + timedelta(milliseconds=630000)
    assert len(query(h, "SELECT * FROM control.credit_hold_budgets")) == 4
    assert len(query(h, "SELECT * FROM control.reservation_buckets")) == 6


@pytest.mark.parametrize("bad", [True, False, "300000", 300000.0, None, 29999, 600001, -1])
def test_window_input_is_strict_and_rejection_has_no_effect(h, bad):
    configure(h)
    before = query(h, "SELECT * FROM control.credit_rate_bindings")
    history = query(h, "SELECT * FROM control.admin_commands")
    assert binding(h, bad).status_code == 422
    assert query(h, "SELECT * FROM control.credit_rate_bindings") == before
    assert query(h, "SELECT * FROM control.admin_commands") == history


def test_defaulted_old_idempotency_hash_and_response_stay_compatible(h):
    _, body = configure(h)
    # configure's original pre-067 body/key/revision remain replayable after restart.
    path = f"/api/v1/credit/rate-bindings/{h.project}/training"
    old = h.client.put(path, json=body, headers=headers(h))
    explicit = h.client.put(path, json={**body, "start_window_ms": 30000}, headers=headers(h))
    assert old.status_code == explicit.status_code == 200
    assert old.json() == explicit.json() and old.json()["revision"] == 1
    assert (
        h.client.put(path, json={**body, "start_window_ms": 300000}, headers=headers(h)).status_code
        == 409
    )


def test_window_cas_competition_and_current_authority(h):
    configure(h)
    with ThreadPoolExecutor(max_workers=6) as pool:
        responses = list(pool.map(lambda _: binding(h, 300000), range(12)))
    assert sum(r.status_code == 200 for r in responses) == 1
    assert all(r.status_code in {200, 412} for r in responses)
    assert binding(h, 600000, revision=2, credential=h.token).status_code == 403
    assert query(h, "SELECT revision FROM control.credit_rate_bindings")[0]["revision"] == 2


def test_binding_audit_failure_is_atomic(h, monkeypatch):
    configure(h)
    before = query(h, "SELECT * FROM control.credit_rate_bindings")

    def fail(*args, **kwargs):
        raise RuntimeError("audit unavailable")

    monkeypatch.setattr(Operations, "audit", fail)
    with pytest.raises(RuntimeError, match="audit unavailable"):
        binding(h, 300000)
    assert query(h, "SELECT * FROM control.credit_rate_bindings") == before


@pytest.mark.parametrize("limit_scope", ["account", "tenant", "principal", "team", "project"])
def test_startup_requires_funding_at_every_existing_scope(h, submit, limit_scope):
    setup(h, amount="929999" if limit_scope == "account" else "2000000")
    assert binding(h, 300000).status_code == 200
    if limit_scope != "account":
        target = {"tenant": TENANT, "principal": ALICE, "team": PROJECT, "project": PROJECT}[
            limit_scope
        ]
        budget(h, limit_scope, target, "929999", 1)
    job = prepared(h, submit)
    before = effects(h)
    assert not Scheduler(h.db.uow, h.runtime).admit(job)
    assert effects(h) == before
    reason = query(h, "SELECT wait_reason FROM control.attempts")[0]["wait_reason"]
    assert reason == ("CreditInsufficient" if limit_scope == "account" else "BudgetExceeded")


@pytest.mark.parametrize("unknown", [False, True])
def test_new_config_restart_does_not_extend_or_reprice_issued_grant(h, submit, unknown):
    setup(h)
    job = prepared(h, submit)
    assert Scheduler(h.db.uow, h.runtime).admit(job)
    assert h.worker.once()
    if unknown:
        # Local loss fixture, never a live physical-return assertion or release.
        query(h, "UPDATE control.credit_holds SET state='Unknown'")
    old_grants = query(h, "SELECT * FROM control.grants")
    old_hold = hold(h)
    assert binding(h, 300000).status_code == 200
    assert not Scheduler(h.db.uow, h.runtime).admit(job)
    with h.db.uow() as u:
        assert CreditExecution(u.conn).uncertain(TENANT) is unknown
    assert query(h, "SELECT * FROM control.grants") == old_grants and hold(h) == old_hold
    if unknown:
        waiting = prepared(h, submit, "after-unknown")
        assert not Scheduler(h.db.uow, h.runtime).admit(waiting)
        assert hold(h) == old_hold


@pytest.mark.parametrize("kind", ["serving-lws", "user-lws"])
def test_lws_total_start_and_runtime_bound_is_not_extended(kind):
    require_serving_window(kind, 600000, 300000)
    with pytest.raises(Problem, match="TimeLimitExceeded"):
        require_serving_window(kind, 600001, 300000)


@pytest.mark.parametrize("window", [30000, 300000, 600000])
def test_binding_window_boundaries(window):
    assert start_window({"start_window_ms": window}) == window


def test_bootstrap_default_hash_is_unchanged_and_nondefault_is_pinned():
    from gpu_platform.adapters.postgres.operating_bootstrap import OperatingBootstrapSpec, plan
    from test_operating_bootstrap import specification

    raw = specification()
    baseline = OperatingBootstrapSpec.model_validate(raw)
    assert all("start_window_ms" not in b for b in baseline.model_dump(mode="json")["bindings"])
    default_plan = plan(baseline)
    raw["bindings"][0]["start_window_ms"] = 30000
    assert plan(OperatingBootstrapSpec.model_validate(raw)) == default_plan
    raw["bindings"][0]["start_window_ms"] = 300000
    assert plan(OperatingBootstrapSpec.model_validate(raw)) != default_plan


def test_067_upgrade_defaults_bindings_without_releasing_legacy_unknown(h, submit, tmp_path):
    from gpu_platform.adapters.postgres.database import migrate, verify_schema
    from gpu_platform.entrypoints.restore_database_upgrade import (
        historical_database_snapshot,
        verify_upgraded_database,
    )
    from test_restore_database_audit import private

    setup(h)
    job = prepared(h, submit)
    assert Scheduler(h.db.uow, h.runtime).admit(job)
    # Construct schema066 TEST rows; this is not a live DB downgrade or a return proof.
    from schema_legacy_helpers import without_incident_schema

    without_incident_schema(h.dsn)
    query(
        h,
        "UPDATE control.credit_holds SET state='Unknown',initial_microcredits=630000,unconsumed_microcredits=630000",
    )
    query(h, "ALTER TABLE control.credit_rate_bindings DROP COLUMN start_window_ms")
    query(h, "DELETE FROM public.schema_migrations WHERE name='067_funded_start_window.sql'")
    before = effects(h)
    old_binding = query(h, "SELECT to_jsonb(t) AS row FROM control.credit_rate_bindings t")
    credential = private(tmp_path / "source.dsn", h.dsn)
    snapshot = tmp_path / "source066.json"
    receipt = historical_database_snapshot(credential, snapshot, source_schema_version=66)
    for _ in range(2):
        migrate(h.dsn)
        assert verify_schema(h.dsn) == 68
        assert effects(h) == before
        verified = verify_upgraded_database(credential, snapshot, receipt["snapshot_sha256"])
        assert verified["historical_state_preserved"] and verified["migrations_appended"] == 2
        assert (
            verified["new_empty_table_count"] == 0
            and not verified["unknown_state_release_authorized"]
        )
        assert (
            query(
                h, "SELECT to_jsonb(t)-'start_window_ms' AS row FROM control.credit_rate_bindings t"
            )
            == old_binding
        )
        assert (
            query(h, "SELECT start_window_ms FROM control.credit_rate_bindings")[0][
                "start_window_ms"
            ]
            == 30000
        )
    assert hold(h)["state"] == "Unknown" and hold(h)["initial_microcredits"] == 630000


def test_lws_oversized_combined_window_is_denied_before_any_reservation(h):
    from gpu_platform.application.serving_reservations import ServingReservations
    from test_serving_deployments import configure_serving, create, preflight

    configure_serving(h)
    rate = query(h, "SELECT * FROM control.credit_rate_bindings WHERE kind='serving-lws'")[0]
    response = h.client.put(
        f"/api/v1/credit/rate-bindings/{h.project}/serving-lws",
        json={
            "version_id": str(rate["version_id"]),
            "tier": rate["tier"],
            "classes": rate["classes"],
            "cleanup_margin_ms": rate["cleanup_margin_ms"],
            "start_window_ms": 300000,
            "reason": "cold LWS start",
        },
        headers=headers(h, str(uuid4()), 1),
    )
    assert response.status_code == 200, response.text
    row = create(h, max_allocated_seconds=601).json()
    before = effects(h)
    preview = preflight(h, row)
    assert preview.status_code == 200, preview.text
    assert not preview.json()["credit"]["fits"]
    assert "TimeLimitExceeded" in preview.json()["credit"]["reasons"]
    with pytest.raises(Problem, match="TimeLimitExceeded"):
        ServingReservations(h.db.uow).reserve(h.token, row["id"], 1, "over-window")
    assert effects(h) == before


def test_cold_window_crossing_period_rolls_back_all_effects(h, submit, monkeypatch):
    import gpu_platform.adapters.postgres.credit_execution as module

    setup(h)
    assert binding(h, 300000).status_code == 200
    job = prepared(h, submit)
    now = query(h, "SELECT clock_timestamp() AS t")[0]["t"]
    monkeypatch.setattr(
        module, "utc_month", lambda _: (now.replace(day=1), now + timedelta(seconds=800))
    )
    before = effects(h)
    assert not Scheduler(h.db.uow, h.runtime).admit(job)
    assert effects(h) == before
    assert (
        query(h, "SELECT wait_reason FROM control.attempts")[0]["wait_reason"] == "PeriodBoundary"
    )


def test_owner_bootstrap_persists_explicit_window_and_replays_without_mutation(empty_db):
    from gpu_platform.adapters.postgres.operating_bootstrap import apply
    from test_operating_bootstrap import rows, specification

    raw = specification()
    raw["bindings"][1]["start_window_ms"] = 300000
    first = apply(empty_db, raw)
    second = apply(empty_db, raw)
    assert first["created"] and not second["created"]
    bindings = rows(
        empty_db, "SELECT kind,start_window_ms FROM control.credit_rate_bindings ORDER BY kind"
    )
    assert bindings == [
        {"kind": "user-container", "start_window_ms": 30000},
        {"kind": "user-lws", "start_window_ms": 300000},
    ]


def test_old_cached_binding_response_is_not_rewritten_on_replay(h):
    _, body = configure(h)
    # Local pre-067 response fixture: omitted default stays omitted in stored history.
    query(
        h,
        "UPDATE control.admin_commands SET response=response-'start_window_ms' WHERE action LIKE %s",
        ("credit.bind:%",),
    )
    before = query(h, "SELECT * FROM control.admin_commands ORDER BY action")
    result = h.client.put(
        f"/api/v1/credit/rate-bindings/{h.project}/training", json=body, headers=headers(h)
    )
    assert result.status_code == 200 and result.json()["start_window_ms"] == 30000
    assert query(h, "SELECT * FROM control.admin_commands ORDER BY action") == before


def test_restore_projection_rejects_a_nondefault_allowance_instead_of_hiding_it(h):
    import psycopg
    from gpu_platform.entrypoints.restore_database_audit import _table_state
    from psycopg.rows import dict_row

    configure(h)
    with psycopg.connect(h.dsn, row_factory=dict_row) as connection:
        ordinary = _table_state(connection)
        historical = _table_state(connection, legacy_rate_window=True)
        assert (
            ordinary["control.credit_rate_bindings"] != historical["control.credit_rate_bindings"]
        )
    assert binding(h, 300000).status_code == 200
    with psycopg.connect(h.dsn, row_factory=dict_row) as connection:
        with pytest.raises(ValueError, match="launch allowance"):
            _table_state(connection, legacy_rate_window=True)


def test_funded_user_lws_window_reaches_compiler_without_extending_old_grant(h, monkeypatch):
    import test_user_serving as user

    original = user.configure_credit

    def configured(h, **kwargs):
        original(h, **kwargs)
        rate = query(h, "SELECT * FROM control.credit_rate_bindings WHERE kind='user-lws'")[0]
        response = h.client.put(
            f"/api/v1/credit/rate-bindings/{h.project}/user-lws",
            headers=headers(h, str(uuid4()), 1),
            json={
                "version_id": str(rate["version_id"]),
                "tier": rate["tier"],
                "classes": rate["classes"],
                "cleanup_margin_ms": rate["cleanup_margin_ms"],
                "start_window_ms": 300000,
                "reason": "funded user cold start",
            },
        )
        assert response.status_code == 200, response.text

    fixture = user.fixture

    def located(*args, **kwargs):
        spec, policy, runtime = fixture(*args, **kwargs)
        runtime.pop("deadline", None)
        runtime.pop("attempt_id", None)
        runtime["expires_at"] = (kwargs["now"] + timedelta(seconds=600)).isoformat()
        return spec, policy, runtime

    monkeypatch.setattr(user, "configure_credit", configured)
    monkeypatch.setattr(user, "fixture", located)
    row, _, _, result = user.prepare(h)
    assert result["deployment"]["state"] == "ExecutionPending"
    group = query(h, "SELECT * FROM control.serving_groups")[0]
    assert group["deadline"] - group["start_before"] == timedelta(seconds=60)
    assert group["start_before"] - query(h, "SELECT clock_timestamp() AS t")[0]["t"] > timedelta(
        seconds=240
    )
    active = query(h, "SELECT * FROM control.credit_holds WHERE state='Held'")
    assert len(active) == 1 and active[0]["initial_microcredits"] == 780000
    grants = query(h, "SELECT * FROM control.grants ORDER BY created_at")
    assert len(grants) == 2  # Ordinary atomic promotion, not mutation of the first grant.
    assert group["attempt_id"] != grants[0]["attempt_id"]
    assert group["start_before"] == grants[1]["start_before"]
    assert group["deadline"] <= grants[1]["created_at"] + timedelta(seconds=900)


def test_report_producer_uses_its_issued_cold_window(h, submit, ddp):
    from test_progress_reporting import reporting

    setup(h)
    rate = query(h, "SELECT * FROM control.credit_rate_bindings WHERE kind='training'")[0]
    response = h.client.put(
        f"/api/v1/credit/rate-bindings/{h.project}/ddp-smoke",
        headers=headers(h, str(uuid4())),
        json={
            "version_id": str(rate["version_id"]),
            "tier": rate["tier"],
            "classes": rate["classes"],
            "cleanup_margin_ms": rate["cleanup_margin_ms"],
            "start_window_ms": 300000,
            "reason": "funded reporting window",
        },
    )
    assert response.status_code == 200, response.text
    reporting.__wrapped__(h, submit, ddp)
    issued = query(h, "SELECT * FROM control.grants")[0]
    producer = query(h, "SELECT * FROM control.report_producers")[0]
    assert producer["expires_at"] == issued["start_before"] + timedelta(
        milliseconds=issued["remaining_ms"]
    )
    assert producer["expires_at"] > issued["created_at"] + timedelta(seconds=300)
    assert hold(h)["initial_microcredits"] == 780000
