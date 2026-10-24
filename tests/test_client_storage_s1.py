"""Original signed S1/SQLite; native/cgroup/actor inputs are explicit TEST only."""

# ruff: noqa: F401,F811
from copy import deepcopy
from uuid import uuid4

import pytest
import test_runtime_gsp_raw as fixtures
from client_storage_fixtures import material
from gpu_platform_agent import rm_client_storage_decode as decoder
from gpu_platform_agent import runtime_rm_history_capture as live
from gpu_platform_agent.runtime_gsp_raw import GSPRawRejected
from gpu_platform_evidence import runtime_gsp_diagnostic as wire
from test_joint_history_transport import coverage
from test_runtime_gsp_raw import (
    elf,
    gpu_setup,
    handler_setup,
    head,
    image_native,
    inputs,
    installed,
    native_os,
    native_setup,
    prepared,
    raw,
    setup,
    target,
)

MODE = wire.CLIENT_STORAGE_MODE
pytestmark = pytest.mark.parametrize("installed", [False, fixtures.fixture.c.V2], indirect=True)


def ready(raw):
    journal = raw[0]
    journal.begin(MODE, str(uuid4()), expected_head=journal.journal.state()["head"])
    journal.ready(MODE, coverage(MODE), expected_head=journal.journal.state()["head"])
    return journal, journal.dispatch_scope(mode=MODE)


def test_same_original_S1_scope_COMMIT_before_parse_never_registers_live_capture(raw, monkeypatch):
    journal, scope = ready(raw)
    projection, reads = material(scope), []
    assert (
        scope.source_uid
        == journal.journal.state()["gpu_allocation_open"]["registered"]["registration"]["source_id"]
    )

    def read():
        assert "read" in journal._entry(MODE) and "raw" not in journal._entry(MODE)
        reads.append(1)
        return projection, coverage(MODE)

    retained = journal.retain(MODE, read, expected_head=journal.journal.state()["head"])
    assert reads == [1] and journal._entry(MODE)["raw"] == retained
    original = journal.journal.bundle()
    value = decoder.decode(
        dict(projection, frames=wire.decode_frames(MODE, retained["frames"])),
        scope,
        current=lambda: journal.dispatch_scope(mode=MODE),
    )
    assert value.storage[0].original_Root is value.original.original.roots[0]
    assert all(retained[name] is False for name in wire.FALSE.split())
    assert not value.physical_authority and not value.accounting_eligible
    assert live.PROFILES[live.CLIENT_STORAGE_PROFILE] == MODE
    assert MODE not in live.PROFILES
    with pytest.raises(GSPRawRejected):
        live.OriginalRMHistoryCapture(raw[1], profile=MODE)
    assert journal.journal.bundle() == original
    journal.end(
        MODE,
        reason="Planned",
        resources_closed=True,
        links=coverage(MODE),
        expected_head=journal.journal.state()["head"],
    )
    assert not journal.journal.state()["accounting_eligible"]


def test_Raw_COMMIT_response_loss_replays_same_bytes_no_second_sensor_or_new_signature(
    raw, monkeypatch
):
    journal, scope = ready(raw)
    projection, reads = material(scope), []
    append = journal.journal.append

    def lost(kind, *args):
        value = append(kind, *args)
        if kind == "GSPDiagnosticRaw":
            raise OSError("TEST lost COMMIT response")
        return value

    def read():
        reads.append(1)
        return projection, coverage(MODE)

    monkeypatch.setattr(journal.journal, "append", lost)
    old_head = journal.journal.state()["head"]
    with pytest.raises(GSPRawRejected):
        journal.retain(MODE, read, expected_head=old_head)
    before = journal.journal.bundle()
    value = journal.retain(MODE, read, expected_head=old_head)
    assert wire.decode_frames(MODE, value["frames"]) == projection["frames"] and reads == [1]
    assert journal.journal.bundle() == before


@pytest.mark.parametrize("fault", ["semantic-tail", "miss", "unstable", "current"])
def test_Gap_or_scope_loss_keeps_original_signed_Raw_and_never_reinterprets(
    raw, monkeypatch, fault
):
    journal, scope = ready(raw)
    projection = material(scope)
    links, reads = coverage(MODE), []
    lost = False
    original_current = journal._current

    def current():
        if lost:
            raise ValueError("TEST source permission lost")
        original_current()

    monkeypatch.setattr(journal, "_current", current)
    if fault == "semantic-tail":
        frames = list(projection["frames"])
        frames[-1] = frames[-1][:-1] + b"\x01"
        projection["frames"] = tuple(frames)
    elif fault == "miss":
        links[41]["kernel_probe_missed"] = 1
    elif fault == "unstable":
        projection["status"]["stable"] = False

    def read():
        nonlocal lost
        reads.append(1)
        lost = fault == "current"
        return projection, links

    if fault == "semantic-tail":
        result = journal.retain(MODE, read, expected_head=journal.journal.state()["head"])
        with pytest.raises(ValueError):
            decoder.decode(
                dict(projection, frames=wire.decode_frames(MODE, result["frames"])),
                scope,
                current=lambda: scope,
            )
        journal.end(
            MODE,
            reason="Gap",
            resources_closed=False,
            links=links,
            expected_head=journal.journal.state()["head"],
        )
    else:
        with pytest.raises(GSPRawRejected):
            journal.retain(MODE, read, expected_head=journal.journal.state()["head"])
    entry = deepcopy(journal._entry(MODE))
    assert wire.decode_frames(MODE, entry["raw"]["frames"]) == projection["frames"]
    assert entry["end"]["reason"] == ("ScopeLost" if fault == "current" else "Gap")
    before = journal.journal.bundle()
    lost = False
    with pytest.raises(GSPRawRejected):
        journal.retain(MODE, read, expected_head=journal.journal.state()["head"])
    assert reads == [1] and journal.journal.bundle() == before and journal._entry(MODE) == entry


