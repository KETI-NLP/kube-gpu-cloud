"""Durable user submission journeys; no Kubernetes calls or general job admission."""

import json
import socket
import subprocess
import sys
import time
from concurrent.futures import ThreadPoolExecutor
from datetime import UTC, datetime, timedelta
from pathlib import Path
from uuid import uuid4

import httpx
import psycopg
import pytest
from gpu_platform.adapters.postgres.bootstrap import ALICE, BOB, TENANT
from gpu_platform.adapters.postgres.database import migrate
from gpu_platform.adapters.postgres.repositories import Operations
from gpu_platform.application.user_workloads import UserWorkloadService
from gpu_platform_contracts.planning import plan_workload, revision_document
from gpu_platform_contracts.workloads import WorkloadSpec
from test_credit_execution import setup
from test_credit_management import headers
from test_serving_plans import snapshot

ROOT = Path(__file__).resolve().parents[1]
PATH = "/api/v1/user-workloads"
POLICY = "/api/v1/user-workload-policies"
POOL = "33333333-3333-4333-8333-333333333333"


def spec(h, training=False):
    value = json.loads(
        (
            ROOT / "examples/user-workloads" / ("training.json" if training else "batch.json")
        ).read_text()
    )
    value["project_id"] = h.project
    value["resources"]["pool_id"] = POOL
    value["argv"] += ["private-argument"]
    value["environment"] = [{"name": "PUBLIC", "value": "private-value"}]
    return value


def policy(h, revision=1):
    value = json.loads((ROOT / "examples/user-workloads/policy.json").read_text())
    value.update(project_id=h.project, pool_id=POOL, revision=revision)
    return {"policy": value, "enabled": True, "reason": "explicit project policy"}


def publish(h, values=None, revision=0, key=None, credential=None):
    return h.client.put(
        POLICY,
        json=values or policy(h, revision + 1),
        headers={
            "Authorization": "Bearer " + (credential or h.operator),
            "If-Match": f'"{revision}"',
            "Idempotency-Key": key or f"policy-{revision}",
        },
    )


def installed(h):
    result = publish(h)
    assert result.status_code == 200, result.text


def create(h, body=None, key="user-create", credential=None):
    return h.client.post(
        PATH,
        json=body or spec(h),
        headers={"Authorization": "Bearer " + (credential or h.token), "Idempotency-Key": key},
    )


def preflight(h, row, credential=None):
    return h.client.post(
        f"{PATH}/{row['id']}:preflight",
        headers={"Authorization": "Bearer " + (credential or h.token)},
    )


def cancel(h, row, key="user-cancel", revision=1, credential=None):
    return h.client.post(
        f"{PATH}/{row['id']}:cancel",
        json={"reason": "cancel queued intent"},
        headers={
            "Authorization": "Bearer " + (credential or h.token),
            "Idempotency-Key": key,
            "If-Match": f'"{revision}"',
        },
    )


def sql(h, statement, args=()):
    with psycopg.connect(h.dsn) as c:
        cursor = c.execute(statement, args)
        return cursor.fetchall() if cursor.description else None


