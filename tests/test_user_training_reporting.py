"""User telemetry authority, two-rank collection, ACK recovery and accounting isolation."""

import copy
import io
import json
import sqlite3
from datetime import datetime
from urllib.error import URLError
from uuid import uuid4

import pytest
from gpu_platform.adapters.agent_runtime import RoutedRuntime
from gpu_platform.application.worker import Worker
from gpu_platform_agent.cpu_journal import CpuJournal
from gpu_platform_agent.pod_reports import collector_cycle
from gpu_platform_agent.user_training_collector import UserTrainingCollector
from gpu_platform_agent.user_training_config import UserTrainingConfig
from gpu_platform_sdk.user_reporting import Reporter, UserReportSpool, frames
from test_user_cpu_execution import drive_user, start
from test_user_submissions import create, sql
from test_user_training_execution import prepare_training
from test_user_training_jobs import training as training


@pytest.fixture
def reporting(h, training):
    bundle, spec, policy = training
    directory, ident, cfg, now, api, backend = bundle
    values = {**cfg.values, "report_profile": "user-training-report-v1"}
    spec["reporting"] = {"mode": "sdk-v1"}
    r = prepare_training(
        h, ((directory, ident, UserTrainingConfig(values), now, api, backend), spec, policy)
    )
    row = create(h, r.spec).json()
    response = start(h, row)
    assert response.status_code == 200, response.text
    worker = Worker(h.db.uow, RoutedRuntime(h.db.uow, h.runtime))
    with CpuJournal(r.directory, r.backend, clock=lambda: r.now[0], inventory=True) as journal:
        active = drive_user(h, worker, journal, r.http, row, "Running")

    def request_control(path, body=None):
        response = r.http.raw(path, body)
        if response.status_code not in (200, 201):
            raise URLError(response.text)
        return response.json()

    r.http.request = request_control
    r.row, r.attempt = row, active["execution"]["attempt_id"]
    original_request = r.api.request

    def request(method, path, body=None, *, patch=False):
        if method == "GET" and "/pods/" in path:
            return copy.deepcopy(
                next(
                    p
                    for a in r.api.apis
                    for p in a.pods
                    if path.endswith("/" + p["metadata"]["name"])
                )
            )
        return original_request(method, path, body, patch=patch)

    r.api.request = request
    r.streams = [io.StringIO(), io.StringIO()]
    r.reporters = [
        Reporter(
            r.attempt, rank, r.api.apis[rank].pods[0]["metadata"]["uid"], stream=r.streams[rank]
        )
        for rank in range(2)
    ]
    r.api.logs = lambda ns, name, container: next(
        r.streams[i].getvalue()
        for i, a in enumerate(r.api.apis)
        if a.pods[0]["metadata"]["name"] == name
    )
    return r


def send_factory(h):
    def factory(token):
        def send(producer, body):
            response = h.client.post(
                f"/api/v1/report-producers/{producer}/reports",
                json=body,
                headers={"Authorization": "Bearer " + token},
            )
            if response.status_code != 200:
                raise URLError(response.text)
            return response.json()

        return send

    return factory


def progress(h, r):
    response = h.client.get(f"/api/v1/user-workloads/{r.row['id']}/progress", headers=h.headers)
    assert response.status_code == 200, response.text
    return response.json()


def tables(h):
    return {
        t: sql(h, f"SELECT to_jsonb(x) FROM control.{t} x ORDER BY to_jsonb(x)::text")
        for t in ("reservations", "grants", "ledger", "credit_holds", "usage_intervals")
    }


@pytest.mark.parametrize("program", ["steps", "tokens"])
def test_two_user_programs_collect_restart_ack_and_retire(h, reporting, program):
    r = reporting
    before = tables(h)
    for reporter in r.reporters:
        for n in range(3):
            reporter.report(
                n * (100 if program == "tokens" else 1),
                1000 if program == "tokens" else 10,
                unit="token" if program == "tokens" else "step",
                phase="decode" if program == "tokens" else "optimize",
            )
    with UserTrainingCollector(r.directory, r.cfg, r.api) as collector:
        with sqlite3.connect(r.directory / "journal.sqlite3") as db:
            state = json.loads(db.execute("SELECT state FROM executions").fetchone()[0])
        collector.validate_source(state, 0, r.api.apis[0].pods[0])
        collector.collect()
        assert [x["state"] for x in collector.snapshot()["items"]] == ["Healthy", "Healthy"]

        def lost(token):
            def send(producer, body):
                send_factory(h)(token)(producer, body)
                raise OSError("ACK lost after commit")

            return send

        assert collector.deliver(r.http, lost) == 2
        assert len(sql(h, "SELECT * FROM control.progress_reports")) == 2
    with UserTrainingCollector(r.directory, r.cfg, r.api) as collector:
        result = collector_cycle(collector, r.http, send_factory(h))
        assert result["delivery_errors"] == 0, result
        assert len(sql(h, "SELECT * FROM control.progress_reports")) == 6
        view = progress(h, r)
        assert view["aggregation"] == "slowest-rank-phase"
        assert view["eta"]["reason"] == "estimated"
        assert all(x["latest"]["body"]["seq"] == 3 for x in view["ranks"])
        assert not view["affects_accounting"] and not view["affects_deadline"]
        for reporter in r.reporters:
            reporter.report(1, None, phase="evaluate", phase_revision=2, unit="sample")
        assert collector_cycle(collector, r.http, send_factory(h))["delivery_errors"] == 0
        assert progress(h, r)["eta"]["reason"] == "unknown-total"
        for reporter in r.reporters:
            reporter.close()
        result = collector_cycle(collector, r.http, send_factory(h))
        assert result["delivery_errors"] == 0, result
        assert all(x["lifecycle"] == "Retired" and x["pending"] == 0 for x in result["items"])
        assert all(row[0] is None for row in collector.c.execute("SELECT token FROM producers"))
        assert collector_cycle(collector, r.http, send_factory(h))["delivery_errors"] == 0
        assert len(sql(h, "SELECT * FROM control.progress_reports")) == 8
    assert tables(h) == before


