"""Bounded NRI observation canary; the CLI opens only the pinned S1 socket.

Source files and the retained outbox are checked before the caller may connect.
This is not a node identity provider, installer, uploader, or allocation authority.
"""

import argparse
import json
import os
import re
import socket
import stat
import time
from pathlib import Path

from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
from cryptography.hazmat.primitives.serialization import Encoding, PublicFormat
from gpu_platform_evidence.observation import check, registration

from gpu_platform_agent.nri_observer import NriObserverSession
from gpu_platform_agent.observation_outbox import ObservationOutbox

MAX_DURATION_SECONDS = 600


def _owner_file(path: Path, limit: int) -> bytes:
    """Read an owner-only regular file without following the final path component."""
    fd = os.open(path, os.O_RDONLY | os.O_NOFOLLOW | os.O_CLOEXEC)
    try:
        mode = os.fstat(fd)
        check(
            stat.S_ISREG(mode.st_mode)
            and mode.st_uid == os.geteuid()
            and mode.st_nlink == 1
            and mode.st_mode & 0o077 == 0
            and 0 < mode.st_size <= limit,
            "PrivateSourceFileRequired",
        )
        raw = os.read(fd, limit + 1)
        check(0 < len(raw) <= limit and not os.read(fd, 1), "SourceFileLimit")
        return raw
    finally:
        os.close(fd)


def _unique_pairs(pairs):
    result = {}
    for key, value in pairs:
        check(key not in result, "DuplicateSourceField")
        result[key] = value
    return result


def current_boot_id():
    return Path("/proc/sys/kernel/random/boot_id").read_text().strip()


def open_source(registration_file, key_file, outbox_directory, *, identity):
    """Pin current cluster/node/boot, key and retained tail before NRI connection."""
    registered = json.loads(
        _owner_file(Path(registration_file), 32768), object_pairs_hook=_unique_pairs
    )
    registration(registered)
    check(identity is not None, "SourceIdentityRequired")
    identity.verify(registered)
    check(
        registered["registration"]["scope"]["boot_id"] == current_boot_id(),
        "SourceBootChanged",
    )
    raw_key = _owner_file(Path(key_file), 128).strip()
    check(re.fullmatch(rb"[a-f0-9]{64}", raw_key) is not None, "InvalidSourceKey")
    key = raw_key.decode("ascii")
    public = (
        Ed25519PrivateKey.from_private_bytes(bytes.fromhex(key))
        .public_key()
        .public_bytes(Encoding.Raw, PublicFormat.Raw)
        .hex()
    )
    check(public == registered["registration"]["public_key"], "SourceKeyMismatch")
    return registered, ObservationOutbox(outbox_directory, registered, key)


def observe(
    connection,
    outbox,
    registered,
    *,
    duration_seconds: float = 300,
    ready_receipt_path=None,
    ready_clock=None,
):
    """Run one session, retain a terminal Gap, and never reconnect or upload."""
    session = None
    try:
        registration(registered)
        check(
            outbox.registered == registered
            and outbox.private_key is not None
            and type(duration_seconds) in (int, float)
            and 0 < duration_seconds <= MAX_DURATION_SECONDS,
            "InvalidCanaryScope",
        )
        outbox.validate()
        session = NriObserverSession(
            connection,
            outbox,
            frozenset(registered["pod_uids"]),
            runtime_name=registered["runtime_name"],
            runtime_version=registered["runtime_version"],
        )
        deadline = time.monotonic() + duration_seconds
        session.start(timeout=min(2, duration_seconds))
        ready_receipt = None
        observation_end = "Unplanned"
        while session.state not in ("Closed", "Gap"):
            remaining = deadline - time.monotonic()
            if remaining <= 0:
                # A bounded capture can complete while the observation stream
                # still ends in a Gap. Never erase that continuity boundary or
                # label an interrupted/unsynchronized session as planned.
                check(session.ready and not session.decoder.partial, "CanaryDurationBeforeReady")
                previous_sequence = session.sequence
                session.close()
                check(
                    not session.sink_uncertain
                    and session.state == "Gap"
                    and session.gap_reason == "LocalClose"
                    and session.sequence == previous_sequence + 1
                    and outbox.lookup(session.session_id, session.sequence, session.head),
                    "CanaryTerminalNotDurable",
                )
                observation_end = "DurationElapsed"
                break
            session.poll(timeout=min(2, remaining), allow_idle=True)
            if session.ready and ready_receipt_path is not None and ready_receipt is None:
                from gpu_platform_agent.nri_s1_socket_lease_session import (
                    write_runtime_ready_receipt,
                )

                ready_receipt = write_runtime_ready_receipt(
                    ready_receipt_path,
                    registered,
                    session,
                    outbox_directory=outbox.directory,
                    now=None if ready_clock is None else ready_clock(),
                )
        return {
            "session_id": session.session_id,
            "state": session.state,
            "gap_reason": session.gap_reason,
            "observation_end": observation_end,
            "duration_seconds": duration_seconds,
            "sequence": session.sequence,
            "head": session.head,
            "accounting_eligible": False,
            "release_verified": False,
            "execution_enabled": False,
            "runtime_synchronized": ready_receipt is not None,
            "ready_receipt_sha256": (
                None if ready_receipt is None else ready_receipt["receipt_sha256"]
            ),
        }
    finally:
        try:
            if session is not None and session.state not in ("New", "Closed", "Gap"):
                session.close()
        finally:
            connection.close()


