"""Incident inventory reads one enrolled database and never initializes it."""

import hashlib
import json
import runpy
import sqlite3
import sys
from pathlib import Path
from uuid import uuid4

import pytest
from gpu_platform_agent import allocation_outbox, authority_relay
from gpu_platform_evidence import canonical, digest
from test_allocation_authority_provider import source_registration
from test_allocation_outbox import value
from test_release_authority import source_registration as release_registration

review = runpy.run_path(
    str(Path(__file__).resolve().parents[1] / "deploy/authority-outbox-review/review.py")
)["review"]


@pytest.mark.parametrize("kind", ["allocation", "release"])
@pytest.mark.parametrize("action", ["status", "flush"])
def test_relay_will_not_create_missing_original(monkeypatch, tmp_path, kind, action):
    node, cluster = str(uuid4()), str(uuid4())
    if kind == "allocation":
        _, registered = source_registration(cluster, node)
    else:
        fixture = {"binding": {"cluster_uid": cluster, "ranks": [{"node_uid": node}]}}
        _, registered = release_registration(fixture, "physical_release", 0)
    registration = tmp_path / "registration.json"
    registration.write_bytes(canonical(registered))
    registration.chmod(0o600)
    path = tmp_path / "missing"
    monkeypatch.setattr(
        sys,
        "argv",
        [
            "relay",
            action,
            "--kind",
            kind,
            "--directory",
            str(path),
            "--registration",
            str(registration),
        ],
    )
    with pytest.raises(FileNotFoundError):
        authority_relay.main()
    assert not path.exists()


def test_review_matches_attempt_without_altering_original(tmp_path):
    private, registered = source_registration(str(uuid4()), str(uuid4()))
    node = registered["registration"]["scope"]
    directory = tmp_path / "original"
    box = allocation_outbox.AllocationOutbox(directory, registered, private)
    item = value(registered)
    box.append(item)
    box.close()
    db = directory / "allocation.sqlite"
    before = db.read_bytes()
    declaration = directory / "source.json"
    declaration.write_bytes(b"{}")
    declaration.chmod(0o600)
    pin = directory.stat()
    with sqlite3.connect(":memory:") as conn:
        conn.executescript(allocation_outbox.SCHEMA)
        schema = conn.execute(
            "SELECT type,name,tbl_name,sql FROM sqlite_schema ORDER BY name"
        ).fetchall()
    scope = dict(
        kind="allocation",
        group=item["allocation"]["group_id"],
        attempt=item["allocation"]["attempt_id"],
        node="test-node",
        nodeUID=node["node_uid"],
        boot=node["boot_id"],
        registrationSHA=digest(registered),
        declarationSHA=digest({}),
        schemaSHA=hashlib.sha256(json.dumps(schema, separators=(",", ":")).encode()).hexdigest(),
        pin=dict(device=pin.st_dev, inode=pin.st_ino, owner=pin.st_uid, mode=pin.st_mode),
    )
    result = review(directory, scope, scope["boot"])
    assert (result["matching"], result["matchingAcknowledged"], result["retained"]) == (1, 0, 1)
    assert review(directory, scope | {"attempt": str(uuid4())}, scope["boot"])["matching"] == 0
    for field in ("registrationSHA", "schemaSHA", "declarationSHA", "boot"):
        with pytest.raises(ValueError):
            review(directory, scope | {field: "changed"}, scope["boot"])
    assert db.read_bytes() == before and len(list(directory.iterdir())) == 2
