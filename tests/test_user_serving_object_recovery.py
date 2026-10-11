"""Fresh DB/API/worker; synthetic Kubernetes is NOT physical return authority."""

import copy
from concurrent.futures import ThreadPoolExecutor
from uuid import uuid4

import pytest
from fastapi.testclient import TestClient
from gpu_platform.adapters.postgres.repositories import Operations
from gpu_platform.application.user_serving_recovery import UserServingRecoveryService
from gpu_platform.domain.models import Problem
from gpu_platform.transport.api import create_app
from test_quota_accounting import query
from test_serving_deployments import stop
from test_serving_groups import group_row
from test_serving_placement_registry import transport_identity
from test_user_serving_routes import route_case as route_case


@pytest.fixture
def lost(h, route_case):
    row, route, api, catalog, manager, worker = route_case
    transport_identity(api)  # TEST descriptor, never real cluster authority.
    manager.register(h.operator, row["id"], route, 0, "register")
    manager.start(h.token, row["id"], 3, "start")
    api.lose_create = True
    assert worker.once()
    g = group_row(h, row)
    assert g["state"] == "Unknown" and g["lws_uid"] is None
    assert stop(h, row, revision=4).status_code == 200
    for value in api.objects.values():
        if value.get("kind") == "LeaderWorkerSet":
            value["metadata"]["resourceVersion"] = "1"
    command = query(h, "SELECT * FROM control.serving_commands WHERE action='Create'")[0]
    body = dict(
        command_id=str(command["id"]),
        lease_epoch=command["lease_epoch"],
        reason="test logical cleanup only",
    )
    service = UserServingRecoveryService(h.db.uow, catalog)
    return row, api, catalog, worker, body, service


def unknown_preserved(h):
    assert (
        query(h, "SELECT state FROM control.serving_commands WHERE action='Create'")[0]["state"]
        == "Unknown"
    )
    assert any(r["state"] == "Unknown" for r in query(h, "SELECT state FROM control.reservations"))
    assert any(r["state"] == "Unknown" for r in query(h, "SELECT state FROM control.credit_holds"))
    assert not query(h, "SELECT * FROM control.ledger")
    assert not query(h, "SELECT * FROM control.usage_intervals")


def test_same_unknown_command_UID_recovery_then_existing_worker_delete_never_refunds(h, lost):
    row, api, _, worker, body, service = lost
    result = service.recover(h.operator, row["id"], body, 4, "recover")
    assert result["purpose"] == "cleanup-only" and result["create_outcome"] == "Unknown"
    assert (
        not result["execution_enabled"]
        and not result["physical_return_verified"]
        and not result["reservation_released"]
    )
    assert group_row(h, row)["state"] == "Stopping"
    unknown_preserved(h)
    assert worker.once()
    assert group_row(h, row)["state"] == "ApiAbsent"
    unknown_preserved(h)
    before = len(api.calls)
    assert service.recover(h.operator, row["id"], body, 4, "recover") == result
    assert len(api.calls) == before
    assert len([c for c in api.calls if c[0] == "POST"]) == 1
    assert len([c for c in api.calls if c[0] == "DELETE"]) == 1
    assert (
        len(query(h, "SELECT * FROM control.serving_group_events WHERE kind='ObjectUidRecovered'"))
        == 1
    )
    assert (
        len(query(h, "SELECT * FROM control.audit WHERE action='user-serving.object-recovery'"))
        == 1
    )


