"""Coordinate one synchronized NRI session with an exact, promptly restored socket lease.

The observer writes a durable ready receipt only after Register, Configure and the final
Synchronize response have completed.  A root helper records that receipt before restoring
the same socket inode.  None of these records grants allocation, fencing, release, GPU, or
accounting authority.
"""

import fcntl
import json
import os
import re
import stat
import time
from datetime import UTC, datetime, timedelta
from pathlib import Path
from uuid import UUID

from gpu_platform_evidence import canonical, digest
from gpu_platform_evidence.observation import check, registration

from gpu_platform_agent.nri_s1_socket_lease import (
    S1_OBSERVER_UID,
    S1_POLICY,
    S1_SOCKET,
    ZERO,
    S1SocketLease,
    _private_directory,
    _socket_metadata,
    current_boot_id,
)
from gpu_platform_agent.strict_json import decode_json

READY_CONTRACT = "gpu-platform-nri-s1-runtime-ready/v1"
PLAN_CONTRACT = "gpu-platform-nri-s1-socket-lease-session-plan/v1"
DECISION_CONTRACT = "gpu-platform-nri-s1-socket-lease-session-decision/v1"
RECEIPT_CONTRACT = "gpu-platform-nri-s1-socket-lease-session-receipt/v1"
READY_NAME = "nri-runtime-ready.json"
PLAN_NAME = "socket-lease-session-plan.json"
DECISION_NAME = "socket-lease-session-decision.json"
RECEIPT_NAME = "socket-lease-session-receipt.json"
SHA256 = re.compile(r"[a-f0-9]{64}\Z")
MAX_FILE = 32768


def _uuid(value, reason):
    try:
        check(type(value) is str and str(UUID(value)) == value, reason)
    except (TypeError, ValueError, AttributeError):
        raise ValueError(reason) from None
    return value


def _time(value, reason):
    check(type(value) is str and value.endswith("+00:00"), reason)
    try:
        parsed = datetime.fromisoformat(value)
    except ValueError as error:
        raise ValueError(reason) from error
    check(parsed.tzinfo == UTC and parsed.isoformat() == value, reason)
    return parsed


def _now(value=None):
    value = datetime.now(UTC) if value is None else value
    check(type(value) is datetime and value.tzinfo == UTC, "S1SocketLeaseSessionTimeInvalid")
    return value


def _bounded_private(path, *, expected_uid, maximum=MAX_FILE):
    path = Path(path)
    check(path.is_absolute() and ".." not in path.parts, "S1SocketLeaseSessionFileInvalid")
    descriptor = os.open(path, os.O_RDONLY | os.O_NOFOLLOW | os.O_CLOEXEC)
    try:
        info = os.fstat(descriptor)
        check(
            stat.S_ISREG(info.st_mode)
            and info.st_uid == expected_uid
            and info.st_nlink == 1
            and stat.S_IMODE(info.st_mode) == 0o600
            and 0 < info.st_size <= maximum,
            "S1SocketLeaseSessionFileInvalid",
        )
        raw = os.read(descriptor, maximum + 1)
        check(
            len(raw) == info.st_size and not os.read(descriptor, 1),
            "S1SocketLeaseSessionFileInvalid",
        )
        return raw
    finally:
        os.close(descriptor)


def _write_new(path, value, *, parent_uid):
    path = Path(path)
    check(path.is_absolute() and ".." not in path.parts, "S1SocketLeaseSessionFileInvalid")
    parent = os.lstat(path.parent)
    check(
        stat.S_ISDIR(parent.st_mode)
        and parent.st_uid == parent_uid
        and stat.S_IMODE(parent.st_mode) == 0o700,
        "S1SocketLeaseSessionDirectoryInvalid",
    )
    raw = canonical(value) + b"\n"
    check(len(raw) <= MAX_FILE, "S1SocketLeaseSessionFileInvalid")
    descriptor = os.open(
        path,
        os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW | os.O_CLOEXEC,
        0o600,
    )
    try:
        offset = 0
        while offset < len(raw):
            written = os.write(descriptor, raw[offset:])
            check(written > 0, "S1SocketLeaseSessionWriteFailed")
            offset += written
        os.fsync(descriptor)
        info = os.fstat(descriptor)
        check(
            info.st_uid == os.geteuid()
            and info.st_nlink == 1
            and stat.S_IMODE(info.st_mode) == 0o600
            and info.st_size == len(raw),
            "S1SocketLeaseSessionWriteFailed",
        )
    finally:
        os.close(descriptor)
    parent_descriptor = os.open(path.parent, os.O_RDONLY | os.O_DIRECTORY | os.O_CLOEXEC)
    try:
        os.fsync(parent_descriptor)
    finally:
        os.close(parent_descriptor)
    return digest(value)


