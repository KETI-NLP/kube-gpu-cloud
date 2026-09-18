"""Fault harness boundaries and actual executor journal behavior, with a fake API."""

# ruff: noqa: F811
import copy
import json
import sys
from pathlib import Path
from uuid import uuid4

import pytest
from gpu_platform_agent.cpu_journal import CpuJournal
from gpu_platform_agent.volcano_jobs import VolcanoJobs
from test_cpu_jobs import cpu  # noqa: F401
from test_ddp_jobs import ddp, saved  # noqa: F401
from test_volcano_jobs import posts, start, volcano  # noqa: F401
from test_volcano_nonexecution import pending, terminate

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from validate_volcano_fault_live import plan  # noqa: E402
from volcano_faults import FaultAPI, deletion_request  # noqa: E402


@pytest.mark.parametrize(
    "scenario", ["podgroup-response-loss", "rank0-response-loss", "agent-worker-restart"]
)
def test_fault_occurs_after_effect_before_uid_commit_and_never_reposts(volcano, tmp_path, scenario):
    directory, _, cfg, now, api, _ = volcano
    if scenario == "rank0-response-loss":
        pending(api)

    def die(code):
        raise SystemExit(code)

    wrapped = FaultAPI(api, tmp_path, scenario, exit_process=die)
    backend = VolcanoJobs(wrapped, cfg)
    attempt = str(uuid4())
    with CpuJournal(directory, backend, clock=lambda: now[0]) as j:
        with pytest.raises(SystemExit if scenario == "agent-worker-restart" else OSError):
            start(volcano, j, attempt)
        before = saved(j)
        if scenario == "podgroup-response-loss":
            assert not before.get("podgroup_uid")
        elif scenario == "rank0-response-loss":
            assert before["group_failed"]  # Stop reconciliation can already recover UID via GET.
        else:
            assert not before["ranks"][1].get("job_uid")
    if scenario == "rank0-response-loss":
        terminate(api)
        now[0] += 61000
    if scenario == "agent-worker-restart":
        for rank in api.apis:
            rank.finish()
        now[0] += 2000
    with CpuJournal(directory, backend, clock=lambda: now[0]) as j:
        j.inventory()
        assert not j.scope_status()["quarantined"]
        j.refresh()
        after = saved(j)
        assert after["release_verified"]
        assert after["deadline_ms"] == before["deadline_ms"]
        assert len(posts(api, "/podgroups")) == 1
        assert (
            len(posts(api, "/jobs"))
            == {"podgroup-response-loss": 0, "rank0-response-loss": 1, "agent-worker-restart": 2}[
                scenario
            ]
        )
        marker = json.loads(wrapped.marker.read_text())
        pin = (
            after["podgroup_uid"]
            if scenario == "podgroup-response-loss"
            else after["ranks"][int(scenario == "agent-worker-restart")]["job_uid"]
        )
        assert marker["uid"] == pin
        from volcano_faults import verify_identity

        trace = [json.loads(line) for line in wrapped.trace.read_text().splitlines()]
        record = {"scenario": scenario, "journal": after, "injection": marker}
        verify_identity(record, trace)
        record["injection"]["uid"] = str(uuid4())
        with pytest.raises(ValueError, match="injected UID"):
            verify_identity(record, trace)
        j.cleanup(attempt)


def candidate():
    ns, attempt = "gpu-platform-dev-p-fault", str(uuid4())
    name = f"gp-{attempt}-r0"
    job = {"metadata": {"name": name, "namespace": ns, "uid": str(uuid4())}}
    pod = {
        "metadata": {
            "name": "pod",
            "namespace": ns,
            "uid": str(uuid4()),
            "resourceVersion": "42",
            "labels": {"gpu-platform.dev/rank": "0", "gpu-platform.dev/attempt": attempt},
            "ownerReferences": [
                {"kind": "Job", "name": name, "uid": job["metadata"]["uid"], "controller": True}
            ],
        },
        "spec": {"nodeName": "workstation1"},
        "status": {"phase": "Running"},
    }
    return ns, attempt, job, pod


def test_delete_is_bound_to_exact_uid_and_resource_version():
    ns, attempt, job, pod = candidate()
    path, body = deletion_request(ns, attempt, 0, [job], [pod])
    assert path == f"/api/v1/namespaces/{ns}/pods/pod"
    assert body["preconditions"] == {"uid": pod["metadata"]["uid"], "resourceVersion": "42"}
    assert body["gracePeriodSeconds"] == 1


@pytest.mark.parametrize(
    "change",
    [
        "namespace",
        "attempt",
        "owner",
        "phase",
        "unbound",
        "deleting",
        "version",
        "duplicate",
        "rank",
        "job",
    ],
)
def test_foreign_ambiguous_or_nonrunning_rank_is_never_deleted(change):
    ns, attempt, job, pod = candidate()
    pods, rank = [pod], 0
    if change == "namespace":
        pod["metadata"]["namespace"] = "default"
    elif change == "attempt":
        pod["metadata"]["labels"]["gpu-platform.dev/attempt"] = str(uuid4())
    elif change == "owner":
        pod["metadata"]["ownerReferences"][0]["uid"] = str(uuid4())
    elif change == "phase":
        pod["status"]["phase"] = "Succeeded"
    elif change == "unbound":
        pod["spec"].pop("nodeName")
    elif change == "deleting":
        pod["metadata"]["deletionTimestamp"] = "now"
    elif change == "version":
        pod["metadata"].pop("resourceVersion")
    elif change == "duplicate":
        pods.append(copy.deepcopy(pod))
    elif change == "rank":
        rank = 2
    else:
        job["metadata"]["name"] = "foreign-job"
    with pytest.raises(ValueError):
        deletion_request(ns, attempt, rank, [job], pods)