@pytest.mark.parametrize(
    "fault",
    ["UID", "spec", "deleted", "missing", "namespace", "hash", "generation", "version", "network"],
)
def test_changed_incomplete_or_absent_object_never_binds_or_releases(h, lost, fault):
    row, api, _, _, body, service = lost
    original = api.request
    reads = 0

    def changed(method, path, packet=None):
        nonlocal reads
        status, value = original(method, path, packet)
        if method == "GET" and value.get("kind") == "LeaderWorkerSet":
            reads += 1
            if fault == "network":
                raise OSError("TEST response loss")
            if fault == "UID" and reads == 2:
                value["metadata"]["uid"] = str(uuid4())
            elif fault == "spec":
                value["spec"]["replicas"] = 2
            elif fault == "deleted":
                value["metadata"]["deletionTimestamp"] = "2026-10-12T00:00:00Z"
            elif fault == "missing":
                return 404, {}
            elif fault == "namespace":
                value["metadata"]["namespace"] = "different"
            elif fault == "hash":
                value["metadata"]["annotations"]["gpu-platform.dev/manifest-sha256"] = "f" * 64
            elif fault == "generation":
                value["metadata"]["generation"] = True
            elif fault == "version":
                value["metadata"].pop("resourceVersion")
        return status, value

    api.request = changed
    with pytest.raises((Problem, ValueError, OSError)):
        service.recover(h.operator, row["id"], body, 4, "recover")
    assert group_row(h, row)["lws_uid"] is None
    unknown_preserved(h)
    assert not query(h, "SELECT * FROM control.serving_commands WHERE action='Delete'")


@pytest.mark.parametrize("fault", ["user", "revision", "command", "epoch", "disabled", "catalog"])
def test_auth_and_exact_command_CAS_reject_before_network(h, lost, fault):
    row, api, _, _, body, service = lost
    credential, revision = h.operator, 4
    if fault == "user":
        credential = h.token
    elif fault == "revision":
        revision = 3
    elif fault == "command":
        body["command_id"] = str(uuid4())
    elif fault == "epoch":
        body["lease_epoch"] += 1
    elif fault == "disabled":
        query(h, "UPDATE control.principals SET disabled=true WHERE policy_admin")
    else:
        service.catalog = None
    before = len(api.calls)
    with pytest.raises(Problem):
        service.recover(credential, row["id"], body, revision, "recover")
    assert len(api.calls) == before
    unknown_preserved(h)


def test_admin_rechecked_after_GET_and_replay_even_when_owner_revoked(h, lost):
    row, api, _, _, body, service = lost
    query(
        h, "UPDATE control.memberships SET active=false WHERE principal_id=%s", (row["owner_id"],)
    )
    original = api.request
    changed = False

    def revoke(method, path, packet=None):
        nonlocal changed
        result = original(method, path, packet)
        if not changed and result[1].get("kind") == "LeaderWorkerSet":
            changed = True
            query(
                h,
                "UPDATE control.principals SET policy_admin=false,revision=revision+1 WHERE policy_admin",
            )
        return result

    api.request = revoke
    with pytest.raises(Problem):
        service.recover(h.operator, row["id"], body, 4, "recover")
    assert group_row(h, row)["lws_uid"] is None
    unknown_preserved(h)


def test_audit_failure_rolls_back_UID_Delete_and_immutable_event(h, lost, monkeypatch):
    row, _, _, _, body, service = lost

    def fail(*args, **kwargs):
        raise RuntimeError("TEST audit denied")

    monkeypatch.setattr(Operations, "audit", fail)
    with pytest.raises(RuntimeError):
        service.recover(h.operator, row["id"], body, 4, "recover")
    assert group_row(h, row)["lws_uid"] is None
    assert not query(h, "SELECT * FROM control.serving_commands WHERE action='Delete'")
    assert not query(
        h, "SELECT * FROM control.serving_group_events WHERE kind='ObjectUidRecovered'"
    )
    unknown_preserved(h)


