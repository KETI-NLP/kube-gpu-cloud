"""Authenticated generic JSON calls on real DB, with an explicitly synthetic engine graph."""

import copy
from datetime import UTC, datetime
from uuid import uuid4

import pytest
from fastapi.testclient import TestClient
from gpu_platform.adapters.postgres.bootstrap import ALICE
from gpu_platform.application.user_invocations import (
    UserBackendService,
    UserInvocationService,
    current_open_allocations,
)
from gpu_platform.domain.models import Problem
from gpu_platform.transport.api import create_app
from test_oidc_identity import oidc as oidc
from test_oidc_identity import signing_keys as signing_keys
from test_quota_accounting import query
from test_serving_deployments import stop
from test_serving_metering import observer
from test_user_serving_routes import route_case as route_case


class Engine:
    def __init__(self):
        self.pods = [str(uuid4()), str(uuid4())]
        self.calls = []
        self.after = lambda: None
        self.fail = False
        self.output = {"arbitrary_model_result": [1, 2, 3]}

    def witness(self, g):
        return {
            "contract": "user-serving-json-witness-v1",
            "group_id": str(g["id"]),
            "lws_uid": str(g["lws_uid"]),
            "pod_uids": list(self.pods),
            "leader_uid": self.pods[0],
            "leader_ip": "127.0.0.1",
            "observed_at": datetime.now(UTC).isoformat(),
        }

    def complete(self, g, request_id, payload, deadline, expected):
        self.calls.append(copy.deepcopy(payload))
        self.after()
        if self.fail:
            raise OSError("must-not-leak-user-payload")
        return self.output


@pytest.fixture
def user_gateway(h, route_case):
    row, route, api, catalog, manager, worker = route_case
    manager.register(h.operator, row["id"], route, 0, "route")
    manager.start(h.token, row["id"], 3, "start")
    assert worker.once()
    engine = Engine()
    profile = str(uuid4())

    def resolve(profile_id, g):
        if profile_id != profile:
            raise ValueError("wrong profile")
        return {
            "contract": "user-serving-json-backend-v1",
            "profile_id": profile,
            "group_id": str(g["id"]),
            "lws_uid": str(g["lws_uid"]),
            "cluster_uid": g["binding"]["cluster_uid"],
            "namespace_uid": g["binding"]["namespace_uid"],
            "configuration_sha256": "a" * 64,
            "audience": "gpu-platform:serving-invocation:v1",
        }, engine

    catalog.engine = resolve
    UserBackendService(h.db.uow, catalog).register(h.operator, row["id"], profile, 0, "register")
    service = UserInvocationService(h.db.uow, catalog)
    return row, engine, catalog, service, manager


@pytest.fixture
def nvidia_runtime(monkeypatch):
    import test_user_serving

    original = test_user_serving.fixture

    def with_runtime(**kwargs):
        spec, policy, binding = original(**kwargs)
        binding["runtime_class"] = {
            "contract": "user-serving-runtime-class-v1",
            "handler": "nvidia",
            "object": {"name": "nvidia", "uid": str(uuid4())},
        }
        return spec, policy, binding

    monkeypatch.setattr(test_user_serving, "fixture", with_runtime)


@pytest.fixture
def nvidia_sources(h, nvidia_runtime, route_case):
    for kind in ("usage", "release"):
        observer(h, route_case[0], kind)


def test_nvidia_start_requires_active_meter_sources(h, nvidia_runtime, route_case):
    row, route, api, catalog, manager, worker = route_case
    manager.register(h.operator, row["id"], route, 0, "register")
    app = create_app(
        h.service, h.db.run, "user-serving-route-test-secret-32-long", user_serving_catalog=catalog
    )
    with TestClient(app) as client:

        def start():
            return client.post(
                "/api/v1/user-serving-deployments/" + row["id"] + ":start",
                headers={**h.headers, "If-Match": '"3"', "Idempotency-Key": "start"},
            )

        for registered in (False, True):
            if registered:
                observer(h, row, "usage")
            denied = start()
            assert denied.status_code == 409
            assert denied.json()["error"]["code"] == "UserServingMeteringNotReady"
            assert not worker.once()
        source, _, _ = observer(h, row, "release")
        query(h, "UPDATE control.principals SET disabled=true WHERE id=%s", (source["owner_id"],))
        denied = start()
        assert denied.status_code == 409 and "ServingSourceRevoked" in denied.text
        assert not worker.once()
        assert all(call[0] == "GET" for call in api.calls)
        query(h, "UPDATE control.principals SET disabled=false WHERE id=%s", (source["owner_id"],))
        assert start().json()["start_requested"]
        assert start().json()["start_requested"]
        assert worker.once() and not worker.once()
        assert len([call for call in api.calls if call[0] == "POST"]) == 1


