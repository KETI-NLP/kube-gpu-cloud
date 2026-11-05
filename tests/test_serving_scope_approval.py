"""Explicit scope reapproval on fresh /tmp PostgreSQL; Kubernetes is TEST only."""

from concurrent.futures import ThreadPoolExecutor
from datetime import UTC, datetime, timedelta

import psycopg
import pytest
from gpu_platform.adapters.postgres.bootstrap import OTHER_PROJECT, PROJECT
from gpu_platform.adapters.postgres.database import PgUnitOfWork
from gpu_platform.adapters.postgres.repositories import Operations
from gpu_platform.application.serving_scopes import ServingScopeService, ServingScopeWorker
from gpu_platform.domain.models import Problem
from gpu_platform_cli.serving import register_serving_cli
from gpu_platform_client.client import Client
from test_quota_accounting import query
from test_serving_scope_provisioning import FakeKubernetes, apply, drain, plan
from typer.testing import CliRunner


@pytest.fixture
def ready(h):
    scope_id, view = plan(h)
    runtime = FakeKubernetes(view["cluster_uid"])
    apply(h, scope_id, view["revision"])
    drain(ServingScopeWorker(h.db.uow, runtime))
    manager = ServingScopeService(h.db.uow)
    view = manager.get(h.operator, PROJECT, scope_id)
    assert view["state"] == "Ready"
    return scope_id, view, runtime, manager


def body():
    return dict(
        expires_at=(datetime.now(UTC) + timedelta(hours=4)).isoformat(),
        reason="renew same reviewed resources",
    )


def renew(h, ready, values=None, key="renew", revision=None, token=None):
    scope_id, view, _, manager = ready
    return manager.renew(
        token or h.operator,
        PROJECT,
        scope_id,
        values or body(),
        view["revision"] if revision is None else revision,
        key,
    )


def snapshot(h):
    names = (
        "user_serving_scopes",
        "user_serving_scope_objects",
        "user_serving_scope_commands",
        "user_serving_scope_events",
        "audit",
        "idempotency",
        "quota_buckets",
        "reservations",
        "credit_holds",
        "credit_postings",
        "ledger",
        "attempts",
        "serving_groups",
        "grants",
    )
    return {name: query(h, "SELECT * FROM control." + name + " ORDER BY 1") for name in names}


def test_renew_retains_original_plan_objects_finance_and_returns_current_read_views(h, ready):
    scope_id, view, runtime, manager = ready
    before = snapshot(h)
    calls = list(runtime.calls)
    result = renew(h, ready)
    after = snapshot(h)
    assert result["revision"] == view["revision"] + 1 and result["state"] == "Ready"
    assert result["plan_sha256"] == view["plan_sha256"] and result["objects"] == view["objects"]
    assert datetime.fromisoformat(result["expires_at"]) > datetime.fromisoformat(view["expires_at"])
    assert runtime.calls == calls  # No new Kubernetes or GPU effect.
    for name in set(before) - {
        "user_serving_scopes",
        "user_serving_scope_events",
        "audit",
        "idempotency",
    }:
        assert after[name] == before[name]
    old, new = before["user_serving_scopes"][0], after["user_serving_scopes"][0]
    assert {k for k in old if old[k] != new[k]} == {"revision", "updated_at"}
    assert new["expires_at"] == old["expires_at"]  # SQL056 immutable plan approval stays untouched.
    assert after["user_serving_scope_events"][:-1] == before["user_serving_scope_events"]
    event = after["user_serving_scope_events"][-1]
    assert (
        event["kind"] == "ApprovalRenewed"
        and event["body"]["previous_expires_at"] == old["expires_at"].isoformat()
    )
    assert manager.get(h.operator, PROJECT, scope_id) == result
    assert manager.listing(h.operator, PROJECT)["items"] == [result]
    with h.db.uow() as u:
        row = u.serving_scopes.any(scope_id)
        assert u.serving_scopes.current_approver(row)
        assert row["expires_at"].isoformat() == result["expires_at"]


