"""Verify retained controller records against the sealed node receipts and original close action."""

import hashlib
import json
import os
from pathlib import Path


def digest(value):
    wire = json.dumps(value, sort_keys=True, separators=(",", ":"), allow_nan=False).encode()
    return hashlib.sha256(wire).hexdigest()


def read_record(path, limit):
    with path.open("rb") as source:
        data = source.read(limit + 1)
    if not 0 < len(data) <= limit:
        raise ValueError("Invalid controller evidence size")
    return data, json.loads(data)


def verify(directory, receipts, expected_close):
    footers = {}
    wire_digests = {}
    for uid, expected in receipts.items():
        raw, report = read_record(directory / f"s1-{uid}.json", 2 * 1024**2 + 1)
        _, footer = read_record(directory / f"preparation-terminal-{uid}.json", 4096)
        original = report["originals"]
        journal = original["startup"]["journal"]
        host = journal["host_bootstrap"]["target"]
        observed = dict(
            attempt_id=journal["attempt_id"],
            boot_id=host["boot_id"],
            header_sha256=original["bootstrap_journal"]["header_sha256"],
            event_head=original["bootstrap_journal"]["event_head"],
            originals_sha256=digest(original),
        )
        if (
            expected != observed
            or host["node_uid"] != uid
            or report["event"] != "NativeExecutionBootstrapRetained"
            or report["prepared_before_reserve"] is not True
            or report["originals_sha256"] != observed["originals_sha256"]
            or footer["event"] != "RuntimeHostRelayTerminal"
            or footer["attempt_id"] != observed["attempt_id"]
            or footer["boot_id"] != observed["boot_id"]
            or type(footer["exit_code"]) is not int
            or footer["exit_code"] != 0
        ):
            raise ValueError("Original preparation record mismatch")
        footers[uid] = footer
        wire_digests[uid] = hashlib.sha256(raw).hexdigest()
    if len(footers) != 2 or digest(footers) != expected_close:
        raise ValueError("Original controller close commitment mismatch")
    return dict(
        s1_wire_sha256=wire_digests, close_sha256=expected_close, physical_return_verified=False
    )


if __name__ == "__main__":
    result = verify(
        Path("/records"), json.loads(os.environ["RECEIPTS"]), os.environ["EXPECTED_CLOSE"]
    )
    Path("/dev/termination-log").write_text(json.dumps(result))
