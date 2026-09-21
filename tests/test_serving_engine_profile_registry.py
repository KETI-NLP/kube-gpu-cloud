"""Durable engine generations and fail-closed invocation races on fresh PostgreSQL."""

import copy
import hashlib
import json
from concurrent.futures import ThreadPoolExecutor
from datetime import UTC, datetime, timedelta
from pathlib import Path
from uuid import uuid4

import psycopg
import pytest
import typer
from fastapi.testclient import TestClient
from gpu_platform.adapters.postgres.bootstrap import PROJECT, TENANT
from gpu_platform.application.serving_engine_profiles import ServingEngineProfileService
from gpu_platform.application.user_invocations import UserBackendService, UserInvocationService
from gpu_platform.domain.models import Problem
from gpu_platform.transport.api import create_app
from gpu_platform_cli.serving import register_serving_cli
from gpu_platform_client.client import Client
from test_quota_accounting import query
from test_user_invocations import Engine
from test_user_serving_routes import route_case as route_case
from typer.testing import CliRunner


class FakeHTTPSBackend(Engine):
    def __init__(self, config, prove):
        super().__init__()
        self.config = dict(config)
        self.prove = prove

    def close(self):
        pass


@pytest.fixture
def engine_registry(h, route_case, tmp_path, monkeypatch):
    row, route, _, catalog, routes, worker = route_case
    routes.register(h.operator, row["id"], route, 0, "route")
    routes.start(h.token, row["id"], 3, "start")
    assert worker.once()
    ca = tmp_path / "engine-ca.pem"
    ca.write_bytes(b"durable local trust anchor")
    fingerprint = hashlib.sha256(ca.read_bytes()).hexdigest()
    catalog.uow = h.db.uow
    catalog.engine_trust[fingerprint] = str(ca)
    monkeypatch.setattr("gpu_platform.adapters.user_gateway.UserHTTPSBackend", FakeHTTPSBackend)
    profile_id = str(uuid4())
    now = datetime.now(UTC)
    profile = {
        "contract": "user-serving-engine-profile-v1",
        "profile_id": profile_id,
        "tenant_id": str(TENANT),
        "project_id": str(PROJECT),
        "protocol": "user-serving-json-v1",
        "server": "https://127.0.0.1:18080",
        "path": "/v1/complete",
        "ca_sha256": fingerprint,
        "issued_at": (now - timedelta(seconds=5)).isoformat(),
        "expires_at": (now + timedelta(minutes=30)).isoformat(),
    }
    return row, catalog, profile


def publish(h, case, revision=0, key="publish", profile=None):
    _, catalog, original = case
    value = profile or original
    return ServingEngineProfileService(h.db.uow, catalog).publish(
        h.operator,
        PROJECT,
        value["profile_id"],
        {"profile": value, "reason": "approved reusable engine"},
        revision,
        key,
    )


def test_publish_register_invoke_without_restart_and_pin_generation(h, engine_registry):
    row, catalog, profile = engine_registry
    app = create_app(
        h.service,
        h.db.run,
        "engine-profile-no-restart-secret-32-bytes",
        user_serving_catalog=catalog,
    )
    with TestClient(app) as transport:
        operator = Client("http://testserver", h.operator, transport=transport._transport)
        user = Client("http://testserver", h.token, transport=transport._transport)
        approved = operator.publish_serving_engine_profile(
            PROJECT,
            profile["profile_id"],
            {"profile": profile, "reason": "approved reusable engine"},
            0,
            "publish",
        )
        assert approved["generation"] == 1 and approved["active"]
        backend = operator.register_user_serving_backend(
            row["id"], profile["profile_id"], 0, "backend"
        )
        assert backend["descriptor"]["profile_generation"] == 1
        assert backend["descriptor"]["profile_sha256"] == approved["profile_sha256"]
        group = query(
            h, "SELECT * FROM control.serving_groups WHERE deployment_id=%s", (row["id"],)
        )[0]
        another = copy.deepcopy(group)
        another["id"], another["lws_uid"] = uuid4(), uuid4()
        descriptor, _ = catalog.engine(profile["profile_id"], another)
        assert descriptor["profile_generation"] == 1 and len(catalog.engines) == 2
        result = user.invoke_user_serving(row["id"], {"request": "bounded"}, "request")
        assert result["state"] == "Succeeded"
    assert not query(h, "SELECT * FROM control.ledger")


