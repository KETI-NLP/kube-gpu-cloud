# ruff: noqa: F811
import copy
import io
import json
import time
from urllib.error import URLError
from uuid import uuid4

import pytest
from conftest import query
from gpu_platform.adapters.agent_runtime import RoutedRuntime
from gpu_platform.application.worker import Worker
from gpu_platform_agent.cpu_journal import CpuJournal
from gpu_platform_agent.kubernetes_http import KubernetesError
from gpu_platform_agent.pod_reports import Collector, frames
from gpu_platform_sdk.spool import ReportSpool
from gpu_platform_sdk.wire import MARKER, WireReporter
from test_agent_transport import drive
from test_cpu_jobs import cpu, enroll  # noqa: F401
from test_ddp_jobs import ddp, ddp_spec  # noqa: F401


class LogAPI:
    def __init__(self, api):
        self.api = api
        self.text = {}
        self.error = False
        self.replace_after = False

    def request(self, method, path, body=None, *, patch=False):
        if method == "GET" and "/pods/" in path:
            return copy.deepcopy(
                next(
                    p
                    for a in self.api.apis
                    for p in a.pods
                    if p["metadata"]["name"] == path.rsplit("/", 1)[-1]
                )
            )
        return self.api.request(method, path, body, patch=patch)

    def logs(self, namespace, pod, container):
        if self.error:
            raise KubernetesError(503)
        result = self.text.get(pod, "")
        if self.replace_after:
            next(p for a in self.api.apis for p in a.pods if p["metadata"]["name"] == pod)[
                "metadata"
            ]["uid"] = str(uuid4())
        return result


@pytest.fixture
def podrun(h, submit, ddp):
    directory, identity, cfg, now, api, backend = ddp
    http = enroll(h, ddp)
    spec = ddp_spec(h)
    spec["template"]["version"] = 2
    response = submit(body=spec)
    assert response.status_code == 202, response.text
    wid = response.json()["workload_id"]
    worker = Worker(h.db.uow, RoutedRuntime(h.db.uow, h.runtime))
    now[0] = time.time_ns() // 1000000
    for a in api.apis:
        a.now = now[0]
    with CpuJournal(directory, backend, clock=lambda: now[0]) as journal:
        view = drive(h, worker, journal, http, wid, "Running")
        state = json.loads(journal.c.execute("SELECT state FROM executions").fetchone()[0])
    logs = LogAPI(api)
    for rank, a in enumerate(api.apis):
        pod = a.pods[0]
        pod["metadata"]["labels"] = copy.deepcopy(a.job["spec"]["template"]["metadata"]["labels"])
        pod["metadata"]["ownerReferences"][0]["kind"] = "Job"
        stream = io.StringIO()
        reporter = WireReporter(str(view["attempt_id"]), rank, pod["metadata"]["uid"], stream)
        for step in range(4):
            reporter.report(step, 3)
        logs.text[pod["metadata"]["name"]] = "native NCCL partial line" + stream.getvalue()
    return directory, cfg, logs, http, view, state, worker, ddp


def sender(h):
    def factory(token):
        def send(producer, body):
            r = h.client.post(
                f"/api/v1/report-producers/{producer}/reports",
                json=body,
                headers={"Authorization": "Bearer " + token},
            )
            if r.status_code != 200:
                raise URLError(r.text)
            return r.json()

        return send

    return factory


class Control:
    def __init__(self, http):
        self.http = http

    def request(self, path, body=None):
        r = self.http.raw(path, body)
        if r.status_code not in (200, 201):
            raise URLError(r.text)
        return r.json()


