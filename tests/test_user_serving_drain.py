"""Fresh DB drain, one-send races, restart recovery and health checks."""

import copy
from concurrent.futures import ThreadPoolExecutor
from datetime import timedelta
from threading import Event
from uuid import uuid4

import psycopg
import pytest
from fastapi.testclient import TestClient
from gpu_platform.adapters.postgres.credit_management import CreditManagement
from gpu_platform.application.serving_drains import ServingDrainService
from gpu_platform.application.user_serving_health import reconcile_health
from gpu_platform.application.user_serving_routes import RegisteredUserServingWorker
from gpu_platform.domain.models import Problem
from gpu_platform.transport.api import create_app
from test_quota_accounting import query
from test_serving_groups import group_row
from test_user_invocations import user_gateway as user_gateway
from test_user_serving_routes import route_case as route_case


def revision(h, row):
    return query(h, "SELECT revision FROM control.serving_deployments WHERE id=%s", (row["id"],))[
        0
    ]["revision"]


def request(h, row, grace=30, key="drain", rev=None):
    return ServingDrainService(h.db.uow).request(
        h.token,
        row["id"],
        {"grace_seconds": grace, "reason": "planned stop"},
        revision(h, row) if rev is None else rev,
        key,
    )


def worker_with_health(route_case, engine):
    worker = route_case[-1]
    worker.runtime.health = lambda g: {
        "state": "GroupReady",
        "pod_uids": engine.pods,
        "endpoint_ready": False,
        "lws_uid": str(g["lws_uid"]),
    }
    return worker


def test_inflight_completes_new_calls_block_and_restart_stops_without_refund(
    h, user_gateway, route_case
):
    row, engine, _, service, _ = user_gateway
    worker = worker_with_health(route_case, engine)
    oldrev = revision(h, row)

    def during():
        draining = request(h, row, rev=oldrev)
        assert draining["state"] == "Draining"
        with pytest.raises(Problem, match="UserServingDraining"):
            service.complete(h.token, row["id"], {"payload": {}}, "new")
        worker.reconcile()
        assert group_row(h, row)["state"] == "Submitted"

    engine.after = during
    result = service.complete(h.token, row["id"], {"payload": {}}, "first")
    assert result["state"] == "Succeeded"
    restarted = RegisteredUserServingWorker(h.db.uow, worker.runtime, authority=worker.runtime)
    restarted.reconcile()
    assert restarted.once() and group_row(h, row)["state"] == "ApiAbsent"
    assert request(h, row, rev=oldrev)["state"] == "ApiAbsent"
    assert service.complete(h.token, row["id"], {"payload": {}}, "first") == result
    assert len(engine.calls) == 1
    assert query(h, "SELECT state FROM control.credit_holds WHERE state='Unknown'")
    assert not query(h, "SELECT * FROM control.credit_postings WHERE kind='Charge'")


@pytest.mark.parametrize("fault", ["deadline", "route-revoke", "owner", "unknown"])
def test_drain_never_overrides_deadline_revocation_or_unknown(
    h, user_gateway, route_case, monkeypatch, fault
):
    row, engine, _, service, manager = user_gateway
    worker = worker_with_health(route_case, engine)
    original = CreditManagement.now

    def during():
        request(h, row, grace=5)
        if fault == "route-revoke":
            manager.revoke(h.operator, row["id"], 1, "revoke")
        elif fault == "owner":
            query(
                h,
                "UPDATE control.memberships SET active=false WHERE principal_id=(SELECT owner_id FROM control.serving_deployments WHERE id=%s)",
                (row["id"],),
            )
        elif fault == "deadline":
            monkeypatch.setattr(
                CreditManagement, "now", lambda self: original(self) + timedelta(seconds=6)
            )
        else:
            engine.fail = True

    engine.after = during
    if fault == "unknown":
        assert service.complete(h.token, row["id"], {"payload": {}}, "first")["state"] == "Unknown"
        worker.reconcile()
        assert group_row(h, row)["state"] == "Submitted"
        monkeypatch.setattr(
            CreditManagement, "now", lambda self: original(self) + timedelta(seconds=6)
        )
    else:
        with pytest.raises(Problem):
            service.complete(h.token, row["id"], {"payload": {}}, "first")
    worker.reconcile()
    assert worker.once() and group_row(h, row)["state"] == "ApiAbsent"
    assert len(engine.calls) == 1
    assert query(h, "SELECT response FROM control.serving_invocations")[0]["response"] is None


def test_no_inflight_stops_immediately_and_history_is_immutable(h, user_gateway):
    row = user_gateway[0]
    assert request(h, row)["state"] == "Stopping"
    with pytest.raises(psycopg.Error):
        query(h, "UPDATE control.user_serving_drains SET deadline=deadline+interval '1 second'")
    with pytest.raises(psycopg.Error):
        query(h, "DELETE FROM control.user_serving_drains")


