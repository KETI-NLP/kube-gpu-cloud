"""Volcano lifecycle fault fixtures; not a live cluster/gang acceptance claim."""

import copy
from datetime import timedelta
from uuid import UUID, uuid4

import pytest
from conftest import query
from gpu_platform.adapters.agent_runtime import RoutedRuntime
from gpu_platform.application.worker import Worker
from gpu_platform_agent.cpu_journal import CpuJournal
from gpu_platform_agent.journal import ProtocolError, initialize
from gpu_platform_agent.kubernetes_http import KubernetesError
from gpu_platform_agent.volcano_jobs import VolcanoConfig, VolcanoJobs
from test_agent_transport import drive
from test_cpu_jobs import cpu, enroll  # noqa: F401
from test_ddp_jobs import DDP, GroupApi, ddp, ddp_cmd, saved  # noqa: F401

POOL = "33333333-3333-4333-8333-333333333342"


def spec(h):
    return {
        "project_id": h.project,
        "kind": "ddp-volcano-smoke",
        "resources": {**DDP, "pool_id": POOL},
        "template": {"id": "22222222-2222-4222-8222-222222222227", "version": 1},
        "limits": {"max_allocated_ms": 60000},
    }


class VolcanoAPI(GroupApi):
    def __init__(self, config, now):
        super().__init__(config, now)
        self.group = None
        self.queue = {
            "apiVersion": "scheduling.volcano.sh/v1beta1",
            "kind": "Queue",
            "metadata": {"name": config.queue.name, "uid": config.queue.uid},
            "status": {"state": "Open"},
        }
        self.crash_group = False
        self.lost_group = False
        self.lost_service = False
        self.group_hidden = False
        self.after_group = None
        self.after_service = None

    def request(self, method, path, body=None, *, patch=False):
        if "/queues/" in path:
            self.calls.append((method, path, copy.deepcopy(body)))
            return copy.deepcopy(self.queue)
        if "/podgroups" in path:
            self.calls.append((method, path, copy.deepcopy(body)))
            if method == "GET":
                if "?" in path:
                    return {
                        "items": [copy.deepcopy(self.group)] if self.group else [],
                        "metadata": {},
                    }
                if self.group is None or self.group_hidden:
                    raise KubernetesError(404)
            elif method == "POST":
                assert self.group is None
                self.group = copy.deepcopy(body)
                self.group["metadata"].update(uid=str(uuid4()), resourceVersion="1")
                if self.after_group:
                    self.after_group()
                if self.crash_group:
                    self.crash_group = False
                    raise SystemExit(73)
                if self.lost_group:
                    self.lost_group = False
                    raise OSError("injected lost response")
            elif method == "DELETE":
                assert body["preconditions"]["uid"] == self.group["metadata"]["uid"]
                self.group = None
                return {}
            return copy.deepcopy(self.group)
        if method == "GET" and "/jobs?" in path:
            return {"items": [copy.deepcopy(a.job) for a in self.apis if a.job], "metadata": {}}
        if method == "GET" and "/services?" in path:
            return {"items": [copy.deepcopy(self.service)] if self.service else [], "metadata": {}}
        result = super().request(method, path, body, patch=patch)
        if method == "POST" and path.endswith("/jobs"):
            rank = int(body["metadata"]["name"][-1])
            pod = self.apis[rank].pods[0]
            pod["metadata"].update(copy.deepcopy(body["spec"]["template"]["metadata"]))
            pod["metadata"]["namespace"] = self.config["namespace"]
            pod["metadata"]["ownerReferences"][0].update(
                apiVersion="batch/v1", kind="Job", name=body["metadata"]["name"]
            )
        if method == "POST" and path.endswith("/services"):
            if self.after_service:
                self.after_service()
            if self.lost_service:
                self.lost_service = False
                raise OSError("injected lost response")
        return result


@pytest.fixture
def volcano(ddp):  # noqa: F811
    old, _, config, now, _, _ = ddp
    config = VolcanoConfig(
        {**config.values, "volcano_queue": {"name": "training", "uid": str(uuid4())}}
    )
    directory = old.parent / "volcano-agent"
    identity = initialize(directory, VolcanoJobs.runtime)
    api = VolcanoAPI(config, now[0])
    return directory, identity, config, now, api, VolcanoJobs(api, config)


