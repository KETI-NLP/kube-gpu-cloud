"""User-resource accounting with synthetic independent journals, never physical release proof."""

import copy
from concurrent.futures import ThreadPoolExecutor
from datetime import UTC, datetime, timedelta
from uuid import uuid4

import pytest
from gpu_platform.adapters.postgres.credit_management import CreditManagement
from gpu_platform.adapters.postgres.repositories import Operations
from gpu_platform.adapters.user_serving_catalog import RegisteredUserLwsRuntime, UserServingCatalog
from gpu_platform.application.serving_metering import ServingMeteringService
from gpu_platform.application.user_serving_routes import (
    RegisteredUserServingWorker,
    UserServingRouteService,
)
from gpu_platform.domain.models import Problem
from gpu_platform.domain.serving_metering import ZERO, context, resources
from gpu_platform_evidence import digest
from test_credit_corrections import approver
from test_credit_management import headers
from test_quota_accounting import query
from test_serving_deployments import PATH
from test_serving_groups import group_row
from test_serving_metering import attest, closed, decide, mutate, observer, report, request_release
from test_user_lws_runtime import configured
from test_user_serving import draft, prepare


@pytest.fixture
def metered_user(h, monkeypatch, request):
    import test_user_serving

    original_credit = test_user_serving.configure_credit

    def priced(h, kind):
        original_credit(h, kind)
        version = str(uuid4())
        rates = [
            {
                "tier": "test",
                "resource_class": meter,
                "meter": meter,
                "basis_quantity": str(quantity),
                "basis_ms": str(ms),
                "price_microcredits": "1",
            }
            for meter, quantity, ms in (
                ("gpu", 1, 1),
                ("cpu", 1000, 1),
                ("memory", 268435456, 1000),
            )
        ]
        result = h.client.post(
            f"/api/v1/credit/rates/{version}:publish",
            json={
                "effective_at": "2020-01-01T00:00:00Z",
                "reason": "all resource meters",
                "rates": rates,
            },
            headers=headers(h, "user-meter-rates"),
        )
        assert result.status_code == 200, result.text
        result = h.client.put(
            f"/api/v1/credit/rate-bindings/{h.project}/{kind}",
            json={
                "version_id": version,
                "tier": "test",
                "classes": {k: k for k in ("gpu", "cpu", "memory")},
                "cleanup_margin_ms": 30000,
                "reason": "user meters",
            },
            headers=headers(h, "user-meter-binding", 1),
        )
        assert result.status_code == 200, result.text

    monkeypatch.setattr(test_user_serving, "configure_credit", priced)
    gpu, cpu, memory = getattr(request, "param", (1, 250, 268435456))
    d = draft(h)
    d["spec"]["resources"].update(
        gpu_per_node=gpu,
        gpu_class="nvidia-full" if gpu else None,
        cpu_millicores_per_node=cpu,
        memory_bytes_per_node=memory,
    )
    row, bound, _, _ = prepare(h, values=d)
    group = group_row(h, row)
    api, route = configured(group, d["spec"], datetime.now(UTC))
    catalog = UserServingCatalog({bound["cluster_uid"]: api})
    manager = UserServingRouteService(h.db.uow, catalog)
    manager.register(h.operator, row["id"], route, 0, "route")
    manager.start(h.token, row["id"], 3, "start")
    runtime = RegisteredUserLwsRuntime(h.db.uow, catalog)
    worker = RegisteredUserServingWorker(h.db.uow, runtime, authority=runtime)
    usage_source, key, credential = observer(h, row, "usage")
    release_source, release_key, release_credential = observer(h, row, "release")
    assert worker.once()
    group = group_row(h, row)
    pods = [str(uuid4()), str(uuid4())]
    runtime.health = lambda g: {
        "lws_uid": str(g["lws_uid"]),
        "state": "GroupReady",
        "pod_uids": list(pods),
        "endpoint_ready": False,
    }
    # Exercise the real periodic worker path, not a manually inserted UID event.
    worker.reconcile()
    start = datetime.now(UTC) + timedelta(seconds=1)
    f = {
        "row": row,
        "binding": bound,
        "group": group,
        "worker": worker,
        "api": api,
        "usage": usage_source,
        "key": key,
        "credential": credential,
        "release": release_source,
        "release_key": release_key,
        "release_credential": release_credential,
        "now": start + timedelta(seconds=4),
        "resources": {"gpu": gpu, "cpu": cpu, "memory": memory},
        "pods": pods,
    }
    monkeypatch.setattr(CreditManagement, "now", lambda _: f["now"])
    f["body"] = {
        "schema_version": 1,
        "kind": "serving-usage",
        "group_id": str(group["id"]),
        "source_id": usage_source["id"],
        "source_revision": 1,
        "sequence": 1,
        "previous_hash": ZERO,
        "context_hash": context(group),
        "observed_at": f["now"].isoformat(),
        "ranks": [
            {
                "rank": i,
                "node_uid": r["node_uid"],
                "pod_uid": pods[i],
                "container_id": "containerd://" + str(i) * 64,
                **f["resources"],
                "started_at": start.isoformat(),
                "ended_at": None,
            }
            for i, r in enumerate(bound["ranks"])
        ],
    }
    return f