def test_policy_submission_cancel_journey_no_accounting_or_dispatch(h):
    before = snapshot(h)
    installed(h)
    body = spec(h)
    result = create(h, body)
    assert result.status_code == 201, result.text
    row = result.json()
    assert row["state"] == "AwaitingAdmission" and result.headers["etag"] == '"1"'
    assert row["execution_enabled"] is row["reservation_created"] is False
    assert "private-argument" not in result.text and "private-value" not in result.text
    assert result.headers["cache-control"] == "no-store"
    assert create(h).json() == row
    assert UserWorkloadService(h.db.uow).get(h.token, row["id"])["id"] == row["id"]
    raw = h.client.get(f"{PATH}/{row['id']}/spec", headers=h.headers)
    assert raw.json()["spec"] == revision_document(WorkloadSpec.model_validate(body))
    assert raw.json()["revision_sha256"] == plan_workload(body)["revision_sha256"]
    preview = preflight(h, row)
    assert preview.status_code == 200, preview.text
    assert preview.json()["quota"]["fits"] is True
    assert preview.json()["credit"]["reason"] == "Unpriced"
    assert preview.json()["admission_ready"] is False
    assert preview.json()["eta"]["state"] == "unknown"
    stopped = cancel(h, row)
    assert stopped.status_code == 200 and stopped.json()["state"] == "Cancelled"
    assert stopped.headers["etag"] == '"2"'
    assert cancel(h, row).json() == stopped.json()
    assert cancel(h, row, key="stale").status_code == 412
    assert cancel(h, row, key="already", revision=2).status_code == 409
    assert preflight(h, row).status_code == 409
    after = snapshot(h)
    changed = {
        "user_workload_policies",
        "user_workload_revisions",
        "user_workload_submissions",
        "audit",
        "idempotency",
    }
    assert {k: v for k, v in before.items() if k not in changed} == {
        k: v for k, v in after.items() if k not in changed
    }
    assert after["audit"] - before["audit"] == 3
    assert h.worker.once() is False


def test_policy_authority_and_revision_history(h):
    assert publish(h, credential=h.token).status_code == 403
    first = publish(h)
    assert first.status_code == 200 and publish(h).json() == first.json()
    assert publish(h, key="stale").status_code == 412
    wrong = policy(h, 5)
    assert publish(h, wrong, revision=1).status_code == 422
    value = policy(h, 2)
    value["enabled"] = False
    assert publish(h, value, revision=1).status_code == 200
    assert create(h).status_code == 409
    assert len(sql(h, "SELECT * FROM control.user_workload_policies")) == 2
    assert (
        h.client.get(
            POLICY, params={"project_id": h.project, "pool_id": POOL}, headers=h.headers
        ).json()["revision"]
        == 2
    )


@pytest.mark.parametrize(
    "change,code",
    [
        (
            lambda p: p["policy"].update(allowed_registries=["other.example"]),
            "ImageRegistryNotAllowed",
        ),
        (lambda p: p["policy"].update(storage_grants=[]), "StorageReferenceNotAllowed"),
        (lambda p: p["policy"]["ceiling"].update(cpu_millicores=1), "ResourceCeilingExceeded"),
        (lambda p: p["policy"]["ceiling"].update(max_allocated_seconds=1), "TimeLimitExceeded"),
        (
            lambda p: p["policy"].update(allowed_network_profiles=["other"]),
            "NetworkProfileNotAllowed",
        ),
    ],
)
def test_current_policy_controls_new_submission_and_preflight(h, change, code):
    installed(h)
    row = create(h).json()
    newer = policy(h, 2)
    change(newer)
    assert publish(h, newer, revision=1).status_code == 200
    for result in (create(h, key="new"), preflight(h, row)):
        assert result.status_code == 422 and result.json()["error"]["code"] == code
    # Same key retrieves a historical receipt only; GET shows the current mutable state.
    assert create(h).json() == row
    assert cancel(h, row).status_code == 200


def test_policy_expiry_is_evaluated_again(h):
    values = policy(h)
    values["policy"]["expires_at"] = (datetime.now(UTC) + timedelta(hours=1)).isoformat()
    assert publish(h, values).status_code == 200
    row = create(h).json()
    # Clock injection changes evaluation time without mutating immutable policy history.
    from unittest.mock import patch

    with patch(
        "gpu_platform.adapters.postgres.credit_management.CreditManagement.now",
        return_value=datetime.now(UTC) + timedelta(hours=2),
    ):
        assert preflight(h, row).json()["error"]["code"] == "PolicyExpired"
    assert cancel(h, row).status_code == 200