def test_actual_wire_to_spool_to_api_restart_lost_ack_and_revocation(h, podrun):
    directory, cfg, logs, http, view, _, _, _ = podrun
    initial = {
        t: query(h, f"SELECT * FROM control.{t}")
        for t in ("reservations", "ledger", "credit_holds")
    }
    with Collector(directory, cfg, logs) as collector:
        collector.collect()
        assert [r["pending"] for r in collector.snapshot()["items"]] == [4, 4]

        def lost(token):
            def send(producer, body):
                sender(h)(token)(producer, body)
                raise URLError("lost ACK")

            return send

        assert collector.deliver(Control(http), lost) == 2
        saved = [dict(r) for r in collector.c.execute("SELECT * FROM producers")]
    with Collector(directory, cfg, logs) as collector:
        collector.collect()
        assert collector.deliver(Control(http), sender(h)) == 0
        assert all(i["complete"] and i["pending"] == 0 for i in collector.snapshot()["items"])
        assert all(r["token"] is None for r in collector.c.execute("SELECT * FROM producers"))
        collector.collect()
        assert collector.deliver(Control(http), sender(h)) == 0
    assert len(query(h, "SELECT * FROM control.progress_reports")) == 8
    assert len(query(h, "SELECT * FROM control.report_revocations")) == 2
    for r in saved:
        response = h.client.post(
            f"/api/v1/report-producers/{r['id']}/reports",
            json=query(
                h,
                "SELECT body FROM control.progress_reports WHERE producer_id=%s LIMIT 1",
                (r["id"],),
            )[0]["body"],
            headers={"Authorization": "Bearer " + r["token"]},
        )
        assert response.status_code == 401
    result = h.client.get(f"/api/v1/workloads/{view['id']}/progress", headers=h.headers).json()
    assert result["progress"]["completed"] == 3 and result["eta"]["seconds"] == 0
    assert all(
        r["source"] == "kubernetes-pod-log-v1" and r["collection"]["body"]["state"] == "Complete"
        for r in result["ranks"]
    )
    assert all(query(h, f"SELECT * FROM control.{t}") == old for t, old in initial.items())


@pytest.mark.parametrize(
    "fault",
    [
        "logs",
        "pod",
        "owner",
        "node",
        "env",
        "scope",
        "gap",
        "conflict",
        "large",
        "capacity",
        "truncated",
    ],
)
def test_collection_fault_is_local_and_never_changes_execution(h, podrun, fault):
    directory, cfg, logs, http, view, _, _, ddp = podrun
    api = logs.api
    pod = api.apis[0].pods[0]
    name = pod["metadata"]["name"]
    before = (directory / "journal.sqlite3").read_bytes()
    max_bytes = 1 if fault == "capacity" else 32 * 1024 * 1024
    if fault == "logs":
        logs.error = True
    if fault == "pod":
        logs.replace_after = True
    if fault == "owner":
        pod["metadata"]["ownerReferences"][0]["uid"] = str(uuid4())
    if fault == "node":
        pod["spec"]["nodeName"] = "other"
    if fault == "env":
        pod["spec"]["containers"][0]["env"].append({"name": "SECRET", "value": "unexpected"})
    if fault == "scope":
        logs.text[name] = logs.text[name].replace(str(view["attempt_id"]), str(uuid4()))
    if fault == "gap":
        logs.text[name] = logs.text[name].split("\n", 2)[-1]
    if fault == "large":
        logs.text[name] = "x" * 262144
    if fault == "truncated":
        logs.text[name] = MARKER + '{"report":'
    if fault == "conflict":
        first = logs.text[name].split("\n")[1]
        logs.text[name] += "\n" + first + "\n"
    with Collector(directory, cfg, logs, max_bytes=max_bytes) as collector:
        if fault == "capacity":
            with pytest.raises(BufferError):
                collector.collect()
            assert collector.snapshot()["items"] == []
        else:
            collector.collect()
            first = next(i for i in collector.snapshot()["items"] if i["rank"] == 0)
            assert first["state"] in {"LogsUnavailable", "InvalidEvidence", "CapacityExceeded"}, (
                first
            )
    assert (directory / "journal.sqlite3").read_bytes() == before
    assert h.service.workload(h.token, view["id"])["phase"] == "Running"
    assert not query(h, "SELECT * FROM control.ledger")


