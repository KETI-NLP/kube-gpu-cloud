"""Registered source scope is not a native end/reacceptance witness."""

import copy
import hashlib
from concurrent.futures import ThreadPoolExecutor
from uuid import uuid4

import psycopg
import pytest
from gpu_platform.adapters.postgres.repositories import Operations
from gpu_platform.application.serving_incidents import ServingIncidentService
from gpu_platform.application.user_workloads import UserWorkloadService
from gpu_platform.domain.models import Problem
from gpu_platform_contracts.serving_incidents import POLICY, pending_authority
from gpu_platform_evidence import digest, generate
from test_allocation_authority_provider import source_registration
from test_quota_accounting import query
from test_serving_groups import group_row
from test_serving_incidents import accounting
from test_serving_incidents import incident_case as incident_case
from test_user_serving_routes import route_case as route_case


def sources(h, row):
    group = group_row(h, row)
    runtime = group["binding"]["user_runtime"]
    pairs = []
    for node in sorted(runtime["nodes"], key=lambda n: n["rank"]):
        _, allocation = source_registration(str(node["uid"]), str(uuid4()))
        allocation["registration"]["scope"]["cluster_uid"] = runtime["cluster_uid"]
        release = copy.deepcopy(allocation)
        release["registration"].update(
            source_id=str(uuid4()),
            epoch=str(uuid4()),
            public_key=generate()[1],
            principal="independent-release-authority",
            profile="operational-release-v1",
            capabilities=["operational_release"],
        )
        with h.db.uow() as u:
            actor = UserWorkloadService.actor(u, h.operator)
            for kind, registered in (("allocation", allocation), ("release", release)):
                getattr(u, kind + "_authority").register(
                    registered,
                    hashlib.sha256(uuid4().bytes).hexdigest(),
                    0,
                    actor=actor,
                    project_id=group["project_id"],
                )
            u.commit()
        pairs.append((allocation, release))
    return pairs


def replan_body(service, h, row, request):
    plan = service.read(h.operator, row["id"])
    return dict(
        incident_id=request["id"],
        previous_request_sha256=digest(request),
        plan_sha256=plan["plan_sha256"],
        policy=POLICY,
        reason="TEST current source revision",
    )


def test_registered_candidates_pin_exact_UUID_boot_and_independent_current_sources(
    h, incident_case
):
    row, _, _, service, _, _ = incident_case
    pairs = sources(h, row)
    plan = service.read(h.operator, row["id"])
    scope = plan["target"]["registered_device_scope"]
    assert scope["ready_for_host_verification"] and len(scope["candidates"]) == 2
    assert len(scope["source_heads"]) == 4 and not scope["reasons"]
    for candidate, (allocation, release) in zip(scope["candidates"], pairs, strict=True):
        assert candidate["boot_id"] == allocation["registration"]["scope"]["boot_id"]
        assert candidate["device_uuids"] == allocation["registration"]["devices"]
        assert candidate["allocation_source"]["registration_sha256"] == digest(allocation)
        assert candidate["release_source"]["registration_sha256"] == digest(release)
    assert not scope["host_verified"] and not scope["historical_allocation_verified"]
    assert not plan["device_scope_resolved"]
    assert all(plan[k] is value for k, value in pending_authority().items())
    # Equal aggregate GPU counts cannot hide asymmetric rank coverage (1+3
    # devices for a uniform two-rank, two-GPU-per-rank request).
    from gpu_platform.domain.serving_incident_scope import registered_scope

    group = group_row(h, row)
    rows = {kind: [] for kind in ("allocation", "release")}
    for rank, pair in enumerate(pairs):
        for kind, original in zip(("allocation", "release"), pair, strict=True):
            registered = copy.deepcopy(original)
            if rank == 1:
                registered["registration"]["devices"].extend(
                    ["GPU-" + str(uuid4()), "GPU-" + str(uuid4())]
                )
            rows[kind].append(
                dict(
                    id=registered["registration"]["source_id"],
                    epoch=registered["registration"]["epoch"],
                    revision=1,
                    revoked=False,
                    body=registered,
                    tenant_id=group["tenant_id"],
                    project_id=group["project_id"],
                )
            )
    # Keep the paired device set equal while retaining 1+3 asymmetry.
    rows["release"][1]["body"]["registration"]["devices"] = list(
        rows["allocation"][1]["body"]["registration"]["devices"]
    )
    mismatch = registered_scope(group, rows, 4)
    assert len(mismatch["candidates"]) == 2
    assert not mismatch["ready_for_host_verification"]
    assert mismatch["reasons"] == [{"reason": "ReservedGPUCoverageMismatch"}]


