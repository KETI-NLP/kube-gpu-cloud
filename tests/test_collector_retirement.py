"""Real temporary PostgreSQL/HTTP; Kubernetes logs are bounded fixtures, not GPU evidence."""
# ruff: noqa: F811

import json
from datetime import timedelta
from urllib.error import URLError
from uuid import uuid4

import psycopg
import pytest
from conftest import query
from gpu_platform.adapters.postgres.report_retirement import Retirement
from gpu_platform_agent.journal import ProtocolError
from gpu_platform_agent.pod_reports import Collector
from gpu_platform_sdk.spool import ReportSpool
from test_cpu_jobs import cpu  # noqa: F401
from test_ddp_jobs import ddp  # noqa: F401
from test_pod_reports import Control, podrun, sender  # noqa: F401


def offline(token):
    def send(*args):
        raise URLError("offline")

    return send


def prepared(h, podrun, *, lost=False):
    directory, cfg, logs, http, *_ = podrun
    collector = Collector(directory, cfg, logs)
    collector.collect()

    def lose(token):
        def send(uid, body):
            sender(h)(token)(uid, body)
            raise URLError("response lost")

        return send

    assert collector.deliver(Control(http), lose if lost else offline) == 2
    row = dict(collector.c.execute("SELECT * FROM producers ORDER BY id LIMIT 1").fetchone())
    return collector, row, Control(http)


def expire(h, monkeypatch):
    expiry = max(
        r["expires_at"] for r in query(h, "SELECT expires_at FROM control.report_producers")
    )
    monkeypatch.setattr(Retirement, "now", lambda self: expiry + timedelta(seconds=1))


def unchanged(h):
    return {
        t: query(h, f"SELECT * FROM control.{t} ORDER BY 1")
        for t in ("reservations", "usage_intervals", "ledger", "credit_holds")
    }


@pytest.mark.parametrize("lost", [False, True])
def test_expiry_preserves_backlog_and_exact_lost_ack_only(h, podrun, monkeypatch, lost):
    before = unchanged(h)
    collector, row, control = prepared(h, podrun, lost=lost)
    with collector:
        expire(h, monkeypatch)
        assert collector.deliver(control, sender(h)) == 0
        items = collector.snapshot()["items"]
        assert all(
            i["state"] == "Expired" and not i["complete"] and i["lifecycle"] == "Retired"
            for i in items
        )
        assert all(i["pending"] == (3 if lost else 4) for i in items)
        assert all(r["token"] is None for r in collector.c.execute("SELECT token FROM producers"))
        assert len(query(h, "SELECT * FROM control.report_retirements")) == 2
        assert len(query(h, "SELECT * FROM control.report_revocations")) == 2
        now = collector.lifecycle.row(row["id"])["retired_ms"] + 86400000
        with pytest.raises(ProtocolError, match="backlog"):
            collector.lifecycle.gc(row["id"], now_ms=now)
        prior = collector.snapshot()
        collector.collect()
        assert collector.deliver(control, sender(h)) == 0 and collector.snapshot() == prior
    assert unchanged(h) == before
    view = h.client.get(f"/api/v1/workloads/{podrun[4]['id']}/progress", headers=h.headers).json()
    assert all(r["retirement"]["state"] == "Expired" for r in view["ranks"])
    assert view["eta"]["seconds"] is None


def test_retirement_commit_lost_response_restart_and_conflict(h, podrun):
    collector, row, control = prepared(h, podrun, lost=True)
    uid = row["id"]

    class Lost:
        def request(self, path, body):
            control.request(path, body)
            raise URLError("lost retirement receipt")

    with collector:
        request = collector.lifecycle.prepare(uid, "Quarantined", "incomplete source review")
        with pytest.raises(URLError):
            collector.lifecycle.finish(uid, Lost())
        assert collector.lifecycle.row(uid)["token"] == row["token"]
        assert (
            next(i for i in collector.snapshot()["items"] if i["producer_id"] == uid)["pending"]
            == 4
        )
    with Collector(*podrun[:3]) as reopened:
        receipt = reopened.lifecycle.finish(uid, control)
        assert receipt["confirmed_seq"] == 1 and receipt["retained_count"] == 3
        assert reopened.lifecycle.row(uid)["token"] is None
        assert reopened.lifecycle.finish(uid, control) == receipt
        with pytest.raises(ProtocolError, match="immutable"):
            reopened.lifecycle.prepare(uid, "Complete", "rewrite failure")
        response = podrun[3].raw(
            "/report-producers/" + uid + ":retire", {**request, "reason": "changed"}
        )
        assert response.status_code == 409
    assert len(query(h, "SELECT * FROM control.report_retirements")) == 1
    with psycopg.connect(h.dsn) as c, pytest.raises(psycopg.Error):
        c.execute("DELETE FROM control.report_retirements")


