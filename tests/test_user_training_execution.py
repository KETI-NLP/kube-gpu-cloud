"""Public API/worker/SQLite/credit training journeys with an injected Kubernetes API."""

import copy
from datetime import UTC, datetime, timedelta
from types import SimpleNamespace
from uuid import UUID, uuid4

import pytest
from gpu_platform.adapters.agent_runtime import RoutedRuntime
from gpu_platform.application.worker import Worker
from gpu_platform_agent.cpu_journal import CpuJournal
from gpu_platform_agent.journal import iso
from gpu_platform_agent.user_training_config import UserTrainingConfig
from gpu_platform_agent.user_training_jobs import UserTrainingJobs
from gpu_platform_agent.user_training_route import build_route
from test_agent_routes import post, registration
from test_agent_transport import Http, ready
from test_user_cpu_execution import drive_user, start, status
from test_user_submissions import POOL, cancel, configure_credit, create, installed, sql
from test_user_training_jobs import TrainingApi
from test_user_training_jobs import training as training


def prepare_training(h, training, amount="2000000"):
    bundle, spec, policy = training
    directory, identity, cfg, now, _, _ = bundle
    values = copy.deepcopy(cfg.values)
    values.update(project_id=h.project, pool_id=POOL)
    cfg = UserTrainingConfig(values)
    spec.update(project_id=h.project, max_allocated_seconds=60)
    spec["resources"].update(
        pool_id=POOL,
        gpu_per_node=1,
        processes_per_node=1,
        cpu_millicores_per_node=1000,
        memory_bytes_per_node=1073741824,
    )
    api = TrainingApi(cfg, now[0])
    route = build_route(cfg.values, (datetime.now(UTC) + timedelta(hours=1)).isoformat())
    body = registration(h, identity, cfg, directory, route)
    response = post(h, body)
    assert response.status_code == 201, response.text
    installed(h)
    configure_credit(h, kind="user-torchrun", amount=amount)
    return SimpleNamespace(
        directory=directory,
        identity=identity,
        cfg=cfg,
        now=now,
        api=api,
        route=route,
        body=body,
        spec=spec,
        backend=UserTrainingJobs(api, cfg),
        http=Http(h, identity, (directory / "agent.token").read_text()),
    )


@pytest.fixture
def training_execution(h, training):
    return prepare_training(h, training)


@pytest.mark.parametrize("ending", ["success", "failed", "cancel", "timeout", "native-timeout"])
def test_public_training_journey_all_rank_credit_and_cleanup(h, training_execution, ending):
    r = training_execution
    row = create(h, r.spec).json()
    response = start(h, row)
    assert response.status_code == 200, response.text
    assert response.json() == start(h, row).json()
    assert response.json()["execution"]["agent_id"] == r.identity["agent_id"]
    worker = Worker(h.db.uow, RoutedRuntime(h.db.uow, h.runtime))
    with CpuJournal(r.directory, r.backend, clock=lambda: r.now[0], inventory=True) as journal:
        active = drive_user(h, worker, journal, r.http, row, "Running")
        assert h.service.usage(h.token, UUID(h.project))["reserved_gpu_units"] == 2
        assert sql(h, "SELECT coordinator,execution_mode FROM control.workloads") == [
            ("user-training", UserTrainingJobs.runtime)
        ]
        assert not sql(h, "SELECT * FROM fake_runtime.executions")
        if ending == "cancel":
            assert cancel(h, active, revision=active["revision"]).status_code == 200
            from gpu_platform_agent.main import cycle

            ready(h)
            worker.cycle()
            cycle(journal, r.http)
        elif ending == "timeout":
            r.now[0] += 61000
            from gpu_platform_agent.main import cycle

            cycle(journal, r.http)
            worker.cycle()
        r.api.apis[0].finish(ending == "success")
        if ending == "native-timeout":
            r.api.apis[0].job["status"]["conditions"][0]["reason"] = "DeadlineExceeded"
        r.now[0] += 2000
        from gpu_platform_agent.main import cycle

        cycle(journal, r.http)
        worker.cycle()
        assert status(h, row)["reservation_active"]
        assert sql(h, "SELECT state FROM control.credit_holds")[0][0] != "Released"
        r.api.apis[1].finish(ending == "success")
        r.api.apis[1].pods[0]["status"]["containerStatuses"][0]["state"]["terminated"][
            "finishedAt"
        ] = iso(r.api.apis[1].now + 3000)
        r.now[0] += 2000
        final = drive_user(h, worker, journal, r.http, row, "Finished")
        assert (
            final["execution"]["outcome"]
            == {
                "success": "Succeeded",
                "failed": "Failed",
                "cancel": "Cancelled",
                "timeout": "TimedOut",
                "native-timeout": "TimedOut",
            }[ending]
        )
        assert final["execution"]["release_state"] == "ReleaseVerified"
        response = h.client.get(
            "/api/v1/usage", params={"project_id": h.project}, headers=h.headers
        )
        assert response.status_code == 200, response.text
        usage = response.json()
        assert usage["execution_mode"] == UserTrainingJobs.runtime
        assert usage["evidence"] == "kubernetes_api_observation"
        assert usage["settled_gpu_ms"] == "4000"
        assert usage["settled_cpu_millicore_ms"] == "4000000"
        assert usage["reserved_gpu_units"] == 0
        assert sql(h, "SELECT count(*) FROM control.ledger") == [(2,)]
        assert sql(h, "SELECT state,finalized_microcredits FROM control.credit_holds") == [
            ("Released", 4000)
        ]
        before = sql(h, "SELECT to_jsonb(x) FROM control.ledger x ORDER BY id")
        cycle(journal, r.http)
        worker.cycle()
        assert before == sql(h, "SELECT to_jsonb(x) FROM control.ledger x ORDER BY id")
        journal.cleanup(final["execution"]["attempt_id"])
        assert not r.api.objects and all(a.job is None for a in r.api.apis)


