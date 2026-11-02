"""Volcano checkpoint/report/restore integration; synthetic API, real SQL transactions."""

# ruff: noqa: F811
import json
import time
from uuid import uuid4

import pytest
from conftest import query
from gpu_platform.adapters.agent_runtime import RoutedRuntime
from gpu_platform.application.worker import Worker
from gpu_platform_agent.checkpoint_collector import collect
from gpu_platform_agent.cpu_journal import CpuJournal
from gpu_platform_agent.journal import ProtocolError
from gpu_platform_agent.pod_reports import Collector
from gpu_platform_agent.volcano_jobs import VolcanoJobs
from test_agent_transport import drive
from test_checkpoint_reporting import add_reports
from test_checkpoints import checkpoint_run, publish, resume  # noqa: F401
from test_checkpoints import (
    test_central_commit_checks_all_pins_and_immutable_manifest as commit_check,
)
from test_checkpoints import test_checkpoint_acl_current_permissions_and_rollback as acl_check
from test_checkpoints import test_collector_rejects_incomplete_or_replaced_source as source_check
from test_checkpoints import test_commit_resume_lineage_time_and_replay as resume_check
from test_cpu_jobs import cpu, enroll  # noqa: F401
from test_ddp_jobs import ddp  # noqa: F401
from test_pod_reports import Control, sender
from test_volcano_jobs import spec, volcano  # noqa: F401


@pytest.mark.parametrize("checkpoint_run", ["volcano"], indirect=True)
def test_save_complete_resume_acl_and_budget(h, checkpoint_run):
    resume_check(h, checkpoint_run)


@pytest.mark.parametrize("checkpoint_run", ["volcano"], indirect=True)
def test_acl_revocation_audit_rollback(h, checkpoint_run):
    acl_check(h, checkpoint_run)


@pytest.mark.parametrize("checkpoint_run", ["volcano"], indirect=True)
@pytest.mark.parametrize(
    "fault",
    ["volume", "claim", "pod", "missing-receipt", "other-rank", "different-manifest", "partial"],
)
def test_source_fail_closed(h, checkpoint_run, fault):
    source_check(h, checkpoint_run, fault)


@pytest.mark.parametrize("checkpoint_run", ["volcano"], indirect=True)
@pytest.mark.parametrize(
    "fault", ["foreign", "missing-rank", "binding", "receipt", "changed-complete"]
)
def test_commit_fail_closed(h, checkpoint_run, fault):
    commit_check(h, checkpoint_run, fault)


def test_unregistered_agent_cannot_use_checkpoint(h, volcano, submit):
    enroll(h, volcano)
    body = spec(h)
    body["template"]["version"] = 3
    body["checkpoint"] = {"mode": "save"}
    result = submit(body=body)
    assert result.status_code == 422 and result.json()["error"]["code"] == "CheckpointUnavailable"
    assert not query(h, "SELECT * FROM control.reservations")


@pytest.mark.parametrize("checkpoint_run", ["volcano"], indirect=True)
@pytest.mark.parametrize(
    "fault",
    ["root", "queue", "job-owner", "pod-owner", "group-name", "pvc-deleting", "pv-deleting"],
)
def test_full_volcano_source_graph_is_read_only_and_pinned(h, checkpoint_run, fault):
    directory, cfg, api, _, view, _ = checkpoint_run
    before = (directory / "journal.sqlite3").read_bytes()
    if fault == "root":
        api.api.group["metadata"]["uid"] = str(uuid4())
    elif fault == "queue":
        api.api.queue["metadata"]["uid"] = str(uuid4())
    elif fault == "job-owner":
        api.api.apis[0].job["metadata"]["ownerReferences"][0]["uid"] = str(uuid4())
    elif fault == "pod-owner":
        api.api.apis[0].pods[0]["metadata"]["ownerReferences"].append({"uid": str(uuid4())})
    elif fault == "group-name":
        api.api.apis[0].pods[0]["metadata"]["annotations"]["scheduling.k8s.io/group-name"] = "other"
    else:
        key = next(
            p
            for p in api.objects
            if ("persistentvolumeclaims" if fault == "pvc-deleting" else "persistentvolumes") in p
        )
        api.objects[key]["metadata"]["deletionTimestamp"] = "now"
    with pytest.raises(ProtocolError):
        collect(directory, cfg, api, str(view["attempt_id"]))
    assert (directory / "journal.sqlite3").read_bytes() == before


