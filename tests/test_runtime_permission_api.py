"""Actual TestClient/auth/UoW on fresh /tmp PostgreSQL, not pilot GPU authority."""

from copy import deepcopy
from dataclasses import replace
from datetime import timedelta
from uuid import uuid4

import pytest
import test_oidc_identity as oidc_fixtures
import test_user_serving_metering as metering
from gpu_platform.adapters.postgres.bootstrap import ALICE
from gpu_platform_agent.authority_relay import AuthorityRemote
from gpu_platform_agent.runtime_permission_reader import RuntimePermissionRemote, reference
from gpu_platform_agent.scoped_runtime_guard import RuntimeTarget
from gpu_platform_evidence import runtime_permissions as contract
from test_administration import OPERATOR, membership, principal
from test_quota_accounting import query
from test_runtime_allocation_head_api import APITransport

metered_user = metering.metered_user
oidc = oidc_fixtures.oidc
signing_keys = oidc_fixtures.signing_keys
PATH = "/internal/v1/runtime-permissions:check"


@pytest.fixture
def target(metered_user):
    f = metered_user
    return RuntimeTarget.from_group(
        f["group"],
        allocation_id=str(uuid4()),
        generation=1,
        rank=0,
        boot_id=str(uuid4()),
        pod_uid=f["pods"][0],
        container_id="1" * 64,
        spec_sha256="a" * 64,
        allocation_sha256="b" * 64,
    )


def request(target, *, phase="NewAdmission", operation="create"):
    return {
        "profile": contract.PROFILE,
        "nonce": str(uuid4()),
        "reference": reference(target, "c" * 64),
        "operation": operation,
        "phase": phase,
    }


def post(h, value, credential=None):
    return h.client.post(
        PATH, json=value, headers={"Authorization": "Bearer " + (credential or h.operator)}
    )


def counts(h):
    tables = [
        "serving_group_events",
        "serving_usage_reports",
        "serving_settlements",
        "ledger",
        "audit",
        "allocation_authority_snapshots",
        "release_authority_facts",
    ]
    result = {}
    for table in tables:
        # Table identifiers are fixed by this test, never user input.
        result[table] = query(h, "SELECT count(*) n FROM control." + table)[0]["n"]
    result["reservation"] = query(h, "SELECT state FROM control.reservations ORDER BY attempt_id")
    result["credit"] = query(h, "SELECT state FROM control.credit_holds ORDER BY attempt_id")
    return result


def test_operator_current_user_policy_read_is_closed_and_has_no_accounting_writes(h, target):
    value = request(target)
    before = counts(h)
    response = post(h, value)
    assert response.status_code == 200, response.text
    assert response.headers["cache-control"] == "no-store"
    assert response.headers["pragma"] == "no-cache"
    contract.response(response.json(), value)
    assert response.json()["permission_current"] is True
    assert all(response.json()[name] is False for name in contract.CEILING)
    assert before == counts(h)


def test_planned_allocation_profile_is_bound_by_API_without_grant_or_accounting(h, target):
    planned = replace(target, allocation_binding_profile="intent-v2")
    value = request(planned)
    before = counts(h)
    response = post(h, value)
    assert response.status_code == 200, response.text
    contract.response(response.json(), value)
    assert all(response.json()[name] is False for name in contract.CEILING)
    assert counts(h) == before
    altered = deepcopy(value)
    del altered["reference"]["allocation_binding_profile"]
    assert post(h, altered).status_code == 409
    value["reference"]["allocation_binding_profile"] = "snapshot-v1"
    assert post(h, value).status_code == 422


@pytest.mark.parametrize("credential", ["user", "member", "unknown", "source"])
def test_operator_only_not_user_member_or_ingest_bearer(h, target, credential):
    token = {
        "user": h.token,
        "member": h.bob,
        "unknown": "unknown-fixture",
        "source": "allocation-ingest-fixture",
    }[credential]
    assert post(h, request(target), token).status_code in {401, 403}


