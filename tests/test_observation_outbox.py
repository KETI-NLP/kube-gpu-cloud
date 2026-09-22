"""Durable real NRI sink, lost HTTP ACK, restored snapshots and immutable receipts."""

# ruff: noqa: F811

import copy
import json
import os
import shutil
import socket
import sqlite3
import subprocess
import sys
import threading
import time

import httpx
import pytest
import uvicorn
from gpu_platform_agent.observation_outbox import ObservationOutbox
from gpu_platform_client.observations import ObservationSourceClient
from gpu_platform_evidence import canonical, digest
from gpu_platform_evidence.nri_wire import message
from test_nri_protocol import callback, peer, ready, response  # noqa: F401
from test_observation_ingest import append, batches, obs, registration  # noqa: F401


class Remote:
    def __init__(self, h, obs):
        self.h, self.obs = h, obs
        self.headers = {"Authorization": "Bearer " + obs[2]}

    def get(self, path):
        r = self.h.client.get(path, headers=self.headers)
        if r.status_code == 404:
            return None
        assert r.status_code == 200, r.text
        return r.json()

    def list_sessions(self):
        return self.get("/internal/v1/observation-sessions")

    def get_session(self, sid):
        return self.get(f"/internal/v1/observation-sessions/{sid}")

    def get_receipt(self, sid, seq):
        return self.get(f"/internal/v1/observation-sessions/{sid}/receipts/{seq}")

    def append_batch(self, envelope):
        r = self.h.client.post(
            "/internal/v1/observation-batches", json=envelope, headers=self.headers
        )
        assert r.status_code == 200, r.text
        return r.json()


def put(box, b):
    box.append({"body": b, "head": digest(b)})


def test_sink_is_durable_before_real_nri_callback_ack(tmp_path, peer):
    session, _, _, pod, _ = peer
    key, reg = registration()
    reg["pod_uids"] = [pod.uid]
    box = ObservationOutbox(tmp_path / "outbox", reg, key)
    session.sink = box
    try:
        ready(peer)
        assert box.status()["retained"] == 2
        raw = list(box.c.execute("SELECT raw FROM batches ORDER BY seq"))
        assert "secret" not in "".join(r[0] for r in raw)
    finally:
        box.close()
    again = ObservationOutbox(tmp_path / "outbox", reg)
    try:
        assert again.status()["retained"] == 2
        assert again.lookup(session.session_id, 2, session.head)
        with pytest.raises(ValueError):
            again.lookup(session.session_id, 2, "0" * 64)
    finally:
        again.close()


def test_idle_then_callback_survives_private_outbox_restart(tmp_path, peer):
    session, runtime, _, pod, container = peer
    key, reg = registration()
    reg["pod_uids"] = [pod.uid]
    path = tmp_path / "outbox"
    box = ObservationOutbox(path, reg, key)
    session.sink = box
    try:
        ready(peer)
        head = session.head
        assert session.poll(timeout=0.01, allow_idle=True) == 0
        assert session.ready and session.head == head
        callback(
            runtime,
            5,
            "StateChange",
            message("StateChangeEvent")(event=6, pod=pod, container=container),
        )
        assert session.poll(timeout=0.3, allow_idle=True) == 1
        assert not response(runtime, "Empty").ListFields()
        assert box.status()["retained"] == 3
    finally:
        box.close()
    reopened = ObservationOutbox(path, reg)
    try:
        assert reopened.lookup(session.session_id, 3, session.head)
        assert reopened.status()["acknowledged"] == 0
        assert "secret" not in "".join(
            row[0] for row in reopened.c.execute("SELECT raw FROM batches ORDER BY seq")
        )
    finally:
        reopened.close()


def test_response_loss_restarts_with_receipt_lookup_and_no_repost(h, obs, tmp_path):
    key, reg, _, _ = obs
    box = ObservationOutbox(tmp_path / "outbox", reg, key)
    remote = Remote(h, obs)
    b = batches(reg)[0]
    put(box, b)
    original = remote.append_batch
    calls = []

    def lost(e):
        calls.append(e)
        original(e)
        raise TimeoutError("response lost after commit")

    remote.append_batch = lost
    with pytest.raises(TimeoutError):
        box.flush(remote)
    assert box.status()["acknowledged"] == 0
    box.close()
    box = ObservationOutbox(tmp_path / "outbox", reg)
    try:
        assert box.flush(remote)["delivered"] == 1
        assert box.flush(remote)["delivered"] == 0 and len(calls) == 1
    finally:
        box.close()


