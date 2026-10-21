"""Pilot composition must not silently opt out of central evidence validation.

Synthetic Kubernetes/OIDC metadata and fresh /tmp PostgreSQL only. Neither a
signed TEST publisher nor an absent LWS establishes actual GPU return.
"""

import hashlib
import json
from datetime import UTC, datetime
from types import SimpleNamespace
from uuid import uuid4

import pytest
from fastapi.testclient import TestClient
from gpu_platform.domain.serving_metering import ZERO, context, resources
from gpu_platform.entrypoints import main as entry
from gpu_platform.entrypoints.deployment_config import load
from gpu_platform_evidence.serving import sign
from test_pilot_deployment import deployment
from test_serving_deployments import PATH, stop
from test_serving_groups import group_row
from test_serving_metering import observer
from test_serving_plans import snapshot
from test_user_serving_routes import route_case as route_case
from test_user_serving_unknown_recovery_audit import protected

CURRENT = "postgres-current-head-v1"
ABSENT = "TEST-omitted-field"


def config(profile="pilot", authority=ABSENT):
    value = {
        "profile": profile,
        "database_url": "TEST-not-a-live-database",
        "cursor_secret": "TEST-composition-key-at-least-32-characters",
    }
    if profile == "pilot":
        value.update(
            auth_mode="oidc-access-token",
            runtime_mode="registered-agents-only",
            api_tls={"TEST": "not-an-actual-TLS-acceptance"},
            oidc={
                "issuer": "https://issuer.invalid",
                "audience": "TEST-api",
                "jwks_url": "https://issuer.invalid/jwks",
            },
        )
    if authority != ABSENT:
        value["serving_authority"] = authority
    return value


@pytest.mark.parametrize("authority", [ABSENT, None, CURRENT])
@pytest.mark.parametrize("enable_access_issuer", [True, False])
def test_pilot_build_always_binds_existing_central_adapters(
    monkeypatch, authority, enable_access_issuer
):
    marker = object()
    database = SimpleNamespace(uow=marker, run=marker, ready=marker)
    captured = {}
    monkeypatch.setattr(entry, "OidcVerifier", lambda _: object())
    monkeypatch.setattr(entry, "Database", lambda *_args, **_kwargs: database)

    def app(*_args, **kwargs):
        captured.update(kwargs)
        return SimpleNamespace(state=SimpleNamespace())

    monkeypatch.setattr(entry, "create_app", app)
    returned, _ = entry.build(config(authority=authority), enable_access_issuer)
    assert returned is database
    usage = captured["serving_usage_candidates"]
    release = captured["serving_release_candidates"]
    assert usage is not None and release is not None
    assert usage.allocations.uow is release.facts.uow is marker
    assert release.usage_candidates is usage
    assert set(release.accepted_profiles) == {
        "launch_fence",
        "independent_deadline",
        "physical_release",
    }


@pytest.mark.parametrize("authority", [ABSENT, None, CURRENT])
def test_explicit_local_fixture_composition_is_not_changed(monkeypatch, authority):
    marker = object()
    captured = {}
    monkeypatch.setattr(
        entry, "Database", lambda *_a, **_kw: SimpleNamespace(uow=marker, run=marker, ready=marker)
    )

    def app(*_args, **kwargs):
        captured.update(kwargs)
        return SimpleNamespace(state=SimpleNamespace())

    monkeypatch.setattr(entry, "create_app", app)
    entry.build(config("local", authority))
    if authority in {ABSENT, None}:
        assert captured["serving_usage_candidates"] is None
        assert captured["serving_release_candidates"] is None
    else:
        assert captured["serving_release_candidates"].facts.uow is marker


@pytest.mark.parametrize("profile", ["pilot", "local"])
@pytest.mark.parametrize("authority", [False, True, 0, "", "unknown-provider", [], {}])
def test_invalid_selection_rejects_before_database_or_issuer_IO(monkeypatch, profile, authority):
    def no_IO(*_args, **_kwargs):
        pytest.fail("Invalid authority selection must reject before external construction")

    monkeypatch.setattr(entry, "Database", no_IO)
    monkeypatch.setattr(entry, "OidcVerifier", no_IO)
    with pytest.raises(ValueError, match="unsupported serving authority provider"):
        entry.build(config(profile, authority))


