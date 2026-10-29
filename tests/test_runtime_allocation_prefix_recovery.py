"""Read-only original metadata after writer loss, not GPU/end/fence authority."""

import hashlib
import json
import os
import signal
import sqlite3
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from copy import deepcopy
from datetime import timedelta
from pathlib import Path

import pytest
import test_runtime_committed_allocation_copy as fixtures
from gpu_platform_agent import runtime_bootstrap as bootstrap
from gpu_platform_agent.runtime_allocation_recovery import (
    AllocationRecoveryError,
    RuntimeAllocationRawRecovery,
)
from gpu_platform_agent.runtime_gpu_allocation import GPUAllocationError
from gpu_platform_evidence import canonical
from test_observation_remote import tls_origin as tls_origin  # noqa: F401
from test_runtime_allocation_recovery import declaration, drift_fixture, guarded_remote
from test_runtime_allocation_recovery import retained as retained  # noqa: F401
from test_user_serving_metering import metered_user as metered_user  # noqa: F401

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
target = fixtures.target


@pytest.fixture(params=["open", "observation"])
def original(request, setup, monkeypatch, tmp_path):
    prepared, node, issuer, *_ = setup
    box = prepared[2]
    if request.param == "observation":
        issuer.allocate()
        prepared[5][0] += timedelta(seconds=1)

    def lost(_value):
        raise OSError("TEST source copy unavailable after original native commit")

    with monkeypatch.context() as patch:
        patch.setattr(box, "append", lost)
        with pytest.raises(GPUAllocationError):
            (issuer.allocate if request.param == "open" else issuer.observe)()
    value = declaration(setup, tmp_path)
    state = deepcopy(node.handler.authority.journal.state())
    assert state.get("gpu_allocation_open") and not state.get("gpu_allocation_close")
    assert box.status()["retained"] == (0 if request.param == "open" else 1)
    node.handler.authority.close()
    return setup, value, state


def test_explicit_prefix_mode_recovers_only_committed_original_without_native_owner(
    original, monkeypatch
):
    setup, value, state = original
    prepared, node, issuer, owner, _, calls, *_ = setup
    claims, effects = dict(owner.gpu_claims), len(calls)
    # Original default remains Close-only. No native restore/key/runtime used.
    with pytest.raises(AllocationRecoveryError):
        RuntimeAllocationRawRecovery(value)
    Path(bootstrap.receipt(value["directory"], value["bootstrap_sha256"])["key_file"]).unlink()
    monkeypatch.setattr(bootstrap, "load", lambda *_: pytest.fail("native restore forbidden"))
    before = Path(value["directory"], "boundary.sqlite3").read_bytes()
    recovery = RuntimeAllocationRawRecovery(value, committed_prefix_only=True)
    try:
        remote = guarded_remote(recovery, monkeypatch)
        with ThreadPoolExecutor(max_workers=8) as pool:
            results = list(pool.map(lambda _: recovery.recover(), range(32)))
        count = 1 if not state.get("allocation_snapshots") else 2
        assert all(
            r["retained"] == count and not r["committed_close_raw_recovered"] for r in results
        )
        result = recovery.flush()
        assert result["acknowledged"] == len(remote.values) == count
        assert recovery.flush()["delivered"] == 0
        rows = recovery.source.box.c.execute("SELECT raw FROM snapshots ORDER BY seq").fetchall()
        assert json.loads(rows[0][0]) == state["gpu_allocation_open"]["snapshot"]
        assert all(json.loads(row[0])["allocation"]["ended_at"] is None for row in rows)
        assert all(
            result[key] is False
            for key in (
                "allocation_authority_verified",
                "physical_release_verified",
                "settlement_authorized",
                "execution_enabled",
                "accounting_eligible",
                "release_verified",
            )
        )
    finally:
        recovery.close()
    assert owner.gpu_claims == claims and len(calls) == effects
    assert Path(value["directory"], "boundary.sqlite3").read_bytes() == before


@pytest.mark.parametrize("bad", [None, 0, 1, "true", []])
def test_bad_mode_rejected_before_any_file_access(monkeypatch, bad):
    monkeypatch.setattr(os, "open", lambda *_a, **_k: pytest.fail("unexpected file access"))
    with pytest.raises(AllocationRecoveryError):
        RuntimeAllocationRawRecovery({}, committed_prefix_only=bad)


