"""Offline copies use signed fixtures, never actual authority or key material."""

import hashlib
import json
import os
import sqlite3
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor

import pytest
from gpu_platform_agent import observation_outbox_backup as backup
from gpu_platform_agent.journal import ProtocolError
from gpu_platform_agent.observation_outbox import ObservationOutbox, inspect_retained_outbox
from gpu_platform_evidence import canonical, digest
from test_observation_ingest import batches, registration
from test_observation_outbox import put


@pytest.fixture
def retained(tmp_path):
    key, reg = registration()
    rows = batches(reg)
    box = ObservationOutbox(tmp_path / "source", reg, key)
    for body in rows:
        put(box, body)
    box.close()
    path = tmp_path / "registration.json"
    path.write_bytes(canonical(reg))
    path.chmod(0o600)
    private_key = tmp_path / "private.key"
    private_key.write_text("must never be read or copied")
    private_key.chmod(0o600)
    report = inspect_retained_outbox(tmp_path / "source", reg, expected_uid=os.geteuid())
    return (
        tmp_path / "source",
        path,
        hashlib.sha256(path.read_bytes()).hexdigest(),
        report["database_sha256"],
    )


def capture(values, path):
    return backup.capture_outbox_custody(*values, path, expected_uid=os.geteuid())


def test_signed_gap_copy_and_fresh_CLI_verifier_without_original_or_key(retained, tmp_path):
    source = retained[0] / "observation.sqlite"
    before = source.read_bytes()
    result = capture(retained, tmp_path / "copy")
    assert result["outbox"]["retained"] == 4 and result["outbox"]["acknowledged"] == 0
    assert set(result["terminal_kinds"].values()) == {"Gap"}
    assert source.read_bytes() == before
    assert result["source_outbox_sha256"] == retained[3]
    assert all(result[name] is False for name in backup.DENIED)
    assert sorted(p.name for p in (tmp_path / "copy").iterdir()) == [
        "outbox",
        "receipt.json",
        "registration.json",
    ]
    assert (tmp_path / "copy/outbox/observation.sqlite").stat().st_ino != source.stat().st_ino
    # Verification survives original removal and a new process; it does not reissue keys.
    source.rename(retained[0] / "original-preserved.sqlite")
    (tmp_path / "private.key").rename(tmp_path / "key-preserved")
    p = subprocess.run(
        [
            sys.executable,
            "-B",
            "-m",
            "gpu_platform_agent.observation_outbox_backup",
            "verify",
            "--directory",
            str(tmp_path / "copy"),
            "--receipt-sha256",
            result["receipt_sha256"],
        ],
        capture_output=True,
        text=True,
    )
    assert p.returncode == 0, p.stderr
    assert json.loads(p.stdout) == result
    assert "must never be read" not in p.stdout + p.stderr
    assert str(tmp_path) not in p.stdout + p.stderr
    assert (tmp_path / "copy/receipt.json").stat().st_mode & 0o777 == 0o600


def test_ack_history_is_preserved_not_recreated(retained, tmp_path):
    reg = json.loads(retained[1].read_bytes())
    path = retained[0] / "observation.sqlite"
    with sqlite3.connect(path) as c:
        sid, seq, env = c.execute(
            "SELECT session,seq,envelope FROM batches ORDER BY seq LIMIT 1"
        ).fetchone()
        envelope = json.loads(env)
        body = envelope["body"]
        receipt = {
            k: body[k]
            for k in (
                "source_id",
                "epoch",
                "registration_revision",
                "registration_digest",
                "batch_hash",
            )
        }
        receipt.update(
            session_id=sid,
            sequence=seq,
            envelope_hash=digest(envelope),
            decision="Accepted",
            accounting_eligible=False,
            execution_enabled=False,
        )
        c.execute("INSERT INTO acks VALUES (?,?,?)", (sid, seq, canonical(receipt).decode()))
    report = inspect_retained_outbox(retained[0], reg, expected_uid=os.geteuid())
    result = capture((*retained[:3], report["database_sha256"]), tmp_path / "copy")
    assert result["outbox"]["acknowledged"] == 1
    assert result["outbox"]["sessions"][0]["acknowledged_prefix"] == 1
    assert set(result["terminal_kinds"].values()) == {"Gap"}


def test_concurrent_capture_creates_one_copy_and_never_adopts_existing(retained, tmp_path):
    def attempt(_):
        try:
            return capture(retained, tmp_path / "copy")
        except FileExistsError:
            return None

    with ThreadPoolExecutor(max_workers=4) as pool:
        rows = list(pool.map(attempt, range(4)))
    assert sum(r is not None for r in rows) == 1
    with pytest.raises(FileExistsError):
        capture(retained, tmp_path / "copy")


@pytest.mark.parametrize("fault", ["fsync", "write", "source-drift"])
def test_partial_failure_retained_without_valid_success_or_source_repair(
    retained, tmp_path, monkeypatch, fault
):
    original_write = backup._write

    def fail(path, raw):
        if fault == "write":
            raise OSError("fixture ENOSPC")
        original_write(path, raw)
        if fault == "source-drift" and path.name == "observation.sqlite":
            source = retained[0] / "observation.sqlite"
            os.utime(source, ns=(source.stat().st_atime_ns, source.stat().st_mtime_ns + 1))

    monkeypatch.setattr(backup, "_write", fail)
    if fault == "fsync":

        def no_sync(_):
            raise OSError("fixture directory fsync")

        monkeypatch.setattr(backup, "_sync", no_sync)
    with pytest.raises((OSError, ValueError)):
        capture(retained, tmp_path / "copy")
    assert (tmp_path / "copy").exists()
    assert not (tmp_path / "copy/receipt.json").exists()
    with pytest.raises(FileExistsError):
        # Existing partial directory is never resumed or overwritten.
        capture(retained, tmp_path / "copy")


