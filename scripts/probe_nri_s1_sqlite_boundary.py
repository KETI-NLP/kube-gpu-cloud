"""Probe the installed S1 outbox with a benign FTS5 schema, never exploit payloads.

Run inside the pinned local image with no host mounts other than this read-only script.
The synthetic registration and SQLite file live in an ephemeral private /tmp directory.
"""

import hashlib
import json
import os
import sqlite3
import tempfile
from pathlib import Path
from uuid import uuid4

from gpu_platform_agent.observation_outbox import ObservationOutbox
from gpu_platform_evidence import generate


def _registration():
    key, public = generate()
    registered = {
        "registration": {
            "source_id": str(uuid4()),
            "epoch": str(uuid4()),
            "revision": 1,
            "profile": "nri-observation-v2",
            "build_digest": "a" * 64,
            "public_key": public,
            "principal": "dedicated-observer",
            "scope": {name: str(uuid4()) for name in ("cluster_uid", "node_uid", "boot_id")},
            "authority_binding": "b" * 64,
            "devices": ["GPU-" + str(uuid4())],
            "capabilities": ["runtime_events"],
            "revoked": False,
        },
        "pod_uids": [str(uuid4())],
        "runtime_name": "containerd",
        "runtime_version": "test-build",
    }
    return key, registered


def probe():
    key, registered = _registration()
    with tempfile.TemporaryDirectory(prefix="s1-sqlite-probe-", dir="/tmp") as temporary:
        directory = Path(temporary) / "outbox"
        box = ObservationOutbox(directory, registered, key)
        try:
            trusted_schema = box.c.execute("PRAGMA trusted_schema").fetchone()[0]
            if trusted_schema != 0:
                raise AssertionError("S1TrustedSchemaEnabled")
        finally:
            box.close()
        path = directory / "observation.sqlite"
        with sqlite3.connect(path) as connection:
            connection.execute("CREATE VIRTUAL TABLE injected USING fts5(body)")
        before = hashlib.sha256(path.read_bytes()).hexdigest()
        try:
            reopened = ObservationOutbox(directory, registered)
        except ValueError as error:
            if str(error) != "OutboxSchemaChanged":
                raise
        else:
            reopened.close()
            raise AssertionError("S1UnexpectedFTS5Acceptance")
        if hashlib.sha256(path.read_bytes()).hexdigest() != before:
            raise AssertionError("S1RejectedOutboxWasModified")
    return {
        "sqlite_version": sqlite3.sqlite_version,
        "effective_uid_nonroot": os.geteuid() != 0,
        "trusted_schema": trusted_schema,
        "benign_fts5_table_created": True,
        "reopen_rejected": "OutboxSchemaChanged",
        "rejected_db_bytes_unchanged": True,
        "temporary_database_removed": True,
        "allocation_or_release_authority": False,
    }


if __name__ == "__main__":
    print(json.dumps(probe(), sort_keys=True))
