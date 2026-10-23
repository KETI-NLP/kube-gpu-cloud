"""Synthetic native39; real local HTTP/API/PG/archive and cold keyless relay CLI.

Select the signed Raw by hash/offset, never a presumed transport sequence. No
cluster, kernel, GPU, allocation/fence authority or accounting is exercised.
"""

# ruff: noqa: F811
import asyncio
import json
import socket
import subprocess
import sys
import threading
import time
from collections import Counter
from types import SimpleNamespace
from uuid import uuid4

import pytest
import uvicorn
from conftest import query
from gpu_platform.adapters.observation_archive_store import LocalObservationArchive
from gpu_platform.application.scheduler import Scheduler
from gpu_platform_agent.observation_outbox import ObservationOutbox
from gpu_platform_agent.observation_remote import ObservationRemote
from gpu_platform_evidence import canonical, digest, gsp_observation
from gpu_platform_evidence.gsp_observation_chunks import CHUNK_BYTES
from gpu_platform_evidence.runtime_gsp_diagnostic import FALSE, VMA_CONTEXT_MODE
from mapping_context_fixtures import material
from test_credit_execution import setup
from test_joint_history_transport import joint
from test_observation_archive import export, verify
from test_observation_ingest import obs  # noqa: F401
from test_observation_outbox import put
from test_observation_review import revoke
from test_quota_accounting import prepared


class HTTPAudit:
    """Observe TEST batch POSTs and rendezvous two independent CLI receipt GETs."""

    def __init__(self, app):
        self.app, self.posts = app, []
        self.gate_path, self.arrivals, self.gate = None, 0, None

    async def __call__(self, scope, receive, send):
        body = bytearray()

        async def captured_receive():
            message = await receive()
            if message["type"] == "http.request":
                body.extend(message.get("body", b""))
            return message

        if scope["type"] == "http" and scope["method"] == "GET":
            if scope["path"] == self.gate_path and self.arrivals < 2:
                if self.gate is None:
                    self.gate = asyncio.Event()
                self.arrivals += 1
                if self.arrivals == 2:
                    self.gate.set()
                await asyncio.wait_for(self.gate.wait(), timeout=15)
        await self.app(scope, captured_receive, send)
        if scope["type"] == "http" and scope["path"] == "/internal/v1/observation-batches":
            self.posts.append(json.loads(body)["body"]["batch"]["sequence"])


def retained(box):
    return box.c.execute("SELECT session,seq,raw,envelope FROM batches ORDER BY seq").fetchall()


def acknowledgements(box):
    return box.c.execute("SELECT session,seq,receipt FROM acks ORDER BY seq").fetchall()


def accounting(h):
    return {
        name: query(h, f"SELECT * FROM control.{name} ORDER BY 1")
        for name in ("ledger", "credit_holds", "reservations", "quota_buckets")
    }


