# ruff: noqa: F811
import copy
import hashlib
import secrets
import time
from concurrent.futures import ThreadPoolExecutor
from datetime import UTC, datetime, timedelta
from uuid import UUID, uuid4

import pytest
from conftest import query
from gpu_platform.adapters.agent_runtime import RoutedRuntime
from gpu_platform.application.worker import Worker
from gpu_platform.domain.reporting import estimate
from gpu_platform_agent.cpu_journal import CpuJournal
from gpu_platform_sdk import ReportSpool
from test_agent_transport import drive
from test_cpu_jobs import cpu, enroll  # noqa: F401
from test_credit_management import headers
from test_ddp_jobs import ddp, ddp_spec  # noqa: F401


@pytest.fixture
def reporting(h, submit, ddp):
    directory, identity, cfg, now, api, backend = ddp
    http = enroll(h, ddp)
    item = submit(body=ddp_spec(h)).json()
    worker = Worker(h.db.uow, RoutedRuntime(h.db.uow, h.runtime))
    now[0] = time.time_ns() // 1000000
    for a in api.apis:
        a.now = now[0]
    with CpuJournal(directory, backend, clock=lambda: now[0]) as journal:
        drive(h, worker, journal, http, item["workload_id"], "Running")
    wid = item["workload_id"]
    w = h.service.workload(h.token, UUID(wid))
    report_token = secrets.token_urlsafe(32)
    values = {
        "id": str(uuid4()),
        "attempt_id": str(w["attempt_id"]),
        "epoch": 1,
        "rank": 0,
        "pod_uid": api.apis[0].pods[0]["metadata"]["uid"],
        "boot_id": str(uuid4()),
        "token_digest": hashlib.sha256(report_token.encode()).hexdigest(),
    }
    agent_headers = {"Authorization": "Bearer " + (directory / "agent.token").read_text().strip()}
    response = h.client.post(
        f"/api/v1/agents/{identity['agent_id']}/report-producers",
        json=values,
        headers=agent_headers,
    )
    assert response.status_code == 201, response.text
    spool_identity = {
        "producer_id": values["id"],
        "attempt_id": values["attempt_id"],
        "epoch": 1,
        "rank": 0,
        "producer_boot_id": values["boot_id"],
    }
    return wid, values, spool_identity, report_token, identity, agent_headers


def send(h, reporting, body):
    return h.client.post(
        f"/api/v1/report-producers/{reporting[1]['id']}/reports",
        json=body,
        headers={"Authorization": "Bearer " + reporting[3]},
    )


def test_sdk_restart_lost_ack_idempotency_and_progress_acl(h, reporting, tmp_path):
    wid, values, identity, _, _, _ = reporting
    before = {
        t: query(h, f"SELECT * FROM control.{t}")
        for t in ("reservations", "grants", "ledger", "credit_holds")
    }
    path = tmp_path / "reports.sqlite"
    with ReportSpool(path, identity) as spool:
        first = spool.report(1, 10)

        def lost_ack(producer, body):
            assert send(h, reporting, body).status_code == 200
            raise OSError("lost ACK")

        with pytest.raises(OSError):
            spool.deliver(lost_ack)
        assert len(spool.pending()) == 1
    with ReportSpool(path, identity) as spool:
        assert spool.deliver(lambda producer, body: send(h, reporting, body).json()) == 1
        second = spool.report(2, 10)
        assert second["seq"] == 2
        assert spool.deliver(lambda producer, body: send(h, reporting, body).json()) == 1
        assert spool.pending() == []
    response = send(h, reporting, first)
    assert response.status_code == 200 and response.json()["ack_seq"] == 2
    with ThreadPoolExecutor(max_workers=4) as pool:
        assert all(
            r.status_code == 200 for r in pool.map(lambda _: send(h, reporting, second), range(8))
        )
    view = h.client.get(f"/api/v1/workloads/{wid}/progress", headers=h.headers).json()
    assert view["progress"]["completed"] == 2 and view["aggregation"] == "rank-0-global"
    assert view["eta"]["reason"] == "insufficient-samples"
    assert view["ranks"][1]["health"] == "missing"
    assert not view["affects_accounting"] and not view["affects_deadline"]
    page = h.client.get(f"/api/v1/workloads/{wid}/reports?limit=1", headers=h.headers).json()
    assert page["next_after_seq"] == 1 and len(page["items"]) == 1
    assert len(query(h, "SELECT * FROM control.progress_reports")) == 2
    assert all(query(h, f"SELECT * FROM control.{t}") == v for t, v in before.items())
    # Scoped report credentials grant no user/agent API access.
    assert (
        h.client.get("/api/v1/me", headers={"Authorization": "Bearer " + reporting[3]}).status_code
        == 401
    )
    assert (
        h.client.get(
            f"/api/v1/workloads/{wid}/progress", headers={"Authorization": "Bearer invalid"}
        ).status_code
        == 401
    )


