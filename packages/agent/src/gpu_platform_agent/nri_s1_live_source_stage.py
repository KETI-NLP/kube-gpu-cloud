"""Stage one exact live-LWS source and one private projected identity.

The source action is the only writer used by the bounded hostPath stage Job.  It
accepts an empty ``DirectoryOrCreate`` child, changes only that child to UID/GID
10001 mode 0700, writes the already-bound source material, and prepares the
existing durable socket-session journal.  It never changes the socket.

The identity action runs in a separate init container without hostPath mounts. It
copies a projected token and CA into an emptyDir as UID/GID 10001 mode 0600 so the
observer never consumes Kubernetes' root-owned projected token directly.
"""

import argparse
import hashlib
import json
import os
import re
import signal
import stat
from pathlib import Path

from gpu_platform_evidence import canonical, digest
from gpu_platform_evidence.observation import check, registration

from gpu_platform_agent.nri_live_registration import validate_live_source_bundle
from gpu_platform_agent.nri_s1_socket_lease import S1_OBSERVER_UID
from gpu_platform_agent.nri_s1_socket_lease_session import (
    PLAN_NAME,
    prepare_session,
    run_session,
    session_status,
)

SOURCE_CONTRACT = "gpu-platform-nri-s1-live-source-stage/v1"
IDENTITY_CONTRACT = "gpu-platform-nri-s1-live-identity-stage/v1"
JOURNAL_PARENT = Path("/var/lib/gpu-platform/boundary-observer")
SOURCE_MARKER = "live-source-stage.json"
IDENTITY_MARKER = "live-identity-stage.json"
SOURCE_FILES = ("binding.json", "registration.json", "private.key")
IDENTITY_FILES = ("ca.crt", "token")
SHA256 = re.compile(r"[a-f0-9]{64}\Z")
MAX_SOURCE_FILE = 64 * 1024
MAX_CA_FILE = 64 * 1024
MAX_TOKEN_FILE = 32 * 1024


class _TerminationRequested(BaseException):
    """Turn kubelet SIGTERM into a restart of the durable restore path."""


def _absolute(path, reason):
    path = Path(path)
    check(path.is_absolute() and ".." not in path.parts, reason)
    return path


def _bounded_input(path, maximum, reason):
    """Read a bounded projected-volume input; Kubernetes may expose it as a symlink."""
    path = _absolute(path, reason)
    try:
        raw = path.read_bytes()
    except OSError as error:
        raise ValueError(reason) from error
    check(0 < len(raw) <= maximum, reason)
    return raw


def _directory(path, reason):
    path = _absolute(path, reason)
    try:
        info = os.lstat(path)
    except OSError as error:
        raise ValueError(reason) from error
    check(stat.S_ISDIR(info.st_mode), reason)
    return path, info


def _write_owned(path, raw, *, uid, gid):
    try:
        descriptor = os.open(
            path,
            os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW | os.O_CLOEXEC,
            0o600,
        )
    except OSError as error:
        raise ValueError("S1LiveStageWriteFailed") from error
    try:
        offset = 0
        while offset < len(raw):
            written = os.write(descriptor, raw[offset:])
            check(written > 0, "S1LiveStageWriteFailed")
            offset += written
        os.fsync(descriptor)
        os.fchown(descriptor, uid, gid)
        os.fchmod(descriptor, 0o600)
        info = os.fstat(descriptor)
        check(
            stat.S_ISREG(info.st_mode)
            and info.st_uid == uid
            and info.st_gid == gid
            and info.st_nlink == 1
            and stat.S_IMODE(info.st_mode) == 0o600
            and info.st_size == len(raw),
            "S1LiveStageWriteFailed",
        )
    finally:
        os.close(descriptor)


def _read_owned(path, *, uid, maximum, reason):
    try:
        descriptor = os.open(path, os.O_RDONLY | os.O_NOFOLLOW | os.O_CLOEXEC)
    except OSError as error:
        raise ValueError(reason) from error
    try:
        info = os.fstat(descriptor)
        check(
            stat.S_ISREG(info.st_mode)
            and info.st_uid == uid
            and info.st_gid == uid
            and info.st_nlink == 1
            and stat.S_IMODE(info.st_mode) == 0o600
            and 0 < info.st_size <= maximum,
            reason,
        )
        raw = os.read(descriptor, maximum + 1)
        check(len(raw) == info.st_size and not os.read(descriptor, 1), reason)
        return raw
    finally:
        os.close(descriptor)


def _fsync_directory(path):
    descriptor = os.open(path, os.O_RDONLY | os.O_DIRECTORY | os.O_CLOEXEC)
    try:
        os.fsync(descriptor)
    finally:
        os.close(descriptor)


