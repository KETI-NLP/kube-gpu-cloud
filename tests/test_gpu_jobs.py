"""GPU Kubernetes fixtures: these tests do not execute CUDA on physical hardware."""

import json
from uuid import UUID, uuid4

import pytest
from conftest import query
from gpu_platform.adapters.agent_runtime import RoutedRuntime
from gpu_platform.application.worker import Worker
from gpu_platform_agent.cpu_journal import CpuJournal
from gpu_platform_agent.gpu_jobs import GpuJobs
from gpu_platform_agent.journal import ProtocolError, digest, initialize
from gpu_platform_agent.kubernetes_http import CpuConfig
from test_agent_transport import drive
from test_cpu_jobs import Api, cmd, cpu, enroll  # noqa: F401

GPU = {
    "pool_id": "33333333-3333-4333-8333-333333333338",
    "nodes": 1,
    "gpu_per_node": 1,
    "cpu_millicores_per_node": 1000,
    "memory_bytes_per_node": 2147483648,
    "sharing": "exclusive",
}


def gpu_spec(h):
    return {
        "project_id": h.project,
        "kind": "gpu-smoke",
        "resources": GPU,
        "template": {"id": "22222222-2222-4222-8222-222222222225", "version": 1},
        "limits": {"max_allocated_ms": 60000},
    }


class GpuApi(Api):
    def request(self, method, path, body=None, *, patch=False):
        result = super().request(method, path, body, patch=patch)
        if "/nodes/" in path:
            result["status"]["allocatable"] = {"nvidia.com/gpu": "1"}
        if method == "POST" and path.endswith("/jobs"):
            self.pods[0]["status"]["containerStatuses"][0]["name"] = "gpu"
        return result


@pytest.fixture
def gpu(cpu):  # noqa: F811
    directory, _, config, now, _, _ = cpu
    directory = directory.parent / "gpu-agent"
    identity = initialize(directory, "kubernetes-gpu-experimental")
    config = CpuConfig({**config.values, "image": "registry.invalid/torch@sha256:" + "b" * 64})
    api = GpuApi(config, now[0])
    return directory, identity, config, now, api, GpuJobs(api, config)


def gpu_cmd(gpu, attempt, action="Prepare", generation=1):
    c = cmd(gpu, attempt, action, generation)
    if action == "Authorize":
        c["body"]["payload"].update(resources=GPU, resource_hash=digest(GPU))
        c["body_hash"] = digest(c["body"])
    return c


@pytest.mark.parametrize("outcome", ["Succeeded", "Failed", "Cancelled"])
def test_gpu_pipeline_and_raw_accounting(h, gpu, submit, outcome):
    directory, _, _, now, api, backend = gpu
    from test_credit_execution import balance, hold, setup
    from test_credit_management import headers

    setup(h)
    version = str(query(h, "SELECT id FROM control.rate_versions")[0]["id"])
    binding = h.client.put(
        f"/api/v1/credit/rate-bindings/{h.project}/gpu-smoke",
        json={
            "version_id": version,
            "tier": "test",
            "classes": {"gpu": "gpu", "cpu": "cpu", "memory": "memory"},
            "cleanup_margin_ms": 30000,
            "reason": "GPU fixture credit",
        },
        headers=headers(h, "gpu-binding"),
    )
    assert binding.status_code == 200, binding.text
    http = enroll(h, gpu)
    response = submit(body=gpu_spec(h))
    assert response.status_code == 202, response.text
    item = response.json()
    worker = Worker(h.db.uow, RoutedRuntime(h.db.uow, h.runtime))
    with CpuJournal(directory, backend, clock=lambda: now[0]) as journal:
        drive(h, worker, journal, http, item["workload_id"], "Running")
        container = api.job["spec"]["template"]["spec"]["containers"][0]
        assert container["resources"]["limits"]["nvidia.com/gpu"] == "1"
        assert "torch.cuda.synchronize" in container["command"][-1]
        assert query(h, "SELECT count(*) AS n FROM control.execution_objects")[0]["n"] == 2
        usage = h.service.usage(h.token, UUID(h.project))
        assert usage["reserved_gpu_units"] == 1
        if outcome == "Cancelled":
            h.service.cancel(h.token, UUID(item["workload_id"]), "test", 1, "gpu-stop")
            drive(h, worker, journal, http, item["workload_id"], "Stopping")
            assert h.service.usage(h.token, UUID(h.project))["reserved_gpu_units"] == 1
        api.finish(outcome == "Succeeded")
        now[0] += 2000
        view = drive(h, worker, journal, http, item["workload_id"], "Finished")
        assert view["outcome"] == outcome and view["release_state"] == "ReleaseVerified"
        usage = h.service.usage(h.token, UUID(h.project))
        assert usage["settled_gpu_ms"] == "1000"
        assert usage["settled_cpu_millicore_ms"] == "1000000"
        assert usage["reserved_gpu_units"] == 0
        assert hold(h)["state"] == "Released" and hold(h)["finalized_microcredits"] == 1000
        assert balance(h)["available_microcredits"] == "1999000"
        assert query(h, "SELECT count(*) n FROM control.ledger")[0]["n"] == 1
        journal.cleanup(str(view["attempt_id"]))
        assert api.job is None


def test_gpu_restart_after_lost_create_response(gpu):
    directory, _, _, now, api, backend = gpu
    attempt = uuid4()
    auth = gpu_cmd(gpu, attempt, "Authorize")
    with CpuJournal(directory, backend, clock=lambda: now[0]) as journal:
        journal.apply(gpu_cmd(gpu, attempt))
        api.create_lost = True
        with pytest.raises(TimeoutError):
            journal.apply(auth)
    api.pods[0]["status"]["containerStatuses"][0]["name"] = "gpu"
    with CpuJournal(directory, backend, clock=lambda: now[0]) as journal:
        result = journal.apply(auth)["result"]
        assert result["allocations"][0]["gpu"] == 1
        assert len([c for c in api.calls if c[0] == "POST" and c[1].endswith("/jobs")]) == 1
        state = json.loads(journal.c.execute("SELECT state FROM executions").fetchone()[0])
        assert state["job_uid"] == api.job["metadata"]["uid"]


def test_gpu_profile_rejects_unbound_agent_and_resource_changes(h, gpu, submit):
    assert submit(body=gpu_spec(h)).status_code == 422
    enroll(h, gpu)
    for changes in (
        {"gpu_per_node": 2},
        {"nodes": 2},
        {"cpu_millicores_per_node": 999},
        {"memory_bytes_per_node": 256},
    ):
        spec = gpu_spec(h)
        spec["resources"] = {**GPU, **changes}
        assert submit(body=spec).status_code == 422
    spec = gpu_spec(h)
    spec["limits"]["max_allocated_ms"] = 60001
    assert submit(body=spec).status_code == 422
    assert submit(body=gpu_spec(h)).status_code == 202


def test_gpu_missing_device_capacity_fails_before_job_create(gpu, monkeypatch):
    directory, _, _, now, api, backend = gpu
    request = api.request

    def missing(method, path, body=None, *, patch=False):
        result = request(method, path, body, patch=patch)
        if "/nodes/" in path:
            result["status"]["allocatable"] = {}
        return result

    monkeypatch.setattr(api, "request", missing)
    with CpuJournal(directory, backend, clock=lambda: now[0]) as journal:
        with pytest.raises(ProtocolError):
            journal.apply(gpu_cmd(gpu, uuid4(), "Authorize"))
    assert api.job is None
