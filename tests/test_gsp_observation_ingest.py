"""Actual API/new /tmp PostgreSQL, crypto/outbox/archive; GPU facts are MODELS."""

# ruff: noqa: F811
from concurrent.futures import ThreadPoolExecutor
from copy import deepcopy
from uuid import uuid4

import pytest
from conftest import query
from gpu_platform.adapters.observation_archive_store import LocalObservationArchive
from gpu_platform_agent.observation_outbox import ObservationOutbox
from gpu_platform_evidence import canonical, digest
from gpu_platform_evidence.observation import DOMAIN, signed
from test_gsp_observation import diagnostics, rechain
from test_observation_archive import change, export, verify
from test_observation_archive_outbox import ArchiveRemote
from test_observation_ingest import admin, append, batches, obs  # noqa: F401
from test_observation_outbox import put
from test_observation_review import policy, revoke
from test_user_serving_observations import (  # noqa: F401
    accounting_state,
    create_link,
    metered_user,
    observed,
)


def test_six_step_out_of_order_raw_head_receipts_immutable_and_no_accounting(h, obs, submit):
    from gpu_platform.application.scheduler import Scheduler
    from test_credit_execution import setup
    from test_quota_accounting import prepared

    setup(h)
    attempt = prepared(h, submit, "gsp-diagnostic-credit")
    assert Scheduler(h.db.uow, h.runtime).admit(attempt)
    before = {
        t: query(h, f"SELECT * FROM control.{t}")
        for t in ("ledger", "credit_holds", "reservations", "quota_buckets")
    }
    assert before["credit_holds"][0]["initial_microcredits"] > 0
    rows, *_ = diagnostics(obs[1])
    with ThreadPoolExecutor(max_workers=8) as pool:
        results = list(pool.map(lambda _: append(h, obs, rows[3]), range(8)))
    assert all(r.status_code == 200 for r in results)
    assert all(r.json() == results[0].json() for r in results)
    gap = results[0].json()
    assert gap["decision"] == "Gap" and gap["head_sequence"] == 0
    for i in (0, 1, 2, 4, 5):
        r = append(h, obs, rows[i])
        assert r.status_code == 200, r.text
        assert r.json()["decision"] == "Accepted"
    assert r.json()["head_sequence"] == 6
    assert append(h, obs, rows[3]).json() == gap
    retained = query(h, "SELECT raw FROM control.observation_batches ORDER BY sequence")
    assert [bytes(r["raw"]) for r in retained] == [canonical(row) for row in rows]
    session = query(h, "SELECT * FROM control.observation_sessions")[0]
    assert session["head_sequence"] == 6 and session["phase"] == "Closed"
    assert not session["conflict"]
    assert before == {t: query(h, f"SELECT * FROM control.{t}") for t in before}


@pytest.mark.parametrize("first_schema", ["nri", "gsp"])
@pytest.mark.parametrize("first_sequence", [1, 2])
def test_protocol_mixing_is_immutable_conflict_even_before_first_head(
    h, obs, first_schema, first_sequence
):
    rows, *_ = diagnostics(obs[1])
    old = batches(obs[1])
    for row in old:
        row["session_id"] = rows[0]["session_id"]
    rechain(old)
    first, other = (old, rows) if first_schema == "nri" else (rows, old)
    initial = append(h, obs, first[first_sequence - 1])
    assert initial.status_code == 200, initial.text
    incoming = other[2] if first_sequence == 1 else other[0]
    r = append(h, obs, incoming)
    assert r.status_code == 200 and r.json()["decision"] == "Conflict", r.text
    assert append(h, obs, first[first_sequence - 1]).json() == initial.json()
    assert query(h, "SELECT count(*) n FROM control.observation_batches")[0]["n"] == 2
    assert query(h, "SELECT conflict FROM control.observation_sessions")[0]["conflict"]


def test_reordered_valid_signed_records_are_retained_as_conflict_not_current_raw(h, obs):
    rows, *_ = diagnostics(obs[1])
    changed = rechain([deepcopy(rows[0]), deepcopy(rows[3])])
    assert append(h, obs, changed[0]).json()["decision"] == "Accepted"
    result = append(h, obs, changed[1])
    assert result.status_code == 200 and result.json()["decision"] == "Conflict"
    assert result.json()["head_sequence"] == 1


