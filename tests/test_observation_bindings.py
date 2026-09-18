"""Real central execution-object indexing with a synthetic Kubernetes runtime."""

# ruff: noqa: F811
import copy
import hashlib
from uuid import uuid4

import pytest
from conftest import query
from gpu_platform.adapters.agent_runtime import RoutedRuntime
from gpu_platform.application.worker import Worker
from gpu_platform_evidence import digest
from test_agent_transport import drive
from test_cpu_jobs import cpu, cpu_spec  # noqa: F401
from test_inventory_control import managed, review  # noqa: F401
from test_observation_ingest import admin, append, batches, registration


@pytest.fixture
def linked(h, managed, submit):
    m = managed
    assert review(h, m).status_code == 200
    m.manager.sync(m.http)
    workload = submit(body=cpu_spec(h)).json()
    drive(
        h,
        Worker(h.db.uow, RoutedRuntime(h.db.uow, h.runtime)),
        m.journal,
        m.http,
        workload["workload_id"],
        "Running",
    )
    obj = query(h, "SELECT * FROM control.execution_objects WHERE resource='pods'")[0]
    key, reg = registration()
    reg["registration"]["scope"].update(cluster_uid=obj["cluster_uid"], node_uid=m.cfg["node_uid"])
    reg["pod_uids"] = [str(obj["object_uid"])]
    token = "observer-" + uuid4().hex
    values = {
        "project_id": h.project,
        "registration": reg,
        "token_hash": hashlib.sha256(token.encode()).hexdigest(),
        "reason": "approved context",
    }
    assert (
        h.client.post("/api/v1/observation-sources", json=values, headers=admin(h)).status_code
        == 200
    )
    obs = (key, reg, token, values)
    bs = batches(reg)
    item = {
        "pod": {
            "id": "a" * 64,
            "uid": str(obj["object_uid"]),
            "namespace": obj["namespace"],
            "name": "training-pod",
            "runtime_handler": "runc",
        },
        "container": {
            "id": "b" * 64,
            "pod_sandbox_id": "a" * 64,
            "name": "trainer",
            "state": 2,
            "created_at": 1,
            "started_at": 2,
            "finished_at": None,
        },
    }
    bs[1]["projection"] = [{**copy.deepcopy(item), "assessment": "RecoveredUnproven"}]
    bs[2]["projection"] = [copy.deepcopy(item)]
    for i, b in enumerate(bs):
        if i:
            b["previous_hash"] = digest(bs[i - 1])
    for b in bs[:3]:
        assert append(h, obs, b).status_code == 200
    bind = {
        "session_id": bs[0]["session_id"],
        "sequence": 2,
        "attempt_id": str(obj["attempt_id"]),
        "rank": obj["rank"],
        "container_id": "b" * 64,
        "reason": "central UID checked",
    }
    return obs, bs, bind, m


def create(h, linked, body=None, key="bind"):
    obs, _, v, _ = linked
    return h.client.post(
        "/api/v1/observation-sources/" + obs[1]["registration"]["source_id"] + "/bindings",
        json=body or v,
        headers=admin(h, key),
    )


def events(h, linked, ident, **params):
    source = linked[0][1]["registration"]["source_id"]
    return h.client.get(
        f"/api/v1/observation-sources/{source}/bindings/{ident}/events",
        headers=h.headers,
        params=params,
    )


def test_binding_exact_central_uid_and_reconcile_events(h, linked):
    obs, bs, _, _ = linked
    r = create(h, linked)
    assert r.status_code == 200, r.text
    v = r.json()
    ident = v["id"]
    assert v["body"]["assessment"] == "RecoveredUnproven"
    assert v["body"]["allocation_generation"] is None and v["body"]["runtime_generation"] is None
    assert create(h, linked).json() == v
    assert create(h, linked, key="another").status_code == 409
    page = events(h, linked, ident, limit=1).json()
    assert page["items"] == [] and page["next_after_sequence"] == 1
    page = events(h, linked, ident, after=1, limit=1).json()
    assert (
        page["items"][0]["sequence"] == 2 and page["items"][0]["assessment"] == "RecoveredUnproven"
    )
    assert page["next_after_sequence"] == 2
    page = events(h, linked, ident, after=2).json()
    assert [e["sequence"] for e in page["items"]] == [3]
    assert page["binding"]["current_state"] == "RecentReceipt"
    assert not page["binding"]["execution_enabled"]
    raw = h.client.get(
        f"/api/v1/observation-sessions/{bs[0]['session_id']}/bindings", headers=h.headers
    ).json()
    assert raw["items"][0]["id"] == ident
    changed = copy.deepcopy(bs[2])
    changed.update(sequence=4, previous_hash=digest(bs[2]), rpc_stream=7)
    changed["projection"][0]["container"]["id"] = "c" * 64
    assert append(h, obs, changed).status_code == 200
    assert [e["sequence"] for e in events(h, linked, ident).json()["items"]] == [2, 3]