def start(v, journal, attempt):
    journal.apply(ddp_cmd(v, attempt))
    return journal.apply(ddp_cmd(v, attempt, "Authorize"))


def posts(api, suffix):
    return [c for c in api.calls if c[0] == "POST" and c[1].endswith(suffix)]


def test_kubernetes_job_tracking_finalizer_allows_both_ranks(volcano):
    directory, _, _, _, api, backend = volcano
    original = api.request

    def request(method, path, body=None, *, patch=False):
        result = original(method, path, body, patch=patch)
        if method == "GET" and "/pods?" in path:
            for pod in result["items"]:
                pod["metadata"]["finalizers"].insert(0, "batch.kubernetes.io/job-tracking")
        return result

    api.request = request
    with CpuJournal(directory, backend, clock=lambda: volcano[3][0]) as journal:
        start(volcano, journal, str(uuid4()))
        assert len(posts(api, "/jobs")) == 2


@pytest.mark.parametrize(
    "bad", [[], ["untrusted.example/finalizer"], ["gpu-platform.dev/terminal-evidence"] * 2]
)
def test_unexpected_or_missing_evidence_finalizer_still_rejected(volcano, bad):
    directory, _, _, now, api, backend = volcano
    with CpuJournal(directory, backend, clock=lambda: now[0]) as journal:
        start(volcano, journal, uuid4())
        api.apis[0].pods[0]["metadata"]["finalizers"] = bad
        with pytest.raises(ProtocolError, match="finalizers changed"):
            journal.refresh()
        assert not saved(journal)["release_verified"]


@pytest.mark.parametrize("outcome", ["Succeeded", "Failed", "Cancelled"])
def test_api_worker_credit_all_rank_and_cleanup(h, volcano, submit, outcome):
    _exercise_funded_volcano_lifecycle(h, volcano, submit, outcome, start_window_ms=30000)


@pytest.mark.parametrize("outcome", ["Succeeded", "Failed", "Cancelled"])
def test_cold_start_window_funds_all_ranks_without_charging_the_allowance(
    h, volcano, submit, outcome
):
    _exercise_funded_volcano_lifecycle(h, volcano, submit, outcome, start_window_ms=300000)