@pytest.mark.parametrize("fault", ["pod", "boot", "producer", "rank", "epoch", "attempt", "source"])
def test_registration_identity_cannot_be_rebound(h, reporting, fault):
    r = reporting
    r.reporters[0].report(1, 9)
    with UserTrainingCollector(r.directory, r.cfg, r.api) as collector:
        collector.collect()
        row = collector.c.execute(
            "SELECT * FROM producers WHERE json_extract(identity,'$.rank')=0"
        ).fetchone()
        body = collector.registration(row)
        field = {
            "pod": "pod_uid",
            "boot": "boot_id",
            "producer": "id",
            "rank": "rank",
            "epoch": "epoch",
            "attempt": "attempt_id",
            "source": "source",
        }[fault]
        body[field] = (
            1
            if fault == "rank"
            else 2
            if fault == "epoch"
            else "local-spool"
            if fault == "source"
            else str(uuid4())
        )
        response = h.client.post(
            f"/api/v1/agents/{r.identity['agent_id']}/report-producers",
            json=body,
            headers={"Authorization": "Bearer " + (r.directory / "agent.token").read_text()},
        )
        assert response.status_code in (409, 422), response.text
    assert not sql(h, "SELECT * FROM control.report_producers")


@pytest.mark.parametrize(
    "fault", ["uid", "spec", "after-read", "truncated", "missing-prefix", "terminal-unsealed"]
)
def test_collector_rejects_unverified_or_incomplete_source(h, reporting, fault):
    r = reporting
    for reporter in r.reporters:
        reporter.report(1, 9)
    with UserTrainingCollector(r.directory, r.cfg, r.api) as collector:
        collector.collect()
        if fault == "uid":
            r.api.apis[0].pods[0]["metadata"]["uid"] = str(uuid4())
        elif fault == "spec":
            r.api.apis[0].pods[0]["spec"]["containers"][0]["image"] = "foreign"
        elif fault == "after-read":
            original = r.api.logs

            def logs(*args):
                text = original(*args)
                r.api.apis[0].pods[0]["spec"]["containers"][0]["image"] = "foreign"
                return text

            r.api.logs = logs
        elif fault == "truncated":
            r.api.logs = lambda *args: "x" * 262144
        elif fault == "missing-prefix":
            r.streams[0] = io.StringIO("")
        else:
            r.api.apis[0].finish(True)
        collector.collect()
        rows = collector.snapshot()["items"]
        assert next(x for x in rows if x["rank"] == 0)["state"] == "InvalidEvidence", rows
        assert collector.deliver(r.http, send_factory(h)) == 0
        assert progress(h, r)["eta"]["seconds"] is None
        assert not any(x["complete"] for x in rows)


def test_phase_mismatch_missing_rank_and_permission(h, reporting):
    r = reporting
    for n in range(3):
        r.reporters[0].report(n, 10)
    with UserTrainingCollector(r.directory, r.cfg, r.api) as collector:
        assert collector_cycle(collector, r.http, send_factory(h))["delivery_errors"] == 0
        assert progress(h, r)["eta"]["seconds"] is None
        for n in range(3):
            r.reporters[1].report(n, 10, phase="other")
        assert collector_cycle(collector, r.http, send_factory(h))["delivery_errors"] == 0
        assert progress(h, r)["eta"]["reason"] == "rank-phase-mismatch"
        response = h.client.get(
            f"/api/v1/user-workloads/{r.row['id']}/progress",
            headers={"Authorization": "Bearer invalid"},
        )
        assert response.status_code == 401


@pytest.mark.parametrize(
    "fault",
    [
        "regress",
        "phase",
        "seq",
        "identity",
        "unknown-field",
        "naive",
        "bool",
        "after-seal",
        "limit",
    ],
)
def test_user_sdk_and_spool_strict_and_durable(tmp_path, fault):
    stream = io.StringIO()
    reporter = Reporter(str(uuid4()), 0, str(uuid4()), stream=stream)
    first = reporter.report(1, 100)
    if fault == "after-seal":
        reporter.close()
        with pytest.raises(ValueError):
            reporter.report(2, 100)
        return
    if fault == "limit":
        for n in range(2, 65):
            reporter.report(n, 100)
        with pytest.raises(ValueError):
            reporter.report(65, 100)
        return
    second = reporter.report(2, 100)
    path = tmp_path / "spool.sqlite"
    with UserReportSpool(path, reporter.identity) as spool:
        spool.accept(first)
        spool.deliver(lambda p, b: {"producer_id": p, "stored_seq": b["seq"], "ack_seq": b["seq"]})
    with UserReportSpool(path, reporter.identity) as spool:
        assert spool.accept(first) is False
        changes = {
            "regress": {"completed": 0},
            "phase": {"phase": "eval"},
            "seq": {"seq": 3},
            "identity": {"rank": 1},
            "unknown-field": {"secret": "do-not-store"},
            "naive": {"observed_at": datetime.now().isoformat()},
            "bool": {"completed": True},
        }
        with pytest.raises(ValueError):
            spool.accept({**second, **changes[fault]})
        assert spool.pending() == []
        assert spool.accept(second)
        with pytest.raises(ValueError):
            spool.accept({**first, "completed": 0})
    expected, reports, sealed = frames(stream.getvalue(), first["attempt_id"], reporter.pod_uid, 0)
    assert expected == reporter.identity and reports == [first, second] and sealed is None
