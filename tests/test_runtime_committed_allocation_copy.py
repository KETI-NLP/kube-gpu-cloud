"""Original native commits survive transport bookkeeping loss; GPU proof is TEST.

Local SQLite/signatures/process/CLI/TLS are real, not physical-return authority.
"""

import hashlib
import json
import os
import signal
import sqlite3
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from copy import deepcopy
from dataclasses import replace
from datetime import timedelta
from pathlib import Path

import pytest
import test_runtime_gpu_allocation_close as fixtures
from gpu_platform_agent import runtime_bootstrap as bootstrap
from gpu_platform_agent.runtime_allocation_publish import (
    AllocationPublishError,
    RuntimeAllocationPublisher,
)
from gpu_platform_agent.runtime_gpu_allocation import GPUAllocationError
from gpu_platform_evidence import canonical
from test_observation_remote import tls_origin as tls_origin  # noqa: F401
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


@pytest.fixture
def target(tmp_path, request):
    value = fixtures.target.__wrapped__(tmp_path)
    if "metered_user" in request.fixturenames:
        group = request.getfixturevalue("metered_user")["group"]
        value = replace(
            value,
            group_id=str(group["id"]),
            binding=value.binding.model_copy(update={"attempt_id": group["attempt_id"]}),
        )
    return value


@pytest.fixture(params=["open", "close"])
def checkpoint(request):
    if request.param == "open":
        return request.getfixturevalue("setup"), "open"
    value, _ = request.getfixturevalue("ended")
    return value, "close"


@pytest.mark.parametrize("committed", [False, True])
def test_transport_mirror_loss_already_retains_native_commit_then_restart(
    checkpoint, monkeypatch, committed
):
    fixture, stage = checkpoint
    prepared, node, issuer, owner, _, calls, *_rest, receipt = fixture
    journal = node.handler.authority.journal
    append = journal.append

    def lost(kind, *args):
        if kind == "AllocationSnapshot":
            if committed:
                append(kind, *args)
            raise OSError("TEST transport mirror response lost")
        return append(kind, *args)

    with monkeypatch.context() as patch:
        patch.setattr(journal, "append", lost)
        with pytest.raises(GPUAllocationError):
            (issuer.allocate if stage == "open" else issuer.close_allocation)()
    state = journal.state()
    item = deepcopy(state["gpu_allocation_" + stage]["snapshot"])
    count = 1 if stage == "open" else 2
    box = prepared[2]
    stored = box.c.execute("SELECT raw,envelope FROM snapshots ORDER BY seq").fetchall()
    assert len(stored) == count and json.loads(stored[-1][0]) == item
    assert len(state.get("allocation_snapshots", [])) == count - (not committed)
    claims, effects = dict(owner.gpu_claims), len(calls)
    prepared[5][0] = issuer.target.binding.deadline + timedelta(seconds=60)
    prepared[7][3][0] = replace(
        prepared[7][3][0], permission_current=False, ownership_current=False
    )
    node.handler.authority.close()
    factory = prepared[1]
    with bootstrap.restore(
        str(factory["journal_directory"]),
        receipt,
        current_reader=factory["current_reader"],
        head_reader=factory["head_reader"],
        os_reader=factory["os_reader"],
        clock=factory["clock"],
    ) as restored:
        publisher = RuntimeAllocationPublisher(restored.authority, issuer.target)
        with ThreadPoolExecutor(max_workers=8) as pool:
            results = list(pool.map(lambda _: publisher.recover(), range(32)))
        assert all(r["retained"] == r["journaled"] == count for r in results)
        assert box.c.execute("SELECT raw,envelope FROM snapshots ORDER BY seq").fetchall() == stored
        assert restored.authority.journal.state()["gpu_allocation_" + stage]["snapshot"] == item
        assert publisher.flush()["acknowledged"] == count
        assert publisher.flush()["delivered"] == 0
    assert owner.gpu_claims == claims and len(calls) == effects


