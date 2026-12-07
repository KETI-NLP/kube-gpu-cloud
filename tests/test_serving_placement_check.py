"""No-reserve operator dependency observations; fresh PG, synthetic cluster only."""

from concurrent.futures import ThreadPoolExecutor
from datetime import timedelta

import pytest
from fastapi.testclient import TestClient
from gpu_platform.adapters.postgres.credit_management import CreditManagement
from gpu_platform.adapters.postgres.serving_incidents import ServingIncidents
from gpu_platform.adapters.user_serving_catalog import UserServingCatalog
from gpu_platform.application.serving_placements import ServingPlacementService
from gpu_platform.domain.models import Problem
from gpu_platform.transport.api import create_app
from test_quota_accounting import query
from test_serving_deployments import stop
from test_serving_placement_registry import publish, revoke
from test_serving_placement_registry import registry_case as registry_case
from test_user_serving import create, reserve
from test_user_serving_prepare import placement_case as placement_case
from test_user_submissions import policy
from test_user_submissions import publish as publish_policy


@pytest.fixture
def unreserved(h, registry_case):
    c = registry_case
    # The reused placement fixture has an unissued reservation for a DIFFERENT
    # draft. Cancel it through the normal API, not a timeout/SQL quota bypass.
    assert stop(h, c.row, revision=2).status_code == 200
    c.row = create(h, key="unreserved-check").json()
    assert c.row["state"] == "Draft" and c.row["revision"] == 1
    c.profile["deployment_id"] = c.row["id"]
    c.catalog._placements.clear()  # The official check never uses file fallback.
    publish(h, c)
    return c


def check(h, c, *, revision=1, generation=1, credential=None):
    return c.manager.check(
        credential or h.operator, c.row["id"], c.profile["profile_id"], revision, generation
    )


def durable(h):
    tables = (
        "serving_deployments",
        "workloads",
        "reservations",
        "credit_holds",
        "serving_groups",
        "user_serving_placements",
        "audit",
        "idempotency",
    )
    return {name: query(h, "SELECT * FROM control." + name + " ORDER BY 1") for name in tables}


def test_draft_check_repeats_after_restart_without_reserving_or_caching(h, unreserved):
    c = unreserved
    before = durable(h)
    one = check(h, c)
    assert one == {
        "deployment_id": c.row["id"],
        "deployment_revision": 1,
        "expected_reserved_revision": 2,
        "profile_id": c.profile["profile_id"],
        "placement_generation": 1,
        "placement_dependencies_observed": True,
        "reservation_created": False,
        "execution_enabled": False,
        "admission_authorized": False,
    }
    calls = len(c.api.calls)
    c.manager = ServingPlacementService(
        h.db.uow, UserServingCatalog(c.catalog.transports, uow=h.db.uow)
    )
    assert check(h, c) == one and len(c.api.calls) > calls
    assert all(call[0] == "GET" for call in c.api.calls)
    assert durable(h) == before


def test_reserved_check_preserves_existing_deadline_and_hold(h, registry_case):
    c = registry_case
    publish(h, c)
    before = durable(h)
    result = check(h, c, revision=2)
    assert result["expected_reserved_revision"] == result["deployment_revision"] == 2
    assert durable(h) == before


@pytest.mark.parametrize("already_blocked", [True, False])
def test_placement_check_rejects_quarantined_nodes_without_reservation(
    h, unreserved, monkeypatch, already_blocked
):
    c = unreserved
    before = durable(h)
    snapshots = []

    def check_quarantine(_, runtime):
        assert runtime["cluster_uid"] == c.profile["runtime"]["cluster_uid"]
        assert {node["uid"] for node in runtime["nodes"]} == {
            node["uid"] for node in c.profile["runtime"]["nodes"]
        }
        snapshots.append(len(c.api.calls))
        if already_blocked or len(snapshots) == 2:
            raise Problem("ServingIncidentQuarantined", 409, "fixture")

    monkeypatch.setattr(ServingIncidents, "require_launch_allowed", check_quarantine)
    with pytest.raises(Problem, match="ServingIncidentQuarantined"):
        check(h, c)
    assert snapshots == ([0] if already_blocked else [0, len(c.api.calls)])
    if already_blocked:
        assert not c.api.calls
    else:
        assert c.api.calls and all(call[0] == "GET" for call in c.api.calls)
    assert durable(h) == before


@pytest.mark.parametrize("fault", ["user", "revision", "generation", "missing", "revoked"])
def test_invalid_current_input_rejects_before_any_cluster_io(h, unreserved, fault):
    c = unreserved
    args = {}
    if fault == "user":
        args["credential"] = h.token
    elif fault == "revision":
        args["revision"] = 2
    elif fault == "generation":
        args["generation"] = 2
    elif fault == "missing":
        from uuid import uuid4

        c.profile["profile_id"] = str(uuid4())
    else:
        revoke(h, c)
        args["generation"] = 2
    before = durable(h)
    with pytest.raises(Problem):
        check(h, c, **args)
    assert not c.api.calls and durable(h) == before


