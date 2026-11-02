"""Two-rank fault fixtures; physical DDP acceptance is recorded separately."""

import copy
import json
from datetime import timedelta
from uuid import UUID, uuid4

import pytest
from conftest import query
from gpu_platform.adapters.agent_runtime import RoutedRuntime
from gpu_platform.application.worker import Worker
from gpu_platform_agent.cpu_journal import CpuJournal
from gpu_platform_agent.ddp_jobs import DdpConfig, DdpJobs
from gpu_platform_agent.journal import ProtocolError, digest, initialize, iso
from gpu_platform_agent.kubernetes_http import KubernetesError
from test_agent_transport import drive
from test_cpu_jobs import cmd, cpu, enroll  # noqa: F401
from test_gpu_jobs import GpuApi

DDP = {
    "pool_id": "33333333-3333-4333-8333-333333333340",
    "nodes": 2,
    "gpu_per_node": 1,
    "cpu_millicores_per_node": 2000,
    "memory_bytes_per_node": 4294967296,
    "sharing": "exclusive",
}


def ddp_spec(h):
    return {
        "project_id": h.project,
        "kind": "ddp-smoke",
        "resources": dict(DDP),
        "template": {"id": "22222222-2222-4222-8222-222222222226", "version": 1},
        "limits": {"max_allocated_ms": 60000},
    }


class GroupApi:
    def __init__(self, config, now):
        self.config = config
        self.apis = [GpuApi(c, now) for c in config.rank_configs]
        self.service = None
        self.calls = []
        self.crash_rank = None

    def request(self, method, path, body=None, *, patch=False):
        self.calls.append((method, path, copy.deepcopy(body)))
        if "/services" in path:
            if method == "GET":
                if self.service is None:
                    raise KubernetesError(404)
            elif method == "POST":
                self.service = copy.deepcopy(body)
                self.service["metadata"].update(uid=str(uuid4()), resourceVersion="1")
                if self.service["spec"].get("type") == "ClusterIP":
                    self.service["spec"]["clusterIP"] = "10.43.1.20"
            elif method == "DELETE":
                assert body["preconditions"]["uid"] == self.service["metadata"]["uid"]
                self.service = None
            return copy.deepcopy(self.service)
        if "/pods?" in path:
            return {
                "items": [copy.deepcopy(p) for api in self.apis for p in api.pods],
                "metadata": {},
            }
        if "/nodes/" in path:
            i = next(
                i
                for i, c in enumerate(self.config.rank_configs)
                if path.endswith("/" + c["node_name"])
            )
            result = self.apis[i].request(method, path, body, patch=patch)
            result["status"]["nodeInfo"] = {"architecture": self.config["ranks"][i]["architecture"]}
            return result
        i = 0
        if "/jobs" in path:
            name = body["metadata"]["name"] if method == "POST" else path.rsplit("/", 1)[-1]
            i = int(name[-1])
        elif "/pods/" in path:
            i = next(
                i
                for i, a in enumerate(self.apis)
                if any(p["metadata"]["name"] == path.rsplit("/", 1)[-1] for p in a.pods)
            )
        result = self.apis[i].request(method, path, body, patch=patch)
        if method == "POST" and path.endswith("/jobs"):
            self.apis[i].pods[0]["metadata"]["name"] = f"rank-{i}"
            if self.crash_rank == i:
                self.crash_rank = None
                raise SystemExit(73)
        return result


@pytest.fixture
def ddp(cpu):  # noqa: F811
    directory, _, cfg, now, _, _ = cpu
    common = {k: v for k, v in cfg.values.items() if k not in {"node_name", "node_uid", "image"}}
    config = DdpConfig(
        {
            **common,
            "ranks": [
                {
                    "node_name": f"node-{i}",
                    "node_uid": str(uuid4()),
                    "architecture": arch,
                    "image": "registry.invalid/torch@sha256:" + str(i + 1) * 64,
                }
                for i, arch in enumerate(["amd64", "arm64"])
            ],
        }
    )
    directory = directory.parent / "ddp-agent"
    identity = initialize(directory, DdpJobs.runtime)
    api = GroupApi(config, now[0])
    return directory, identity, config, now, api, DdpJobs(api, config)