def test_replace_requires_new_backend_and_update_during_send_withholds(h, engine_registry):
    row, catalog, profile = engine_registry
    publish(h, engine_registry)
    backends = UserBackendService(h.db.uow, catalog)
    backends.register(h.operator, row["id"], profile["profile_id"], 0, "backend")
    before = query(
        h,
        "SELECT deadline FROM control.serving_groups WHERE deployment_id=%s",
        (row["id"],),
    )
    holds = query(h, "SELECT id,valid_until,state FROM control.credit_holds ORDER BY id")
    current = catalog.engines[next(iter(catalog.engines))]
    replacement = {**profile, "path": "/v1/replacement"}
    current.after = lambda: publish(h, engine_registry, 1, "replace", replacement)
    service = UserInvocationService(h.db.uow, catalog)
    with pytest.raises(Problem, match="UserServingBackendChanged"):
        service.complete(h.token, row["id"], {"payload": {}}, "request")
    replay = service.complete(h.token, row["id"], {"payload": {}}, "request")
    assert replay["state"] == "Withheld" and replay["response"] is None
    assert len(current.calls) == 1
    with pytest.raises(Problem, match="UserServingBackendChanged"):
        service.complete(h.token, row["id"], {"payload": {}}, "next")
    rebound = backends.register(h.operator, row["id"], profile["profile_id"], 1, "new-backend")
    assert rebound["descriptor"]["profile_generation"] == 2
    replay = publish(h, engine_registry)
    assert replay["generation"] == 1 and not replay["active"]
    with pytest.raises(Problem, match="IdempotencyConflict"):
        publish(h, engine_registry, 2, "publish", replacement)
    assert (
        query(
            h,
            "SELECT deadline FROM control.serving_groups WHERE deployment_id=%s",
            (row["id"],),
        )
        == before
    )
    assert query(h, "SELECT id,valid_until,state FROM control.credit_holds ORDER BY id") == holds


def test_revoke_expiry_approver_change_and_private_fallback_are_fail_closed(
    h, engine_registry, monkeypatch
):
    row, catalog, profile = engine_registry
    publish(h, engine_registry)
    UserBackendService(h.db.uow, catalog).register(
        h.operator, row["id"], profile["profile_id"], 0, "backend"
    )
    catalog.engine_configs[profile["profile_id"]] = {
        "profile_id": profile["profile_id"],
        "group_id": str(uuid4()),
        "lws_uid": str(uuid4()),
    }
    manager = ServingEngineProfileService(h.db.uow, catalog)
    revoked = manager.revoke(
        h.operator, PROJECT, profile["profile_id"], 1, "revoke", "operator revoke"
    )
    assert revoked["state"] == "Revoked" and not revoked["active"]
    with pytest.raises(Problem, match="UserServingBackendUnavailable"):
        UserInvocationService(h.db.uow, catalog).complete(
            h.token, row["id"], {"payload": {}}, "revoked"
        )
    assert not query(h, "SELECT * FROM control.serving_invocations")

    renewed = publish(h, engine_registry, 2, "renew")
    assert renewed["generation"] == 3
    query(h, "UPDATE control.principals SET revision=revision+1 WHERE policy_admin")
    group = query(h, "SELECT * FROM control.serving_groups WHERE deployment_id=%s", (row["id"],))[0]
    with pytest.raises(Problem, match="UserServingEngineProfileInactive"):
        catalog.engine(profile["profile_id"], group)
    assert len(query(h, "SELECT * FROM control.serving_backends")) == 1


def test_expired_profile_blocks_cached_backend(h, engine_registry, monkeypatch):
    from gpu_platform.adapters.postgres.credit_management import CreditManagement

    row, catalog, profile = engine_registry
    publish(h, engine_registry)
    UserBackendService(h.db.uow, catalog).register(
        h.operator, row["id"], profile["profile_id"], 0, "backend"
    )
    current = CreditManagement.now
    monkeypatch.setattr(CreditManagement, "now", lambda self: current(self) + timedelta(minutes=31))
    group = query(h, "SELECT * FROM control.serving_groups WHERE deployment_id=%s", (row["id"],))[0]
    with pytest.raises(Problem, match="UserServingEngineProfileInactive"):
        catalog.engine(profile["profile_id"], group)
    assert not query(h, "SELECT * FROM control.serving_invocations")