def test_plan_pins_five_sequential_attempts_and_existing_resource_envelope():
    p = plan("5419a012ab")
    assert len(p["items"]) == 15 and len(p["scenarios"]) == p["attempts_max"] == 5
    assert (
        p["rank_jobs_max"] == 7
        and p["gpu_limit"] == 2
        and p["per_attempt_max_allocated_ms"] == 60000
    )
    assert p["credit_grant_microcredits"] == 1000000


def test_dispatch_failure_does_not_claim_server_confirmation(tmp_path):
    class Failure:
        def request(self, *args, **kwargs):
            raise TimeoutError()

    api = FaultAPI(Failure(), tmp_path, "podgroup-response-loss")
    with pytest.raises(TimeoutError):
        api.request("POST", "/podgroups", {"metadata": {"name": "group"}})
    assert not api.marker.exists()
    events = [json.loads(s) for s in api.trace.read_text().splitlines()]
    assert [e["stage"] for e in events] == ["dispatch"]


@pytest.mark.parametrize("failure", [False, True])
def test_independent_monitor_durable_intent_and_ambiguous_delete_not_repeated(tmp_path, failure):
    from volcano_faults import RankMonitor

    ns, attempt, job, pod = candidate()
    peer = copy.deepcopy(pod)
    peer["metadata"]["uid"] = str(uuid4())
    peer["metadata"]["labels"]["gpu-platform.dev/rank"] = "1"
    path = tmp_path / "marker.json"
    calls = []

    def delete(url, body):
        calls.append(url)
        assert json.loads(path.read_text())["state"] == "Dispatching"
        assert body["preconditions"]["uid"] == pod["metadata"]["uid"]
        if failure:
            raise TimeoutError("ambiguous deletion")

    monitor = RankMonitor(lambda: (attempt, [job], [pod, peer]), delete, path, ns, 0)
    monitor.run()
    if failure:
        with pytest.raises(TimeoutError):
            monitor.check()
    else:
        monitor.check()
    assert json.loads(path.read_text())["state"] == ("Dispatching" if failure else "Confirmed")
    monitor.run()
    assert len(calls) == 1


def test_trace_failure_before_dispatch_prevents_external_effect(tmp_path, monkeypatch):
    class NeverCalled:
        def request(self, *args, **kwargs):
            raise AssertionError("must not dispatch")

    api = FaultAPI(NeverCalled(), tmp_path, "podgroup-response-loss")

    def fail(value):
        raise OSError("disk full")

    monkeypatch.setattr(api, "append", fail)
    with pytest.raises(OSError):
        api.request("POST", "/podgroups", {"metadata": {"name": "p"}})


@pytest.mark.parametrize("change", ["none", "attempt", "phase", "release", "exit-code", "pods"])
def test_completion_race_archive_requires_verified_success(tmp_path, change):
    from types import SimpleNamespace

    from validate_volcano_fault_live import archive_completion_race

    attempt = str(uuid4())
    view = {
        "attempt_id": attempt,
        "outcome": "Succeeded",
        "phase": "Finished",
        "release_state": "ReleaseVerified",
    }
    pod = {
        "status": {
            "phase": "Succeeded",
            "containerStatuses": [{"state": {"terminated": {"exitCode": 0}}}],
        }
    }
    record = {
        "submission": {"workload_id": str(uuid4())},
        "final": dict(view),
        "pods": [copy.deepcopy(pod), copy.deepcopy(pod)],
    }
    if change == "attempt":
        view["attempt_id"] = str(uuid4())
    elif change == "phase":
        view["phase"] = "Stopping"
    elif change == "release":
        view["release_state"] = "Held"
    elif change == "exit-code":
        record["pods"][0]["status"]["containerStatuses"][0]["state"]["terminated"]["exitCode"] = 137
    elif change == "pods":
        record["pods"].pop()
    for suffix in ("-result.json", "-injection.json", "-effects.jsonl"):
        (tmp_path / ("rank1-loss" + suffix)).write_text(
            json.dumps(record if suffix == "-result.json" else {})
        )
    calls = []
    run = SimpleNamespace(
        here=tmp_path,
        request=lambda *a, **kw: view,
        settle=lambda record: calls.append("settle"),
        clean=lambda attempt: calls.append("clean"),
    )
    if change == "none":
        result = archive_completion_race(run)
        assert result["acceptance"] == "InconclusiveCompletionRace"
        assert calls == ["settle", "clean"]
        assert (tmp_path / "rank1-completion-race/rank1-loss-result.json").exists()
        with pytest.raises(ValueError):
            archive_completion_race(run)
    else:
        with pytest.raises(ValueError):
            archive_completion_race(run)
        assert not calls and not (tmp_path / "rank1-completion-race").exists()
