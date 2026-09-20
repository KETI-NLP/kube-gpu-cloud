"""Operator route authority and admission window cannot be bypassed by public callers."""

import copy
from datetime import UTC, datetime, timedelta
from uuid import uuid4

import pytest
from test_agent_routes import post
from test_user_cpu_execution import start
from test_user_submissions import create, sql
from test_user_training_execution import add_route, disable
from test_user_training_execution import training_execution as training_execution
from test_user_training_jobs import training as training


@pytest.mark.parametrize("fault", ["runtime", "cpu-route", "expired", "user"])
def test_training_registration_requires_current_operator_training_route(
    h, training_execution, fault
):
    r = training_execution
    body = copy.deepcopy(r.body)
    body.update(id=str(uuid4()), source_id=str(uuid4()))
    if fault == "runtime":
        body["runtime"] = "kubernetes-user-cpu-experimental"
    elif fault == "cpu-route":
        body["routing"] = {
            "contract": "user-cpu-route-v1",
            **{
                k: r.route[k]
                for k in [
                    "pool_id",
                    "scope_id",
                    "namespace_uid",
                    "configuration_sha256",
                    "valid_until",
                ]
            },
            "architecture": "amd64",
        }
    elif fault == "expired":
        body["routing"]["valid_until"] = (datetime.now(UTC) - timedelta(seconds=1)).isoformat()
    response = post(h, body, token=h.token if fault == "user" else None)
    assert response.status_code == (403 if fault == "user" else 422), response.text
    assert sql(h, "SELECT count(*) FROM control.agents") == [(1,)]


@pytest.mark.parametrize("fault", ["window", "gpu-cap", "wrong-pool"])
def test_training_admission_route_guard_rolls_back_all_holds(
    h, training_execution, tmp_path, fault
):
    r = training_execution
    disable(h, r)
    changes = {
        "window": {"valid_until": (datetime.now(UTC) + timedelta(seconds=15)).isoformat()},
        "gpu-cap": {"max_gpu_per_node": 0},
        "wrong-pool": {"pool_id": str(uuid4())},
    }[fault]
    add_route(h, r, tmp_path, changes=changes)
    row = create(h, r.spec).json()
    response = start(h, row)
    assert response.status_code == 409, response.text
    assert response.json()["error"]["code"] == (
        "AgentRouteWindowTooShort" if fault == "window" else "UserExecutionAgentUnavailable"
    )
    for table in [
        "workloads",
        "credit_holds",
        "reservations",
        "outbox",
        "user_workload_executions",
    ]:
        assert not sql(h, f"SELECT * FROM control.{table}")
