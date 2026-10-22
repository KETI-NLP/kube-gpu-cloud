"""Signed fixture archive/DB restore audit is not GPU or current authority."""

# ruff: noqa: F811
import hashlib
import json
import shutil
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from uuid import uuid4

import pytest
from gpu_platform.adapters.observation_archive_store import LocalObservationArchive
from gpu_platform.adapters.postgres.observation_archive import ObservationArchive
from gpu_platform.domain.models import Problem
from gpu_platform.entrypoints.restore_database_audit import database_snapshot
from gpu_platform.entrypoints.restore_observation_archive import verify_restored_observation_archive
from test_observation_archive import archived, change, retire, verify  # noqa: F401
from test_observation_ingest import obs  # noqa: F401
from test_restore_database_audit import drop, private, restore


def inputs(h, archived, tmp_path, *, purge=False, pending=False):
    if purge:
        retire(h, archived)
    if pending:
        assert change(h, archived, "intent").status_code == 200
    else:
        verify(h, archived)
        if purge:
            result = change(h, archived, "purge")
            assert result.status_code == 200, result.text
    snapshot = tmp_path / "snapshot.json"
    credential = private(tmp_path / "source.dsn", h.dsn)
    result = database_snapshot(credential, snapshot)
    source = archived[2]
    staged = tmp_path / "staged"
    shutil.copytree(source.root, staged)
    return credential, snapshot, result["snapshot_sha256"], staged, source.store_id


@pytest.mark.parametrize("purge", [False, True])
def test_real_database_dump_restore_and_independent_archive_copy_preserve_source_state(
    h, archived, tmp_path, postgres, purge
):
    values = inputs(h, archived, tmp_path, purge=purge)
    name, dsn = restore(postgres, h.dsn, tmp_path / "fixture.dump")
    try:
        credential = private(tmp_path / "candidate.dsn", dsn)
        args = (credential, *values[1:])
        before = {p.name: p.read_bytes() for p in values[3].iterdir()}
        source_before = {p.name: p.read_bytes() for p in archived[2].root.iterdir()}
        first = verify_restored_observation_archive(*args)
        assert first["verified_archive_objects"] == 1
        assert first["verified_purged_objects"] == int(purge)
        assert first["all_committed_archive_bytes_verified"]
        assert not first["current_source_authority_validated"]
        assert not first["normal_process_start_allowed"]
        assert not first["unknown_state_release_authorized"]
        with ThreadPoolExecutor(max_workers=3) as pool:
            assert all(
                row == first
                for row in pool.map(lambda _: verify_restored_observation_archive(*args), range(3))
            )
        run = subprocess.run(
            [
                sys.executable,
                "-B",
                "-m",
                "gpu_platform.entrypoints.deployment",
                "verify-restored-observation-archive",
                "--database-credential",
                str(credential),
                "--snapshot",
                str(values[1]),
                "--snapshot-sha256",
                values[2],
                "--archive-root",
                str(values[3]),
                "--store-id",
                values[4],
            ],
            capture_output=True,
            text=True,
        )
        assert run.returncode == 0, run.stderr
        assert json.loads(run.stdout) == first
        assert dsn not in run.stdout + run.stderr
        assert str(values[3]) not in run.stdout + run.stderr
        assert before == {p.name: p.read_bytes() for p in values[3].iterdir()}
        assert source_before == {p.name: p.read_bytes() for p in archived[2].root.iterdir()}
        # New CLI process and repeated audit do not change the restored DB snapshot.
        second = database_snapshot(credential, tmp_path / "after.json")
        assert second["snapshot_sha256"] == values[2]
    finally:
        drop(postgres, name)


@pytest.mark.parametrize(
    "fault", ["missing", "corrupt", "identity", "snapshot", "database", "limit"]
)
def test_missing_external_bytes_cannot_hide_behind_hot_DB_or_a_matching_data_snapshot(
    h, archived, tmp_path, fault
):
    values = list(inputs(h, archived, tmp_path))
    key = next(p for p in values[3].iterdir() if p.name != "store-id")
    if fault == "missing":
        key.unlink()
    elif fault == "corrupt":
        key.write_bytes(b"corrupt")
    elif fault == "identity":
        (values[3] / "store-id").write_text(str(uuid4()))
    elif fault == "snapshot":
        values[1].write_bytes(values[1].read_bytes() + b"\n")
    elif fault == "database":
        # Only mutate a fresh fixture through its existing public archive API.
        verify(h, archived, seq=2)
    else:
        verify(h, archived, seq=2)
        # Two archive descriptors must fail a limit of one before reading files.
        result = database_snapshot(values[0], tmp_path / "second.json")
        values[1:3] = [tmp_path / "second.json", result["snapshot_sha256"]]
    with pytest.raises((ValueError, Problem)):
        verify_restored_observation_archive(*values, max_objects=1 if fault == "limit" else 10000)
    assert not list(values[3].glob(".pending-*"))


def test_pending_intent_is_not_repaired_or_claimed_as_restored_bytes(h, archived, tmp_path):
    args = inputs(h, archived, tmp_path, pending=True)
    result = verify_restored_observation_archive(*args)
    assert result["pending_archive_intents"] == 1
    assert result["verified_archive_objects"] == 0
    assert not result["all_committed_archive_bytes_verified"]
    assert not result["populated_archive_bytes_verified"]
    assert sorted(p.name for p in args[3].iterdir()) == ["store-id"]


@pytest.mark.parametrize("fault", ["marker-drift", "snapshot-drift", "hot-mismatch"])
def test_final_binding_recheck_rejects_drift_without_database_writes(
    h, archived, tmp_path, monkeypatch, fault
):
    args = inputs(h, archived, tmp_path)
    original = ObservationArchive.stored

    def changed(self, descriptor, row):
        material = original(self, descriptor, row)
        if fault == "marker-drift":
            (args[3] / "store-id").write_text(str(uuid4()))
        elif fault == "snapshot-drift":
            args[1].write_bytes(args[1].read_bytes() + b"\n")
        else:
            material = dict(material, receipt={"changed": True})
        return material

    monkeypatch.setattr(ObservationArchive, "stored", changed)
    with pytest.raises(ValueError):
        verify_restored_observation_archive(*args)
    after = database_snapshot(args[0], tmp_path / "unchanged.json")
    assert after["snapshot_sha256"] == args[2]


def test_empty_DB_and_real_empty_store_are_not_positive_restore_evidence(h, tmp_path):
    store = LocalObservationArchive(tmp_path / "empty", str(uuid4()))
    credential = private(tmp_path / "source.dsn", h.dsn)
    snapshot = tmp_path / "snapshot.json"
    source = database_snapshot(credential, snapshot)
    result = verify_restored_observation_archive(
        credential, snapshot, source["snapshot_sha256"], store.root, store.store_id
    )
    assert result["archive_descriptors"] == 0
    assert not result["populated_archive_bytes_verified"]
    assert not result["all_committed_archive_bytes_verified"]
    assert not result["external_joint_recovery_accepted"]


@pytest.mark.parametrize("limit", [True, 0, -1, 100001, "1"])
def test_invalid_limits_rejected_before_any_IO(tmp_path, limit):
    with pytest.raises(ValueError, match="bounded archive"):
        verify_restored_observation_archive(
            tmp_path / "absent",
            tmp_path / "absent",
            hashlib.sha256(b"").hexdigest(),
            tmp_path / "absent",
            str(uuid4()),
            max_objects=limit,
        )