def test_nvidia_invoke_requires_metering_before_sending(h, nvidia_sources, user_gateway):
    row, engine, _, service, _ = user_gateway
    for _ in range(2):
        with pytest.raises(Problem, match="UserServingMeteringNotReady") as caught:
            service.complete(h.token, row["id"], {"payload": {}}, "same-key")
        assert caught.value.details == {"reason": "RankObservationsMissing"}
    assert not engine.calls
    assert not query(h, "SELECT id FROM control.serving_invocations")


@pytest.mark.parametrize(
    "change",
    [
        "none",
        "later-open",
        "close",
        "session",
        "replacement",
        "revoked",
        "duplicate",
        "fork",
        "earlier",
    ],
)
def test_latest_signed_heads_must_still_cover_the_meter_report(change):
    ranks, provenance, heads = [], [], []
    for i in (0, 1):
        raw = dict(
            session_id=f"s{i}",
            source_id=f"source{i}",
            registration_digest="k",
            sequence=2,
            head_hash="h",
        )
        identity = dict(allocation_id=f"a{i}", generation=1)
        row = dict(
            rank=i,
            node_uid=f"n{i}",
            pod_uid=f"p{i}",
            container_id=f"c{i}",
            started_at="start",
            ended_at=None,
            gpu=1,
            cpu=20,
            memory=50,
        )
        ranks.append(dict(row, container_id="containerd://" + row["container_id"]))
        provenance.append(dict(kind="allocation", rank=i, **identity, **raw))
        heads.append((dict(row, raw=raw, **identity), "sample"))
    candidate = dict(body_hash="digest", snapshot=dict(provenance=provenance))
    report = dict(body_hash="digest", body=dict(ranks=ranks))
    row = heads[1][0]
    if change == "later-open":
        row["raw"].update(sequence=3, head_hash="later")
    elif change == "close":
        row["ended_at"] = "end"
    elif change == "session":
        row["raw"]["session_id"] = "other"
    elif change == "replacement":
        row["generation"] += 1
    elif change == "revoked":
        heads.pop()
    elif change == "duplicate":
        heads[1] = heads[0]
    elif change == "fork":
        row["raw"]["head_hash"] = "changed"
    elif change == "earlier":
        row["raw"]["sequence"] = 1
    assert current_open_allocations(report, candidate, heads) is (change in {"none", "later-open"})


def test_generic_user_payload_replay_and_caller_private_history(h, user_gateway):
    row, engine, _, service, _ = user_gateway
    backend = query(h, "SELECT descriptor FROM control.serving_backends")[0]["descriptor"]
    assert "profile_generation" not in backend and "profile_sha256" not in backend
    payload = {
        "model": "user-chosen/model",
        "messages": [{"role": "user", "content": "private input"}],
    }
    result = service.complete(h.token, row["id"], {"payload": payload}, "request")
    assert result["state"] == "Succeeded" and result["response"] == engine.output
    assert service.complete(h.token, row["id"], {"payload": payload}, "request") == result
    assert len(engine.calls) == 1
    with pytest.raises(Problem, match="IdempotencyConflict"):
        service.complete(h.token, row["id"], {"payload": {}}, "request")
    with pytest.raises(Problem):
        service.get(h.bob, row["id"], result["id"])
    assert b"private input" not in str(query(h, "SELECT detail FROM control.audit")).encode()
    assert not query(h, "SELECT * FROM control.ledger")


