"""Real fresh PostgreSQL/API/worker; synthetic Kubernetes, never GPU authority."""

import copy
import errno
import hashlib
import json
from datetime import UTC, datetime, timedelta
from uuid import uuid4

import httpx
import pytest
from fastapi.testclient import TestClient
from gpu_platform.adapters.lws_runtime import DIGEST
from gpu_platform.adapters.postgres.bootstrap import ALICE
from gpu_platform.adapters.user_serving_catalog import RegisteredUserLwsRuntime, UserServingCatalog
from gpu_platform.application.serving_placements import ServingPlacementService
from gpu_platform.application.user_serving_routes import RegisteredUserServingWorker
from gpu_platform.transport.api import create_app
from gpu_platform_client.client import ApiError, Client
from gpu_platform_contracts.planning import canonical
from test_quota_accounting import query
from test_serving_groups import bound, group_row
from test_serving_placement_registry import transport_identity
from test_user_lws_runtime import configured
from test_user_serving import create, draft
from test_user_submissions import configure_credit, installed, policy
from test_workload_compiler import fixture, policy_digest

from scripts.admit_user_serving import (
    LATE,
    admit,
    bind_route,
    check_policy_slots,
    main,
    pins,
    prepare_network,
    private_bytes,
)


@pytest.fixture
def admission_case(h):
    installed(h)
    configure_credit(h, kind="user-lws")
    row = create(h).json()
    b = bound(h)
    b["ranks"][1]["architecture"] = "amd64"
    now = datetime.now(UTC)
    _, _, runtime = fixture(training=True, now=now)
    runtime.update(
        revision_sha256=row["plan"]["revision_sha256"],
        policy_sha256=policy_digest(policy(h)["policy"]),
        cluster_uid=b["cluster_uid"],
        namespace={"name": b["namespace"], "uid": b["namespace_uid"]},
        scope_id=b["scope_id"],
        queue={"name": b["queue"], "uid": b["queue_uid"]},
        nodes=[
            {
                "rank": i,
                "name": r["node_name"],
                "uid": r["node_uid"],
                "architecture": r["architecture"],
            }
            for i, r in enumerate(b["ranks"])
        ],
        storage=[],
        secrets=[],
    )
    provisional = {
        "id": uuid4(),
        "attempt_id": runtime["attempt_id"],
        "tenant_id": b["tenant_id"],
        "project_id": b["project_id"],
        "binding": {**b, "user_runtime": runtime},
        "deadline": now + timedelta(seconds=90),
        "compiled_manifest": {"metadata": {"annotations": {DIGEST: "a" * 64}}},
    }
    api, route = configured(provisional, draft(h)["spec"], now)
    api.objects["/api/v1/namespaces/" + b["namespace"]]["status"] = {"phase": "Active"}
    policy_list = api.objects[
        "/apis/networking.k8s.io/v1/namespaces/" + b["namespace"] + "/networkpolicies"
    ]
    policy_list["items"][0]["metadata"]["resourceVersion"] = "1"
    profile = {
        "contract": "user-serving-placement-v1",
        "profile_id": str(uuid4()),
        **{k: b[k] for k in ("tenant_id", "project_id", "pool_id")},
        "deployment_id": row["id"],
        "revision": 2,
        "runtime": runtime,
    }
    catalog = UserServingCatalog({b["cluster_uid"]: api}, placements=[profile], uow=h.db.uow)
    transport_identity(api)  # Synthetic transport descriptor, never real authority.
    ServingPlacementService(h.db.uow, catalog).publish(
        h.operator,
        row["id"],
        profile["profile_id"],
        {"profile": profile, "reason": "fixture registered first-admission placement"},
        0,
        "admission-fixture-placement",
    )
    engine = RegisteredUserLwsRuntime(h.db.uow, catalog)
    worker = RegisteredUserServingWorker(h.db.uow, engine, authority=engine)
    app = create_app(
        h.service, h.db.run, "admission-test-secret-more-than-32", user_serving_catalog=catalog
    )
    return row, profile, api, route, worker, app, catalog