def test_no_original_Open_cannot_be_replaced_by_source_or_empty_history(setup, tmp_path):
    value = declaration(setup, tmp_path)
    setup[1].handler.authority.close()
    before = setup[0][2].status()
    with pytest.raises(AllocationRecoveryError):
        RuntimeAllocationRawRecovery(value, committed_prefix_only=True)
    assert setup[0][2].status() == before


def test_live_original_writer_cannot_be_stolen_in_prefix_mode(setup, tmp_path):
    setup[2].allocate()
    value = declaration(setup, tmp_path)
    before = setup[0][2].status()
    with pytest.raises(AllocationRecoveryError):
        RuntimeAllocationRawRecovery(value, committed_prefix_only=True)
    assert setup[0][2].status() == before


@pytest.mark.parametrize("fault", ["sidecar", "database", "bootstrap", "token"])
def test_prefix_mode_keeps_original_custody_and_uncertain_journal_rejection(
    original, monkeypatch, fault
):
    _, value, _ = original
    recovery = RuntimeAllocationRawRecovery(value, committed_prefix_only=True)
    try:
        before = recovery.source.box.status()
        drift_fixture(value, fault)
        with pytest.raises(AllocationRecoveryError):
            recovery.recover()
        assert recovery.source.box.status() == before
    finally:
        recovery.close()


@pytest.mark.parametrize(
    "method", ["get_registration", "list_sessions", "get_session", "get_receipt", "append_snapshot"]
)
def test_mode_cannot_change_across_any_RPC_to_continue_or_ACK(original, monkeypatch, method):
    _, value, _ = original
    recovery = RuntimeAllocationRawRecovery(value, committed_prefix_only=True)
    try:
        recovery.recover()
        remote = guarded_remote(recovery, monkeypatch)
        if method == "get_receipt":
            for (envelope,) in recovery.source.box.c.execute(
                "SELECT envelope FROM snapshots ORDER BY seq"
            ):
                remote.append_snapshot(json.loads(envelope))
        old = getattr(recovery.source.remote, method)

        def changed(*args):
            result = old(*args)
            recovery.committed_prefix_only = False
            return result

        monkeypatch.setattr(recovery.source.remote, method, changed)
        with pytest.raises(AllocationRecoveryError):
            recovery.flush()
        assert recovery.source.box.status()["acknowledged"] == 0
    finally:
        recovery.close()


@pytest.mark.parametrize("committed", [False, True])
def test_source_commit_loss_then_new_prefix_recovery_preserves_original(original, committed):
    _, value, _ = original
    recovery = RuntimeAllocationRawRecovery(value, committed_prefix_only=True)
    append = recovery.source.box.append

    def lost(item):
        if committed:
            append(item)
        raise OSError("TEST source response loss")

    recovery.source.box.append = lost
    with pytest.raises(AllocationRecoveryError):
        recovery.recover()
    recovery.close()
    recovery = RuntimeAllocationRawRecovery(value, committed_prefix_only=True)
    try:
        result = recovery.recover()
        assert (
            result["committed_prefix_raw_recovered"] and not result["committed_close_raw_recovered"]
        )
        assert recovery.recover() == result
    finally:
        recovery.close()


@pytest.mark.parametrize("prefix", [False, True])
def test_original_committed_Close_still_reports_its_exact_existing_status(retained, prefix):
    _, _, value, _ = retained
    recovery = RuntimeAllocationRawRecovery(value, committed_prefix_only=prefix)
    try:
        result = recovery.recover()
        assert result["retained"] == 2 and result["committed_close_raw_recovered"] is True
        assert ("committed_prefix_raw_recovered" in result) is prefix
        assert not result["physical_release_verified"] and not result["settlement_authorized"]
    finally:
        recovery.close()


