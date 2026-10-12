"""Local policy/status races and atomic history; no cluster/return authority."""

import copy
from uuid import uuid4

import pytest
from gpu_platform.adapters.user_lws_runtime import UserLwsRuntime, resource_policy_snapshot
from gpu_platform.application.user_serving_health import reconcile_health, safe_health_error
from gpu_platform.domain.models import Problem
from test_quota_accounting import query
from test_serving_groups import group_row
from test_serving_scope_resource_contract import case
from test_user_serving_routes import route_case as route_case  # noqa: F401
from test_workload_compiler import NOW


@pytest.mark.parametrize("fault", ["used", "RV", "managedFields", "both"])
def test_health_allows_quota_controller_churn_without_policy_or_authority_change(fault):
    group, _, api, route, _, _, quota, _ = case()
    original = api.request
    seen = 0

    def changing(method, path, body=None):
        nonlocal seen
        if path.endswith("/resourcequotas/user-serving"):
            seen += 1
            if seen == 2:
                if fault in {"used", "both"}:
                    quota["status"]["used"] = copy.deepcopy(quota["spec"]["hard"])
                if fault in {"RV", "both"}:
                    quota["metadata"]["resourceVersion"] = "next"
                if fault == "managedFields":
                    quota["metadata"]["managedFields"] = [
                        dict(manager="resourcequota-controller", subresource="status")
                    ]
        return original(method, path, body)

    api.request = changing
    before = copy.deepcopy(quota["spec"])
    assert UserLwsRuntime(api, route, clock=lambda: NOW).check_current(group)["live_verified"]
    assert quota["spec"] == before and all(c[0] == "GET" for c in api.calls)


@pytest.mark.parametrize("fault", ["uid", "spec", "owner", "deleting", "generation"])
def test_health_real_policy_identity_or_lifecycle_changes_still_rejected(fault):
    group, _, api, route, _, _, quota, _ = case()
    original = api.request
    seen = 0

    def changing(method, path, body=None):
        nonlocal seen
        if path.endswith("/resourcequotas/user-serving"):
            seen += 1
            if seen == 2:
                if fault == "uid":
                    quota["metadata"]["uid"] = str(uuid4())
                elif fault == "spec":
                    quota["spec"]["hard"]["pods"] = "100"
                elif fault == "owner":
                    quota["metadata"]["annotations"]["gpu-platform.dev/provisioning-owner"] = str(
                        uuid4()
                    )
                elif fault == "deleting":
                    quota["metadata"]["deletionTimestamp"] = NOW.isoformat()
                else:
                    quota["metadata"]["generation"] = 2
        return original(method, path, body)

    api.request = changing
    with pytest.raises(Problem):
        UserLwsRuntime(api, route, clock=lambda: NOW).check_current(group)
    assert all(c[0] == "GET" for c in api.calls)


@pytest.mark.parametrize(
    "error,expected",
    [
        (
            Problem("UserServingScopeBudgetChanged", 409, "TEST-secret-body"),
            "UserServingScopeBudgetChanged",
        ),
        (Problem("secret-code-token", 409, "TEST-secret-body"), "UnclassifiedHealthFailure"),
        (OSError("TEST-secret-body"), "UnclassifiedHealthFailure"),
        (ValueError("TEST-secret-body"), "UnclassifiedHealthFailure"),
    ],
)
def test_closed_safe_error_codes_never_leak_details(error, expected):
    assert safe_health_error(error) == expected


def test_health_failure_audit_keeps_unknown_and_no_refund(h, route_case):
    row, route, _, _, manager, worker = route_case
    manager.register(h.operator, row["id"], route, 0, "route")
    manager.start(h.token, row["id"], 3, "start")
    assert worker.once()

    def failed(group):
        raise Problem("UserServingScopeBudgetChanged", 409, "TEST-private-credential")

    worker.runtime.health = failed
    assert reconcile_health(worker) == 1
    body = query(
        h, "SELECT body FROM control.serving_group_events WHERE kind='UserHealthObserved'"
    )[0]["body"]
    assert body["error_code"] == "UserServingScopeBudgetChanged" and not body["healthy"]
    assert "TEST-private" not in str(body)
    assert group_row(h, row)["state"] == "Stopping"
    assert query(h, "SELECT state FROM control.credit_holds WHERE state='Unknown'")
    assert not query(h, "SELECT * FROM control.credit_postings WHERE kind='Charge'")


def test_policy_snapshot_is_not_resource_status_evidence():
    *_, quota, limits = case()
    before = resource_policy_snapshot([quota, limits])
    quota["status"]["used"] = copy.deepcopy(quota["spec"]["hard"])
    quota["metadata"]["resourceVersion"] = "99"
    assert resource_policy_snapshot([quota, limits]) == before


@pytest.mark.parametrize("field", ["spec", "labels", "annotations"])
def test_policy_snapshot_detaches_mutable_input_fields(field):
    *_, quota, limits = case()
    before = resource_policy_snapshot([quota, limits])
    preserved = copy.deepcopy(before)
    if field == "spec":
        quota["spec"]["hard"]["pods"] = "999"
    else:
        quota["metadata"][field]["additional.test/key"] = "changed"
    assert before == preserved
    assert resource_policy_snapshot([quota, limits]) != before