@pytest.mark.parametrize("metered_user", [(0, 375, 536870912), (1, 250, 268435456)], indirect=True)
def test_user_resource_usage_settlement_restart_and_concurrent_replay(h, metered_user, monkeypatch):
    f = metered_user
    approver(h)
    view = h.client.get(f"{PATH}/{f['row']['id']}/metering", headers=h.headers).json()
    assert view["resources_per_rank"] == f["resources"]
    request_release(h, f, monkeypatch)
    ledger = query(h, "SELECT * FROM control.ledger ORDER BY id")
    for resource, column in (
        ("gpu", "gpu_ms"),
        ("cpu", "cpu_millicore_ms"),
        ("memory", "memory_byte_ms"),
    ):
        assert sum(int(r[column]) for r in ledger) == 8000 * f["resources"][resource]
    assert query(h, "SELECT state FROM control.credit_holds WHERE state='Unknown'")
    assert attest(h, f).status_code == 200

    # Reconstruct the application service for each competing decision: all state is durable.
    def approve(_):
        return ServingMeteringService(h.db.uow).mutate(
            h.bob,
            f["row"]["id"],
            "decide",
            {"decision": "Approved", "reason": "independent"},
            2,
            "same-decision",
            f["challenge"]["id"],
        )

    with ThreadPoolExecutor(max_workers=4) as pool:
        results = list(pool.map(approve, range(8)))
    assert all(r["state"] == "Approved" for r in results)
    assert len(query(h, "SELECT * FROM control.serving_settlement_decisions")) == 1
    assert group_row(h, f["row"])["state"] == "Settled"
    assert query(h, "SELECT * FROM control.ledger ORDER BY id") == ledger
    postings = query(h, "SELECT * FROM control.credit_postings ORDER BY id")
    expected_cost = (
        8000 * f["resources"]["gpu"]
        + 8 * f["resources"]["cpu"]
        + 8 * f["resources"]["memory"] // 268435456
    )
    assert (
        sum(int(p["amount_microcredits"]) for p in postings if p["kind"] == "Charge")
        == expected_cost
    )
    held = query(
        h, "SELECT * FROM control.credit_holds WHERE attempt_id=%s", (f["group"]["attempt_id"],)
    )[0]
    assert held["finalized_microcredits"] == expected_cost
    assert held["unconsumed_microcredits"] == held["provisional_microcredits"] == 0
    assert report(h, f, f["closed"]).status_code == 200
    assert query(h, "SELECT * FROM control.credit_postings ORDER BY id") == postings
    assert all(r["state"] == "Released" for r in query(h, "SELECT state FROM control.credit_holds"))
    restarted = RegisteredUserServingWorker(
        h.db.uow, f["worker"].runtime, authority=f["worker"].runtime
    )
    assert not restarted.once() and restarted.reconcile() == 0


@pytest.mark.parametrize(
    "fault", ["trial-resources", "cpu", "memory", "gpu", "bool", "missing", "gap", "old-hash"]
)
def test_invalid_user_report_is_atomic(h, metered_user, fault):
    f = metered_user
    b = copy.deepcopy(f["body"])
    if fault == "trial-resources":
        b["ranks"][0].update(gpu=1, cpu=2000, memory=8589934592)
    elif fault in {"cpu", "memory", "gpu"}:
        b["ranks"][0][fault] += 1
    elif fault == "bool":
        b["ranks"][0]["gpu"] = True
    elif fault == "missing":
        b["ranks"] = []
    elif fault == "gap":
        b["sequence"] = 2
    else:
        b["context_hash"] = "f" * 64
    assert report(h, f, b).status_code == 409
    for table in ("usage_intervals", "ledger", "serving_usage_reports"):
        assert not query(h, f"SELECT * FROM control.{table}")


