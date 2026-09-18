"""Isolated real PostgreSQL and private filesystem archive; no retained DB/cluster changes."""

# ruff: noqa: F811
from concurrent.futures import ThreadPoolExecutor
from uuid import UUID, uuid4

import psycopg
import pytest
from conftest import query
from gpu_platform.adapters.observation_archive_store import LocalObservationArchive
from gpu_platform_evidence import canonical
from test_observation_ingest import admin, append, obs  # noqa: F401
from test_observation_review import policy, populated, revoke


@pytest.fixture
def archived(h, obs, tmp_path):
    store = LocalObservationArchive(tmp_path / "archive", str(uuid4()))
    h.db.archive_store = store
    bs = populated(h, obs)
    return obs, bs, store


def change(h, a, action, seq=1, key=None, revision=1):
    sid = a[1][0]["session_id"]
    return h.client.post(
        f"/api/v1/observation-sessions/{sid}/archive/{seq}:{action}",
        json={"reason": "isolated archive test"},
        headers=admin(h, key or str(uuid4()), revision),
    )


def retire(h, a):
    obs, bs, _ = a
    assert append(h, obs, bs[3]).status_code == 200
    assert policy(h, obs).status_code == 200
    revoke(h, obs)
    query(
        h,
        "UPDATE control.observation_sessions SET received_at=clock_timestamp()-interval '2 days' RETURNING id",
    )


def verify(h, a, seq=1):
    r = change(h, a, "intent", seq)
    assert r.status_code == 200, r.text
    r = change(h, a, "verify", seq)
    assert r.status_code == 200, r.text
    return r.json()


def export(h, a, seq=1):
    sid = a[1][0]["session_id"]
    return h.client.get(f"/api/v1/observation-sessions/{sid}/batches/{seq}", headers=admin(h))


def plan(h, a, seq=1):
    sid = a[1][0]["session_id"]
    return h.client.get(f"/api/v1/observation-sessions/{sid}/archive/{seq}/plan", headers=h.headers)


def test_archive_purge_transparent_export_receipt_and_active_credit_invariant(h, archived, submit):
    from gpu_platform.application.scheduler import Scheduler
    from test_credit_execution import setup
    from test_quota_accounting import prepared

    setup(h)
    attempt = prepared(h, submit, "credit")
    assert Scheduler(h.db.uow, h.runtime).admit(attempt)
    before = {
        t: query(h, f"SELECT * FROM control.{t}")
        for t in ("ledger", "credit_holds", "reservations", "quota_buckets")
    }
    original = export(h, archived).json()
    retire(h, archived)
    proof = verify(h, archived)
    assert proof["state"] == "ArchiveVerified" and proof["hot_present"]
    assert plan(h, archived).json()["purge_allowed"]
    used = query(h, "SELECT retained_bytes FROM control.observation_sources")
    r = change(h, archived, "purge", key="purge")
    assert r.status_code == 200, r.text
    assert r.json()["state"] == "RawPurged" and not r.json()["hot_present"]
    assert change(h, archived, "purge", key="purge").json() == r.json()
    assert export(h, archived).json() == original
    row = query(h, "SELECT * FROM control.observation_batches WHERE sequence=1")[0]
    assert row["raw"] is None and row["envelope"] is None and row["receipt"] == original["receipt"]
    assert query(h, "SELECT retained_bytes FROM control.observation_sources") == used
    assert before == {t: query(h, f"SELECT * FROM control.{t}") for t in before}
    assert not plan(h, archived).json()["purge_allowed"]
    assert "AlreadyPurged" in plan(h, archived).json()["blockers"]
    sid = archived[1][0]["session_id"]
    assert (
        h.client.get(f"/api/v1/observation-sessions/{sid}/receipts/1", headers=h.headers).json()
        == original["receipt"]
    )
    # A revoked source is still denied, regardless of archival location.
    assert (
        h.client.get(
            f"/internal/v1/observation-sessions/{sid}/receipts/1",
            headers={"Authorization": "Bearer " + archived[0][2]},
        ).status_code
        == 401
    )
    with psycopg.connect(h.dsn) as c, pytest.raises(psycopg.errors.RaiseException):
        c.execute("DELETE FROM control.observation_archive_tombstones")


