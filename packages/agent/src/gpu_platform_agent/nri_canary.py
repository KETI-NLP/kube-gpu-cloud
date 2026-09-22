"""Bounded, injected-connection NRI observation canary; never opens a host socket.

Source files and the retained outbox are checked before the caller may connect.
This is not a node identity provider, installer, uploader, or allocation authority.
"""

import json
import os
import re
import stat
import time
from pathlib import Path

from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
from cryptography.hazmat.primitives.serialization import Encoding, PublicFormat
from gpu_platform_evidence.observation import check, registration

from gpu_platform_agent.nri_observer import NriObserverSession
from gpu_platform_agent.observation_outbox import ObservationOutbox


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


def observe(connection, outbox, registered, *, duration_seconds: float = 300):
    """Run one session, retain a terminal Gap, and never reconnect or upload."""
    session = None
    try:
        registration(registered)
        check(
            outbox.registered == registered
            and outbox.private_key is not None
            and type(duration_seconds) in (int, float)
            and 0 < duration_seconds <= 300,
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
        while session.state not in ("Closed", "Gap"):
            remaining = deadline - time.monotonic()
            if remaining <= 0:
                session.close()
                break
            session.poll(timeout=min(2, remaining), allow_idle=True)
        return {
            "session_id": session.session_id,
            "state": session.state,
            "gap_reason": session.gap_reason,
            "sequence": session.sequence,
            "head": session.head,
            "accounting_eligible": False,
            "release_verified": False,
            "execution_enabled": False,
        }
    finally:
        try:
            if session is not None and session.state not in ("New", "Closed", "Gap"):
                session.close()
        finally:
            connection.close()