@pytest.mark.parametrize("route", ["get", "raw", "page", "preflight", "cancel", "submit", "policy"])
def test_project_boundary_and_revoked_access(h, route):
    installed(h)
    row = create(h).json()
    other = {"Authorization": "Bearer " + h.bob}
    if route == "get":
        r = h.client.get(f"{PATH}/{row['id']}", headers=other)
    elif route == "raw":
        r = h.client.get(f"{PATH}/{row['id']}/spec", headers=other)
    elif route == "page":
        r = h.client.get(PATH, params={"project_id": h.project}, headers=other)
    elif route == "preflight":
        r = preflight(h, row, h.bob)
    elif route == "cancel":
        r = cancel(h, row, credential=h.bob)
    elif route == "submit":
        r = create(h, credential=h.bob)
    else:
        r = h.client.get(POLICY, params={"project_id": h.project, "pool_id": POOL}, headers=other)
    assert r.status_code == 404
    sql(h, "UPDATE control.memberships SET active=false WHERE principal_id=%s", (ALICE,))
    assert create(h).status_code == 404
    assert h.client.get(f"{PATH}/{row['id']}", headers=h.headers).status_code == 404


def test_raw_spec_and_budget_private_to_owner_or_manager(h):
    installed(h)
    row = create(h).json()
    sql(
        h,
        "INSERT INTO control.memberships(tenant_id,project_id,principal_id,role) VALUES (%s,%s,%s,'researcher')",
        (TENANT, h.project, BOB),
    )
    other = {"Authorization": "Bearer " + h.bob}
    assert h.client.get(f"{PATH}/{row['id']}", headers=other).status_code == 200
    assert h.client.get(f"{PATH}/{row['id']}/spec", headers=other).status_code == 403
    assert preflight(h, row, h.bob).status_code == 403
    assert cancel(h, row, credential=h.bob).status_code == 403
    sql(
        h,
        "UPDATE control.memberships SET role='manager' WHERE principal_id=%s AND project_id=%s",
        (BOB, h.project),
    )
    assert h.client.get(f"{PATH}/{row['id']}/spec", headers=other).status_code == 200
    assert preflight(h, row, h.bob).status_code == 200
    assert cancel(h, row, credential=h.bob).status_code == 200


def test_concurrent_canonical_submit_and_cancel_one_effect(h):
    installed(h)
    with ThreadPoolExecutor(max_workers=6) as pool:
        results = list(pool.map(lambda _: create(h), range(12)))
    assert all(r.status_code == 201 for r in results)
    assert len({r.json()["id"] for r in results}) == 1
    row = results[0].json()
    same = spec(h)
    same["storage_refs"].reverse()
    assert create(h, same).json() == row
    changed = spec(h)
    changed["argv"].append("changed")
    assert create(h, changed).status_code == 409
    with ThreadPoolExecutor(max_workers=6) as pool:
        results = list(pool.map(lambda _: cancel(h, row), range(12)))
    assert all(r.status_code == 200 for r in results)
    assert len(sql(h, "SELECT * FROM control.user_workload_revisions")) == 1
    assert len(sql(h, "SELECT * FROM control.audit WHERE action='user-workload.cancel'")) == 1


def test_same_content_different_keys_are_distinct_submissions_and_pagination(h):
    installed(h)
    rows = [create(h, key=str(i)).json() for i in range(3)]
    assert len({r["id"] for r in rows}) == 3
    assert len({r["revision_sha256"] for r in rows}) == 1
    first = h.client.get(
        PATH, params={"project_id": h.project, "limit": 2}, headers=h.headers
    ).json()
    assert len(first["items"]) == 2
    second = h.client.get(
        PATH,
        params={"project_id": h.project, "after_position": first["next_after_position"]},
        headers=h.headers,
    ).json()
    assert [r["id"] for r in first["items"] + second["items"]] == [r["id"] for r in rows]
    assert second["next_after_position"] is None


@pytest.mark.parametrize("table", ["user_workload_revisions", "user_workload_policies"])
def test_history_immutable_and_repeat_migration(h, table):
    installed(h)
    create(h)
    before = snapshot(h)
    for operation in [
        f"DELETE FROM control.{table}",
        f"UPDATE control.{table} SET created_at=created_at",
    ]:
        with pytest.raises(psycopg.errors.RaiseException), psycopg.connect(h.dsn) as c:
            c.execute(operation)
    migrate(h.dsn)
    assert snapshot(h) == before


