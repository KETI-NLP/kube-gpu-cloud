"""Real PostgreSQL source authority, immutable evidence and atomic receipt acceptance."""

import copy
import hashlib
from concurrent.futures import ThreadPoolExecutor
from uuid import uuid4

import psycopg
import pytest
from conftest import query
from gpu_platform_evidence import canonical, digest, generate
from gpu_platform_evidence.observation import ZERO, signed


def registration():
    key, public = generate()
    reg = {
        "registration": {
            "source_id": str(uuid4()),
            "epoch": str(uuid4()),
            "revision": 1,
            "profile": "nri-observation-v2",
            "build_digest": "a" * 64,
            "public_key": public,
            "principal": "dedicated-observer",
            "scope": {k: str(uuid4()) for k in ("cluster_uid", "node_uid", "boot_id")},
            "authority_binding": "b" * 64,
            "devices": ["GPU-" + str(uuid4())],
            "capabilities": ["runtime_events"],
            "revoked": False,
        },
        "pod_uids": [str(uuid4())],
        "runtime_name": "containerd",
        "runtime_version": "test-build",
    }
    return key, reg


def batches(reg):
    sid = str(uuid4())
    head = ZERO
    result = []
    for seq, kind in enumerate(["Configure", "Synchronize", "Start", "Gap"], 1):
        b = {
            "schema": "nri-projection-v1",
            "session_id": sid,
            "sequence": seq,
            "rpc_stream": seq * 2 - 1,
            "previous_hash": head,
            "kind": kind,
            "projection": [{k: reg[k] for k in ("runtime_name", "runtime_version")}]
            if kind == "Configure"
            else [{"reason": "RuntimeShutdown"}]
            if kind == "Gap"
            else [],
            "origin": "reconcile" if kind == "Synchronize" else "callback",
            "wire_preserved": False,
            "accounting_eligible": False,
            "release_verified": False,
            "execution_enabled": False,
        }
        result.append(b)
        head = digest(b)
    return result


def admin(h, key="source", revision=0):
    return {
        "Authorization": "Bearer " + h.operator,
        "If-Match": f'"{revision}"',
        "Idempotency-Key": key,
    }


@pytest.fixture
def obs(h):
    key, reg = registration()
    credential = "observer-" + uuid4().hex
    values = {
        "project_id": h.project,
        "registration": reg,
        "token_hash": hashlib.sha256(credential.encode()).hexdigest(),
        "reason": "isolated observer acceptance",
    }
    r = h.client.post("/api/v1/observation-sources", json=values, headers=admin(h))
    assert r.status_code == 200, r.text
    return key, reg, credential, values


def append(h, obs, b):
    key, reg, token, _ = obs
    return h.client.post(
        "/internal/v1/observation-batches",
        json=signed(key, reg, b),
        headers={"Authorization": "Bearer " + token},
    )


def test_concurrent_duplicate_receipt_raw_and_accounting_unchanged(h, obs, submit):
    from gpu_platform.application.scheduler import Scheduler
    from test_credit_execution import setup
    from test_quota_accounting import prepared

    setup(h)
    attempt = prepared(h, submit, "active-credit")
    assert Scheduler(h.db.uow, h.runtime).admit(attempt)
    assert (
        query(h, "SELECT initial_microcredits FROM control.credit_holds")[0]["initial_microcredits"]
        > 0
    )
    b = batches(obs[1])[0]
    before = {
        t: query(h, f"SELECT * FROM control.{t}")
        for t in ["ledger", "credit_holds", "reservations", "quota_buckets"]
    }
    with ThreadPoolExecutor(max_workers=20) as pool:
        results = list(pool.map(lambda _: append(h, obs, b), range(20)))
    assert all(r.status_code == 200 for r in results), [(r.status_code, r.text) for r in results]
    assert all(r.json() == results[0].json() for r in results)
    receipt = results[0].json()
    assert receipt["decision"] == "Accepted" and receipt["head_sequence"] == 1
    rows = query(h, "SELECT * FROM control.observation_batches")
    assert len(rows) == 1 and bytes(rows[0]["raw"]) == canonical(b)
    assert (
        query(h, "SELECT head_sequence FROM control.observation_sessions")[0]["head_sequence"] == 1
    )
    assert before == {t: query(h, f"SELECT * FROM control.{t}") for t in before}
    with psycopg.connect(h.dsn) as c, pytest.raises(psycopg.errors.RaiseException):
        c.execute("DELETE FROM control.observation_batches")