def test_nested_signature_failure_is_422_not_unhandled_server_error(h, obs):
    from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey

    rows, *_ = diagnostics(obs[1])
    envelope = signed(obs[0], obs[1], rows[0])
    envelope["body"]["batch"]["projection"][0]["record"]["signature"] = "0" * 128
    envelope["body"]["batch_hash"] = digest(envelope["body"]["batch"])
    envelope["signature"] = (
        Ed25519PrivateKey.from_private_bytes(bytes.fromhex(obs[0]))
        .sign(DOMAIN + canonical(envelope["body"]))
        .hex()
    )
    r = h.client.post(
        "/internal/v1/observation-batches",
        json=envelope,
        headers={"Authorization": "Bearer " + obs[2]},
    )
    assert r.status_code == 422, r.text
    assert query(h, "SELECT count(*) n FROM control.observation_batches")[0]["n"] == 0


def test_lost_HTTP_receipt_reopen_without_signer_looks_up_exact_bytes_and_archive(h, obs, tmp_path):
    rows, *_ = diagnostics(obs[1])
    store = LocalObservationArchive(tmp_path / "archive", str(uuid4()))
    h.db.archive_store = store
    remote = ArchiveRemote(h, obs)
    original = remote.append_batch
    calls = []

    def lost(envelope):
        calls.append(envelope)
        original(envelope)
        raise OSError("TEST response lost AFTER central commit")

    box = ObservationOutbox(tmp_path / "outbox", obs[1], obs[0])
    for row in rows:
        put(box, row)
    remote.append_batch = lost
    with pytest.raises(OSError):
        box.flush(remote, verify_archives=True)
    assert len(calls) == 1 and box.status()["acknowledged"] == 0
    box.close()
    remote.append_batch = original
    box = ObservationOutbox(tmp_path / "outbox", obs[1], existing_only=True)
    try:
        assert box.private_key is None
        assert box.flush(remote, verify_archives=True)["acknowledged"] == 6
        # Hot read-back does not invent an ArchiveVerified durable witness.
        assert box.c.execute("SELECT count(*) FROM archive_witnesses").fetchone()[0] == 0
        assert verify(h, (obs, rows, store), 4)["state"] == "ArchiveVerified"
        assert box.flush(remote)["delivered"] == 0
        assert box.flush(remote, verify_archives=True)["delivered"] == 0
        with pytest.raises(ValueError, match="InvalidReadyPrefix"):
            box.synchronized_prefix_current(remote, rows[0]["session_id"], 2, digest(rows[1]))
        assert box.c.execute("SELECT count(*) FROM archive_witnesses").fetchone()[0] == 1
        revoke(h, obs)
        assert append(h, obs, rows[0]).status_code == 401
        # No fresh source/key is enrolled to overcome revocation.
        assert query(h, "SELECT count(*) n FROM control.observation_sources")[0]["n"] == 1
    finally:
        box.close()


def test_diagnostic_archive_verify_and_cold_export_preserve_original_signed_record(
    h, obs, tmp_path
):
    rows, *_ = diagnostics(obs[1], mode="free-copies", reason="Gap")
    store = LocalObservationArchive(tmp_path / "archive", str(uuid4()))
    h.db.archive_store = store
    for row in rows:
        r = append(h, obs, row)
        assert r.status_code == 200, r.text
    archived = (obs, rows, store)
    original = export(h, archived, 4).json()
    assert policy(h, obs).status_code == 200
    revoke(h, obs)
    query(
        h,
        "UPDATE control.observation_sessions SET received_at=clock_timestamp()-interval '2 days' RETURNING id",
    )
    assert verify(h, archived, 4)["state"] == "ArchiveVerified"
    r = change(h, archived, "purge", 4, key="gsp-purge")
    assert r.status_code == 200 and r.json()["state"] == "RawPurged", r.text
    assert export(h, archived, 4).json() == original
    assert (
        original["envelope"]["body"]["batch"]["projection"][0]["record"]
        == rows[3]["projection"][0]["record"]
    )


def test_accepted_GSP_raw_is_not_NRI_user_LWS_runtime_ready_or_a_settlement(h, observed):
    observer = observed["observer"]
    rows, *_ = diagnostics(observer[1])
    for row in rows[:4]:
        result = append(h, observer, row)
        assert result.status_code == 200 and result.json()["decision"] == "Accepted", result.text
    before = accounting_state(h)
    values = {**observed["values"], "session_id": rows[0]["session_id"], "sequence": 4}
    result = create_link(h, observed, values, key="not-a-runtime-callback")
    assert result.status_code == 409, result.text
    assert query(h, "SELECT count(*) n FROM control.serving_observation_links")[0]["n"] == 0
    assert accounting_state(h) == before