@pytest.mark.parametrize(
    "fault",
    [
        "false-complete",
        "early-expired",
        "gap",
        "wrong-hash",
        "lying-ack",
        "wrong-agent",
        "user-token",
        "disabled",
    ],
)
def test_retirement_rejects_unsafe_requests(h, podrun, fault):
    collector, row, control = prepared(h, podrun, lost=True)
    with collector:
        body = collector.lifecycle.prepare(row["id"], "Quarantined", "fixture review")
        if fault == "false-complete":
            body["state"] = "Complete"
        if fault == "early-expired":
            body["state"] = "Expired"
        if fault == "gap":
            body["pending"] = body["pending"][1:]
        if fault == "wrong-hash":
            body["pending"][0]["body_hash"] = "f" * 64
        if fault == "lying-ack":
            body.update(acknowledged_seq=3, pending=body["pending"][3:])
        url = f"/api/v1/agents/{podrun[3].identity['agent_id']}/report-producers/{row['id']}:retire"
        auth = {"Authorization": "Bearer " + podrun[3].credential}
        if fault == "wrong-agent":
            url = url.replace(podrun[3].identity["agent_id"], str(uuid4()))
        if fault == "user-token":
            auth = h.headers
        if fault == "disabled":
            with psycopg.connect(h.dsn) as c:
                c.execute("UPDATE control.agents SET disabled=true")
        response = h.client.post(url, json=body, headers=auth)
        assert response.status_code in (401, 404, 409), response.text
        assert not query(h, "SELECT * FROM control.report_retirements")
        assert not query(h, "SELECT * FROM control.report_revocations")
        assert collector.lifecycle.row(row["id"])["token"] == row["token"]


def test_retirement_atomic_rollback_and_delayed_status(h, podrun):
    collector, row, control = prepared(h, podrun)
    with collector:
        body = collector.lifecycle.prepare(row["id"], "Quarantined", "review")
        with psycopg.connect(h.dsn) as c:
            c.execute(
                "CREATE FUNCTION control.retirement_fail() RETURNS trigger LANGUAGE plpgsql AS $$ BEGIN RAISE EXCEPTION 'fixture'; END $$"
            )
            c.execute(
                "CREATE TRIGGER retirement_fail BEFORE INSERT ON control.report_retirements FOR EACH ROW EXECUTE FUNCTION control.retirement_fail()"
            )
        with pytest.raises(URLError):
            collector.lifecycle.finish(row["id"], control)
        assert not query(h, "SELECT * FROM control.report_revocations")
        with psycopg.connect(h.dsn) as c:
            c.execute("DROP TRIGGER retirement_fail ON control.report_retirements")
        collector.lifecycle.finish(row["id"], control)
        report = {"seq": 100, "state": "Healthy", "collected_seq": 4}
        assert (
            podrun[3].raw("/report-producers/" + row["id"] + "/collection", report).status_code
            == 409
        )
        with ReportSpool(
            collector.root / (row["id"] + ".sqlite"), json.loads(row["identity"])
        ) as spool:
            body = spool.pending()[0]
        response = h.client.post(
            f"/api/v1/report-producers/{row['id']}/reports",
            json=body,
            headers={"Authorization": "Bearer " + row["token"]},
        )
        assert response.status_code == 401


