"""Fault-injected Kubernetes API fixtures, not evidence of a live cluster run."""

import copy
import hashlib
import json
import time
from uuid import UUID, uuid4

import pytest
from conftest import query
from gpu_platform.adapters.agent_runtime import RoutedRuntime
from gpu_platform.application.worker import Worker
from gpu_platform_agent.cpu_jobs import FINALIZER, CpuJobs
from gpu_platform_agent.cpu_journal import CpuJournal
from gpu_platform_agent.journal import Journal, ProtocolError, digest, initialize, iso
from gpu_platform_agent.kubernetes_http import CpuConfig, KubernetesError
from gpu_platform_agent.main import cycle
from test_agent_transport import Http, command, drive

CPU = {
    "pool_id": "33333333-3333-4333-8333-333333333336",
    "nodes": 1,
    "gpu_per_node": 0,
    "cpu_millicores_per_node": 250,
    "memory_bytes_per_node": 268435456,
    "sharing": "exclusive",
}


def cpu_spec(h):
    return {
        "project_id": h.project,
        "kind": "cpu-smoke",
        "resources": CPU,
        "template": {"id": "22222222-2222-4222-8222-222222222224", "version": 1},
        "limits": {"max_allocated_ms": 60000},
    }


class Api:
    def __init__(self, config, now):
        self.cfg, self.now = config, now
        self.job = None
        self.pods = []
        self.ready = True
        self.create_lost = False
        self.calls = []
        self.username = f"system:serviceaccount:{config['namespace']}:agent-execution"
        self.list_error = False

    def request(self, method, path, body=None, *, patch=False):
        self.calls.append((method, path, copy.deepcopy(body)))
        if path.endswith("/selfsubjectreviews"):
            return {"status": {"userInfo": {"username": self.username}}}
        if "/nodes/" in path:
            return {
                "metadata": {"uid": self.cfg["node_uid"]},
                "status": {
                    "conditions": [{"type": "Ready", "status": "True" if self.ready else "False"}]
                },
            }
        if path.endswith("/kube-system"):
            return {"metadata": {"uid": self.cfg["cluster_uid"]}}
        if path.endswith("/" + self.cfg["namespace"]):
            return {"metadata": {"uid": self.cfg["namespace_uid"]}}
        if "/pods?" in path:
            if self.list_error:
                raise KubernetesError(503)
            return {"items": copy.deepcopy(self.pods), "metadata": {}}
        if method == "GET":
            if self.job is None:
                raise KubernetesError(404)
            return copy.deepcopy(self.job)
        if method == "POST":
            if self.job is not None:
                raise KubernetesError(409)
            self.job = copy.deepcopy(body)
            self.job["metadata"].update(uid=str(uuid4()), resourceVersion="1")
            self.job["status"] = {"active": 1}
            self.pods = [
                {
                    "metadata": {
                        "name": "cpu-pod",
                        "uid": str(uuid4()),
                        "resourceVersion": "1",
                        "finalizers": list(
                            body["spec"]["template"]["metadata"].get("finalizers", [])
                        ),
                        "ownerReferences": [
                            {"uid": self.job["metadata"]["uid"], "controller": True}
                        ],
                    },
                    "spec": copy.deepcopy(body["spec"]["template"]["spec"]),
                    "status": {
                        "phase": "Running",
                        "conditions": [
                            {
                                "type": "PodScheduled",
                                "status": "True",
                                "lastTransitionTime": iso(self.now),
                            }
                        ],
                        "containerStatuses": [
                            {
                                "name": "cpu",
                                "restartCount": 0,
                                "state": {"running": {"startedAt": iso(self.now)}},
                            }
                        ],
                    },
                }
            ]
            if self.create_lost:
                self.create_lost = False
                raise TimeoutError("create response lost")
            return copy.deepcopy(self.job)
        if method == "PATCH":
            if "/pods/" in path:
                pod = self.pods[0]
                assert body[0]["value"] == pod["metadata"]["uid"]
                assert body[1]["value"] == pod["metadata"]["resourceVersion"]
                assert body[2]["value"] == FINALIZER
                pod["metadata"]["finalizers"].remove(FINALIZER)
                return copy.deepcopy(pod)
            assert patch and body[0]["value"] == self.job["metadata"]["uid"]
            assert body[1]["value"] == self.job["metadata"]["resourceVersion"]
            self.job["spec"]["activeDeadlineSeconds"] = 1
            return copy.deepcopy(self.job)
        if method == "DELETE":
            assert body["preconditions"]["uid"] == self.job["metadata"]["uid"]
            self.job, self.pods = None, []
            return {}
        raise AssertionError((method, path))

    def finish(self, success=True):
        self.job["status"] = {
            "active": 0,
            "succeeded" if success else "failed": 1,
            "conditions": [{"type": "Complete" if success else "Failed", "status": "True"}],
        }
        self.pods[0]["status"]["phase"] = "Succeeded" if success else "Failed"
        self.pods[0]["status"]["containerStatuses"][0]["state"] = {
            "terminated": {
                "startedAt": iso(self.now),
                "finishedAt": iso(self.now + 1000),
                "exitCode": 0 if success else 1,
            }
        }