def _registered_identity(registered):
    registration(registered)
    source = registered["registration"]
    scope = source["scope"]
    return {
        "registration_digest": digest(registered),
        "source_id": source["source_id"],
        "epoch": source["epoch"],
        "revision": source["revision"],
        "node_uid": scope["node_uid"],
        "boot_id": scope["boot_id"],
    }


def write_runtime_ready_receipt(path, registered, session, *, outbox_directory, now=None):
    """Durably signal that NRI registration and final synchronization completed."""
    identity = _registered_identity(registered)
    outbox_directory = Path(outbox_directory)
    path = Path(path)
    check(
        path == outbox_directory.parent / READY_NAME
        and outbox_directory.name == "outbox"
        and path.parent.is_absolute(),
        "S1RuntimeReadyPathInvalid",
    )
    check(
        session.ready is True
        and session.state == "Observing"
        and type(session.sequence) is int
        and session.sequence >= 2
        and type(session.head) is str
        and SHA256.fullmatch(session.head) is not None,
        "S1RuntimeNotSynchronized",
    )
    value = {
        "contract": READY_CONTRACT,
        **identity,
        "session_id": _uuid(session.session_id, "S1RuntimeReadyInvalid"),
        "sequence": session.sequence,
        "head": session.head,
        "ready_at": _now(now).isoformat(),
        "state": "Observing",
        "socket_connection_established": True,
        "runtime_synchronized": True,
        "accounting_eligible": False,
        "release_verified": False,
        "execution_enabled": False,
    }
    receipt_sha256 = _write_new(path, value, parent_uid=os.geteuid())
    return {**value, "receipt_sha256": receipt_sha256}


def _validate_ready(value, registered, plan):
    identity = _registered_identity(registered)
    expected = {
        "contract",
        *identity,
        "session_id",
        "sequence",
        "head",
        "ready_at",
        "state",
        "socket_connection_established",
        "runtime_synchronized",
        "accounting_eligible",
        "release_verified",
        "execution_enabled",
    }
    check(type(value) is dict and set(value) == expected, "S1RuntimeReadyInvalid")
    check(
        all(value[key] == expected_value for key, expected_value in identity.items())
        and value["contract"] == READY_CONTRACT
        and _uuid(value["session_id"], "S1RuntimeReadyInvalid")
        and type(value["sequence"]) is int
        and value["sequence"] >= 2
        and type(value["head"]) is str
        and SHA256.fullmatch(value["head"]) is not None
        and value["state"] == "Observing"
        and value["socket_connection_established"] is True
        and value["runtime_synchronized"] is True
        and value["accounting_eligible"] is False
        and value["release_verified"] is False
        and value["execution_enabled"] is False,
        "S1RuntimeReadyInvalid",
    )
    ready_at = _time(value["ready_at"], "S1RuntimeReadyInvalid")
    check(
        _time(plan["issued_at"], "S1SocketLeaseSessionPlanInvalid")
        <= ready_at
        <= _time(plan["deadline"], "S1SocketLeaseSessionPlanInvalid"),
        "S1RuntimeReadyOutsideLeaseWindow",
    )
    return value


def _plan(directory, registered, attempt_id, timeout_seconds, socket_path, policy, now):
    identity = _registered_identity(registered)
    check(
        type(timeout_seconds) is int and 1 <= timeout_seconds <= 30,
        "S1SocketLeaseSessionTimeoutInvalid",
    )
    attempt_id = _uuid(attempt_id, "S1SocketLeaseSessionAttemptInvalid")
    actual = _socket_metadata(socket_path)
    check(actual is not None, "S1SocketLeaseTargetChanged")
    check(
        actual["uid"] == policy["original_uid"]
        and actual["gid"] == policy["original_gid"]
        and actual["mode"] == policy["original_mode"],
        "S1SocketLeaseOriginalMismatch",
    )
    return {
        "contract": PLAN_CONTRACT,
        "attempt_id": attempt_id,
        **identity,
        "socket_path": str(socket_path),
        "original_socket": actual,
        "policy": dict(policy),
        "ready_file": str(Path(directory) / READY_NAME),
        "timeout_seconds": timeout_seconds,
        "issued_at": now.isoformat(),
        "deadline": (now + timedelta(seconds=timeout_seconds)).isoformat(),
        "runtime_authority": False,
        "allocation_or_fence_authority": False,
        "gpu_released": False,
        "accounting_touched": False,
    }


