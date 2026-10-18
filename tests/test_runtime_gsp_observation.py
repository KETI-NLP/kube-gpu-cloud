"""Full real signed original S1/SQLite; kernel/sensors explicit TEST-only IO."""

# ruff: noqa: F811

import hashlib
import json
import os
from copy import deepcopy

import pytest
from gpu_platform_agent.observation_outbox import ObservationOutbox
from gpu_platform_agent.runtime_gsp_observation import OriginalGSPObservationPublisher
from gpu_platform_agent.runtime_gsp_raw import GSPRawRejected
from test_observation_archive_outbox import ArchiveRemote
from test_observation_ingest import admin, batches, registration
from test_observation_outbox import put
from test_runtime_gsp_raw import (  # noqa: F401
    begin_ready,
    coverage,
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
    projection,
    raw,
    setup,
    target,
)


def box_for(raw, tmp_path):
    key, reg = registration()
    reg["registration"]["scope"] = {
        name: raw[0].journal.binding[name] for name in ("cluster_uid", "node_uid", "boot_id")
    }
    reg["pod_uids"] = [raw[0].target.pod_uid]
    return ObservationOutbox(tmp_path / "outbox", reg, key)


@pytest.mark.parametrize("mode", ["allocation-request", "free-copies"])
def test_original_S1_commit_incremental_copy_lost_response_exact_replay_and_no_resampling(
    raw, tmp_path, monkeypatch, mode
):
    recorder = raw[0]
    box = box_for(raw, tmp_path)
    try:
        publisher = OriginalGSPObservationPublisher(recorder, box)
        assert publisher.copy()["retained"] == 0
        sid = begin_ready(raw, mode)
        assert publisher.copy()["retained"] == 2
        recorder.retain(
            mode,
            lambda: (projection(mode), coverage()),
            expected_head=recorder.journal.state()["head"],
        )
        original = box.append
        delivered = []

        def uncertain(record):
            original(record)
            if record["body"]["sequence"] == 4:
                delivered.append(True)
                raise OSError("TEST local copy response lost AFTER COMMIT")

        monkeypatch.setattr(box, "append", uncertain)
        with pytest.raises(GSPRawRejected):
            publisher.copy()
        assert delivered == [True]
        saved = box.c.execute("SELECT raw,envelope FROM batches ORDER BY seq").fetchall()
        monkeypatch.setattr(box, "append", original)
        # Historical source copying does NOT invoke a kernel/current reader.
        monkeypatch.setattr(recorder, "_current", lambda: pytest.fail("no sampling authority"))
        assert publisher.copy() == dict(sessions=1, retained=4, physical_authority=False)
        assert saved == box.c.execute("SELECT raw,envelope FROM batches ORDER BY seq").fetchall()
        native = [
            r
            for r in recorder.journal.bundle()["records"]
            if r["body"]["kind"].startswith("GSPDiagnostic")
        ]
        projected = [json.loads(row[0])["projection"][0]["record"] for row in saved]
        assert projected == native
        assert box.c.execute("SELECT DISTINCT session FROM batches").fetchall() == [(sid,)]
    finally:
        box.close()


@pytest.mark.parametrize("fault", ["registration", "fork", "owner-journal", "local-prefix"])
def test_identity_or_prefix_change_rejected_before_copy_and_retains_all_original_bytes(
    raw, tmp_path, monkeypatch, fault
):
    recorder = raw[0]
    box = box_for(raw, tmp_path)
    try:
        publisher = OriginalGSPObservationPublisher(recorder, box)
        sid = begin_ready(raw)
        if fault == "local-prefix":
            other = batches(box.registered)[0]
            other["session_id"] = sid
            put(box, other)
        else:
            publisher.copy()
        saved = box.c.execute("SELECT * FROM batches").fetchall()
        with monkeypatch.context() as patch:
            if fault == "registration":
                box.registered = deepcopy(box.registered)
                box.registered["registration"]["revision"] += 1
            elif fault == "fork":
                patch.setattr(os, "getpid", lambda: publisher.pid + 1)
            elif fault == "owner-journal":
                patch.setattr(recorder.authority, "journal", object())
            with pytest.raises(GSPRawRejected):
                publisher.copy()
            assert box.c.execute("SELECT * FROM batches").fetchall() == saved
    finally:
        box.close()


def test_same_original_S1_through_existing_observer_API_receipts_and_unsigned_restart(
    raw, h, tmp_path
):
    from conftest import query

    recorder = raw[0]
    box = box_for(raw, tmp_path)
    token = "TEST-gsp-observer-token"
    source = dict(
        project_id=h.project,
        registration=box.registered,
        token_hash=hashlib.sha256(token.encode()).hexdigest(),
        reason="TEST original S1 relay",
    )
    response = h.client.post("/api/v1/observation-sources", json=source, headers=admin(h))
    assert response.status_code == 200, response.text
    obs = box.private_key, box.registered, token, source
    # Existing endpoint, no archive opt-in for a server without a store.
    remote = ArchiveRemote(h, obs)
    publisher = OriginalGSPObservationPublisher(recorder, box)
    try:
        begin_ready(raw)
        recorder.retain(
            "allocation-request",
            lambda: (projection(), coverage()),
            expected_head=recorder.journal.state()["head"],
        )
        recorder.end(
            "allocation-request",
            reason="Planned",
            resources_closed=True,
            links=coverage(),
            expected_head=recorder.journal.state()["head"],
        )
        recorder.cleanup(
            "allocation-request",
            resources_closed=True,
            expected_head=recorder.journal.state()["head"],
        )
        assert publisher.copy()["retained"] == 6
        assert box.flush(remote)["acknowledged"] == 6
        native = [
            r
            for r in recorder.journal.bundle()["records"]
            if r["body"]["kind"].startswith("GSPDiagnostic")
        ]
        central = query(h, "SELECT raw FROM control.observation_batches ORDER BY sequence")
        assert [json.loads(bytes(r["raw"]))["projection"][0]["record"] for r in central] == native
        reg = deepcopy(box.registered)
    finally:
        box.close()
    # No native journal/key/owner is reconstructed or sampled on restart.
    reopened = ObservationOutbox(tmp_path / "outbox", reg, existing_only=True)
    try:
        remote.append_batch = lambda _: pytest.fail("lookup existing receipt, do not re-upload")
        assert reopened.flush(remote)["delivered"] == 0
        assert reopened.status()["acknowledged"] == 6 and reopened.private_key is None
    finally:
        reopened.close()
