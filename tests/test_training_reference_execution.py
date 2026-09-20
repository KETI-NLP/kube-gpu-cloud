"""Reference-aware training admission, cancellation, accounting and real local HTTP CLI."""

import copy
import json
from uuid import UUID

import pytest
from gpu_platform.adapters.agent_runtime import RoutedRuntime
from gpu_platform.application.worker import Worker
from gpu_platform_agent.cpu_journal import CpuJournal
from gpu_platform_agent.main import cycle
from test_agent_routes import post
from test_agent_transport import ready
from test_training_references import MARKER, inject_references, with_references
from test_user_cpu_execution import drive_user, start, status
from test_user_submissions import cancel, create, sql
from test_user_training_cli import test_training_cli_register_submit_start_cancel as cli_journey
from test_user_training_execution import add_route, disable, prepare_training
from test_user_training_jobs import training as training


@pytest.fixture
def reference_execution(h, training):
    fixture, _ = with_references(training)
    r = prepare_training(h, fixture)
    r.objects = inject_references(r.api, r.cfg)
    return r


@pytest.mark.parametrize("ending", ["success", "failure", "cancel", "timeout"])
def test_reference_training_full_rank_usage_credit_and_user_data_preserved(
    h, reference_execution, ending
):
    r = reference_execution
    row = create(h, r.spec).json()
    response = start(h, row)
    assert response.status_code == 200, response.text
    worker = Worker(h.db.uow, RoutedRuntime(h.db.uow, h.runtime))
    objects = copy.deepcopy(r.objects)
    with CpuJournal(r.directory, r.backend, clock=lambda: r.now[0], inventory=True) as journal:
        active = drive_user(h, worker, journal, r.http, row, "Running")
        for rank, a in enumerate(r.api.apis):
            assert (
                a.pods[0]["spec"]["volumes"][2]["persistentVolumeClaim"]["claimName"]
                == f"claim-1-{rank}"
            )
        if ending == "cancel":
            assert cancel(h, active, revision=active["revision"]).status_code == 200
            ready(h)
            worker.cycle()
            cycle(journal, r.http)
        elif ending == "timeout":
            r.now[0] += 61000
            cycle(journal, r.http)
            worker.cycle()
        r.api.apis[0].finish(ending == "success")
        r.now[0] += 2000
        cycle(journal, r.http)
        worker.cycle()
        assert status(h, row)["reservation_active"]
        assert sql(h, "SELECT state FROM control.credit_holds")[0][0] != "Released"
        r.api.apis[1].finish(ending == "success")
        r.now[0] += 2000
        done = drive_user(h, worker, journal, r.http, row, "Finished")
        assert (
            done["execution"]["outcome"]
            == {
                "success": "Succeeded",
                "failure": "Failed",
                "cancel": "Cancelled",
                "timeout": "TimedOut",
            }[ending]
        )
        assert sql(h, "SELECT state,finalized_microcredits FROM control.credit_holds") == [
            ("Released", 2000)
        ]
        journal.cleanup(done["execution"]["attempt_id"])
        assert MARKER not in json.dumps(
            [dict(row) for row in journal.c.execute("SELECT state FROM executions")]
        )
    usage = h.client.get("/api/v1/usage", params={"project_id": h.project}, headers=h.headers)
    assert usage.status_code == 200 and usage.json()["settled_gpu_ms"] == "2000"
    assert usage.json()["reserved_gpu_units"] == 0
    assert r.objects == objects and not r.api.objects and all(a.job is None for a in r.api.apis)
    assert not sql(h, "SELECT * FROM fake_runtime.executions")
    for table in ["agent_observations", "agent_commands", "user_training_pins", "ledger"]:
        assert MARKER not in json.dumps(
            sql(h, f"SELECT to_jsonb(t) FROM control.{table} t"), default=str
        )


@pytest.mark.parametrize("fault", ["no-grants", "write", "secret-key"])
def test_route_without_full_reference_authority_cannot_reserve_or_dispatch(
    h, reference_execution, tmp_path, fault
):
    r = reference_execution
    disable(h, r)
    route = copy.deepcopy(r.route)
    if fault == "no-grants":
        changes = {"storage_grants": None, "secret_grants": None}
    elif fault == "write":
        for grant in route["storage_grants"]:
            grant["writable"] = False
        changes = {"storage_grants": route["storage_grants"]}
    else:
        route["secret_grants"][0]["keys"] = ["other"]
        changes = {"secret_grants": route["secret_grants"]}
    add_route(h, r, tmp_path, changes=changes)
    row = create(h, r.spec).json()
    response = start(h, row)
    assert (
        response.status_code == 409
        and response.json()["error"]["code"] == "UserExecutionAgentUnavailable"
    )
    for table in ["credit_holds", "reservations", "outbox", "user_workload_executions"]:
        assert not sql(h, f"SELECT * FROM control.{table}")


def test_reference_capability_selects_the_only_matching_agent(h, reference_execution, tmp_path):
    r = reference_execution
    other = add_route(
        h,
        r,
        tmp_path,
        config_changes={"references": {}},
        changes={"storage_grants": None, "secret_grants": None},
    )
    row = create(h, r.spec).json()
    response = start(h, row)
    assert (
        response.status_code == 200
        and response.json()["execution"]["agent_id"] == r.identity["agent_id"]
    )
    assert not other.http.request("/commands")["items"]


