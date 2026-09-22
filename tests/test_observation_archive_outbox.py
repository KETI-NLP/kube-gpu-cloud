"""Archive-aware/legacy receipt compatibility and rollback evidence on actual DB restore."""

# ruff: noqa: F811
import copy
import importlib.util
import json
import socket
import sqlite3
import subprocess
import sys
import threading
import time
from pathlib import Path
from uuid import uuid4

import psycopg
import pytest
import uvicorn
from gpu_platform.adapters.postgres.database import Database
from gpu_platform.application.observation_archive import ObservationArchiveService
from gpu_platform.application.observations import ObservationService
from gpu_platform_agent.observation_outbox import ObservationOutbox
from gpu_platform_client.client import Client
from gpu_platform_client.observations import ObservationClient, ObservationSourceClient
from psycopg import sql
from test_observation_archive import archived, change, export, retire, verify  # noqa: F401
from test_observation_ingest import obs  # noqa: F401
from test_observation_outbox import Remote, put


class ArchiveRemote(Remote):
    def archive_protocol(self):
        return self.get("/internal/v1/observation-archive-protocol")

    def get_archive(self, sid, seq):
        return self.get(f"/internal/v1/observation-sessions/{sid}/archive/{seq}")


def box_for(tmp_path, a):
    obs, bs, _ = a
    box = ObservationOutbox(tmp_path / "outbox", obs[1], obs[0])
    for b in bs[:3]:
        put(box, b)
    return box


def test_legacy_receipts_and_archive_witness_survive_process_restart(h, archived, tmp_path):
    verify(h, archived)
    box = box_for(tmp_path, archived)
    remote = ArchiveRemote(h, archived[0])
    assert box.flush(Remote(h, archived[0]))["acknowledged"] == 3  # unchanged v0.58 transport
    assert box.flush(remote, verify_archives=True)["delivered"] == 0
    assert box.c.execute("SELECT count(*) FROM archive_witnesses").fetchone()[0] == 1
    box.close()
    box = ObservationOutbox(tmp_path / "outbox", archived[0][1])
    try:
        assert box.flush(remote)["delivered"] == 0  # previous witness makes checking mandatory
        with pytest.raises(ValueError, match="ArchiveProtocolUnavailable"):
            box.flush(Remote(h, archived[0]))
        assert not box.status()["quarantined"]
    finally:
        box.close()


def test_ambiguous_retained_archive_witness_quarantines_without_reupload(h, archived, tmp_path):
    verify(h, archived)
    box = box_for(tmp_path, archived)
    remote = ArchiveRemote(h, archived[0])
    try:
        box.flush(remote, verify_archives=True)
    finally:
        box.close()
    path = tmp_path / "outbox" / "observation.sqlite"
    with sqlite3.connect(path) as connection:
        original = connection.execute("SELECT body FROM archive_witnesses LIMIT 1").fetchone()[0]
        witness = json.loads(original)
        changed = original[:-1] + ',"object_hash":' + json.dumps(witness["object_hash"]) + "}"
        definition = connection.execute(
            "SELECT sql FROM sqlite_schema WHERE name='archive_witness_update'"
        ).fetchone()[0]
        connection.execute("DROP TRIGGER archive_witness_update")
        connection.execute("UPDATE archive_witnesses SET body=?", (changed,))
        connection.execute(definition)
    box = ObservationOutbox(tmp_path / "outbox", archived[0][1])
    remote.append_batch = lambda _envelope: pytest.fail("must not re-upload on witness ambiguity")
    try:
        with pytest.raises(ValueError, match="ArchiveReceiptConflict"):
            box.flush(remote)
        assert box.status()["quarantined"]
        assert box.status()["acknowledged"] == 3
    finally:
        box.close()