def test_concurrent_same_key_and_process_restart_keep_single_event_and_Delete(h, lost):
    row, _, catalog, worker, body, _ = lost

    def recover():
        return UserServingRecoveryService(h.db.uow, catalog).recover(
            h.operator, row["id"], body, 4, "recover"
        )

    with ThreadPoolExecutor(2) as pool:
        results = list(pool.map(lambda _: recover(), range(2)))
    assert results[0] == results[1]
    assert len(query(h, "SELECT * FROM control.serving_commands WHERE action='Delete'")) == 1
    assert (
        len(query(h, "SELECT * FROM control.serving_group_events WHERE kind='ObjectUidRecovered'"))
        == 1
    )
    assert worker.once()
    assert recover() == results[0]
    unknown_preserved(h)


def test_API_client_and_closed_request_contract(h, lost):
    from gpu_platform_client.client import Client

    row, _, catalog, _, body, _ = lost
    app = create_app(
        h.service, h.db.run, "recovery-test-secret-32-characters", user_serving_catalog=catalog
    )
    with TestClient(app) as transport:
        path = "/api/v1/user-serving-deployments/" + row["id"] + ":recover-object"
        headers = {
            "Authorization": "Bearer " + h.operator,
            "If-Match": '"4"',
            "Idempotency-Key": "recover",
        }
        assert (
            transport.post(
                path, json={**body, "lws_uid": str(uuid4())}, headers=headers
            ).status_code
            == 422
        )
        assert (
            transport.post(path, json={**body, "lease_epoch": True}, headers=headers).status_code
            == 422
        )
        with Client("http://testserver", h.operator, transport=transport._transport) as client:
            result = client.recover_user_serving_object(row["id"], body, 4, "recover")
            assert result["purpose"] == "cleanup-only"
    unknown_preserved(h)


def test_running_unknown_is_not_recovered_for_launch_or_automatically_cancelled(h, route_case):
    row, route, api, catalog, manager, worker = route_case
    transport_identity(api)
    manager.register(h.operator, row["id"], route, 0, "register")
    manager.start(h.token, row["id"], 3, "start")
    api.lose_create = True
    assert worker.once()
    command = query(h, "SELECT * FROM control.serving_commands WHERE action='Create'")[0]
    body = dict(
        command_id=str(command["id"]), lease_epoch=command["lease_epoch"], reason="not cancelled"
    )
    before = len(api.calls)
    with pytest.raises(Problem, match="UserServingRecoveryCleanupRequired"):
        UserServingRecoveryService(h.db.uow, catalog).recover(
            h.operator, row["id"], body, 4, "recover"
        )
    assert len(api.calls) == before and group_row(h, row)["lws_uid"] is None
    assert (
        query(h, "SELECT desired FROM control.workloads WHERE coordinator='serving-lws'")[0][
            "desired"
        ]
        == "Run"
    )
    unknown_preserved(h)


def test_replay_still_rechecks_current_admin_without_more_cluster_reads(h, lost):
    row, api, _, _, body, service = lost
    service.recover(h.operator, row["id"], body, 4, "recover")
    before = len(api.calls)
    query(h, "UPDATE control.principals SET disabled=true WHERE policy_admin")
    with pytest.raises(Problem):
        service.recover(h.operator, row["id"], body, 4, "recover")
    assert len(api.calls) == before
    unknown_preserved(h)


def test_status_only_resourceVersion_update_is_not_UID_or_spec_adoption(h, lost):
    row, api, _, _, body, service = lost
    original = api.request
    reads = 0

    def updated(method, path, packet=None):
        nonlocal reads
        result = original(method, path, packet)
        if result[1].get("kind") == "LeaderWorkerSet":
            reads += 1
            result[1]["metadata"]["resourceVersion"] = str(reads)
            result[1]["status"] = {"readyReplicas": reads - 1}
        return result

    api.request = updated
    assert service.recover(h.operator, row["id"], body, 4, "recover")["purpose"] == "cleanup-only"
    assert reads == 2
    unknown_preserved(h)