@pytest.mark.parametrize("crash", ["before-unlink", "after-unlink", None])
def test_complete_gc_retention_tombstone_and_restart(h, podrun, monkeypatch, crash):
    from pathlib import Path

    directory, cfg, logs, http, *_ = podrun
    with Collector(directory, cfg, logs) as collector:
        collector.collect()
        assert collector.deliver(Control(http), sender(h)) == 0
        row = dict(collector.c.execute("SELECT * FROM producers LIMIT 1").fetchone())
        uid = row["id"]
        path = collector.root / (uid + ".sqlite")
        with pytest.raises(ProtocolError, match="24-hour"):
            collector.lifecycle.gc(uid)
        original = Path.unlink

        def failing(path, *args, **kwargs):
            if path.name == uid + ".sqlite":
                if crash == "after-unlink":
                    original(path, *args, **kwargs)
                raise OSError("GC interrupted")
            return original(path, *args, **kwargs)

        if crash:
            monkeypatch.setattr(Path, "unlink", failing)
            with pytest.raises(OSError):
                collector.lifecycle.gc(uid, now_ms=row["retired_ms"] + 86400000)
            assert collector.lifecycle.row(uid)["lifecycle"] == "Purging"
            monkeypatch.setattr(Path, "unlink", original)
        else:
            collector.lifecycle.gc(uid, now_ms=row["retired_ms"] + 86400000)
    with Collector(directory, cfg, logs) as collector:
        collector.lifecycle.gc(uid, now_ms=row["retired_ms"] + 86400000)
        assert not path.exists()
        collector.collect()
        collector.snapshot()
        assert collector.deliver(Control(http), sender(h)) == 0
        assert not path.exists() and collector.lifecycle.row(uid)["complete"] == 1
        assert collector.lifecycle.row(uid)["spool_digest"]
        assert not collector.lifecycle.gc(uid, now_ms=row["retired_ms"] + 86400000)


def test_gc_refuses_replacement_and_never_collects_live_spool(h, podrun, monkeypatch):
    collector, row, control = prepared(h, podrun)
    with collector:
        with pytest.raises(ProtocolError):
            collector.lifecycle.gc(row["id"], now_ms=10**16)
        body = collector.lifecycle.prepare(row["id"], "Quarantined", "review")
        assert body["collected_seq"] == 4
        collector.lifecycle.finish(row["id"], control)
        assert (collector.root / (row["id"] + ".sqlite")).exists()


def test_legacy_registry_upgrade_preserves_complete_and_incomplete(h, podrun):
    import sqlite3

    collector, row, control = prepared(h, podrun)
    root = collector.root
    before = collector.snapshot()
    collector.__exit__(None, None, None)
    with sqlite3.connect(root / "registry.sqlite") as c:
        for name in ("retirement_request", "retirement_receipt", "retired_ms", "spool_digest"):
            c.execute("ALTER TABLE producers DROP COLUMN " + name)
    with Collector(*podrun[:3]) as collector:
        assert collector.snapshot() == before
        assert collector.lifecycle.row(row["id"])["token"] == row["token"]
        assert collector.deliver(control, sender(h)) == 0


@pytest.mark.parametrize(
    "timestamp",
    [
        "2026-09-18T00:00:00+00:00",
        "2026-09-18T00:00:00.000Z",
        "2026-09-18T00:00:00.123+00:00",
        "2026-09-18T09:00:00+09:00",
    ],
)
def test_retirement_hash_matches_transport_normalization(timestamp):
    from gpu_platform.transport.reports import ProgressReport
    from gpu_platform_agent.collector_lifecycle import report_digest
    from gpu_platform_agent.journal import digest

    body = {
        "schema_version": 1,
        "attempt_id": str(uuid4()),
        "epoch": 1,
        "producer_boot_id": str(uuid4()),
        "rank": 0,
        "seq": 1,
        "phase_revision": 1,
        "phase": "train",
        "unit": "step",
        "completed": 0,
        "total": 3,
        "observed_at": timestamp,
    }
    original = dict(body)
    assert report_digest(body) == digest(
        ProgressReport.model_validate(body).model_dump(mode="json")
    )
    assert body == original


