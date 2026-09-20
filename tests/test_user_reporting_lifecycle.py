"""Dynamic report watermark retirement and current user access."""

import json
from datetime import timedelta
from urllib.error import URLError

import pytest
from conftest import query
from gpu_platform.adapters.postgres.report_retirement import Retirement
from gpu_platform_agent.journal import ProtocolError
from gpu_platform_agent.pod_reports import collector_cycle
from gpu_platform_agent.user_training_collector import UserTrainingCollector
from test_user_training_jobs import training as training
from test_user_training_reporting import progress, send_factory, tables
from test_user_training_reporting import reporting as reporting


@pytest.mark.parametrize("lost", [False, True])
def test_expiry_retains_unconfirmed_user_reports(h, reporting, monkeypatch, lost):
    r = reporting
    before = tables(h)
    for reporter in r.reporters:
        for n in range(4):
            reporter.report(n, None, phase="arbitrary", unit="sample")
    with UserTrainingCollector(r.directory, r.cfg, r.api) as collector:
        collector.collect()

        def offline(token):
            def send(uid, body):
                if lost:
                    send_factory(h)(token)(uid, body)
                raise URLError("offline")

            return send

        assert collector.deliver(r.http, offline) == 2
        expiry = max(
            row["expires_at"] for row in query(h, "SELECT expires_at FROM control.report_producers")
        )
        monkeypatch.setattr(Retirement, "now", lambda self: expiry + timedelta(seconds=1))
        assert collector.deliver(r.http, send_factory(h)) == 0
        result = collector.snapshot()
        assert all(
            row["state"] == "Expired" and row["pending"] == (3 if lost else 4)
            for row in result["items"]
        )
        for row in collector.c.execute("SELECT * FROM producers"):
            assert row["token"] is None
            with pytest.raises(ProtocolError, match="backlog"):
                collector.lifecycle.gc(row["id"], now_ms=row["retired_ms"] + 86400000)
        assert progress(h, r)["eta"]["seconds"] is None
    assert tables(h) == before


@pytest.mark.parametrize("boundary", ["collection", "retirement"])
def test_completion_ack_loss_recovers_without_changing_watermark(h, reporting, boundary):
    r = reporting
    for reporter in r.reporters:
        reporter.report(4, 100)
        reporter.close()  # Complete is stream delivery, not training/model completion.
    original = r.http.request

    def lost(path, body=None):
        result = original(path, body)
        if (boundary == "collection" and path.endswith("/collection")) or (
            boundary == "retirement" and path.endswith(":retire")
        ):
            raise OSError("response lost after central commit")
        return result

    with UserTrainingCollector(r.directory, r.cfg, r.api) as collector:
        collector.collect()
        r.http.request = lost
        assert collector.deliver(r.http, send_factory(h)) == 2
    r.http.request = original
    with UserTrainingCollector(r.directory, r.cfg, r.api) as collector:
        result = collector_cycle(collector, r.http, send_factory(h))
        assert result["delivery_errors"] == 0, result
        assert all(i["lifecycle"] == "Retired" and i["collected_seq"] == 1 for i in result["items"])
        for row in collector.c.execute("SELECT * FROM producers"):
            assert collector.lifecycle.gc(row["id"], now_ms=row["retired_ms"] + 86400000)
        assert all(i["lifecycle"] == "Purged" for i in collector.snapshot()["items"])
    assert len(query(h, "SELECT * FROM control.progress_reports")) == 2
    assert all(
        row["state"] != "Released" for row in query(h, "SELECT state FROM control.credit_holds")
    )


def test_central_rejects_gap_changed_duplicate_and_post_seal_report(h, reporting):
    r = reporting
    one = r.reporters[0].report(1, 10)
    two = r.reporters[0].report(2, 10)
    with UserTrainingCollector(r.directory, r.cfg, r.api) as collector:
        collector.collect()
        row = next(
            row
            for row in collector.c.execute("SELECT * FROM producers")
            if json.loads(row["identity"])["rank"] == 0
        )
        reg = collector.registration(row)
        r.http.request("/report-producers", reg)

        def ingest(body):
            return h.client.post(
                f"/api/v1/report-producers/{row['id']}/reports",
                json=body,
                headers={"Authorization": "Bearer " + row["token"]},
            )

        assert ingest(two).json()["error"]["code"] == "ReportSequenceGap"
        assert ingest(one).status_code == 200
        assert ingest({**one, "completed": 0}).json()["error"]["code"] == "ReportConflict"
        assert ingest(two).status_code == 200
        r.http.request(
            "/report-producers/" + row["id"] + "/collection",
            {"seq": 1, "state": "Complete", "collected_seq": 2},
        )
        assert (
            ingest({**two, "seq": 3, "completed": 3}).json()["error"]["code"]
            == "ReportProducerRetired"
        )
        assert ingest(one).status_code == 200
        response = r.http.raw(
            "/report-producers/" + row["id"] + "/collection",
            {"seq": 2, "state": "Complete", "collected_seq": 1},
        )
        assert response.status_code == 409