@pytest.mark.parametrize(
    "fault", ["transport", "malformed", "uid", "stop", "owner", "route", "backend"]
)
def test_unknown_or_withheld_never_resends_or_unblocks(h, user_gateway, fault, caplog):
    row, engine, _, service, manager = user_gateway
    if fault == "transport":
        engine.fail = True
    elif fault == "malformed":
        engine.output = {"bad": float("nan")}
    elif fault == "uid":
        engine.after = lambda: engine.pods.__setitem__(0, str(uuid4()))
    elif fault == "stop":
        engine.after = lambda: stop(
            h,
            row,
            revision=query(h, "SELECT revision FROM control.serving_deployments")[0]["revision"],
        )
    elif fault == "owner":
        engine.after = lambda: query(
            h, "UPDATE control.memberships SET active=false WHERE principal_id=%s", (ALICE,)
        )
    elif fault == "route":
        engine.after = lambda: manager.revoke(h.operator, row["id"], 1, "revoke")
    else:
        engine.after = lambda: query(
            h, "UPDATE control.serving_backends SET revoked_at=clock_timestamp()"
        )
    if fault in ("transport", "malformed"):
        result = service.complete(h.token, row["id"], {"payload": {}}, "request")
        assert result["state"] == "Unknown"
        phase = "backend_call" if fault == "transport" else "response_validation"
        assert phase in caplog.text and str(result["id"]) in caplog.text
        assert service.complete(h.token, row["id"], {"payload": {}}, "request") == result
        with pytest.raises(Problem, match="ServingInvocationUnresolved"):
            service.complete(h.token, row["id"], {"payload": {}}, "new-key")
    else:
        with pytest.raises(Problem):
            service.complete(h.token, row["id"], {"payload": {}}, "request")
        assert query(h, "SELECT state FROM control.serving_invocations")[0]["state"] == "Withheld"
    assert len(engine.calls) == 1
    assert query(h, "SELECT count(*) AS n FROM control.serving_invocation_slots")[0]["n"] == 1
    assert query(h, "SELECT response FROM control.serving_invocations")[0]["response"] is None


def test_unready_peer_does_not_consume_invocation_key(h, user_gateway, monkeypatch):
    row, engine, _, service, _ = user_gateway

    def unready(group):
        raise ValueError("engine not ready")

    monkeypatch.setattr(engine, "invocation_witness", unready, raising=False)
    with pytest.raises(Problem, match="UserServingWitnessUnavailable"):
        service.complete(h.token, row["id"], {"payload": {}}, "same-request")
    assert engine.calls == []
    assert not query(h, "SELECT id FROM control.serving_invocations")
    monkeypatch.setattr(engine, "invocation_witness", engine.witness)
    assert (
        service.complete(h.token, row["id"], {"payload": {}}, "same-request")["state"]
        == "Succeeded"
    )
    assert len(engine.calls) == 1


def test_user_http_and_legacy_protocols_are_separate(h, user_gateway):
    row, engine, catalog, _, _ = user_gateway
    with TestClient(
        create_app(
            h.service,
            h.db.run,
            "user-gateway-api-test-secret-at-least-32",
            user_serving_catalog=catalog,
        )
    ) as client:
        path = "/api/v1/user-serving-deployments/" + row["id"]
        response = client.post(
            path + "/invoke",
            json={"payload": {"text": "hello"}},
            headers={**h.headers, "Idempotency-Key": "http"},
        )
        assert response.status_code == 200, response.text
        value = response.json()
        assert client.get(path + "/invocations/" + value["id"], headers=h.headers).json() == value
        legacy = "/api/v1/serving-deployments/" + row["id"]
        assert (
            client.get(legacy + "/invocations/" + value["id"], headers=h.headers).status_code == 404
        )
        assert client.get(legacy + "/backend", headers=h.headers).status_code == 404
        assert (
            client.post(
                path + "/invoke",
                json={"payload": {}, "url": "https://other"},
                headers={**h.headers, "Idempotency-Key": "bad"},
            ).status_code
            == 422
        )
        assert len(engine.calls) == 1


def test_backend_revision_revoke_register_and_historical_replay(h, user_gateway):
    row, engine, catalog, _, _ = user_gateway
    manager = UserBackendService(h.db.uow, catalog)
    original = manager.get(h.token, row["id"])
    assert original["revision"] == 1
    from gpu_platform.application.serving_backends import ServingBackendService

    with pytest.raises(Problem, match="NotFound"):
        ServingBackendService(h.db.uow).revoke(
            h.operator, row["id"], {"revision": 1, "reason": "wrong protocol"}, "legacy"
        )
    revoked = manager.revoke(h.operator, row["id"], 1, "revoke")
    assert revoked["revision"] == 2 and revoked["revoked_at"] is not None
    profile = original["descriptor"]["profile_id"]
    new = manager.register(h.operator, row["id"], profile, 2, "reregister")
    assert new["revision"] == 3 and new["id"] != original["id"]
    assert manager.register(h.operator, row["id"], profile, 0, "register") == revoked
    assert manager.revoke(h.operator, row["id"], 1, "revoke") == revoked
    assert manager.get(h.token, row["id"])["id"] == new["id"]
    assert not engine.calls