@pytest.mark.parametrize("committed", [False, True])
def test_source_write_loss_precedes_mirror_and_reuses_exact_original(
    checkpoint, monkeypatch, committed
):
    fixture, stage = checkpoint
    prepared, node, issuer, owner, _, calls, *_ = fixture
    journal, box = node.handler.authority.journal, prepared[2]
    append = box.append

    def lost(value):
        if committed:
            append(value)
        raise OSError("TEST source commit response lost")

    with monkeypatch.context() as patch:
        patch.setattr(box, "append", lost)
        with pytest.raises(GPUAllocationError):
            (issuer.allocate if stage == "open" else issuer.close_allocation)()
    state = journal.state()
    item = state["gpu_allocation_" + stage]["snapshot"]
    count = 1 if stage == "open" else 2
    assert len(state.get("allocation_snapshots", [])) == count - 1
    assert box.status()["retained"] == count - (not committed)
    claims, effects = dict(owner.gpu_claims), len(calls)
    publisher = RuntimeAllocationPublisher(node.handler.authority, issuer.target)
    result = publisher.recover()
    assert result["retained"] == result["journaled"] == count
    assert (
        json.loads(box.c.execute("SELECT raw FROM snapshots ORDER BY seq DESC").fetchone()[0])
        == item
    )
    assert owner.gpu_claims == claims and len(calls) == effects
    assert not result["physical_release_verified"] and not result["settlement_authorized"]


def test_uncommitted_native_fact_is_not_copied(checkpoint, monkeypatch):
    fixture, stage = checkpoint
    prepared, node, issuer, *_ = fixture
    journal, box = node.handler.authority.journal, prepared[2]
    before, source_before = journal.bundle(), box.status()
    append = journal.append

    def lost(kind, *args):
        if kind == ("GPUAllocationOpen" if stage == "open" else "GPUAllocationClose"):
            raise OSError("TEST native commit unavailable")
        return append(kind, *args)

    with monkeypatch.context() as patch:
        patch.setattr(journal, "append", lost)
        with pytest.raises(GPUAllocationError):
            (issuer.allocate if stage == "open" else issuer.close_allocation)()
    assert box.status() == source_before
    assert "gpu_allocation_" + stage not in journal.state()
    assert not any(
        record["body"]["kind"] == "AllocationSnapshot"
        for record in journal.bundle()["records"][len(before["records"]) :]
    )


@pytest.mark.parametrize("change", ["key", "session", "tail"])
def test_source_ahead_mirror_does_not_allow_custody_or_prefix_drift(
    checkpoint, monkeypatch, change
):
    fixture, stage = checkpoint
    prepared, node, issuer, *_ = fixture
    journal, box = node.handler.authority.journal, prepared[2]
    append = journal.append

    def lost(kind, *args):
        if kind == "AllocationSnapshot":
            raise OSError("TEST mirror unavailable")
        return append(kind, *args)

    with monkeypatch.context() as patch:
        patch.setattr(journal, "append", lost)
        with pytest.raises(GPUAllocationError):
            (issuer.allocate if stage == "open" else issuer.close_allocation)()
    publisher = RuntimeAllocationPublisher(node.handler.authority, issuer.target)
    before = journal.bundle()
    if change == "key":
        box.private_key = "0" * 64
    elif change == "session":
        publisher.reader.session_id = "other"
    else:
        # Validly signed but NOT in the original native committed prefix.
        from gpu_platform_evidence import digest

        item = deepcopy(journal.state()["gpu_allocation_" + stage]["snapshot"])
        item.update(sequence=item["sequence"] + 1, previous_hash=digest(item))
        box.append(item)
    with pytest.raises(AllocationPublishError):
        publisher.recover()
    assert journal.bundle() == before