@pytest.mark.parametrize("fault", ["rank", "fence", "process", "source", "new-report", "expiry"])
def test_user_release_keeps_unknown_without_current_full_evidence(
    h, metered_user, monkeypatch, fault
):
    f = metered_user
    approver(h)
    request_release(h, f, monkeypatch)
    b = copy.deepcopy(f["release_body"])
    if fault == "rank":
        b["ranks"].pop()
    elif fault in {"fence", "process"}:
        b["ranks"][1]["future_launch_fenced" if fault == "fence" else "process_absent"] = False
    response = attest(h, f, b)
    if fault in {"source", "new-report", "expiry"}:
        assert response.status_code == 200, response.text
        if fault == "source":
            assert (
                mutate(
                    h,
                    f["row"],
                    f"meter-sources/{f['release']['id']}:revoke",
                    {"reason": "revoke"},
                    1,
                ).status_code
                == 200
            )
        elif fault == "new-report":
            newer = copy.deepcopy(f["closed"])
            newer.update(
                sequence=3, previous_hash=digest(f["closed"]), observed_at=f["now"].isoformat()
            )
            assert report(h, f, newer).status_code == 200
        else:
            f["now"] += timedelta(minutes=11)
        response = decide(h, f)
    assert response.status_code == 409, response.text
    assert group_row(h, f["row"])["state"] == "ApiAbsent"
    assert query(h, "SELECT state FROM control.credit_holds WHERE state='Unknown'")
    assert not query(h, "SELECT * FROM control.serving_settlement_decisions")


def test_replacement_seen_by_health_survives_restart_and_blocks_incomplete_settlement(
    h, metered_user, monkeypatch
):
    f = metered_user
    closed(h, f, monkeypatch)
    f["pods"][1] = str(uuid4())
    f["now"] += timedelta(seconds=6)
    restarted = RegisteredUserServingWorker(
        h.db.uow, f["worker"].runtime, authority=f["worker"].runtime
    )
    restarted.reconcile()
    assert group_row(h, f["row"])["state"] == "Stopping"
    assert restarted.once()
    rev = query(h, "SELECT revision FROM control.serving_deployments")[0]["revision"]
    response = mutate(h, f["row"], "settlements", {"reason": "replacement must be enumerated"}, rev)
    assert response.status_code == 409, response.text
    assert response.json()["error"]["code"] == "ServingAllocationGraphIncomplete"
    assert query(h, "SELECT state FROM control.credit_holds WHERE state='Unknown'")


def test_user_report_and_final_approval_roll_back_with_audit(h, metered_user, monkeypatch):
    f = metered_user

    def fail(*args, **kwargs):
        raise RuntimeError("audit unavailable")

    with monkeypatch.context() as m:
        m.setattr(Operations, "audit", fail)
        with pytest.raises(RuntimeError):
            report(h, f)
    assert not query(h, "SELECT * FROM control.usage_intervals")
    approver(h)
    request_release(h, f, monkeypatch)
    assert attest(h, f).status_code == 200
    with monkeypatch.context() as m:
        m.setattr(Operations, "audit", fail)
        with pytest.raises(RuntimeError):
            decide(h, f)
    assert group_row(h, f["row"])["state"] == "ApiAbsent"
    assert not query(h, "SELECT * FROM control.serving_settlement_decisions")
    assert decide(h, f).status_code == 200


@pytest.mark.parametrize("fault", ["limits", "sidecar", "init", "gpu-resource"])
def test_compiled_resources_cannot_disagree_with_admitted_plan(h, metered_user, fault):
    f = metered_user
    g = copy.deepcopy(f["group"])
    d = query(h, "SELECT * FROM control.serving_deployments")[0]
    pod = g["compiled_manifest"]["spec"]["leaderWorkerTemplate"]["workerTemplate"]["spec"]
    if fault == "limits":
        pod["containers"][0]["resources"]["limits"]["cpu"] = "999m"
    elif fault == "sidecar":
        pod["containers"].append(copy.deepcopy(pod["containers"][0]))
    elif fault == "init":
        pod["initContainers"] = [copy.deepcopy(pod["containers"][0])]
    else:
        g["binding"]["user_runtime"]["gpu_resource"] = None
    with pytest.raises(Problem, match="ServingResourcePlanMismatch"):
        resources(g, d)