def _validate_plan(value, registered, *, directory, attempt_id=None):
    identity = _registered_identity(registered)
    keys = {
        "contract",
        "attempt_id",
        *identity,
        "socket_path",
        "original_socket",
        "policy",
        "ready_file",
        "timeout_seconds",
        "issued_at",
        "deadline",
        "runtime_authority",
        "allocation_or_fence_authority",
        "gpu_released",
        "accounting_touched",
    }
    check(type(value) is dict and set(value) == keys, "S1SocketLeaseSessionPlanInvalid")
    issued = _time(value["issued_at"], "S1SocketLeaseSessionPlanInvalid")
    deadline = _time(value["deadline"], "S1SocketLeaseSessionPlanInvalid")
    check(
        value["contract"] == PLAN_CONTRACT
        and all(value[key] == expected for key, expected in identity.items())
        and _uuid(value["attempt_id"], "S1SocketLeaseSessionPlanInvalid")
        and (attempt_id is None or value["attempt_id"] == attempt_id)
        and value["socket_path"] == str(Path(value["socket_path"]))
        and Path(value["socket_path"]).is_absolute()
        and ".." not in Path(value["socket_path"]).parts
        and type(value["original_socket"]) is dict
        and set(value["original_socket"]) == {"device", "inode", "uid", "gid", "mode", "ctime_ns"}
        and all(type(item) is int and item >= 0 for item in value["original_socket"].values())
        and type(value["policy"]) is dict
        and set(value["policy"])
        == {"original_uid", "original_gid", "original_mode", "leased_gid", "leased_mode"}
        and all(type(item) is int and item >= 0 for item in value["policy"].values())
        and value["ready_file"] == str(Path(directory) / READY_NAME)
        and type(value["timeout_seconds"]) is int
        and 1 <= value["timeout_seconds"] <= 30
        and deadline == issued + timedelta(seconds=value["timeout_seconds"])
        and all(
            value[field] is False
            for field in (
                "runtime_authority",
                "allocation_or_fence_authority",
                "gpu_released",
                "accounting_touched",
            )
        ),
        "S1SocketLeaseSessionPlanInvalid",
    )
    return value


def _plan_matches_runtime(plan, *, socket_path, policy):
    check(
        plan["socket_path"] == str(Path(socket_path))
        and plan["policy"] == dict(policy)
        and plan["original_socket"]["uid"] == policy["original_uid"]
        and plan["original_socket"]["gid"] == policy["original_gid"]
        and plan["original_socket"]["mode"] == policy["original_mode"],
        "S1SocketLeaseSessionPlanChanged",
    )


def _read_json(path, *, expected_uid, label):
    try:
        return decode_json(_bounded_private(path, expected_uid=expected_uid), label)
    except (json.JSONDecodeError, UnicodeDecodeError) as error:
        raise ValueError("S1SocketLeaseSessionFileInvalid") from error