def _exercise_funded_volcano_lifecycle(h, volcano, submit, outcome, *, start_window_ms):
    from test_credit_execution import balance, hold, setup
    from test_credit_management import headers

    setup(h)
    rate = str(query(h, "SELECT id FROM control.rate_versions")[0]["id"])
    r = h.client.put(
        f"/api/v1/credit/rate-bindings/{h.project}/ddp-volcano-smoke",
        json={
            "version_id": rate,
            "tier": "test",
            "classes": {"gpu": "gpu", "cpu": "cpu", "memory": "memory"},
            "cleanup_margin_ms": 30000,
            **({"start_window_ms": start_window_ms} if start_window_ms != 30000 else {}),
            "reason": "Volcano fixture",
        },
        headers=headers(h, "volcano-rate"),
    )
    assert r.status_code == 200, r.text
    assert r.json()["start_window_ms"] == start_window_ms
    http = enroll(h, volcano)
    response = submit(body=spec(h))
    assert response.status_code == 202, response.text
    w = response.json()["workload_id"]
    assert response.json()["execution_mode"] == VolcanoJobs.runtime
    worker = Worker(h.db.uow, RoutedRuntime(h.db.uow, h.runtime))
    directory, _, _, now, api, backend = volcano
    with CpuJournal(directory, backend, clock=lambda: now[0]) as journal:
        view = drive(h, worker, journal, http, w, "Running")
        assert hold(h)["initial_microcredits"] == {30000: 240000, 300000: 780000}[start_window_ms]
        grant = query(h, "SELECT * FROM control.grants")[0]
        assert grant["remaining_ms"] == 60000
        assert hold(h)["valid_until"] == grant["start_before"] + timedelta(
            milliseconds=grant["remaining_ms"] + 30000
        )
        assert h.service.usage(h.token, UUID(h.project))["reserved_gpu_units"] == 2
        assert len(posts(api, "/podgroups")) == 1 and len(posts(api, "/jobs")) == 2
        assert all(
            a.job["spec"]["template"]["spec"]["schedulerName"] == "volcano" for a in api.apis
        )
        pins = query(h, "SELECT body FROM control.attempt_group_pins")[0]["body"]
        assert pins["podgroup_uid"] == api.group["metadata"]["uid"]
        if outcome == "Cancelled":
            h.service.cancel(h.token, UUID(w), "both", 1, "stop")
            drive(h, worker, journal, http, w, "Stopping")
            assert all(a.job["spec"]["activeDeadlineSeconds"] == 1 for a in api.apis)
        api.apis[0].finish(outcome != "Failed")
        now[0] += 2000
        journal.refresh()
        assert not saved(journal)["release_verified"]
        assert hold(h)["state"] != "Released"
        api.apis[1].finish(outcome == "Succeeded")
        view = drive(h, worker, journal, http, w, "Finished")
        assert view["outcome"] == outcome
        assert hold(h)["state"] == "Released" and hold(h)["finalized_microcredits"] == 2000
        assert balance(h)["available_microcredits"] == "1998000"
        assert query(h, "SELECT count(*) n FROM control.ledger")[0]["n"] == 2
        journal.cleanup(str(view["attempt_id"]))
        journal.cleanup(str(view["attempt_id"]))
        assert api.group is None and api.service is None and all(a.job is None for a in api.apis)


@pytest.mark.parametrize("point", ["group", "service"])
def test_lost_create_response_never_posts_twice(volcano, point):
    directory, _, _, now, api, backend = volcano
    attempt = uuid4()
    setattr(api, "lost_" + point, True)
    with CpuJournal(directory, backend, clock=lambda: now[0]) as j:
        with pytest.raises(OSError):
            start(volcano, j, attempt)
        assert not saved(j)["release_verified"]
    with CpuJournal(directory, backend, clock=lambda: now[0]) as j:
        j.apply(ddp_cmd(volcano, attempt, "Authorize"))
        assert len(posts(api, "/podgroups")) == 1
        assert len(posts(api, "/services")) <= 1
        assert not posts(api, "/jobs")  # failure is an abort; recovered root is never a fresh grant
        assert saved(j)["release_verified"]


def test_process_death_group_create_recovers_uid_without_duplicate(volcano):
    directory, _, _, now, api, backend = volcano
    attempt = uuid4()
    api.crash_group = True
    with CpuJournal(directory, backend, clock=lambda: now[0]) as j:
        with pytest.raises(SystemExit):
            start(volcano, j, attempt)
    with CpuJournal(directory, backend, clock=lambda: now[0]) as j:
        result = j.apply(ddp_cmd(volcano, attempt, "Authorize"))["result"]
        assert len(result["allocations"]) == 2
        assert len(posts(api, "/podgroups")) == 1 and len(posts(api, "/jobs")) == 2


def test_unknown_group_and_late_appearance_never_recreates_or_runs(volcano):
    directory, _, _, now, api, backend = volcano
    attempt = uuid4()
    api.lost_group = True
    with CpuJournal(directory, backend, clock=lambda: now[0]) as j:
        with pytest.raises(OSError):
            start(volcano, j, attempt)
        api.group_hidden = True
        with pytest.raises(ProtocolError):
            j.apply(ddp_cmd(volcano, attempt, "Stop", 2))
        assert not saved(j)["release_verified"]
        assert len(posts(api, "/podgroups")) == 1
        api.group_hidden = False
        j.refresh()
        assert saved(j)["release_verified"] and not posts(api, "/jobs")
        j.cleanup(str(attempt))
        assert api.group is None


