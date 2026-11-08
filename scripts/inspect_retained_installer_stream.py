"""Read-only, bounded retained replies after caller loss; never resume a process.

Only hashes/counts/closed terminal metadata are output, never stdout bodies,
stderr, bootstrap packets or credentials. These unsigned diagnostics cannot
grant execution, termination, physical-return, source or accounting authority.
"""

import argparse
import hashlib
import json
import os
import re
import stat
import sys
from pathlib import Path

if __package__ in (None, ""):
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from scripts.runtime_retained_installer_stream import (  # noqa: E402
    MAX_RECORDS,
    MAX_REPLY,
    MAX_TOTAL,
    STREAM_PROFILE,
    encoded,
    pin,
)

PROFILE = "gpu-platform-retained-installer-inspection/v1"
AUTHORITY = dict(
    execution_enabled=False,
    original_process_live_verified=False,
    original_process_end_verified=False,
    physical_return_verified=False,
    settlement_authorized=False,
)
ALLOWED = {
    "stream-intent.json",
    "terminal.json",
    "launch-intent.json",
    "launched.json",
    "stderr.private.log",
}


def require(value):
    if not value:
        raise ValueError("RetainedInstallerSnapshotInvalid")


def identity(info):
    return tuple(
        getattr(info, key)
        for key in (
            "st_dev",
            "st_ino",
            "st_uid",
            "st_gid",
            "st_mode",
            "st_nlink",
            "st_size",
            "st_mtime_ns",
            "st_ctime_ns",
        )
    )


def entries(fd):
    result: dict[str, tuple[int, ...]] = {}
    with os.scandir(fd) as rows:
        for row in rows:
            require(len(result) < MAX_RECORDS + len(ALLOWED))
            require(row.name in ALLOWED or re.fullmatch(r"reply-\d{5}\.json", row.name) is not None)
            info = row.stat(follow_symlinks=False)
            require(stat.S_ISREG(info.st_mode) and stat.S_IMODE(info.st_mode) == 0o600)
            require(info.st_uid == os.geteuid() and info.st_nlink == 1)
            result[row.name] = identity(info)
    return result


def read_file(fd, name, expected, maximum):
    require(0 < expected[6] <= maximum)
    file = os.open(name, os.O_RDONLY | os.O_NOFOLLOW | os.O_CLOEXEC | os.O_NONBLOCK, dir_fd=fd)
    try:
        require(identity(os.fstat(file)) == expected)
        raw = bytearray()
        while True:
            part = os.read(file, min(65536, maximum + 1 - len(raw)))
            if not part:
                break
            raw.extend(part)
            require(len(raw) <= maximum)
        require(len(raw) == expected[6] and identity(os.fstat(file)) == expected)
        require(identity(os.stat(name, dir_fd=fd, follow_symlinks=False)) == expected)
        return bytes(raw)
    finally:
        os.close(file)


def document(raw):
    def pairs(rows):
        result: dict[str, object] = {}
        for key, value in rows:
            require(key not in result)
            result[key] = value
        return result

    try:
        value = json.loads(raw, object_pairs_hook=pairs, parse_constant=lambda _: require(False))
    except RecursionError:
        raise ValueError("RetainedInstallerSnapshotInvalid") from None
    require(type(value) is dict and encoded(value) == raw)
    return value