def test_kubernetes_outage_does_not_prevent_expiry_retirement(h, podrun, monkeypatch):
    from gpu_platform_agent.kubernetes_http import KubernetesError
    from gpu_platform_agent.pod_reports import collector_cycle

    collector, row, control = prepared(h, podrun)
    with collector:
        expire(h, monkeypatch)

        def fail():
            raise KubernetesError(503)

        monkeypatch.setattr(collector.backend, "preflight", fail)
        result = collector_cycle(collector, control, sender(h))
        assert result["collection_errors"] == 1 and result["delivery_errors"] == 0
        assert all(i["state"] == "Expired" and i["pending"] == 4 for i in result["items"])


def test_concurrent_retirement_and_late_ingest_have_one_atomic_boundary(h, podrun):
    from concurrent.futures import ThreadPoolExecutor

    collector, row, control = prepared(h, podrun)
    with collector:
        uid = row["id"]
        request = collector.lifecycle.prepare(uid, "Quarantined", "concurrent review")
        with ReportSpool(collector.root / (uid + ".sqlite"), json.loads(row["identity"])) as spool:
            body = spool.pending()[0]

        def retire():
            return podrun[3].raw("/report-producers/" + uid + ":retire", request)

        def send():
            return h.client.post(
                "/api/v1/report-producers/" + uid + "/reports",
                json=body,
                headers={"Authorization": "Bearer " + row["token"]},
            )

        with ThreadPoolExecutor(max_workers=8) as pool:
            futures = [pool.submit(retire) for _ in range(8)] + [pool.submit(send)]
            results = [f.result() for f in futures]
        assert all(r.status_code == 200 for r in results[:-1])
        assert results[-1].status_code in {200, 401}
        assert all(r.json() == results[0].json() for r in results[:-1])
        confirmed = len(
            query(h, "SELECT * FROM control.progress_reports WHERE producer_id=%s", (uid,))
        )
        assert results[0].json()["confirmed_seq"] == confirmed
        assert (
            len(query(h, "SELECT * FROM control.report_retirements WHERE producer_id=%s", (uid,)))
            == 1
        )
        assert send().status_code == 401
        collector.lifecycle.finish(uid, control)
        assert (
            next(i for i in collector.snapshot()["items"] if i["producer_id"] == uid)["pending"]
            == 4 - confirmed
        )


def test_wrong_receipt_preserves_credentials_and_reports(h, podrun):
    collector, row, control = prepared(h, podrun)
    with collector:
        uid = row["id"]
        collector.lifecycle.prepare(uid, "Quarantined", "review")

        class Wrong:
            def request(self, path, body):
                result = control.request(path, body)
                return {
                    **result,
                    "confirmed_seq": 4,
                    "retained_count": 0,
                    "request_digest": "f" * 64,
                }

        with pytest.raises(ProtocolError, match="receipt"):
            collector.lifecycle.finish(uid, Wrong())
        assert collector.lifecycle.row(uid)["token"] == row["token"]
        assert (
            next(i for i in collector.snapshot()["items"] if i["producer_id"] == uid)["pending"]
            == 4
        )
        collector.lifecycle.finish(uid, control)


def test_gc_replaced_spool_is_preserved(h, podrun, monkeypatch):
    from pathlib import Path

    directory, cfg, logs, http, *_ = podrun
    with Collector(directory, cfg, logs) as collector:
        collector.collect()
        assert collector.deliver(Control(http), sender(h)) == 0
        row = dict(collector.c.execute("SELECT * FROM producers LIMIT 1").fetchone())
        path = collector.root / (row["id"] + ".sqlite")
        original = Path.unlink

        def fail(path, *args, **kwargs):
            raise OSError("before unlink")

        monkeypatch.setattr(Path, "unlink", fail)
        with pytest.raises(OSError):
            collector.lifecycle.gc(row["id"], now_ms=row["retired_ms"] + 86400000)
        monkeypatch.setattr(Path, "unlink", original)
        path.write_bytes(b"replacement evidence")
        with pytest.raises(ProtocolError, match="changed"):
            collector.lifecycle.gc(row["id"], now_ms=row["retired_ms"] + 86400000)
        assert path.read_bytes() == b"replacement evidence"