def _set_private_directory(
    path,
    info,
    *,
    uid,
    gid,
    initial_uid=0,
    initial_gid=0,
    initial_reason,
    final_reason,
):
    if info.st_uid == uid and info.st_gid == gid and stat.S_IMODE(info.st_mode) == 0o700:
        return False
    check(
        info.st_uid == initial_uid
        and info.st_gid == initial_gid
        and stat.S_IMODE(info.st_mode) == 0o755,
        initial_reason,
    )
    os.chown(path, uid, gid, follow_symlinks=False)
    os.chmod(path, 0o700, follow_symlinks=False)
    final = os.lstat(path)
    check(
        stat.S_ISDIR(final.st_mode)
        and final.st_uid == uid
        and final.st_gid == gid
        and stat.S_IMODE(final.st_mode) == 0o700,
        final_reason,
    )
    return True


def _source_value(binding, registered):
    source = registered["registration"]
    return {
        "contract": SOURCE_CONTRACT,
        "source_id": source["source_id"],
        "epoch": source["epoch"],
        "registration_digest": digest(registered),
        "binding_digest": digest(binding),
        "node_uid": source["scope"]["node_uid"],
        "boot_id": source["scope"]["boot_id"],
        "source_uid": S1_OBSERVER_UID,
        "source_gid": S1_OBSERVER_UID,
        "source_mode": 0o700,
        "private_files_mode": 0o600,
        "socket_changed": False,
        "allocation_or_fence_authority": False,
        "accounting_or_credit_authority": False,
    }


def stage_source_material(
    *,
    binding_file,
    registration_file,
    private_key_file,
    journal_directory,
    expected_source_id,
    expected_uid=S1_OBSERVER_UID,
    expected_parent=JOURNAL_PARENT,
    expected_initial_uid=0,
    expected_initial_gid=0,
):
    """Create or exactly resume the private source child; never touch the socket."""
    check(type(expected_uid) is int and expected_uid >= 0, "S1LiveSourceStageIdentityInvalid")
    binding_raw = _bounded_input(binding_file, MAX_SOURCE_FILE, "S1LiveSourceInputInvalid")
    registration_raw = _bounded_input(
        registration_file, MAX_SOURCE_FILE, "S1LiveSourceInputInvalid"
    )
    private_key_raw = _bounded_input(private_key_file, 128, "S1LiveSourceInputInvalid")
    binding, registered, _private_key = validate_live_source_bundle(
        binding_raw, registration_raw, private_key_raw
    )
    source_id = registered["registration"]["source_id"]
    check(source_id == expected_source_id, "S1LiveSourceIdentityChanged")
    directory, info = _directory(journal_directory, "S1LiveSourceDirectoryInvalid")
    parent = _absolute(expected_parent, "S1LiveSourceDirectoryInvalid")
    check(
        directory.parent == parent and directory.name == source_id, "S1LiveSourceDirectoryInvalid"
    )
    names = sorted(row.name for row in directory.iterdir())
    fresh = not names
    if fresh:
        changed = _set_private_directory(
            directory,
            info,
            uid=expected_uid,
            gid=expected_uid,
            initial_uid=expected_initial_uid,
            initial_gid=expected_initial_gid,
            initial_reason="S1LiveSourceDirectoryInitialStateInvalid",
            final_reason="S1LiveSourceDirectoryPrivateStateInvalid",
        )
        check(changed, "S1LiveSourceDirectoryInitialStateInvalid")
        values = {
            "binding.json": binding_raw,
            "registration.json": registration_raw,
            "private.key": private_key_raw,
        }
        for name in SOURCE_FILES:
            _write_owned(directory / name, values[name], uid=expected_uid, gid=expected_uid)
        marker = _source_value(binding, registered)
        marker["source_uid"] = expected_uid
        marker["source_gid"] = expected_uid
        _write_owned(
            directory / SOURCE_MARKER,
            canonical(marker) + b"\n",
            uid=expected_uid,
            gid=expected_uid,
        )
        _fsync_directory(directory)
    else:
        check(
            info.st_uid == expected_uid
            and info.st_gid == expected_uid
            and stat.S_IMODE(info.st_mode) == 0o700
            and names == sorted((*SOURCE_FILES, SOURCE_MARKER)),
            "S1LiveSourcePartialOrChanged",
        )
        expected = {
            "binding.json": binding_raw,
            "registration.json": registration_raw,
            "private.key": private_key_raw,
        }
        for name in SOURCE_FILES:
            check(
                _read_owned(
                    directory / name,
                    uid=expected_uid,
                    maximum=MAX_SOURCE_FILE,
                    reason="S1LiveSourcePartialOrChanged",
                )
                == expected[name],
                "S1LiveSourcePartialOrChanged",
            )
        marker_raw = _read_owned(
            directory / SOURCE_MARKER,
            uid=expected_uid,
            maximum=MAX_SOURCE_FILE,
            reason="S1LiveSourcePartialOrChanged",
        )
        marker = _source_value(binding, registered)
        marker["source_uid"] = expected_uid
        marker["source_gid"] = expected_uid
        check(marker_raw == canonical(marker) + b"\n", "S1LiveSourcePartialOrChanged")
    return {
        **_source_value(binding, registered),
        "source_uid": expected_uid,
        "source_gid": expected_uid,
        "journal_directory": str(directory),
        "resumed": not fresh,
    }, registered