def test_actual_writer_exit_then_official_prefix_CLI_TLS_API_loss_restart_revoke(
    original, monkeypatch, tmp_path, h, metered_user, tls_origin
):
    from conftest import query
    from test_allocation_authority_provider import register

    setup, value, state = original
    box = setup[0][2]
    registered = box.registered
    box.close()
    native = Path(value["directory"], "boundary.sqlite3")
    native_before = native.read_bytes()
    child = subprocess.Popen(
        [
            sys.executable,
            "-B",
            "-c",
            """import fcntl,os,sys
fd=os.open(sys.argv[1],os.O_RDONLY|os.O_NOFOLLOW)
fcntl.flock(fd,fcntl.LOCK_EX|fcntl.LOCK_NB)
print('TEST original writer held',flush=True)
sys.stdin.buffer.read(1)
""",
            str(Path(value["directory"], "writer.lock")),
        ],
        stdin=subprocess.PIPE,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
    )
    fd = os.pidfd_open(child.pid)
    try:
        assert child.stdout.readline() == b"TEST original writer held\n"
        with pytest.raises(AllocationRecoveryError):
            RuntimeAllocationRawRecovery(value, committed_prefix_only=True)
        signal.pidfd_send_signal(fd, signal.SIGKILL)
        assert child.wait(5) == -signal.SIGKILL
    finally:
        if child.poll() is None:
            signal.pidfd_send_signal(fd, signal.SIGKILL)
            child.wait(5)
        os.close(fd)
        for stream in (child.stdin, child.stdout, child.stderr):
            stream.close()
    Path(bootstrap.receipt(value["directory"], value["bootstrap_sha256"])["key_file"]).unlink()
    url, ca, server = tls_origin
    value["source"]["transport"].update(
        server=url,
        ca_file=str(ca),
        ca_sha256=hashlib.sha256(ca.read_bytes()).hexdigest(),
        connect_address="127.0.0.1",
    )
    Path(value["source"]["transport"]["token_file"]).write_text("scoped-token")
    register(h, registered, "scoped-token")
    before = {
        table: query(h, "SELECT count(*) n FROM control." + table)[0]["n"]
        for table in ("ledger", "usage_intervals")
    }
    dropped, statuses = [], []

    def protocol(method, path, body):
        reply = h.client.request(
            method, path, json=body, headers={"Authorization": "Bearer scoped-token"}
        )
        statuses.append((method, reply.status_code))
        if method == "POST" and reply.status_code == 200 and not dropped:
            dropped.append(True)
            return 0, {}
        return reply.status_code, reply.json()

    server["TEST_protocol"] = protocol
    path = tmp_path / "original-raw-prefix.json"
    path.write_bytes(canonical(value))
    path.chmod(0o600)
    args = [
        sys.executable,
        "-B",
        "-m",
        "gpu_platform_agent.runtime_allocation_recovery",
        "--input",
        str(path),
        "--flush",
    ]

    def invoke(*extra):
        result = subprocess.run([*args, *extra], capture_output=True, timeout=30)
        assert b"scoped-token" not in result.stdout + result.stderr
        return result

    assert invoke().returncode == 1 and not server["requests"]  # Default Close-only, no RPC.
    first = invoke("--committed-prefix")
    assert first.returncode == 1 and dropped, (first.stderr, statuses)
    source_db = Path(value["source"]["directory"], "allocation.sqlite")
    with sqlite3.connect(source_db) as db:
        assert db.execute("SELECT count(*) FROM acks").fetchone() == (0,)
        copied = db.execute("SELECT raw,envelope FROM snapshots ORDER BY seq").fetchall()
    count = 1 if not state.get("allocation_snapshots") else 2
    assert len(copied) == count
    second = invoke("--committed-prefix")
    assert second.returncode == 0 and not second.stderr, (second.stderr, statuses)
    result = json.loads(second.stdout)
    assert result["acknowledged"] == count and result["committed_close_raw_recovered"] is False
    assert result["committed_prefix_raw_recovered"] is True and not result["settlement_authorized"]
    assert sum(method == "POST" for method, *_ in server["requests"]) == count
    assert json.loads(invoke("--committed-prefix").stdout)["delivered"] == 0
    with h.db.uow() as u:
        u.allocation_authority.revoke(registered["registration"]["source_id"], 1)
        u.commit()
    assert invoke("--committed-prefix").returncode == 1
    with sqlite3.connect(source_db) as db:
        assert db.execute("SELECT raw,envelope FROM snapshots ORDER BY seq").fetchall() == copied
    assert all(json.loads(row[0])["allocation"]["ended_at"] is None for row in copied)
    assert native.read_bytes() == native_before
    assert {
        table: query(h, "SELECT count(*) n FROM control." + table)[0]["n"] for table in before
    } == before