def inspect(
    directory, *, expected_pin=None, expected_intent_sha256=None, expected_terminal_sha256=None
):
    directory = Path(directory)
    before = pin(directory)
    require(expected_pin is None or tuple(expected_pin) == before)
    for value in (expected_intent_sha256, expected_terminal_sha256):
        require(
            value is None or type(value) is str and re.fullmatch(r"[a-f0-9]{64}", value) is not None
        )
    fd = os.open(directory, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW | os.O_CLOEXEC)
    try:
        info = os.fstat(fd)
        require((info.st_dev, info.st_ino, info.st_uid, info.st_mode) == before)
        files = entries(fd)
        names = sorted(name for name in files if name.startswith("reply-"))
        require(names == [f"reply-{n:05d}.json" for n in range(1, len(names) + 1)])
        require(len(names) <= MAX_RECORDS)
        hashes, total = [], 0
        for name in names:
            raw = read_file(fd, name, files[name], MAX_REPLY + 1)
            require(raw.endswith(b"\n"))
            total += len(raw)
            require(total <= MAX_TOTAL)
            hashes.append(hashlib.sha256(raw).hexdigest())
        intent_hash, same_directory = None, False
        if "stream-intent.json" in files:
            raw = read_file(fd, "stream-intent.json", files["stream-intent.json"], 16384)
            value = document(raw)
            require(
                set(value)
                == {
                    "profile",
                    "original_wrapper_pid",
                    "original_child_pid",
                    "directory_pin",
                    "automatic_retry",
                    "physical_return_or_settlement_authority",
                }
            )
            require(
                value["profile"] == STREAM_PROFILE
                and value["automatic_retry"] is False
                and value["physical_return_or_settlement_authority"] is False
            )
            require(
                all(
                    type(value[k]) is int and value[k] > 0
                    for k in ("original_wrapper_pid", "original_child_pid")
                )
            )
            recorded_pin = value["directory_pin"]
            require(
                type(recorded_pin) is list
                and len(recorded_pin) == 4
                and all(type(n) is int and n >= 0 for n in recorded_pin)
            )
            require(recorded_pin[1] > 0 and recorded_pin[3] == 0o40700)
            intent_hash = hashlib.sha256(raw).hexdigest()
            same_directory = tuple(recorded_pin) == before
        require(expected_intent_sha256 is None or intent_hash == expected_intent_sha256)
        terminal_hash, exit_code = None, None
        flags = None
        if "terminal.json" in files:
            require(intent_hash is not None)
            raw = read_file(fd, "terminal.json", files["terminal.json"], 16384)
            value = document(raw)
            require(
                set(value)
                == {
                    "profile",
                    "stream_intent_sha256",
                    "reply_inventory_sha256",
                    "original_child_exit_code",
                    "replies",
                    "response_bytes",
                    "delivery_lost",
                    "input_closed",
                    "input_uncertain",
                    "physical_return_or_settlement_authority",
                }
            )
            require(
                value["profile"] == STREAM_PROFILE and value["stream_intent_sha256"] == intent_hash
            )
            require(value["reply_inventory_sha256"] == hashlib.sha256(encoded(hashes)).hexdigest())
            require(type(value["replies"]) is int and value["replies"] == len(names))
            require(type(value["response_bytes"]) is int and value["response_bytes"] == total)
            exit_code = value["original_child_exit_code"]
            require(type(exit_code) is int and -255 <= exit_code <= 255)
            require(value["physical_return_or_settlement_authority"] is False)
            flags = {
                key: value[key] for key in ("delivery_lost", "input_closed", "input_uncertain")
            }
            require(all(type(n) is bool for n in flags.values()))
            terminal_hash = hashlib.sha256(raw).hexdigest()
        require(expected_terminal_sha256 is None or terminal_hash == expected_terminal_sha256)
        # Snapshot stability, NOT process/currentness inference from a missing terminal.
        require(entries(fd) == files and pin(directory) == before)
        return dict(
            profile=PROFILE,
            state="TerminalRecorded"
            if terminal_hash
            else "Unterminated"
            if intent_hash
            else "Unbound",
            historical_metadata_only=True,
            directory_matches_original_pin=same_directory,
            stream_intent_sha256=intent_hash,
            terminal_sha256=terminal_hash,
            original_child_exit_code_recorded=exit_code,
            reply_count=len(names),
            response_bytes=total,
            reply_inventory_sha256=hashlib.sha256(encoded(hashes)).hexdigest(),
            transport_flags_recorded=flags,
            **AUTHORITY,
        )
    finally:
        os.close(fd)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--directory", type=Path, required=True)
    parser.add_argument("--expected-intent-sha256")
    parser.add_argument("--expected-terminal-sha256")
    args = parser.parse_args()
    try:
        value = inspect(
            args.directory,
            expected_intent_sha256=args.expected_intent_sha256,
            expected_terminal_sha256=args.expected_terminal_sha256,
        )
    except (OSError, ValueError, TypeError, KeyError):
        print(
            json.dumps(
                dict(
                    profile=PROFILE,
                    state="Rejected",
                    code="RetainedInstallerSnapshotInvalid",
                    **AUTHORITY,
                ),
                sort_keys=True,
            )
        )
        return 2  # No raw values, exception text, file contents or credential paths.
    print(json.dumps(value, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
