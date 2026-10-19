"""Real original signed S1/SQLite; owner/kernel/current ports are TEST fixtures."""

# ruff: noqa: F811
import json
from pathlib import Path
from uuid import uuid4

import pytest
from gpu_platform_agent import runtime_bootstrap as bootstrap
from gpu_platform_agent.runtime_gsp_observation import OriginalGSPObservationPublisher
from gpu_platform_agent.runtime_gsp_raw import GSPRawRejected
from gpu_platform_agent.runtime_gsp_recovery import RuntimeGSPRawRecovery
from gpu_platform_evidence import gsp_observation
from gpu_platform_evidence import runtime_gsp_diagnostic as contract
from test_rm_dispatch_history import VM, alloc, free
from test_runtime_gsp_observation import box_for
from test_runtime_gsp_raw import (  # noqa: F401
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
from test_runtime_gsp_recovery import bind, original, release  # noqa: F401

MODE = contract.HISTORY_MODE


def coverage():
    return [
        dict(
            kind="completion",
            link_id=801,
            program_id=901,
            program_tag="a" * 16,
            kernel_probe_missed=0,
            BPF_recursion_missed=0,
        )
    ]


def begin(recorder):
    recorder.begin(MODE, str(uuid4()), expected_head=recorder.journal.state()["head"])
    scope = recorder.dispatch_scope()
    recorder.ready(MODE, coverage(), expected_head=recorder.journal.state()["head"])
    return scope


def projection(scope):
    vm = VM(scope)
    vm.event(alloc(obj=11))
    vm.event(free(11), command=0x29)
    assert vm.seal() == 1
    return vm.projection(), coverage()


def finish(recorder):
    recorder.end(
        MODE,
        reason="Planned",
        resources_closed=True,
        links=coverage(),
        expected_head=recorder.journal.state()["head"],
    )
    recorder.cleanup(MODE, resources_closed=True, expected_head=recorder.journal.state()["head"])


def test_original_scope_from_same_S1_and_full_raw_before_decode_survives_exact_retry(raw):
    recorder = raw[0]
    scope = begin(recorder)
    state = recorder.journal.state()
    opened = state["gpu_allocation_open"]
    source = opened["registered"]["registration"]
    assert scope.source_uid == source["source_id"] and scope.source_revision == source["revision"]
    assert scope.execution_uid == opened["snapshot"]["allocation"]["attempt_id"]
    assert scope.group_id == opened["cgroup"]["inode"]
    assert scope.level == state["gpu_driver_capture_ready"]["capture"]["ancestor_level"]
    calls = []

    def sample():
        assert "read" in recorder.journal.state()["gsp_diagnostics"][MODE]
        calls.append(1)
        return projection(scope)

    old_head = recorder.journal.state()["head"]
    value = recorder.retain(MODE, sample, expected_head=old_head)
    bundle = recorder.journal.bundle()
    assert len(bytes.fromhex(value["frames"][1])) == 65536
    assert recorder.retain(MODE, sample, expected_head=old_head) == value and calls == [1]
    assert recorder.journal.bundle() == bundle
    assert all(value[name] is False for name in contract.FALSE.split())
    finish(recorder)


@pytest.mark.parametrize(
    "phase,committed",
    [
        ("GSPDiagnosticRead", False),
        ("GSPDiagnosticRead", True),
        ("GSPDiagnosticRaw", False),
        ("GSPDiagnosticRaw", True),
    ],
)
def test_large_Raw_and_intent_commit_response_loss_never_resamples(
    raw, monkeypatch, phase, committed
):
    recorder = raw[0]
    scope = begin(recorder)
    append, calls = recorder.journal.append, []

    def lost(kind, *args):
        if kind == phase:
            if committed:
                append(kind, *args)
            raise OSError("TEST ambiguous commit; do not resample")
        return append(kind, *args)

    def sample():
        calls.append(1)
        return projection(scope)

    monkeypatch.setattr(recorder.journal, "append", lost)
    old = recorder.journal.state()["head"]
    with pytest.raises(GSPRawRejected):
        recorder.retain(MODE, sample, expected_head=old)
    saved = recorder.journal.bundle()
    if phase == "GSPDiagnosticRaw" and committed:
        value = recorder.retain(MODE, sample, expected_head=old)
        assert len(value["frames"][1]) == 131072
    else:
        with pytest.raises(GSPRawRejected):
            recorder.retain(MODE, sample, expected_head=old)
    assert calls == ([] if phase == "GSPDiagnosticRead" else [1])
    assert recorder.journal.bundle() == saved


def test_partial_outbox_commit_replays_same_chunks_without_sampling_or_resigning_native(
    raw, tmp_path, monkeypatch
):
    recorder = raw[0]
    box = box_for(raw, tmp_path)
    try:
        publisher = OriginalGSPObservationPublisher(recorder, box)
        scope = begin(recorder)
        recorder.retain(
            MODE, lambda: projection(scope), expected_head=recorder.journal.state()["head"]
        )
        finish(recorder)
        append = box.append

        def lost(record):
            append(record)
            if record["body"]["sequence"] == 4:
                raise OSError("TEST response lost after first fragment commit")

        monkeypatch.setattr(box, "append", lost)
        with pytest.raises(GSPRawRejected):
            publisher.copy()
        saved = box.c.execute("SELECT raw,envelope FROM batches ORDER BY seq").fetchall()
        assert len(saved) == 4
        monkeypatch.setattr(box, "append", append)
        monkeypatch.setattr(
            recorder, "_current", lambda: pytest.fail("historical copy must not sample")
        )
        count = publisher.copy()["retained"]
        assert 6 < count <= 29
        assert (
            saved
            == box.c.execute("SELECT raw,envelope FROM batches ORDER BY seq LIMIT 4").fetchall()
        )
        rows = [json.loads(row[0]) for row in box.c.execute("SELECT raw FROM batches ORDER BY seq")]
        assert gsp_observation.prefix(rows, box.registered)["cleanup"]["resources_closed"]
        assert publisher.copy()["retained"] == count
    finally:
        box.close()


def test_owner_loss_recovers_original_large_signed_Raw_no_native_key_runtime_or_retrofit(
    original, monkeypatch
):
    s = original
    bind(s)
    scope = begin(s.recorder)
    s.recorder.retain(
        MODE, lambda: projection(scope), expected_head=s.recorder.journal.state()["head"]
    )
    finish(s.recorder)
    release(s)
    descriptor = bootstrap.receipt(s.value["directory"], s.value["bootstrap_sha256"])
    Path(descriptor["key_file"]).unlink()  # exact TEST private key in its own fresh /tmp fixture
    monkeypatch.setattr(bootstrap, "load", lambda *_: pytest.fail("no native resurrection"))
    database = Path(s.value["directory"], "boundary.sqlite3")
    before = database.read_bytes()
    recovery = RuntimeGSPRawRecovery(s.value)
    try:
        result = recovery.recover()
        assert 6 < result["retained"] <= 29 and result["physical_authority"] is False
        saved = recovery.box.c.execute("SELECT raw,envelope FROM batches ORDER BY seq").fetchall()
        assert recovery.recover() == result
    finally:
        recovery.close()
    recovery = RuntimeGSPRawRecovery(s.value)
    try:
        assert recovery.recover() == result
        assert (
            recovery.box.c.execute("SELECT raw,envelope FROM batches ORDER BY seq").fetchall()
            == saved
        )
    finally:
        recovery.close()
    assert database.read_bytes() == before


def test_same_original_S1_large_record_through_existing_API_and_outbox_no_accounting(
    raw, h, tmp_path
):
    import hashlib

    from conftest import query
    from test_observation_archive_outbox import ArchiveRemote
    from test_observation_ingest import admin

    recorder = raw[0]
    box = box_for(raw, tmp_path)
    token = "TEST-history-observer-token"
    value = dict(
        project_id=h.project,
        registration=box.registered,
        token_hash=hashlib.sha256(token.encode()).hexdigest(),
        reason="TEST original history S1 relay",
    )
    registered = h.client.post("/api/v1/observation-sources", json=value, headers=admin(h))
    assert registered.status_code == 200, registered.text
    observer = box.private_key, box.registered, token, value
    publisher = OriginalGSPObservationPublisher(recorder, box)
    try:
        publisher.bind(
            dict(server="http://127.0.0.1", ca_sha256=None),
            expected_head=recorder.journal.state()["head"],
        )
        scope = begin(recorder)
        native_raw = recorder.retain(
            MODE, lambda: projection(scope), expected_head=recorder.journal.state()["head"]
        )
        finish(recorder)
        before = {
            t: query(h, f"SELECT * FROM control.{t}")
            for t in ("ledger", "credit_holds", "reservations", "quota_buckets")
        }
        count = publisher.copy()["retained"]
        assert box.flush(ArchiveRemote(h, observer))["acknowledged"] == count > 6
        retained = [
            json.loads(bytes(row["raw"]))
            for row in query(h, "SELECT raw FROM control.observation_batches ORDER BY sequence")
        ]
        assert gsp_observation.prefix(retained, box.registered)["raw"] == native_raw
        assert before == {t: query(h, f"SELECT * FROM control.{t}") for t in before}
    finally:
        box.close()
