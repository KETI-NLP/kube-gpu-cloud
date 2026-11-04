"""Existing measured settlement versus incident intake; all host signers are TEST."""

from concurrent.futures import ThreadPoolExecutor
from datetime import UTC, datetime, timedelta
from uuid import uuid4

import pytest
from gpu_platform.adapters.postgres.credit_management import CreditManagement
from gpu_platform.application.serving_incidents import ServingIncidentService
from gpu_platform.application.serving_metering import ServingMeteringService
from gpu_platform.application.user_workloads import UserWorkloadService
from gpu_platform.domain.models import Problem
from gpu_platform.domain.serving_metering import ZERO, context
from gpu_platform_contracts.serving_incidents import POLICY
from test_incident_driver_source_read import delegated as delegated
from test_incident_maintenance import maintenance_case as maintenance_case
from test_incident_resolution import resolution_case as resolution_case
from test_incident_resolution import resolve
from test_quota_accounting import query
from test_serving_groups import group_row
from test_serving_incidents import accounting
from test_serving_metering import attest, decide, observer, request_release
from test_user_serving_routes import route_case as route_case


@pytest.fixture
def normal_ready(h, route_case, monkeypatch):
    row, route, _, _, manager, worker = route_case
    manager.register(h.operator, row["id"], route, 0, "register")
    manager.start(h.token, row["id"], 3, "start")
    assert worker.once()
    usage, key, credential = observer(h, row, "usage")
    release, release_key, release_credential = observer(h, row, "release")
    group = group_row(h, row)
    pods = [str(uuid4()), str(uuid4())]
    with h.db.uow() as u:
        u.serving_groups.event(group["id"], "UidGraphObserved", dict(pod_uids=pods, TEST=True))
        u.commit()
    start = datetime.now(UTC) + timedelta(seconds=1)
    now = start + timedelta(seconds=4)
    monkeypatch.setattr(CreditManagement, "now", lambda _: now)
    resources = row["plan"]["resources"]
    body = dict(
        schema_version=1,
        kind="serving-usage",
        group_id=str(group["id"]),
        source_id=usage["id"],
        source_revision=1,
        sequence=1,
        previous_hash=ZERO,
        context_hash=context(group),
        observed_at=now.isoformat(),
        ranks=[
            dict(
                rank=i,
                node_uid=r["node_uid"],
                pod_uid=pods[i],
                container_id="containerd://" + str(i) * 64,
                gpu=resources["gpu_per_node"],
                cpu=resources["cpu_millicores_per_node"],
                memory=resources["memory_bytes_per_node"],
                started_at=start.isoformat(),
                ended_at=None,
            )
            for i, r in enumerate(group["binding"]["ranks"])
        ],
    )
    f = dict(
        row=row,
        group=group,
        worker=worker,
        binding=group["binding"],
        usage=usage,
        key=key,
        credential=credential,
        release=release,
        release_key=release_key,
        release_credential=release_credential,
        now=now,
        body=body,
    )
    request_release(h, f, monkeypatch)
    assert attest(h, f).status_code == 200
    with h.db.uow() as u:
        reviewer = UserWorkloadService.actor(u, h.bob)
    query(
        h,
        "UPDATE control.principals SET policy_admin=true,revision=revision+1 WHERE id=%s",
        (reviewer.id,),
    )
    return f


@pytest.fixture
def incident_case(h, normal_ready):
    f = normal_ready
    manager = ServingIncidentService(h.db.uow)
    plan = manager.read(h.operator, f["row"]["id"])
    return (
        f["row"],
        None,
        6,
        manager,
        plan,
        dict(plan_sha256=plan["plan_sha256"], policy=POLICY, reason="TEST lost partial evidence"),
    )


@pytest.mark.parametrize("order", ["normal-first", "incident-first", "concurrent"])
def test_normal_settlement_or_incident_intake_wins_atomically_without_pending_quarantine_trap(
    h, normal_ready, incident_case, order
):
    f = normal_ready
    row, _, revision, manager, _, body = incident_case

    def normal():
        return decide(h, f).status_code

    def incident():
        try:
            manager.request(h.operator, row["id"], body, revision, "intake")
            return 200
        except Problem:
            return 409

    if order == "normal-first":
        a, b = normal(), incident()
    elif order == "incident-first":
        b, a = incident(), normal()
    else:
        with ThreadPoolExecutor(max_workers=2) as pool:
            left, right = pool.submit(normal), pool.submit(incident)
            a, b = left.result(), right.result()
    assert sorted((a, b)) == [200, 409]
    markers = query(
        h, "SELECT * FROM control.serving_group_events WHERE kind='LostEvidenceIncidentRequested'"
    )
    assert bool(markers) == (b == 200)
    hold = query(
        h, "SELECT * FROM control.credit_holds WHERE attempt_id=%s", (f["group"]["attempt_id"],)
    )[0]
    assert (hold["state"] == "Released") == (a == 200)
    assert not query(h, "SELECT * FROM control.credit_postings WHERE kind='IncidentDisposition'")


def test_final_incident_reuses_nonzero_known_charges_and_refuses_late_normal_decision(
    h, normal_ready, resolution_case
):
    f = resolution_case
    charges = query(h, "SELECT * FROM control.credit_postings WHERE kind='Charge' ORDER BY id")
    assert sum(p["amount_microcredits"] for p in charges) > 0
    assert decide(h, normal_ready).status_code == 409
    result = resolve(h, f)
    assert not result["settlement_approved"] and result["operator_loss_microcredits"] is None
    assert (
        query(h, "SELECT * FROM control.credit_postings WHERE kind='Charge' ORDER BY id") == charges
    )
    assert decide(h, normal_ready).status_code == 409


def test_final_incident_keeps_current_source_revocation_without_reopening_finances(
    h, normal_ready, resolution_case
):
    f = resolution_case
    resolve(h, f)
    before = accounting(h)
    meter = ServingMeteringService(h.db.uow)
    source = normal_ready["usage"]
    response = meter.mutate(
        h.operator,
        f.row["id"],
        "revoke",
        {"reason": "TEST revoke after incident resolution"},
        source["revision"],
        "after-resolution-revoke",
        target=source["id"],
    )
    assert response["disabled"]
    assert accounting(h) == before
    assert f.manager.read(h.bob, f.row["id"])["historical_receipt"]