@pytest.mark.parametrize("rollback", ["missing-tail", "missing-session", "missing-remote-receipt"])
def test_tail_or_central_rollback_quarantines_without_upload(h, obs, tmp_path, rollback):
    key, reg, _, _ = obs
    path = tmp_path / "outbox"
    box = ObservationOutbox(path, reg, key)
    remote = Remote(h, obs)
    items = batches(reg)
    if rollback == "missing-session":
        box.close()
        shutil.copyfile(path / "observation.sqlite", tmp_path / "snapshot")
        box = ObservationOutbox(path, reg, key)
    put(box, items[0])
    box.flush(remote)
    if rollback == "missing-tail":
        box.close()
        shutil.copyfile(path / "observation.sqlite", tmp_path / "snapshot")
        box = ObservationOutbox(path, reg, key)
        put(box, items[1])
        box.flush(remote)
    box.close()
    if rollback != "missing-remote-receipt":
        shutil.copyfile(tmp_path / "snapshot", path / "observation.sqlite")
    box = ObservationOutbox(path, reg)
    if rollback == "missing-remote-receipt":
        remote.get_receipt = lambda sid, seq: None
    remote.append_batch = lambda e: pytest.fail("must not upload on rollback")
    try:
        with pytest.raises(ValueError, match="Central"):
            box.flush(remote)
        assert box.status()["quarantined"]
    finally:
        box.close()


def test_receipt_mismatch_and_private_paths(h, obs, tmp_path):
    key, reg, _, _ = obs
    box = ObservationOutbox(tmp_path / "outbox", reg, key)
    remote = Remote(h, obs)
    b = batches(reg)[0]
    put(box, b)
    original = remote.append_batch

    def corrupt(e):
        return {**original(e), "epoch": "foreign"}

    remote.append_batch = corrupt
    try:
        with pytest.raises(ValueError, match="ReceiptConflict"):
            box.flush(remote)
        assert box.status()["acknowledged"] == 0
    finally:
        box.close()
    (tmp_path / "link").symlink_to(tmp_path / "outbox")
    with pytest.raises(ValueError):
        ObservationOutbox(tmp_path / "link", reg)
    other = copy.deepcopy(reg)
    other["runtime_version"] = "changed"
    with pytest.raises(ValueError):
        ObservationOutbox(tmp_path / "outbox", other)


@pytest.mark.parametrize("change", ["fts5", "view", "trigger", "table", "missing-trigger"])
def test_restart_rejects_unexpected_or_rewritten_sqlite_schema(tmp_path, change):
    key, reg = registration()
    directory = tmp_path / "outbox"
    box = ObservationOutbox(directory, reg, key)
    box.close()
    path = directory / "observation.sqlite"
    with sqlite3.connect(path) as connection:
        if change == "fts5":
            connection.execute("CREATE VIRTUAL TABLE injected USING fts5(content)")
        elif change == "view":
            connection.execute("CREATE VIEW injected AS SELECT * FROM batches")
        elif change == "trigger":
            connection.execute("DROP TRIGGER batch_delete")
            connection.execute(
                "CREATE TRIGGER batch_delete BEFORE DELETE ON batches BEGIN SELECT 1; END"
            )
        elif change == "missing-trigger":
            connection.execute("DROP TRIGGER batch_delete")
        else:
            connection.execute("DROP TABLE quarantine")
            connection.execute("CREATE TABLE quarantine(reason TEXT, extra TEXT)")
    expected = "OutboxSchemaIncomplete" if change == "missing-trigger" else "OutboxSchemaChanged"
    with pytest.raises(ValueError, match=expected):
        ObservationOutbox(directory, reg)
    with sqlite3.connect(path) as connection:
        assert connection.execute("SELECT count(*) FROM batches").fetchone() == (0,)


def test_outbox_file_identity_rejects_hardlink_and_symlink(tmp_path):
    key, reg = registration()
    directory = tmp_path / "outbox"
    directory.mkdir(mode=0o700)
    target = tmp_path / "target"
    target.touch(mode=0o600)
    path = directory / "observation.sqlite"
    os.link(target, path)
    with pytest.raises(ValueError, match="PrivateOutboxRequired"):
        ObservationOutbox(directory, reg, key)
    path.unlink()
    path.symlink_to(target)
    with pytest.raises(ValueError, match="OutboxSymlink"):
        ObservationOutbox(directory, reg, key)


def test_partial_outbox_schema_restarts_and_disables_trusted_schema(tmp_path):
    key, reg = registration()
    directory = tmp_path / "outbox"
    directory.mkdir(mode=0o700)
    path = directory / "observation.sqlite"
    with sqlite3.connect(path) as connection:
        connection.execute("CREATE TABLE scope(body TEXT PRIMARY KEY)")
    path.chmod(0o600)
    box = ObservationOutbox(directory, reg, key)
    try:
        assert box.c.execute("PRAGMA trusted_schema").fetchone() == (0,)
        assert box.status()["retained"] == 0
    finally:
        box.close()


def test_signed_local_tail_survives_schema_preflight_restart(tmp_path):
    key, reg = registration()
    directory = tmp_path / "outbox"
    body = batches(reg)[0]
    box = ObservationOutbox(directory, reg, key)
    try:
        put(box, body)
    finally:
        box.close()
    reopened = ObservationOutbox(directory, reg)
    try:
        assert reopened.lookup(body["session_id"], body["sequence"], digest(body))
        assert reopened.status()["retained"] == 1
    finally:
        reopened.close()