@pytest.mark.parametrize("checkpoint_run", ["volcano"], indirect=True)
def test_report_ack_restart_and_restore_new_grant(h, checkpoint_run):
    directory, cfg, api, http, parent, _ = checkpoint_run
    before = {t: query(h, f"SELECT * FROM control.{t}") for t in ("ledger", "reservations")}
    add_reports(api, parent["attempt_id"], "save")
    # Collection must still work after the Queue closes to new scheduling.
    api.api.queue["status"]["state"] = "Closed"
    with Collector(directory, cfg, api) as collector:
        collector.collect()
        assert all(i["collected_seq"] == 3 for i in collector.snapshot()["items"])
    with Collector(directory, cfg, api) as collector:
        assert collector.deliver(Control(http), sender(h)) == 0
        assert all(i["complete"] for i in collector.snapshot()["items"])
    assert len(query(h, "SELECT * FROM control.progress_reports")) == 6
    assert all(query(h, f"SELECT * FROM control.{t}") == v for t, v in before.items())
    _, cp = publish(h, checkpoint_run)
    backend = VolcanoJobs(api, cfg)
    with CpuJournal(directory, backend) as journal:
        journal.cleanup(str(parent["attempt_id"]))
    api.api.queue["status"]["state"] = "Open"
    child_response = resume(h, parent, cp["id"])
    assert child_response.status_code == 202, child_response.text
    child = child_response.json()
    worker = Worker(h.db.uow, RoutedRuntime(h.db.uow, h.runtime))
    now = [time.time_ns() // 1000000]
    for part in api.api.apis:
        part.now = now[0]
    with CpuJournal(directory, backend, clock=lambda: now[0]) as journal:
        view = drive(h, worker, journal, http, child["workload_id"], "Running")
        rows = journal.c.execute(
            "SELECT state FROM executions WHERE attempt_id=?", (str(view["attempt_id"]),)
        ).fetchone()
        state = json.loads(rows[0])
        assert state["manifest"]["checkpoint"]["restore"] == cp["body"]["manifest"]
        for job in state["manifest"]["ranks"]:
            pod = job["spec"]["template"]["spec"]
            assert pod["volumes"][-1]["persistentVolumeClaim"]["readOnly"]
            assert pod["containers"][0]["volumeMounts"][-1]["readOnly"]
        deadline = state["deadline_ms"]
    for part in api.api.apis:
        api.text[part.pods[0]["metadata"]["name"]] = ""
    add_reports(api, view["attempt_id"], "restore")
    with Collector(directory, cfg, api) as collector:
        collector.collect()
        assert collector.deliver(Control(http), sender(h)) == 0
    progress = h.client.get(f"/api/v1/workloads/{view['id']}/progress", headers=h.headers).json()
    assert progress["execution_progress"]["baseline_step"] == 2
    assert progress["execution_progress"]["completed_this_attempt"] == 4
    for part in api.api.apis:
        part.finish()
    now[0] += 2000
    with CpuJournal(directory, VolcanoJobs(api, cfg), clock=lambda: now[0]) as journal:
        end = drive(h, worker, journal, http, child["workload_id"], "Finished")
        final = json.loads(
            journal.c.execute(
                "SELECT state FROM executions WHERE attempt_id=?", (str(view["attempt_id"]),)
            ).fetchone()[0]
        )
        assert final["deadline_ms"] == deadline and end["release_state"] == "ReleaseVerified"
    grants = query(h, "SELECT attempt_id,remaining_ms FROM control.grants ORDER BY created_at")
    assert len(grants) == 2 and grants[1]["attempt_id"] != grants[0]["attempt_id"]
    assert (
        grants[1]["remaining_ms"]
        == parent["spec"]["limits"]["max_allocated_ms"] - parent["time"]["consumed_ms"]
    )

    holds = query(
        h,
        "SELECT attempt_id,state,initial_microcredits,finalized_microcredits FROM control.credit_holds ORDER BY initial_microcredits DESC",
    )
    assert len(holds) == 2 and all(row["state"] == "Released" for row in holds)
    # Each new grant funds a fresh 30s start window; resume only reduces runtime.
    assert [row["initial_microcredits"] for row in holds] == [240000, 238000]
    for row in holds:
        billed = query(
            h,
            "SELECT coalesce(sum(gpu_ms),0) AS n FROM control.ledger WHERE attempt_id=%s",
            (row["attempt_id"],),
        )[0]["n"]
        assert row["finalized_microcredits"] == billed
    assert all(
        q["reserved_gpu"] == q["reserved_cpu"] == q["reserved_memory"] == 0
        for q in query(h, "SELECT * FROM control.quota_buckets")
    )