def test_audit_failure_rolls_back_submission_and_key(h, monkeypatch):
    installed(h)
    before = snapshot(h)

    def fail(*args, **kwargs):
        raise RuntimeError("injected audit failure")

    with monkeypatch.context() as context:
        context.setattr(Operations, "audit", fail)
        with pytest.raises(RuntimeError, match="injected"):
            create(h)
    assert snapshot(h) == before
    assert create(h).status_code == 201


def configure_credit(h, kind="user-container", amount="2000000"):
    setup(h, amount=amount)
    rate = h.client.get(
        "/api/v1/credit/rates",
        params={"project_id": h.project, "kind": "training"},
        headers=h.headers,
    ).json()
    values = {k: rate[k] for k in ["version_id", "tier", "classes", "cleanup_margin_ms"]} | {
        "reason": "general workload fixture"
    }
    result = h.client.put(
        f"/api/v1/credit/rate-bindings/{h.project}/{kind}",
        json=values,
        headers=headers(h, "general-rate"),
    )
    assert result.status_code == 200, result.text


@pytest.mark.parametrize("blocked", [False, True])
def test_readonly_quota_credit_preview_uses_current_capacity(h, blocked):
    installed(h)
    configure_credit(h, amount="1" if blocked else "2000000")
    body = spec(h)
    body["resources"].update(gpu_per_node=1, gpu_class="nvidia-full")
    row = create(h, body).json()
    if blocked:
        sql(h, "UPDATE control.quota_buckets SET reserved_cpu=cpu_cap WHERE scope_type='physical'")
    before = snapshot(h)
    result = preflight(h, row)
    assert result.status_code == 200, result.text
    result = result.json()
    assert result["credit"]["fits"] is not blocked
    assert result["quota"]["fits"] is not blocked
    assert result["known_policy_checks_pass"] is not blocked
    assert (
        result["admission_ready"]
        is result["reservation_created"]
        is result["execution_enabled"]
        is False
    )
    assert result["credit"]["binding"] is False
    assert snapshot(h) == before
    assert len(sql(h, "SELECT * FROM control.credit_holds")) == 0


@pytest.mark.parametrize(
    "bad",
    [{"policy": {"anything": True}}, {"binding": {}}, {"unknown-secret-name": "secret-material"}],
)
def test_user_cannot_supply_authority_and_validation_is_redacted(h, bad):
    installed(h)
    result = create(h, spec(h) | bad)
    assert result.status_code == 422
    assert "secret-material" not in result.text and "unknown-secret-name" not in result.text
    assert result.headers["cache-control"] == "no-store"


def test_generic_spec_is_not_accepted_by_legacy_trial_endpoint(h):
    installed(h)
    result = h.client.post(
        "/api/v1/workloads", json=spec(h), headers={**h.headers, "Idempotency-Key": "legacy"}
    )
    assert result.status_code == 422
    assert len(sql(h, "SELECT * FROM control.workloads")) == 0