def test_trust_anchor_drift_blocks_cached_backend(h, engine_registry):
    row, catalog, profile = engine_registry
    publish(h, engine_registry)
    UserBackendService(h.db.uow, catalog).register(
        h.operator, row["id"], profile["profile_id"], 0, "backend"
    )
    Path(catalog.engine_trust[profile["ca_sha256"]]).write_bytes(b"changed trust anchor")
    with pytest.raises(Problem, match="UserServingBackendUnavailable"):
        UserInvocationService(h.db.uow, catalog).complete(
            h.token, row["id"], {"payload": {}}, "trust-drift"
        )
    assert not query(h, "SELECT * FROM control.serving_invocations")


def test_audit_failure_rolls_back_profile_generation(h, engine_registry, monkeypatch):
    from gpu_platform.adapters.postgres.repositories import Operations

    def fail(*args, **kwargs):
        raise RuntimeError("audit unavailable")

    monkeypatch.setattr(Operations, "audit", fail)
    with pytest.raises(RuntimeError, match="audit unavailable"):
        publish(h, engine_registry)
    assert not query(h, "SELECT * FROM control.user_serving_engine_profiles")
    assert not query(
        h,
        "SELECT * FROM control.idempotency WHERE action LIKE %s",
        ("user-serving.engine-profile-%",),
    )


@pytest.mark.parametrize("same_key", [True, False])
def test_profile_generation_cas_race(h, engine_registry, same_key):
    def run(number):
        try:
            return h.db.run(
                lambda: publish(
                    h,
                    engine_registry,
                    key="same" if same_key else f"publish-{number}",
                )
            )
        except Problem as error:
            return error.code

    with ThreadPoolExecutor(max_workers=2) as pool:
        values = list(pool.map(run, [1, 2]))
    assert len(query(h, "SELECT * FROM control.user_serving_engine_profiles")) == 1
    if same_key:
        assert values[0] == values[1]
    else:
        assert sum(isinstance(v, dict) for v in values) == 1
        assert "RevisionMismatch" in values


def test_api_cli_history_strict_input_and_immutable_rows(h, engine_registry, tmp_path):
    _, catalog, profile = engine_registry
    app = create_app(
        h.service,
        h.db.run,
        "engine-profile-api-test-secret-32-bytes",
        user_serving_catalog=catalog,
    )
    base = f"/api/v1/projects/{PROJECT}/serving-engine-profiles"
    path = base + "/" + profile["profile_id"]
    headers = {
        "Authorization": "Bearer " + h.operator,
        "If-Match": '"0"',
        "Idempotency-Key": "api-publish",
    }
    body = {"profile": profile, "reason": "API approval"}
    with TestClient(app) as transport:
        assert transport.get(base, headers=h.headers).status_code == 403
        for forbidden in ("token", "password", "ca_file", "url"):
            bad = copy.deepcopy(body)
            bad["profile"][forbidden] = "secret"
            assert transport.put(path, json=bad, headers=headers).status_code == 422
        bad_scope = copy.deepcopy(body)
        bad_scope["profile"]["project_id"] = str(uuid4())
        assert transport.put(path, json=bad_scope, headers=headers).status_code == 409
        bad_url = copy.deepcopy(body)
        bad_url["profile"]["server"] = "https://engine.example:18080"
        assert transport.put(path, json=bad_url, headers=headers).status_code == 422
        assert transport.put(path, json=body, headers=headers).status_code == 200
        spec = tmp_path / "profile.json"
        spec.write_text(json.dumps({"profile": profile, "reason": "API approval"}))
        cli = typer.Typer()
        register_serving_cli(
            cli,
            lambda _: Client("http://testserver", h.operator, transport=transport._transport),
            lambda value: typer.echo(json.dumps(value)),
        )
        result = CliRunner().invoke(
            cli, ["serving", "engine-profile", str(PROJECT), profile["profile_id"]]
        )
        assert result.exit_code == 0, result.output
        assert json.loads(result.output)["generation"] == 1
        assert (
            transport.get(path + "/history", headers=headers).json()["items"][0]["generation"] == 1
        )
    for statement in (
        "UPDATE control.user_serving_engine_profiles SET reason='rewrite'",
        "DELETE FROM control.user_serving_engine_profiles",
    ):
        with pytest.raises(psycopg.errors.RaiseException):
            query(h, statement)