@pytest.mark.parametrize(
    "fault",
    [
        "scope",
        "boot",
        "rank",
        "epoch",
        "gap",
        "future",
        "conflict",
        "regression",
        "phase",
        "boolean",
        "disabled",
        "wrong-token",
    ],
)
def test_reports_reject_bad_scope_sequence_or_authority(h, reporting, tmp_path, fault):
    with ReportSpool(tmp_path / "spool", reporting[2]) as spool:
        first = spool.report(2, 10)
        assert send(h, reporting, first).status_code == 200
        body = spool.report(3, 10)
    if fault == "scope":
        body["attempt_id"] = str(uuid4())
    if fault == "boot":
        body["producer_boot_id"] = str(uuid4())
    if fault == "rank":
        body["rank"] = 1
    if fault == "epoch":
        body["epoch"] = 2
    if fault == "gap":
        body["seq"] = 3
    if fault == "future":
        body["observed_at"] = (datetime.now(UTC) + timedelta(hours=1)).isoformat()
    if fault == "conflict":
        body["seq"] = 1
    if fault == "regression":
        body["completed"] = 1
    if fault == "phase":
        body["phase"] = "eval"
    if fault == "boolean":
        body["completed"] = True
    if fault == "disabled":
        assert (
            h.client.patch(
                f"/api/v1/agents/{reporting[4]['agent_id']}",
                json={"disabled": True, "reason": "revoke reports too"},
                headers=headers(h, "disable", 1),
            ).status_code
            == 200
        )
    if fault == "wrong-token":
        reporting = (*reporting[:3], "wrong", *reporting[4:])
    response = send(h, reporting, body)
    assert response.status_code in (401, 409, 422), response.text
    assert len(query(h, "SELECT * FROM control.progress_reports")) == 1


def test_phase_transition_and_rank_one_do_not_sum_global_progress(h, reporting, tmp_path):
    values = copy.deepcopy(reporting[1])
    values.update(id=str(uuid4()), rank=1, boot_id=str(uuid4()))
    pins = query(h, "SELECT body FROM control.attempt_group_pins")[0]["body"]
    values["pod_uid"] = pins["ranks"][1]["pod_uids"][0]
    r = h.client.post(
        f"/api/v1/agents/{reporting[4]['agent_id']}/report-producers",
        json=values,
        headers=reporting[5],
    )
    assert r.status_code == 201, r.text
    identity = {
        **reporting[2],
        "producer_id": values["id"],
        "rank": 1,
        "producer_boot_id": values["boot_id"],
    }
    with ReportSpool(tmp_path / "r1", identity) as spool:
        body = spool.report(100, 200)
        assert send(h, (reporting[0], values, identity, *reporting[3:]), body).status_code == 200
    with ReportSpool(tmp_path / "r0", reporting[2]) as spool:
        assert send(h, reporting, spool.report(5, 10)).status_code == 200
        assert (
            send(h, reporting, spool.report(0, 3, phase="eval", phase_revision=2)).status_code
            == 200
        )
    view = h.client.get(f"/api/v1/workloads/{reporting[0]}/progress", headers=h.headers).json()
    assert view["progress"]["completed"] == 0 and view["progress"]["phase"] == "eval"
    assert len(view["ranks"]) == 2 and view["eta"]["reason"] == "insufficient-samples"