def add_route(h, r, tmp_path, *, changes=None, config_changes=None):
    from gpu_platform_agent.journal import initialize

    directory = tmp_path / uuid4().hex
    identity = initialize(directory, UserTrainingJobs.runtime)
    cfg = UserTrainingConfig(
        {
            **r.cfg.values,
            "namespace": "gpu-platform-dev-p-training-" + uuid4().hex[:8],
            "namespace_uid": str(uuid4()),
            "scope_id": str(uuid4()),
            **(config_changes or {}),
        }
    )
    route = {
        **build_route(cfg.values, (datetime.now(UTC) + timedelta(hours=1)).isoformat()),
        **(changes or {}),
    }
    body = registration(h, identity, cfg, directory, route)
    response = post(h, body)
    assert response.status_code == 201, response.text
    api = TrainingApi(cfg, r.now[0])
    return SimpleNamespace(
        directory=directory,
        identity=identity,
        cfg=cfg,
        route=route,
        body=body,
        now=r.now,
        api=api,
        backend=UserTrainingJobs(api, cfg),
        spec=r.spec,
        http=Http(h, identity, (directory / "agent.token").read_text()),
    )


def disable(h, r, disabled=True, revision=1):
    response = h.client.patch(
        f"/api/v1/agents/{r.identity['agent_id']}",
        headers={
            "Authorization": "Bearer " + h.operator,
            "If-Match": f'"{revision}"',
            "Idempotency-Key": str(uuid4()),
        },
        json={"disabled": disabled, "reason": "training route test"},
    )
    assert response.status_code == 200, response.text


def test_duplicate_start_and_reservation_transfer_are_atomic(h, training_execution):
    from concurrent.futures import ThreadPoolExecutor

    from test_user_submissions import PATH

    r = training_execution
    row = create(h, r.spec).json()
    reserved = h.client.post(
        f"{PATH}/{row['id']}:reserve",
        headers={**h.headers, "If-Match": '"1"', "Idempotency-Key": "reserve"},
    )
    assert reserved.status_code == 200, reserved.text
    with ThreadPoolExecutor(max_workers=2) as pool:
        results = list(pool.map(lambda _: start(h, reserved.json()), range(2)))
    assert [v.status_code for v in results] == [200, 200]
    assert results[0].json() == results[1].json()
    assert sql(
        h,
        "SELECT w.coordinator,a.release_state FROM control.workloads w JOIN control.attempts a ON a.workload_id=w.id ORDER BY w.coordinator",
    ) == [("user-reservation", "ReleaseVerified"), ("user-training", "Held")]
    assert sql(h, "SELECT count(*) FROM control.outbox") == [(1,)]
    assert sql(h, "SELECT count(*) FROM control.credit_holds WHERE state<>'Released'") == [(1,)]
    assert sql(h, "SELECT count(*) FROM control.user_workload_executions") == [(1,)]
    assert start(h, row, "stale").status_code == 412


