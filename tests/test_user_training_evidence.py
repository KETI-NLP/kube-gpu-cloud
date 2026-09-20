"""Authenticated training observation identities, all-rank proof and replay boundaries."""

import copy
from uuid import uuid4

import pytest
from gpu_platform.adapters.agent_runtime import RoutedRuntime
from gpu_platform.application.worker import Worker
from gpu_platform_agent.cpu_journal import CpuJournal
from test_user_cpu_execution import start
from test_user_submissions import create, sql
from test_user_training_execution import training_execution as training_execution
from test_user_training_jobs import training as training


def observation(h, r, body):
    return h.client.post(
        f"/api/v1/agents/{r.identity['agent_id']}/observations",
        headers={"Authorization": "Bearer " + (r.directory / "agent.token").read_text()},
        json=body,
    )


def pending(h, r):
    row = create(h, r.spec).json()
    result = start(h, row)
    assert result.status_code == 200, result.text
    Worker(h.db.uow, RoutedRuntime(h.db.uow, h.runtime)).once()
    with CpuJournal(r.directory, r.backend, clock=lambda: r.now[0]) as journal:
        journal.apply_batch(r.http.request("/commands")["items"])
        return journal.pending()


def test_out_of_order_observations_fill_ack_gap_and_duplicate_old_snapshot_is_safe(
    h, training_execution
):
    r = training_execution
    first, running = pending(h, r)
    response = observation(h, r, running)
    assert response.status_code == 200 and response.json()["ack_seq"] == 0, response.text
    response = observation(h, r, first)
    assert response.status_code == 200 and response.json()["ack_seq"] == 2, response.text
    assert observation(h, r, first).json()["ack_seq"] == 2
    assert observation(h, r, running).json()["ack_seq"] == 2
    assert sql(h, "SELECT count(*) FROM control.user_training_pins") == [(1,)]
    assert sql(h, "SELECT count(*) FROM control.execution_objects") == [(4,)]
    assert sql(h, "SELECT count(*) FROM control.agent_observations") == [(2,)]
    running["result"]["allocations"][0]["gpu"] += 1
    response = observation(h, r, running)
    assert response.status_code == 409 and response.json()["error"]["code"] == "ObservationConflict"


@pytest.mark.parametrize(
    "fault",
    [
        "namespace",
        "attempt",
        "config",
        "compiled",
        "revision",
        "policy",
        "job-uid",
        "pod-uid",
        "group-uid",
        "network-uid",
        "service-uid",
        "duplicate-pod",
        "gpu",
        "cpu",
        "memory",
        "unknown-allocation",
        "release-running",
        "release-rank",
        "false-nonexecution",
        "missing-group",
        "legacy-group",
        "single-execution",
        "missing-parent",
    ],
)
def test_conflicting_or_incomplete_training_evidence_is_atomic(h, training_execution, fault):
    r = training_execution
    first, running = pending(h, r)
    assert observation(h, r, first).status_code == 200
    assert observation(h, r, running).status_code == 200
    before = {
        table: sql(h, f"SELECT to_jsonb(t) FROM control.{table} t")
        for table in (
            "user_training_pins",
            "execution_objects",
            "agent_observations",
            "credit_holds",
            "reservations",
            "ledger",
        )
    }
    body = copy.deepcopy(running)
    body["seq"] = 3
    result, group = body["result"], body["result"]["group"]
    if fault in {"namespace", "attempt"}:
        group["namespace_uid" if fault == "namespace" else "attempt_id"] = str(uuid4())
    elif fault in {"config", "compiled", "revision", "policy"}:
        group[
            {
                "config": "configuration_sha256",
                "compiled": "compiled_sha256",
                "revision": "revision_sha256",
                "policy": "policy_sha256",
            }[fault]
        ] = "0" * 64
    elif fault in {"job-uid", "pod-uid"}:
        rank = group["ranks"][1]
        rank["job_uid"] = str(uuid4()) if fault == "job-uid" else rank["job_uid"]
        if fault == "pod-uid":
            rank["pod_uids"] = [str(uuid4())]
    elif fault in {"group-uid", "network-uid", "service-uid"}:
        group[
            {
                "group-uid": "podgroup_uid",
                "network-uid": "network_uid",
                "service-uid": "service_uid",
            }[fault]
        ] = str(uuid4())
    elif fault == "duplicate-pod":
        group["ranks"][1]["pod_uids"] = group["ranks"][0]["pod_uids"]
    elif fault in {"gpu", "cpu", "memory"}:
        result["allocations"][0][fault] += 1
    elif fault == "unknown-allocation":
        result["allocations"][0]["id"] = str(uuid4())
    elif fault == "release-running":
        result["release_verified"] = True
        for rank in group["ranks"]:
            rank["release_verified"] = True
    elif fault == "release-rank":
        result["release_verified"] = True
        group["ranks"][0]["release_verified"] = True
    elif fault == "false-nonexecution":
        group["ranks"][0]["nonexecution_pod_uids"] = group["ranks"][0]["pod_uids"]
    elif fault == "missing-group":
        result["group"] = None
        result["allocations"] = []
    elif fault == "legacy-group":
        group["contract"] = "ddp-volcano-smoke-v1"
    elif fault == "single-execution":
        result["execution"] = {
            "namespace_uid": group["namespace_uid"],
            "job_uid": group["ranks"][0]["job_uid"],
            "pod_uids": group["ranks"][0]["pod_uids"],
        }
    else:
        # A new unpinned attempt cannot claim a rank before a shared parent identity.
        result["release_verified"] = True
        group["podgroup_uid"] = None
        for rank in group["ranks"]:
            rank.update(job_uid=None, pod_uids=[], release_verified=True, never_started=True)
        result["allocations"] = []
    response = observation(h, r, body)
    assert response.status_code in {409, 422}, response.text
    for table, rows in before.items():
        assert sql(h, f"SELECT to_jsonb(t) FROM control.{table} t") == rows, table


