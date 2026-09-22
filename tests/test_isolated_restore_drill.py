"""Disposable local pg_restore is observed, not accepted as operational provenance."""

import hashlib
import importlib.util
import json
import subprocess
import sys
from pathlib import Path

import pytest
from gpu_platform.entrypoints.deployment_backup import backup_custody_bundle
from gpu_platform.entrypoints.restore_quarantine import restore_quarantine_bundle
from test_pilot_backup_custody import fixture as custody_fixture
from test_pilot_backup_custody import private, rewrite
from test_restore_database_audit import pg_bin

SCRIPT = Path(__file__).resolve().parents[1] / "scripts/isolated_restore_drill.py"
sys.path.insert(0, str(SCRIPT.parent))
SPEC = importlib.util.spec_from_file_location("isolated_restore_drill", SCRIPT)
assert SPEC is not None and SPEC.loader is not None
drill = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(drill)


def sources(tmp_path, h, *, real_dump):
    spec, value, _, current, _, _ = custody_fixture(tmp_path, h)
    dump = Path(value["backup_manifest"]["database"]["dump_file"])
    if real_dump:
        subprocess.run(
            [str(pg_bin() / "pg_dump"), "--format=custom", "--file", str(dump), h.dsn],
            check=True,
            capture_output=True,
        )
        dump.chmod(0o600)
        value["backup_manifest"]["database"]["dump_sha256"] = hashlib.sha256(
            dump.read_bytes()
        ).hexdigest()
        value["backup_manifest"]["database"]["dump_bytes"] = dump.stat().st_size
        rewrite(spec, value)
    custody_directory = tmp_path / "custody-bundle"
    custody = backup_custody_bundle(spec, custody_directory)
    quarantine_directory = tmp_path / "quarantine-bundle"
    quarantine = restore_quarantine_bundle(
        custody_directory / "backup-manifest.json", current, quarantine_directory
    )
    return (
        custody_directory,
        custody["bundle_sha256"],
        quarantine_directory,
        quarantine["bundle_sha256"],
    ), dump


def test_cli_restores_exact_dump_to_fresh_tmp_cluster_and_redacts(tmp_path, h):
    inputs, dump = sources(tmp_path, h, real_dump=True)
    output = tmp_path / "local-execution.json"
    command = subprocess.run(
        [
            sys.executable,
            str(SCRIPT),
            "--custody-directory",
            str(inputs[0]),
            "--custody-sha256",
            inputs[1],
            "--quarantine-directory",
            str(inputs[2]),
            "--quarantine-sha256",
            inputs[3],
            "--output",
            str(output),
            "--max-dump-bytes",
            str(dump.stat().st_size),
            "--timeout-seconds",
            "60",
            "--max-temp-bytes",
            str(512 * 1024 * 1024),
        ],
        check=False,
        capture_output=True,
        text=True,
    )
    assert command.returncode == 0, command.stderr
    value = json.loads(command.stdout)
    assert value["local_disposable_restore_executed"] is True
    assert value["local_candidate_equals_snapshot"] is True
    assert value["operational_dump_provenance_validated"] is False
    assert value["actual_rto_validated"] is False
    assert value["normal_process_start_allowed"] is False
    assert value["unknown_state_release_authorized"] is False
    assert value["accounting_mutations"] == 0
    assert output.stat().st_mode & 0o777 == 0o600
    assert hashlib.sha256(output.read_bytes()).hexdigest() == value["receipt_sha256"]
    assert h.dsn not in command.stdout + output.read_text()
    assert str(dump) not in command.stdout + output.read_text()
    assert "candidate.dsn" not in command.stdout + output.read_text()


def test_synthetic_dump_fails_without_persisted_success_or_temp_cluster(tmp_path, h):
    inputs, _ = sources(tmp_path, h, real_dump=False)
    output = tmp_path / "local-execution.json"
    before = set(Path("/tmp").glob("gpurestore-*"))
    with pytest.raises(ValueError, match="local pg_restore failed"):
        drill.execute_local_restore(
            *inputs,
            output,
            max_dump_bytes=1024,
            timeout_seconds=60,
            max_temp_bytes=512 * 1024 * 1024,
        )
    assert not output.exists()
    assert set(Path("/tmp").glob("gpurestore-*")) == before


def test_budget_and_existing_output_reject_before_start(tmp_path, h, monkeypatch):
    inputs, dump = sources(tmp_path, h, real_dump=True)
    output = tmp_path / "local-execution.json"

    def no_start(_):
        raise AssertionError("temporary PostgreSQL must not start")

    monkeypatch.setattr(drill.LocalPostgres, "start", no_start)
    with pytest.raises(ValueError, match="/tmp local fixture"):
        drill._local_fixture_dump(Path("/etc/hosts"))
    with pytest.raises(ValueError, match="budget"):
        drill.execute_local_restore(
            *inputs,
            output,
            max_dump_bytes=dump.stat().st_size - 1,
            timeout_seconds=60,
            max_temp_bytes=512 * 1024 * 1024,
        )
    private(output, b"existing")
    with pytest.raises(ValueError, match="new owner-private"):
        drill.execute_local_restore(
            *inputs,
            output,
            max_dump_bytes=dump.stat().st_size,
            timeout_seconds=60,
            max_temp_bytes=512 * 1024 * 1024,
        )
    assert output.read_bytes() == b"existing"
    with pytest.raises(ValueError, match="positive bounded"):
        drill.execute_local_restore(
            *inputs,
            tmp_path / "new.json",
            max_dump_bytes=dump.stat().st_size,
            timeout_seconds=0,
            max_temp_bytes=512 * 1024 * 1024,
        )