def test_concurrent_drain_and_cas_idempotency_no_extension(h, user_gateway):
    row, engine, _, service, _ = user_gateway
    rev = revision(h, row)
    entered, release = Event(), Event()

    def pause():
        entered.set()
        assert release.wait(15)

    engine.after = pause
    with ThreadPoolExecutor(max_workers=3) as pool:
        future = pool.submit(service.complete, h.token, row["id"], {"payload": {}}, "first")
        assert entered.wait(10)
        try:
            with pytest.raises(Problem, match="RevisionMismatch"):
                request(h, row, rev=rev - 1)
            a = pool.submit(request, h, row, 30, "same", rev)
            b = pool.submit(request, h, row, 30, "same", rev)
            assert a.result() == b.result()
            with pytest.raises(Problem, match="UserServingDrainExists"):
                request(h, row, key="other", rev=rev)
            with pytest.raises(Problem, match="IdempotencyConflict"):
                request(h, row, grace=1, key="same", rev=rev)
        finally:
            release.set()
        assert future.result()["state"] == "Succeeded"
    assert len(query(h, "SELECT * FROM control.user_serving_drains")) == 1


def test_drain_during_preissue_witness_does_not_send(h, user_gateway):
    row, engine, _, service, _ = user_gateway
    original = engine.witness

    def draining(g):
        request(h, row)
        return original(g)

    engine.witness = draining
    with pytest.raises(Problem):
        service.complete(h.token, row["id"], {"payload": {}}, "first")
    assert not engine.calls and not query(h, "SELECT * FROM control.serving_invocations")


def test_api_bounds_auth_and_audit_rollback(h, user_gateway, monkeypatch):
    from gpu_platform.adapters.postgres.repositories import Operations

    row, _, catalog, _, _ = user_gateway
    app = create_app(
        h.service, h.db.run, "drain-test-secret-over-thirty-two-bytes", user_serving_catalog=catalog
    )
    path = f"/api/v1/user-serving-deployments/{row['id']}:drain"
    headers = {**h.headers, "If-Match": f'"{revision(h, row)}"', "Idempotency-Key": "drain"}
    with TestClient(app) as client:
        for grace in (-1, 31, True, 1.5):
            assert (
                client.post(
                    path, json={"grace_seconds": grace, "reason": "test"}, headers=headers
                ).status_code
                == 422
            )
        assert (
            client.post(
                path,
                json={"grace_seconds": 1, "reason": "test"},
                headers={**headers, "Authorization": "Bearer " + h.bob},
            ).status_code
            == 404
        )

    def fail(*args):
        raise RuntimeError("audit unavailable")

    monkeypatch.setattr(Operations, "audit", fail)
    with pytest.raises(RuntimeError):
        request(h, row)
    assert not query(h, "SELECT * FROM control.user_serving_drains")
    assert group_row(h, row)["state"] == "Submitted"


@pytest.mark.parametrize(
    "fault", ["rank0", "rank1", "missing", "not-ready", "dependency", "slow", "foreign-lws"]
)
def test_health_restart_detects_fault_no_recreate_or_refund(
    h, user_gateway, route_case, monkeypatch, fault
):
    row, engine, _, _, _ = user_gateway
    worker = worker_with_health(route_case, engine)
    assert reconcile_health(worker) == 0
    assert (
        len(query(h, "SELECT * FROM control.serving_group_events WHERE kind='UserHealthObserved'"))
        == 1
    )
    assert reconcile_health(worker) == 0  # persisted five-second throttle
    original = CreditManagement.now
    monkeypatch.setattr(CreditManagement, "now", lambda self: original(self) + timedelta(seconds=6))
    healthy = worker.runtime.health

    def broken(g):
        result = copy.deepcopy(healthy(g))
        if fault.startswith("rank"):
            result["pod_uids"][int(fault[-1])] = str(uuid4())
        elif fault == "missing":
            result["pod_uids"].pop()
        elif fault == "not-ready":
            result["state"] = "Pending"
        elif fault == "foreign-lws":
            result["lws_uid"] = str(uuid4())
        elif fault == "slow":
            monkeypatch.setattr(
                CreditManagement, "now", lambda self: original(self) + timedelta(seconds=12)
            )
        else:
            raise OSError("secret dependency details must not leak")
        return result

    worker.runtime.health = broken
    restarted = RegisteredUserServingWorker(h.db.uow, worker.runtime, authority=worker.runtime)
    assert reconcile_health(restarted) == 1
    assert restarted.once()
    assert group_row(h, row)["state"] == "ApiAbsent"
    assert len([c for c in route_case[2].calls if c[0] == "POST"]) == 1
    assert "secret dependency" not in str(query(h, "SELECT body FROM control.serving_group_events"))
    assert not query(h, "SELECT * FROM control.credit_postings WHERE kind='Charge'")