@pytest.mark.parametrize(
    "fault", ["rollback", "identity", "body", "receipt", "missing", "authority"]
)
def test_invalid_archive_response_quarantines_without_upload(h, archived, tmp_path, fault):
    verify(h, archived)
    box = box_for(tmp_path, archived)
    remote = ArchiveRemote(h, archived[0])
    try:
        box.flush(remote, verify_archives=True)
        original = remote.get_archive

        def corrupt(sid, seq):
            r = copy.deepcopy(original(sid, seq))
            if seq != 1:
                return r
            if fault == "rollback":
                r["descriptor"]["state"] = "ArchiveIntent"
                r["bundle"] = None
            if fault == "identity":
                r["descriptor"]["archive_id"] = str(uuid4())
            if fault == "body":
                r["bundle"]["raw"]["sequence"] = 9
            if fault == "receipt":
                r["descriptor"]["receipt"]["head_hash"] = "f" * 64
            if fault == "missing":
                return None
            if fault == "authority":
                r["descriptor"]["execution_enabled"] = True
            return r

        remote.get_archive = corrupt
        remote.append_batch = lambda e: pytest.fail(
            "acknowledged archive must never be re-uploaded"
        )
        with pytest.raises(ValueError, match="Archive"):
            box.flush(remote)
        assert box.status()["quarantined"] and box.status()["retained"] == 3
    finally:
        box.close()


def test_unavailable_store_transport_does_not_quarantine_or_reupload(h, archived, tmp_path):
    proof = verify(h, archived)
    box = box_for(tmp_path, archived)
    remote = ArchiveRemote(h, archived[0])
    try:
        box.flush(remote, verify_archives=True)
        key = proof["object_hash"]
        data = archived[2].get(key)
        (archived[2].root / key).unlink()
        # Real HTTP transport propagates 503; it is never treated as GET404/empty receipt.
        r = h.client.get(
            f"/internal/v1/observation-sessions/{archived[1][0]['session_id']}/archive/1",
            headers=remote.headers,
        )
        assert r.status_code == 503
        assert not box.status()["quarantined"]
        archived[2].put(data)
        assert box.flush(remote)["delivered"] == 0
    finally:
        box.close()


@pytest.fixture
def restored_db(h, postgres, tmp_path):
    bin = Path(importlib.util.find_spec("pgserver").origin).parent / "pginstall/bin"
    copies = []

    def restore():
        dump = tmp_path / (uuid4().hex + ".dump")
        subprocess.run(
            [str(bin / "pg_dump"), "--format=custom", "--file", str(dump), "--dbname", h.dsn],
            check=True,
            capture_output=True,
        )
        dump.chmod(0o600)
        name = "archive_restore_" + uuid4().hex[:12]
        with psycopg.connect(postgres, autocommit=True) as c:
            c.execute(sql.SQL("CREATE DATABASE {}").format(sql.Identifier(name)))
        dsn = postgres.replace("dbname=postgres", "dbname=" + name)
        subprocess.run(
            [str(bin / "pg_restore"), "--no-owner", "--no-privileges", "--dbname", dsn, str(dump)],
            check=True,
            capture_output=True,
        )
        db = Database(dsn, max_size=2, archive_store=h.db.archive_store)
        copies.append((name, db))
        return db

    yield restore
    for name, db in copies:
        db.close()
        with psycopg.connect(postgres, autocommit=True) as c:
            c.execute(sql.SQL("DROP DATABASE {}").format(sql.Identifier(name)))


def test_restored_preverification_db_detected_and_archive_write_reused(
    h, archived, tmp_path, restored_db
):
    assert change(h, archived, "intent").status_code == 200
    old = restored_db()  # actual pg_dump/pg_restore snapshot, still ArchiveIntent
    proof = verify(h, archived)
    box = box_for(tmp_path, archived)
    box.flush(ArchiveRemote(h, archived[0]), verify_archives=True)
    observer = ObservationService(old.uow)
    archives = ObservationArchiveService(old.uow)
    token = archived[0][2]

    class RestoredRemote:
        def archive_protocol(self):
            return archives.read(token, source=True)

        def get_archive(self, sid, seq):
            return archives.read(token, sid, seq, source=True)

        def list_sessions(self):
            return observer.catalog(token)

        def get_session(self, sid):
            return observer.read(token, sid, source=True)

        def get_receipt(self, sid, seq):
            return observer.read(token, sid, seq, source=True)

        def append_batch(self, e):
            pytest.fail("restore cannot cause reupload")

    try:
        with pytest.raises(ValueError, match="CentralArchiveRollback"):
            box.flush(RestoredRemote())
        assert box.status()["quarantined"]
        path = archived[2].root / proof["object_hash"]
        inode = path.stat().st_ino
        from uuid import UUID

        result = archives.mutate(
            h.operator,
            UUID(archived[1][0]["session_id"]),
            1,
            "verify",
            "restore verification",
            "restore",
        )
        assert result["object_hash"] == proof["object_hash"] and path.stat().st_ino == inode
    finally:
        box.close()