@pytest.mark.parametrize("stage", ["before-jobs", "before-activation", "running-unknown"])
def test_reference_failure_requires_all_rank_nonexecution_or_terminal_proof(
    h, reference_execution, stage
):
    r = reference_execution
    objects = copy.deepcopy(r.objects)
    secret = next(p for p in r.objects if "/secrets/" in p)
    row = create(h, r.spec).json()
    active = start(h, row).json()
    if stage == "before-jobs":
        r.objects[secret] = None
    elif stage == "before-activation":

        def after(method, path, body, result):
            if (
                method == "POST"
                and path.endswith("/jobs")
                and body["metadata"]["name"].endswith("1")
            ):
                r.objects[secret] = None

        r.api.after = after
    worker = Worker(h.db.uow, RoutedRuntime(h.db.uow, h.runtime))
    with CpuJournal(r.directory, r.backend, clock=lambda: r.now[0]) as journal:
        if stage == "running-unknown":
            active = drive_user(h, worker, journal, r.http, row, "Running")
            r.objects[secret] = None
            pods = r.api.apis[1].pods
            r.api.apis[1].pods = []
        else:
            ready(h)
            worker.cycle()
            cycle(journal, r.http)
            worker.cycle()
        if stage != "running-unknown":
            done = drive_user(h, worker, journal, r.http, row, "Finished")
            assert done["execution"]["outcome"] == "Failed"
            assert not done["reservation_active"]
            assert sql(h, "SELECT state,finalized_microcredits FROM control.credit_holds") == [
                ("Released", 0)
            ]
            pins = sql(h, "SELECT body FROM control.user_training_pins")[0][0]
            assert all(rank["never_started"] and rank["release_verified"] for rank in pins["ranks"])
            assert not sql(h, "SELECT * FROM control.ledger")
            journal.cleanup(done["execution"]["attempt_id"])
            assert r.objects[secret] is None
            assert all(r.objects[p] == obj for p, obj in objects.items() if p != secret)
            return
        assert status(h, row)["reservation_active"]
        assert h.service.usage(h.token, UUID(h.project))["reserved_gpu_units"] == 2
        assert cancel(h, active, revision=active["revision"]).status_code == 200
        r.api.after = None
        if stage == "running-unknown":
            r.api.apis[0].finish(False)
            ready(h)
            worker.cycle()
            cycle(journal, r.http)
            worker.cycle()
            assert status(h, row)["reservation_active"]
            r.api.apis[1].pods = pods
            r.api.apis[1].finish(False)
        r.now[0] += 2000
        done = drive_user(h, worker, journal, r.http, row, "Finished")
        assert not done["reservation_active"]
        journal.cleanup(done["execution"]["attempt_id"])
    assert r.objects[secret] is None
    assert all(r.objects[p] == obj for p, obj in objects.items() if p != secret)
    assert sql(h, "SELECT finalized_microcredits FROM control.credit_holds") == [
        (2000 if stage == "running-unknown" else 0,)
    ]


def test_reference_registration_submit_start_and_cancel_over_cli(h, reference_execution, tmp_path):
    cli_journey(h, reference_execution, tmp_path)


def test_old_training_route_wire_shape_and_registration_receipt_are_unchanged(h, training):
    from gpu_platform.transport.agent_schemas import AgentRegistration

    r = prepare_training(h, training)
    assert "storage_grants" not in r.route and "secret_grants" not in r.route
    assert (
        AgentRegistration.model_validate(r.body).model_dump(mode="json", exclude_none=True)[
            "routing"
        ]
        == r.route
    )
    old = post(h, r.body)
    assert old.status_code == 201
    assert post(h, r.body).json() == old.json()


@pytest.mark.parametrize(
    "source",
    [
        "local-spool",
        "kubernetes-pod-log-v1",
        "kubernetes-checkpoint-log-v1",
        "kubernetes-user-training-log-v1",
    ],
)
@pytest.mark.parametrize("rank", [0, 1])
def test_legacy_reporting_cannot_bypass_user_training_capability(
    h, reference_execution, source, rank
):
    from uuid import uuid4

    r = reference_execution
    row = create(h, r.spec).json()
    assert start(h, row).status_code == 200
    worker = Worker(h.db.uow, RoutedRuntime(h.db.uow, h.runtime))
    with CpuJournal(r.directory, r.backend, clock=lambda: r.now[0]) as journal:
        active = drive_user(h, worker, journal, r.http, row, "Running")
        values = {
            "id": str(uuid4()),
            "attempt_id": active["execution"]["attempt_id"],
            "epoch": 1,
            "rank": rank,
            "pod_uid": r.api.apis[rank].pods[0]["metadata"]["uid"],
            "boot_id": str(uuid4()),
            "token_digest": "a" * 64,
            "source": source,
        }
        before = {
            t: sql(h, f"SELECT to_jsonb(x) FROM control.{t} x")
            for t in ["credit_holds", "reservations", "ledger"]
        }
        response = r.http.raw("/report-producers", values)
        assert (
            response.status_code == 422
            and response.json()["error"]["code"] == "UnsupportedReportProfile"
        )
        assert not sql(h, "SELECT * FROM control.report_producers")
        assert all(
            sql(h, f"SELECT to_jsonb(x) FROM control.{t} x") == rows for t, rows in before.items()
        )