def test_real_http_and_local_collector_cli_retirement(h, podrun, tmp_path):
    import socket
    import subprocess
    import sys
    import time

    import httpx
    from gpu_platform_agent.main import Transport

    collector, row, _ = prepared(h, podrun)
    collector.__exit__(None, None, None)
    directory, cfg, _, http, *_ = podrun
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        port = s.getsockname()[1]
    config = tmp_path / "server.json"
    config.write_text(
        json.dumps(
            {
                "profile": "local",
                "database_url": h.dsn,
                "cursor_secret": "collector-cli-test-secret-over-32-characters",
            }
        )
    )
    kube = tmp_path / "kubernetes.json"
    kube.write_text(json.dumps(cfg.values))
    url = f"http://127.0.0.1:{port}"
    process = subprocess.Popen(
        [
            sys.executable,
            "-m",
            "gpu_platform.entrypoints.main",
            "api",
            "--config",
            str(config),
            "--port",
            str(port),
        ],
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
    )

    def local(*args, code=0):
        r = subprocess.run(
            [
                sys.executable,
                "-m",
                "gpu_platform_agent.pod_reports",
                "--directory",
                str(directory),
                "--kubernetes-config",
                str(kube),
                *args,
            ],
            capture_output=True,
            text=True,
            timeout=15,
        )
        assert r.returncode == code, r.stderr
        return json.loads(r.stdout) if r.stdout else None

    def cli(*args):
        r = subprocess.run(
            [
                sys.executable,
                "-m",
                "gpu_platform_cli.main",
                "--url",
                url,
                "--token-file",
                str(directory / "agent.token"),
                "agent",
                *args,
            ],
            capture_output=True,
            text=True,
            timeout=15,
        )
        assert r.returncode == 0, r.stderr
        return json.loads(r.stdout)

    try:
        for _ in range(100):
            try:
                if (
                    httpx.get(
                        url + "/api/v1/capabilities", headers=h.headers, timeout=0.2
                    ).status_code
                    == 200
                ):
                    break
            except httpx.HTTPError:
                pass
            time.sleep(0.05)
        else:
            raise AssertionError("HTTP API did not start")
        assert local("--action", "status")["items"]
        request = local(
            "--action",
            "prepare-retirement",
            "--producer",
            row["id"],
            "--retire-state",
            "Quarantined",
            "--reason",
            "HTTP CLI review",
        )
        path = tmp_path / "request.json"
        path.write_text(json.dumps(request))
        assert (
            cli("report-producer-show", http.identity["agent_id"], row["id"])["retirement"] is None
        )
        receipt = cli("report-producer-retire", http.identity["agent_id"], row["id"], str(path))
        assert receipt["state"] == "Quarantined" and receipt["retained_count"] == 4
        with Collector(*podrun[:3]) as reopened:
            result = reopened.lifecycle.finish(
                row["id"], Transport(url, http.identity["agent_id"], http.credential)
            )
            assert result == receipt and reopened.lifecycle.row(row["id"])["token"] is None
        local("--action", "gc", "--producer", row["id"], code=2)
        assert (directory / "pod-reports" / (row["id"] + ".sqlite")).exists()
    finally:
        process.terminate()
        process.wait(timeout=10)


def test_never_registered_expired_source_is_retired_without_live_credential(h, podrun, monkeypatch):
    directory, cfg, logs, http, *_ = podrun
    before = unchanged(h)
    grant = query(h, "SELECT created_at,remaining_ms FROM control.grants")[0]
    later = grant["created_at"] + timedelta(milliseconds=grant["remaining_ms"], seconds=31)
    with Collector(directory, cfg, logs) as collector:
        collector.collect()
        assert not query(h, "SELECT * FROM control.report_producers")
        monkeypatch.setattr(Retirement, "now", lambda self: later)
        assert collector.deliver(Control(http), sender(h)) == 0
        assert all(
            i["state"] == "Expired" and not i["complete"] and i["pending"] == 4
            for i in collector.snapshot()["items"]
        )
        assert all(r["token"] is None for r in collector.c.execute("SELECT token FROM producers"))
        assert len(query(h, "SELECT * FROM control.report_producers")) == 2
        assert len(query(h, "SELECT * FROM control.report_retirements")) == 2
        assert len(query(h, "SELECT * FROM control.report_revocations")) == 2
        assert not query(h, "SELECT * FROM control.progress_reports")
    assert unchanged(h) == before