def _identity_value(ca_raw, *, uid):
    return {
        "contract": IDENTITY_CONTRACT,
        "ca_sha256": hashlib.sha256(ca_raw).hexdigest(),
        "identity_uid": uid,
        "identity_gid": uid,
        "identity_mode": 0o700,
        "credential_mode": 0o600,
        "token_hash_recorded": False,
        "host_path_mounted": False,
    }


def stage_projected_identity(
    *,
    token_file,
    ca_file,
    output_directory,
    expected_ca_sha256,
    expected_uid=S1_OBSERVER_UID,
    expected_initial_uid=0,
    expected_initial_gid=0,
):
    """Copy projected identity to an owner-only memory volume with no host mount."""
    check(
        type(expected_ca_sha256) is str and SHA256.fullmatch(expected_ca_sha256),
        "S1LiveIdentityCAInvalid",
    )
    token = _bounded_input(token_file, MAX_TOKEN_FILE, "S1LiveIdentityTokenInvalid")
    ca_raw = _bounded_input(ca_file, MAX_CA_FILE, "S1LiveIdentityCAInvalid")
    check(
        hashlib.sha256(ca_raw).hexdigest() == expected_ca_sha256,
        "S1LiveIdentityCAInvalid",
    )
    try:
        token_text = token.decode("ascii")
    except UnicodeDecodeError as error:
        raise ValueError("S1LiveIdentityTokenInvalid") from error
    check(
        token_text == token_text.strip()
        and 0 < len(token_text) <= MAX_TOKEN_FILE
        and all(0x21 <= ord(character) <= 0x7E for character in token_text),
        "S1LiveIdentityTokenInvalid",
    )
    directory = _absolute(output_directory, "S1LiveIdentityDirectoryInvalid")
    try:
        info = os.lstat(directory)
    except FileNotFoundError:
        try:
            parent = os.lstat(directory.parent)
            check(
                stat.S_ISDIR(parent.st_mode) and parent.st_uid == 0,
                "S1LiveIdentityDirectoryInvalid",
            )
            os.mkdir(directory, 0o755)
            info = os.lstat(directory)
        except (OSError, ValueError) as error:
            raise ValueError("S1LiveIdentityDirectoryInvalid") from error
    except OSError as error:
        raise ValueError("S1LiveIdentityDirectoryInvalid") from error
    check(stat.S_ISDIR(info.st_mode), "S1LiveIdentityDirectoryInvalid")
    names = sorted(row.name for row in directory.iterdir())
    fresh = not names
    if fresh:
        changed = _set_private_directory(
            directory,
            info,
            uid=expected_uid,
            gid=expected_uid,
            initial_uid=expected_initial_uid,
            initial_gid=expected_initial_gid,
            initial_reason="S1LiveIdentityDirectoryInitialStateInvalid",
            final_reason="S1LiveIdentityDirectoryPrivateStateInvalid",
        )
        check(changed, "S1LiveIdentityDirectoryInitialStateInvalid")
        _write_owned(directory / "ca.crt", ca_raw, uid=expected_uid, gid=expected_uid)
        _write_owned(directory / "token", token, uid=expected_uid, gid=expected_uid)
        marker = _identity_value(ca_raw, uid=expected_uid)
        _write_owned(
            directory / IDENTITY_MARKER,
            canonical(marker) + b"\n",
            uid=expected_uid,
            gid=expected_uid,
        )
        _fsync_directory(directory)
    else:
        check(
            info.st_uid == expected_uid
            and info.st_gid == expected_uid
            and stat.S_IMODE(info.st_mode) == 0o700
            and names == sorted((*IDENTITY_FILES, IDENTITY_MARKER)),
            "S1LiveIdentityPartialOrChanged",
        )
        check(
            _read_owned(
                directory / "ca.crt",
                uid=expected_uid,
                maximum=MAX_CA_FILE,
                reason="S1LiveIdentityPartialOrChanged",
            )
            == ca_raw
            and _read_owned(
                directory / "token",
                uid=expected_uid,
                maximum=MAX_TOKEN_FILE,
                reason="S1LiveIdentityPartialOrChanged",
            )
            == token
            and _read_owned(
                directory / IDENTITY_MARKER,
                uid=expected_uid,
                maximum=MAX_SOURCE_FILE,
                reason="S1LiveIdentityPartialOrChanged",
            )
            == canonical(_identity_value(ca_raw, uid=expected_uid)) + b"\n",
            "S1LiveIdentityPartialOrChanged",
        )
    return {
        **_identity_value(ca_raw, uid=expected_uid),
        "output_directory": str(directory),
        "resumed": not fresh,
    }