@pytest.mark.parametrize(
    "fault",
    [
        "revoked",
        "cluster",
        "boot",
        "devices",
        "binding",
        "principal",
        "key",
        "profile",
        "duplicate",
        "row-revision",
    ],
)
def test_incomplete_changed_or_self_attesting_pair_never_resolves_scope(h, incident_case, fault):
    row, _, _, service, _, _ = incident_case
    pairs = sources(h, row)
    allocation, release = pairs[0]
    source_id = release["registration"]["source_id"]
    changed = copy.deepcopy(release)
    r = changed["registration"]
    if fault == "revoked":
        query(
            h,
            "UPDATE control.release_authority_sources SET revoked=true,revision=revision+1 WHERE id=%s",
            (source_id,),
        )
    elif fault == "row-revision":
        query(
            h,
            "UPDATE control.release_authority_sources SET revision=revision+1 WHERE id=%s",
            (source_id,),
        )
    elif fault == "duplicate":
        r.update(source_id=str(uuid4()), epoch=str(uuid4()), public_key=generate()[1])
        with h.db.uow() as u:
            actor = UserWorkloadService.actor(u, h.operator)
            u.release_authority.register(
                changed,
                hashlib.sha256(uuid4().bytes).hexdigest(),
                0,
                actor=actor,
                project_id=group_row(h, row)["project_id"],
            )
            u.commit()
    else:
        if fault in {"cluster", "boot"}:
            r["scope"]["cluster_uid" if fault == "cluster" else "boot_id"] = str(uuid4())
        elif fault == "devices":
            r["devices"] = ["GPU-" + str(uuid4())]
        elif fault == "binding":
            r["authority_binding"] = "e" * 64
        elif fault == "profile":
            r.update(profile="physical-release-v1", capabilities=["physical_release"])
        else:
            r["public_key" if fault == "key" else "principal"] = allocation["registration"][
                "public_key" if fault == "key" else "principal"
            ]
        from psycopg.types.json import Jsonb

        query(
            h,
            "UPDATE control.release_authority_sources SET body=%s WHERE id=%s",
            (Jsonb(changed), source_id),
        )
    before = accounting(h)
    plan = service.read(h.operator, row["id"])
    scope = plan["target"]["registered_device_scope"]
    assert not scope["ready_for_host_verification"] and scope["reasons"]
    assert not scope["host_verified"] and not plan["fencing_verified"]
    assert accounting(h) == before


@pytest.mark.parametrize("registration_lock", [681954059, 681954060])
def test_existing_registration_barrier_excludes_phantom_second_source(
    h, incident_case, registration_lock
):
    row = incident_case[0]
    sources(h, row)
    with h.db.uow() as u:
        u.serving_incidents.snapshot(group_row(h, row))
        with psycopg.connect(h.dsn) as concurrent:
            concurrent.execute("SET LOCAL lock_timeout='100ms'")
            with pytest.raises(psycopg.errors.LockNotAvailable):
                concurrent.execute("SELECT pg_advisory_xact_lock(%s)", (registration_lock,))