@pytest.mark.parametrize("point", ["before-group", "after-group", "after-service"])
def test_start_window_expiry_no_child_gpu_jobs(volcano, point):
    directory, _, _, now, api, backend = volcano
    attempt = uuid4()
    auth = ddp_cmd(volcano, attempt, "Authorize")
    with CpuJournal(directory, backend, clock=lambda: now[0]) as j:
        j.apply(ddp_cmd(volcano, attempt))
        if point == "before-group":
            j.record_intent(auth)
            now[0] += 31000
        else:
            setattr(api, "after_" + point.split("-")[1], lambda: now.__setitem__(0, now[0] + 31000))
        j.apply(auth)
        assert not posts(api, "/jobs")
        assert saved(j)["release_verified"]
        j.cleanup(str(attempt))


@pytest.mark.parametrize(
    "fault",
    [
        "group-missing",
        "group-replaced",
        "group-queue",
        "job-owner",
        "pod-group",
        "pod-security",
        "missing-pod",
    ],
)
def test_fault_holds_release_and_stops_healthy_peer(volcano, fault):
    directory, _, _, now, api, backend = volcano
    attempt = uuid4()
    with CpuJournal(directory, backend, clock=lambda: now[0]) as j:
        start(volcano, j, attempt)
        if fault == "group-missing":
            api.group = None
        elif fault == "group-replaced":
            api.group["metadata"]["uid"] = str(uuid4())
        elif fault == "group-queue":
            api.group["spec"]["queue"] = "foreign"
        elif fault == "job-owner":
            api.apis[1].job["metadata"]["ownerReferences"][0]["uid"] = str(uuid4())
        elif fault == "pod-group":
            api.apis[1].pods[0]["metadata"]["annotations"]["scheduling.k8s.io/group-name"] = (
                "foreign"
            )
        elif fault == "pod-security":
            api.apis[1].pods[0]["spec"]["containers"][0]["securityContext"]["privileged"] = True
        else:
            api.apis[1].pods = []
        with pytest.raises(ProtocolError):
            j.refresh()
        assert not saved(j)["release_verified"]
        assert api.apis[0].job["spec"]["activeDeadlineSeconds"] == 1
        with pytest.raises(ProtocolError):
            j.cleanup(str(attempt))


@pytest.mark.parametrize("fault", ["closed", "uid", "scope"])
def test_queue_gate_has_no_workload_creates(volcano, fault):
    directory, _, _, now, api, backend = volcano
    if fault == "closed":
        api.queue["status"]["state"] = "Closed"
    elif fault == "uid":
        api.queue["metadata"]["uid"] = str(uuid4())
    else:
        api.queue["metadata"]["namespace"] = "foreign"
    with CpuJournal(directory, backend, clock=lambda: now[0]) as j:
        with pytest.raises(ProtocolError):
            start(volcano, j, uuid4())
        assert not posts(api, "/jobs") and not posts(api, "/podgroups")


def test_closed_queue_does_not_obstruct_stop(volcano):
    directory, _, _, now, api, backend = volcano
    attempt = uuid4()
    with CpuJournal(directory, backend, clock=lambda: now[0]) as j:
        start(volcano, j, attempt)
        api.queue["status"]["state"] = "Closed"
        j.apply(ddp_cmd(volcano, attempt, "Stop", 2))
        assert all(a.job["spec"]["activeDeadlineSeconds"] == 1 for a in api.apis)
        for a in api.apis:
            a.finish()
        now[0] += 2000
        j.refresh()
        assert saved(j)["release_verified"]


def test_scope_inventory_tracks_podgroup_orphan(volcano):
    directory, _, _, now, api, backend = volcano
    with CpuJournal(directory, backend, clock=lambda: now[0], inventory=True) as j:
        assert j.inventory()["counts"]["podgroups"] == 0
        start(volcano, j, uuid4())
        report = j.inventory()
        assert report["counts"] == {"jobs": 2, "pods": 2, "services": 1, "podgroups": 1}
        assert not report["issues"]
        api.group["metadata"]["uid"] = str(uuid4())
        report = j.inventory()
        assert any(
            i["kind"] == "PodGroup" and i["reason"] == "UIDConflict" for i in report["issues"]
        )
        assert report["quarantined"]


