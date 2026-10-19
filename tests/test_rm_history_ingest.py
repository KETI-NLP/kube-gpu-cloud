"""Actual API/fresh /tmp PostgreSQL/outbox/archive. Native GPU data is TEST only."""

# ruff: noqa: F811
from concurrent.futures import ThreadPoolExecutor
from copy import deepcopy
from uuid import uuid4

import pytest
from conftest import query
from gpu_platform.adapters.observation_archive_store import LocalObservationArchive
from gpu_platform_agent.observation_outbox import ObservationOutbox
from gpu_platform_evidence import canonical, gsp_observation
from test_gsp_observation import rechain
from test_observation_archive import export, verify
from test_observation_archive_outbox import ArchiveRemote
from test_observation_ingest import append, obs  # noqa: F401
from test_observation_outbox import put
from test_observation_review import revoke
from test_rm_history_transport import history


def test_out_of_order_chunk_head_concurrent_duplicates_immutable_receipts_no_accounting(
    h, obs, submit
):
    from gpu_platform.application.scheduler import Scheduler
    from test_credit_execution import setup
    from test_quota_accounting import prepared

    setup(h)
    attempt = prepared(h, submit, "history-chunk-credit")
    assert Scheduler(h.db.uow, h.runtime).admit(attempt)
    before = {
        t: query(h, f"SELECT * FROM control.{t}")
        for t in ("ledger", "credit_holds", "reservations", "quota_buckets")
    }
    assert before["credit_holds"][0]["initial_microcredits"] > 0
    rows, *_ = history(obs[1])
    with ThreadPoolExecutor(max_workers=4) as pool:
        results = list(pool.map(lambda _: append(h, obs, rows[5]), range(4)))
    assert all(r.status_code == 200 and r.json() == results[0].json() for r in results)
    gap = results[0].json()
    assert gap["decision"] == "Gap" and gap["head_sequence"] == 0
    for i, row in enumerate(rows):
        if i == 5:
            continue
        result = append(h, obs, row)
        assert result.status_code == 200 and result.json()["decision"] == "Accepted", result.text
    assert result.json()["head_sequence"] == len(rows)
    assert append(h, obs, rows[5]).json() == gap
    retained = query(h, "SELECT raw FROM control.observation_batches ORDER BY sequence")
    assert [bytes(row["raw"]) for row in retained] == [canonical(row) for row in rows]
    session = query(h, "SELECT * FROM control.observation_sessions")[0]
    assert session["phase"] == "Closed" and not session["conflict"]
    assert before == {t: query(h, f"SELECT * FROM control.{t}") for t in before}


def test_partial_chunk_ACK_does_not_close_or_supply_Raw_and_revocation_stops_next_chunk(h, obs):
    rows, *_ = history(obs[1])
    for row in rows[:4]:
        result = append(h, obs, row)
        assert result.status_code == 200 and result.json()["decision"] == "Accepted", result.text
        assert result.json()["accounting_eligible"] is False
    session = query(h, "SELECT * FROM control.observation_sessions")[0]
    assert session["head_sequence"] == 4 and session["phase"] == "Observing"
    assert "raw" not in gsp_observation.prefix(rows[:4], obs[1])
    revoke(h, obs)
    assert append(h, obs, rows[4]).status_code == 401
    assert query(h, "SELECT count(*) n FROM control.observation_sources")[0]["n"] == 1
    assert query(h, "SELECT count(*) n FROM control.observation_batches")[0]["n"] == 4


@pytest.mark.parametrize("fault", ["missing", "reorder", "early-end"])
def test_valid_outer_signatures_do_not_hide_invalid_chunk_prefix_or_rewrite_old_ACK(h, obs, fault):
    rows, *_ = history(obs[1])
    if fault == "missing":
        del rows[4]
    elif fault == "reorder":
        rows[3], rows[4] = rows[4], rows[3]
    else:
        rows[4] = deepcopy(rows[-2])
    rechain(rows)
    receipts = []
    for row in rows:
        result = append(h, obs, row)
        assert result.status_code == 200, result.text
        receipts.append(result.json())
        if result.json()["decision"] == "Conflict":
            break
    assert receipts[-1]["decision"] == "Conflict"
    assert append(h, obs, rows[0]).json() == receipts[0]
    assert query(h, "SELECT conflict FROM control.observation_sessions")[0]["conflict"]


def test_lost_fragment_HTTP_ACK_unsigned_outbox_restart_and_archive_replay_exact_native_signature(
    h, obs, tmp_path
):
    rows, bundle, _ = history(obs[1])
    store = LocalObservationArchive(tmp_path / "archive", str(uuid4()))
    h.db.archive_store = store
    remote = ArchiveRemote(h, obs)
    original = remote.append_batch
    box = ObservationOutbox(tmp_path / "outbox", obs[1], obs[0])
    for row in rows:
        put(box, row)
    calls = []

    def lost(envelope):
        calls.append(envelope)
        result = original(envelope)
        if envelope["body"]["batch"]["sequence"] == 4:
            raise OSError("TEST lost fragment ACK after central commit")
        return result

    remote.append_batch = lost
    try:
        with pytest.raises(OSError):
            box.flush(remote, verify_archives=True)
        assert box.status()["acknowledged"] == 3 and len(calls) == 4
        saved = box.c.execute("SELECT envelope FROM batches ORDER BY seq").fetchall()
    finally:
        box.close()
    remote.append_batch = original
    box = ObservationOutbox(tmp_path / "outbox", obs[1], existing_only=True)
    try:
        assert box.private_key is None
        assert box.flush(remote, verify_archives=True)["acknowledged"] == len(rows)
        assert box.c.execute("SELECT envelope FROM batches ORDER BY seq").fetchall() == saved
        archived = (obs, rows, store)
        assert verify(h, archived, 4)["state"] == "ArchiveVerified"
        remote.append_batch = lambda _: pytest.fail("look up immutable existing receipt")
        assert box.flush(remote, verify_archives=True)["delivered"] == 0
        # Archive-aware reads reconstruct original record; no new signature.
        first = export(h, archived, 4).json()
        assert first["envelope"]["body"]["batch"] == rows[3]
        current = [
            export(h, archived, i + 1).json()["envelope"]["body"]["batch"] for i in range(len(rows))
        ]
        assert (
            gsp_observation.prefix(current, obs[1])["raw"]
            == bundle["records"][3]["body"]["payload"]
        )
    finally:
        box.close()