def test_expired_original_ready_approval_can_be_explicitly_renewed_without_original_rewrite(
    h, ready, monkeypatch
):
    from gpu_platform.adapters.postgres.credit_management import CreditManagement

    original_now = CreditManagement.now
    monkeypatch.setattr(
        CreditManagement, "now", lambda self: original_now(self) + timedelta(hours=2)
    )
    simulated_now = datetime.now(UTC) + timedelta(hours=2)
    assert datetime.fromisoformat(ready[1]["expires_at"]) < simulated_now
    result = renew(h, ready)
    assert datetime.fromisoformat(result["expires_at"]) > simulated_now
    assert (
        query(
            h, "SELECT plan,expires_at FROM control.user_serving_scopes WHERE id=%s", (ready[0],)
        )[0]["expires_at"].isoformat()
        == ready[1]["expires_at"]
    )


def test_replay_is_historical_not_another_approval_and_rechecks_current_authority(h, ready):
    values = body()
    first = renew(h, ready, values)
    later = renew(h, ready, body(), key="later", revision=first["revision"])
    before = snapshot(h)
    assert renew(h, ready, values) == first
    assert snapshot(h) == before and later["revision"] == first["revision"] + 1
    query(
        h, "UPDATE control.principals SET policy_admin=false,revision=revision+1 WHERE policy_admin"
    )
    with pytest.raises(Problem, match="Forbidden"):
        renew(h, ready, values)


@pytest.mark.parametrize(
    "fault",
    ["revision", "ordinary", "other-project", "state", "command", "unknown-object", "missing-uid"],
)
def test_changed_scope_authority_CAS_or_uncertainty_refuses_without_writes(h, ready, fault):
    scope_id, view, _, manager = ready
    token, project, rev = h.operator, PROJECT, view["revision"]
    expected = "ServingScopeNotRenewable"
    if fault == "revision":
        rev -= 1
        expected = "RevisionMismatch"
    elif fault == "ordinary":
        token = h.token
        expected = "Forbidden"
    elif fault == "other-project":
        project = OTHER_PROJECT
        expected = "NotFound"
    elif fault == "state":
        query(h, "UPDATE control.user_serving_scopes SET state='Unknown' WHERE id=%s", (scope_id,))
    elif fault == "command":
        manager.action(
            h.operator, PROJECT, scope_id, rev, "reconcile", "Reconcile", "TEST ongoing command"
        )
        rev = manager.get(h.operator, PROJECT, scope_id)["revision"]
    else:
        # A new unconfirmed planned row or unknown original never earns approval.
        if fault == "unknown-object":
            query(
                h,
                "UPDATE control.user_serving_scope_objects SET state='Unknown' WHERE scope_id=%s AND logical_key='namespace'",
                (scope_id,),
            )
        else:
            scope_id, view = plan(h, key="unconfirmed")
            query(
                h, "UPDATE control.user_serving_scopes SET state='Ready' WHERE id=%s", (scope_id,)
            )
            rev = view["revision"]
    before = snapshot(h)
    with pytest.raises(Problem, match=expected):
        manager.renew(token, project, scope_id, body(), rev, "rejected")
    assert snapshot(h) == before


@pytest.mark.parametrize("seconds", [-1, 59, 1800, 86401])
def test_ttl_bounds_and_no_shortening(h, ready, seconds):
    before = snapshot(h)
    with pytest.raises(Problem, match="ServingScopeExpiryInvalid"):
        renew(
            h,
            ready,
            dict(
                expires_at=(datetime.now(UTC) + timedelta(seconds=seconds)).isoformat(),
                reason="TEST expiry",
            ),
        )
    assert snapshot(h) == before


def test_audit_failure_rolls_back_CAS_approval_event_and_idempotency(h, ready, monkeypatch):
    old = snapshot(h)
    original = Operations.audit

    def fail(self, actor, project, action, target, detail):
        if action == "user-serving.scope-renew":
            raise RuntimeError("TEST audit unavailable")
        return original(self, actor, project, action, target, detail)

    monkeypatch.setattr(Operations, "audit", fail)
    with pytest.raises(RuntimeError, match="TEST audit"):
        renew(h, ready)
    assert snapshot(h) == old


def test_commit_response_loss_restarts_same_key_without_duplicate_event(h, ready, monkeypatch):
    values = body()
    commit = PgUnitOfWork.commit

    def lost(self):
        commit(self)
        raise TimeoutError("TEST committed response lost")

    with monkeypatch.context() as patch:
        patch.setattr(PgUnitOfWork, "commit", lost)
        with pytest.raises(TimeoutError):
            renew(h, ready, values)
    before = snapshot(h)
    restarted = ServingScopeService(h.db.uow)
    response = restarted.renew(h.operator, PROJECT, ready[0], values, ready[1]["revision"], "renew")
    assert response["revision"] == ready[1]["revision"] + 1 and snapshot(h) == before


