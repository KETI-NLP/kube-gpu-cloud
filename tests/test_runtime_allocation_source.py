"""Real private source/raw/SQLite reopen; HTTP/native/GPU remain TEST ports."""

import io
import os
from dataclasses import asdict
from datetime import timedelta
from urllib.error import HTTPError
from urllib.parse import urlsplit
from uuid import uuid4

import pytest
from gpu_platform_agent.allocation_outbox import AllocationOutbox
from gpu_platform_agent.runtime_allocation_source import (
    PROFILE,
    AllocationSourceError,
    RuntimeAllocationSource,
    inputs,
)
from gpu_platform_agent.scoped_runc import DirectoryPin
from gpu_platform_evidence import canonical, digest
from test_allocation_authority_provider import source_registration
from test_allocation_outbox import Remote, value


def record(directory, registered, key, session, parent):
    registration_file, key_file, token_file = (
        parent / "registration.json",
        parent / "source-key",
        parent / "token",
    )
    for path, raw in (
        (registration_file, canonical(registered)),
        (key_file, bytes.fromhex(key)),
        (token_file, b"TEST-only-original-source-token"),
    ):
        path.write_bytes(raw)
        path.chmod(0o600)
    return {
        "profile": PROFILE,
        "directory": str(directory),
        "directory_pin": asdict(DirectoryPin.capture(str(directory))),
        "registration_file": str(registration_file),
        "registration_sha256": digest(registered),
        "key_file": str(key_file),
        "session_id": session,
        "max_age_us": 30_000_000,
        "transport": {
            "server": "http://127.0.0.1",
            "token_file": str(token_file),
            "ca_file": None,
            "ca_sha256": None,
        },
    }


@pytest.fixture
def original(tmp_path):
    key, registered = source_registration(str(uuid4()), str(uuid4()))
    box = AllocationOutbox(tmp_path / "original", registered, key)
    item = value(registered)
    box.append(item)
    box.close()
    return (
        record(tmp_path / "original", registered, key, item["session_id"], tmp_path),
        registered,
        item,
    )


def test_closed_inputs_detached_without_io(original, monkeypatch):
    declared, *_ = original
    monkeypatch.setattr(os, "open", lambda *_a, **_kw: pytest.fail("unexpected IO"))
    detached = inputs(declared)
    declared["transport"]["server"] = "http://different.invalid"
    assert detached["transport"]["server"] == "http://127.0.0.1"


@pytest.mark.parametrize(
    "field,new",
    [
        ("profile", "wrong"),
        ("directory", "relative"),
        ("directory", "/tmp/../other"),
        ("session_id", "wrong"),
        ("registration_sha256", "0"),
        ("max_age_us", True),
        ("max_age_us", 0),
        ("max_age_us", 2**63),
        ("directory_pin", {"device": True, "inode": 1, "owner": 0, "mode": 0o40700}),
        ("callback", "module.provider"),
    ],
)
def test_bad_declaration_before_io(original, monkeypatch, field, new):
    declared, *_ = original
    declared[field] = new
    monkeypatch.setattr(os, "open", lambda *_a, **_kw: pytest.fail("unexpected IO"))
    with pytest.raises(AllocationSourceError):
        RuntimeAllocationSource(declared)


@pytest.mark.parametrize(
    "server",
    [
        "http://cluster.invalid",
        "http://u:p@localhost",
        "http://localhost/path",
        "http://localhost?x=1",
        "http://localhost:bad",
        "http://localhost:0",
        "ftp://localhost",
    ],
)
def test_bad_origin_before_io(original, monkeypatch, server):
    declared, *_ = original
    declared["transport"]["server"] = server
    monkeypatch.setattr(os, "open", lambda *_a, **_kw: pytest.fail("unexpected IO"))
    with pytest.raises(AllocationSourceError):
        RuntimeAllocationSource(declared)


def test_existing_raw_not_flushed_and_same_head_objects_lent(original, monkeypatch):
    declared, registered, _ = original
    monkeypatch.setattr(
        "urllib.request.OpenerDirector.open", lambda *_a, **_kw: pytest.fail("unexpected HTTP")
    )
    path = __import__("pathlib").Path(declared["directory"]) / "allocation.sqlite"
    before = path.read_bytes()
    source = RuntimeAllocationSource(declared)
    assert path.read_bytes() == before
    assert source.head_inputs.box is source.box
    assert source.head_inputs.remote is source.remote
    assert source.head_inputs.max_age == timedelta(seconds=30)
    assert source.box.registered == registered
    assert source.box.status()["acknowledged"] == 0
    assert "token" not in repr(source) and "key" not in repr(source.head_inputs)
    source.close()
    source.close()
    with pytest.raises(AllocationSourceError):
        source.current()