@pytest.mark.parametrize("while_pending", [False, True])
def test_native_writer_SIGKILL_hot_journal_then_independent_source_CLI_TLS_API(
    checkpoint, monkeypatch, tmp_path, h, metered_user, tls_origin, while_pending
):
    from conftest import query
    from gpu_platform_agent.runtime_allocation_recovery import (
        AllocationRecoveryError,
        RuntimeAllocationRawRecovery,
    )
    from test_allocation_authority_provider import register
    from test_runtime_allocation_recovery import declaration

    fixture, stage = checkpoint
    prepared, node, issuer, *_ = fixture
    journal, box = node.handler.authority.journal, prepared[2]
    append = journal.append

    def lost(kind, *args):
        if kind == "AllocationSnapshot":
            raise OSError("TEST mirror unavailable")
        return append(kind, *args)

    with monkeypatch.context() as patch:
        patch.setattr(journal, "append", lost)
        with pytest.raises(GPUAllocationError):
            (issuer.allocate if stage == "open" else issuer.close_allocation)()
    count = 1 if stage == "open" else 2
    original = box.c.execute(
        "SELECT session,seq,raw,envelope FROM snapshots ORDER BY seq"
    ).fetchall()
    assert len(original) == count
    value = declaration(fixture, tmp_path)
    registered = box.registered
    native = Path(value["directory"], "boundary.sqlite3")
    node.handler.authority.close()
    box.close()  # No original product object is borrowed by the separate CLI.
    url, ca, server = tls_origin
    source = value["source"]
    source["transport"].update(
        server=url,
        ca_file=str(ca),
        ca_sha256=hashlib.sha256(ca.read_bytes()).hexdigest(),
        connect_address="127.0.0.1",
    )
    Path(source["transport"]["token_file"]).write_text("scoped-token")
    register(h, registered, "scoped-token")
    before = {
        table: query(h, "SELECT count(*) n FROM control." + table)[0]["n"]
        for table in ("ledger", "usage_intervals")
    }
    lost_post, statuses = [], []

    def protocol(method, path, body):
        reply = h.client.request(
            method, path, json=body, headers={"Authorization": "Bearer scoped-token"}
        )
        statuses.append((method, reply.status_code))
        if method == "POST" and reply.status_code == 200 and not lost_post:
            lost_post.append(True)
            return 0, {}  # TLS socket loss AFTER real API/new PG acceptance.
        return reply.status_code, reply.json()

    server["TEST_protocol"] = protocol
    path = tmp_path / "original-source.json"
    path.write_bytes(canonical(source))
    path.chmod(0o600)
    args = [
        sys.executable,
        "-B",
        "-m",
        "gpu_platform_agent.runtime_allocation_source",
        "--source",
        str(path),
        "--flush",
    ]

    def invoke():
        result = subprocess.run(args, capture_output=True, timeout=30)
        assert b"scoped-token" not in result.stdout + result.stderr
        return result

    # A real native STORAGE writer with a spilled uncommitted transaction.
    # It is not a GPU call or a claim that the original whole producer died.
    script = """import sqlite3,sys
c=sqlite3.connect(sys.argv[1],isolation_level=None)
c.execute('PRAGMA cache_size=1');c.execute('BEGIN IMMEDIATE')
c.execute('INSERT INTO records VALUES (?,?)',(100000,'TEST uncommitted mirror'+'x'*262144))
print('TEST native pending',flush=True)
sys.stdin.buffer.read(1)
"""
    child = subprocess.Popen(
        [sys.executable, "-B", "-c", script, str(native)],
        stdin=subprocess.PIPE,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
    )
    fd = os.pidfd_open(child.pid)
    first = None
    try:
        assert child.stdout.readline() == b"TEST native pending\n"
        if while_pending:
            first = invoke()  # Independent source transport does not take native writer custody.
            assert first.returncode == 1 and lost_post, (first.stderr, statuses)
            assert child.poll() is None
        signal.pidfd_send_signal(fd, signal.SIGKILL)
        assert child.wait(5) == -signal.SIGKILL
    finally:
        if child.poll() is None:
            signal.pidfd_send_signal(fd, signal.SIGKILL)
            child.wait(5)
        os.close(fd)
        for stream in (child.stdin, child.stdout, child.stderr):
            stream.close()
    sidecar = Path(str(native) + "-journal")
    assert sidecar.stat().st_size > 512 and sidecar.read_bytes()[:8] != b"\0" * 8
    native_before = {str(p): hashlib.sha256(p.read_bytes()).hexdigest() for p in (native, sidecar)}
    with pytest.raises(AllocationRecoveryError):
        RuntimeAllocationRawRecovery(value)  # Do not repair/adopt uncertain native DB.
    if first is None:
        first = invoke()
    assert first.returncode == 1 and lost_post, (first.stderr, statuses)
    source_db = Path(source["directory"], "allocation.sqlite")
    with sqlite3.connect(source_db) as db:
        assert db.execute("SELECT count(*) FROM acks").fetchone() == (0,)
    second = invoke()
    assert second.returncode == 0 and not second.stderr, (second.stderr, statuses)
    result = json.loads(second.stdout)
    assert result["acknowledged"] == count and not result["physical_release_verified"]
    assert not result["settlement_authorized"]
    assert sum(method == "POST" for method, *_ in server["requests"]) == count
    assert json.loads(invoke().stdout)["delivered"] == 0
    with h.db.uow() as u:
        u.allocation_authority.revoke(registered["registration"]["source_id"], 1)
        u.commit()
    assert invoke().returncode == 1
    with sqlite3.connect(source_db) as db:
        assert (
            db.execute("SELECT session,seq,raw,envelope FROM snapshots ORDER BY seq").fetchall()
            == original
        )
    assert {
        table: query(h, "SELECT count(*) n FROM control." + table)[0]["n"] for table in before
    } == before
    assert {
        str(p): hashlib.sha256(p.read_bytes()).hexdigest() for p in (native, sidecar)
    } == native_before