def test_collector_health_is_distinct_from_report_staleness(h, podrun):
    directory, cfg, logs, http, view, _, _, _ = podrun
    # Keep an incomplete but valid first report; no synthetic completion/revocation.
    for name, text in list(logs.text.items()):
        logs.text[name] = "\n".join(text.split("\n")[:2]) + "\n"
    with Collector(directory, cfg, logs) as collector:
        collector.collect()
        assert collector.deliver(Control(http), sender(h)) == 0
        logs.error = True
        collector.collect()
        assert collector.deliver(Control(http), sender(h)) == 0
        result = h.client.get(f"/api/v1/workloads/{view['id']}/progress", headers=h.headers).json()
        assert result["eta"]["reason"] == "collector-unavailable"
        assert all(r["collection"]["body"]["state"] == "LogsUnavailable" for r in result["ranks"])
        row = collector.c.execute("SELECT * FROM producers LIMIT 1").fetchone()
        response = http.raw(
            "/report-producers/" + row["id"] + "/collection",
            {"seq": 100, "state": "Complete", "collected_seq": 4},
        )
        assert response.status_code == 409


def test_terminal_backlog_registration_uses_grant_time_and_current_epoch(h, podrun):
    directory, cfg, logs, http, view, _, worker, ddp = podrun
    with Collector(directory, cfg, logs) as collector:
        collector.collect()
    _, _, _, now, api, backend = ddp
    for a in api.apis:
        a.finish()
    now[0] += 2000
    with CpuJournal(directory, backend, clock=lambda: now[0]) as journal:
        drive(h, worker, journal, http, str(view["id"]), "Finished")
    # Buffered reports predate registration, but never the grant or their pinned Pod.
    with Collector(directory, cfg, logs) as collector:
        assert collector.deliver(Control(http), sender(h)) == 0
        assert all(i["complete"] for i in collector.snapshot()["items"])
    assert len(query(h, "SELECT * FROM control.progress_reports")) == 8
    assert h.service.workload(h.token, view["id"])["phase"] == "Finished"


def test_external_spool_detects_conflict_even_after_ack(tmp_path):
    attempt, pod = str(uuid4()), str(uuid4())
    stream = io.StringIO()
    reporter = WireReporter(attempt, 0, pod, stream)
    body = reporter.report(0, 3)
    identity, _ = frames(stream.getvalue(), attempt, pod, 0)
    with ReportSpool(tmp_path / "spool", identity) as spool:
        assert spool.accept(body)
        spool.deliver(lambda p, b: {"producer_id": p, "stored_seq": b["seq"], "ack_seq": b["seq"]})
        assert not spool.accept(body)
        with pytest.raises(ValueError):
            spool.accept({**body, "completed": 1})
        assert not spool.pending()


def test_version_two_requires_capable_agent(h, submit, ddp):
    directory, identity, *_ = ddp
    identity.pop("report_profile")
    enroll(h, ddp)
    spec = ddp_spec(h)
    spec["template"]["version"] = 2
    result = submit(body=spec)
    assert (
        result.status_code == 422 and result.json()["error"]["code"] == "ReportProfileUnavailable"
    )


def test_version_one_manifest_and_program_remain_unchanged(ddp):
    from gpu_platform_agent.ddp_training import command
    from test_ddp_jobs import DDP

    _, _, cfg, _, _, backend = ddp
    attempt = str(uuid4())
    original = backend.manifest(attempt, DDP, 60)
    assert original == backend.manifest(attempt, DDP, 60, reporting=False)
    for rank, body in enumerate(original["ranks"]):
        container = body["spec"]["template"]["spec"]["containers"][0]
        assert "env" not in container
        assert container["command"][-1] == command(
            rank, f"tcp://gp-{attempt}-rdzv.{cfg['namespace']}.svc:29500", 0
        )
    modern = backend.manifest(attempt, DDP, 60, reporting=True)
    assert modern["report_profile"] == "pod-log-v1"
    assert (
        modern["ranks"][0]["metadata"]["annotations"]
        != original["ranks"][0]["metadata"]["annotations"]
    )