@pytest.mark.parametrize("block", ["quota", "budget", "disabled", "ambiguous"])
def test_denied_training_start_leaves_no_partial_admission(h, training_execution, tmp_path, block):
    r = training_execution
    if block == "quota":
        sql(h, "UPDATE control.quota_buckets SET reserved_gpu=gpu_cap WHERE scope_type='physical'")
    elif block == "budget":
        from test_credit_execution import budget

        budget(h, "principal", "11111111-1111-4111-8111-111111111112", limit="1", revision=1)
    elif block == "disabled":
        disable(h, r)
    else:
        add_route(h, r, tmp_path)
    row = create(h, r.spec).json()
    response = start(h, row)
    assert response.status_code in {409, 422}, response.text
    assert not sql(h, "SELECT * FROM control.workloads")
    assert not sql(h, "SELECT * FROM control.outbox")
    assert not sql(h, "SELECT * FROM control.credit_holds")


def test_policy_revoked_before_dispatch_stops_without_gpu_effect(h, training_execution):
    from test_user_submissions import policy, publish

    r = training_execution
    row = create(h, r.spec).json()
    assert start(h, row).status_code == 200
    body = policy(h, 2)
    body["enabled"] = False
    assert publish(h, body, revision=1).status_code == 200
    worker = Worker(h.db.uow, RoutedRuntime(h.db.uow, h.runtime))
    with CpuJournal(r.directory, r.backend, clock=lambda: r.now[0]) as journal:
        final = drive_user(h, worker, journal, r.http, row, "Finished")
        assert final["execution"]["stop_reason"] == "PermissionRevoked"
        assert not final["reservation_active"] and not r.api.objects
    assert sql(h, "SELECT DISTINCT body->>'action' FROM control.agent_commands") == [("Stop",)]
    assert not sql(h, "SELECT * FROM control.ledger")


def test_new_candidate_cannot_steal_active_or_stop_commands(h, training_execution, tmp_path):
    r = training_execution
    row = create(h, r.spec).json()
    assert start(h, row).status_code == 200
    worker = Worker(h.db.uow, RoutedRuntime(h.db.uow, h.runtime))
    with CpuJournal(r.directory, r.backend, clock=lambda: r.now[0]) as journal:
        active = drive_user(h, worker, journal, r.http, row, "Running")
        other = add_route(h, r, tmp_path)
        assert cancel(h, active, revision=active["revision"]).status_code == 200
        for a in r.api.apis:
            a.finish(False)
        r.now[0] += 2000
        final = drive_user(h, worker, journal, r.http, row, "Finished")
        assert final["execution"]["outcome"] == "Cancelled"
        assert not other.http.request("/commands")["items"]
        assert sql(h, "SELECT DISTINCT agent_id::text FROM control.agent_commands") == [
            (r.identity["agent_id"],)
        ]


@pytest.mark.parametrize("fault", ["job", "pod", "group", "activation"])
def test_unknown_rank_keeps_quota_and_credit_through_stop(h, training_execution, fault):
    from gpu_platform_agent.main import cycle

    r = training_execution
    row = create(h, r.spec).json()
    assert start(h, row).status_code == 200
    worker = Worker(h.db.uow, RoutedRuntime(h.db.uow, h.runtime))
    with CpuJournal(r.directory, r.backend, clock=lambda: r.now[0]) as journal:
        active = drive_user(h, worker, journal, r.http, row, "Running")
        if fault == "job":
            r.api.apis[1].job = None
        elif fault == "pod":
            r.api.apis[1].pods = []
        elif fault == "group":
            r.api.objects["podgroups"]["metadata"]["uid"] = str(uuid4())
        else:
            r.api.apis[1].job["spec"]["suspend"] = True
            r.api.apis[1].job["status"] = {}
            r.api.apis[1].pods = []
        assert cancel(h, active, revision=active["revision"]).status_code == 200
        r.api.apis[0].finish(False)
        r.now[0] += 2000
        for _ in range(3):
            ready(h)
            worker.cycle()
            cycle(journal, r.http)
        assert status(h, row)["reservation_active"]
        assert sql(h, "SELECT state FROM control.credit_holds")[0][0] != "Released"
        assert h.service.usage(h.token, UUID(h.project))["reserved_gpu_units"] == 2