@pytest.mark.parametrize("fault", ["namespace", "node", "queue", "transport"])
def test_missing_or_changed_cluster_dependency_leaves_draft_unreserved(h, unreserved, fault):
    c = unreserved
    if fault == "transport":
        c.catalog.transports.clear()
    else:
        kind = {"namespace": "Namespace", "node": "Node", "queue": "Queue"}[fault]
        obj = next(row for row in c.api.objects.values() if row.get("kind") == kind)
        obj["metadata"]["uid"] = "aaaaaaaa-aaaa-4aaa-8aaa-aaaaaaaaaaaa"
    before = durable(h)
    with pytest.raises(Problem):
        check(h, c)
    assert durable(h) == before


@pytest.mark.parametrize(
    "fault", ["replace", "revoke", "approver", "owner", "catalog", "reserve", "policy", "expiry"]
)
def test_mutation_during_get_is_not_cached_as_admission(h, unreserved, monkeypatch, fault):
    c = unreserved
    original = c.catalog.registered_placement
    final = []

    def during(*args):
        result = original(*args)
        if fault == "replace":
            publish(h, c, 1, "replace-check")
        elif fault == "revoke":
            revoke(h, c)
        elif fault == "approver":
            query(h, "UPDATE control.principals SET policy_admin=false WHERE policy_admin")
        elif fault == "owner":
            query(
                h,
                "UPDATE control.memberships SET active=false WHERE principal_id=%s",
                (c.row["owner_id"],),
            )
        elif fault == "catalog":
            c.api.ca_sha256 = "d" * 64
        elif fault == "reserve":
            assert reserve(h, c.row, key="check-race-reserve").status_code == 200
        elif fault == "policy":
            body = policy(h, revision=2)
            body["enabled"] = False
            assert publish_policy(h, body, revision=1, key="check-race-policy").status_code == 200
        else:
            now = CreditManagement.now
            monkeypatch.setattr(
                CreditManagement, "now", lambda self: now(self) + timedelta(seconds=61)
            )
        final.append(durable(h))
        return result

    monkeypatch.setattr(c.catalog, "registered_placement", during)
    with pytest.raises(Problem):
        check(h, c)
    assert final and durable(h) == final[0]
    assert not query(h, "SELECT * FROM control.serving_groups")
    assert all(call[0] == "GET" for call in c.api.calls)


def test_successful_check_never_bypasses_later_prepare_reads(h, unreserved):
    c = unreserved
    assert check(h, c)["placement_dependencies_observed"]
    node = next(row for row in c.api.objects.values() if row.get("kind") == "Node")
    node["metadata"]["uid"] = "aaaaaaaa-aaaa-4aaa-8aaa-aaaaaaaaaaaa"
    assert reserve(h, c.row, key="reserve-after-check").status_code == 200
    before = durable(h)
    with pytest.raises(Problem):
        c.prepare.prepare(
            h.operator, c.row["id"], 2, c.profile["profile_id"], "prepare-after-check"
        )
    assert durable(h) == before


def test_sixteen_checks_do_not_mint_state_or_shared_success_cache(h, unreserved):
    c = unreserved
    before = durable(h)
    with ThreadPoolExecutor(max_workers=16) as pool:
        results = list(pool.map(lambda _: h.db.run(lambda: check(h, c)), range(16)))
    assert all(result == results[0] for result in results)
    assert durable(h) == before


def test_api_closed_auth_and_bounded_generation_no_idempotency_key(h, unreserved):
    c = unreserved
    app = create_app(
        h.service,
        h.db.run,
        "placement-check-test-secret-over-32-bytes",
        user_serving_catalog=c.catalog,
    )
    path = (
        f"/api/v1/user-serving-deployments/{c.row['id']}/placements/{c.profile['profile_id']}/check"
    )
    before = durable(h)
    headers = {"Authorization": "Bearer " + h.operator, "If-Match": '"1"'}
    with TestClient(app) as client:
        assert client.get(path, params={"generation": 1}, headers=headers).json() == check(h, c)
        assert (
            client.get(
                path, params={"generation": 1}, headers={**h.headers, "If-Match": '"1"'}
            ).status_code
            == 403
        )
        for generation in (0, 2**63, "invalid"):
            assert (
                client.get(path, params={"generation": generation}, headers=headers).status_code
                == 422
            )
        assert (
            client.get(
                path, params={"generation": 1}, headers={"Authorization": "Bearer " + h.operator}
            ).status_code
            == 428
        )
        assert (
            client.get(
                path, params={"generation": 1}, headers={**headers, "If-Match": '"2"'}
            ).status_code
            == 412
        )
    assert durable(h) == before