def test_source_drift_and_wrong_quarantine_fail_before_start(tmp_path, h, monkeypatch):
    inputs, dump = sources(tmp_path / "first", h, real_dump=True)
    other, _ = sources(tmp_path / "second", h, real_dump=True)

    def no_start(_):
        raise AssertionError("temporary PostgreSQL must not start")

    monkeypatch.setattr(drill.LocalPostgres, "start", no_start)
    output = tmp_path / "local-execution.json"
    with pytest.raises(ValueError, match="backup source differ"):
        drill.execute_local_restore(
            other[0],
            other[1],
            inputs[2],
            inputs[3],
            output,
            max_dump_bytes=1024**3,
            timeout_seconds=60,
            max_temp_bytes=512 * 1024 * 1024,
        )
    private(dump, dump.read_bytes() + b"tamper")
    with pytest.raises(ValueError):
        drill.execute_local_restore(
            *inputs,
            output,
            max_dump_bytes=1024**3,
            timeout_seconds=60,
            max_temp_bytes=512 * 1024 * 1024,
        )
    assert not output.exists()


def test_tiny_temporary_storage_budget_stops_new_cluster_without_receipt(tmp_path, h):
    inputs, dump = sources(tmp_path, h, real_dump=True)
    output = tmp_path / "local-execution.json"
    before = set(Path("/tmp").glob("gpurestore-*"))
    with pytest.raises(ValueError, match="temporary storage budget exceeded"):
        drill.execute_local_restore(
            *inputs,
            output,
            max_dump_bytes=dump.stat().st_size,
            timeout_seconds=60,
            max_temp_bytes=1,
        )
    assert not output.exists()
    assert set(Path("/tmp").glob("gpurestore-*")) == before


@pytest.mark.parametrize("stage", ["startup", "restore"])
def test_sigterm_cleans_partial_start_or_restore_and_restart_succeeds(tmp_path, h, stage):
    inputs, dump = sources(tmp_path, h, real_dump=True)
    output = tmp_path / "local-execution.json"
    before = set(Path("/tmp").glob("gpurestore-*"))
    runner = r"""
import importlib.util
import os
import signal
import subprocess
import sys
from pathlib import Path

script = Path(sys.argv[1])
sys.path.insert(0, str(script.parent))
spec = importlib.util.spec_from_file_location("drill", script)
drill = importlib.util.module_from_spec(spec)
spec.loader.exec_module(drill)
original_start = drill.LocalPostgres.start
stage = sys.argv[2]

def start(self):
    dsn = original_start(self)
    if stage == "startup":
        os.kill(os.getpid(), signal.SIGTERM)
    else:
        original_popen = drill.subprocess.Popen

        def slow_restore(*args, **kwargs):
            drill.subprocess.Popen = original_popen
            process = original_popen(
                [sys.executable, "-c", "import time; time.sleep(60)"],
                stdin=subprocess.DEVNULL,
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
            )
            print(f"RESTORE_PID:{process.pid}", flush=True)
            original_poll = process.poll

            def interrupt_on_first_poll():
                process.poll = original_poll
                os.kill(os.getpid(), signal.SIGTERM)
                return original_poll()

            process.poll = interrupt_on_first_poll
            return process

        drill.subprocess.Popen = slow_restore
    return dsn

drill.LocalPostgres.start = start
try:
    drill.execute_local_restore(
        Path(sys.argv[3]), sys.argv[4], Path(sys.argv[5]), sys.argv[6], Path(sys.argv[7]),
        max_dump_bytes=int(sys.argv[8]), timeout_seconds=30, max_temp_bytes=512 * 1024 * 1024,
    )
except InterruptedError:
    print("INTERRUPTED", flush=True)
else:
    raise AssertionError("SIGTERM must interrupt local restore")
"""
    result = subprocess.run(
        [
            sys.executable,
            "-c",
            runner,
            str(SCRIPT),
            stage,
            str(inputs[0]),
            inputs[1],
            str(inputs[2]),
            inputs[3],
            str(output),
            str(dump.stat().st_size),
        ],
        capture_output=True,
        text=True,
        timeout=30,
        check=False,
    )
    assert result.returncode == 0, result.stderr
    lines = result.stdout.strip().splitlines()
    assert lines[-1] == "INTERRUPTED"
    if stage == "restore":
        assert lines[0].startswith("RESTORE_PID:")
        assert not Path(f"/proc/{int(lines[0].split(':', 1)[1])}").exists()
    assert not output.exists()
    assert set(Path("/tmp").glob("gpurestore-*")) == before
    receipt = drill.execute_local_restore(
        *inputs,
        output,
        max_dump_bytes=dump.stat().st_size,
        timeout_seconds=60,
        max_temp_bytes=512 * 1024 * 1024,
    )
    assert receipt["local_disposable_restore_executed"] is True
    assert output.exists()
