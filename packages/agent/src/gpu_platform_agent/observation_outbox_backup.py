"""Offline custody of an existing signed outbox; no signing key, replay or activation."""

import argparse
import hashlib
import json
import os
import re
import sqlite3
import stat
from pathlib import Path

from gpu_platform_evidence import canonical, digest
from gpu_platform_evidence.observation import check

from gpu_platform_agent.nri_s1_install_journal import _private_directory
from gpu_platform_agent.observation_outbox import inspect_retained_outbox, read_registration
from gpu_platform_agent.strict_json import decode_json, decode_retained_json

CONTRACT = "gpu-platform-observation-outbox-custody/v1"
DENIED = {
    "private_key_copied": False,
    "private_key_recovery_validated": False,
    "current_registration_validated": False,
    "writer_quiescence_proven": False,
    "central_database_binding_accepted": False,
    "external_joint_recovery_accepted": False,
    "normal_process_start_allowed": False,
    "credential_issuance_allowed": False,
    "execution_dispatch_allowed": False,
    "unknown_state_release_authorized": False,
    "physical_release_verified": False,
    "accounting_eligible": False,
    "support_accepted": False,
}


def _sha(raw):
    return hashlib.sha256(raw).hexdigest()


def _digest(value):
    check(isinstance(value, str) and re.fullmatch(r"[a-f0-9]{64}", value), "CustodyDigestInvalid")


def _path(path):
    path = Path(path)
    check(path.is_absolute() and ".." not in path.parts, "CustodyPathInvalid")
    check(not any(p.is_symlink() for p in (path, *path.parents)), "CustodySymlink")
    return path


def _pin(path):
    s = path.lstat()
    return (
        s.st_dev,
        s.st_ino,
        s.st_uid,
        s.st_mode,
        s.st_nlink,
        s.st_size,
        s.st_mtime_ns,
        s.st_ctime_ns,
    )


def _read_private(path, owner, limit, reason):
    # NONBLOCK prevents a swapped FIFO from hanging before the regular-file check.
    fd = os.open(path, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK | os.O_CLOEXEC)
    try:
        info = os.fstat(fd)
        check(
            stat.S_ISREG(info.st_mode)
            and info.st_uid == owner
            and info.st_nlink == 1
            and info.st_mode & 0o077 == 0
            and 0 < info.st_size <= limit,
            reason,
        )
        raw = os.read(fd, limit + 1)
        check(len(raw) == info.st_size and not os.read(fd, 1), reason)
        return raw
    finally:
        os.close(fd)


def _sync(path):
    fd = os.open(path, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW | os.O_CLOEXEC)
    try:
        os.fsync(fd)
    finally:
        os.close(fd)


def _write(path, raw):
    fd = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW, 0o600)
    with os.fdopen(fd, "wb") as stream:
        stream.write(raw)
        stream.flush()
        os.fsync(stream.fileno())


def _summary(directory, registered):
    report = inspect_retained_outbox(directory, registered, expected_uid=os.geteuid())
    path = directory / "observation.sqlite"
    with sqlite3.connect(path.as_uri() + "?mode=ro&immutable=1", uri=True) as connection:
        connection.execute("PRAGMA trusted_schema=OFF")
        terminal = {
            item["session_id"]: decode_retained_json(
                connection.execute(
                    "SELECT raw FROM batches WHERE session=? AND seq=?",
                    (item["session_id"], item["head_sequence"]),
                ).fetchone()[0]
            )["kind"]
            for item in report["sessions"]
        }
    check(
        inspect_retained_outbox(directory, registered, expected_uid=os.geteuid()) == report,
        "CustodyCopyChanged",
    )
    return {
        "outbox": report,
        "terminal_kinds": terminal,
        "registration_digest": digest(registered),
        "public_key_reference_sha256": _sha(registered["registration"]["public_key"].encode()),
    }


