# ruff: noqa: F811
import copy
import io
import json
import time
from datetime import UTC, datetime, timedelta
from urllib.error import URLError
from uuid import uuid4

import psycopg
import pytest
from conftest import query
from gpu_platform.adapters.agent_runtime import RoutedRuntime
from gpu_platform.application.worker import Worker
from gpu_platform.domain.reporting import estimate
from gpu_platform_agent.cpu_journal import CpuJournal
from gpu_platform_agent.ddp_jobs import DdpJobs
from gpu_platform_agent.pod_reports import Collector, frames
from gpu_platform_sdk.checkpoint_reporting import CheckpointReporter, checkpoint_progress
from test_agent_transport import drive
from test_checkpoints import checkpoint_run, publish, resume  # noqa: F401
from test_cpu_jobs import cpu  # noqa: F401
from test_ddp_jobs import ddp  # noqa: F401
from test_pod_reports import Control, podrun, sender  # noqa: F401


def add_reports(api, attempt, mode):
    contract = checkpoint_progress(mode)
    for rank, part in enumerate(api.api.apis):
        pod = part.pods[0]
        pod["metadata"]["labels"] = copy.deepcopy(
            part.job["spec"]["template"]["metadata"]["labels"]
        )
        pod["metadata"]["ownerReferences"][0]["kind"] = "Job"
        stream = io.StringIO()
        reporter = CheckpointReporter(str(attempt), rank, mode, pod["metadata"]["uid"], stream)
        for step in range(contract["baseline"], contract["end"] + 1):
            reporter.report(step)
        api.text[pod["metadata"]["name"]] += stream.getvalue()


def delivered(h, run):
    directory, cfg, api, http, view, _ = run
    add_reports(api, view["attempt_id"], "save")
    with Collector(directory, cfg, api) as collector:
        collector.collect()
        assert collector.deliver(Control(http), sender(h)) == 0
        assert all(r["complete"] for r in collector.snapshot()["items"])


@pytest.mark.parametrize(
    "mode,count,baseline,end", [("baseline", 7, 0, 6), ("save", 3, 0, 2), ("restore", 5, 2, 6)]
)
def test_v4_wire_contract_roundtrip(mode, count, baseline, end):
    stream = io.StringIO()
    attempt, pod = str(uuid4()), str(uuid4())
    writer = CheckpointReporter(attempt, 0, mode, pod, stream)
    for step in range(baseline, end + 1):
        writer.report(step)
    identity, reports = frames(
        stream.getvalue(), attempt, pod, 0, profile="pod-log-v2", checkpoint={"mode": mode}
    )
    assert (
        len(reports) == count
        and reports[0]["completed"] == baseline
        and reports[-1]["completed"] == end
    )
    assert all(r["total"] == 6 for r in reports)
    with pytest.raises(ValueError):
        writer.report(end + 1)
    assert frames(stream.getvalue(), attempt, pod, 0)[1] == []
    compile(
        __import__(
            "gpu_platform_agent.checkpoint_reporting", fromlist=["reporting_command"]
        ).reporting_command({"mode": mode}),
        "<embedded-v4>",
        "exec",
    )


@pytest.mark.parametrize("checkpoint_run", [4, 5], indirect=True)
def test_v4_save_reports_complete_at_checkpoint_boundary(h, checkpoint_run):
    before = {
        t: query(h, f"SELECT * FROM control.{t}")
        for t in ["ledger", "credit_holds", "reservations"]
    }
    delivered(h, checkpoint_run)
    view = checkpoint_run[4]
    result = h.client.get(f"/api/v1/workloads/{view['id']}/progress", headers=h.headers)
    assert result.status_code == 200, result.text
    result = result.json()
    assert result["progress"]["completed"] == 2 and result["progress"]["total"] == 6
    assert result["execution_progress"] == {
        "baseline_step": 0,
        "stage_end_step": 2,
        "total_steps": 6,
        "completed_this_attempt": 2,
        "remaining_steps": 4,
        "stage_complete": True,
    }
    assert (
        result["eta"]["scope"] == "execution-stage"
        and result["eta"]["reason"] == "attempt-inactive"
    )
    assert len(query(h, "SELECT * FROM control.progress_reports")) == 6
    assert len(query(h, "SELECT * FROM control.report_revocations")) == 2
    assert all(query(h, f"SELECT * FROM control.{t}") == rows for t, rows in before.items())