class Journey:
    def __init__(self, h, case, tmp_path, *, lose=None, before=None):
        self.h, self.case = h, case
        self.output = tmp_path / "transcript"
        self.calls = []
        self.lose, self.before = lose, before
        self.network_calls = []
        self.network_fault = None
        self.maintenance_at = None
        self.maintenance_checks = 0
        self.web = TestClient(case[5])
        self.owner = Client(
            "https://fixture.invalid",
            h.token,
            transport=httpx.MockTransport(self.request),
            strict_response_limit=1_048_576,
        )
        self.operator = Client(
            "https://fixture.invalid",
            h.operator,
            transport=httpx.MockTransport(self.request),
            strict_response_limit=1_048_576,
        )
        self.network = Client(
            "https://kubernetes.fixture.invalid",
            "test-network-operator",
            transport=httpx.MockTransport(self.network_request),
            strict_response_limit=1_048_576,
        )

    def network_request(self, request):
        self.network_calls.append((request.method, request.url.path))
        api = self.case[2]
        path = request.url.path
        if path in {
            "/apis/admissionregistration.k8s.io/v1/validatingadmissionpolicies",
            "/apis/admissionregistration.k8s.io/v1/validatingadmissionpolicybindings",
        }:
            assert request.method == "GET"
            kind = (
                "ValidatingAdmissionPolicy"
                if path.endswith("validatingadmissionpolicies")
                else "ValidatingAdmissionPolicyBinding"
            )
            items = []
            if kind == "ValidatingAdmissionPolicy":
                self.maintenance_checks += 1
                if self.maintenance_at == -1:
                    return httpx.Response(403, json={"error": {"code": "Forbidden"}})
                if self.maintenance_at == self.maintenance_checks:
                    items = [
                        dict(
                            apiVersion="admissionregistration.k8s.io/v1",
                            kind=kind,
                            metadata=dict(
                                name="gpu-platform-maintenance-TEST",
                                uid=str(uuid4()),
                                resourceVersion="1",
                            ),
                        )
                    ]
            return httpx.Response(
                200,
                json=dict(
                    apiVersion="admissionregistration.k8s.io/v1",
                    kind=kind + "List",
                    metadata={},
                    items=items,
                ),
            )
        if request.method == "GET" and "/networkpolicies/" not in path:
            code, value = api.request("GET", path)
            if (
                self.network_fault == "namespace"
                and value.get("metadata", {}).get("name") == "gp-serving-fixture"
            ):
                value["metadata"]["uid"] = str(uuid4())
            return httpx.Response(code, json=value)
        value = api.objects[path.rsplit("/", 1)[0]]["items"][0]
        if request.method == "GET":
            reply = copy.deepcopy(value)
            if self.network_fault == "uid":
                reply["metadata"]["uid"] = str(uuid4())
            return httpx.Response(200, json=reply)
        assert request.method == "PATCH"
        patch = json.loads(request.content)
        assert request.headers["Content-Type"] == "application/json-patch+json"
        if self.network_fault == "race":
            value["metadata"]["resourceVersion"] = "2"
        if (
            patch[0]["value"] != value["metadata"]["uid"]
            or patch[1]["value"] != value["metadata"]["resourceVersion"]
        ):
            return httpx.Response(409, json={"error": {"code": "Conflict"}})
        value["spec"] = patch[2]["value"]
        value["metadata"]["resourceVersion"] = "3"
        if self.network_fault == "lost":
            raise httpx.ReadError("synthetic PATCH response loss", request=request)
        return httpx.Response(200, json=value)

    def request(self, request):
        self.calls.append((request.method, request.url.path))
        if self.before:
            self.before(request)
        reply = self.web.request(
            request.method,
            request.url.path
            + ("?" + request.url.query.decode("ascii") if request.url.query else ""),
            headers=dict(request.headers),
            content=request.content,
        )
        if request.method == "POST" and self.lose and request.url.path.endswith(self.lose):
            raise httpx.ReadError("synthetic lost response after server commit", request=request)
        return httpx.Response(reply.status_code, content=reply.content, headers=dict(reply.headers))

    def run(self, **changes):
        row, profile, _, route, _, _, _ = self.case
        args = dict(
            deployment_id=row["id"],
            profile_id=profile["profile_id"],
            revision=row["revision"],
            keys={k: "first-" + k for k in ("reserve", "prepare", "route", "start")},
            draft=draft(self.h),
            policy=policy(self.h)["policy"],
            route_pins={k: v for k, v in route.items() if k not in LATE},
            output=self.output,
            network=self.network,
            policy_hashes={
                "network_policy": hashlib.sha256(
                    canonical(
                        self.case[2].objects[
                            "/apis/networking.k8s.io/v1/namespaces/gp-serving-fixture/networkpolicies"
                        ]["items"][0]["spec"]
                    )
                ).hexdigest()
            },
        )
        args.update(changes)
        return admit(self.owner, self.operator, **args)

    def close(self):
        self.owner.close()
        self.operator.close()
        self.network.close()
        self.web.close()


@pytest.fixture
def journey(h, admission_case, tmp_path):
    value = Journey(h, admission_case, tmp_path)
    try:
        yield value
    finally:
        value.close()


def posts(journey):
    # Existing :preflight is a non-mutating preview, not one of the four
    # reserve/prepare/route/start effects. Keep actual HTTP requests distinct.
    return [
        path
        for method, path in journey.calls
        if method == "POST" and not path.endswith(":preflight")
    ]


def test_actual_response_binding_and_worker_at_most_once(h, journey):
    result = journey.run()
    group = group_row(h, journey.case[0])
    route = json.loads((journey.output / "bound-route.json").read_bytes())
    assert result["group_id"] == str(group["id"])
    assert result["start_requested"] and not result["dispatch_confirmed"]
    assert route["manifest_sha256"] == group["compiled_manifest"]["metadata"]["annotations"][DIGEST]
    assert route["attempt_id"] == str(group["attempt_id"])
    assert 0 < (group["start_before"] - datetime.now(UTC)).total_seconds() <= 30
    assert group["state"] == "Pending" and group["lws_uid"] is None
    worker = journey.case[4]
    assert worker.once() and not worker.once()
    assert group_row(h, journey.case[0])["state"] == "Submitted"
    assert len([c for c in journey.case[2].calls if c[0] == "POST"]) == 1
    assert len(posts(journey)) == 4
    assert len([p for m, p in journey.calls if m == "POST" and p.endswith(":preflight")]) == 1
    assert all(p.stat().st_mode & 0o777 == 0o600 for p in journey.output.iterdir())
    assert journey.output.stat().st_mode & 0o777 == 0o700
    assert h.token.encode() not in b"".join(p.read_bytes() for p in journey.output.iterdir())
    assert h.operator.encode() not in b"".join(p.read_bytes() for p in journey.output.iterdir())
    assert not query(h, "SELECT * FROM control.usage_intervals")


@pytest.mark.parametrize(
    "checkpoint,post_count,patch_count,state",
    [
        (1, 0, 0, "Draft"),
        (2, 1, 0, "Reserved"),
        (3, 2, 0, "ExecutionPending"),
        (4, 2, 1, "ExecutionPending"),
        (5, 3, 1, "ExecutionPending"),
    ],
)
def test_maintenance_between_steps_stops_next_effect_without_releasing_unknown_prefix(
    h, journey, checkpoint, post_count, patch_count, state
):
    journey.maintenance_at = checkpoint
    with pytest.raises(ValueError, match="PilotMaintenanceRejected"):
        journey.run()
    assert len(posts(journey)) == post_count
    assert sum(m == "PATCH" for m, _ in journey.network_calls) == patch_count
    assert journey.owner.serving_deployment(journey.case[0]["id"])["state"] == state
    assert not journey.case[4].once()
    assert not query(h, "SELECT * FROM control.usage_intervals")
    assert not query(h, "SELECT * FROM control.ledger")
    holds = query(h, "SELECT state FROM control.credit_holds")
    expected = [] if checkpoint == 1 else ["Held"] if checkpoint == 2 else ["Held", "Released"]
    assert sorted(row["state"] for row in holds) == expected
    assert not json.loads((journey.output / "stopped.json").read_bytes())["automatic_release"]
    before = list(journey.calls), list(journey.network_calls)
    with pytest.raises(FileExistsError):
        journey.run()
    assert (journey.calls, journey.network_calls) == before


