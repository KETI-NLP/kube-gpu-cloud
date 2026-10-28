"""Real signed private SQLite/outbox/locks/CLI; GPU/kernel end is TEST only."""

import json
import os
import sqlite3
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from copy import deepcopy
from pathlib import Path
from uuid import uuid4

import pytest
import test_runtime_gpu_allocation_close as fixtures
from gpu_platform_agent import runtime_bootstrap as bootstrap
from gpu_platform_agent.boundary_journal import SignedDispatchJournal
from gpu_platform_agent.runtime_allocation_publish import RuntimeAllocationPublisher
from gpu_platform_agent.runtime_allocation_recovery import (
    PROFILE,
    AllocationRecoveryError,
    RuntimeAllocationRawRecovery,
)
from gpu_platform_agent.runtime_allocation_recovery import (
    inputs as recovery_inputs,
)
from gpu_platform_agent.runtime_gpu_allocation import GPUAllocationError
from gpu_platform_evidence import canonical, digest
from gpu_platform_evidence import runtime_dispatch as contract
from runtime_recovery_unwind_helpers import close_failure, construction_interruption
from test_allocation_outbox import Remote
from test_runtime_allocation_source import record

target = fixtures.target
elf = fixtures.elf
native_setup = fixtures.native_setup
native_os = fixtures.native_os
head = fixtures.head
handler_setup = fixtures.handler_setup
gpu_setup = fixtures.gpu_setup
image_native = fixtures.image_native
inputs = fixtures.inputs
prepared = fixtures.prepared
setup = fixtures.setup
ended = fixtures.ended
certificates = fixtures.certificates


@pytest.mark.parametrize("stage", ["journal", "source", "prefix"])
@pytest.mark.parametrize("error_type", [KeyboardInterrupt, SystemExit])
def test_constructor_interrupt_releases_original_lock_and_source(
    retained, monkeypatch, stage, error_type
):
    from gpu_platform_agent.runtime_allocation_source import RuntimeAllocationSource

    construction_interruption(
        RuntimeAllocationRawRecovery,
        RuntimeAllocationSource,
        retained[2],
        stage,
        error_type,
        monkeypatch,
    )


@pytest.mark.parametrize("error_type", [OSError, KeyboardInterrupt])
def test_source_close_failure_still_releases_original_lock_once(retained, monkeypatch, error_type):
    close_failure(RuntimeAllocationRawRecovery, retained[2], error_type, monkeypatch)


def test_primary_interrupt_survives_source_cleanup_failure(retained, monkeypatch):
    from gpu_platform_agent.runtime_allocation_source import RuntimeAllocationSource

    construction_interruption(
        RuntimeAllocationRawRecovery,
        RuntimeAllocationSource,
        retained[2],
        "prefix",
        KeyboardInterrupt,
        monkeypatch,
        cleanup_failure=True,
    )


def declaration(setup, tmp_path):
    prepared, node, *_, receipt = setup
    source = record(
        prepared[2].directory,
        prepared[2].registered,
        prepared[2].private_key,
        prepared[4],
        tmp_path,
    )
    age = node.handler.head_reader.max_age
    source["max_age_us"] = (age.days * 86400 + age.seconds) * 1_000_000 + age.microseconds
    return {
        "profile": PROFILE,
        "directory": str(node.handler.authority.journal.directory),
        "bootstrap_sha256": receipt,
        "source": source,
    }


def close_without_transport(setup, monkeypatch):
    _, node, issuer, *_ = setup
    original = node.handler.authority.journal.append

    def lost(kind, *args):
        if kind == "AllocationSnapshot":
            raise OSError("TEST response lost after committed native Close")
        return original(kind, *args)

    with monkeypatch.context() as patch:
        patch.setattr(node.handler.authority.journal, "append", lost)
        with pytest.raises(GPUAllocationError):
            issuer.close_allocation()
    assert node.handler.authority.journal.state()["gpu_allocation_close"]


@pytest.fixture
def retained(ended, tmp_path, monkeypatch):
    setup, scans = ended
    close_without_transport(setup, monkeypatch)
    value = declaration(setup, tmp_path)
    state = deepcopy(setup[1].handler.authority.journal.state())
    setup[1].handler.authority.close()
    return setup, scans, value, state