def test_eta_window_unknown_stale_and_positive_rate():
    now = datetime.now(UTC)
    rows = [
        {
            "body": {
                "observed_at": (now - timedelta(seconds=10 - i * 5)).isoformat(),
                "completed": i * 10,
                "total": 100,
                "phase": "train",
                "phase_revision": 1,
                "unit": "step",
            }
        }
        for i in range(3)
    ]
    assert estimate(rows, now)["seconds"] == 40
    assert estimate(rows, now + timedelta(seconds=31))["reason"] == "stale-report"
    assert estimate(rows, now, False)["reason"] == "attempt-inactive"
    rows[-1]["body"]["total"] = None
    assert estimate(rows, now)["reason"] == "unknown-total"
    rows[-1]["body"]["total"] = 100
    rows[-1]["body"]["phase_revision"] = 2
    assert estimate(rows, now)["reason"] == "insufficient-samples"


def test_spool_bounds_identity_and_ack_do_not_drop_unsent(tmp_path):
    identity = {
        "producer_id": str(uuid4()),
        "attempt_id": str(uuid4()),
        "epoch": 1,
        "rank": 0,
        "producer_boot_id": str(uuid4()),
    }
    path = tmp_path / "spool"
    with ReportSpool(path, identity, max_bytes=1) as spool:
        with pytest.raises(BufferError):
            spool.report(0, 10)
        assert spool.pending() == []
    with ReportSpool(path, identity) as spool:
        first = spool.report(0, 10)
        spool.report(1, 10)
        assert first["seq"] == 1

        def invalid_ack(producer, body):
            return {"producer_id": str(uuid4()), "ack_seq": 999, "stored_seq": body["seq"]}

        with pytest.raises(ValueError):
            spool.deliver(invalid_ack)
        assert len(spool.pending()) == 2
        spool.deliver(
            lambda producer, body: {
                "producer_id": producer,
                "ack_seq": 999,
                "stored_seq": body["seq"],
            },
            limit=1,
        )
        assert [r["seq"] for r in spool.pending()] == [2]
    with pytest.raises(ValueError):
        ReportSpool(path, {**identity, "rank": 1})


@pytest.mark.parametrize("fault", ["wrong-pod", "wrong-agent-token", "reboot", "rank-swap"])
def test_producer_registration_is_pod_bound_and_replay_safe(h, reporting, fault):
    values = copy.deepcopy(reporting[1])
    agent_headers = reporting[5]
    path = f"/api/v1/agents/{reporting[4]['agent_id']}/report-producers"
    assert h.client.post(path, json=values, headers=agent_headers).status_code == 201
    if fault == "wrong-pod":
        values["pod_uid"] = str(uuid4())
    if fault == "wrong-agent-token":
        agent_headers = h.headers
    if fault == "reboot":
        values["boot_id"] = str(uuid4())
    if fault == "rank-swap":
        values["rank"] = 1
    response = h.client.post(path, json=values, headers=agent_headers)
    assert response.status_code in (401, 409), response.text
    assert len(query(h, "SELECT * FROM control.report_producers")) == 1


@pytest.mark.parametrize("fault", ["scope", "service", "job", "pod"])
def test_group_references_cannot_be_replaced_by_later_agent_observations(h, reporting, fault):
    old = query(h, "SELECT * FROM control.agent_observations ORDER BY seq DESC LIMIT 1")[0]
    group = old["result"]["group"]
    if fault == "scope":
        group["scope"]["ranks"][1]["node_uid"] = str(uuid4())
    if fault == "service":
        group["service_uid"] = str(uuid4())
    if fault == "job":
        group["ranks"][1]["job_uid"] = str(uuid4())
    if fault == "pod":
        group["ranks"][1]["pod_uids"] = [str(uuid4())]
    body = {
        "schema_version": 1,
        "source_id": reporting[4]["source_id"],
        "seq": old["seq"] + 1,
        "command_id": str(old["command_id"]),
        "result": old["result"],
    }
    response = h.client.post(
        f"/api/v1/agents/{reporting[4]['agent_id']}/observations", json=body, headers=reporting[5]
    )
    assert response.status_code == 409, response.text
    assert response.json()["error"]["code"] == "GroupIdentityConflict"


@pytest.mark.parametrize(
    "url",
    [
        "https://example.com",
        "http://example.com",
        "http://localhost/path",
        "http://user:pass@localhost",
        "http://localhost?x=1",
    ],
)
def test_local_report_relay_rejects_credential_routing_outside_loopback(url):
    from gpu_platform_agent.journal import ProtocolError
    from gpu_platform_agent.report_relay import ReportTransport

    with pytest.raises(ProtocolError):
        ReportTransport(url, "scoped-report-token")