def prepare_session(
    directory,
    registered,
    *,
    attempt_id,
    timeout_seconds,
    socket_path=S1_SOCKET,
    expected_source_uid=S1_OBSERVER_UID,
    policy=S1_POLICY,
    boot_reader=current_boot_id,
    now=None,
):
    """Create or resume an immutable plan and a still-unapplied lease journal."""
    directory = _private_directory(directory, expected_source_uid)
    socket_path = Path(socket_path)
    check(
        boot_reader() == registered["registration"]["scope"]["boot_id"], "S1SocketLeaseBootChanged"
    )
    path = directory / PLAN_NAME
    try:
        plan = _read_json(path, expected_uid=os.geteuid(), label="socket lease session plan")
        _validate_plan(plan, registered, directory=directory, attempt_id=attempt_id)
        check(plan["timeout_seconds"] == timeout_seconds, "S1SocketLeaseSessionPlanChanged")
    except FileNotFoundError:
        plan = _plan(
            directory,
            registered,
            attempt_id,
            timeout_seconds,
            socket_path,
            policy,
            _now(now),
        )
        _write_new(path, plan, parent_uid=directory.stat().st_uid)
    _plan_matches_runtime(plan, socket_path=socket_path, policy=policy)
    check(not (directory / READY_NAME).exists(), "S1RuntimeReadyUnexpected")
    try:
        lease = S1SocketLease.prepare(
            directory,
            registered,
            socket_path=socket_path,
            expected_source_uid=expected_source_uid,
            policy=policy,
            boot_reader=boot_reader,
        )
    except ValueError as error:
        if str(error) != "S1SocketLeaseAlreadyPrepared":
            raise
        lease = S1SocketLease.open(
            directory,
            registered,
            socket_path=socket_path,
            expected_source_uid=expected_source_uid,
            policy=policy,
            boot_reader=boot_reader,
        )
    try:
        snapshot = lease.snapshot()
        check(
            snapshot["state"] == "Prepared"
            and snapshot["event_head"] == ZERO
            and lease.header["original"] == plan["original_socket"]
            and lease.header["socket_path"] == plan["socket_path"],
            "S1SocketLeaseSessionAlreadyStarted",
        )
    finally:
        lease.close()
    return {**plan, "plan_sha256": digest(plan), "lease_prepared": True}


def _decision_value(plan, decision, lease_head, ready_sha256):
    check(
        decision in {"ReadyObserved", "TimedOut", "ApplyOutcomeUnknown", "ReadyInvalid"},
        "S1SocketLeaseSessionDecisionInvalid",
    )
    return {
        "contract": DECISION_CONTRACT,
        "plan_sha256": digest(plan),
        "decision": decision,
        "lease_event_head": lease_head,
        "ready_receipt_sha256": ready_sha256,
        "accounting_eligible": False,
        "release_verified": False,
    }


def _validate_decision(value, plan):
    check(
        type(value) is dict
        and set(value)
        == {
            "contract",
            "plan_sha256",
            "decision",
            "lease_event_head",
            "ready_receipt_sha256",
            "accounting_eligible",
            "release_verified",
        }
        and value["contract"] == DECISION_CONTRACT
        and value["plan_sha256"] == digest(plan)
        and value["decision"]
        in {"ReadyObserved", "TimedOut", "ApplyOutcomeUnknown", "ReadyInvalid"}
        and type(value["lease_event_head"]) is str
        and SHA256.fullmatch(value["lease_event_head"]) is not None
        and (
            (
                value["decision"] == "ReadyObserved"
                and type(value["ready_receipt_sha256"]) is str
                and SHA256.fullmatch(value["ready_receipt_sha256"]) is not None
            )
            or (value["decision"] != "ReadyObserved" and value["ready_receipt_sha256"] is None)
        )
        and value["accounting_eligible"] is False
        and value["release_verified"] is False,
        "S1SocketLeaseSessionDecisionInvalid",
    )
    return value


def _final_value(plan, decision, lease_snapshot):
    accepted = decision["decision"] == "ReadyObserved"
    return {
        "contract": RECEIPT_CONTRACT,
        "attempt_id": plan["attempt_id"],
        "source_id": plan["source_id"],
        "registration_digest": plan["registration_digest"],
        "node_uid": plan["node_uid"],
        "boot_id": plan["boot_id"],
        "plan_sha256": digest(plan),
        "decision_sha256": digest(decision),
        "decision": decision["decision"],
        "ready_receipt_sha256": decision["ready_receipt_sha256"],
        "lease_event_head": lease_snapshot["event_head"],
        "socket_restored": lease_snapshot["state"] == "Restored"
        and lease_snapshot["physical_state"] == "Original"
        and lease_snapshot["restored_durable"] is True
        and lease_snapshot["currentness_verified"] is True,
        "runtime_synchronized": accepted,
        "accepted": accepted,
        "runtime_authority": False,
        "allocation_or_fence_authority": False,
        "gpu_released": False,
        "accounting_touched": False,
    }


def _validate_final(value, plan, decision, lease_snapshot):
    expected = _final_value(plan, decision, lease_snapshot)
    check(
        value == expected and value["socket_restored"] is True, "S1SocketLeaseSessionReceiptInvalid"
    )
    return value