def test_owner_gone_recovers_exact_close_without_native_key_or_runtime(retained, h, monkeypatch):
    setup, scans, value, state = retained
    _, node, _, owner, _, calls, *_ = setup
    claims, effects = dict(owner.gpu_claims), len(calls)
    native = node.handler.native
    Path(bootstrap.receipt(value["directory"], value["bootstrap_sha256"])["key_file"]).unlink()
    Path(native.binary).unlink()
    Path(native.bundle).rename(Path(native.bundle + "-vanished"))
    before = Path(value["directory"], "boundary.sqlite3").read_bytes()
    receipt = Path(value["directory"], bootstrap.NAME).read_bytes()
    monkeypatch.setattr(bootstrap, "load", lambda *_: pytest.fail("native restore forbidden"))
    recovery = RuntimeAllocationRawRecovery(value)
    try:
        result = recovery.recover()
        rows = recovery.source.box.c.execute("SELECT raw FROM snapshots ORDER BY seq").fetchall()
        assert json.loads(rows[-1][0]) == state["gpu_allocation_close"]["snapshot"]
        assert result["retained"] == 2 and result["acknowledged"] == 0
        assert recovery.recover() == result
        assert all(
            result[k] is False
            for k in (
                "execution_enabled",
                "accounting_eligible",
                "release_verified",
                "allocation_authority_verified",
                "physical_release_verified",
                "settlement_authorized",
            )
        )
    finally:
        recovery.close()
    assert Path(value["directory"], "boundary.sqlite3").read_bytes() == before
    assert Path(value["directory"], bootstrap.NAME).read_bytes() == receipt
    assert len(scans) == 2 and len(calls) == effects and owner.gpu_claims == claims
    from conftest import query

    assert query(h, "SELECT count(*) AS n FROM control.ledger")[0]["n"] == 0
    assert query(h, "SELECT count(*) AS n FROM control.usage_intervals")[0]["n"] == 0


def test_32_threads_and_competing_process_never_duplicate_or_steal_lock(retained):
    _, _, value, _ = retained
    recovery = RuntimeAllocationRawRecovery(value)
    try:
        with ThreadPoolExecutor(max_workers=16) as pool:
            results = list(pool.map(lambda _: recovery.recover(), range(32)))
        assert all(r["retained"] == 2 for r in results)
        with pytest.raises(AllocationRecoveryError):
            RuntimeAllocationRawRecovery(value)
        pid = os.fork()
        if pid == 0:
            try:
                recovery.recover()
            except AllocationRecoveryError:
                os._exit(91)
            os._exit(92)
        assert os.waitpid(pid, 0)[1] == 91 << 8
    finally:
        recovery.close()
    reopened = RuntimeAllocationRawRecovery(value)
    assert reopened.recover()["retained"] == 2
    reopened.close()


def test_live_original_owner_refused_before_source_open(ended, tmp_path):
    setup, _ = ended
    setup[2].close_allocation()
    value = declaration(setup, tmp_path)
    before = setup[0][2].status()
    with pytest.raises(AllocationRecoveryError):
        RuntimeAllocationRawRecovery(value)
    assert setup[0][2].status() == before


@pytest.mark.parametrize("closed", [False, True])
def test_only_committed_close_may_be_recovered(ended, tmp_path, closed, monkeypatch):
    setup, _ = ended
    if closed:
        close_without_transport(setup, monkeypatch)
    value = declaration(setup, tmp_path)
    setup[1].handler.authority.close()
    if not closed:
        before = setup[0][2].status()
        with pytest.raises(AllocationRecoveryError):
            RuntimeAllocationRawRecovery(value)
        assert setup[0][2].status() == before
    else:
        recovery = RuntimeAllocationRawRecovery(value)
        assert recovery.recover()["retained"] == 2
        recovery.close()


@pytest.mark.parametrize("suffix", ["-journal", "-wal", "-shm"])
def test_uncertain_sqlite_sidecar_never_repaired_or_read_as_commit(retained, suffix):
    setup, _, value, _ = retained
    file = Path(value["directory"], "boundary.sqlite3" + suffix)
    file.write_bytes(b"TEST uncertain transaction")
    file.chmod(0o600)
    before = setup[0][2].status()
    with pytest.raises(AllocationRecoveryError):
        RuntimeAllocationRawRecovery(value)
    assert file.read_bytes() == b"TEST uncertain transaction" and setup[0][2].status() == before