def test_same_original_S1_publisher_API_archive_head_ACK_keyless_recovery_preserves_Credit(
    raw, h, submit, tmp_path, monkeypatch
):
    from conftest import query
    from gpu_platform.adapters.observation_archive_store import LocalObservationArchive
    from gpu_platform.application.scheduler import Scheduler
    from gpu_platform_agent.observation_outbox import ObservationOutbox
    from gpu_platform_agent.runtime_gsp_observation import (
        OriginalGSPObservationPublisher,
        projection_rows,
    )
    from gpu_platform_evidence import digest, gsp_observation
    from test_credit_execution import setup as credit_setup
    from test_native_process_observation_delivery import register
    from test_observation_archive import export, verify
    from test_observation_archive_outbox import ArchiveRemote
    from test_quota_accounting import prepared as credit_prepared
    from test_runtime_gsp_observation import box_for

    journal, scope = ready(raw)
    projection = material(scope)
    box = box_for(raw, tmp_path)
    publisher = OriginalGSPObservationPublisher(journal, box)
    publisher.bind(
        dict(server="http://127.0.0.1", ca_sha256=None),
        expected_head=journal.journal.state()["head"],
    )
    retained = journal.retain(
        MODE, lambda: (projection, coverage(MODE)), expected_head=journal.journal.state()["head"]
    )
    journal.end(
        MODE,
        reason="Planned",
        resources_closed=True,
        links=coverage(MODE),
        expected_head=journal.journal.state()["head"],
    )
    journal.cleanup(MODE, resources_closed=True, expected_head=journal.journal.state()["head"])
    bundle = journal.journal.bundle()
    original = next(r for r in bundle["records"] if r["body"]["kind"] == "GSPDiagnosticRaw")
    rows = projection_rows(bundle, journal.target.pod_uid, box.registered)[scope.capture_epoch]
    assert gsp_observation.prefix(rows, box.registered)["raw"] == retained
    raw_rows = [
        r["sequence"]
        for r in rows
        if r["projection"][0].get("record_fragment", {}).get("record_sha256") == digest(original)
    ]
    assert len(raw_rows) > 2
    middle = raw_rows[len(raw_rows) // 2]
    obs = register(h, dict(box=box), "TEST-storage-observer")
    credit_setup(h)
    assert Scheduler(h.db.uow, h.runtime).admit(credit_prepared(h, submit, "storage-S1-credit"))
    tables = ("ledger", "credit_holds", "reservations", "quota_buckets")
    before = {name: query(h, f"SELECT * FROM control.{name} ORDER BY 1") for name in tables}
    assert before["credit_holds"][0]["initial_microcredits"] > 0
    store = LocalObservationArchive(tmp_path / "archive", str(uuid4()))
    h.db.archive_store = store
    remote = ArchiveRemote(h, obs)
    assert publisher.copy()["sessions"] == 1
    saved = box.c.execute("SELECT raw,envelope FROM batches ORDER BY seq").fetchall()
    append, sent = remote.append_batch, []

    def lost(envelope):
        result = append(envelope)
        seq = envelope["body"]["batch"]["sequence"]
        sent.append(seq)
        if seq == middle:
            raise OSError("TEST same original41 middle Raw COMMIT reply lost")
        return result

    directory, registration = box.directory, deepcopy(box.registered)
    try:
        monkeypatch.setattr(remote, "append_batch", lost)
        with pytest.raises(OSError):
            box.flush(remote, verify_archives=True)
        assert box.status()["acknowledged"] == middle - 1
        assert sent == list(range(1, middle + 1))
        assert "raw" not in gsp_observation.prefix(rows[:middle], registration)
    finally:
        box.close()
    monkeypatch.setattr(journal, "_current", lambda: pytest.fail("no new sensor admission"))
    monkeypatch.setattr(remote, "append_batch", append)
    box = ObservationOutbox(directory, registration, existing_only=True)
    try:
        assert box.private_key is None
        assert box.flush(remote, verify_archives=True)["acknowledged"] == len(rows)
        assert box.c.execute("SELECT raw,envelope FROM batches ORDER BY seq").fetchall() == saved
        archived = (obs, rows, store)
        restored = []
        for index in range(1, len(rows) + 1):
            assert verify(h, archived, index)["state"] == "ArchiveVerified"
            response = export(h, archived, index)
            assert response.status_code == 200
            restored.append(response.json()["envelope"]["body"]["batch"])
        assert (
            restored == rows and gsp_observation.prefix(restored, registration)["raw"] == retained
        )
        assert wire.decode_frames(MODE, retained["frames"]) == projection["frames"]
        assert journal.journal.bundle() == bundle
        assert before == {
            name: query(h, f"SELECT * FROM control.{name} ORDER BY 1") for name in tables
        }
    finally:
        box.close()