def test_maintenance_inventory_permission_denial_cannot_mean_open_or_reserve(h, journey):
    journey.maintenance_at = -1
    with pytest.raises(ApiError) as error:
        journey.run()
    assert error.value.status == 403
    assert not posts(journey) and not query(h, "SELECT * FROM control.credit_holds")
    assert journey.owner.serving_deployment(journey.case[0]["id"])["state"] == "Draft"
    stopped = json.loads((journey.output / "stopped.json").read_bytes())
    assert stopped["stage"] == "maintenance-before-reserve" and stopped["http_status"] == 403
    assert not stopped["automatic_retry"] and not stopped["automatic_release"]


@pytest.mark.parametrize(
    "stop_at,post_count,patch_count,state,stage",
    [
        (1, 0, 0, "Draft", "originals-before-reserve"),
        (2, 1, 0, "Reserved", "originals-before-prepare"),
        (3, 2, 0, "ExecutionPending", "network"),
        (4, 2, 1, "ExecutionPending", "originals-before-route"),
        (5, 3, 1, "ExecutionPending", "originals-before-start"),
    ],
)
def test_original_loss_between_admission_reads_stops_next_effect_preserving_prefix(
    h, journey, stop_at, post_count, patch_count, state, stage
):
    checked = []

    def current_originals():
        checked.append((len(posts(journey)), sum(m == "PATCH" for m, _ in journey.network_calls)))
        if len(checked) == stop_at:
            raise OSError("TEST-private-original-owner-loss-do-not-copy")

    with pytest.raises(OSError):
        journey.run(before_effect=current_originals)
    assert len(checked) == stop_at and len(posts(journey)) == post_count
    assert sum(m == "PATCH" for m, _ in journey.network_calls) == patch_count
    assert journey.owner.serving_deployment(journey.case[0]["id"])["state"] == state
    stopped = json.loads((journey.output / "stopped.json").read_bytes())
    assert stopped["stage"] == stage and not stopped["automatic_release"]
    assert not journey.case[4].once()  # no start request, even after worker restart
    assert not query(h, "SELECT * FROM control.ledger")
    assert not query(h, "SELECT * FROM control.usage_intervals")
    holds = query(h, "SELECT state FROM control.credit_holds")
    # prepare atomically transfers the reservation-only hold to the real LWS
    # workload. Keep its immutable Released history and the new Held record;
    # failure of this driver must neither refund nor rewrite that prefix.
    expected = [] if stop_at == 1 else ["Held"] if stop_at == 2 else ["Held", "Released"]
    assert sorted(row["state"] for row in holds) == expected
    raw = b"\n".join(p.read_bytes() for p in journey.output.iterdir())
    assert b"TEST-private-original-owner-loss" not in raw
    # Failure does not become an automatic restart/re-reserve/rollback grant.
    with pytest.raises(FileExistsError):
        journey.run(before_effect=current_originals)
    assert len(checked) == stop_at and len(posts(journey)) == post_count


def test_original_current_guard_precedes_every_central_and_network_effect(h, journey):
    observed = []
    result = journey.run(
        before_effect=lambda: observed.append(
            (len(posts(journey)), sum(m == "PATCH" for m, _ in journey.network_calls))
        )
    )
    assert observed == [(0, 0), (1, 0), (2, 0), (2, 1), (3, 1)]
    assert result["start_requested"] and not result["dispatch_confirmed"]
    assert not query(h, "SELECT * FROM control.usage_intervals")


def test_installer_lost_before_reservation_preserves_draft(journey):
    def unavailable():
        raise ValueError("StandbyLost")

    with pytest.raises(ValueError, match="StandbyLost"):
        journey.run(before_reserve=unavailable)
    assert not (journey.output / "reserve-intent.json").exists()
    assert (
        json.loads((journey.output / "stopped.json").read_bytes())["stage"]
        == "installer-before-reserve"
    )


def test_non_callable_original_guard_rejected_before_http_or_output(journey):
    with pytest.raises(ValueError):
        journey.run(before_effect={"cached_ready": True})
    assert not journey.calls and not journey.network_calls and not journey.output.exists()


def test_non_callable_prepared_group_receiver_rejected_before_http_or_output(journey):
    with pytest.raises(ValueError):
        journey.run(on_group_prepared={"cached_group_id": str(uuid4())})
    assert not journey.calls and not journey.network_calls and not journey.output.exists()


@pytest.mark.parametrize("returned", [False, True, {"admitted": True}])
def test_prepared_group_receiver_must_only_retain_receipt_not_grant_execution(journey, returned):
    receipts = []

    def receive(target):
        receipts.append(target)
        return returned

    with pytest.raises(ValueError):
        journey.run(on_group_prepared=receive)
    assert len(receipts) == 1
    assert set(receipts[0]) == {"deployment_id", "group_id"}
    assert receipts[0]["deployment_id"] == journey.case[0]["id"]
    assert not any(method == "PATCH" for method, _ in journey.network_calls)
    assert not any(method == "POST" and path.endswith(":start") for method, path in journey.calls)
    assert not journey.case[4].once()


@pytest.mark.parametrize("cached", [False, True, {"ready": True}])
def test_original_guard_cannot_return_cached_readiness_as_a_grant(h, journey, cached):
    with pytest.raises(ValueError):
        journey.run(before_effect=lambda: cached)
    assert not posts(journey) and not any(m == "PATCH" for m, _ in journey.network_calls)
    assert not query(h, "SELECT * FROM control.credit_holds")