@pytest.mark.parametrize(
    "change",
    [
        "missing_lock",
        "lock_alias",
        "journal_alias",
        "schema",
        "signature",
        "bootstrap",
        "policy",
        "session",
        "extra",
        "raw",
    ],
)
def test_original_identity_signature_policy_and_closed_inputs_required(retained, change, tmp_path):
    setup, _, value, _ = retained
    root = Path(value["directory"])
    if change == "missing_lock":
        (root / "writer.lock").unlink()
    elif change == "lock_alias":
        os.link(root / "writer.lock", root / "alias")
    elif change == "journal_alias":
        os.link(root / "boundary.sqlite3", root / "alias")
    elif change in {"schema", "signature"}:
        with sqlite3.connect(root / "boundary.sqlite3") as db:
            if change == "schema":
                db.execute("DROP TRIGGER records_no_update")
            else:
                db.execute("DROP TRIGGER records_no_update")
                row = db.execute(
                    "SELECT sequence,body FROM records ORDER BY sequence DESC LIMIT 1"
                ).fetchone()
                altered = json.loads(row[1])
                altered["signature"] = "0" * 128
                db.execute(
                    "UPDATE records SET body=? WHERE sequence=?",
                    (canonical(altered).decode(), row[0]),
                )
                db.execute(
                    "CREATE TRIGGER records_no_update BEFORE UPDATE ON records BEGIN SELECT RAISE(ABORT,'immutable'); END"
                )
    elif change == "bootstrap":
        value["bootstrap_sha256"] = "0" * 64
    elif change == "policy":
        value["source"]["max_age_us"] += 1
    elif change == "session":
        value["source"]["session_id"] = str(uuid4())
    else:
        value[change] = True
    before = setup[0][2].status()
    with pytest.raises(AllocationRecoveryError, match="^RuntimeAllocationRawRecoveryRejected$"):
        RuntimeAllocationRawRecovery(value)
    assert setup[0][2].status() == before
    if change == "missing_lock":
        assert not (root / "writer.lock").exists()


@pytest.mark.parametrize(
    "changed", ["key_file", "registration_file", "token_file", "database", "bootstrap", "lock"]
)
def test_drift_after_open_denies_before_source_append(retained, changed):
    setup, _, value, _ = retained
    recovery = RuntimeAllocationRawRecovery(value)
    try:
        if changed in {"database", "bootstrap", "lock"}:
            name = {
                "database": "boundary.sqlite3",
                "bootstrap": bootstrap.NAME,
                "lock": "writer.lock",
            }[changed]
            path = Path(value["directory"], name)
            raw = path.read_bytes()
            path.unlink()
            path.write_bytes(raw)
            path.chmod(0o600)
        else:
            path = Path(
                value["source"]["transport"][changed]
                if changed == "token_file"
                else value["source"][changed]
            )
            path.write_bytes(b"TEST changed secret must never escape")
        with pytest.raises(AllocationRecoveryError, match="^RuntimeAllocationRawRecoveryRejected$"):
            recovery.recover()
        assert setup[0][2].status()["retained"] == 1
    finally:
        recovery.close()


@pytest.mark.parametrize("committed", [False, True])
def test_outbox_response_loss_then_new_process_instance_exact_retry(retained, committed):
    _, _, value, _ = retained
    recovery = RuntimeAllocationRawRecovery(value)
    append = recovery.source.box.append

    def lost(raw):
        if committed:
            append(raw)
        raise OSError("TEST secret response loss")

    recovery.source.box.append = lost
    with pytest.raises(AllocationRecoveryError):
        recovery.recover()
    recovery.close()
    restarted = RuntimeAllocationRawRecovery(value)
    assert restarted.recover()["retained"] == 2
    restarted.close()