def ddp_cmd(ddp, attempt, action="Prepare", generation=1):
    c = cmd(ddp, attempt, action, generation)
    if action == "Authorize":
        c["body"]["payload"].update(resources=DDP, resource_hash=digest(DDP))
        c["body_hash"] = digest(c["body"])
    return c


def saved(journal):
    return json.loads(journal.c.execute("SELECT state FROM executions").fetchone()[0])


@pytest.mark.parametrize("outcome", ["Succeeded", "Failed", "Cancelled"])
def test_all_rank_release_credit_and_gpu_time_sum(h, ddp, submit, outcome):
    _exercise_funded_rank_lifecycle(h, ddp, submit, outcome, start_window_ms=30000)


@pytest.mark.parametrize("outcome", ["Succeeded", "Failed", "Cancelled"])
def test_cold_start_window_funds_all_ranks_without_charging_the_allowance(h, ddp, submit, outcome):
    _exercise_funded_rank_lifecycle(h, ddp, submit, outcome, start_window_ms=300000)


def _exercise_funded_rank_lifecycle(h, ddp, submit, outcome, *, start_window_ms):
    from test_credit_execution import balance, hold, setup
    from test_credit_management import headers

    setup(h)
    version = str(query(h, "SELECT id FROM control.rate_versions")[0]["id"])
    response = h.client.put(
        f"/api/v1/credit/rate-bindings/{h.project}/ddp-smoke",
        json={
            "version_id": version,
            "tier": "test",
            "classes": {"gpu": "gpu", "cpu": "cpu", "memory": "memory"},
            "cleanup_margin_ms": 30000,
            **({"start_window_ms": start_window_ms} if start_window_ms != 30000 else {}),
            "reason": "DDP fixture",
        },
        headers=headers(h, "ddp-binding"),
    )
    assert response.status_code == 200, response.text
    assert response.json()["start_window_ms"] == start_window_ms
    http = enroll(h, ddp)
    response = submit(body=ddp_spec(h))
    assert response.status_code == 202, response.text
    w = response.json()["workload_id"]
    worker = Worker(h.db.uow, RoutedRuntime(h.db.uow, h.runtime))
    directory, _, _, now, api, backend = ddp
    with CpuJournal(directory, backend, clock=lambda: now[0]) as journal:
        drive(h, worker, journal, http, w, "Running")
        assert h.service.usage(h.token, UUID(h.project))["reserved_gpu_units"] == 2
        # Two GPUs at 1,000 microcredits/s: startup + 60s runtime + 30s cleanup.
        reserved = hold(h)
        assert reserved["initial_microcredits"] == {30000: 240000, 300000: 780000}[start_window_ms]
        grant = query(h, "SELECT * FROM control.grants")[0]
        assert grant["remaining_ms"] == 60000
        assert reserved["valid_until"] == grant["start_before"] + timedelta(
            milliseconds=grant["remaining_ms"] + 30000
        )
        if outcome == "Cancelled":
            h.service.cancel(h.token, UUID(w), "stop both", 1, "cancel-ddp")
            drive(h, worker, journal, http, w, "Stopping")
            assert all(a.job["spec"]["activeDeadlineSeconds"] == 1 for a in api.apis)
        api.apis[0].finish(outcome != "Failed")
        now[0] += 2000
        journal.refresh()
        assert not saved(journal)["release_verified"]
        assert hold(h)["state"] != "Released"
        if outcome == "Failed":
            assert api.apis[1].job["spec"]["activeDeadlineSeconds"] == 1
        api.apis[1].finish(outcome == "Succeeded")
        api.apis[1].pods[0]["status"]["containerStatuses"][0]["state"]["terminated"][
            "finishedAt"
        ] = iso(api.apis[1].now + 3000)
        now[0] += 2000
        view = drive(h, worker, journal, http, w, "Finished")
        assert view["outcome"] == outcome, view
        assert view["release_state"] == "ReleaseVerified"
        assert view["time"]["consumed_ms"] == 3000
        assert not view["time"]["provisional"]
        usage = h.service.usage(h.token, UUID(h.project))
        assert usage["settled_gpu_ms"] == "4000"
        assert usage["settled_cpu_millicore_ms"] == "8000000"
        assert usage["reserved_gpu_units"] == 0
        assert hold(h)["state"] == "Released" and hold(h)["finalized_microcredits"] == 4000
        assert balance(h)["available_microcredits"] == "1996000"
        assert query(h, "SELECT count(*) n FROM control.ledger")[0]["n"] == 2
        journal.cleanup(str(view["attempt_id"]))
        assert all(a.job is None for a in api.apis) and api.service is None
        journal.cleanup(str(view["attempt_id"]))  # Repeat after complete cleanup/response loss.