@pytest.mark.parametrize(
    "fault",
    ["identity", "revision", "bool-revision", "owner", "quota", "credit", "binding", "launch"],
)
def test_budget_preview_mismatch_or_authority_promotion_stops_before_network(h, journey, fault):
    from test_user_serving_unknown_recovery_audit import protected

    before = protected(h)
    original = journey.owner.preflight_serving

    def changed(identity):
        value = original(identity)
        if fault == "identity":
            value["deployment_id"] = str(uuid4())
        elif fault == "revision":
            value["revision"] += 1
        elif fault == "bool-revision":
            value["revision"] = True
        elif fault == "owner":
            value["owner_id"] = str(uuid4())
        elif fault in {"quota", "credit"}:
            value[fault]["fits"] = False
        elif fault == "binding":
            value["credit"]["binding"] = True
        else:
            value["admission_ready"] = value["execution_enabled"] = True
        return value

    journey.owner.preflight_serving = changed
    with pytest.raises(ValueError):
        journey.run()
    assert protected(h) == before
    assert not posts(journey) and not journey.network_calls
    assert json.loads((journey.output / "stopped.json").read_bytes())["stage"] == "budget-preflight"


def test_known_Unknown_budget_preview_never_reserves_or_prepares_again(h, journey, tmp_path):
    from test_user_serving_unknown_recovery_audit import protected

    journey.run()
    journey.case[2].lose_create = True
    assert journey.case[4].once()
    fresh = create(h, key="same-tenant-new-draft-NOT-budget-bypass").json()
    before = protected(h)
    journey.calls.clear()
    journey.network_calls.clear()
    output = tmp_path / "known-denied"
    with pytest.raises(ValueError):
        journey.run(deployment_id=fresh["id"], revision=fresh["revision"], output=output)
    assert protected(h) == before
    assert not posts(journey) and not journey.network_calls
    preview = json.loads((output / "budget-preflight.json").read_bytes())
    assert (
        not preview["credit"]["fits"] and preview["credit"]["reason"] == "CreditExposureUncertain"
    )
    with pytest.raises(FileExistsError):
        journey.run(deployment_id=fresh["id"], revision=fresh["revision"], output=output)
    assert protected(h) == before and not posts(journey)


def test_positive_budget_preview_cannot_bypass_concurrent_Unknown(h, journey, tmp_path):
    journey.run()
    fresh = create(h, key="same-tenant-race-draft").json()
    profile = copy.deepcopy(journey.case[1])
    profile.update(deployment_id=fresh["id"], profile_id=str(uuid4()))
    ServingPlacementService(h.db.uow, journey.case[6]).publish(
        h.operator,
        fresh["id"],
        profile["profile_id"],
        {"profile": profile, "reason": "TEST same-tenant race placement"},
        0,
        "race-placement",
    )
    query(h, "UPDATE control.quota_buckets SET gpu_cap=100,cpu_cap=100000,memory_cap=1000000000000")
    journey.calls.clear()
    changed = False

    def race(request):
        nonlocal changed
        if request.method == "POST" and request.url.path.endswith(":reserve"):
            assert not changed
            changed = True
            journey.case[2].lose_create = True
            assert journey.case[4].once()  # TEST old Create becomes Unknown AFTER preview.

    journey.before = race
    output = tmp_path / "racing-denied"
    with pytest.raises(ApiError, match="CreditExposureUncertain"):
        journey.run(
            deployment_id=fresh["id"],
            profile_id=profile["profile_id"],
            revision=fresh["revision"],
            output=output,
        )
    assert changed and len(posts(journey)) == 1
    preview = json.loads((output / "budget-preflight.json").read_bytes())
    assert preview["known_policy_checks_pass"] and not preview["admission_ready"]
    assert not query(
        h, "SELECT * FROM control.serving_groups WHERE deployment_id=%s", (fresh["id"],)
    )
    assert query(h, "SELECT state FROM control.credit_holds WHERE state='Unknown'")
    assert not query(h, "SELECT * FROM control.usage_intervals")


def test_budget_preview_response_loss_and_restart_have_no_mutation(h, journey):
    from test_user_serving_unknown_recovery_audit import protected

    before = protected(h)
    journey.lose = ":preflight"
    with pytest.raises(httpx.ReadError):
        journey.run()
    assert protected(h) == before and not posts(journey) and not journey.network_calls
    with pytest.raises(FileExistsError):
        journey.run()
    assert protected(h) == before


@pytest.mark.parametrize("status", [403, 404])
def test_catalog_own_dependency_unavailable_stops_before_reservation(h, journey, status):
    from test_user_serving_unknown_recovery_audit import protected

    before = protected(h)
    original = journey.case[2].request

    def missing(method, path, body=None):
        if method == "GET" and path == "/api/v1/namespaces/kube-system":
            return status, {}
        return original(method, path, body)

    journey.case[2].request = missing
    with pytest.raises(ApiError, match="ServingScopeUnavailable"):
        journey.run()
    assert protected(h) == before and not posts(journey) and not journey.network_calls
    stopped = json.loads((journey.output / "stopped.json").read_bytes())
    assert stopped == {
        "stage": "placement-preflight",
        "automatic_retry": False,
        "automatic_release": False,
        "http_status": 503,
        "problem_code": "ServingScopeUnavailable",
    }
    calls = list(journey.calls)
    with pytest.raises(FileExistsError):
        journey.run()
    assert journey.calls == calls and protected(h) == before


@pytest.mark.parametrize("fault", ("extra", "uid", "spec"))
def test_policy_slot_drift_is_rejected_before_reserve_and_is_not_restarted(h, journey, fault):
    from test_user_serving_unknown_recovery_audit import protected

    before = protected(h)
    path = "/apis/networking.k8s.io/v1/namespaces/gp-serving-fixture/networkpolicies"
    original = journey.network_request

    def changed(request):
        response = original(request)
        if request.method == "GET" and request.url.path == path:
            value = response.json()
            if fault == "extra":
                extra = copy.deepcopy(value["items"][0])
                extra["metadata"].update(name="unreviewed-extra", uid=str(uuid4()))
                value["items"].append(extra)
            elif fault == "uid":
                value["items"][0]["metadata"]["uid"] = str(uuid4())
            else:
                value["items"][0]["spec"] = {"podSelector": {}, "policyTypes": ["Ingress"]}
            return httpx.Response(200, json=value)
        return response

    journey.network.close()
    journey.network = Client(
        "https://kubernetes.fixture.invalid",
        "test-network-operator",
        transport=httpx.MockTransport(changed),
        strict_response_limit=1_048_576,
    )
    with pytest.raises(ValueError, match="UserServingAdmissionRejected"):
        journey.run()
    assert protected(h) == before and not posts(journey)
    assert all(method == "GET" for method, _ in journey.network_calls)
    stopped = json.loads((journey.output / "stopped.json").read_bytes())
    assert stopped["stage"] == "policy-slot-preflight"
    assert not stopped["automatic_retry"] and not stopped["automatic_release"]
    calls = list(journey.calls)
    with pytest.raises(FileExistsError):
        journey.run()
    assert journey.calls == calls and protected(h) == before