def cold_cli(case, workers=1):
    # Only original public registration and TEST bearer token are on disk/argv.
    # Neither observer nor native signing key is passed to these fresh processes.
    command = [
        sys.executable,
        "-B",
        "-m",
        "gpu_platform_agent.observation_outbox",
        "flush",
        "--directory",
        str(case.directory),
        "--registration",
        str(case.registration),
        "--url",
        case.url,
        "--token-file",
        str(case.token),
        "--verify-archives",
    ]
    children = []
    try:
        for _ in range(workers):
            children.append(
                subprocess.Popen(command, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
            )
        results = []
        for child in children:
            stdout, stderr = child.communicate(timeout=60)
            results.append((child.returncode, stdout, stderr))
        return results
    finally:
        for child in children:
            if child.poll() is None:
                child.kill()
            child.communicate(timeout=10)


@pytest.fixture
def relay(h, obs, submit, tmp_path):
    setup(h)
    assert Scheduler(h.db.uow, h.runtime).admit(prepared(h, submit, "context-raw-recovery"))
    before = accounting(h)
    assert before["credit_holds"][0]["initial_microcredits"] > 0
    rows, bundle, _ = joint(obs[1], material=material()["frames"], mode=VMA_CONTEXT_MODE)
    native_raw = bundle["records"][3]
    raw_hash = digest(native_raw)
    raw_rows = [
        row
        for row in rows
        if row["projection"][0].get("record_fragment", {}).get("record_sha256") == raw_hash
    ]
    fragments = [row["projection"][0]["record_fragment"] for row in raw_rows]
    assert len(fragments) > 2
    assert [f["offset"] for f in fragments] == list(
        range(0, len(canonical(native_raw)), CHUNK_BYTES)
    )
    assert b"".join(bytes.fromhex(f["data"]) for f in fragments) == canonical(native_raw)
    assert all(f["record_bytes"] == len(canonical(native_raw)) for f in fragments)
    # The former sequence4 loss test does not select a Raw fragment in this mode.
    assert raw_rows[0]["sequence"] > 4
    store = LocalObservationArchive(tmp_path / "archive", str(uuid4()))
    h.db.archive_store = store
    directory = tmp_path / "outbox"
    box = ObservationOutbox(directory, obs[1], obs[0])
    try:
        for row in rows:
            put(box, row)
        saved = retained(box)
    finally:
        box.close()
    registration, token = tmp_path / "registration.json", tmp_path / "source.token"
    for path, data in ((registration, canonical(obs[1])), (token, obs[2].encode())):
        with path.open("xb") as stream:
            path.chmod(0o600)
            stream.write(data)
    sock = socket.socket()
    sock.bind(("127.0.0.1", 0))
    url = f"http://127.0.0.1:{sock.getsockname()[1]}"
    audit = HTTPAudit(h.app)
    server = uvicorn.Server(uvicorn.Config(audit, log_level="error", lifespan="off"))
    thread = threading.Thread(target=server.run, kwargs={"sockets": [sock]}, daemon=True)
    thread.start()
    case = SimpleNamespace(
        rows=rows,
        raw_rows=raw_rows,
        raw_hash=raw_hash,
        native_raw=native_raw,
        store=store,
        directory=directory,
        saved=saved,
        registration=registration,
        token=token,
        url=url,
        audit=audit,
        before=before,
    )
    try:
        for _ in range(200):
            if server.started:
                break
            time.sleep(0.01)
        assert server.started
        yield case
    finally:
        server.should_exit = True
        thread.join(10)
        sock.close()
        assert not thread.is_alive()
        assert accounting(h) == before


def lose_raw_ack(case, obs, h, position):
    index = {"first": 0, "middle": len(case.raw_rows) // 2, "last": -1}[position]
    target = case.raw_rows[index]["sequence"]

    class LostReply(ObservationRemote):
        def append_batch(self, envelope):
            receipt = super().append_batch(envelope)
            if envelope["body"]["batch"]["sequence"] == target:
                assert receipt["decision"] == "Accepted" and receipt["head_sequence"] == target
                raise OSError("TEST caller loses reply after actual local HTTP commit")
            return receipt

    box = ObservationOutbox(case.directory, obs[1], existing_only=True)
    try:
        assert box.private_key is None
        with pytest.raises(OSError, match="TEST caller loses reply"):
            box.flush(LostReply(case.url, obs[2]), verify_archives=True)
        assert box.status()["acknowledged"] == target - 1
        assert retained(box) == case.saved
        saved_acks = acknowledgements(box)
    finally:
        box.close()
    assert case.audit.posts == list(range(1, target + 1))
    session = query(h, "SELECT * FROM control.observation_sessions")[0]
    assert session["head_sequence"] == target and session["phase"] == "Observing"
    prefix = gsp_observation.prefix(case.rows[:target], obs[1])
    assert not prefix.keys() & {"end", "cleanup"}
    if position == "last":
        assert prefix["raw"] == case.native_raw["body"]["payload"]
    else:
        assert "raw" not in prefix
    return target, saved_acks


@pytest.mark.parametrize("position", ["first", "middle", "last"])
@pytest.mark.parametrize("workers", [1, 2])
def test_exact_raw_fragment_lost_reply_cold_cli_and_concurrent_receipt_recovery(
    h, obs, relay, position, workers
):
    target, old_acks = lose_raw_ack(relay, obs, h, position)
    archived = (obs, relay.rows, relay.store)
    assert verify(h, archived, target)["state"] == "ArchiveVerified"
    if workers == 2:
        relay.audit.gate_path = (
            f"/internal/v1/observation-sessions/{relay.rows[0]['session_id']}/receipts/{target}"
        )
    results = cold_cli(relay, workers)
    assert all(code == 0 for code, _, _ in results), [err for _, _, err in results]
    reports = [json.loads(stdout) for _, stdout, _ in results]
    assert sum(report["delivered"] for report in reports) == len(relay.rows) - target + 1
    assert all(report["acknowledged"] == len(relay.rows) for report in reports)
    if workers == 2:
        assert relay.audit.arrivals == 2  # Both original processes overlap at the lost receipt.
    counts = Counter(relay.audit.posts)
    assert all(counts[seq] == 1 for seq in range(1, target + 1))
    assert set(counts) == set(range(1, len(relay.rows) + 1))
    box = ObservationOutbox(relay.directory, obs[1], existing_only=True)
    try:
        assert box.private_key is None and not box.status()["quarantined"]
        assert retained(box) == relay.saved
        assert acknowledgements(box)[: len(old_acks)] == old_acks
        assert len(acknowledgements(box)) == len(relay.rows)
    finally:
        box.close()
    restored = []
    for seq in range(1, len(relay.rows) + 1):
        if seq != target:
            assert verify(h, archived, seq)["state"] == "ArchiveVerified"
        response = export(h, archived, seq)
        assert response.status_code == 200
        restored.append(response.json()["envelope"]["body"]["batch"])
        assert response.json()["receipt"]["accounting_eligible"] is False
        assert response.json()["receipt"]["execution_enabled"] is False
    assert restored == relay.rows
    prefix = gsp_observation.prefix(restored, obs[1])
    assert prefix["raw"] == relay.native_raw["body"]["payload"]
    assert prefix["end"]["reason"] == "Planned"
    assert all(prefix["raw"][name] is False for name in FALSE.split())
    receipts = query(h, "SELECT * FROM control.observation_batches ORDER BY sequence")
    posts = list(relay.audit.posts)
    code, stdout, stderr = cold_cli(relay)[0]
    assert code == 0, stderr
    assert json.loads(stdout)["delivered"] == 0 and relay.audit.posts == posts
    assert query(h, "SELECT * FROM control.observation_batches ORDER BY sequence") == receipts


@pytest.mark.parametrize("position", ["first", "last"])
@pytest.mark.parametrize("fault", ["revoked", "archive-unavailable"])
def test_lost_raw_cold_cli_current_authorization_and_archive_failure_retain_hold(
    h, obs, relay, tmp_path, position, fault
):
    target, old_acks = lose_raw_ack(relay, obs, h, position)
    moved = None
    if fault == "revoked":
        revoke(h, obs)
    else:
        proof = verify(h, (obs, relay.rows, relay.store), target)
        original = relay.store.root / proof["object_hash"]
        moved = tmp_path / "temporarily-unavailable-archive"
        original.rename(moved)
    receipts = query(h, "SELECT * FROM control.observation_batches ORDER BY sequence")
    posts = list(relay.audit.posts)
    try:
        code, stdout, stderr = cold_cli(relay)[0]
        assert code != 0 and not stdout
        assert f"Observation HTTP {401 if fault == 'revoked' else 503}".encode() in stderr
        box = ObservationOutbox(relay.directory, obs[1], existing_only=True)
        try:
            assert retained(box) == relay.saved and acknowledgements(box) == old_acks
            assert box.status()["acknowledged"] == target - 1
            assert not box.status()["quarantined"]
        finally:
            box.close()
        assert relay.audit.posts == posts
        assert query(h, "SELECT * FROM control.observation_batches ORDER BY sequence") == receipts
    finally:
        if moved is not None:
            moved.rename(original)
    if fault == "archive-unavailable":
        code, stdout, stderr = cold_cli(relay)[0]
        assert code == 0, stderr
        assert json.loads(stdout)["acknowledged"] == len(relay.rows)
        assert Counter(relay.audit.posts)[target] == 1
