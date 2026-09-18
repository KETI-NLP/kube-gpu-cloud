"""Never-bound cancellation proof, distinct from physical GPU termination."""


# ruff: noqa: F811

import copy
from uuid import UUID, uuid4

import pytest
from conftest import query
from gpu_platform.adapters.agent_runtime import RoutedRuntime
from gpu_platform.application.worker import Worker
from gpu_platform_agent.cpu_journal import CpuJournal
from gpu_platform_agent.journal import ProtocolError, iso
from test_agent_transport import drive
from test_cpu_jobs import cpu, enroll  # noqa: F401
from test_ddp_jobs import ddp, ddp_cmd, saved  # noqa: F401
from test_volcano_jobs import posts, spec, start, volcano  # noqa: F401


def pending(api, *, lost=False):
    original = api.request

    def request(method, path, body=None, *, patch=False):
        result = original(method, path, body, patch=patch)
        if method == "POST" and path.endswith("/jobs"):
            rank = int(body["metadata"]["name"][-1])
            pod = api.apis[rank].pods[0]
            pod["spec"].pop("nodeName", None)
            pod["status"] = {"phase": "Pending"}
            if lost:
                raise OSError("create response lost")
        return result

    api.request = request


def terminate(api):
    for rank in api.apis:
        if not rank.job:
            continue
        rank.job["status"] = {
            "failed": 1,
            "conditions": [{"type": "Failed", "status": "True", "reason": "DeadlineExceeded"}],
        }
        rank.pods[0]["metadata"]["deletionTimestamp"] = iso(api.apis[0].now + 60000)
        rank.pods[0]["status"] = {"phase": "Failed"}


@pytest.mark.parametrize("lost", [False, True])
def test_never_bound_restart_release_and_idempotent_cleanup(volcano, lost):
    directory, _, _, now, api, backend = volcano
    pending(api, lost=lost)
    attempt = str(uuid4())
    with CpuJournal(directory, backend, clock=lambda: now[0]) as j:
        if lost:
            with pytest.raises(OSError):
                start(volcano, j, attempt)
        else:
            start(volcano, j, attempt)
        assert not saved(j)["release_verified"]
    terminate(api)
    now[0] += 61000
    with CpuJournal(directory, backend, clock=lambda: now[0]) as j:
        j.refresh()
        state = saved(j)
        assert state["release_verified"] and not state["allocations"]
        assert len(posts(api, "/jobs")) == (1 if lost else 2)
        assert state["ranks"][0]["nonexecution_proofs"]
    with CpuJournal(directory, backend, clock=lambda: now[0]) as j:
        j.cleanup(attempt)
        j.cleanup(attempt)
        assert api.group is None and api.service is None


@pytest.mark.parametrize(
    "mutation",
    [
        "bound",
        "scheduled",
        "container",
        "init-status",
        "ephemeral-status",
        "start-time",
        "no-delete",
        "pending",
        "job-active",
        "uncounted",
        "wrong-count",
        "failure-target",
        "complete",
        "missing-pod",
        "replacement",
        "no-finalizer",
        "allocation",
    ],
)
def test_incomplete_or_conflicting_evidence_never_releases(volcano, mutation):
    directory, _, _, now, api, backend = volcano
    pending(api)
    attempt = str(uuid4())
    with CpuJournal(directory, backend, clock=lambda: now[0]) as j:
        start(volcano, j, attempt)
        terminate(api)
        rank = api.apis[0]
        pod, status = rank.pods[0], rank.job["status"]
        if mutation == "bound":
            pod["spec"]["nodeName"] = "node-0"
        elif mutation == "scheduled":
            pod["status"]["conditions"] = [{"type": "PodScheduled", "status": "True"}]
        elif mutation == "container":
            pod["status"]["containerStatuses"] = [{"name": "gpu", "state": {"waiting": {}}}]
        elif mutation == "init-status":
            pod["status"]["initContainerStatuses"] = [{}]
        elif mutation == "ephemeral-status":
            pod["status"]["ephemeralContainerStatuses"] = [{}]
        elif mutation == "start-time":
            pod["status"]["startTime"] = iso(now[0])
        elif mutation == "no-delete":
            pod["metadata"].pop("deletionTimestamp")
        elif mutation == "pending":
            pod["status"]["phase"] = "Pending"
        elif mutation == "job-active":
            status["active"] = 1
        elif mutation == "uncounted":
            status["uncountedTerminatedPods"] = {"failed": [str(uuid4())]}
        elif mutation == "wrong-count":
            status["failed"] = 2
        elif mutation == "failure-target":
            status["conditions"][0]["type"] = "FailureTarget"
        elif mutation == "complete":
            status["conditions"][0]["type"] = "Complete"
        elif mutation == "missing-pod":
            rank.pods = []
        elif mutation == "replacement":
            pod["metadata"]["uid"] = str(uuid4())
        elif mutation == "no-finalizer":
            pod["metadata"]["finalizers"] = []
        elif mutation == "allocation":
            state = saved(j)
            state["ranks"][0]["allocations"] = [{"id": pod["metadata"]["uid"]}]
            row = j.c.execute("SELECT command_id FROM executions").fetchone()
            j._transaction(lambda: j.store_state(attempt, row[0], state))
        now[0] += 61000
        try:
            j.refresh()
        except ProtocolError:
            pass
        assert not saved(j)["release_verified"]
        with pytest.raises(ProtocolError):
            j.cleanup(attempt)
        assert not any(c[0] == "DELETE" for c in api.calls)