def test_legacy_base_schema_adds_archive_objects_without_losing_tail(tmp_path):
    key, reg = registration()
    directory = tmp_path / "outbox"
    body = batches(reg)[0]
    box = ObservationOutbox(directory, reg, key)
    try:
        put(box, body)
    finally:
        box.close()
    with sqlite3.connect(directory / "observation.sqlite") as connection:
        connection.execute("DROP TRIGGER archive_witness_update")
        connection.execute("DROP TRIGGER archive_witness_delete")
        connection.execute("DROP TABLE archive_witnesses")
    reopened = ObservationOutbox(directory, reg)
    try:
        assert reopened.lookup(body["session_id"], body["sequence"], digest(body))
        assert reopened.c.execute("SELECT count(*) FROM archive_witnesses").fetchone() == (0,)
    finally:
        reopened.close()


def test_local_sequence_conflict_no_overwrite(tmp_path):
    key, reg = registration()
    box = ObservationOutbox(tmp_path / "outbox", reg, key)
    b = batches(reg)[0]
    try:
        put(box, b)
        put(box, b)
        altered = copy.deepcopy(b)
        altered["rpc_stream"] = 101
        with pytest.raises(ValueError):
            put(box, altered)
        assert box.status()["retained"] == 1 and box.lookup(b["session_id"], 1, digest(b))
        assert box.c.execute("SELECT raw FROM batches").fetchone()[0] == canonical(b).decode()
    finally:
        box.close()


def test_real_http_source_client_outbox_and_user_cli(h, obs, tmp_path):
    key, reg, token, _ = obs
    sock = socket.socket()
    sock.bind(("127.0.0.1", 0))
    url = f"http://127.0.0.1:{sock.getsockname()[1]}"
    server = uvicorn.Server(uvicorn.Config(h.app, log_level="error"))
    thread = threading.Thread(target=server.run, kwargs={"sockets": [sock]}, daemon=True)
    thread.start()
    box = ObservationOutbox(tmp_path / "outbox", reg, key)
    b = batches(reg)[0]
    put(box, b)
    client = ObservationSourceClient(url, token)
    try:
        for _ in range(100):
            if server.started:
                break
            time.sleep(0.02)
        assert server.started
        assert box.flush(client)["delivered"] == 1
        file = tmp_path / "alice.token"
        file.write_text(h.token)
        file.chmod(0o600)
        r = subprocess.run(
            [
                sys.executable,
                "-m",
                "gpu_platform_cli.main",
                "--url",
                url,
                "--token-file",
                str(file),
                "observation",
                "session",
                "show",
                b["session_id"],
            ],
            capture_output=True,
            text=True,
            timeout=15,
        )
        assert r.returncode == 0, r.stderr
        assert json.loads(r.stdout)["head_sequence"] == 1
        source_token = tmp_path / "source.token"
        source_token.write_text(token)
        source_token.chmod(0o600)
        conf = tmp_path / "registration.json"
        conf.write_text(json.dumps(reg))
        box.close()
        r = subprocess.run(
            [
                sys.executable,
                "-m",
                "gpu_platform_agent.observation_outbox",
                "flush",
                "--directory",
                str(tmp_path / "outbox"),
                "--registration",
                str(conf),
                "--url",
                url,
                "--token-file",
                str(source_token),
            ],
            capture_output=True,
            text=True,
            timeout=15,
        )
        assert r.returncode == 0, r.stderr
        assert json.loads(r.stdout)["acknowledged"] == 1
        assert (
            httpx.get(
                url + "/api/v1/observation-sessions/" + b["session_id"],
                headers={"Authorization": "Bearer " + h.bob},
            ).status_code
            == 404
        )
    finally:
        box.close()
        client.close()
        server.should_exit = True
        thread.join(10)
        sock.close()


def test_sink_commit_response_loss_does_not_ack_or_replace_pending_batch(tmp_path, peer):
    from gpu_platform_evidence.nri_wire import message
    from test_nri_protocol import callback

    session, runtime, _, pod, _ = peer
    key, reg = registration()
    reg["pod_uids"] = [pod.uid]
    box = ObservationOutbox(tmp_path / "outbox", reg, key)

    class Lost:
        def append(self, record):
            box.append(record)
            raise OSError("commit response lost")

    session.sink = Lost()
    callback(
        runtime,
        1,
        "Configure",
        message("ConfigureRequest")(runtime_name="containerd", runtime_version="test-build"),
    )
    try:
        with pytest.raises(OSError):
            session.poll(timeout=0.3)
        assert session.sink_uncertain and session.pending_record
        body = session.pending_record["body"]
        assert box.lookup(session.session_id, 1, digest(body))
        assert box.status()["retained"] == 1
        assert runtime.recv(4096) == b""  # connection closed without success ACK
    finally:
        box.close()