@pytest.mark.parametrize("checkpoint_run", [4, 5], indirect=True)
def test_restore_progress_lineage_and_read_only_accounting(h, checkpoint_run):
    directory, cfg, api, http, parent, _ = checkpoint_run
    delivered(h, checkpoint_run)
    _, cp = publish(h, checkpoint_run)
    backend = DdpJobs(api, cfg)
    with CpuJournal(directory, backend) as journal:
        journal.cleanup(str(parent["attempt_id"]))
    child = resume(h, parent, cp["id"]).json()
    worker = Worker(h.db.uow, RoutedRuntime(h.db.uow, h.runtime))
    now = time.time_ns() // 1000000
    for part in api.api.apis:
        part.now = now
    with CpuJournal(directory, backend, clock=lambda: now) as journal:
        view = drive(h, worker, journal, http, child["workload_id"], "Running")
    for part in api.api.apis:
        api.text[part.pods[0]["metadata"]["name"]] = ""
    add_reports(api, view["attempt_id"], "restore")
    with Collector(directory, cfg, api) as collector:
        collector.collect()
        assert collector.deliver(Control(http), sender(h)) == 0
    progress = h.client.get(f"/api/v1/workloads/{view['id']}/progress", headers=h.headers).json()
    assert progress["progress"]["seq"] == 5 and progress["progress"]["completed"] == 6
    assert progress["execution_progress"]["baseline_step"] == 2
    assert progress["execution_progress"]["completed_this_attempt"] == 4
    assert progress["eta"]["seconds"] == 0
    for part in api.api.apis:
        part.finish()
    now += 2000
    with CpuJournal(directory, backend, clock=lambda: now) as journal:
        view = drive(h, worker, journal, http, child["workload_id"], "Finished")
    before = {
        t: query(h, f"SELECT * FROM control.{t}")
        for t in ["ledger", "credit_holds", "reservations", "progress_reports"]
    }
    for wid in [parent["id"], view["id"]]:
        r = h.client.get(f"/api/v1/workloads/{wid}/lineage", headers=h.headers)
        assert r.status_code == 200, r.text
        body = r.json()
        assert len(body["items"]) == 2 and body["root_workload_id"] == str(parent["id"])
        assert (
            body["items"][1]["checkpoint_id"] == cp["id"]
            and body["items"][1]["completed_this_attempt"] == 4
        )
        assert body["items"][1]["time"]["limit_ms"] == 59000
        assert (
            body["totals"]["original_limit_ms"] == 60000 and body["totals"]["consumed_ms"] == 2000
        )
        assert body["totals"]["settled_gpu_ms"] == "4000" and not body["totals"]["provisional"]
        assert (
            h.client.get(
                f"/api/v1/workloads/{wid}/lineage", headers={"Authorization": "Bearer " + h.bob}
            ).status_code
            == 404
        )
    assert all(query(h, f"SELECT * FROM control.{t}") == rows for t, rows in before.items())


@pytest.mark.parametrize("checkpoint_run", [4, 5], indirect=True)
def test_v4_offline_lost_ack_replay_and_immutable_contract(h, checkpoint_run):
    directory, cfg, api, http, view, _ = checkpoint_run
    add_reports(api, view["attempt_id"], "save")
    with Collector(directory, cfg, api) as collector:
        collector.collect()

        def offline(token):
            def send(producer, body):
                raise URLError("offline")

            return send

        assert collector.deliver(Control(http), offline) == 2
        assert sum(r["pending"] for r in collector.snapshot()["items"]) == 6

        def lost(token):
            def send(producer, body):
                sender(h)(token)(producer, body)
                raise URLError("ACK lost")

            return send

        assert collector.deliver(Control(http), lost) == 2
    assert len(query(h, "SELECT * FROM control.progress_reports")) == 2
    with Collector(directory, cfg, api) as collector:
        collector.collect()
        assert collector.deliver(Control(http), sender(h)) == 0
        assert all(r["complete"] for r in collector.snapshot()["items"])
        assert not collector.c.execute(
            "SELECT id FROM producers WHERE token IS NOT NULL"
        ).fetchall()
    assert len(query(h, "SELECT * FROM control.progress_reports")) == 6
    with psycopg.connect(h.dsn) as c:
        with pytest.raises(psycopg.Error):
            c.execute("UPDATE control.report_producers SET progress_contract='{}'")