@pytest.mark.parametrize(
    "fault",
    (
        None,
        "gateway-extra",
        "user-extra",
        "missing",
        "uid",
        "spec",
        "page",
        "namespace",
        "deleting",
        "duplicate",
    ),
)
def test_gateway_slot_inventory_is_exact_without_future_group_or_policy_writes(fault):
    from test_serving_control_network import control_case

    group, api, route = control_case()
    runtime = group["binding"]["user_runtime"]
    gateway = group["binding"]["user_gateway"]
    user_path = (
        "/apis/networking.k8s.io/v1/namespaces/" + runtime["namespace"]["name"] + "/networkpolicies"
    )
    gateway_path = (
        "/apis/networking.k8s.io/v1/namespaces/" + gateway["namespace"]["name"] + "/networkpolicies"
    )
    values = {k: v for k, v in route.items() if k not in LATE}
    hashes = {}
    for role, path in (
        ("network_policy", user_path),
        ("gateway_policy", user_path),
        ("client_policy", gateway_path),
    ):
        obj = next(
            o for o in api.objects[path]["items"] if o["metadata"]["name"] == route[role]["name"]
        )
        hashes[role] = hashlib.sha256(canonical(obj["spec"])).hexdigest()
    if fault in {"gateway-extra", "user-extra"}:
        path = gateway_path if fault == "gateway-extra" else user_path
        extra = copy.deepcopy(api.objects[path]["items"][0])
        extra["metadata"].update(name="old-bootstrap-policy", uid=str(uuid4()))
        api.objects[path]["items"].append(extra)
    elif fault == "missing":
        api.objects[user_path]["items"].pop()
    elif fault == "uid":
        api.objects[gateway_path]["items"][0]["metadata"]["uid"] = str(uuid4())
    elif fault == "spec":
        hashes["client_policy"] = "0" * 64
    elif fault == "page":
        api.objects[gateway_path]["metadata"] = {"continue": "next-page"}
    elif fault == "namespace":
        api.objects["/api/v1/namespaces/" + gateway["namespace"]["name"]]["metadata"]["uid"] = str(
            uuid4()
        )
    elif fault == "deleting":
        api.objects[gateway_path]["items"][0]["metadata"]["deletionTimestamp"] = (
            "2026-01-01T00:00:00Z"
        )
    elif fault == "duplicate":
        api.objects[user_path]["items"][1] = copy.deepcopy(api.objects[user_path]["items"][0])
    before = copy.deepcopy(api.objects)

    class ReadOnly:
        def request(self, method, path):
            assert method == "GET"
            status, value = api.request(method, path)
            assert status == 200
            return value

    observed = {}

    def call():
        return check_policy_slots(
            ReadOnly(), runtime, gateway, values, hashes, observed.__setitem__
        )

    if fault is None:
        call()
        assert len(observed) == 2
    else:
        with pytest.raises(ValueError, match="UserServingAdmissionRejected"):
            call()
    assert api.objects == before and all(m == "GET" for m, *_ in api.calls)


@pytest.mark.parametrize(
    "fault",
    [
        "deployment_id",
        "profile_id",
        "deployment_revision",
        "placement_generation",
        "expected_reserved_revision",
        "bool-revision",
        "bool-generation",
        "bool-expected-revision",
        "placement_dependencies_observed",
        "reservation_created",
        "execution_enabled",
        "admission_authorized",
    ],
)
def test_placement_observation_mismatch_or_authority_promotion_has_no_effect(h, journey, fault):
    from test_user_serving_unknown_recovery_audit import protected

    before = protected(h)
    original = journey.operator.check_user_serving_placement

    def changed(*args):
        value = original(*args)
        if fault in {"deployment_id", "profile_id"}:
            value[fault] = str(uuid4())
        elif fault in {"deployment_revision", "placement_generation", "expected_reserved_revision"}:
            value[fault] += 1
        elif fault.startswith("bool-"):
            value[
                {
                    "bool-revision": "deployment_revision",
                    "bool-generation": "placement_generation",
                    "bool-expected-revision": "expected_reserved_revision",
                }[fault]
            ] = True
        else:
            value[fault] = not value[fault]
        return value

    journey.operator.check_user_serving_placement = changed
    with pytest.raises(ValueError):
        journey.run()
    assert protected(h) == before and not posts(journey) and not journey.network_calls
    assert (
        json.loads((journey.output / "stopped.json").read_bytes())["stage"] == "placement-preflight"
    )


def test_placement_observation_response_loss_stops_and_restart_never_reserves(h, journey):
    from test_user_serving_unknown_recovery_audit import protected

    before = protected(h)
    original = journey.operator.check_user_serving_placement

    def lost(*args):
        original(*args)
        raise httpx.ReadError("synthetic GET reply loss")

    journey.operator.check_user_serving_placement = lost
    with pytest.raises(httpx.ReadError):
        journey.run()
    assert protected(h) == before and not posts(journey) and not journey.network_calls
    calls = list(journey.calls)
    with pytest.raises(FileExistsError):
        journey.run()
    assert journey.calls == calls and protected(h) == before