def test_registration_ack_loss_replays_original_expiry(h, podrun, monkeypatch):
    directory, cfg, logs, http, *_ = podrun
    control = Control(http)

    class Lost:
        def request(self, path, body=None):
            value = control.request(path, body)
            if path == "/report-producers":
                raise URLError("lost registration ACK")
            return value

    with Collector(directory, cfg, logs) as collector:
        collector.collect()
        assert collector.deliver(Lost(), sender(h)) == 2
        before = query(h, "SELECT * FROM control.report_producers ORDER BY id")
        assert all(not r[0] for r in collector.c.execute("SELECT registered FROM producers"))
        expire(h, monkeypatch)
        assert collector.deliver(control, sender(h)) == 0
        assert query(h, "SELECT * FROM control.report_producers ORDER BY id") == before
        assert all(i["state"] == "Expired" for i in collector.snapshot()["items"])


def test_expired_registration_endpoint_cannot_issue_active_producer(h, podrun):
    directory, cfg, logs, http, *_ = podrun
    with Collector(directory, cfg, logs) as collector:
        collector.collect()
        row = collector.c.execute("SELECT * FROM producers LIMIT 1").fetchone()
        body = collector.lifecycle.prepare(row["id"], "Expired", "operator expiry review")
        request = {"producer": collector.registration(row), "retirement": body}
        response = http.raw("/report-producers:retire-expired", request)
        assert (
            response.status_code == 409 and response.json()["error"]["code"] == "ReportNotExpired"
        )
        assert not query(h, "SELECT * FROM control.report_producers")
        assert not query(h, "SELECT * FROM control.report_revocations")
        assert collector.lifecycle.row(row["id"])["token"] is not None


def test_spool_ack_commit_before_registry_failure_is_replayable(h, podrun):
    import sqlite3

    collector, row, control = prepared(h, podrun, lost=True)
    uid = row["id"]
    with collector:
        collector.lifecycle.prepare(uid, "Quarantined", "retry local commit")
        with collector.c:
            collector.c.execute(
                "CREATE TRIGGER fail_retired BEFORE UPDATE OF lifecycle ON producers WHEN NEW.lifecycle='Retired' BEGIN SELECT RAISE(ABORT,'fixture'); END"
            )
        with pytest.raises(sqlite3.Error):
            collector.lifecycle.finish(uid, control)
        assert collector.lifecycle.row(uid)["token"] == row["token"]
        assert (
            next(i for i in collector.snapshot()["items"] if i["producer_id"] == uid)["pending"]
            == 3
        )
        with collector.c:
            collector.c.execute("DROP TRIGGER fail_retired")
    with Collector(*podrun[:3]) as collector:
        receipt = collector.lifecycle.finish(uid, control)
        assert receipt["confirmed_seq"] == 1 and receipt["retained_count"] == 3
        assert collector.lifecycle.row(uid)["token"] is None


def test_scoped_agent_cannot_retire_another_agents_producer(h, podrun, tmp_path):
    from test_agent_transport import register

    collector, row, control = prepared(h, podrun)
    with collector:
        body = collector.lifecycle.prepare(row["id"], "Quarantined", "review")
        _, other, token, _ = register(h, tmp_path, project=h.other_project)
        url = f"/api/v1/agents/{other['agent_id']}/report-producers/{row['id']}:retire"
        response = h.client.post(url, json=body, headers={"Authorization": "Bearer " + token})
        assert response.status_code == 404
        assert not query(h, "SELECT * FROM control.report_retirements")