@pytest.mark.parametrize("type_meta", [{}, {"kind": "Pod"}, {"apiVersion": "other/v1"}])
def test_service_list_type_metadata(volcano, type_meta):
    directory, _, _, now, api, backend = volcano
    original = api.request

    def request(method, path, body=None, *, patch=False):
        result = original(method, path, body, patch=patch)
        if method == "GET" and "/services?" in path:
            for service in result["items"]:
                service.pop("apiVersion", None)
                service.pop("kind", None)
                service.update(type_meta)
        return result

    api.request = request
    with CpuJournal(directory, backend, clock=lambda: now[0], inventory=True) as journal:
        assert not journal.inventory()["issues"]
        start(volcano, journal, uuid4())
        report = journal.inventory()
        assert report["quarantined"] is bool(type_meta)
        assert bool(report["issues"]) is bool(type_meta)


def test_config_rebinding_queue_rejected(volcano):
    directory, _, config, _, api, backend = volcano
    with CpuJournal(directory, backend):
        pass
    values = copy.deepcopy(config.values)
    values["volcano_queue"]["uid"] = str(uuid4())
    with pytest.raises(ProtocolError, match="configuration changed"):
        CpuJournal(directory, VolcanoJobs(api, VolcanoConfig(values)))


@pytest.mark.parametrize(
    "mutation", ["pool", "kind", "version", "resources", "epochs", "queue", "report"]
)
def test_api_rejects_wrong_or_unsupported_profile(h, volcano, submit, mutation):
    enroll(h, volcano)
    body = spec(h)
    if mutation == "pool":
        body["resources"]["pool_id"] = DDP["pool_id"]
    elif mutation == "kind":
        body["kind"] = "ddp-smoke"
    elif mutation == "version":
        body["template"]["version"] = 2
    elif mutation == "resources":
        body["resources"]["nodes"] = 1
    elif mutation == "epochs":
        body["parameters"] = {"epochs": 2}
    elif mutation == "queue":
        body["queue"] = "arbitrary"
    else:
        body["reporting"] = {"required": True}
    assert submit(body=body).status_code == 422
    assert not query(h, "SELECT * FROM control.reservations")


def test_independent_legacy_recovery_is_rejected():
    from gpu_platform.adapters.postgres.recovery import Recovery
    from gpu_platform.domain.models import Problem

    with pytest.raises(Problem, match="UnsupportedRecoveryProfile"):
        Recovery(None).challenge(None, {"execution_mode": VolcanoJobs.runtime}, None, "wrong")


def test_api_canonical_quantities_and_pending_gang_no_usage(volcano):
    directory, _, _, now, api, backend = volcano
    attempt = uuid4()
    api.after_group = lambda: api.group["spec"].update(
        minResources={"cpu": "4", "memory": "8Gi", "nvidia.com/gpu": "2"}
    )
    with CpuJournal(directory, backend, clock=lambda: now[0]) as j:
        start(volcano, j, attempt)
        # New journal/attempt is used for Pending: no preceding allocation can disappear.
    other = directory.parent / "pending-agent"
    identity = initialize(other, backend.runtime)
    v = (other, identity, volcano[2], now, api, backend)
    api.group = None
    api.service = None
    for a in api.apis:
        a.job = None
        a.pods = []
    original = api.request

    def pending(method, path, body=None, *, patch=False):
        result = original(method, path, body, patch=patch)
        if method == "POST" and path.endswith("/jobs"):
            i = int(body["metadata"]["name"][-1])
            api.apis[i].pods[0]["status"] = {"phase": "Pending"}
        return result

    api.request = pending
    attempt = uuid4()
    with CpuJournal(other, backend, clock=lambda: now[0]) as j:
        result = start(v, j, attempt)["result"]
        assert not result["allocations"] and not result["release_verified"]
        j.apply(ddp_cmd(v, attempt, "Stop", 2))
        assert not saved(j)["release_verified"]  # absence/unscheduled alone is not release evidence