@pytest.mark.parametrize("rank", [0, 1])
def test_restart_after_rank_create_process_death_does_not_duplicate(ddp, rank):
    directory, _, _, now, api, backend = ddp
    attempt = uuid4()
    auth = ddp_cmd(ddp, attempt, "Authorize")
    with CpuJournal(directory, backend, clock=lambda: now[0]) as journal:
        journal.apply(ddp_cmd(ddp, attempt))
        api.crash_rank = rank
        with pytest.raises(SystemExit):
            journal.apply(auth)
    with CpuJournal(directory, backend, clock=lambda: now[0]) as journal:
        result = journal.apply(auth)["result"]
        assert len(result["allocations"]) == 2
        assert len([c for c in api.calls if c[0] == "POST" and c[1].endswith("/jobs")]) == 2
        assert not saved(journal).get("group_failed")


@pytest.mark.parametrize(
    "fault",
    [
        "missing-pod",
        "missing-job",
        "replacement-job",
        "node-down",
        "bad-mount",
        "rendezvous-replaced",
    ],
)
def test_partial_unknown_retains_group_and_stops_peer(ddp, fault):
    directory, _, _, now, api, backend = ddp
    attempt = uuid4()
    with CpuJournal(directory, backend, clock=lambda: now[0]) as journal:
        journal.apply(ddp_cmd(ddp, attempt))
        journal.apply(ddp_cmd(ddp, attempt, "Authorize"))
        if fault == "missing-pod":
            api.apis[1].pods = []
        elif fault == "missing-job":
            api.apis[1].job = None
        elif fault == "replacement-job":
            api.apis[1].job["metadata"]["uid"] = str(uuid4())
        elif fault == "node-down":
            api.apis[1].ready = False
        elif fault == "bad-mount":
            api.apis[1].pods[0]["spec"]["volumes"][0] = {"name": "tmp", "hostPath": {"path": "/"}}
        else:
            api.service["metadata"]["uid"] = str(uuid4())
        with pytest.raises(ProtocolError):
            journal.refresh()
        assert not saved(journal)["release_verified"]
        assert api.apis[0].job["spec"]["activeDeadlineSeconds"] == 1
        with pytest.raises(ProtocolError):
            journal.cleanup(str(attempt))


@pytest.mark.parametrize(
    "mutation",
    [
        "same-node",
        "same-uid",
        "mutable-image",
        "extra-rank",
        "wrong-arch",
        "extra-field",
        "hold-bool",
    ],
)
def test_ddp_config_rejects_unpinned_topology(ddp, mutation):
    values = copy.deepcopy(ddp[2].values)
    if mutation == "same-node":
        values["ranks"][1]["node_name"] = values["ranks"][0]["node_name"]
    elif mutation == "same-uid":
        values["ranks"][1]["node_uid"] = values["ranks"][0]["node_uid"]
    elif mutation == "mutable-image":
        values["ranks"][1]["image"] = "image:latest"
    elif mutation == "extra-rank":
        values["ranks"].append(copy.deepcopy(values["ranks"][0]))
    elif mutation == "wrong-arch":
        values["ranks"][1]["architecture"] = "unknown"
    elif mutation == "extra-field":
        values["user_command"] = "arbitrary"
    else:
        values["hold_seconds"] = True
    with pytest.raises(ProtocolError):
        DdpConfig(values)