def test_user_cli_read_and_signed_upload_use_same_public_api(h, metered_user, tmp_path):
    import json

    import typer
    from gpu_platform_cli.serving import register_serving_cli
    from gpu_platform_client.client import Client
    from gpu_platform_evidence.serving import sign
    from typer.testing import CliRunner

    f = metered_user
    credential = [h.token]
    app = typer.Typer()
    register_serving_cli(
        app,
        lambda _: Client("http://testserver", credential[0], transport=h.client._transport),
        lambda value: typer.echo(json.dumps(value)),
    )

    def cli(*args):
        result = CliRunner().invoke(app, ["serving", *args])
        assert result.exit_code == 0, (result.output, result.exception)
        return json.loads(result.output)

    assert cli("metering", f["row"]["id"])["resources_per_rank"] == f["resources"]
    artifact = tmp_path / "signed.json"
    artifact.write_text(
        json.dumps(
            {
                "body": f["body"],
                "signature": sign(f["key"], "usage", f["body"]),
                "reason": "synthetic user report",
            }
        )
    )
    credential[0] = f["credential"]
    result = cli(
        "usage-upload", f["row"]["id"], str(artifact), "--revision", "0", "--key", "cli-upload"
    )
    assert result["sequence"] == 1 and result["release_verified"] is False
    assert (
        cli("usage-upload", f["row"]["id"], str(artifact), "--revision", "0", "--key", "cli-upload")
        == result
    )
    assert len(query(h, "SELECT * FROM control.serving_usage_reports")) == 1


def test_user_partial_gap_recovery_and_late_closed_report_do_not_invent_refund(h, metered_user):
    from test_serving_deployments import stop

    f = metered_user
    first = copy.deepcopy(f["body"])
    first["ranks"] = first["ranks"][:1]
    second = copy.deepcopy(f["body"])
    second.update(sequence=2, previous_hash=digest(first))
    assert report(h, f, second).status_code == 409
    assert report(h, f, first).status_code == 200
    assert report(h, f, second).status_code == 200
    assert not query(h, "SELECT * FROM control.ledger")
    assert stop(h, f["row"], revision=4).status_code == 200
    assert f["worker"].once()
    response = mutate(h, f["row"], "settlements", {"reason": "API absence alone"}, 6)
    assert response.status_code == 409
    late = copy.deepcopy(second)
    end = datetime.fromisoformat(first["ranks"][0]["started_at"]) + timedelta(seconds=200)
    f["now"] = end + timedelta(seconds=100)
    late.update(sequence=3, previous_hash=digest(second), observed_at=f["now"].isoformat())
    for rank in late["ranks"]:
        rank["ended_at"] = end.isoformat()
    assert report(h, f, late).status_code == 200
    ledger = query(h, "SELECT * FROM control.ledger")
    assert sum(int(r["gpu_ms"]) for r in ledger) == 400000
    assert sum(int(r["cpu_millicore_ms"]) for r in ledger) == 100000000
    assert query(h, "SELECT state FROM control.credit_holds WHERE state='Unknown'")
    assert group_row(h, f["row"])["state"] == "ApiAbsent"


def test_historical_underreported_resources_cannot_be_approved_after_upgrade(
    h, metered_user, monkeypatch
):
    from gpu_platform.application import serving_metering

    f = metered_user
    for rank in f["body"]["ranks"]:
        rank["cpu"] = 125
    # Simulate previously accepted underreported history without modifying immutable rows.
    with monkeypatch.context() as old:
        old.setattr(serving_metering, "resources", lambda *args: {**f["resources"], "cpu": 125})
        request_release(h, f, monkeypatch)
    before = query(h, "SELECT * FROM control.ledger ORDER BY id")
    result = attest(h, f)
    assert result.status_code == 409, result.text
    assert result.json()["error"]["code"] == "ServingResourcePlanMismatch"
    assert query(h, "SELECT * FROM control.ledger ORDER BY id") == before
    assert query(h, "SELECT state FROM control.credit_holds WHERE state='Unknown'")
    assert not query(h, "SELECT * FROM control.serving_release_evidence")