def test_queue_closed_between_group_and_children_blocks_new_jobs(volcano):
    directory, _, _, now, api, backend = volcano
    api.after_group = lambda: api.queue["status"].update(state="Closed")
    with CpuJournal(directory, backend, clock=lambda: now[0]) as j:
        with pytest.raises(ProtocolError):
            start(volcano, j, uuid4())
        assert len(posts(api, "/podgroups")) == 1
        assert not posts(api, "/services") and not posts(api, "/jobs")


def test_unjournaled_group_is_quarantined_not_adopted(volcano):
    directory, _, _, now, api, backend = volcano
    attempt = uuid4()
    api.group = backend.manifest(str(attempt), DDP, 60)["plan"]["podgroup"]
    api.group["metadata"].update(uid=str(uuid4()), resourceVersion="1")
    with CpuJournal(directory, backend, clock=lambda: now[0], inventory=True) as j:
        report = j.inventory()
        assert report["issues"][0]["reason"] == "UnjournaledObject"
        with pytest.raises(ProtocolError):
            start(volcano, j, attempt)
        assert not posts(api, "/podgroups") and not posts(api, "/jobs")


@pytest.mark.parametrize("point", ["before-dispatch", "after-group-uid", "after-rank-uid"])
def test_journal_commit_failure_cannot_duplicate_or_publish_release(volcano, point, monkeypatch):
    directory, _, _, now, api, backend = volcano
    attempt = uuid4()
    with CpuJournal(directory, backend, clock=lambda: now[0]) as j:
        j.apply(ddp_cmd(volcano, attempt))
        auth = ddp_cmd(volcano, attempt, "Authorize")
        j.record_intent(auth)
        store = j.store_state

        def failure(attempt, command, state):
            hit = (
                point == "before-dispatch"
                and state.get("podgroup_attempted")
                or point == "after-group-uid"
                and state.get("podgroup_uid")
                or point == "after-rank-uid"
                and any(r.get("job_uid") for r in state.get("ranks", []))
            )
            if hit:
                raise SystemExit(74)
            return store(attempt, command, state)

        monkeypatch.setattr(j, "store_state", failure)
        with pytest.raises(SystemExit):
            j.reconcile(str(attempt))
        assert not saved(j)["release_verified"]
    with CpuJournal(directory, backend, clock=lambda: now[0]) as j:
        j.apply(auth)
        assert len(posts(api, "/podgroups")) == 1
        assert len(posts(api, "/jobs")) == 2


def test_group_cleanup_waits_for_rank_gc(volcano):
    directory, _, _, now, api, backend = volcano
    attempt = uuid4()
    with CpuJournal(directory, backend, clock=lambda: now[0]) as j:
        start(volcano, j, attempt)
        for a in api.apis:
            a.finish()
        now[0] += 2000
        j.refresh()
        original = api.request

        def slow_delete(method, path, body=None, *, patch=False):
            if method == "DELETE" and "/jobs/" in path:
                return {}
            return original(method, path, body, patch=patch)

        api.request = slow_delete
        with pytest.raises(ProtocolError, match="cleanup still pending"):
            j.cleanup(str(attempt))
        assert api.group is not None
        api.request = original
        j.cleanup(str(attempt))
        assert api.group is None


def test_rendered_rbac_is_namespace_and_named_queue_only(volcano):
    from gpu_platform_agent.volcano_rbac import render

    config = volcano[2]
    items = render(config)["items"]
    assert len(items) == 4
    role, binding, cluster_role, cluster_binding = items
    assert role["metadata"]["namespace"] == config["namespace"]
    assert role["rules"][0]["resources"] == ["podgroups"]
    assert set(role["rules"][0]["verbs"]) == {"get", "list", "create", "delete"}
    assert cluster_role["rules"] == [
        {
            "apiGroups": ["scheduling.volcano.sh"],
            "resources": ["queues"],
            "resourceNames": [config.queue.name],
            "verbs": ["get"],
        }
    ]
    assert (
        binding["subjects"]
        == cluster_binding["subjects"]
        == [
            {
                "kind": "ServiceAccount",
                "name": "agent-execution",
                "namespace": config["namespace"],
            }
        ]
    )