def test_cli_real_http_policy_submit_status_preflight_reserve_spec_cancel(h, tmp_path):
    configure_credit(h)
    with socket.socket() as listener:
        listener.bind(("127.0.0.1", 0))
        port = listener.getsockname()[1]
    config = tmp_path / "config.json"
    config.write_text(
        json.dumps(
            {
                "profile": "local",
                "database_url": h.dsn,
                "cursor_secret": "user-workload-process-test-at-least-32-bytes",
            }
        )
    )
    token = tmp_path / "actor.token"
    token.write_text(h.operator)
    document = tmp_path / "spec.json"
    document.write_text(json.dumps(spec(h)))
    settings = tmp_path / "policy.json"
    settings.write_text(json.dumps(policy(h)))
    url = f"http://127.0.0.1:{port}"
    server = subprocess.Popen(
        [
            sys.executable,
            "-m",
            "gpu_platform.entrypoints.main",
            "api",
            "--config",
            str(config),
            "--port",
            str(port),
        ],
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
    )

    def cli(*args):
        result = subprocess.run(
            [
                sys.executable,
                "-m",
                "gpu_platform_cli.main",
                "--url",
                url,
                "--token-file",
                str(token),
                "user-workload",
                *args,
            ],
            capture_output=True,
            text=True,
            timeout=20,
        )
        assert result.returncode == 0, result.stderr
        return json.loads(result.stdout)

    try:
        with httpx.Client(base_url=url, trust_env=False) as http:
            for _ in range(100):
                try:
                    if http.get("/api/v1/capabilities", headers=h.headers).status_code == 200:
                        break
                except httpx.HTTPError:
                    pass
                time.sleep(0.05)
            else:
                pytest.fail("local API did not start")
        assert (
            cli("publish-policy", str(settings), "--revision", "0", "--key", "cli-policy")[
                "revision"
            ]
            == 1
        )
        token.write_text(h.token)
        row = cli("submit", str(document), "--key", "cli-submit")
        assert cli("submit", str(document), "--key", "cli-submit") == row
        assert cli("status", row["id"])["state"] == "AwaitingAdmission"
        assert cli("spec", row["id"])["spec"]["argv"][-1] == "private-argument"
        assert cli("list", h.project)["items"][0]["id"] == row["id"]
        assert cli("preflight", row["id"])["admission_ready"] is False
        assert cli("policy", h.project, POOL)["revision"] == 1
        held = cli("reserve", row["id"], "--revision", "1", "--key", "cli-reserve")
        assert held["state"] == "Reserved" and not held["execution_enabled"]
        assert cli("reserve", row["id"], "--revision", "1", "--key", "cli-reserve") == held
        assert (
            cli("cancel", row["id"], "--revision", "2", "--reason", "done", "--key", "cli-cancel")[
                "state"
            ]
            == "Cancelled"
        )
    finally:
        server.terminate()
        server.wait(timeout=10)


@pytest.mark.parametrize(
    "raw",
    ['{"secret-marker":1,"secret-marker":2}', '{"unknown":NaN}', '{"unknown":1e10000}', "[]", "{"],
)
def test_ambiguous_json_denied_without_echo(h, raw):
    result = h.client.post(
        PATH,
        content=raw,
        headers={**h.headers, "Content-Type": "application/json", "Idempotency-Key": "bad-json"},
    )
    assert result.status_code == 422
    assert "secret-marker" not in result.text
    assert result.headers["cache-control"] == "no-store"


def test_regrant_does_not_erase_revocation_of_original_intent(h):
    installed(h)
    row = create(h).json()
    sql(
        h,
        "INSERT INTO control.revocations(id,tenant_id,principal_id,project_id,cutoff_revision) VALUES (%s,%s,%s,%s,2)",
        (uuid4(), TENANT, ALICE, h.project),
    )
    sql(
        h,
        "UPDATE control.memberships SET revision=3,active=true WHERE principal_id=%s AND project_id=%s",
        (ALICE, h.project),
    )
    assert preflight(h, row).json()["error"]["code"] == "PermissionRevoked"
    new = create(h, key="after-regrant")
    assert new.status_code == 201
    assert preflight(h, new.json()).status_code == 200
    assert cancel(h, row).status_code == 200


def test_policy_update_serializes_against_concurrent_publish(h):
    installed(h)
    with ThreadPoolExecutor(max_workers=4) as pool:
        results = list(pool.map(lambda i: publish(h, revision=1, key=f"publish-{i}"), range(4)))
    assert sorted(r.status_code for r in results) == [200, 412, 412, 412]
    assert len(sql(h, "SELECT * FROM control.user_workload_policies")) == 2


@pytest.mark.parametrize("kind", ["user-torchrun", "user-lws"])
def test_new_adapter_price_binding_has_separate_namespace(h, kind):
    configure_credit(h, kind)
    response = h.client.get(
        "/api/v1/credit/rates", params={"project_id": h.project, "kind": kind}, headers=h.headers
    )
    assert response.status_code == 200 and response.json()["kind"] == kind
    absent = h.client.get(
        "/api/v1/credit/rates",
        params={"project_id": h.project, "kind": "user-container"},
        headers=h.headers,
    )
    assert absent.status_code == 200 and absent.json()["configured"] is False