def test_gap_fill_and_conflict_are_retained_without_rewriting_receipt(h, obs):
    items = batches(obs[1])
    sid = items[0]["session_id"]
    gap = append(h, obs, items[1]).json()
    assert gap["decision"] == "Gap" and gap["head_sequence"] == 0
    first = append(h, obs, items[0]).json()
    assert first["head_sequence"] == 2
    assert append(h, obs, items[1]).json() == gap
    changed = copy.deepcopy(items[1])
    changed["rpc_stream"] = 99
    conflict = append(h, obs, changed).json()
    assert conflict["decision"] == "Conflict"
    assert append(h, obs, changed).json() == conflict
    assert query(h, "SELECT count(*) n FROM control.observation_conflicts")[0]["n"] == 1
    assert (
        h.client.get(f"/api/v1/observation-sessions/{sid}", headers=h.headers).json()["state"]
        == "Conflict"
    )
    assert append(h, obs, items[2]).json()["decision"] == "Conflict"
    assert (
        query(h, "SELECT head_sequence FROM control.observation_sessions")[0]["head_sequence"] == 2
    )


def test_revoke_acl_and_history(h, obs):
    b = batches(obs[1])[0]
    sid = b["session_id"]
    receipt = append(h, obs, b).json()
    source = obs[1]["registration"]["source_id"]
    assert (
        h.client.get(
            f"/api/v1/observation-sessions/{sid}", headers={"Authorization": "Bearer " + h.bob}
        ).status_code
        == 404
    )
    assert (
        h.client.get(
            f"/api/v1/observation-sessions/{sid}", headers={"Authorization": "Bearer " + obs[2]}
        ).status_code
        == 401
    )
    assert (
        h.client.get(f"/internal/v1/observation-sessions/{sid}", headers=h.headers).status_code
        == 401
    )
    path = f"/api/v1/observation-sources/{source}:revoke"
    deny = h.client.post(
        path,
        json={"reason": "revoke"},
        headers={**h.headers, "If-Match": '"1"', "Idempotency-Key": "deny"},
    )
    assert deny.status_code == 403
    r = h.client.post(path, json={"reason": "revoke"}, headers=admin(h, "revoke", 1))
    assert r.status_code == 200, r.text
    assert append(h, obs, b).status_code == 401
    assert (
        h.client.get(f"/api/v1/observation-sessions/{sid}", headers=h.headers).json()["state"]
        == "RevokedOrSuperseded"
    )
    assert (
        h.client.get(f"/api/v1/observation-sessions/{sid}/receipts/1", headers=h.headers).json()
        == receipt
    )
    assert (
        h.client.post(path, json={"reason": "revoke"}, headers=admin(h, "revoke", 1)).json()
        == r.json()
    )


def test_new_epoch_preserves_old_receipt_and_rejects_old_key(h, obs):
    b = batches(obs[1])[0]
    assert append(h, obs, b).status_code == 200
    key2, reg2 = registration()
    reg2["registration"].update(source_id=obs[1]["registration"]["source_id"], revision=2)
    values = {
        **obs[3],
        "registration": reg2,
        "token_hash": hashlib.sha256(b"new-independent-credential").hexdigest(),
    }
    r = h.client.post("/api/v1/observation-sources", json=values, headers=admin(h, "rotate", 1))
    assert r.status_code == 200, r.text
    assert append(h, obs, b).status_code == 401
    assert len(query(h, "SELECT * FROM control.observation_registrations")) == 2
    assert (
        h.client.get(f"/api/v1/observation-sessions/{b['session_id']}", headers=h.headers).json()[
            "current_registration"
        ]
        is False
    )
    wrong = h.client.post(
        "/internal/v1/observation-batches",
        json=signed(obs[0], obs[1], b),
        headers={"Authorization": "Bearer new-independent-credential"},
    )
    assert wrong.status_code == 422


def test_registration_and_ingest_rollback_on_audit_or_commit_failure(h, obs, monkeypatch):
    from gpu_platform.adapters.postgres.database import PgUnitOfWork

    b = batches(obs[1])[0]

    def fail(self):
        raise RuntimeError("simulated transaction loss")

    monkeypatch.setattr(PgUnitOfWork, "commit", fail)
    with pytest.raises(RuntimeError):
        append(h, obs, b)
    assert not query(h, "SELECT * FROM control.observation_batches")
    assert not query(h, "SELECT * FROM control.observation_sessions")
    assert (
        query(h, "SELECT retained_bytes FROM control.observation_sources")[0]["retained_bytes"] == 0
    )