def _source_registration(path):
    raw = _read_owned(
        path,
        uid=S1_OBSERVER_UID,
        maximum=MAX_SOURCE_FILE,
        reason="S1LiveSourceRegistrationInvalid",
    )
    try:
        value = json.loads(raw)
    except (json.JSONDecodeError, UnicodeDecodeError) as error:
        raise ValueError("S1LiveSourceRegistrationInvalid") from error
    registration(value)
    return value


def coordinate_live_session(
    *, registration_file, journal_directory, attempt_id, ready_timeout_seconds
):
    """Prepare once at Pod start, apply once, observe ready, and restore the socket."""
    registered = _source_registration(registration_file)
    directory = _absolute(journal_directory, "S1LiveSourceDirectoryInvalid")
    if not (directory / PLAN_NAME).exists():
        prepare_session(
            directory,
            registered,
            attempt_id=attempt_id,
            timeout_seconds=ready_timeout_seconds,
        )
    previous_handler = signal.getsignal(signal.SIGTERM)

    def termination_requested(_signum, _frame):
        raise _TerminationRequested

    signal.signal(signal.SIGTERM, termination_requested)
    try:
        try:
            result = run_session(directory, registered, attempt_id=attempt_id)
        except _TerminationRequested:
            # A native sidecar is terminated after the main observer exits.  Ignore
            # another SIGTERM during the bounded recovery pass and resume from the
            # immutable plan/hash-chain instead of leaving the socket leased.
            signal.signal(signal.SIGTERM, signal.SIG_IGN)
            result = run_session(directory, registered, attempt_id=attempt_id)
    finally:
        signal.signal(signal.SIGTERM, previous_handler)
    check(result["socket_restored"] is True, "S1LiveSessionRestoreIncomplete")
    return result


def live_session_started(*, registration_file, journal_directory):
    """Exit-probe state: only a current leased socket may start the observer."""
    registered = _source_registration(registration_file)
    status = session_status(journal_directory, registered)
    check(
        status["lease"]["state"] == "Leased"
        and status["lease"]["physical_state"] == "Leased"
        and status["lease"]["currentness_verified"] is True
        and status["decision"] is None
        and status["accepted"] is False,
        "S1LiveSessionNotStarted",
    )
    return {
        "source_id": status["source_id"],
        "attempt_id": status["attempt_id"],
        "lease_event_head": status["lease"]["event_head"],
        "socket_leased": True,
        "allocation_or_fence_authority": False,
        "accounting_or_credit_authority": False,
    }


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    actions = parser.add_subparsers(dest="action", required=True)
    source = actions.add_parser("source")
    source.add_argument("--binding-file", required=True)
    source.add_argument("--registration-file", required=True)
    source.add_argument("--private-key-file", required=True)
    source.add_argument("--journal-directory", required=True)
    source.add_argument("--expected-source-id", required=True)
    identity = actions.add_parser("identity")
    identity.add_argument("--token-file", required=True)
    identity.add_argument("--ca-file", required=True)
    identity.add_argument("--output-directory", required=True)
    identity.add_argument("--expected-ca-sha256", required=True)
    coordinate = actions.add_parser("coordinate")
    coordinate.add_argument("--registration-file", required=True)
    coordinate.add_argument("--journal-directory", required=True)
    coordinate.add_argument("--attempt-id", required=True)
    coordinate.add_argument("--ready-timeout-seconds", required=True, type=int)
    gate = actions.add_parser("gate")
    gate.add_argument("--registration-file", required=True)
    gate.add_argument("--journal-directory", required=True)
    args = parser.parse_args(argv)
    if args.action == "identity":
        result = stage_projected_identity(
            token_file=args.token_file,
            ca_file=args.ca_file,
            output_directory=args.output_directory,
            expected_ca_sha256=args.expected_ca_sha256,
        )
    elif args.action == "source":
        result, _registered = stage_source_material(
            binding_file=args.binding_file,
            registration_file=args.registration_file,
            private_key_file=args.private_key_file,
            journal_directory=args.journal_directory,
            expected_source_id=args.expected_source_id,
        )
        result = {**result, "session_prepared": False}
    elif args.action == "coordinate":
        result = coordinate_live_session(
            registration_file=args.registration_file,
            journal_directory=args.journal_directory,
            attempt_id=args.attempt_id,
            ready_timeout_seconds=args.ready_timeout_seconds,
        )
    else:
        result = live_session_started(
            registration_file=args.registration_file,
            journal_directory=args.journal_directory,
        )
    print(json.dumps(result, sort_keys=True))


if __name__ == "__main__":
    main()