@pytest.mark.parametrize("same_key", [True, False])
def test_eight_concurrent_renewals_commit_exactly_one_current_revision(h, ready, same_key):
    values = body()

    def run(index):
        try:
            return renew(h, ready, values, key="same" if same_key else str(index))
        except Problem as error:
            return error.code

    with ThreadPoolExecutor(max_workers=8) as pool:
        results = list(pool.map(run, range(8)))
    successful = [r for r in results if isinstance(r, dict)]
    assert len(successful) == (8 if same_key else 1)
    assert all(r == successful[0] for r in successful)
    assert all(isinstance(r, dict) or r == "RevisionMismatch" for r in results)
    assert (
        len(
            query(h, "SELECT * FROM control.user_serving_scope_events WHERE kind='ApprovalRenewed'")
        )
        == 1
    )


def test_renewed_lease_prevents_automatic_expiry_but_does_not_change_group_or_grants(h, ready):
    result = renew(h, ready)
    before = snapshot(h)
    assert not ServingScopeWorker(h.db.uow, ready[2]).once(scope_id=ready[0])
    assert snapshot(h) == before
    assert ServingScopeService(h.db.uow).get(h.operator, PROJECT, ready[0]) == result


def test_original_expired_SQL_TTL_is_overridden_only_by_explicit_immutable_approval(h):
    from uuid import uuid4

    from test_serving_scope_provisioning import expired_scope

    scope_id, _ = expired_scope(h)
    # TEST setup: exact confirmed object identities. No real cluster evidence.
    for obj in query(
        h,
        "SELECT logical_key FROM control.user_serving_scope_objects WHERE scope_id=%s",
        (scope_id,),
    ):
        query(
            h,
            "UPDATE control.user_serving_scope_objects SET state='Ready',observed_uid=%s WHERE scope_id=%s AND logical_key=%s",
            (uuid4(), scope_id, obj["logical_key"]),
        )
    query(h, "UPDATE control.user_serving_scopes SET state='Ready' WHERE id=%s", (scope_id,))
    manager = ServingScopeService(h.db.uow)
    before = manager.get(h.operator, PROJECT, scope_id)
    assert datetime.fromisoformat(before["expires_at"]) < datetime.now(UTC)
    manager.renew(h.operator, PROJECT, scope_id, body(), before["revision"], "explicit")
    snapshot_before = snapshot(h)
    assert not ServingScopeWorker(h.db.uow, FakeKubernetes(before["cluster_uid"])).once(
        scope_id=scope_id
    )
    assert snapshot(h) == snapshot_before


def test_renewal_and_automatic_expiry_serialize_without_deleting_a_renewed_scope(h):
    from threading import Barrier
    from uuid import uuid4

    from test_serving_scope_provisioning import expired_scope

    scope_id, _ = expired_scope(h)
    for obj in query(
        h,
        "SELECT logical_key FROM control.user_serving_scope_objects WHERE scope_id=%s",
        (scope_id,),
    ):
        query(
            h,
            "UPDATE control.user_serving_scope_objects SET state='Ready',observed_uid=%s WHERE scope_id=%s AND logical_key=%s",
            (uuid4(), scope_id, obj["logical_key"]),
        )
    query(h, "UPDATE control.user_serving_scopes SET state='Ready' WHERE id=%s", (scope_id,))
    manager = ServingScopeService(h.db.uow)
    before = manager.get(h.operator, PROJECT, scope_id)
    gate = Barrier(2)

    def expiry():
        with h.db.uow() as u:
            gate.wait(timeout=10)
            command = u.serving_scopes.expire_one(scope_id)
            u.commit()
            return command is not None

    def approval():
        gate.wait(timeout=10)
        try:
            return manager.renew(h.operator, PROJECT, scope_id, body(), before["revision"], "race")
        except Problem as error:
            return error.code

    with ThreadPoolExecutor(max_workers=2) as pool:
        cleanup = pool.submit(expiry)
        renewed = pool.submit(approval)
        cleanup, renewed = cleanup.result(timeout=20), renewed.result(timeout=20)
    current = manager.get(h.operator, PROJECT, scope_id)
    if isinstance(renewed, dict):
        assert not cleanup and current["state"] == "Ready"
        assert datetime.fromisoformat(current["expires_at"]) > datetime.now(UTC)
    else:
        assert cleanup and current["state"] == "Deleting"
        assert renewed in {"RevisionMismatch", "ServingScopeNotRenewable"}
    assert current["objects"] == before["objects"]
    assert not query(h, "SELECT * FROM control.ledger")