def test_current_membership_revocation_blocks_progress(h, reporting):
    import psycopg

    r = reporting
    assert progress(h, r)["ranks"][0]["health"] == "missing"
    with psycopg.connect(h.dsn) as conn:
        conn.execute(
            "UPDATE control.memberships SET active=false WHERE principal_id=(SELECT id FROM control.principals WHERE subject='alice')"
        )
    response = h.client.get(f"/api/v1/user-workloads/{r.row['id']}/progress", headers=h.headers)
    assert response.status_code == 404, response.text


def test_eta_uses_slower_rank_and_refuses_stale_collector(h, reporting):
    from datetime import UTC, datetime

    import psycopg

    r = reporting
    now = datetime.now(UTC)
    for rank, reporter in enumerate(r.reporters):
        for n in range(3):
            reporter.report(
                n, 10, observed_at=now - timedelta(seconds=(2 - n) * (0.1 if rank == 0 else 0.4))
            )
    with UserTrainingCollector(r.directory, r.cfg, r.api) as collector:
        assert collector_cycle(collector, r.http, send_factory(h))["delivery_errors"] == 0
        view = progress(h, r)
        assert [v["eta"]["seconds"] for v in view["ranks"]] == [1, 4]
        assert view["eta"]["seconds"] == 4
        with psycopg.connect(h.dsn) as conn:
            conn.execute(
                "UPDATE control.report_collection_status SET received_at=clock_timestamp()-interval '31 seconds'"
            )
        view = progress(h, r)
        assert view["eta"]["seconds"] is None
        assert all(v["eta"]["seconds"] is None for v in view["ranks"])


def test_disabled_agent_rejects_delivery_without_refunding(h, reporting):
    import psycopg

    r = reporting
    before = tables(h)
    for reporter in r.reporters:
        reporter.report(0, 10)
    with UserTrainingCollector(r.directory, r.cfg, r.api) as collector:
        assert collector_cycle(collector, r.http, send_factory(h))["delivery_errors"] == 0
        with psycopg.connect(h.dsn) as conn:
            conn.execute(
                "UPDATE control.agents SET disabled=true WHERE id=%s", (r.identity["agent_id"],)
            )
        for reporter in r.reporters:
            reporter.report(1, 10)
        result = collector_cycle(collector, r.http, send_factory(h))
        assert result["delivery_errors"] == 2
        assert all(row["pending"] == 1 for row in result["items"])
        assert progress(h, r)["eta"]["seconds"] is None
    assert tables(h) == before


@pytest.mark.parametrize("finalizer", ["batch.kubernetes.io/job-tracking", "foreign.example/hold"])
def test_collector_finalizer_boundary(h, reporting, finalizer):
    r = reporting
    for reporter in r.reporters:
        reporter.report(1, 10)
    r.api.apis[0].pods[0]["metadata"]["finalizers"].append(finalizer)
    with UserTrainingCollector(r.directory, r.cfg, r.api) as collector:
        collector.collect()
        state = next(i["state"] for i in collector.snapshot()["items"] if i["rank"] == 0)
        assert state == (
            "Healthy" if finalizer == "batch.kubernetes.io/job-tracking" else "InvalidEvidence"
        )


def test_expiry_before_registration_retains_reports_and_retires(h, reporting, monkeypatch):
    from datetime import UTC, datetime

    r = reporting
    before = tables(h)
    for reporter in r.reporters:
        reporter.report(1, None)
    with UserTrainingCollector(r.directory, r.cfg, r.api) as collector:
        collector.collect()
        monkeypatch.setattr(
            Retirement, "now", lambda self: datetime.now(UTC) + timedelta(minutes=2)
        )
        assert collector.deliver(r.http, send_factory(h)) == 0
        assert all(
            i["state"] == "Expired" and i["pending"] == 1 and i["lifecycle"] == "Retired"
            for i in collector.snapshot()["items"]
        )
    assert not query(h, "SELECT * FROM control.progress_reports")
    assert len(query(h, "SELECT * FROM control.report_retirements")) == 2
    assert tables(h) == before