@pytest.mark.parametrize(
    "fault",
    [
        "active",
        "open",
        "gap",
        "conflict",
        "period",
        "hold",
        "revision",
        "unverified",
        "store-disabled",
        "missing",
        "corrupt",
        "store-changed",
    ],
)
def test_purge_fails_closed_and_leaves_hot_bytes(h, archived, fault):
    retire(h, archived)
    if fault != "unverified":
        proof = verify(h, archived)
    if fault == "active":
        query(h, "UPDATE control.observation_sources SET revoked=false RETURNING id")
    if fault == "open":
        query(h, "UPDATE control.observation_sessions SET phase='Observing' RETURNING id")
    if fault == "gap":
        query(h, "UPDATE control.observation_sessions SET maximum_sequence=5 RETURNING id")
    if fault == "conflict":
        query(h, "UPDATE control.observation_sessions SET conflict=true RETURNING id")
    if fault == "period":
        query(
            h, "UPDATE control.observation_sessions SET received_at=clock_timestamp() RETURNING id"
        )
    revision = 1
    if fault == "hold":
        assert policy(h, archived[0], hold=True, rev=1, key="hold").status_code == 200
        revision = 2
    if fault == "revision":
        revision = 0
    if fault == "store-disabled":
        h.db.archive_store = None
    if fault == "store-changed":
        h.db.archive_store = LocalObservationArchive(
            archived[2].root.parent / "other", str(uuid4())
        )
    if fault == "missing":
        (archived[2].root / proof["object_hash"]).unlink()
    if fault == "corrupt":
        (archived[2].root / proof["object_hash"]).write_bytes(b"corrupt")
    r = change(h, archived, "purge", revision=revision)
    assert r.status_code in (409, 412, 503), r.text
    assert (
        query(h, "SELECT raw FROM control.observation_batches WHERE sequence=1")[0]["raw"]
        is not None
    )
    assert query(h, "SELECT * FROM control.observation_archive_tombstones") == []
    assert not plan(h, archived).json()["purge_allowed"] or fault == "revision"


def test_lost_archive_write_response_is_recovered_without_overwrite(h, archived, monkeypatch):
    assert change(h, archived, "intent").status_code == 200
    store = archived[2]
    put = store.put

    def lost(data):
        put(data)
        raise OSError("lost successful write response")

    monkeypatch.setattr(store, "put", lost)
    assert change(h, archived, "verify", key="same").status_code == 503
    assert query(h, "SELECT * FROM control.observation_archive_verifications") == []
    objects = [p for p in store.root.iterdir() if len(p.name) == 64]
    assert len(objects) == 1
    original = objects[0].stat().st_ino
    monkeypatch.setattr(store, "put", put)
    assert change(h, archived, "verify", key="same").status_code == 200
    assert objects[0].stat().st_ino == original


@pytest.mark.parametrize("action", ["verify", "purge"])
def test_commit_failure_preserves_hot_bytes_and_no_false_tombstone(
    h, archived, monkeypatch, action
):
    from gpu_platform.adapters.postgres.database import PgUnitOfWork
    from gpu_platform.application.observation_archive import ObservationArchiveService

    retire(h, archived)
    assert change(h, archived, "intent").status_code == 200
    if action == "purge":
        assert change(h, archived, "verify").status_code == 200

    def fail(self):
        raise RuntimeError("commit failed")

    original = PgUnitOfWork.commit
    monkeypatch.setattr(PgUnitOfWork, "commit", fail)
    with pytest.raises(RuntimeError):
        ObservationArchiveService(h.db.uow).mutate(
            h.operator, UUID(archived[1][0]["session_id"]), 1, action, "rollback", "retry", 1
        )
    assert (
        query(h, "SELECT raw FROM control.observation_batches WHERE sequence=1")[0]["raw"]
        is not None
    )
    assert query(h, "SELECT * FROM control.observation_archive_tombstones") == []
    if action == "verify":
        assert query(h, "SELECT * FROM control.observation_archive_verifications") == []
    monkeypatch.setattr(PgUnitOfWork, "commit", original)
    assert change(h, archived, action, key="retry").status_code == 200


def test_hold_and_purge_are_serialized(h, archived):
    retire(h, archived)
    verify(h, archived)
    with ThreadPoolExecutor(max_workers=2) as pool:
        purge = pool.submit(change, h, archived, "purge")
        hold = pool.submit(policy, h, archived[0], hold=True, rev=1, key="hold")
        p, q = purge.result(), hold.result()
    assert q.status_code == 200 and p.status_code in (200, 412), (p.text, q.text)
    raw = query(h, "SELECT raw FROM control.observation_batches WHERE sequence=1")[0]["raw"]
    assert (raw is None) == (p.status_code == 200)
    assert not plan(h, archived).json()["purge_allowed"]
    assert archived[2].get(verify(h, archived)["object_hash"])


def test_unavailable_archive_after_purge_is_503_not_missing_or_empty(h, archived):
    retire(h, archived)
    proof = verify(h, archived)
    assert change(h, archived, "purge").status_code == 200
    path = archived[2].root / proof["object_hash"]
    data = path.read_bytes()
    path.unlink()
    assert export(h, archived).status_code == 503
    assert "ArchiveUnavailable" in plan(h, archived).json()["blockers"]
    archived[2].put(data)
    assert export(h, archived).status_code == 200