def test_cleanup_rechecks_bound_race_and_resource_version(volcano):
    directory, _, _, now, api, backend = volcano
    pending(api)
    attempt = str(uuid4())
    with CpuJournal(directory, backend, clock=lambda: now[0]) as j:
        start(volcano, j, attempt)
        terminate(api)
        now[0] += 61000
        j.refresh()
        api.apis[0].pods[0]["spec"]["nodeName"] = "node-0"
        with pytest.raises(ProtocolError):
            j.cleanup(attempt)
        assert not any(c[0] == "DELETE" for c in api.calls)


def test_api_zero_credit_released_once(h, volcano, submit):
    from test_credit_execution import hold, setup
    from test_credit_management import headers

    setup(h)
    version = str(query(h, "SELECT id FROM control.rate_versions")[0]["id"])
    r = h.client.put(
        f"/api/v1/credit/rate-bindings/{h.project}/ddp-volcano-smoke",
        json={
            "version_id": version,
            "tier": "test",
            "classes": {"gpu": "gpu", "cpu": "cpu", "memory": "memory"},
            "cleanup_margin_ms": 30000,
            "reason": "never-bound fixture",
        },
        headers=headers(h, "never-bound-rate"),
    )
    assert r.status_code == 200
    http = enroll(h, volcano)
    w = submit(body=spec(h)).json()["workload_id"]
    worker = Worker(h.db.uow, RoutedRuntime(h.db.uow, h.runtime))
    directory, _, _, now, api, backend = volcano
    pending(api)
    with CpuJournal(directory, backend, clock=lambda: now[0]) as j:
        for _ in range(5):
            drive(h, worker, j, http, w, "Preparing")
        assert len(posts(api, "/jobs")) == 2
        h.service.cancel(h.token, UUID(w), "never-bound", 1, "stop")
        drive(h, worker, j, http, w, "Stopping")
        terminate(api)
        now[0] += 2000
        view = drive(h, worker, j, http, w, "Finished")
        assert view["outcome"] == "Cancelled"
        assert hold(h)["state"] == "Released" and hold(h)["finalized_microcredits"] == 0
        assert h.service.usage(h.token, UUID(h.project))["reserved_gpu_units"] == 0
        before = copy.deepcopy(query(h, "SELECT * FROM control.ledger"))
        drive(h, worker, j, http, w, "Finished")
        assert query(h, "SELECT * FROM control.ledger") == before
        j.cleanup(str(view["attempt_id"]))


