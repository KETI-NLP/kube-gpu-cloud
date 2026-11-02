"""Diagnostic opt-in, immutable profiles and actual control-plane lifecycle boundaries."""

# ruff: noqa: F811
import copy
from uuid import UUID, uuid4

import pytest
from conftest import query
from gpu_platform.adapters.agent_runtime import RoutedRuntime
from gpu_platform.application.worker import Worker
from gpu_platform_agent.cpu_journal import CpuJournal
from gpu_platform_agent.journal import ProtocolError, initialize
from gpu_platform_agent.training_volcano import PROBE, bind_group, compile_plan, validate_plan
from gpu_platform_agent.volcano_jobs import VolcanoJobs
from test_agent_transport import drive
from test_cpu_jobs import cpu, enroll  # noqa: F401
from test_ddp_jobs import ddp, ddp_cmd, saved  # noqa: F401
from test_training_volcano import setup  # noqa: F401
from test_volcano_jobs import posts, spec, volcano  # noqa: F401


@pytest.fixture
def probe(volcano):
    old, _, cfg, now, api, backend = volcano
    directory = old.parent / "probe"
    identity = initialize(directory, VolcanoJobs.runtime, fault_probe_profile=PROBE)
    return directory, identity, cfg, now, api, backend


def probe_spec(h):
    value = spec(h)
    value["template"]["version"] = 2
    return value


def test_distinct_immutable_compilers_and_uid_binding(setup):
    config, queue, attempt = setup
    old = compile_plan(config, attempt, queue)
    probe = compile_plan(config, attempt, queue, fault_probe_profile=PROBE)
    assert old.raw == compile_plan(config, attempt, queue).raw
    assert old.fingerprint != probe.fingerprint
    assert old.body["podgroup"] == probe.body["podgroup"]
    assert old.body["service"] == probe.body["service"]
    for i, job in enumerate(probe.body["jobs"]):
        assert job["spec"]["activeDeadlineSeconds"] == 60
        source = job["spec"]["template"]["spec"]["containers"][0]["command"][-1]
        compile(source, "probe", "exec")
        assert (
            source.index('"GPUReady"')
            < source.index('"CollectiveStarting"')
            < source.index("dist.init_process_group(")
        )
        assert source.index("torch.cuda.synchronize()") < source.index('"GPUReady"')
        assert f"rank = {i}" in source and attempt in source
        assert "time.monotonic() - probe_started < 20" in source
    current = {
        **probe.body["podgroup"],
        "metadata": {**probe.body["podgroup"]["metadata"], "uid": str(uuid4())},
    }
    bound = bind_group(probe, current, current["metadata"]["uid"], config=config, queue=queue)
    assert all(
        j["metadata"]["ownerReferences"][0]["uid"] == current["metadata"]["uid"]
        for j in bound.body["jobs"]
    )
    with pytest.raises(ProtocolError):
        validate_plan(probe, config, attempt, queue)
    validate_plan(probe, config, attempt, queue, fault_probe_profile=PROBE)


@pytest.mark.parametrize("value", ["arbitrary", "", "gpu-ready-delay-v2", 20])
def test_unknown_probe_rejected_offline(setup, value):
    config, queue, attempt = setup
    with pytest.raises(ProtocolError):
        compile_plan(config, attempt, queue, fault_probe_profile=value)


def test_opt_in_requires_volcano_before_identity_creation(tmp_path):
    with pytest.raises(ProtocolError):
        initialize(tmp_path / "bad", "kubernetes-ddp-experimental", fault_probe_profile=PROBE)
    assert not (tmp_path / "bad").exists()


def test_old_agent_rejects_probe_before_reservation(h, volcano, submit):
    enroll(h, volcano)
    response = submit(body=probe_spec(h))
    assert response.status_code == 422
    assert response.json()["error"]["code"] == "FaultProbeUnavailable"
    assert not query(h, "SELECT * FROM control.reservations")
    assert not posts(volcano[4], "/podgroups")