@pytest.mark.parametrize(
    "field",
    [
        "binding_sha256",
        "target_sha256",
        "group_id",
        "attempt_id",
        "rank",
        "cluster_uid",
        "node_uid",
        "start_before",
        "deadline",
        "generation",
    ],
)
def test_changed_reference_does_not_grant_native_or_read_other_group(h, target, field):
    value = request(target)
    ref = value["reference"]
    if field.endswith("sha256"):
        ref[field] = "f" * 64
    elif field in {"rank", "generation"}:
        ref[field] += 1
    elif field in {"start_before", "deadline"}:
        ref[field] = "2030-01-01T00:00:00+00:00"
    else:
        ref[field] = str(uuid4())
    assert post(h, value).status_code in {404, 409, 422}


@pytest.mark.parametrize("loss", ["principal", "membership"])
def test_revoked_then_restored_user_cannot_revive_old_launch_but_operator_owned_check_remains(
    h, target, loss
):
    change = principal if loss == "principal" else membership
    assert change(h).status_code == 200
    assert post(h, request(target)).status_code in {403, 404, 409}
    assert post(h, request(target, phase="Owned", operation="kill")).status_code == 200
    restored = {"disabled": False} if loss == "principal" else {"active": True}
    assert change(h, revision=2, key="restore-policy-user", **restored).status_code == 200
    assert post(h, request(target)).status_code in {403, 409}
    assert post(h, request(target, phase="Owned", operation="state")).status_code == 200


@pytest.mark.parametrize("operation", ["kill", "terminate"])
def test_current_operator_revocation_also_blocks_owned_recovery(h, target, operation):
    assert principal(h, disabled=False, admin=True, key="second-admin").status_code == 200
    assert (
        principal(h, target=OPERATOR, disabled=True, admin=True, token=h.token).status_code == 200
    )
    assert post(h, request(target, phase="Owned", operation=operation)).status_code == 401


def test_terminate_is_owned_only_and_never_changes_central_accounting(h, target):
    before = counts(h)
    assert post(h, request(target, operation="terminate")).status_code == 422
    value = request(target, phase="Owned", operation="terminate")
    response = post(h, value)
    assert response.status_code == 200, response.text
    contract.response(response.json(), value)
    assert before == counts(h)


def test_cancel_fences_new_generation_but_retains_original_owned_policy_read(
    h, target, metered_user
):
    row = metered_user["row"]
    current = h.client.get(f"/api/v1/serving-deployments/{row['id']}", headers=h.headers)
    assert current.status_code == 200
    revision = current.json()["revision"]
    stopped = h.client.post(
        f"/api/v1/serving-deployments/{row['id']}:stop",
        json={"reason": "permission cancellation test"},
        headers={**h.headers, "If-Match": f'"{revision}"', "Idempotency-Key": "permission-stop"},
    )
    assert stopped.status_code == 200, stopped.text
    assert post(h, request(target)).status_code == 409
    before = counts(h)
    assert post(h, request(target, phase="Owned", operation="kill")).status_code == 200
    assert before == counts(h)


def test_remote_nonce_and_current_API_auth_are_rechecked_without_cache(h, target, metered_user):
    transport = APITransport(h.client)
    remote = RuntimePermissionRemote(
        AuthorityRemote("allocation", "http://127.0.0.1", h.operator, opener=transport),
        clock=lambda: metered_user["now"],
    )
    ref = reference(target, "c" * 64)
    first = remote.inspect(ref, "create", "NewAdmission")
    second = remote.inspect(ref, "create", "NewAdmission")
    assert first["request_sha256"] != second["request_sha256"] and len(transport.calls) == 2
    assert membership(h, target=ALICE).status_code == 200
    from gpu_platform_agent.runtime_permission_reader import RuntimePermissionError

    with pytest.raises(RuntimePermissionError, match="^RuntimePermissionUnavailable$"):
        remote.inspect(ref, "create", "NewAdmission")