@pytest.mark.parametrize(
    "fault",
    ["body", "registration", "receipt", "sidecar", "hardlink", "authority-type", "count-type"],
)
def test_tampered_copy_never_verifies(retained, tmp_path, fault):
    result = capture(retained, tmp_path / "copy")
    root = tmp_path / "copy"
    if fault == "body":
        (root / "outbox/observation.sqlite").write_bytes(b"corrupt")
    elif fault == "registration":
        (root / "registration.json").write_bytes(b"{}")
    elif fault == "receipt":
        (root / "receipt.json").write_bytes(b"{}")
    elif fault == "sidecar":
        (root / "outbox/observation.sqlite-wal").write_bytes(b"partial")
    elif fault == "hardlink":
        os.link(root / "outbox/observation.sqlite", tmp_path / "alias")
    else:
        changed = json.loads((root / "receipt.json").read_bytes())
        if fault == "authority-type":
            changed["unknown_state_release_authorized"] = 0
        else:
            changed["outbox"]["retained"] = float(changed["outbox"]["retained"])
        raw = canonical(changed)
        (root / "receipt.json").write_bytes(raw)
        result["receipt_sha256"] = hashlib.sha256(raw).hexdigest()
    with pytest.raises((ValueError, sqlite3.Error, ProtocolError)):
        backup.verify_outbox_custody(root, result["receipt_sha256"])


def test_abrupt_child_exit_preserves_partial_and_new_capture_does_not_adopt_it(retained, tmp_path):
    script = """import os,sys
from gpu_platform_agent import observation_outbox_backup as b
w=b._write
def write(path,raw):
 w(path,raw)
 if path.name=='observation.sqlite':os._exit(73)
b._write=write
b.main()
"""
    args = [
        "capture",
        "--source",
        str(retained[0]),
        "--registration",
        str(retained[1]),
        "--registration-sha256",
        retained[2],
        "--outbox-sha256",
        retained[3],
        "--expected-uid",
        str(os.geteuid()),
        "--output",
        str(tmp_path / "partial"),
    ]
    p = subprocess.run([sys.executable, "-B", "-c", script, *args], capture_output=True, text=True)
    assert p.returncode == 73, p.stderr
    assert (tmp_path / "partial/outbox/observation.sqlite").is_file()
    assert not (tmp_path / "partial/receipt.json").exists()
    retry = subprocess.run(
        [sys.executable, "-B", "-m", "gpu_platform_agent.observation_outbox_backup", *args],
        capture_output=True,
        text=True,
    )
    assert retry.returncode != 0 and "FileExistsError" in retry.stderr
    assert str(tmp_path) not in retry.stderr
    args[-1] = str(tmp_path / "fresh")
    fresh = subprocess.run(
        [sys.executable, "-B", "-m", "gpu_platform_agent.observation_outbox_backup", *args],
        capture_output=True,
        text=True,
    )
    assert fresh.returncode == 0, fresh.stderr
    assert json.loads(fresh.stdout)["source_outbox_sha256"] == retained[3]


@pytest.mark.parametrize("fault", ["registration-sha", "outbox-sha", "uid", "sidecar", "link"])
def test_source_input_failure_before_output_creation(retained, tmp_path, fault):
    values = list(retained)
    uid = os.geteuid()
    if fault == "registration-sha":
        values[2] = "0" * 64
    elif fault == "outbox-sha":
        values[3] = "0" * 64
    elif fault == "uid":
        uid += 1
    elif fault == "sidecar":
        (values[0] / "observation.sqlite-wal").write_bytes(b"partial")
    else:
        link = tmp_path / "link"
        link.symlink_to(values[0], target_is_directory=True)
        values[0] = link
    with pytest.raises(ValueError):
        backup.capture_outbox_custody(*values, tmp_path / "copy", expected_uid=uid)
    assert not (tmp_path / "copy").exists()


@pytest.mark.parametrize("child", [False, True])
def test_output_cannot_modify_original_source_directory(retained, child):
    before = {p.name: p.read_bytes() for p in retained[0].iterdir()}
    target = retained[0] / "backup" if child else retained[0]
    with pytest.raises(ValueError, match="OverlapsSource"):
        capture(retained, target)
    assert before == {p.name: p.read_bytes() for p in retained[0].iterdir()}


def test_FIFO_swapped_after_inspection_never_blocks_or_creates_output(
    retained, tmp_path, monkeypatch
):
    original = backup.inspect_retained_outbox

    def swapped(*args, **kwargs):
        report = original(*args, **kwargs)
        path = retained[0] / "observation.sqlite"
        path.unlink()
        os.mkfifo(path, 0o600)
        return report

    monkeypatch.setattr(backup, "inspect_retained_outbox", swapped)
    with pytest.raises(ValueError):
        capture(retained, tmp_path / "copy")
    assert not (tmp_path / "copy").exists()