@pytest.mark.parametrize(
    "process",
    ["api", "worker", "user-serving-worker", "serving-scope-worker", "check", "migrate", "openapi"],
)
@pytest.mark.parametrize("authority", [ABSENT, None, CURRENT])
def test_private_pilot_loader_resolves_same_provider_for_every_process(
    tmp_path, process, authority
):
    path, values = deployment(tmp_path)
    if authority == ABSENT:
        values.pop("serving_authority", None)
    else:
        values["serving_authority"] = authority
    path.write_text(json.dumps(values))
    assert load(path, process)["serving_authority"] == CURRENT


@pytest.mark.parametrize("authority", [ABSENT, None])
def test_pilot_missing_setting_cannot_promote_late_signed_publisher_to_usage(
    h, route_case, monkeypatch, authority
):
    row, route, _api, catalog, manager, worker = route_case
    manager.register(h.operator, row["id"], route, 0, "original-route")
    manager.start(h.token, row["id"], 3, "original-start")
    assert worker.once()
    group = group_row(h, row)
    pods = [str(uuid4()), str(uuid4())]
    worker.runtime.health = lambda g: {
        "lws_uid": str(g["lws_uid"]),
        "state": "GroupReady",
        "pod_uids": pods,
        "endpoint_ready": False,
    }
    worker.reconcile()
    assert stop(h, row, revision=4).status_code == 200
    assert worker.once()
    assert group_row(h, row)["state"] == "ApiAbsent"
    # A newly registered signed publisher cannot repair missing original NRI,
    # allocation or physical facts. Real API registration, no invented raw.
    publisher, key, credential = observer(h, row, "usage")
    with h.db.uow() as u:
        group = u.serving_groups.get(group["tenant_id"], row["id"])
        earliest = u.serving_metering.grant_start(group["attempt_id"])
        quantities = resources(
            group,
            u.serving.get(
                u.identity.authenticate(hashlib.sha256(h.token.encode()).hexdigest()),
                row["id"],
            ),
        )
    observed = datetime.now(UTC).isoformat()
    body = {
        "schema_version": 1,
        "kind": "serving-usage",
        "group_id": str(group["id"]),
        "source_id": publisher["id"],
        "source_revision": publisher["revision"],
        "sequence": 1,
        "previous_hash": ZERO,
        "context_hash": context(group),
        "observed_at": observed,
        "ranks": [
            {
                "rank": rank,
                "node_uid": group["binding"]["ranks"][rank]["node_uid"],
                "pod_uid": pod,
                "container_id": "containerd://" + str(rank) * 64,
                **quantities,
                "started_at": earliest.astimezone(UTC).isoformat(),
                "ended_at": observed,
            }
            for rank, pod in enumerate(pods)
        ],
    }
    before = protected(h)
    monkeypatch.setattr(entry, "OidcVerifier", lambda _: object())
    monkeypatch.setattr(entry, "Database", lambda *_a, **_kw: h.db)
    monkeypatch.setattr(entry.UserServingCatalog, "load", lambda *_a, **_kw: catalog)
    values = config(authority=authority) | {"user_serving_catalog": "TEST-in-memory-catalog"}
    _database, app = entry.build(values)
    with TestClient(app) as client:
        for nonce in ("same-upload", "same-upload", "distinct-upload"):
            response = client.post(
                f"{PATH}/{row['id']}/usage-reports",
                json={
                    "body": body,
                    "signature": sign(key, "usage", body),
                    "reason": "TEST not raw authority",
                },
                headers={
                    "Authorization": "Bearer " + credential,
                    "If-Match": '"0"',
                    "Idempotency-Key": nonce,
                },
            )
            assert response.status_code == 409, response.text
            assert response.json()["error"]["code"] == "ServingUsageCandidateIneligible"
            assert protected(h) == before
    assert snapshot(h) == before["tables"]