@pytest.fixture
def cpu(tmp_path):
    directory = tmp_path / "cpu-agent"
    identity = initialize(directory, "kubernetes-cpu-experimental")
    config = CpuConfig(
        {
            "server": "https://cluster.invalid",
            "ca_file": "/unused",
            "ca_sha256": "a" * 64,
            "token_file": "/unused",
            "cluster_uid": str(uuid4()),
            "namespace_uid": str(uuid4()),
            "namespace": "gpu-platform-dev-p-cpu",
            "node_name": "cpu-test-node",
            "node_uid": str(uuid4()),
            "image": "registry.invalid/cpu@sha256:" + "a" * 64,
        }
    )
    now = [time.time_ns() // 1000000]
    api = Api(config, now[0])
    backend = CpuJobs(api, config)
    return directory, identity, config, now, api, backend


def cmd(cpu, attempt, action="Prepare", generation=1):
    _, identity, cfg, now, _, _ = cpu
    payload = {}
    if action == "Authorize":
        payload = {
            "grant_revision": 1,
            "resources": CPU,
            "resource_hash": digest(CPU),
            "remaining_ms": 60000,
            "start_before": iso(now[0] + 30000),
        }
    c = command(identity, action, generation, attempt, payload)
    c["body"].update(cluster_uid=cfg["cluster_uid"], namespace=cfg["namespace"])
    c["body_hash"] = digest(c["body"])
    return c


def enroll(h, cpu):
    directory, identity, cfg, _, _, _ = cpu
    credential = (directory / "agent.token").read_text()
    r = h.client.post(
        "/api/v1/agents",
        json={
            "id": identity["agent_id"],
            "source_id": identity["source_id"],
            "project_id": h.project,
            "cluster_uid": cfg["cluster_uid"],
            "namespace": cfg["namespace"],
            "token_digest": hashlib.sha256(credential.encode()).hexdigest(),
            "runtime": identity["runtime"],
            **(
                {"report_profile": identity["report_profile"]}
                if identity.get("report_profile")
                else {}
            ),
            **(
                {"checkpoint_profile": identity["checkpoint_profile"]}
                if identity.get("checkpoint_profile")
                else {}
            ),
            **(
                {"rendezvous_profile": identity["rendezvous_profile"]}
                if identity.get("rendezvous_profile")
                else {}
            ),
            **(
                {"fault_probe_profile": identity["fault_probe_profile"]}
                if identity.get("fault_probe_profile")
                else {}
            ),
            **(
                {"volcano_checkpoint_profile": identity["volcano_checkpoint_profile"]}
                if identity.get("volcano_checkpoint_profile")
                else {}
            ),
            "reason": "fixture only",
        },
        headers={"Authorization": "Bearer " + h.operator, "Idempotency-Key": "cpu-register"},
    )
    assert r.status_code == 201, r.text
    return Http(h, identity, credential)


@pytest.mark.parametrize("success", [True, False])
def test_cpu_pipeline_natural_finish_and_zero_gpu_accounting(h, cpu, submit, success):
    directory, _, _, now, api, backend = cpu
    http = enroll(h, cpu)
    r = submit(body=cpu_spec(h))
    assert r.status_code == 202, r.text
    item = r.json()
    assert item["execution_mode"] == "kubernetes-cpu-experimental"
    worker = Worker(h.db.uow, RoutedRuntime(h.db.uow, h.runtime))
    with CpuJournal(directory, backend, clock=lambda: now[0]) as journal:
        drive(h, worker, journal, http, item["workload_id"], "Running")
        usage = h.service.usage(h.token, UUID(h.project))
        assert usage["reserved_gpu_units"] == 0 and usage["reserved_cpu_millicores"] == 250
        diagnostics = h.client.get(
            f"/api/v1/workloads/{item['workload_id']}/diagnostics", headers=h.headers
        )
        assert diagnostics.status_code == 200
        assert diagnostics.json()["execution_mode"] == "kubernetes-cpu-experimental"
        api.finish(success)
        now[0] += 2000
        cycle(journal, http)
        worker.cycle()
        view = h.service.workload(h.token, UUID(item["workload_id"]))
        assert view["phase"] == "Finished" and view["outcome"] == (
            "Succeeded" if success else "Failed"
        )
        assert view["release_state"] == "ReleaseVerified"
        worker.cycle()
        usage = h.service.usage(h.token, UUID(h.project))
        assert usage["settled_gpu_ms"] == "0" and usage["settled_cpu_millicore_ms"] == "250000"
        assert (
            usage["reserved_cpu_millicores"] == 0
            and usage["evidence"] == "kubernetes_api_observation"
        )
        assert query(h, "SELECT count(*) n FROM control.ledger")[0]["n"] == 1
        journal.cleanup(str(view["attempt_id"]))
        journal.cleanup(str(view["attempt_id"]))
        assert api.job is None


def test_cpu_cancel_requires_terminal_pod_evidence_and_preserves_quota(h, cpu, submit):
    directory, _, _, now, api, backend = cpu
    http = enroll(h, cpu)
    item = submit(body=cpu_spec(h)).json()
    worker = Worker(h.db.uow, RoutedRuntime(h.db.uow, h.runtime))
    with CpuJournal(directory, backend, clock=lambda: now[0]) as journal:
        drive(h, worker, journal, http, item["workload_id"], "Running")
        op = h.service.cancel(h.token, UUID(item["workload_id"]), "test", 1, "cancel")
        worker.cycle()
        cycle(journal, http)
        worker.cycle()
        assert api.job["spec"]["activeDeadlineSeconds"] == 1
        assert h.service.operation(h.token, UUID(op["operation_id"]))["state"] == "Accepted"
        assert h.service.usage(h.token, UUID(h.project))["reserved_cpu_millicores"] == 250
        api.finish(False)
        now[0] += 2000
        view = drive(h, worker, journal, http, item["workload_id"], "Finished")
        assert view["outcome"] == "Cancelled" and view["release_state"] == "ReleaseVerified"


def test_create_response_loss_restart_and_job_uid_persist_before_failed_relist(cpu):
    directory, _, _, now, api, backend = cpu
    attempt = uuid4()
    auth = cmd(cpu, attempt, "Authorize")
    with CpuJournal(directory, backend, clock=lambda: now[0]) as journal:
        journal.apply(cmd(cpu, attempt))
        api.create_lost = True
        with pytest.raises(TimeoutError):
            journal.apply(auth)
    uid = api.job["metadata"]["uid"]
    with CpuJournal(directory, backend, clock=lambda: now[0]) as journal:
        api.list_error = True
        with pytest.raises(KubernetesError):
            journal.apply(auth)
        state = json.loads(journal.c.execute("SELECT state FROM executions").fetchone()[0])
        assert state["job_uid"] == uid
        api.list_error = False
        result = journal.apply(auth)
        assert len(result["result"]["allocations"]) == 1
        assert len([c for c in api.calls if c[0] == "POST" and c[1].endswith("/jobs")]) == 1


def test_observation_timestamp_is_after_remote_io(h, cpu, submit, monkeypatch):
    directory, _, _, now, api, backend = cpu
    http = enroll(h, cpu)
    item = submit(body=cpu_spec(h)).json()
    worker = Worker(h.db.uow, RoutedRuntime(h.db.uow, h.runtime))
    request = api.request

    def delayed_request(method, path, body=None, *, patch=False):
        if method == "POST" and path.endswith("/jobs"):
            # A Pod can be scheduled while the create response is in flight.
            now[0] += 1500
            api.now = now[0]
        return request(method, path, body, patch=patch)

    monkeypatch.setattr(api, "request", delayed_request)
    with CpuJournal(directory, backend, clock=lambda: now[0]) as journal:
        drive(h, worker, journal, http, item["workload_id"], "Running")
        assert h.service.usage(h.token, UUID(h.project))["reserved_cpu_millicores"] == 250

        def finishing_request(method, path, body=None, *, patch=False):
            if "/pods?" in path:
                api.finish()
                now[0] = api.now + 1000
            return request(method, path, body, patch=patch)

        monkeypatch.setattr(api, "request", finishing_request)
        view = drive(h, worker, journal, http, item["workload_id"], "Finished")
        assert view["outcome"] == "Succeeded"
        usage = h.service.usage(h.token, UUID(h.project))
        assert usage["settled_cpu_millicore_ms"] == "250000"
        assert usage["reserved_cpu_millicores"] == 0


def test_cancel_retains_terminal_evidence_until_durable_release_and_cleanup(cpu, monkeypatch):
    directory, _, _, now, api, backend = cpu
    attempt = uuid4()
    with CpuJournal(directory, backend, clock=lambda: now[0]) as journal:
        journal.apply(cmd(cpu, attempt))
        journal.apply(cmd(cpu, attempt, "Authorize"))
        journal.apply(cmd(cpu, attempt, "Stop", 2))
        api.pods[0]["metadata"]["deletionTimestamp"] = iso(now[0])
        with pytest.raises(ProtocolError, match="terminal evidence"):
            journal.cleanup(str(attempt))
        assert FINALIZER in api.pods[0]["metadata"]["finalizers"]
        api.finish(False)
        now[0] += 2000
        journal.refresh()
        state = json.loads(journal.c.execute("SELECT state FROM executions").fetchone()[0])
        assert state["release_verified"]
        assert FINALIZER in api.pods[0]["metadata"]["finalizers"]

    # Only our finalizer is removed. A lost DELETE response is retryable after reopen.
    api.pods[0]["metadata"]["finalizers"].insert(0, "example.org/other-controller")
    request = api.request

    def fail_delete(method, path, body=None, *, patch=False):
        if method == "DELETE":
            assert api.pods[0]["metadata"]["finalizers"] == ["example.org/other-controller"]
            raise KubernetesError(503)
        return request(method, path, body, patch=patch)

    monkeypatch.setattr(api, "request", fail_delete)
    with CpuJournal(directory, backend, clock=lambda: now[0]) as journal:
        with pytest.raises(KubernetesError):
            journal.cleanup(str(attempt))
    monkeypatch.setattr(api, "request", request)
    with CpuJournal(directory, backend, clock=lambda: now[0]) as journal:
        journal.cleanup(str(attempt))
        journal.cleanup(str(attempt))
    patches = [c for c in api.calls if c[0] == "PATCH" and "/pods/" in c[1]]
    assert len(patches) == 1 and patches[0][2][-1]["path"] == "/metadata/finalizers/1"


def test_cleanup_retained_pod_after_parent_deleted_requires_saved_proof(cpu):
    directory, _, _, now, api, backend = cpu
    attempt = uuid4()
    with CpuJournal(directory, backend, clock=lambda: now[0]) as journal:
        journal.apply(cmd(cpu, attempt))
        journal.apply(cmd(cpu, attempt, "Authorize"))
        api.finish()
        now[0] += 2000
        journal.refresh()
        api.job = None  # Background parent deletion must not strand our finalizer.
        journal.cleanup(str(attempt))
        assert FINALIZER not in api.pods[0]["metadata"]["finalizers"]
        journal.cleanup(str(attempt))


def test_stop_before_authorize_and_missing_create_never_release_unsafely(cpu):
    directory, _, _, now, api, backend = cpu
    attempt = uuid4()
    with CpuJournal(directory, backend, clock=lambda: now[0]) as journal:
        stop = journal.apply(cmd(cpu, attempt, "Stop", 2))
        assert stop["result"]["release_verified"]
        journal.apply(cmd(cpu, attempt, "Authorize"))
        assert api.job is None
        second = uuid4()
        journal.apply(cmd(cpu, second))
        journal.apply(cmd(cpu, second, "Authorize"))
        api.job = None
        with pytest.raises(ProtocolError, match="absent"):
            journal.apply(cmd(cpu, second, "Stop", 2))
        state = json.loads(
            journal.c.execute(
                "SELECT state FROM executions WHERE attempt_id=?", (str(second),)
            ).fetchone()[0]
        )
        assert state["desired"] == "Cancel" and not state["release_verified"]


@pytest.mark.parametrize(
    "fault", ["node", "uid", "spec", "pod", "missing-pod", "finalizer", "admin"]
)
def test_uncertain_or_foreign_evidence_never_releases(cpu, fault):
    directory, _, _, now, api, backend = cpu
    attempt = uuid4()
    with CpuJournal(directory, backend, clock=lambda: now[0]) as journal:
        journal.apply(cmd(cpu, attempt))
        journal.apply(cmd(cpu, attempt, "Authorize"))
        api.finish()
        now[0] += 2000
        if fault == "node":
            api.ready = False
        if fault == "uid":
            api.job["metadata"]["uid"] = str(uuid4())
        if fault == "spec":
            api.job["spec"]["parallelism"] = 2
        if fault == "pod":
            api.pods[0]["spec"]["hostNetwork"] = True
        if fault == "admin":
            api.username = "admin"
        if fault == "missing-pod":
            api.pods = []
        if fault == "finalizer":
            api.pods[0]["metadata"]["finalizers"] = []
        with pytest.raises(ProtocolError):
            journal.refresh()
        with pytest.raises(ProtocolError):
            journal.cleanup(str(attempt))


def test_cpu_profile_rejects_unbound_gpu_mixing_and_unbounded_resources(h, cpu, submit):
    assert submit(body=cpu_spec(h)).status_code == 422
    enroll(h, cpu)
    assert submit().status_code == 422
    for changes in ({"gpu_per_node": 1}, {"nodes": 2}, {"cpu_millicores_per_node": 251}):
        spec = cpu_spec(h)
        spec["resources"] = {**CPU, **changes}
        assert submit(body=spec).status_code == 422
    assert submit(body=cpu_spec(h)).status_code == 202


def test_backend_switch_and_mutable_image_rejected(cpu):
    directory, _, cfg, _, _, _ = cpu
    with pytest.raises(ProtocolError, match="backend"):
        Journal(directory)
    with pytest.raises(ProtocolError, match="digest"):
        CpuConfig({**cfg.values, "image": "python:latest"})


def test_ambiguous_create_followed_by_404_never_posts_another_job(cpu):
    directory, _, _, now, api, backend = cpu
    attempt = uuid4()
    auth = cmd(cpu, attempt, "Authorize")
    with CpuJournal(directory, backend, clock=lambda: now[0]) as journal:
        journal.apply(cmd(cpu, attempt))
        api.create_lost = True
        with pytest.raises(TimeoutError):
            journal.apply(auth)
    api.job = None  # First Job disappeared before the agent learned its UID; original pods remain.
    with CpuJournal(directory, backend, clock=lambda: now[0]) as journal:
        with pytest.raises(ProtocolError, match="absent"):
            journal.apply(auth)
        assert len([c for c in api.calls if c[0] == "POST" and c[1].endswith("/jobs")]) == 1


def test_cpu_admission_counts_cpu_when_gpu_is_zero(h, cpu, submit):
    from gpu_platform.application.scheduler import Scheduler

    enroll(h, cpu)
    ids = [submit(key=f"cpu-{i}", body=cpu_spec(h)).json()["workload_id"] for i in range(3)]
    # Set up completed Prepare state; this test exercises the admission transaction alone.
    with h.db.uow() as u:
        for wid in ids:
            u.workloads.observe(UUID(wid), 1, False)
        candidates = u.workloads.candidates()
        u.commit()
    scheduler = Scheduler(h.db.uow, h.runtime)
    assert sum(scheduler.admit(c) for c in candidates) == 2
    totals = query(h, "SELECT sum(gpu) gpu,sum(cpu) cpu FROM control.reservations")[0]
    assert totals == {"gpu": 0, "cpu": 500}


def test_completed_job_observed_after_deadline_keeps_true_outcome(cpu):
    directory, _, _, now, api, backend = cpu
    attempt = uuid4()
    with CpuJournal(directory, backend, clock=lambda: now[0]) as journal:
        journal.apply(cmd(cpu, attempt))
        journal.apply(cmd(cpu, attempt, "Authorize"))
        api.finish()  # Physical terminal timestamp is before the deadline.
        now[0] += 120000
        result = journal.reconcile(str(attempt))["result"]
        assert result["outcome"] == "Succeeded" and result["stop_reason"] is None