def _restore_current(lease):
    for _attempt in range(3):
        snapshot = lease.snapshot()
        if snapshot["state"] == "Restored":
            return snapshot
        check(snapshot["state"] != "Prepared", "S1SocketLeaseApplyIntentRequired")
        try:
            lease.restore(expected_event_head=snapshot["event_head"])
        except ValueError as error:
            if str(error) != "S1SocketLeaseEventHeadChanged":
                raise
        else:
            return lease.snapshot()
    raise ValueError("S1SocketLeaseSessionRestoreConflict")


def _run_session_locked(
    directory,
    registered,
    *,
    attempt_id,
    socket_path=S1_SOCKET,
    expected_source_uid=S1_OBSERVER_UID,
    policy=S1_POLICY,
    boot_reader=current_boot_id,
    now_reader=lambda: datetime.now(UTC),
    sleeper=time.sleep,
    after_decision=None,
):
    """Apply once, wait for a durable synchronized-ready receipt, and always restore."""
    directory = _private_directory(directory, expected_source_uid)
    plan = _validate_plan(
        _read_json(
            directory / PLAN_NAME, expected_uid=os.geteuid(), label="socket lease session plan"
        ),
        registered,
        directory=directory,
        attempt_id=attempt_id,
    )
    _plan_matches_runtime(plan, socket_path=socket_path, policy=policy)
    lease = S1SocketLease.open(
        directory,
        registered,
        socket_path=socket_path,
        expected_source_uid=expected_source_uid,
        policy=policy,
        boot_reader=boot_reader,
    )
    decision_path = directory / DECISION_NAME
    receipt_path = directory / RECEIPT_NAME
    try:
        if receipt_path.exists():
            decision = _validate_decision(
                _read_json(
                    decision_path, expected_uid=os.geteuid(), label="socket lease session decision"
                ),
                plan,
            )
            receipt = _read_json(
                receipt_path,
                expected_uid=os.geteuid(),
                label="socket lease session receipt",
            )
            return {
                **_validate_final(receipt, plan, decision, lease.snapshot()),
                "receipt_sha256": digest(receipt),
            }

        snapshot = lease.snapshot()
        if snapshot["state"] == "Prepared":
            check(not decision_path.exists(), "S1SocketLeaseSessionDecisionInvalid")
            check(not (directory / READY_NAME).exists(), "S1RuntimeReadyUnexpected")
            check(
                _now(now_reader()) < _time(plan["deadline"], "S1SocketLeaseSessionPlanInvalid"),
                "S1SocketLeaseSessionExpiredBeforeApply",
            )
            try:
                lease.apply(expected_event_head=ZERO)
            except BaseException:
                snapshot = lease.snapshot()
                if snapshot["state"] != "Prepared" and not decision_path.exists():
                    decision = _decision_value(
                        plan,
                        "ApplyOutcomeUnknown",
                        snapshot["event_head"],
                        None,
                    )
                    _write_new(decision_path, decision, parent_uid=directory.stat().st_uid)
                if snapshot["state"] != "Prepared":
                    _restore_current(lease)
                raise

        if decision_path.exists():
            decision = _validate_decision(
                _read_json(
                    decision_path, expected_uid=os.geteuid(), label="socket lease session decision"
                ),
                plan,
            )
        else:
            snapshot = lease.snapshot()
            if snapshot["state"] == "ApplyOutcomeUnknown":
                decision = _decision_value(
                    plan, "ApplyOutcomeUnknown", snapshot["event_head"], None
                )
            else:
                check(snapshot["state"] == "Leased", "S1SocketLeaseSessionStateInvalid")
                deadline = _time(plan["deadline"], "S1SocketLeaseSessionPlanInvalid")
                ready_path = directory / READY_NAME
                while True:
                    if ready_path.exists():
                        try:
                            ready = _validate_ready(
                                _read_json(
                                    ready_path,
                                    expected_uid=expected_source_uid,
                                    label="NRI runtime ready receipt",
                                ),
                                registered,
                                plan,
                            )
                        except ValueError:
                            decision = _decision_value(
                                plan, "ReadyInvalid", snapshot["event_head"], None
                            )
                        else:
                            decision = _decision_value(
                                plan,
                                "ReadyObserved",
                                snapshot["event_head"],
                                digest(ready),
                            )
                        break
                    if _now(now_reader()) >= deadline:
                        decision = _decision_value(plan, "TimedOut", snapshot["event_head"], None)
                        break
                    sleeper(0.05)
            _write_new(decision_path, decision, parent_uid=directory.stat().st_uid)

        if after_decision is not None:
            after_decision(decision)
        restored = _restore_current(lease)
        value = _final_value(plan, decision, restored)
        check(value["socket_restored"] is True, "S1SocketLeaseSessionRestoreIncomplete")
        try:
            receipt_sha256 = _write_new(receipt_path, value, parent_uid=directory.stat().st_uid)
        except FileExistsError:
            existing = _read_json(
                receipt_path,
                expected_uid=os.geteuid(),
                label="socket lease session receipt",
            )
            _validate_final(existing, plan, decision, restored)
            value, receipt_sha256 = existing, digest(existing)
        return {**value, "receipt_sha256": receipt_sha256}
    finally:
        lease.close()