def test_same_key_changed_approval_body_is_not_an_implicit_new_lease(h, ready):
    values = body()
    renew(h, ready, values)
    before = snapshot(h)
    values["reason"] = "different approval intent"
    with pytest.raises(Problem, match="IdempotencyConflict"):
        renew(h, ready, values)
    assert snapshot(h) == before


def test_approval_event_cannot_be_changed_and_original_expiry_cannot_be_rewritten(h, ready):
    renew(h, ready)
    with pytest.raises(psycopg.Error):
        query(
            h, "UPDATE control.user_serving_scope_events SET body='{}' WHERE kind='ApprovalRenewed'"
        )
    with pytest.raises(psycopg.Error):
        query(
            h,
            "UPDATE control.user_serving_scopes SET expires_at=expires_at+interval '1 day' WHERE id=%s",
            (ready[0],),
        )


def test_old_owner_descriptor_is_not_current_authority_after_reapproval(h, ready):
    from gpu_platform.application.serving_scope_operator import ServingScopeOneShotOperator

    scope_id, _, runtime, _ = ready
    command = query(
        h, "SELECT id FROM control.user_serving_scope_commands WHERE scope_id=%s", (scope_id,)
    )[0]["id"]
    owner = ServingScopeOneShotOperator(h.db.uow, runtime)
    _, _, before = owner._snapshot(scope_id, command, for_completed_access=True)
    renew(h, ready)
    _, _, after = owner._snapshot(scope_id, command, for_completed_access=True)
    assert before["plan_sha256"] == after["plan_sha256"]
    assert (
        before["objects"] == after["objects"]
        and before["ownership_token"] == after["ownership_token"]
    )
    with pytest.raises(Problem, match="ServingScopeOperatorPlanChanged"):
        owner._require_descriptor(after, before)
    owner._require_descriptor(after, after)


def test_renewed_current_view_rerenders_original_plan_in_existing_gateway_owner(h, ready):
    from gpu_platform.application.serving_scope_operator import ServingScopeOneShotOperator

    from scripts.pilot_gateway_scope_handoff import scope_integrity

    scope_id, view, runtime, manager = ready
    command = query(
        h, "SELECT id FROM control.user_serving_scope_commands WHERE scope_id=%s", (scope_id,)
    )[0]["id"]
    renew(h, ready)
    current = manager.get(h.operator, PROJECT, scope_id)
    _, _, core = ServingScopeOneShotOperator(h.db.uow, runtime)._snapshot(
        scope_id, command, for_completed_access=True
    )
    plan_body, objects, _ = scope_integrity(current, core, "Ready")
    assert (
        plan_body["ttl"]["expires_at"]
        == query(h, "SELECT plan FROM control.user_serving_scopes WHERE id=%s", (scope_id,))[0][
            "plan"
        ]["ttl"]["expires_at"]
    )
    assert len(objects) == len(view["objects"]) and current["expires_at"] == core["expires_at"]


def test_original_plan_expiry_keeps_timezone_bytes_in_unrenewed_owner_view(h, ready):
    from gpu_platform.application.serving_scope_operator import ServingScopeOneShotOperator

    from scripts.pilot_gateway_scope_handoff import scope_integrity

    scope_id, view, runtime, _ = ready
    command = query(
        h, "SELECT id FROM control.user_serving_scope_commands WHERE scope_id=%s", (scope_id,)
    )[0]["id"]
    _, _, core = ServingScopeOneShotOperator(h.db.uow, runtime)._snapshot(
        scope_id, command, for_completed_access=True
    )
    original, _, _ = scope_integrity(view, core, "Ready")
    assert original["ttl"]["expires_at"] == view["plan_expires_at"]