@pytest.mark.parametrize(
    "damage", ["pin", "registration", "key", "missing", "session", "quarantine"]
)
def test_missing_or_foreign_source_not_created_or_rebased(original, damage):
    from pathlib import Path

    declared, _, _ = original
    path = Path(declared["directory"]) / "allocation.sqlite"
    if damage == "pin":
        declared["directory_pin"]["inode"] += 1
    elif damage == "registration":
        declared["registration_sha256"] = "0" * 64
    elif damage == "key":
        Path(declared["key_file"]).write_bytes(bytes(32))
    elif damage == "missing":
        path.rename(path.with_name("retained.sqlite"))
    elif damage == "session":
        declared["session_id"] = str(uuid4())
    else:
        import sqlite3

        with sqlite3.connect(path) as c:
            c.execute("INSERT INTO quarantine VALUES ('original conflict')")
    before = path.read_bytes() if path.exists() else None
    with pytest.raises(AllocationSourceError):
        RuntimeAllocationSource(declared)
    assert (path.read_bytes() if path.exists() else None) == before


@pytest.mark.parametrize("changed", ["key", "connection", "remote", "directory", "pid"])
def test_current_rejects_original_substitution(original, changed, monkeypatch):
    from pathlib import Path

    declared, *_ = original
    source = RuntimeAllocationSource(declared)
    original_connection = source.box.c
    if changed == "key":
        source.box.private_key = "00" * 32
    elif changed == "connection":
        source.box.c = object()
    elif changed == "remote":
        source.remote.http = object()
    elif changed == "directory":
        Path(declared["directory"]).rename(Path(declared["directory"] + "-retained"))
        Path(declared["directory"]).mkdir(mode=0o700)
    else:
        monkeypatch.setattr(os, "getpid", lambda: source.pid + 1)
    with pytest.raises(AllocationSourceError):
        source.current()
    source.box.c = original_connection
    original_connection.close()


class FixtureHTTP:
    """Explicit TEST central port; actual AuthorityRemote wire retained."""

    def __init__(self, remote):
        self.remote, self.calls = remote, []

    def open(self, request, timeout):
        import json

        path = urlsplit(request.full_url).path
        self.calls.append((request.get_method(), path))
        base = "/internal/v1/allocation-authority-sessions"
        if request.data is not None:
            reply = self.remote.append_snapshot(json.loads(request.data))
        elif path == base:
            reply = self.remote.list_sessions()
        else:
            parts = path.removeprefix(base + "/").split("/")
            reply = (
                self.remote.get_session(parts[0])
                if len(parts) == 1
                else self.remote.get_receipt(parts[0], int(parts[2]))
            )
        if reply is None:
            raise HTTPError(request.full_url, 404, "TEST absent", {}, io.BytesIO())
        return io.BytesIO(canonical(reply))


def test_response_loss_existing_source_restart_preserves_original_raw(original, monkeypatch):
    declared, registered, _ = original
    remote = Remote(registered, lose=True)
    http = FixtureHTTP(remote)
    monkeypatch.setattr("urllib.request.build_opener", lambda *_: http)
    source = RuntimeAllocationSource(declared)
    with pytest.raises(RuntimeError, match="response lost"):
        source.box.flush(source.remote)
    source.close()
    restarted = RuntimeAllocationSource(declared)
    assert restarted.box.flush(restarted.remote)["delivered"] == 1
    assert restarted.box.flush(restarted.remote)["delivered"] == 0
    assert sum(method == "POST" for method, _ in http.calls) == 1
    assert restarted.box.status()["execution_enabled"] is False
    restarted.close()


def test_pending_original_source_does_not_infer_positive_head(original):
    # A genuinely empty, already registered outbox is valid installation input.
    # Never delete raw to obtain this case; make a separate explicit TEST source.
    from pathlib import Path

    declared, registered, _ = original
    directory = Path(declared["directory"]).with_name("empty-test-source")
    key = Path(declared["key_file"]).read_bytes().hex()
    AllocationOutbox(directory, registered, key).close()
    declared["directory"] = str(directory)
    declared["directory_pin"] = asdict(DirectoryPin.capture(str(directory)))
    source = RuntimeAllocationSource(declared)
    assert source.box.status()["retained"] == 0
    assert all(
        source.box.status()[k] is False
        for k in ("execution_enabled", "release_verified", "accounting_eligible")
    )
    source.close()