@pytest.mark.parametrize("change", ["deletion", "bound", "missing"])
def test_durable_partial_proof_cannot_change_before_group_release(volcano, change):
    directory, _, _, now, api, backend = volcano
    pending(api)
    with CpuJournal(directory, backend, clock=lambda: now[0]) as j:
        start(volcano, j, str(uuid4()))
        terminate(api)
        api.apis[1].job["status"] = {"active": 1}
        now[0] += 61000
        j.refresh()
        assert not saved(j)["release_verified"]
        assert saved(j)["ranks"][0]["nonexecution_proofs"]
        if change == "deletion":
            api.apis[0].pods[0]["metadata"]["deletionTimestamp"] = iso(now[0] + 1000)
        elif change == "bound":
            api.apis[0].pods[0]["spec"]["nodeName"] = "node-0"
        else:
            api.apis[0].pods = []
        api.apis[1].job["status"] = {
            "failed": 1,
            "conditions": [{"type": "Failed", "status": "True"}],
        }
        with pytest.raises(ProtocolError):
            j.refresh()
        assert not saved(j)["release_verified"]


def test_cleanup_compare_and_swap_conflict_retains_evidence(volcano):
    from gpu_platform_agent.kubernetes_http import KubernetesError

    directory, _, _, now, api, backend = volcano
    pending(api)
    attempt = str(uuid4())
    with CpuJournal(directory, backend, clock=lambda: now[0]) as j:
        start(volcano, j, attempt)
        terminate(api)
        now[0] += 61000
        j.refresh()
        original = api.request

        def conflict(method, path, body=None, *, patch=False):
            if method == "PATCH" and "/pods/" in path:
                assert body[0]["path"] == "/metadata/uid"
                assert body[1]["path"] == "/metadata/resourceVersion"
                raise KubernetesError(409)
            return original(method, path, body, patch=patch)

        api.request = conflict
        with pytest.raises(KubernetesError):
            j.cleanup(attempt)
        assert api.apis[0].pods[0]["metadata"]["finalizers"]
        assert saved(j)["release_verified"]
        api.request = original
        j.cleanup(attempt)
        assert api.group is None


@pytest.mark.parametrize("replacement", [False, True])
def test_foreground_cleanup_waits_but_does_not_accept_replacement(volcano, replacement):
    from gpu_platform_agent.volcano_jobs import CleanupPending

    directory, _, _, now, api, backend = volcano
    pending(api)
    attempt = str(uuid4())
    with CpuJournal(directory, backend, clock=lambda: now[0]) as j:
        start(volcano, j, attempt)
        terminate(api)
        now[0] += 61000
        j.refresh()
        original = api.request

        def deleting(method, path, body=None, *, patch=False):
            if method == "DELETE" and "/jobs/" in path and path.endswith("r0"):
                api.apis[0].job["metadata"]["deletionTimestamp"] = iso(now[0])
                if replacement:
                    api.apis[0].job["metadata"]["uid"] = str(uuid4())
                return {}
            return original(method, path, body, patch=patch)

        api.request = deleting
        with pytest.raises(ProtocolError if replacement else CleanupPending):
            j.cleanup(attempt)
        assert api.group is not None
        if not replacement:
            api.apis[0].job, api.apis[0].pods = None, []
            api.request = original
            j.cleanup(attempt)
            assert api.group is None


def test_retained_live_incident_projection(volcano):
    import json
    from pathlib import Path

    fixture = json.loads(
        (Path(__file__).parent / "fixtures/volcano-never-bound-2026-09-19.json").read_text()
    )
    directory, _, _, now, api, backend = volcano
    pending(api, lost=True)
    with CpuJournal(directory, backend, clock=lambda: now[0]) as j:
        with pytest.raises(OSError):
            start(volcano, j, str(uuid4()))
        rank = api.apis[0]
        rank.job["status"] = fixture["job_status"]
        rank.pods[0]["status"] = fixture["pod_status"]
        rank.pods[0]["metadata"]["deletionTimestamp"] = fixture["deletion_timestamp"]
        assert fixture["node_name"] is None
        now[0] += 61000
        j.refresh()
        state = saved(j)
        assert state["release_verified"] and not state["allocations"]
        assert state["ranks"][0]["nonexecution_job_evidence"]["status"] == fixture["job_status"]
        assert not state["ranks"][1].get("create_attempted")