def test_same_incident_replan_preserves_original_request_and_never_releases(h, incident_case):
    row, _, revision, service, old_plan, body = incident_case
    first = service.request(h.operator, row["id"], body, revision, "request")
    sources(h, row)
    assert not service.read(h.operator, row["id"])["incident_current"]
    values = replan_body(service, h, row, first)
    before = accounting(h)
    updated = service.replan(h.operator, row["id"], values, revision, "replan")
    assert updated["id"] == first["id"] and updated["requester_id"] == first["requester_id"]
    assert updated["request_revision"] == 2 and updated["previous_request_sha256"] == digest(first)
    assert updated["plan_sha256"] != old_plan["plan_sha256"]
    assert accounting(h) == before
    current = ServingIncidentService(h.db.uow).read(h.operator, row["id"])
    assert current["incident"] == updated and current["incident_current"]
    assert service.replan(h.operator, row["id"], values, revision, "replan") == updated
    events = query(
        h,
        "SELECT kind,body FROM control.serving_group_events WHERE kind IN ('LostEvidenceIncidentRequested','LostEvidenceIncidentReplanned') ORDER BY position",
    )
    assert [e["body"] for e in events] == [first, updated]
    assert all(updated[k] is value for k, value in pending_authority().items())


@pytest.mark.parametrize("fault", ["id", "previous", "current", "revision", "no-change"])
def test_replan_exact_previous_receipt_and_current_plan_CAS(h, incident_case, fault):
    row, _, revision, service, _, body = incident_case
    first = service.request(h.operator, row["id"], body, revision, "request")
    if fault != "no-change":
        sources(h, row)
    values = replan_body(service, h, row, first)
    if fault == "id":
        values["incident_id"] = str(uuid4())
    elif fault == "previous":
        values["previous_request_sha256"] = "f" * 64
    elif fault == "current":
        values["plan_sha256"] = "f" * 64
    elif fault == "revision":
        revision -= 1
    before = accounting(h)
    with pytest.raises(Problem):
        service.replan(h.operator, row["id"], values, revision, "replan")
    assert service.read(h.operator, row["id"])["incident"] == first
    assert accounting(h) == before


def test_concurrent_replan_one_revision_and_audit_failure_is_atomic(h, incident_case, monkeypatch):
    row, _, revision, service, _, body = incident_case
    first = service.request(h.operator, row["id"], body, revision, "request")
    sources(h, row)
    values = replan_body(service, h, row, first)
    before = accounting(h)

    def fail(*args, **kwargs):
        raise RuntimeError("TEST audit unavailable")

    with monkeypatch.context() as patch:
        patch.setattr(Operations, "audit", fail)
        with pytest.raises(RuntimeError):
            service.replan(h.operator, row["id"], values, revision, "same")
    assert service.read(h.operator, row["id"])["incident"] == first
    with ThreadPoolExecutor(max_workers=4) as workers:
        results = list(
            workers.map(
                lambda _: h.db.run(
                    lambda: service.replan(h.operator, row["id"], values, revision, "same")
                ),
                range(4),
            )
        )
    assert all(result == results[0] for result in results)
    assert (
        len(
            query(
                h,
                "SELECT * FROM control.serving_group_events WHERE kind='LostEvidenceIncidentReplanned'",
            )
        )
        == 1
    )
    assert accounting(h) == before


def test_current_permission_checked_on_replan_and_replay(h, incident_case):
    row, _, revision, service, _, body = incident_case
    first = service.request(h.operator, row["id"], body, revision, "request")
    sources(h, row)
    values = replan_body(service, h, row, first)
    with pytest.raises(Problem):
        service.replan(h.token, row["id"], values, revision, "replan")
    service.replan(h.operator, row["id"], values, revision, "replan")
    query(
        h, "UPDATE control.principals SET policy_admin=false,revision=revision+1 WHERE policy_admin"
    )
    with pytest.raises(Problem):
        service.replan(h.operator, row["id"], values, revision, "replan")