def capture_outbox_custody(
    source, registration_file, registration_sha256, outbox_sha256, output, *, expected_uid
):
    """Copy only two named files after verifying the ORIGINAL signed bytes/ACKs.

    A failed attempt leaves its partial private directory for investigation. No
    retry adopts it; a new output is required. Source credentials are not inputs.
    """
    _digest(registration_sha256)
    _digest(outbox_sha256)
    source, registration_file, output = map(_path, (source, registration_file, output))
    check(
        not output.is_relative_to(source) and not source.is_relative_to(output),
        "CustodyOutputOverlapsSource",
    )
    _private_directory(output.parent)
    registered = read_registration(registration_file)
    registration_raw = _read_private(
        registration_file, os.geteuid(), 32768, "CustodyRegistrationInvalid"
    )
    check(
        _sha(registration_raw) == registration_sha256
        and decode_json(registration_raw, "custody registration") == registered,
        "CustodyRegistrationChanged",
    )
    pin = _pin(source / "observation.sqlite")
    parent_pin = _pin(source)
    before = inspect_retained_outbox(source, registered, expected_uid=expected_uid)
    check(before["database_sha256"] == outbox_sha256, "CustodySourceChanged")
    raw = _read_private(
        source / "observation.sqlite", expected_uid, 134217728, "CustodySourceChanged"
    )
    check(
        _sha(raw) == outbox_sha256 and _pin(source / "observation.sqlite") == pin,
        "CustodySourceChanged",
    )
    output.mkdir(mode=0o700)
    (output / "outbox").mkdir(mode=0o700)
    _sync(output.parent)
    _write(output / "registration.json", registration_raw)
    _write(output / "outbox/observation.sqlite", raw)
    _sync(output / "outbox")
    copied = _summary(output / "outbox", registered)
    check(
        copied["outbox"] == before
        and inspect_retained_outbox(source, registered, expected_uid=expected_uid) == before
        and _pin(source / "observation.sqlite") == pin
        and _pin(source) == parent_pin,
        "CustodySourceChanged",
    )
    check(
        _read_private(registration_file, os.geteuid(), 32768, "CustodyRegistrationChanged")
        == registration_raw,
        "CustodyRegistrationChanged",
    )
    receipt = {
        "contract": CONTRACT,
        "registration_sha256": registration_sha256,
        "source_outbox_sha256": outbox_sha256,
        **copied,
        **DENIED,
    }
    _write(output / "receipt.json", canonical(receipt))
    _sync(output)
    return verify_outbox_custody(output, digest(receipt))


def verify_outbox_custody(directory, receipt_sha256):
    """Verify the retained copy without the original host, keys or network."""
    _digest(receipt_sha256)
    directory = _path(directory)
    _private_directory(directory)
    check(
        {p.name for p in directory.iterdir()} == {"registration.json", "outbox", "receipt.json"},
        "CustodyIncomplete",
    )
    _private_directory(directory / "outbox")
    check(
        {p.name for p in (directory / "outbox").iterdir()} == {"observation.sqlite"},
        "CustodyIncomplete",
    )
    raw = _read_private(directory / "receipt.json", os.geteuid(), 1048576, "CustodyReceiptInvalid")
    receipt = decode_json(raw, "custody receipt")
    check(_sha(raw) == receipt_sha256 and canonical(receipt) == raw, "CustodyReceiptChanged")
    reg_raw = _read_private(
        directory / "registration.json", os.geteuid(), 32768, "CustodyRegistrationInvalid"
    )
    registered = read_registration(directory / "registration.json")
    summary = _summary(directory / "outbox", registered)
    expected = {
        "contract": CONTRACT,
        "registration_sha256": _sha(reg_raw),
        "source_outbox_sha256": summary["outbox"]["database_sha256"],
        **summary,
        **DENIED,
    }
    check(raw == canonical(expected), "CustodyReceiptChanged")
    return {**receipt, "receipt_sha256": receipt_sha256}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="action", required=True)
    capture = sub.add_parser("capture")
    capture.add_argument("--source", type=Path, required=True)
    capture.add_argument("--registration", type=Path, required=True)
    capture.add_argument("--registration-sha256", required=True)
    capture.add_argument("--outbox-sha256", required=True)
    capture.add_argument("--expected-uid", type=int, required=True)
    capture.add_argument("--output", type=Path, required=True)
    verify = sub.add_parser("verify")
    verify.add_argument("--directory", type=Path, required=True)
    verify.add_argument("--receipt-sha256", required=True)
    args = parser.parse_args()
    try:
        if args.action == "capture":
            result = capture_outbox_custody(
                args.source,
                args.registration,
                args.registration_sha256,
                args.outbox_sha256,
                args.output,
                expected_uid=args.expected_uid,
            )
        else:
            result = verify_outbox_custody(args.directory, args.receipt_sha256)
    except Exception as error:
        parser.error(type(error).__name__ + ": observation custody failed")
    print(json.dumps(result, sort_keys=True))


if __name__ == "__main__":
    main()