S1_SOCKET = "/run/nri/nri.sock"


def _dial_s1():
    """Reject a symlink or non-socket before one bounded local connection."""
    check(stat.S_ISSOCK(os.lstat(S1_SOCKET).st_mode), "SourceSocketRequired")
    connection = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
    try:
        connection.settimeout(2)
        connection.connect(S1_SOCKET)
        return connection
    except BaseException:
        connection.close()
        raise


def _claim_one_attempt(directory):
    """Burn this source's single registration attempt before socket connection."""
    directory = Path(directory)
    try:
        fd = os.open(
            directory / "canary-attempt",
            os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW | os.O_CLOEXEC,
            0o600,
        )
    except FileExistsError as error:
        raise ValueError("SourceAttemptUsed") from error
    try:
        os.write(fd, b"single-attempt\n")
        os.fsync(fd)
    finally:
        os.close(fd)
    parent = os.open(directory, os.O_RDONLY | os.O_DIRECTORY | os.O_CLOEXEC)
    try:
        os.fsync(parent)
    finally:
        os.close(parent)


def run_s1(
    registration_file,
    key_file,
    outbox_directory,
    identity_config,
    *,
    duration_seconds=300,
    ready_receipt_path=None,
):
    """Preflight current identity and retained tail before any NRI socket access."""
    # Import here to keep the fake-peer observation port independent of the HTTP port.
    from gpu_platform_agent.nri_identity import SourceIdentity

    check(
        type(duration_seconds) is int and 0 < duration_seconds <= MAX_DURATION_SECONDS,
        "InvalidCanaryScope",
    )
    identity = SourceIdentity.connect(identity_config)
    registered, outbox = open_source(
        registration_file, key_file, outbox_directory, identity=identity
    )
    try:
        outbox.validate()
        _claim_one_attempt(outbox.directory)
        options = {"duration_seconds": duration_seconds}
        if ready_receipt_path is not None:
            options["ready_receipt_path"] = ready_receipt_path
        return observe(_dial_s1(), outbox, registered, **options)
    finally:
        outbox.close()


def main(argv=None):
    from gpu_platform_agent.nri_identity import LEGACY_IDENTITY, NODE_SCOPED_IDENTITY

    parser = argparse.ArgumentParser(description="One bounded S1 NRI observation session")
    for name in (
        "registration-file",
        "key-file",
        "outbox-directory",
        "api-server",
        "ca-file",
        "ca-sha256",
        "token-file",
        "node-name",
        "principal",
    ):
        parser.add_argument("--" + name, required=True)
    parser.add_argument("--duration-seconds", type=int, default=300)
    parser.add_argument("--ready-receipt-file")
    parser.add_argument(
        "--identity-profile",
        choices=(LEGACY_IDENTITY, NODE_SCOPED_IDENTITY),
        default=LEGACY_IDENTITY,
    )
    args = parser.parse_args(argv)
    options = {"duration_seconds": args.duration_seconds}
    if args.ready_receipt_file is not None:
        options["ready_receipt_path"] = args.ready_receipt_file
    identity_config = {
        "server": args.api_server,
        "ca_file": args.ca_file,
        "ca_sha256": args.ca_sha256,
        "token_file": args.token_file,
        "node_name": args.node_name,
        "principal": args.principal,
    }
    if args.identity_profile != LEGACY_IDENTITY:
        identity_config["identity_profile"] = args.identity_profile
    result = run_s1(
        args.registration_file,
        args.key_file,
        args.outbox_directory,
        identity_config,
        **options,
    )
    print(json.dumps(result, sort_keys=True))