def test_collection_status_replay_conflict_and_scoped_revocation(h, podrun):
    directory, cfg, logs, http, _, _, _, _ = podrun
    # Keep the source active at the initial report so revocation is explicit below.
    for name, value in logs.text.items():
        logs.text[name] = value[: value.find(MARKER, value.find(MARKER) + len(MARKER))]
    with Collector(directory, cfg, logs) as collector:
        collector.collect()
        assert collector.deliver(Control(http), sender(h)) == 0
        row = dict(collector.c.execute("SELECT * FROM producers LIMIT 1").fetchone())
    path = f"/report-producers/{row['id']}/collection"
    body = {"seq": row["status_seq"], "state": "Healthy", "collected_seq": 1}
    old = query(
        h, "SELECT * FROM control.report_collection_status WHERE producer_id=%s", (row["id"],)
    )
    assert http.raw(path, body).status_code == 200
    assert (
        query(
            h, "SELECT * FROM control.report_collection_status WHERE producer_id=%s", (row["id"],)
        )
        == old
    )
    assert http.raw(path, {**body, "state": "LogsUnavailable"}).status_code == 409
    url = f"/api/v1/agents/{http.identity['agent_id']}/report-producers/{row['id']}:revoke"
    for token in (h.token, row["token"]):
        assert (
            h.client.post(url, json={}, headers={"Authorization": "Bearer " + token}).status_code
            == 401
        )
    assert http.raw(f"/report-producers/{row['id']}:revoke", {}).status_code == 200
    assert http.raw(f"/report-producers/{row['id']}:revoke", {}).status_code == 200
    assert (
        len(query(h, "SELECT * FROM control.report_revocations WHERE producer_id=%s", (row["id"],)))
        == 1
    )


def test_server_enforces_pod_source_fixed_progress(h, podrun):
    directory, cfg, logs, http, _, _, _, _ = podrun
    with Collector(directory, cfg, logs) as collector:
        collector.collect()

        def offline(token):
            def send(producer, body):
                raise URLError("offline")

            return send

        assert collector.deliver(Control(http), offline) == 2
        row = dict(collector.c.execute("SELECT * FROM producers LIMIT 1").fetchone())
        identity = json.loads(row["identity"])
        with ReportSpool(collector.root / (row["id"] + ".sqlite"), identity) as spool:
            report = spool.pending()[0]
    for changed in ({"total": 4}, {"phase": "other"}, {"completed": 1}, {"phase_revision": 2}):
        r = h.client.post(
            f"/api/v1/report-producers/{row['id']}/reports",
            json={**report, **changed},
            headers={"Authorization": "Bearer " + row["token"]},
        )
        assert r.status_code == 409, r.text
    assert not query(h, "SELECT * FROM control.progress_reports")


def test_completed_peer_revocation_does_not_disable_rank_zero_estimate(h, podrun):
    directory, cfg, logs, http, view, _, _, _ = podrun
    name = logs.api.apis[0].pods[0]["metadata"]["name"]
    text = logs.text[name]
    start = -1
    for _ in range(4):
        start = text.find(MARKER, start + 1)
    logs.text[name] = text[:start]  # rank0 still at step2; rank1 completes and revokes
    with Collector(directory, cfg, logs) as collector:
        collector.collect()
        assert collector.deliver(Control(http), sender(h)) == 0
    progress = h.client.get(f"/api/v1/workloads/{view['id']}/progress", headers=h.headers).json()
    assert progress["ranks"][1]["health"] == "revoked"
    assert progress["ranks"][1]["collection"]["body"]["state"] == "Complete"
    assert progress["eta"]["reason"] != "report-credential-revoked"