def test_fresh_unknown_parent_graph_is_rejected_without_pinning(h, training_execution):
    r = training_execution
    first, running = pending(h, r)
    group = running["result"]["group"]
    group["service_uid"] = None
    response = observation(h, r, running)
    assert response.status_code == 409, response.text
    assert not sql(h, "SELECT * FROM control.user_training_pins")
    assert not sql(h, "SELECT * FROM control.agent_observations")


@pytest.mark.parametrize(
    "mutation",
    [
        "UPDATE control.user_training_pins SET body=jsonb_set(body,'{compiled_sha256}','\"changed\"')",
        "UPDATE control.user_training_pins SET body=jsonb_set(body,'{ranks,0,job_uid}','null')",
        "UPDATE control.user_training_pins SET body=jsonb_set(body,'{ranks,1,pod_uids}','[]')",
        "UPDATE control.user_training_pins SET body=jsonb_set(body,'{podgroup_uid}','null')",
        "DELETE FROM control.user_training_pins",
        "UPDATE control.attempts SET agent_id=NULL",
        "UPDATE control.agents SET routing=NULL",
    ],
)
def test_training_database_identity_and_history_cannot_be_rebound(h, training_execution, mutation):
    import psycopg

    r = training_execution
    for body in pending(h, r):
        assert observation(h, r, body).status_code == 200
    before = sql(h, "SELECT body FROM control.user_training_pins")
    with pytest.raises(psycopg.errors.RaiseException), psycopg.connect(h.dsn) as c:
        c.execute(mutation)
    assert sql(h, "SELECT body FROM control.user_training_pins") == before


@pytest.mark.parametrize("fault", ["deny-execution", "rewrite-start"])
def test_received_execution_cannot_be_erased_before_worker_accounting(h, training_execution, fault):
    from gpu_platform_agent.journal import iso

    r = training_execution
    first, running = pending(h, r)
    assert observation(h, r, first).status_code == 200
    assert observation(h, r, running).status_code == 200
    assert not sql(h, "SELECT * FROM control.usage_intervals")
    before = sql(h, "SELECT body FROM control.user_training_pins")
    changed = copy.deepcopy(running)
    changed["seq"] += 1
    if fault == "deny-execution":
        changed["result"].update(allocations=[], release_verified=True)
        for rank in changed["result"]["group"]["ranks"]:
            rank.update(release_verified=True, nonexecution_pod_uids=rank["pod_uids"])
    else:
        changed["result"]["allocations"][0]["started_at"] = iso(r.now[0] - 1000)
    response = observation(h, r, changed)
    assert response.status_code == 409, response.text
    assert sql(h, "SELECT count(*) FROM control.agent_observations") == [(2,)]
    assert sql(h, "SELECT body FROM control.user_training_pins") == before
    assert sql(h, "SELECT state FROM control.credit_holds")[0][0] != "Released"