def test_placement_positive_observation_does_not_bypass_later_prepare_dependency_drift(h, journey):
    changed = False

    def drift(request):
        nonlocal changed
        if request.method == "POST" and request.url.path.endswith(":prepare"):
            assert not changed
            changed = True
            node = next(o for o in journey.case[2].objects.values() if o.get("kind") == "Node")
            node["metadata"]["uid"] = str(uuid4())

    journey.before = drift
    with pytest.raises(ApiError):
        journey.run()
    assert changed and len(posts(journey)) == 2
    observed = json.loads((journey.output / "placement-preflight.json").read_bytes())
    assert observed["placement_dependencies_observed"] and not observed["admission_authorized"]
    assert not query(h, "SELECT * FROM control.serving_groups")
    assert query(h, "SELECT * FROM control.credit_holds WHERE state='Held'")
    assert not query(h, "SELECT * FROM control.usage_intervals")
    assert not any(m == "PATCH" for m, _ in journey.network_calls)


@pytest.mark.parametrize("stage", [":reserve", ":prepare", "/route", ":start"])
def test_response_loss_stops_same_keys_and_restart_never_resends(h, journey, stage, tmp_path):
    journey.lose = stage
    with pytest.raises(httpx.ReadError):
        journey.run()
    count = len(posts(journey))
    assert count == [":reserve", ":prepare", "/route", ":start"].index(stage) + 1
    with pytest.raises(FileExistsError):
        journey.run()
    assert len(posts(journey)) == count
    # A new output cannot make the existing non-Draft lifecycle a fresh start.
    with pytest.raises(ValueError):
        journey.run(output=tmp_path / "do-not-adopt")
    assert len(posts(journey)) == count
    assert query(h, "SELECT * FROM control.credit_holds WHERE state='Held'")
    assert not query(h, "SELECT * FROM control.usage_intervals")
    if stage == ":start":
        # Independent worker can observe the committed intent. Coordinator never
        # infers failure = no dispatch and does not issue a second Create.
        api, worker = journey.case[2], journey.case[4]
        api.lose_create = True
        assert worker.once() and not worker.once()
        assert group_row(h, journey.case[0])["state"] == "Unknown"
        assert query(h, "SELECT * FROM control.credit_holds WHERE state='Unknown'")


@pytest.mark.parametrize(
    "change",
    [
        "revision",
        "profile",
        "draft",
        "late",
        "extra",
        "duplicate-controller",
        "duplicate-webhook",
        "keys",
    ],
)
def test_preflight_rejects_without_mutation(h, journey, change):
    args = {}
    raw = {k: v for k, v in journey.case[3].items() if k not in LATE}
    if change == "revision":
        args["revision"] = 4
    elif change == "profile":
        original = journey.owner.serving_deployment
        journey.owner.serving_deployment = lambda identity: {
            **original(identity),
            "profile": "qwen25-05b-lws-v1",
        }
    elif change == "draft":
        args["draft"] = {**draft(h), "name": "different intent"}
    elif change == "keys":
        args["keys"] = {k: "same" for k in ("reserve", "prepare", "route", "start")}
    else:
        raw = copy.deepcopy(raw)
        if change == "late":
            raw["group_id"] = str(uuid4())
        elif change == "extra":
            raw["trust_me"] = True
        elif change == "duplicate-controller":
            raw["controllers"][1] = raw["controllers"][0]
        else:
            raw["lws_webhooks"][1] = raw["lws_webhooks"][0]
        args["route_pins"] = raw
    with pytest.raises(ValueError):
        journey.run(**args)
    assert not posts(journey)
    assert not query(h, "SELECT * FROM control.credit_holds")


@pytest.mark.parametrize("stage", [":prepare", "/route", ":start"])
def test_current_owner_revocation_is_not_bypassed(h, journey, stage):
    def revoke(request):
        if request.method == "POST" and request.url.path.endswith(stage):
            query(h, "UPDATE control.memberships SET active=false WHERE principal_id=%s", (ALICE,))

    journey.before = revoke
    with pytest.raises(ApiError):
        journey.run()
    assert posts(journey)[-1].endswith(stage)
    assert not journey.case[4].once()
    assert not query(h, "SELECT * FROM control.usage_intervals")
    assert query(h, "SELECT * FROM control.credit_holds WHERE state='Held'")


def test_local_deadline_never_extends_or_releases(h, journey):
    ticks = iter((0, 0, 0, 31))
    with pytest.raises(ValueError):
        journey.run(clock=lambda: datetime.now(UTC) + timedelta(seconds=next(ticks)))
    assert len(posts(journey)) == 3
    assert not journey.case[4].once()
    assert query(h, "SELECT * FROM control.credit_holds WHERE state='Held'")


def test_registration_race_keeps_server_cas(h, journey):
    def race(request):
        if request.method == "POST" and request.url.path.endswith("/route"):
            from gpu_platform.application.user_serving_routes import UserServingRouteService

            catalog = journey.case[6]
            UserServingRouteService(h.db.uow, catalog).register(
                h.operator, journey.case[0]["id"], json.loads(request.content), 0, "competing-route"
            )

    journey.before = race
    with pytest.raises(ApiError, match="RevisionMismatch"):
        journey.run()
    assert len(posts(journey)) == 3
    assert len(query(h, "SELECT * FROM control.user_serving_routes")) == 1
    assert not query(h, "SELECT * FROM control.user_serving_starts")


@pytest.mark.parametrize(
    "change",
    [
        "namespace-selector",
        "namespace-uid",
        "webhook-uid",
        "hash",
        "ignore",
        "conditions",
        "no-create",
    ],
)
def test_webhook_namespace_preflight_rejects_before_any_reservation(h, journey, change):
    api, route = journey.case[2], journey.case[3]
    namespace = api.objects["/api/v1/namespaces/" + journey.case[1]["runtime"]["namespace"]["name"]]
    pin = route["lws_webhooks"][0]
    webhook = api.objects[
        "/apis/admissionregistration.k8s.io/v1/mutatingwebhookconfigurations/"
        + pin["object"]["name"]
    ]
    if change == "namespace-uid":
        namespace["metadata"]["uid"] = str(uuid4())
    elif change == "webhook-uid":
        webhook["metadata"]["uid"] = str(uuid4())
    else:
        w = webhook["webhooks"][0]
        if change == "namespace-selector":
            w["namespaceSelector"] = {"matchLabels": {"gpu-platform.dev/serving-test": "true"}}
        elif change == "hash":
            w["name"] = "changed.example.com"
        elif change == "ignore":
            w["failurePolicy"] = "Ignore"
        elif change == "conditions":
            w["matchConditions"] = [{"name": "subset", "expression": "false"}]
        else:
            w["rules"][0]["operations"] = ["UPDATE"]
        if change != "hash":
            pin["webhooks_sha256"] = hashlib.sha256(canonical(webhook["webhooks"])).hexdigest()
    with pytest.raises(ApiError if change == "namespace-uid" else ValueError):
        journey.run()
    assert not posts(journey)
    assert not query(h, "SELECT * FROM control.credit_holds")
    assert not query(h, "SELECT * FROM control.serving_groups")
    stopped = json.loads((journey.output / "stopped.json").read_bytes())
    assert stopped == {
        "stage": "placement-preflight" if change == "namespace-uid" else "webhook-preflight",
        "automatic_retry": False,
        "automatic_release": False,
        **({"http_status": 409} if change == "namespace-uid" else {}),
    }