def run_session(
    directory,
    registered,
    *,
    attempt_id,
    socket_path=S1_SOCKET,
    expected_source_uid=S1_OBSERVER_UID,
    policy=S1_POLICY,
    boot_reader=current_boot_id,
    now_reader=lambda: datetime.now(UTC),
    sleeper=time.sleep,
    after_decision=None,
):
    """Serialize coordinators while preserving the durable restart state."""
    directory = _private_directory(directory, expected_source_uid)
    descriptor = os.open(
        directory / PLAN_NAME,
        os.O_RDONLY | os.O_NOFOLLOW | os.O_CLOEXEC,
    )
    try:
        info = os.fstat(descriptor)
        check(
            stat.S_ISREG(info.st_mode)
            and info.st_uid == os.geteuid()
            and info.st_nlink == 1
            and stat.S_IMODE(info.st_mode) == 0o600,
            "S1SocketLeaseSessionPlanInvalid",
        )
        fcntl.flock(descriptor, fcntl.LOCK_EX)
        return _run_session_locked(
            directory,
            registered,
            attempt_id=attempt_id,
            socket_path=socket_path,
            expected_source_uid=expected_source_uid,
            policy=policy,
            boot_reader=boot_reader,
            now_reader=now_reader,
            sleeper=sleeper,
            after_decision=after_decision,
        )
    finally:
        fcntl.flock(descriptor, fcntl.LOCK_UN)
        os.close(descriptor)


def session_status(
    directory,
    registered,
    *,
    socket_path=S1_SOCKET,
    expected_source_uid=S1_OBSERVER_UID,
    policy=S1_POLICY,
    boot_reader=current_boot_id,
):
    directory = _private_directory(directory, expected_source_uid)
    plan = _validate_plan(
        _read_json(
            directory / PLAN_NAME, expected_uid=os.geteuid(), label="socket lease session plan"
        ),
        registered,
        directory=directory,
    )
    _plan_matches_runtime(plan, socket_path=socket_path, policy=policy)
    lease = S1SocketLease.open(
        directory,
        registered,
        socket_path=socket_path,
        expected_source_uid=expected_source_uid,
        policy=policy,
        boot_reader=boot_reader,
        read_only=True,
    )
    try:
        snapshot = lease.snapshot()
    finally:
        lease.close()
    decision = None
    if (directory / DECISION_NAME).exists():
        decision = _validate_decision(
            _read_json(
                directory / DECISION_NAME,
                expected_uid=os.geteuid(),
                label="socket lease session decision",
            ),
            plan,
        )
    receipt = None
    if (directory / RECEIPT_NAME).exists():
        check(decision is not None, "S1SocketLeaseSessionDecisionInvalid")
        receipt = _validate_final(
            _read_json(
                directory / RECEIPT_NAME,
                expected_uid=os.geteuid(),
                label="socket lease session receipt",
            ),
            plan,
            decision,
            snapshot,
        )
    return {
        "contract": RECEIPT_CONTRACT,
        "attempt_id": plan["attempt_id"],
        "source_id": plan["source_id"],
        "plan_sha256": digest(plan),
        "lease": snapshot,
        "decision": None if decision is None else decision["decision"],
        "accepted": receipt is not None and receipt["accepted"] is True,
        "receipt_sha256": None if receipt is None else digest(receipt),
        "runtime_authority": False,
        "allocation_or_fence_authority": False,
        "gpu_released": False,
        "accounting_touched": False,
    }