def test_CLI_recovery_after_route_expiry_and_owner_revocation_keeps_cleanup_separate(h, lost):
    import json
    from datetime import timedelta

    import typer
    from gpu_platform_cli.serving import register_serving_cli
    from gpu_platform_client.client import Client
    from typer.testing import CliRunner

    row, _, catalog, worker, body, _ = lost
    query(
        h, "UPDATE control.memberships SET active=false WHERE principal_id=%s", (row["owner_id"],)
    )
    # Actual cleanup does not invoke the expired route's new-launch gates.
    original = catalog.resolve

    def expired(route, group):
        runtime = original(route, group)
        runtime.clock = lambda: group["deadline"] + timedelta(seconds=1)
        return runtime

    catalog.resolve = expired
    app = create_app(
        h.service, h.db.run, "recovery-cli-test-secret-32-characters", user_serving_catalog=catalog
    )
    with TestClient(app) as transport:
        cli = typer.Typer()
        register_serving_cli(
            cli,
            lambda _: Client("http://testserver", h.operator, transport=transport._transport),
            lambda v: typer.echo(json.dumps(v)),
        )
        result = CliRunner().invoke(
            cli,
            [
                "serving",
                "recover-object",
                row["id"],
                "--command-id",
                body["command_id"],
                "--lease-epoch",
                str(body["lease_epoch"]),
                "--revision",
                "4",
                "--reason",
                "logical cleanup",
                "--key",
                "cli-recovery",
            ],
        )
        assert result.exit_code == 0, result.output
        response = json.loads(result.output)
        assert response["purpose"] == "cleanup-only" and response["create_outcome"] == "Unknown"
    assert worker.once()
    unknown_preserved(h)


@pytest.mark.parametrize("fault", ["body", "key", "transport", "group", "audit-rollback-restart"])
def test_interleaving_or_lost_response_reconciles_only_same_original_operation(
    h, lost, monkeypatch, fault
):
    row, api, catalog, _, body, service = lost
    if fault in {"body", "key"}:
        result = service.recover(h.operator, row["id"], body, 4, "recover")
        before = len(api.calls)
        if fault == "body":
            with pytest.raises(Problem):
                service.recover(h.operator, row["id"], {**body, "reason": "changed"}, 4, "recover")
        else:
            with pytest.raises(Problem):
                service.recover(h.operator, row["id"], body, 4, "different-key")
        assert len(api.calls) == before
        assert (
            UserServingRecoveryService(h.db.uow, catalog).recover(
                h.operator, row["id"], body, 4, "recover"
            )
            == result
        )
    elif fault == "audit-rollback-restart":
        original = Operations.audit
        monkeypatch.setattr(
            Operations,
            "audit",
            lambda *a, **k: (_ for _ in ()).throw(OSError("TEST audit response loss")),
        )
        with pytest.raises(OSError):
            service.recover(h.operator, row["id"], body, 4, "recover")
        monkeypatch.setattr(Operations, "audit", original)
        assert (
            UserServingRecoveryService(h.db.uow, catalog).recover(
                h.operator, row["id"], body, 4, "recover"
            )["purpose"]
            == "cleanup-only"
        )
    else:
        original = api.request
        changed = False

        def replace(method, path, packet=None):
            nonlocal changed
            result = original(method, path, packet)
            if not changed and result[1].get("kind") == "LeaderWorkerSet":
                changed = True
                if fault == "transport":
                    catalog.transports = dict(catalog.transports)
                    catalog.transports[next(iter(catalog.transports))] = copy.copy(api)
                else:
                    query(
                        h, "UPDATE control.serving_commands SET state='Done' WHERE action='Create'"
                    )  # TEST concurrent original receipt.
            return result

        api.request = replace
        with pytest.raises(Problem):
            service.recover(h.operator, row["id"], body, 4, "recover")
        assert group_row(h, row)["lws_uid"] is None
        if fault == "group":
            # TEST receipt mutation is not an Unknown exposure release.
            assert any(
                r["state"] == "Unknown" for r in query(h, "SELECT state FROM control.credit_holds")
            )
            return
    unknown_preserved(h)