def test_retired_incomplete_cannot_ack_stale_complete(h, podrun):
    collector, row, control = prepared(h, podrun)
    with collector:
        uid = row["id"]
        initial = {"seq": 2, "state": "Healthy", "collected_seq": 4}
        assert podrun[3].raw("/report-producers/" + uid + "/collection", initial).status_code == 200
        collector.lifecycle.prepare(uid, "Quarantined", "missing delivery")
        collector.lifecycle.finish(uid, control)
        assert podrun[3].raw("/report-producers/" + uid + "/collection", initial).status_code == 200
        response = podrun[3].raw(
            "/report-producers/" + uid + "/collection",
            {"seq": 1, "state": "Complete", "collected_seq": 4},
        )
        assert response.status_code == 409
        assert (
            query(
                h, "SELECT body FROM control.report_collection_status WHERE producer_id=%s", (uid,)
            )[0]["body"]
            == initial
        )


def test_expired_empty_spool_gc_is_not_complete(h, podrun, monkeypatch):
    directory, cfg, logs, http, *_ = podrun
    logs.text = {}
    with Collector(directory, cfg, logs) as collector:
        collector.collect()
        assert collector.deliver(Control(http), sender(h)) == 0
        expire(h, monkeypatch)
        assert collector.deliver(Control(http), sender(h)) == 0
        row = dict(collector.c.execute("SELECT * FROM producers LIMIT 1").fetchone())
        assert row["state"] == "Expired" and row["complete"] == 0
        assert collector.lifecycle.gc(row["id"], now_ms=row["retired_ms"] + 86400000)
        item = next(i for i in collector.snapshot()["items"] if i["producer_id"] == row["id"])
        assert item["lifecycle"] == "Purged" and item["state"] == "Expired" and not item["complete"]
        assert not query(h, "SELECT * FROM control.progress_reports")


def test_storage_pressure_does_not_prevent_existing_retirement(h, podrun, monkeypatch):
    from gpu_platform_agent.pod_reports import collector_cycle

    collector, row, control = prepared(h, podrun)
    with collector:
        expire(h, monkeypatch)

        def full():
            raise BufferError("new producer storage budget")

        monkeypatch.setattr(collector, "collect", full)
        result = collector_cycle(collector, control, sender(h))
        assert result["collection_errors"] == 1 and result["delivery_errors"] == 0
        assert all(i["state"] == "Expired" and i["pending"] == 4 for i in result["items"])
        collector.max_bytes = 1
        identity = json.loads(row["identity"])
        identity["producer_id"] = str(uuid4())
        with pytest.raises(BufferError, match="storage"):
            collector.registry(identity, row["pod_uid"])
        assert collector.c.execute("SELECT count(*) FROM producers").fetchone()[0] == 2


@pytest.fixture
def funded_podrun(h, request):
    from test_credit_execution import setup
    from test_credit_management import headers

    setup(h)
    version = str(query(h, "SELECT id FROM control.rate_versions")[0]["id"])
    response = h.client.put(
        f"/api/v1/credit/rate-bindings/{h.project}/ddp-smoke",
        json={
            "version_id": version,
            "tier": "test",
            "classes": {"gpu": "gpu", "cpu": "cpu", "memory": "memory"},
            "cleanup_margin_ms": 30000,
            "reason": "retirement accounting isolation",
        },
        headers=headers(h, "retirement-rate"),
    )
    assert response.status_code == 200, response.text
    return request.getfixturevalue("podrun")


def test_retirement_preserves_live_credit_hold_and_quota(h, funded_podrun, monkeypatch):
    from test_credit_execution import balance, hold

    before = unchanged(h)
    credit_before = balance(h)
    assert hold(h)["initial_microcredits"] == 240000 and hold(h)["state"] != "Released"
    assert sum(r["gpu"] for r in before["reservations"] if r["released_at"] is None) == 2
    collector, row, control = prepared(h, funded_podrun)
    with collector:
        expire(h, monkeypatch)
        assert collector.deliver(control, sender(h)) == 0
        assert all(i["state"] == "Expired" for i in collector.snapshot()["items"])
    assert unchanged(h) == before
    credit_after = balance(h)
    assert {k: v for k, v in credit_after.items() if k != "as_of"} == {
        k: v for k, v in credit_before.items() if k != "as_of"
    }
    assert hold(h)["state"] != "Released"
    assert h.service.workload(h.token, funded_podrun[4]["id"])["phase"] == "Running"