def test_source_share_lock_excludes_rotation_until_target_snapshot_ends(h, incident_case):
    row = incident_case[0]
    pairs = sources(h, row)
    group = group_row(h, row)
    source_id = pairs[0][1]["registration"]["source_id"]
    with h.db.uow() as u:
        assert u.serving_incidents.snapshot(group)["registered_device_scope"][
            "ready_for_host_verification"
        ]
        with psycopg.connect(h.dsn) as concurrent:
            concurrent.execute("SET LOCAL lock_timeout='100ms'")
            with pytest.raises(psycopg.errors.LockNotAvailable):
                concurrent.execute(
                    "UPDATE control.release_authority_sources SET revoked=true,revision=revision+1 WHERE id=%s",
                    (source_id,),
                )
    query(
        h,
        "UPDATE control.release_authority_sources SET revoked=true,revision=revision+1 WHERE id=%s",
        (source_id,),
    )
    assert not incident_case[3].read(h.operator, row["id"])["target"]["registered_device_scope"][
        "ready_for_host_verification"
    ]


def test_replan_client_CLI_HTTP_roundtrip_keeps_same_incident(h, incident_case):
    import json

    import typer
    from gpu_platform_cli.serving import register_serving_cli
    from gpu_platform_client.client import Client
    from typer.testing import CliRunner

    row, _, revision, service, _, body = incident_case
    first = service.request(h.operator, row["id"], body, revision, "request")
    sources(h, row)
    values = replan_body(service, h, row, first)
    cli = typer.Typer()
    register_serving_cli(
        cli,
        lambda _: Client("http://testserver", h.operator, transport=h.client._transport),
        lambda v: typer.echo(json.dumps(v)),
    )
    args = [
        "serving",
        "incident-replan",
        row["id"],
        "--incident-id",
        first["id"],
        "--previous-request-sha256",
        values["previous_request_sha256"],
        "--plan-sha256",
        values["plan_sha256"],
        "--revision",
        str(revision),
        "--reason",
        values["reason"],
        "--key",
        "cli-replan",
    ]
    result = CliRunner().invoke(cli, args)
    assert result.exit_code == 0, result.output
    response = json.loads(result.output)
    assert response["id"] == first["id"] and response["request_revision"] == 2
    assert not response["credit_hold_released"] and not response["fencing_verified"]
    replay = CliRunner().invoke(cli, args)
    assert replay.exit_code == 0 and json.loads(replay.output) == response


@pytest.mark.parametrize("change", ["boot", "device"])
def test_replan_retains_first_registered_baseline_and_rejects_device_alias(
    h, incident_case, change
):
    row, _, revision, service, _, _ = incident_case
    pairs = sources(h, row)
    plan = service.read(h.operator, row["id"])
    first = service.request(
        h.operator,
        row["id"],
        dict(
            plan_sha256=plan["plan_sha256"],
            policy=POLICY,
            reason="TEST baseline before maintenance",
        ),
        revision,
        "request",
    )
    assert len(first["registered_device_baseline"]) == 2
    new_boot, new_device = str(uuid4()), "GPU-" + str(uuid4())
    with h.db.uow() as u:
        actor = UserWorkloadService.actor(u, h.operator)
        for kind, registered in zip(("allocation", "release"), pairs[0], strict=True):
            changed = copy.deepcopy(registered)
            r = changed["registration"]
            r.update(epoch=str(uuid4()), revision=2, public_key=generate()[1])
            if change == "boot":
                r["scope"]["boot_id"] = new_boot
            else:
                r["devices"] = [new_device]
            getattr(u, kind + "_authority").register(
                changed,
                hashlib.sha256(uuid4().bytes).hexdigest(),
                1,
                actor=actor,
                project_id=group_row(h, row)["project_id"],
            )
        u.commit()
    values = replan_body(service, h, row, first)
    before = accounting(h)
    if change == "device":
        with pytest.raises(Problem, match="ServingIncidentDeviceChanged"):
            service.replan(h.operator, row["id"], values, revision, "replan")
        assert service.read(h.operator, row["id"])["incident"] == first
    else:
        updated = service.replan(h.operator, row["id"], values, revision, "replan")
        assert updated["registered_device_baseline"] == first["registered_device_baseline"]
        assert updated["target"]["registered_device_scope"]["candidates"][0]["boot_id"] == new_boot
        assert updated["registered_device_baseline"][0]["boot_id"] != new_boot
        assert not updated["fencing_verified"]
    assert accounting(h) == before