@pytest.mark.parametrize("revoked", [False, True])
def test_flush_current_registration_and_existing_lost_reply_ack_engine(
    retained, monkeypatch, revoked
):
    _, _, value, _ = retained
    recovery = RuntimeAllocationRawRecovery(value)
    remote = Remote(recovery.registered, lose=True)
    calls = []

    def registration():
        calls.append("registration")
        return {
            "registration": recovery.registered,
            "registration_digest": digest(recovery.registered),
            "current_registration": not revoked,
            "accounting_eligible": False,
            "release_verified": False,
            "execution_enabled": False,
        }

    monkeypatch.setattr(recovery.source.remote, "get_registration", registration)
    for name in ("list_sessions", "get_session", "get_receipt", "append_snapshot"):
        monkeypatch.setattr(recovery.source.remote, name, getattr(remote, name))
    try:
        if revoked:
            with pytest.raises(AllocationRecoveryError):
                recovery.flush()
            assert remote.values == {} and recovery.source.box.status()["acknowledged"] == 0
        else:
            with pytest.raises(AllocationRecoveryError):
                recovery.flush()  # Durable accept, reply lost; no guessed ACK.
            assert recovery.source.box.status()["acknowledged"] == 0
            assert recovery.flush()["acknowledged"] == 2
            assert recovery.flush()["acknowledged"] == 2
            assert len(remote.values) == 2 and len(calls) >= 4
    finally:
        recovery.close()


@pytest.mark.parametrize("bad", ["raw", "config"])
def test_conflicting_source_prefix_or_mutated_policy_cannot_publish(retained, bad):
    _, _, value, state = retained
    recovery = RuntimeAllocationRawRecovery(value)
    try:
        if bad == "config":
            recovery.value["source"]["max_age_us"] += 1
        else:
            foreign = deepcopy(state["gpu_allocation_close"]["snapshot"])
            foreign["allocation"]["rank"] += 1
            recovery.source.box.append(foreign)
        with pytest.raises(AllocationRecoveryError):
            recovery.recover()
    finally:
        recovery.close()


def test_source_ahead_of_native_copy_original_publisher_repairs_only_copy(retained):
    setup, _, value, original = retained
    prepared, node, issuer, _, _, calls, *_ = setup
    recovery = RuntimeAllocationRawRecovery(value)
    assert recovery.recover()["retained"] == 2
    recovery.close()
    factory = prepared[1]
    from gpu_platform_agent import runtime_gpu_node

    with runtime_gpu_node.restore(
        value["directory"],
        value["bootstrap_sha256"],
        current_reader=factory["current_reader"],
        head_reader=factory["head_reader"],
        os_reader=factory["os_reader"],
        clock=factory["clock"],
        kernel=node.device.kernel,
    ) as restored:
        before = len(calls)
        result = RuntimeAllocationPublisher(restored.handler.authority, issuer.target).recover()
        state = restored.handler.authority.journal.state()
        assert result["retained"] == result["journaled"] == 2
        assert state["gpu_allocation_close"] == original["gpu_allocation_close"]
        assert len(calls) == before


def test_real_storage_owner_exit_then_fresh_cli_preserves_native_bytes(retained, tmp_path):
    setup, _, value, state = retained
    key = bootstrap.key_at(setup[0][1]["key_file"])
    root = Path(value["directory"])
    before = (root / "boundary.sqlite3").read_bytes()
    read_fd, write_fd = os.pipe()
    pid = os.fork()
    if pid == 0:
        os.close(read_fd)
        # Actual storage owner with original key/lock; GPU positive remains TEST.
        journal = SignedDispatchJournal(
            value["directory"],
            state["binding"] if "binding" in state else setup[1].handler.authority.journal.binding,
            key,
            contract=contract,
        )
        assert journal.state()["gpu_allocation_close"] == state["gpu_allocation_close"]
        os.write(write_fd, b"owned")
        os._exit(91)  # No context exit/close; kernel releases original flock.
    os.close(write_fd)
    assert os.read(read_fd, 10) == b"owned"
    os.close(read_fd)
    assert os.waitpid(pid, 0)[1] == 91 << 8
    path = tmp_path / "recovery-input.json"
    path.write_bytes(canonical(value))
    path.chmod(0o600)
    result = subprocess.run(
        [
            sys.executable,
            "-B",
            "-m",
            "gpu_platform_agent.runtime_allocation_recovery",
            "--input",
            str(path),
        ],
        capture_output=True,
        timeout=30,
    )
    assert result.returncode == 0, result.stderr.decode()
    assert json.loads(result.stdout)["retained"] == 2
    assert (root / "boundary.sqlite3").read_bytes() == before


def test_bad_closed_config_is_rejected_without_io(monkeypatch):
    monkeypatch.setattr(os, "open", lambda *_a, **_kw: pytest.fail("unexpected IO"))
    with pytest.raises(AllocationRecoveryError):
        recovery_inputs({"profile": PROFILE, "raw": {}, "callback": "module.provider"})