def test_namespace_selection_preflight_is_not_cached_launch_authority(h, journey):
    def revoke_selection(request):
        if request.method == "POST" and request.url.path.endswith("/route"):
            pin = journey.case[3]["lws_webhooks"][0]
            row = journey.case[2].objects[
                "/apis/admissionregistration.k8s.io/v1/mutatingwebhookconfigurations/"
                + pin["object"]["name"]
            ]
            row["webhooks"][0]["namespaceSelector"] = {"matchLabels": {"new-selection": "true"}}

    journey.before = revoke_selection
    with pytest.raises(ApiError):
        journey.run()
    assert len(posts(journey)) == 3
    assert not journey.case[4].once()
    assert query(h, "SELECT * FROM control.credit_holds WHERE state='Held'")
    assert not query(h, "SELECT * FROM control.user_serving_starts")
    stopped = json.loads((journey.output / "stopped.json").read_bytes())
    assert stopped["http_status"] == 409 and stopped["problem_code"] == "UserServingWebhookChanged"


@pytest.mark.parametrize(
    "code,recorded", [("UserServingWebhookChanged", True), ("unknown-secret-error", False)]
)
def test_api_failure_diagnostic_never_copies_remote_message_or_unknown_code(
    h, journey, code, recorded
):
    def fail(method, path, **kwargs):
        raise ApiError(409, code, h.token)

    journey.network.request = fail
    with pytest.raises(ApiError):
        journey.run()
    raw = (journey.output / "stopped.json").read_bytes()
    stopped = json.loads(raw)
    assert stopped["http_status"] == 409
    assert ("problem_code" in stopped) is recorded
    assert h.token.encode() not in raw
    if not recorded:
        assert code.encode() not in raw
    assert not posts(journey)
    assert not query(h, "SELECT * FROM control.credit_holds")


@pytest.mark.parametrize("fault", ["uid", "namespace", "hash", "race", "lost"])
def test_network_policy_scope_cas_and_uncertainty(h, journey, fault):
    journey.network_fault = fault
    changes = {"policy_hashes": {"network_policy": "f" * 64}} if fault == "hash" else {}
    with pytest.raises((ValueError, ApiError, httpx.ReadError)):
        journey.run(**changes)
    before_reserve = fault in {"namespace", "hash"}
    assert len(posts(journey)) == (0 if before_reserve else 2)
    patches = [p for m, p in journey.network_calls if m == "PATCH"]
    assert len(patches) == (1 if fault in {"race", "lost"} else 0)
    assert bool(query(h, "SELECT * FROM control.credit_holds WHERE state='Held'")) is (
        not before_reserve
    )
    assert not query(h, "SELECT * FROM control.user_serving_starts")
    assert not query(h, "SELECT * FROM control.usage_intervals")


@pytest.mark.parametrize("kind", ["gateway", "control"])
def test_all_existing_route_variants_use_same_fields(journey, kind):
    raw = {k: v for k, v in journey.case[3].items() if k not in LATE}
    raw["contract"] = f"user-serving-{kind}-route-v1"
    raw.update(gateway_policy=raw["network_policy"], client_policy=raw["dns_service"])
    assert pins(raw) == raw


def test_actual_group_mismatch_cannot_be_bound(journey):
    # Pure fixture; no API admission, Pod UID or allocation authority.
    from test_user_lws_runtime import sample

    group, _, route = sample()
    group = {
        **group,
        "state": "Pending",
        "deadline": group["deadline"].isoformat(),
        "start_before": group["start_before"].isoformat(),
    }
    raw = {k: v for k, v in route.items() if k not in LATE}
    raw["project_id"] = str(uuid4())
    from test_user_lws_compiler import example

    _, draft_value, policy_value, _ = example()
    with pytest.raises(ValueError):
        bind_route(
            group, draft_value, policy_value, raw, now=datetime.fromisoformat(route["issued_at"])
        )


@pytest.mark.parametrize("variant", ["gateway", "control"])
def test_prepared_network_variants_use_current_original_pins(variant):
    """Pure synthetic policy state, no API/DB/host/GPU authority."""
    from test_serving_control_network import control_case
    from test_serving_gateway_network import gateway_case
    from test_workload_compiler import NOW

    group, cluster, route = (control_case if variant == "control" else gateway_case)()
    group["start_before"] = group["start_before"].isoformat()
    cluster.objects["/api/v1/namespaces/" + group["binding"]["namespace"]]["status"] = {
        "phase": "Active"
    }
    objects, hashes = {}, {}
    for key in ("network_policy", "gateway_policy", "client_policy"):
        namespace = (
            group["binding"]["user_gateway"]["namespace"]["name"]
            if key == "client_policy"
            else group["binding"]["namespace"]
        )
        path = "/apis/networking.k8s.io/v1/namespaces/" + namespace + "/networkpolicies"
        value = next(
            p for p in cluster.objects[path]["items"] if p["metadata"]["uid"] == route[key]["uid"]
        )
        value["metadata"]["resourceVersion"] = "1"
        objects[path + "/" + value["metadata"]["name"]] = value
        hashes[key] = hashlib.sha256(canonical(value["spec"])).hexdigest()
    patches = []

    class Network:
        def request(self, method, path, **kwargs):
            if method == "GET":
                return copy.deepcopy(objects[path] if path in objects else cluster.objects[path])
            patch = kwargs["json"]
            assert method == "PATCH"
            assert patch[0]["value"] == objects[path]["metadata"]["uid"]
            assert patch[1]["value"] == objects[path]["metadata"]["resourceVersion"]
            objects[path]["spec"] = patch[2]["value"]
            patches.append(path)
            return copy.deepcopy(objects[path])

    prepare_network(
        Network(),
        group,
        pins({k: v for k, v in route.items() if k not in LATE}),
        hashes,
        lambda *args: None,
        lambda: NOW,
    )
    assert len(patches) == len(set(patches)) == 3