def test_signature_domain_sensitive_fields_scope_and_payload_limits(h, obs):
    from gpu_platform_evidence import sign

    b = batches(obs[1])[0]
    env = signed(obs[0], obs[1], b)
    mutations = []
    wrong = copy.deepcopy(env)
    wrong["signature"] = sign(obs[0], wrong["body"])
    mutations.append(wrong)
    wrong = copy.deepcopy(env)
    wrong["body"]["batch"]["projection"][0]["env"] = ["secret"]
    mutations.append(wrong)
    wrong = copy.deepcopy(env)
    wrong["body"]["registration_digest"] = "0" * 64
    mutations.append(wrong)
    wrong = copy.deepcopy(env)
    wrong["body"]["batch"]["execution_enabled"] = True
    mutations.append(wrong)
    for value in mutations:
        r = h.client.post(
            "/internal/v1/observation-batches",
            json=value,
            headers={"Authorization": "Bearer " + obs[2]},
        )
        assert r.status_code == 422, r.text
    assert not query(h, "SELECT * FROM control.observation_batches")
    r = h.client.post(
        "/internal/v1/observation-batches",
        content=b"x" * 65537,
        headers={"Authorization": "Bearer " + obs[2]},
    )
    assert r.status_code == 413


def test_current_membership_and_foreign_session(h, obs):
    b = batches(obs[1])[0]
    assert append(h, obs, b).status_code == 200
    key, reg = registration()
    values = {
        **obs[3],
        "registration": reg,
        "token_hash": hashlib.sha256(b"other-source").hexdigest(),
    }
    assert (
        h.client.post(
            "/api/v1/observation-sources", json=values, headers=admin(h, "other")
        ).status_code
        == 200
    )
    r = h.client.get(
        f"/internal/v1/observation-sessions/{b['session_id']}/receipts/1",
        headers={"Authorization": "Bearer other-source"},
    )
    assert r.status_code == 404
    with psycopg.connect(h.dsn) as c:
        c.execute(
            "UPDATE control.memberships SET active=false WHERE project_id=%s AND principal_id='11111111-1111-4111-8111-111111111112'",
            (h.project,),
        )
    assert (
        h.client.get(
            f"/api/v1/observation-sessions/{b['session_id']}", headers=h.headers
        ).status_code
        == 404
    )


def test_capacity_limit_keeps_duplicate_receipt_and_rolls_back_new_body(h, obs):
    items = batches(obs[1])
    first = append(h, obs, items[0]).json()
    with psycopg.connect(h.dsn) as c:
        c.execute("UPDATE control.observation_sources SET retained_bytes=67108864")
    assert append(h, obs, items[0]).json() == first
    r = append(h, obs, items[1])
    assert r.status_code == 409, r.text
    assert len(query(h, "SELECT * FROM control.observation_batches")) == 1
    assert (
        query(h, "SELECT head_sequence FROM control.observation_sessions")[0]["head_sequence"] == 1
    )


def test_broken_chain_and_callback_before_sync_cannot_advance(h, obs):
    items = batches(obs[1])
    assert append(h, obs, items[0]).status_code == 200
    bad = copy.deepcopy(items[2])
    bad["sequence"] = 2
    r = append(h, obs, bad)
    assert r.status_code == 200 and r.json()["decision"] == "Conflict"
    assert (
        query(h, "SELECT head_sequence FROM control.observation_sessions")[0]["head_sequence"] == 1
    )
    assert len(query(h, "SELECT * FROM control.observation_batches")) == 2


def test_revoke_concurrent_with_ingest_has_single_authority_boundary(h, obs):
    import threading

    barrier = threading.Barrier(2)
    b = batches(obs[1])[0]

    def ingest():
        barrier.wait()
        return append(h, obs, b)

    def revoke():
        barrier.wait()
        return h.client.post(
            f"/api/v1/observation-sources/{obs[1]['registration']['source_id']}:revoke",
            json={"reason": "concurrent revoke"},
            headers=admin(h, "revoke", 1),
        )

    with ThreadPoolExecutor(max_workers=2) as pool:
        a = pool.submit(ingest)
        r = pool.submit(revoke)
        result = a.result()
        revoked = r.result()
    assert revoked.status_code == 200
    assert result.status_code in {200, 401}
    assert len(query(h, "SELECT * FROM control.observation_batches")) == (result.status_code == 200)
    assert append(h, obs, b).status_code == 401