@pytest.mark.parametrize("checkpoint_run", [4, 5], indirect=True)
@pytest.mark.parametrize(
    "changed",
    [{"total": 3}, {"completed": 2}, {"seq": 4}, {"phase": "resume"}, {"phase_revision": 2}],
)
def test_v4_central_rejects_wrong_baseline_or_profile(h, checkpoint_run, changed):
    directory, cfg, api, http, view, _ = checkpoint_run
    add_reports(api, view["attempt_id"], "save")
    with Collector(directory, cfg, api) as collector:
        collector.collect()

        def offline(token):
            def send(producer, body):
                raise URLError("offline")

            return send

        collector.deliver(Control(http), offline)
        row = dict(collector.c.execute("SELECT * FROM producers LIMIT 1").fetchone())
    identity = json.loads(row["identity"])
    stream = io.StringIO()
    body = CheckpointReporter(
        str(view["attempt_id"]), identity["rank"], "save", row["pod_uid"], stream
    ).report(0)
    r = h.client.post(
        f"/api/v1/report-producers/{row['id']}/reports",
        json={**body, **changed},
        headers={"Authorization": "Bearer " + row["token"]},
    )
    assert r.status_code == 409, r.text
    assert not query(h, "SELECT * FROM control.progress_reports")


def test_eta_restore_uses_only_positive_post_restore_samples():
    now = datetime.now(UTC)
    rows = [
        {
            "body": {
                "phase_revision": 1,
                "phase": "train",
                "unit": "step",
                "completed": s,
                "total": 6,
                "observed_at": (now - timedelta(seconds=(4 - s) * 2)).isoformat(),
            }
        }
        for s in (2, 3, 4)
    ]
    assert estimate(rows, now)["seconds"] == 4
    assert estimate(rows[:1], now)["reason"] == "insufficient-samples"
    assert estimate(rows, now + timedelta(seconds=31))["reason"] == "stale-report"


@pytest.mark.parametrize("checkpoint_run", [4, 5], indirect=True)
def test_incomplete_v4_collection_has_no_eta_or_false_complete(h, checkpoint_run):
    directory, cfg, api, http, view, _ = checkpoint_run
    add_reports(api, view["attempt_id"], "save")
    for name, text in api.text.items():
        marker = "GPU_PLATFORM_REPORT_V4 "
        api.text[name] = text[: text.rfind(marker)]  # incomplete terminal source
    with Collector(directory, cfg, api) as collector:
        collector.collect()
        assert collector.deliver(Control(http), sender(h)) == 0
        assert all(
            r["state"] == "InvalidEvidence" and not r["complete"]
            for r in collector.snapshot()["items"]
        )
    progress = h.client.get(f"/api/v1/workloads/{view['id']}/progress", headers=h.headers).json()
    assert (
        progress["eta"]["seconds"] is None and progress["eta"]["reason"] == "collector-unavailable"
    )
    assert not query(h, "SELECT * FROM control.report_revocations")


@pytest.mark.parametrize("checkpoint_run", [4, 5], indirect=True)
def test_lineage_keeps_unknown_usage_provisional(h, checkpoint_run):
    view = checkpoint_run[4]
    with psycopg.connect(h.dsn) as c:
        c.execute(
            "UPDATE control.attempts SET phase='Stopping',release_state='ReleaseUnknown' WHERE id=%s",
            (view["attempt_id"],),
        )
    before = query(h, "SELECT * FROM control.ledger")
    r = h.client.get(f"/api/v1/workloads/{view['id']}/lineage", headers=h.headers)
    assert r.status_code == 200, r.text
    assert r.json()["totals"]["provisional"] and r.json()["items"][0]["time"]["provisional"]
    assert query(h, "SELECT * FROM control.ledger") == before


@pytest.mark.parametrize("checkpoint_run", [3], indirect=True)
def test_legacy_agent_does_not_silently_accept_v4(h, checkpoint_run, submit):
    from test_ddp_jobs import ddp_spec

    with psycopg.connect(h.dsn) as c:
        c.execute("UPDATE control.agents SET report_profile='pod-log-v1'")
    spec = ddp_spec(h)
    spec["template"]["version"] = 4
    spec["checkpoint"] = {"mode": "baseline"}
    r = submit(key="new-v4", body=spec)
    assert r.status_code == 422 and r.json()["error"]["code"] == "ReportProfileUnavailable"
    assert len(query(h, "SELECT * FROM control.workloads")) == 1


def test_collector_partial_schema_upgrade_recovers_old_rows(h, podrun):
    import sqlite3

    directory, cfg, logs, _, _, _, _, _ = podrun
    with Collector(directory, cfg, logs) as collector:
        collector.collect()
        rows = [dict(r) for r in collector.c.execute("SELECT * FROM producers ORDER BY id")]
        path = collector.root / "registry.sqlite"
    # SQLite DDL may have committed the first ADD before a process dies on the second.
    with sqlite3.connect(path) as c:
        c.execute("ALTER TABLE producers DROP COLUMN progress_contract")
    with Collector(directory, cfg, logs) as collector:
        after = [dict(r) for r in collector.c.execute("SELECT * FROM producers ORDER BY id")]
        assert after == rows
        assert sum(r["pending"] for r in collector.snapshot()["items"]) == 8