def test_restore_purged_db_with_archive_preserves_export(h, archived, restored_db):
    before = export(h, archived).json()
    retire(h, archived)
    verify(h, archived)
    assert change(h, archived, "purge").status_code == 200
    restored = restored_db()
    from uuid import UUID

    from gpu_platform.application.observation_review import ObservationReviewService

    result = ObservationReviewService(restored.uow).read(
        h.operator, "raw", sid=UUID(archived[1][0]["session_id"]), sequence=1
    )
    assert result == before


def test_real_http_cli_archive_and_collector_verification(h, archived, tmp_path):
    obs, bs, store = archived
    sid = bs[0]["session_id"]
    sock = socket.socket()
    sock.bind(("127.0.0.1", 0))
    url = f"http://127.0.0.1:{sock.getsockname()[1]}"
    server = uvicorn.Server(uvicorn.Config(h.app, log_level="error"))
    thread = threading.Thread(target=server.run, kwargs={"sockets": [sock]}, daemon=True)
    thread.start()
    token = tmp_path / "operator.token"
    token.write_text(h.operator)
    token.chmod(0o600)

    def cli(*args):
        r = subprocess.run(
            [
                sys.executable,
                "-m",
                "gpu_platform_cli.main",
                "--url",
                url,
                "--token-file",
                str(token),
                "observation",
                "archive",
                *args,
            ],
            capture_output=True,
            text=True,
            timeout=15,
        )
        assert r.returncode == 0, r.stderr
        return json.loads(r.stdout)

    box = box_for(tmp_path, archived)
    try:
        for _ in range(100):
            if server.started:
                break
            time.sleep(0.02)
        assert server.started
        assert (
            cli("change", sid, "1", "intent", "--reason", "archive", "--key", "cli-intent")["state"]
            == "ArchiveIntent"
        )
        assert (
            cli("change", sid, "1", "verify", "--reason", "archive", "--key", "cli-verify")["state"]
            == "ArchiveVerified"
        )
        with Client(url, h.token) as c:
            assert not ObservationClient(c).archive_plan(sid, 1)["purge_allowed"]
        source = ObservationSourceClient(url, obs[2])
        try:
            assert box.flush(source, verify_archives=True)["acknowledged"] == 3
        finally:
            source.close()
        box.close()
        conf = tmp_path / "registration.json"
        conf.write_text(json.dumps(obs[1]))
        conf.chmod(0o600)
        source_token = tmp_path / "source.token"
        source_token.write_text(obs[2])
        source_token.chmod(0o600)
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
                "--verify-archives",
            ],
            capture_output=True,
            text=True,
            timeout=15,
        )
        assert r.returncode == 0, r.stderr
        assert json.loads(r.stdout)["delivered"] == 0
        retire(h, archived)
        token.write_text(h.token)
        assert cli("plan", sid, "1")["purge_allowed"]
        token.write_text(h.operator)
        assert (
            cli(
                "change",
                sid,
                "1",
                "purge",
                "--reason",
                "expired",
                "--key",
                "cli-purge",
                "--policy-revision",
                "1",
            )["state"]
            == "RawPurged"
        )
    finally:
        box.close()
        server.should_exit = True
        thread.join(10)
        sock.close()