def test_concurrent_duplicate_is_one_send(h, user_gateway):
    import threading
    from concurrent.futures import ThreadPoolExecutor

    row, engine, _, service, _ = user_gateway
    sending, release = threading.Event(), threading.Event()

    def hold():
        sending.set()
        assert release.wait(10)

    engine.after = hold
    with ThreadPoolExecutor(max_workers=2) as pool:
        first = pool.submit(service.complete, h.token, row["id"], {"payload": {}}, "same")
        try:
            assert sending.wait(10)
            replay = service.complete(h.token, row["id"], {"payload": {}}, "same")
            assert replay["state"] == "Issued" and replay["response"] is None
        finally:
            release.set()
        assert first.result()["state"] == "Succeeded"
    assert len(engine.calls) == 1


def test_audit_failure_rolls_back_issue_before_external_send(h, user_gateway, monkeypatch):
    from gpu_platform.adapters.postgres.repositories import Operations

    row, engine, _, service, _ = user_gateway

    def fail(*args, **kwargs):
        raise RuntimeError("audit unavailable")

    monkeypatch.setattr(Operations, "audit", fail)
    with pytest.raises(RuntimeError, match="audit unavailable"):
        service.complete(h.token, row["id"], {"payload": {}}, "request")
    assert not engine.calls
    assert not query(h, "SELECT * FROM control.serving_invocations")
    assert not query(h, "SELECT * FROM control.serving_invocation_slots")


def test_cli_user_gateway_and_private_history(h, user_gateway, tmp_path):
    import json

    import typer
    from gpu_platform_cli.serving import register_serving_cli
    from gpu_platform_client.client import Client
    from typer.testing import CliRunner

    row, engine, catalog, _, _ = user_gateway
    payload = tmp_path / "payload.json"
    payload.write_text(json.dumps({"custom": "CLI input"}))
    with TestClient(
        create_app(
            h.service,
            h.db.run,
            "cli-user-json-secret-at-least-32-characters",
            user_serving_catalog=catalog,
        )
    ) as transport:
        app = typer.Typer()
        register_serving_cli(
            app,
            lambda _: Client("http://testserver", h.token, transport=transport._transport),
            lambda v: typer.echo(json.dumps(v)),
        )
        runner = CliRunner()
        backend = runner.invoke(app, ["serving", "user-backend", row["id"]])
        assert backend.exit_code == 0, backend.output
        assert json.loads(backend.output)["revision"] == 1
        result = runner.invoke(
            app, ["serving", "invoke-user", row["id"], str(payload), "--key", "cli"]
        )
        assert result.exit_code == 0, result.output
        value = json.loads(result.output)
        assert value["state"] == "Succeeded"
        read = runner.invoke(app, ["serving", "user-invocation", row["id"], value["id"]])
        assert read.exit_code == 0, read.output
        assert json.loads(read.output) == value
        assert engine.calls == [{"custom": "CLI input"}]


def test_replaced_pod_needs_new_backend_approval_before_send(h, user_gateway):
    row, engine, _, service, _ = user_gateway
    engine.pods[0] = str(uuid4())
    with pytest.raises(Problem, match="UserServingBackendChanged"):
        service.complete(h.token, row["id"], {"payload": {}}, "new-pod")
    assert not engine.calls
    assert not query(h, "SELECT * FROM control.serving_invocations")


def test_oidc_gateway_rejects_local_fallback_and_other_callers(h, user_gateway, oidc, signing_keys):
    from test_oidc_identity import auth

    row, engine, catalog, _, _ = user_gateway
    _, service = oidc
    with TestClient(
        create_app(
            service,
            h.db.run,
            "oidc-user-gateway-secret-at-least-32-chars",
            user_serving_catalog=catalog,
        )
    ) as client:
        path = "/api/v1/user-serving-deployments/" + row["id"]
        response = client.post(
            path + "/invoke",
            json={"payload": {"oidc": True}},
            headers={**auth(signing_keys), "Idempotency-Key": "oidc"},
        )
        assert response.status_code == 200, response.text
        assert response.json()["state"] == "Succeeded"
        assert client.get(path + "/backend", headers=h.headers).status_code == 401
        assert (
            client.get(
                path + "/invocations/" + response.json()["id"],
                headers=auth(signing_keys, "external-bob"),
            ).status_code
            == 404
        )
        assert len(engine.calls) == 1