def test_health_startup_partial_graph_does_not_pin_until_both_ranks(h, route_case, monkeypatch):
    row, route, _, _, manager, worker = route_case
    manager.register(h.operator, row["id"], route, 0, "route")
    manager.start(h.token, row["id"], 3, "start")
    assert worker.once()
    original = CreditManagement.now
    pods = [str(uuid4()), str(uuid4())]
    for i, (state, ids) in enumerate(
        (("Pending", []), ("Pending", pods[:1]), ("Pending", pods), ("GroupReady", pods))
    ):
        monkeypatch.setattr(
            CreditManagement, "now", lambda self, i=i: original(self) + timedelta(seconds=i * 6)
        )
        worker.runtime.health = lambda g, state=state, ids=ids: {
            "state": state,
            "pod_uids": ids,
            "endpoint_ready": False,
            "lws_uid": str(g["lws_uid"]),
        }
        assert reconcile_health(worker) == 0
        assert group_row(h, row)["state"] == "Submitted"


def test_health_io_allows_concurrent_stop_and_drops_stale_observation(h, user_gateway, route_case):
    from test_serving_deployments import stop

    row, engine, _, _, _ = user_gateway
    worker = worker_with_health(route_case, engine)
    healthy = worker.runtime.health

    def during(g):
        assert stop(h, row, revision=revision(h, row)).status_code == 200
        return healthy(g)

    worker.runtime.health = during
    assert reconcile_health(worker) == 0
    assert not query(
        h, "SELECT * FROM control.serving_group_events WHERE kind='UserHealthObserved'"
    )
    assert group_row(h, row)["state"] == "Stopping"


def test_drain_python_client_and_cli_on_actual_loopback_api(h, user_gateway, tmp_path):
    import json
    import socket
    import subprocess
    import sys
    import threading
    import time

    import uvicorn
    from gpu_platform_client.client import Client

    row, _, catalog, _, _ = user_gateway
    app = create_app(
        h.service,
        h.db.run,
        "drain-cli-test-secret-over-thirty-two-bytes",
        user_serving_catalog=catalog,
    )
    sock = socket.socket()
    sock.bind(("127.0.0.1", 0))
    url = f"http://127.0.0.1:{sock.getsockname()[1]}"
    server = uvicorn.Server(uvicorn.Config(app, log_level="error"))
    thread = threading.Thread(target=server.run, kwargs={"sockets": [sock]}, daemon=True)
    token = tmp_path / "caller.token"
    token.write_text(h.token)
    token.chmod(0o600)

    def cli(*args):
        result = subprocess.run(
            [
                sys.executable,
                "-m",
                "gpu_platform_cli.main",
                "--url",
                url,
                "--token-file",
                str(token),
                "serving",
                *args,
            ],
            capture_output=True,
            text=True,
            timeout=15,
        )
        assert result.returncode == 0, result.stderr
        return json.loads(result.stdout)

    thread.start()
    try:
        for _ in range(100):
            if server.started:
                break
            time.sleep(0.02)
        rev = revision(h, row)
        value = cli(
            "drain",
            row["id"],
            "--grace-seconds",
            "30",
            "--reason",
            "CLI drain",
            "--revision",
            str(rev),
            "--key",
            "cli-drain",
        )
        assert value["state"] == "Stopping"
        assert cli("drain-status", row["id"]) == value
        with Client(url, h.token) as client:
            assert client.user_serving_drain(row["id"]) == value
            assert client.drain_user_serving(row["id"], 30, "CLI drain", rev, "cli-drain") == value
    finally:
        server.should_exit = True
        thread.join(5)
        sock.close()
        assert not thread.is_alive()


def test_health_foreign_lws_uid_is_not_deleted_and_create_is_not_retried(h, route_case):
    row, route, api, _, manager, worker = route_case
    manager.register(h.operator, row["id"], route, 0, "route")
    manager.start(h.token, row["id"], 3, "start")
    assert worker.once()
    foreign = str(uuid4())
    obj = next(o for o in api.objects.values() if o.get("kind") == "LeaderWorkerSet")
    obj["metadata"]["uid"] = foreign
    assert reconcile_health(worker) == 1
    assert worker.once()
    assert group_row(h, row)["state"] == "Unknown"
    assert obj["metadata"]["uid"] == foreign
    assert not [c for c in api.calls if c[0] == "DELETE"]
    assert len([c for c in api.calls if c[0] == "POST"]) == 1
    assert query(h, "SELECT state FROM control.credit_holds WHERE state='Unknown'")