def test_two_rank_cpu_training_uses_dedicated_route_not_gpu_agent(h, training_execution, tmp_path):
    r = add_route(
        h, training_execution, tmp_path, config_changes={"gpu_class": None, "gpu_resource": None}
    )
    spec = copy.deepcopy(r.spec)
    spec["resources"].update(gpu_per_node=0, gpu_class=None)
    row = create(h, spec).json()
    response = start(h, row)
    assert response.status_code == 200, response.text
    assert response.json()["execution"]["agent_id"] == r.identity["agent_id"]
    worker = Worker(h.db.uow, RoutedRuntime(h.db.uow, h.runtime))
    with CpuJournal(r.directory, r.backend, clock=lambda: r.now[0]) as journal:
        drive_user(h, worker, journal, r.http, row, "Running")
        for a in r.api.apis:
            a.finish()
        r.now[0] += 2000
        drive_user(h, worker, journal, r.http, row, "Finished")
    assert h.service.usage(h.token, UUID(h.project))["settled_gpu_ms"] == "0"
    assert not training_execution.http.request("/commands")["items"]


def test_insufficient_training_wallet_has_no_reservation_or_dispatch(h, training):
    r = prepare_training(h, training, amount="1")
    row = create(h, r.spec).json()
    response = start(h, row)
    assert (
        response.status_code == 409 and response.json()["error"]["code"] == "CreditInsufficient"
    ), response.text
    assert not sql(h, "SELECT * FROM control.workloads")
    assert not sql(h, "SELECT * FROM control.credit_holds")
    assert not sql(h, "SELECT * FROM control.outbox")


def test_training_unbound_terminal_pods_release_with_zero_accounting(h, training_execution):
    from gpu_platform_agent.main import cycle

    r = training_execution

    def unbound(method, path, body, result):
        if method == "PATCH" and any(o["path"] == "/spec/suspend" for o in body):
            for a in r.api.apis:
                if a.pods:
                    a.pods[0]["status"] = {"phase": "Pending"}

    r.api.after = unbound
    row = create(h, r.spec).json()
    active = start(h, row).json()
    worker = Worker(h.db.uow, RoutedRuntime(h.db.uow, h.runtime))
    with CpuJournal(r.directory, r.backend, clock=lambda: r.now[0]) as journal:
        ready(h)
        worker.cycle()
        cycle(journal, r.http)
        assert not sql(h, "SELECT * FROM control.usage_intervals")
        assert cancel(h, active, revision=active["revision"]).status_code == 200
        ready(h)
        worker.cycle()
        cycle(journal, r.http)
        r.api.after = None
        for a in r.api.apis:
            a.job["status"] = {
                "active": 0,
                "failed": 1,
                "conditions": [{"type": "Failed", "status": "True"}],
            }
            a.pods[0]["metadata"]["deletionTimestamp"] = iso(r.now[0])
            a.pods[0]["status"] = {"phase": "Failed"}
        r.now[0] += 2000
        done = drive_user(h, worker, journal, r.http, row, "Finished")
        assert done["execution"]["release_state"] == "ReleaseVerified"
        journal.cleanup(done["execution"]["attempt_id"])
    assert not sql(h, "SELECT * FROM control.ledger")
    assert sql(h, "SELECT state,finalized_microcredits FROM control.credit_holds") == [
        ("Released", 0)
    ]
    assert not r.api.objects


def test_training_ack_loss_and_journal_restart_settle_once(h, training_execution):
    from gpu_platform_agent.main import cycle

    r = training_execution
    row = create(h, r.spec).json()
    assert start(h, row).status_code == 200
    worker = Worker(h.db.uow, RoutedRuntime(h.db.uow, h.runtime))

    class LostAck:
        lost = False

        def request(self, path, body=None):
            response = r.http.request(path, body)
            if path == "/observations" and not self.lost:
                self.lost = True
                raise TimeoutError("durable receipt response lost")
            return response

    with CpuJournal(r.directory, r.backend, clock=lambda: r.now[0]) as journal:
        ready(h)
        worker.cycle()
        with pytest.raises(TimeoutError):
            cycle(journal, LostAck())
    posts = sum(m == "POST" and p.endswith("/jobs") for m, p, _ in r.api.calls)
    with CpuJournal(r.directory, UserTrainingJobs(r.api, r.cfg), clock=lambda: r.now[0]) as journal:
        drive_user(h, worker, journal, r.http, row, "Running")
        for a in r.api.apis:
            a.finish()
        r.now[0] += 2000
        drive_user(h, worker, journal, r.http, row, "Finished")
        cycle(journal, r.http)
        worker.cycle()
    assert sum(m == "POST" and p.endswith("/jobs") for m, p, _ in r.api.calls) == posts == 2
    assert sql(h, "SELECT count(*) FROM control.ledger") == [(2,)]
    assert sql(h, "SELECT state,finalized_microcredits FROM control.credit_holds") == [
        ("Released", 2000)
    ]