def test_database_guard_rejects_unverified_null_and_metadata_changes(h, archived):
    retire(h, archived)
    verify(h, archived)
    for sql in [
        "DELETE FROM control.observation_batches",
        "UPDATE control.observation_batches SET raw=NULL,envelope=NULL",
        "UPDATE control.observation_batches SET batch_hash=repeat('a',64)",
    ]:
        with psycopg.connect(h.dsn) as c, pytest.raises(psycopg.errors.RaiseException):
            c.execute(sql)
    assert change(h, archived, "purge").status_code == 200
    with psycopg.connect(h.dsn) as c, pytest.raises(psycopg.errors.RaiseException):
        c.execute(
            'UPDATE control.observation_batches SET receipt=receipt||\'{"decision":"Accepted"}\' WHERE sequence=1'
        )


def test_current_acl_admin_revocation_and_no_cross_project_archive(h, archived):
    sid = archived[1][0]["session_id"]
    path = f"/api/v1/observation-sessions/{sid}/archive/1"
    assert h.client.get(path, headers={"Authorization": "Bearer " + h.bob}).status_code == 404
    assert (
        h.client.post(
            path + ":intent", json={"reason": "x"}, headers={**h.headers, "Idempotency-Key": "user"}
        ).status_code
        == 403
    )
    assert change(h, archived, "intent", key="replay").status_code == 200
    query(
        h,
        "UPDATE control.principals SET policy_admin=false WHERE subject='local-operator' RETURNING id",
    )
    assert change(h, archived, "intent", key="replay").status_code == 403


def test_concurrent_intent_verify_one_archive_and_preserved_receipt(h, archived):
    with ThreadPoolExecutor(max_workers=8) as pool:
        rs = list(pool.map(lambda i: change(h, archived, "intent", key=f"intent-{i}"), range(8)))
    assert all(r.status_code == 200 for r in rs)
    assert len({r.json()["archive_id"] for r in rs}) == 1
    with ThreadPoolExecutor(max_workers=8) as pool:
        rs = list(pool.map(lambda i: change(h, archived, "verify", key=f"verify-{i}"), range(8)))
    assert all(r.status_code == 200 for r in rs)
    assert len(query(h, "SELECT * FROM control.observation_archive_verifications")) == 1
    assert len([p for p in archived[2].root.iterdir() if len(p.name) == 64]) == 1


def test_archive_rejects_replaced_registration_or_receipt(h, archived, monkeypatch):
    proof = verify(h, archived)
    data = archived[2].get(proof["object_hash"])
    import json

    changed = json.loads(data)
    changed["receipt"]["accounting_eligible"] = True
    monkeypatch.setattr(archived[2], "get", lambda key: canonical(changed))
    assert change(h, archived, "verify").status_code == 503


# Existing routed worker -> immutable execution-object fixture, not invented ownership rows.
from test_cpu_jobs import cpu  # noqa: F401,E402
from test_inventory_control import managed  # noqa: F401,E402
from test_observation_bindings import create, events, linked  # noqa: F401,E402


def test_binding_events_remain_available_from_verified_archive(h, linked, tmp_path):
    store = LocalObservationArchive(tmp_path / "archive", str(uuid4()))
    h.db.archive_store = store
    r = create(h, linked)
    assert r.status_code == 200, r.text
    binding = r.json()["id"]
    original = events(h, linked, binding).json()["items"]
    a = (linked[0], linked[1], store)
    retire(h, a)
    verify(h, a, seq=2)
    assert change(h, a, "purge", seq=2).status_code == 200
    result = events(h, linked, binding)
    assert result.status_code == 200, result.text
    assert result.json()["items"] == original
    assert result.json()["binding"]["current_state"] == "RevokedOrSuperseded"


def test_default_disabled_and_explicit_server_config(h, obs, tmp_path):
    from fastapi.testclient import TestClient
    from gpu_platform.entrypoints.main import build

    bs = populated(h, obs)
    sid = bs[0]["session_id"]
    source_headers = {"Authorization": "Bearer " + obs[2]}
    assert not h.client.get(
        "/internal/v1/observation-archive-protocol", headers=source_headers
    ).json()["enabled"]
    assert (
        h.client.post(
            f"/api/v1/observation-sessions/{sid}/archive/1:intent",
            json={"reason": "disabled"},
            headers=admin(h, "disabled"),
        ).status_code
        == 503
    )
    ident = str(uuid4())
    db, app = build(
        {
            "profile": "local",
            "database_url": h.dsn,
            "cursor_secret": "archive-local-test-cursor-secret-32chars",
            "observation_archive": {
                "root": str(tmp_path / "configured-archive"),
                "store_id": ident,
            },
        }
    )
    try:
        assert db.archive_store.store_id == ident
        with TestClient(app) as client:
            assert client.get(
                "/internal/v1/observation-archive-protocol", headers=source_headers
            ).json()["enabled"]
            assert (
                client.post(
                    f"/api/v1/observation-sessions/{sid}/archive/1:intent",
                    json={"reason": "configured"},
                    headers=admin(h, "configured"),
                ).status_code
                == 200
            )
    finally:
        db.close()