def test_forged_original_plan_expiry_cannot_hide_scope_or_current_approval_change(h, ready):
    from gpu_platform.application.serving_scope_operator import ServingScopeOneShotOperator

    from scripts.pilot_gateway_scope_handoff import scope_integrity

    scope_id, _, runtime, manager = ready
    command = query(
        h, "SELECT id FROM control.user_serving_scope_commands WHERE scope_id=%s", (scope_id,)
    )[0]["id"]
    renew(h, ready)
    current = manager.get(h.operator, PROJECT, scope_id)
    _, _, core = ServingScopeOneShotOperator(h.db.uow, runtime)._snapshot(
        scope_id, command, for_completed_access=True
    )
    current["plan_expires_at"] = current["expires_at"]
    with pytest.raises(ValueError, match="ServingScopePlanIntegrityChanged"):
        scope_integrity(current, core, "Ready")


def test_current_renewal_approver_revision_is_rechecked(h, ready):
    renew(h, ready)
    with h.db.uow() as u:
        row = u.serving_scopes.any(ready[0])
        assert u.serving_scopes.current_approver(row)
    query(h, "UPDATE control.principals SET revision=revision+1 WHERE policy_admin")
    with h.db.uow() as u:
        row = u.serving_scopes.any(ready[0])
        assert not u.serving_scopes.current_approver(row)


@pytest.mark.parametrize("fault", ["scope", "plan", "revision", "naive-expiry", "approver"])
def test_malformed_approval_event_fails_closed_in_current_views(h, ready, fault):
    from psycopg.types.json import Jsonb

    renew(h, ready)
    event = query(
        h, "SELECT body FROM control.user_serving_scope_events WHERE kind='ApprovalRenewed'"
    )[0]["body"]
    if fault == "scope":
        event["scope_id"] = str(PROJECT)
    elif fault == "plan":
        event["plan_sha256"] = "f" * 64
    elif fault == "revision":
        event["revision"] += 1
    elif fault == "naive-expiry":
        event["expires_at"] = "2030-01-01T00:00:00"
    else:
        event["approved_by"] = "not-a-UUID"
    query(
        h,
        "INSERT INTO control.user_serving_scope_events(scope_id,kind,body) VALUES(%s,'ApprovalRenewed',%s)",
        (ready[0], Jsonb(event)),
    )
    with pytest.raises(Problem, match="ServingScopeApprovalInvalid"):
        ready[3].get(h.operator, PROJECT, ready[0])


@pytest.mark.parametrize(
    "fault",
    ["missing-CAS", "missing-key", "unknown-field", "blank-reason", "missing-expiry", "no-auth"],
)
def test_HTTP_contract_refuses_incomplete_or_widening_approval(h, ready, fault):
    headers = dict(
        Authorization="Bearer " + h.operator,
        **{"If-Match": '"' + str(ready[1]["revision"]) + '"', "Idempotency-Key": "http"},
    )
    values = body()
    expected = 422
    if fault == "missing-CAS":
        headers.pop("If-Match")
        expected = 428
    elif fault == "missing-key":
        headers.pop("Idempotency-Key")
        expected = 400
    elif fault == "unknown-field":
        values["resources"] = {"gpu": 64}
    elif fault == "blank-reason":
        values["reason"] = "   "
    elif fault == "missing-expiry":
        values.pop("expires_at")
    else:
        headers.pop("Authorization")
        expected = 401
    before = snapshot(h)
    response = h.client.post(
        f"/api/v1/projects/{PROJECT}/serving-scopes/{ready[0]}:renew", json=values, headers=headers
    )
    assert response.status_code == expected, response.text
    assert snapshot(h) == before


def test_official_client_and_CLI_use_same_validated_HTTP_contract(h, ready, tmp_path):
    from contextlib import contextmanager

    import typer

    class HTTP:
        def request(self, method, url, **kwargs):
            kwargs.setdefault("headers", {})["Authorization"] = "Bearer " + h.operator
            return h.client.request(method, url, **kwargs)

    client = Client("http://testserver", h.operator)
    client.http = HTTP()

    @contextmanager
    def connection(ctx):
        yield client

    app, output = typer.Typer(), []
    register_serving_cli(app, connection, output.append)
    import json

    path = tmp_path / "approval.json"
    path.write_text(json.dumps(body()))
    result = CliRunner().invoke(
        app,
        [
            "serving",
            "scope-renew",
            str(PROJECT),
            str(ready[0]),
            str(path),
            "--revision",
            str(ready[1]["revision"]),
            "--key",
            "cli",
        ],
    )
    assert result.exit_code == 0, result.output
    assert output[0]["revision"] == ready[1]["revision"] + 1
