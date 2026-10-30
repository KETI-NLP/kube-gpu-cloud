"""New /tmp PG + actual API/SQLite; operational GPU receipt inputs are TEST."""

# ruff: noqa: F811

import copy
import hashlib
from concurrent.futures import ThreadPoolExecutor
from uuid import uuid4

import psycopg
import pytest
from gpu_platform.domain.models import Problem
from gpu_platform.domain.serving_release_candidates import release_candidate_assessment
from gpu_platform_agent.authority_relay import AuthorityRemote
from gpu_platform_agent.release_outbox import ReleaseOutbox
from gpu_platform_evidence import canonical, digest
from gpu_platform_evidence.release_authority import PROFILES
from test_authority_source_transport import management_headers
from test_operational_release import material
from test_quota_accounting import query
from test_release_authority import append, register, source_registration
from test_runtime_allocation_head_api import APITransport
from test_user_serving_metering import metered_user  # noqa: F401


def register_api(h, registered, *, revision=0, key=None):
    token = "TEST-operational-source-" + uuid4().hex
    response = h.client.post(
        "/api/v1/release-authority-sources",
        json=dict(
            project_id=h.project,
            registration=registered,
            token_hash=hashlib.sha256(token.encode()).hexdigest(),
            reason="TEST operational receipt intake",
        ),
        headers=management_headers(h, key or uuid4().hex, revision),
    )
    return response, token


def test_actual_API_loss_lookup_keyless_restart_and_current_revocation(h, metered_user, tmp_path):
    key, registered, item = material(metered_user)
    created, token = register_api(h, registered)
    assert created.status_code == 200 and created.json()["capability"] == "operational_release"
    transport = APITransport(h.client)
    remote = AuthorityRemote("release", "http://127.0.0.1", token, opener=transport)
    original = remote.append_fact
    calls = []

    def lose_after_commit(envelope):
        calls.append(digest(envelope))
        original(envelope)
        raise RuntimeError("TEST response lost after central commit")

    remote.append_fact = lose_after_commit
    directory = tmp_path / "operational"
    box = ReleaseOutbox(directory, registered, key)
    box.append(item)
    try:
        with pytest.raises(RuntimeError, match="response lost"):
            box.flush(remote)
        assert box.status()["acknowledged"] == 0
    finally:
        box.close()
    raw = (directory / "release.sqlite").read_bytes()
    box = ReleaseOutbox(directory, registered, create=False)
    assert (directory / "release.sqlite").read_bytes() == raw
    try:
        result = box.flush(remote)
        assert result["retained"] == result["acknowledged"] == 1 and len(calls) == 1
        assert result["release_verified"] is result["settlement_authorized"] is False
        assert box.flush(remote)["delivered"] == 0
        with h.db.uow() as u:
            rows = u.release_authority.current(metered_user["group"], lock=True)
        assert len(rows) == 1 and rows[0]["capability"] == "operational_release"
        assert rows[0]["evidence"]["physical_backing_verified"] is False
        sid = registered["registration"]["source_id"]
        revoked = h.client.post(
            f"/api/v1/release-authority-sources/{sid}:revoke",
            json=dict(project_id=h.project, reason="TEST revoke current authority"),
            headers=management_headers(h, "operational-revoke", 1),
        )
        assert revoked.status_code == 200
        with h.db.uow() as u:
            assert u.release_authority.current(metered_user["group"], lock=True) == []
        with pytest.raises(RuntimeError, match="Authority HTTP 401"):
            box.flush(remote)
        assert box.status()["retained"] == box.status()["acknowledged"] == 1
    finally:
        box.close()