def test_ddp_profile_cannot_be_submitted_to_single_gpu_or_with_partial_envelope(h, ddp, submit):
    assert submit(body=ddp_spec(h)).status_code == 422
    enroll(h, ddp)
    for change in (
        {"nodes": 1},
        {"gpu_per_node": 2},
        {"memory_bytes_per_node": 2147483648},
        {"pool_id": "33333333-3333-4333-8333-333333333338"},
    ):
        spec = ddp_spec(h)
        spec["resources"].update(change)
        assert submit(body=spec).status_code == 422
    spec = ddp_spec(h)
    spec["limits"]["max_allocated_ms"] = 60001
    assert submit(body=spec).status_code == 422
    spec = ddp_spec(h)
    spec["parameters"] = {"epochs": 2}
    assert submit(body=spec).status_code == 422
    assert submit(body=ddp_spec(h)).status_code == 202


def test_single_node_independent_recovery_cannot_release_ddp():
    from gpu_platform.adapters.postgres.recovery import Recovery
    from gpu_platform.domain.models import Problem

    with pytest.raises(Problem, match="UnsupportedRecoveryProfile"):
        Recovery(None).challenge(None, {"execution_mode": DdpJobs.runtime}, None, "wrong proof")


def test_ddp_and_single_gpu_share_physical_reservation_scope(h, ddp, submit):
    http = enroll(h, ddp)
    response = submit(body=ddp_spec(h))
    assert response.status_code == 202
    directory, _, _, now, _, backend = ddp
    worker = Worker(h.db.uow, RoutedRuntime(h.db.uow, h.runtime))
    with CpuJournal(directory, backend, clock=lambda: now[0]) as journal:
        drive(h, worker, journal, http, response.json()["workload_id"], "Running")
    scopes = query(
        h,
        "SELECT p.id,p.physical_id,q.reserved_gpu,q.gpu_cap FROM control.pools p JOIN control.quota_buckets q ON q.scope_id=p.physical_id AND q.scope_type='physical' WHERE p.id IN ('33333333-3333-4333-8333-333333333338','33333333-3333-4333-8333-333333333340')",
    )
    assert len(scopes) == 2 and len({r["physical_id"] for r in scopes}) == 1
    assert all(r["reserved_gpu"] == r["gpu_cap"] == 2 for r in scopes)


def test_changed_rank_config_cannot_rebind_existing_journal(ddp):
    directory, _, cfg, now, api, backend = ddp
    with CpuJournal(directory, backend, clock=lambda: now[0]):
        pass
    changed = copy.deepcopy(cfg.values)
    changed["ranks"][1]["image"] = "registry.invalid/torch@sha256:" + "a" * 64
    with pytest.raises(ProtocolError, match="configuration changed"):
        CpuJournal(directory, DdpJobs(api, DdpConfig(changed)))


def test_crash_between_rank_refreshes_cannot_publish_unverified_group(ddp, monkeypatch):
    directory, _, _, now, api, backend = ddp
    attempt = uuid4()
    with CpuJournal(directory, backend, clock=lambda: now[0]) as journal:
        journal.apply(ddp_cmd(ddp, attempt))
        journal.apply(ddp_cmd(ddp, attempt, "Authorize"))
        api.apis[1].finish()
        now[0] += 2000
        journal.refresh()
        assert saved(journal)["ranks"][1]["release_verified"]
        api.apis[0].finish()
        original = backend.ranks[1].reconcile

        def crash(*args, **kwargs):
            raise SystemExit(73)

        monkeypatch.setattr(backend.ranks[1], "reconcile", crash)
        with pytest.raises(SystemExit):
            journal.refresh()
        assert not saved(journal)["release_verified"]
    monkeypatch.setattr(backend.ranks[1], "reconcile", original)
    api.apis[1].job["metadata"]["uid"] = str(uuid4())
    with CpuJournal(directory, backend, clock=lambda: now[0]) as journal:
        with pytest.raises(ProtocolError):
            journal.refresh()
        assert not saved(journal)["release_verified"]