@pytest.mark.parametrize("version", [1, 2])
def test_profile_authorization_restart_failure_and_settlement(h, probe, submit, version):
    from test_volcano_control import credit

    credit(h)
    http = enroll(h, probe)
    directory, _, cfg, now, api, backend = probe
    body = spec(h)
    body["template"]["version"] = version
    response = submit(body=body)
    assert response.status_code == 202, response.text
    wid = response.json()["workload_id"]
    worker = Worker(h.db.uow, RoutedRuntime(h.db.uow, h.runtime))
    with CpuJournal(directory, backend, clock=lambda: now[0]) as journal:
        drive(h, worker, journal, http, wid, "Running")
        before = saved(journal)
        assert bool(before["manifest"]["plan"].get("fault_probe_profile")) == (version == 2)
        obs = query(h, "SELECT * FROM control.agent_observations ORDER BY seq DESC LIMIT 1")[0]
        wrong = copy.deepcopy(obs["result"])
        wrong["group"]["scope"]["volcano"]["profile"] = (
            "ddp-volcano-smoke-v1" if version == 2 else "ddp-volcano-fault-probe-v1"
        )
        rejected = http.raw(
            "/observations",
            {
                "schema_version": 1,
                "source_id": journal.identity["source_id"],
                "seq": obs["seq"] + 1,
                "command_id": str(obs["command_id"]),
                "result": wrong,
            },
        )
        assert rejected.status_code == 409
    with CpuJournal(directory, VolcanoJobs(api, cfg), clock=lambda: now[0]) as journal:
        api.apis[1].finish(False)
        now[0] += 2000
        journal.refresh()
        state = saved(journal)
        assert state["group_failed"] and state["ranks"][0]["desired"] == "Cancel"
        assert state["deadline_ms"] == before["deadline_ms"]
        assert state["start_before_ms"] == before["start_before_ms"]
        api.apis[0].finish(False)
        drive(h, worker, journal, http, wid, "Finished")
        view = h.service.workload(h.token, UUID(wid))
        assert view["outcome"] == "Failed" and view["release_state"] == "ReleaseVerified"
        assert len(posts(api, "/jobs")) == 2
        hold = query(h, "SELECT * FROM control.credit_holds")[0]
        assert hold["state"] == "Released" and hold["initial_microcredits"] == 240000
        ledger = query(h, "SELECT * FROM control.ledger ORDER BY id")
        journal.reconcile(str(view["attempt_id"]))
        from gpu_platform_agent.main import cycle

        cycle(journal, http)
        worker.cycle()
        assert query(h, "SELECT * FROM control.ledger ORDER BY id") == ledger
        assert all(
            q["reserved_gpu"] == q["reserved_cpu"] == q["reserved_memory"] == 0
            for q in query(h, "SELECT * FROM control.quota_buckets")
        )
        journal.cleanup(str(view["attempt_id"]))


def test_unregistered_local_capability_cannot_dispatch_probe(volcano):
    directory, identity, _, now, api, backend = volcano
    with CpuJournal(directory, backend, clock=lambda: now[0]) as journal:
        attempt = str(uuid4())
        journal.apply(ddp_cmd(volcano, attempt))
        grant = ddp_cmd(volcano, attempt, "Authorize", 2)
        grant["body"]["payload"]["fault_probe_profile"] = PROBE
        from gpu_platform_agent.journal import digest

        grant["body_hash"] = digest(grant["body"])
        with pytest.raises(ProtocolError, match="unsupported fault probe"):
            journal.apply(grant)
        assert not posts(api, "/podgroups")


def test_probe_delay_is_finite_and_precedes_collective(monkeypatch, capsys):
    import json
    import sys
    from types import ModuleType, SimpleNamespace

    from gpu_platform_agent.volcano_probe import command

    clock = [10.0]
    sync = []
    fake_time = SimpleNamespace(
        monotonic=lambda: clock[0], sleep=lambda amount: clock.__setitem__(0, clock[0] + amount)
    )
    cuda = SimpleNamespace(
        is_available=lambda: True,
        device_count=lambda: 1,
        set_device=lambda _: None,
        synchronize=lambda: sync.append(clock[0]),
    )
    torch = ModuleType("torch")
    torch.cuda = cuda
    torch.set_num_threads = lambda _: None
    torch.ones = lambda *args, **kwargs: object()
    dist = ModuleType("torch.distributed")

    class ReachedCollective(Exception):
        pass

    def collective(*args, **kwargs):
        assert sync == [10.0]
        assert 30 <= clock[0] < 30.11
        raise ReachedCollective

    dist.init_process_group = collective
    parallel = ModuleType("torch.nn.parallel")
    parallel.DistributedDataParallel = object
    monkeypatch.setitem(sys.modules, "torch", torch)
    monkeypatch.setitem(sys.modules, "torch.distributed", dist)
    monkeypatch.setitem(sys.modules, "torch.nn.parallel", parallel)
    monkeypatch.setitem(sys.modules, "time", fake_time)
    monkeypatch.setenv("GPU_PLATFORM_POD_UID", "pod-fixture")
    # Generated program sets NCCL/HOME only inside the fixture process environment.
    for name in (
        "HOME",
        "NCCL_IB_DISABLE",
        "NCCL_NET",
        "NCCL_DEBUG",
        "NCCL_SOCKET_IFNAME",
        "NCCL_P2P_DISABLE",
        "NCCL_SHM_DISABLE",
        "TORCH_NCCL_ASYNC_ERROR_HANDLING",
    ):
        monkeypatch.setenv(name, "fixture")
    with pytest.raises(ReachedCollective):
        exec(command(1, "attempt-fixture", "tcp://fixture:29500"), {})
    events = [json.loads(line) for line in capsys.readouterr().out.splitlines()]
    assert [e["event"] for e in events] == ["GPUReady", "CollectiveStarting"]
    assert all(e["pod_uid"] == "pod-fixture" and e["rank"] == 1 for e in events)