@pytest.mark.parametrize("loss", ["revoked", "researcher"])
def test_current_operator_project_scope_required_even_for_owned(h, target, loss):
    assert (
        membership(h, target=OPERATOR, active=loss != "revoked", role="researcher").status_code
        == 200
    )
    assert post(h, request(target, phase="Owned", operation="kill")).status_code in {403, 404}


def test_other_project_admin_cannot_read_group_or_get_native_authority(h, target):
    from gpu_platform.adapters.postgres.bootstrap import BOB

    assert principal(h, target=BOB, disabled=False, admin=True).status_code == 200
    assert post(h, request(target), h.bob).status_code == 404
    assert post(h, request(target, phase="Owned", operation="state"), h.bob).status_code == 404


def test_provider_independent_OIDC_operator_and_database_revocation(h, target, oidc, signing_keys):
    client, _ = oidc
    value = request(target)
    response = client.post(PATH, json=value, headers=oidc_fixtures.auth(signing_keys, "admin"))
    assert response.status_code == 200, response.text
    contract.response(response.json(), value)
    assert client.post(PATH, json=value, headers=h.headers).status_code == 401
    assert (
        client.post(
            PATH,
            json=value,
            headers=oidc_fixtures.auth(signing_keys, roles=["admin"], policy_admin=True),
        ).status_code
        == 403
    )
    assert membership(h).status_code == 200
    assert client.post(
        PATH, json=value, headers=oidc_fixtures.auth(signing_keys, "admin")
    ).status_code in {403, 404, 409}
    assert (
        client.post(
            PATH,
            json=request(target, phase="Owned", operation="kill"),
            headers=oidc_fixtures.auth(signing_keys, "admin"),
        ).status_code
        == 200
    )


@pytest.mark.parametrize("limit", ["start_before", "deadline"])
def test_launch_at_original_time_limit_is_denied_without_releasing_unknown(
    h, target, metered_user, limit
):
    metered_user["now"] = (
        target.start_before if limit == "start_before" else target.binding.deadline
    )
    before = counts(h)
    assert post(h, request(target)).status_code == 409
    assert post(h, request(target, phase="Owned", operation="kill")).status_code == 200
    assert before == counts(h)


@pytest.mark.parametrize("clock_loss", ["regressed", "slow", "naive"])
def test_remote_clock_bounds_never_grant_from_a_valid_but_delayed_snapshot(
    h, target, metered_user, clock_loss
):
    from gpu_platform_agent.runtime_permission_reader import RuntimePermissionError

    now = metered_user["now"]
    after = now - timedelta(seconds=1) if clock_loss == "regressed" else now + timedelta(seconds=11)
    moments = iter([now, after] if clock_loss != "naive" else [now.replace(tzinfo=None)] * 2)
    remote = RuntimePermissionRemote(
        AuthorityRemote(
            "allocation", "http://127.0.0.1", h.operator, opener=APITransport(h.client)
        ),
        clock=lambda: next(moments),
    )
    with pytest.raises(RuntimePermissionError):
        remote.inspect(reference(target, "c" * 64), "create", "NewAdmission")


@pytest.mark.parametrize(
    "invalid", ["extra", "boolean-generation", "unknown-op", "bad-phase", "uuid", "false-positive"]
)
def test_strict_contract_rejects_flags_and_mutable_request_aliases(h, target, invalid):
    value = deepcopy(request(target))
    if invalid == "extra":
        value["permission_current"] = True
    elif invalid == "boolean-generation":
        value["reference"]["generation"] = True
    elif invalid == "unknown-op":
        value["operation"] = "exec"
    elif invalid == "bad-phase":
        value["phase"] = "KnownSuccess"
    elif invalid == "uuid":
        value["nonce"] = "not-a-uuid"
    else:
        value["reference"]["allocation_current"] = True
    assert post(h, value).status_code == 422