@pytest.mark.parametrize(
    "fault", ["rank", "container", "attempt", "nonprojection", "missing", "project"]
)
def test_binding_rejects_unverified_context(h, linked, fault):
    v = copy.deepcopy(linked[2])
    if fault == "rank":
        v["rank"] = 1
    if fault == "container":
        v["container_id"] = "c" * 64
    if fault == "attempt":
        v["attempt_id"] = str(uuid4())
    if fault == "nonprojection":
        v["sequence"] = 1
    if fault == "missing":
        v["sequence"] = 100
    if fault == "project":
        query(
            h,
            "UPDATE control.observation_sources SET project_id=%s RETURNING id",
            (h.other_project,),
        )
    r = create(h, linked, v)
    assert r.status_code == 409, r.text
    assert query(h, "SELECT * FROM control.observation_bindings") == []


@pytest.mark.parametrize(
    "fault,expected",
    [
        ("source", "RevokedOrSuperseded"),
        ("binding", "BindingRevoked"),
        ("approver", "ApproverRevoked"),
        ("attempt", "AttemptFinishedOrChanged"),
        ("agent", "ExecutionSourceChanged"),
        ("gap", "Gap"),
    ],
)
def test_binding_rechecks_current_authority(h, linked, fault, expected):
    r = create(h, linked)
    assert r.status_code == 200, r.text
    ident = r.json()["id"]
    obs, bs, _, _ = linked
    source = obs[1]["registration"]["source_id"]
    if fault == "source":
        assert (
            h.client.post(
                f"/api/v1/observation-sources/{source}:revoke",
                json={"reason": "revoked"},
                headers=admin(h, "revoke", 1),
            ).status_code
            == 200
        )
    if fault == "binding":
        assert (
            h.client.post(
                f"/api/v1/observation-sources/{source}/bindings:revoke",
                json={"binding_id": ident, "reason": "revoked"},
                headers=admin(h, "unbind"),
            ).status_code
            == 200
        )
    if fault == "approver":
        query(
            h,
            "UPDATE control.principals SET policy_admin=false WHERE subject='local-operator' RETURNING id",
        )
    if fault == "attempt":
        query(h, "UPDATE control.attempts SET epoch=epoch+1 RETURNING id")
    if fault == "agent":
        query(h, "UPDATE control.agents SET disabled=true RETURNING id")
    if fault == "gap":
        assert append(h, obs, bs[3]).status_code == 200
    result = events(h, linked, ident).json()
    assert result["binding"]["current_state"] == expected, result
    assert len(result["items"]) == 2
    assert result["binding"]["body"] == r.json()["body"]


def test_binding_limits_current_acl_and_source_isolation(h, linked):
    r = create(h, linked)
    assert r.status_code == 200, r.text
    ident = r.json()["id"]
    source = linked[0][1]["registration"]["source_id"]
    assert (
        h.client.get(
            f"/api/v1/observation-sources/{source}/bindings/{ident}/events",
            headers={"Authorization": "Bearer " + h.bob},
        ).status_code
        == 404
    )
    assert events(h, linked, ident, limit=101).status_code == 422
    assert events(h, linked, ident, after=-1).status_code == 422
    assert (
        h.client.get(
            f"/api/v1/observation-sources/{uuid4()}/bindings/{ident}/events", headers=h.headers
        ).status_code
        == 404
    )