@pytest.mark.parametrize("mode", [0o644, 0o640, 0o620])
def test_cli_private_inputs_reject_public_or_writable(tmp_path, mode):
    path = tmp_path / "input"
    path.write_bytes(b"local-fixture-not-a-credential")
    path.chmod(mode)
    with pytest.raises(ValueError):
        private_bytes(path)


def test_cli_private_inputs_reject_symlink_and_oversize(tmp_path):
    path = tmp_path / "input"
    path.write_bytes(b"fixture")
    path.chmod(0o600)
    alias = tmp_path / "alias"
    alias.symlink_to(path)
    with pytest.raises(OSError) as rejected:
        private_bytes(alias)
    assert rejected.value.errno == errno.ELOOP
    path.write_bytes(b"x" * 1_048_577)
    with pytest.raises(ValueError):
        private_bytes(path)


@pytest.mark.parametrize("kind", ["symlink", "dotdot"])
def test_output_parent_escape_rejected_before_any_http(journey, tmp_path, kind):
    target = tmp_path / "target"
    target.mkdir(mode=0o700)
    if kind == "symlink":
        alias = tmp_path / "alias-directory"
        alias.symlink_to(target, target_is_directory=True)
        output = alias / "transcript"
    else:
        unused = tmp_path / "unused"
        unused.mkdir(mode=0o700)
        output = unused / ".." / "target" / "transcript"
    with pytest.raises((ValueError, OSError)):
        journey.run(output=output)
    assert not journey.calls and not journey.network_calls
    assert not (target / "transcript").exists()


@pytest.mark.parametrize(
    "url",
    [
        "http://fixture.invalid",
        "https://owner:secret@fixture.invalid",
        "https://fixture.invalid?token=secret",
        "https://fixture.invalid#secret",
        "https://fixture.invalid/path",
    ],
)
def test_cli_url_failure_redacts_and_has_no_network(tmp_path, capsys, url):
    argv = [
        "--url",
        url,
        "--kubernetes-url",
        "https://kubernetes.fixture.invalid",
        "--deployment-id",
        str(uuid4()),
        "--profile-id",
        str(uuid4()),
        "--revision",
        "1",
    ]
    for name in (
        "ca",
        "owner-token",
        "operator-token",
        "draft",
        "policy",
        "route-pins",
        "keys",
        "policy-hashes",
        "kubernetes-ca",
        "kubernetes-token",
        "output",
    ):
        argv.extend(("--" + name, str(tmp_path / name)))
    assert main(argv) == 2
    captured = capsys.readouterr()
    assert not captured.out and "secret" not in captured.err
    assert not (tmp_path / "output").exists()


def test_cli_calls_same_existing_clients_with_separate_tls(journey, tmp_path, monkeypatch, capsys):
    import ssl

    from cryptography.hazmat.primitives import serialization

    from scripts import admit_user_serving as module
    from scripts.release_pilot_kubernetes_bundle import _certificate

    _, certificate = _certificate("fixture.invalid", ["fixture.invalid"], ca=True)
    ca = certificate.public_bytes(serialization.Encoding.PEM)
    row, profile, _, route, _, _, _ = journey.case
    contents = {
        "ca": ca,
        "kubernetes-ca": ca,
        "owner-token": journey.h.token.encode(),
        "operator-token": journey.h.operator.encode(),
        "kubernetes-token": b"test-network-operator",
        "draft": canonical(draft(journey.h)),
        "policy": canonical(policy(journey.h)["policy"]),
        "route-pins": canonical({k: v for k, v in route.items() if k not in LATE}),
        "keys": canonical({k: "cli-" + k for k in ("reserve", "prepare", "route", "start")}),
        "policy-hashes": canonical(
            {
                "network_policy": hashlib.sha256(
                    canonical(
                        journey.case[2].objects[
                            "/apis/networking.k8s.io/v1/namespaces/gp-serving-fixture/networkpolicies"
                        ]["items"][0]["spec"]
                    )
                ).hexdigest()
            }
        ),
    }
    argv = [
        "--url",
        "https://fixture.invalid",
        "--kubernetes-url",
        "https://kubernetes.fixture.invalid/k8s/clusters/local",
        "--deployment-id",
        row["id"],
        "--profile-id",
        profile["profile_id"],
        "--revision",
        "1",
        "--output",
        str(journey.output),
    ]
    for name, raw in contents.items():
        path = tmp_path / name
        path.write_bytes(raw)
        path.chmod(0o600)
        argv.extend(("--" + name, str(path)))
    contexts = []

    def client(url, token, **kwargs):
        context = kwargs["verify"]
        assert isinstance(context, ssl.SSLContext) and context.check_hostname
        assert context.verify_mode == ssl.CERT_REQUIRED
        assert context.minimum_version == ssl.TLSVersion.TLSv1_2
        assert kwargs["strict_response_limit"] == 1_048_576
        contexts.append(context)
        return {
            journey.h.token: journey.owner,
            journey.h.operator: journey.operator,
            "test-network-operator": journey.network,
        }[token]

    monkeypatch.setattr(module, "Client", client)
    assert main(argv) == 0
    assert contexts[0] is contexts[1] and contexts[0] is not contexts[2]
    text = capsys.readouterr().out
    assert journey.h.token not in text and journey.h.operator not in text
    assert json.loads(text)["start_requested"] and not json.loads(text)["dispatch_confirmed"]