def test_duplicate_race_gap_conflict_and_immutable_original(h, metered_user):
    key, registered, first = material(metered_user)
    _, token = register(h, registered)
    with ThreadPoolExecutor(max_workers=4) as pool:
        receipts = list(pool.map(lambda _: append(h, registered, key, token, first), range(8)))
    assert all(row == receipts[0] for row in receipts)
    second = copy.deepcopy(first)
    second.update(sequence=2, previous_hash=digest(first))
    third = copy.deepcopy(second)
    third.update(sequence=3, previous_hash=digest(second))
    assert append(h, registered, key, token, third)["decision"] == "Gap"
    with h.db.uow() as u:
        assert u.release_authority.current(metered_user["group"], lock=True) == []
    assert append(h, registered, key, token, second)["decision"] == "Accepted"
    with h.db.uow() as u:
        # Closing a transport gap does not rewrite its immutable Gap receipt
        # into Accepted authority. Require a newly accepted current head.
        assert u.release_authority.current(metered_user["group"], lock=True) == []
        source = u.release_authority.authenticate(hashlib.sha256(token.encode()).hexdigest())
        assert u.release_authority.session(source, first["session_id"])["head_sequence"] == 3
    fourth = copy.deepcopy(third)
    fourth.update(sequence=4, previous_hash=digest(third))
    assert append(h, registered, key, token, fourth)["decision"] == "Accepted"
    with h.db.uow() as u:
        rows = u.release_authority.current(metered_user["group"], lock=True)
    assert len(rows) == 1 and rows[0]["raw"]["sequence"] == 4
    changed = copy.deepcopy(third)
    changed["evidence"]["ownership_release_sha256"] = "e" * 64
    assert append(h, registered, key, token, changed)["decision"] == "Conflict"
    with h.db.uow() as u:
        assert u.release_authority.current(metered_user["group"], lock=True) == []
    stored = query(
        h,
        "SELECT raw FROM control.release_authority_facts WHERE session_id=%s AND sequence=3",
        (third["session_id"],),
    )
    assert bytes(stored[0]["raw"]) == canonical(third)
    with psycopg.connect(h.dsn) as c, pytest.raises(psycopg.Error, match="immutable"):
        c.execute(
            "DELETE FROM control.release_authority_facts WHERE session_id=%s",
            (third["session_id"],),
        )


@pytest.mark.parametrize("direction", ["promote", "downgrade"])
def test_same_source_id_cannot_rotate_operational_and_physical_semantics(
    h, metered_user, direction
):
    op_key, operational, item = material(metered_user)
    physical_key, physical = source_registration(metered_user, "physical_release", 0)
    old, new = (operational, physical) if direction == "promote" else (physical, operational)
    _, token = register(h, old)
    new["registration"].update(source_id=old["registration"]["source_id"], revision=2)
    with h.db.uow() as u, pytest.raises(Problem, match="ReleaseCapabilityChanged"):
        u.release_authority.register(new, hashlib.sha256(uuid4().hex.encode()).hexdigest(), 1)
    with h.db.uow() as u:
        original = u.release_authority.authenticate(hashlib.sha256(token.encode()).hexdigest())
        assert original["revision"] == 1 and original["body"] == old
    assert op_key and physical_key and item


def test_operational_intake_never_changes_existing_reservations_credit_or_settlements(
    h, metered_user
):
    tables = (
        "control.reservations",
        "control.credit_holds",
        "control.credit_postings",
        "control.serving_reservations",
        "control.ledger",
        "control.serving_settlements",
    )

    def state():
        return {
            table: query(h, f"SELECT to_jsonb(t) AS row FROM {table} t ORDER BY to_jsonb(t)::text")
            for table in tables
        }

    before = state()
    key, registered, item = material(metered_user)
    _, token = register(h, registered)
    assert append(h, registered, key, token, item)["decision"] == "Accepted"
    assert state() == before
    with h.db.uow() as u:
        rows = u.release_authority.current(metered_user["group"], lock=True)
    assert rows[0]["source"]["profile"] == "operational-release-v1"
    assert rows[0]["capability"] != "physical_release"
    assessment = release_candidate_assessment(
        metered_user["group"],
        {"id": uuid4(), "body": {"report_hash": "0" * 64}},
        {},
        {"source_id": str(uuid4()), "ranks": [{"rank": 0}, {"rank": 1}]},
        {},
        [],
        rows,
        now=metered_user["now"],
        accepted_profiles={k: frozenset({v}) for k, v in PROFILES.items()},
    )
    assert assessment["state"] == "Ineligible"
    assert "ReleaseFactScopeInvalid" in assessment["reason_codes"]
    assert assessment["release_projection"] is None
    assert state() == before
