"""Durable CAS lease for one exact NRI Unix socket; never grants runtime authority."""

import argparse
import json
import os
import sqlite3
import stat
from pathlib import Path

from gpu_platform_evidence import canonical, digest
from gpu_platform_evidence.observation import check, registration

from gpu_platform_agent.nri_canary import _owner_file, _unique_pairs, current_boot_id

ZERO = "0" * 64
CONTRACT = "gpu-platform-nri-s1-socket-lease/v1"
JOURNAL_NAME = "socket-lease.sqlite"
S1_SOCKET = Path("/run/nri/nri.sock")
S1_OBSERVER_UID = 10001
S1_POLICY = {
    "original_uid": 0,
    "original_gid": 0,
    "original_mode": 0o755,
    "leased_gid": S1_OBSERVER_UID,
    "leased_mode": 0o770,
}


def _socket_metadata(path):
    try:
        info = os.lstat(path)
    except FileNotFoundError:
        return None
    check(stat.S_ISSOCK(info.st_mode), "S1SocketLeaseTargetChanged")
    return {
        "device": info.st_dev,
        "inode": info.st_ino,
        "uid": info.st_uid,
        "gid": info.st_gid,
        "mode": stat.S_IMODE(info.st_mode),
        "ctime_ns": info.st_ctime_ns,
    }


def _private_directory(path, expected_source_uid):
    path = Path(path)
    check(path.is_absolute() and ".." not in path.parts, "S1SocketLeaseDirectoryInvalid")
    info = os.lstat(path)
    check(
        stat.S_ISDIR(info.st_mode)
        and info.st_uid in {os.geteuid(), expected_source_uid}
        and stat.S_IMODE(info.st_mode) == 0o700,
        "S1SocketLeaseDirectoryInvalid",
    )
    return path


def _private_database(path):
    info = os.lstat(path)
    check(
        stat.S_ISREG(info.st_mode)
        and info.st_uid == os.geteuid()
        and info.st_nlink == 1
        and stat.S_IMODE(info.st_mode) == 0o600,
        "S1SocketLeaseDatabaseInvalid",
    )


def _policy(value):
    check(
        type(value) is dict
        and set(value)
        == {"original_uid", "original_gid", "original_mode", "leased_gid", "leased_mode"}
        and all(type(value[key]) is int and value[key] >= 0 for key in value)
        and 0 <= value["original_mode"] <= 0o777
        and 0 <= value["leased_mode"] <= 0o777
        and value["leased_mode"] & stat.S_IWGRP
        and not value["original_mode"] & stat.S_IWGRP
        and value["leased_gid"] != value["original_gid"]
        and value["original_uid"] >= 0,
        "S1SocketLeasePolicyInvalid",
    )
    return dict(value)


class S1SocketLease:
    """Hash-chain one temporary socket permission change and its exact restoration."""

    def __init__(
        self,
        directory,
        registered,
        *,
        socket_path=S1_SOCKET,
        expected_source_uid=S1_OBSERVER_UID,
        policy=S1_POLICY,
        boot_reader=current_boot_id,
        create=False,
        read_only=False,
    ):
        registration(registered)
        check(type(create) is bool and type(read_only) is bool, "S1SocketLeaseOpenInvalid")
        check(not (create and read_only), "S1SocketLeaseOpenInvalid")
        check(
            type(expected_source_uid) is int and expected_source_uid >= 0,
            "S1SocketLeaseDirectoryInvalid",
        )
        self.directory = _private_directory(directory, expected_source_uid)
        self.path = self.directory / JOURNAL_NAME
        self.socket_path = Path(socket_path)
        check(
            self.socket_path.is_absolute() and ".." not in self.socket_path.parts,
            "S1SocketLeaseTargetChanged",
        )
        self.registered = registered
        self.policy = _policy(policy)
        self.boot_reader = boot_reader
        self.read_only = read_only
        if create:
            self.header = self._new_header()
            try:
                descriptor = os.open(
                    self.path,
                    os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW | os.O_CLOEXEC,
                    0o600,
                )
            except FileExistsError as error:
                raise ValueError("S1SocketLeaseAlreadyPrepared") from error
            else:
                os.close(descriptor)
                parent = os.open(self.directory, os.O_RDONLY | os.O_DIRECTORY | os.O_CLOEXEC)
                try:
                    os.fsync(parent)
                finally:
                    os.close(parent)
            _private_database(self.path)
            self.c = sqlite3.connect(self.path, timeout=5, isolation_level=None)
            try:
                self._initialise()
            except BaseException:
                self.c.close()
                raise
        else:
            _private_database(self.path)
            database = self.path.as_uri() + "?mode=ro" if read_only else self.path
            self.c = sqlite3.connect(database, timeout=5, isolation_level=None, uri=read_only)
            try:
                if read_only:
                    self.c.execute("PRAGMA query_only=ON")
                rows = self.c.execute("SELECT body FROM scope").fetchall()
                check(len(rows) == 1, "S1SocketLeaseScopeChanged")
                self.header = json.loads(rows[0][0])
                self._validate_header()
                self._validate()
            except BaseException:
                self.c.close()
                raise

    @classmethod
    def prepare(cls, directory, registered, **options):
        return cls(directory, registered, create=True, **options)

    @classmethod
    def open(cls, directory, registered, **options):
        return cls(directory, registered, create=False, **options)

    def close(self):
        self.c.close()

    def _new_header(self):
        actual = _socket_metadata(self.socket_path)
        check(actual is not None, "S1SocketLeaseTargetChanged")
        check(
            actual["uid"] == self.policy["original_uid"]
            and actual["gid"] == self.policy["original_gid"]
            and actual["mode"] == self.policy["original_mode"],
            "S1SocketLeaseOriginalMismatch",
        )
        scope = self.registered["registration"]["scope"]
        boot_id = self.boot_reader()
        check(boot_id == scope["boot_id"], "S1SocketLeaseBootChanged")
        leased = {
            **actual,
            "gid": self.policy["leased_gid"],
            "mode": self.policy["leased_mode"],
        }
        return {
            "contract": CONTRACT,
            "registration_digest": digest(self.registered),
            "source_id": self.registered["registration"]["source_id"],
            "node_uid": scope["node_uid"],
            "boot_id": boot_id,
            "socket_path": str(self.socket_path),
            "original": actual,
            "leased": leased,
            "policy": self.policy,
        }

    def _validate_header(self):
        scope = self.registered["registration"]["scope"]
        expected_keys = {
            "contract",
            "registration_digest",
            "source_id",
            "node_uid",
            "boot_id",
            "socket_path",
            "original",
            "leased",
            "policy",
        }
        check(
            type(self.header) is dict
            and set(self.header) == expected_keys
            and self.header["contract"] == CONTRACT
            and self.header["registration_digest"] == digest(self.registered)
            and self.header["source_id"] == self.registered["registration"]["source_id"]
            and self.header["node_uid"] == scope["node_uid"]
            and self.header["boot_id"] == scope["boot_id"]
            and self.header["socket_path"] == str(self.socket_path)
            and self.header["policy"] == self.policy,
            "S1SocketLeaseScopeChanged",
        )
        original = self.header["original"]
        leased = self.header["leased"]
        check(
            type(original) is dict
            and type(leased) is dict
            and set(original) == {"device", "inode", "uid", "gid", "mode", "ctime_ns"}
            and set(leased) == set(original)
            and all(type(original[key]) is int and original[key] >= 0 for key in original)
            and all(type(leased[key]) is int and leased[key] >= 0 for key in leased)
            and original["uid"] == self.policy["original_uid"]
            and original["gid"] == self.policy["original_gid"]
            and original["mode"] == self.policy["original_mode"]
            and leased
            == {
                **original,
                "gid": self.policy["leased_gid"],
                "mode": self.policy["leased_mode"],
            },
            "S1SocketLeaseScopeChanged",
        )

    def _initialise(self):
        self.c.execute("PRAGMA journal_mode=DELETE")
        self.c.execute("PRAGMA synchronous=EXTRA")
        self.c.execute("PRAGMA max_page_count=1024")
        self.c.executescript("""
            CREATE TABLE scope(id INTEGER PRIMARY KEY CHECK(id=1), body TEXT NOT NULL);
            CREATE TABLE events(seq INTEGER PRIMARY KEY, body TEXT NOT NULL,
                previous_hash TEXT NOT NULL, event_hash TEXT NOT NULL);
            CREATE TRIGGER scope_update BEFORE UPDATE ON scope
                BEGIN SELECT RAISE(ABORT,'immutable socket lease scope'); END;
            CREATE TRIGGER scope_delete BEFORE DELETE ON scope
                BEGIN SELECT RAISE(ABORT,'retained socket lease scope'); END;
            CREATE TRIGGER event_update BEFORE UPDATE ON events
                BEGIN SELECT RAISE(ABORT,'immutable socket lease event'); END;
            CREATE TRIGGER event_delete BEFORE DELETE ON events
                BEGIN SELECT RAISE(ABORT,'retained socket lease event'); END;
        """)
        self.c.execute("INSERT INTO scope VALUES(1,?)", (canonical(self.header).decode(),))
        self._validate_header()
        self._validate()

    @staticmethod
    def _same_permissions(actual, expected):
        return all(
            actual[key] == expected[key] for key in ("device", "inode", "uid", "gid", "mode")
        )

    def _transition_matches(self, actual, expected, *, minimum_ctime=None):
        minimum = self.header["original"]["ctime_ns"] if minimum_ctime is None else minimum_ctime
        return self._same_permissions(actual, expected) and actual["ctime_ns"] >= minimum

    def _partial(self):
        return {**self.header["original"], "gid": self.policy["leased_gid"]}

    def _apply_unknown_allowed(self, actual):
        return (
            actual == self.header["original"]
            or self._transition_matches(actual, self._partial())
            or self._transition_matches(actual, self.header["leased"])
        )

    def _restore_progress_allowed(self, actual, before):
        return (
            actual == before
            or self._transition_matches(
                actual,
                self.header["original"],
                minimum_ctime=before["ctime_ns"],
            )
            or self._transition_matches(
                actual,
                self._partial(),
                minimum_ctime=before["ctime_ns"],
            )
        )

    def _validate(self):
        self._validate_header()
        check(
            self.c.execute("SELECT body FROM scope").fetchall()
            == [(canonical(self.header).decode(),)],
            "S1SocketLeaseScopeChanged",
        )
        previous = ZERO
        phases: list[str] = []
        events: list[dict] = []
        for index, (seq, raw, before, head) in enumerate(
            self.c.execute(
                "SELECT seq,body,previous_hash,event_hash FROM events ORDER BY seq"
            ).fetchall(),
            1,
        ):
            event = json.loads(raw)
            check(
                seq == index
                and index <= 4
                and raw == canonical(event).decode()
                and before == previous
                and head == digest({"previous_hash": before, "body": event})
                and event.get("scope_digest") == digest(self.header),
                "S1SocketLeaseJournalCorrupt",
            )
            phase = event.get("phase")
            check(
                set(event) == {"phase", "scope_digest", "socket"}
                and phase in {"ApplyIntent", "Applied", "RestoreIntent", "Restored"},
                "S1SocketLeaseJournalCorrupt",
            )
            if phase == "ApplyIntent":
                valid = phases == [] and event["socket"] == self.header["original"]
            elif phase == "Applied":
                valid = phases == ["ApplyIntent"] and self._transition_matches(
                    event["socket"], self.header["leased"]
                )
            elif phase == "RestoreIntent":
                valid = phases in (["ApplyIntent"], ["ApplyIntent", "Applied"])
                if phases == ["ApplyIntent"]:
                    valid = valid and self._apply_unknown_allowed(event["socket"])
                else:
                    valid = valid and event["socket"] == events[-1]["socket"]
            else:
                valid = phases in (
                    ["ApplyIntent", "RestoreIntent"],
                    ["ApplyIntent", "Applied", "RestoreIntent"],
                ) and self._transition_matches(
                    event["socket"],
                    self.header["original"],
                    minimum_ctime=events[-1]["socket"]["ctime_ns"],
                )
            check(valid, "S1SocketLeaseJournalCorrupt")
            phases.append(phase)
            events.append(event)
            previous = head
        return phases, events, previous

    def _append(self, phase, socket, previous):
        event = {
            "phase": phase,
            "scope_digest": digest(self.header),
            "socket": socket,
        }
        raw = canonical(event).decode()
        head = digest({"previous_hash": previous, "body": event})
        self.c.execute(
            "INSERT INTO events(seq,body,previous_hash,event_hash) VALUES(?,?,?,?)",
            (self.c.execute("SELECT count(*) FROM events").fetchone()[0] + 1, raw, previous, head),
        )
        return head

    def _current(self):
        check(self.boot_reader() == self.header["boot_id"], "S1SocketLeaseBootChanged")
        actual = _socket_metadata(self.socket_path)
        check(actual is not None, "S1SocketLeaseTargetChanged")
        check(
            (actual["device"], actual["inode"])
            == (self.header["original"]["device"], self.header["original"]["inode"]),
            "S1SocketLeaseTargetChanged",
        )
        return actual

    def begin_apply(self, *, expected_event_head):
        """Commit one apply intent; after this point the lease must never be re-applied."""
        check(not self.read_only, "S1SocketLeaseReadOnly")
        self.c.execute("BEGIN IMMEDIATE")
        try:
            phases, _events, head = self._validate()
            check(head == expected_event_head, "S1SocketLeaseEventHeadChanged")
            check(not phases, "S1SocketLeaseAlreadyAttempted")
            actual = self._current()
            check(actual == self.header["original"], "S1SocketLeaseOriginalMismatch")
            head = self._append("ApplyIntent", actual, head)
            self.c.commit()
            return head
        except BaseException:
            self.c.rollback()
            raise

    def _record_applied(self, expected_event_head):
        self.c.execute("BEGIN IMMEDIATE")
        try:
            phases, _events, head = self._validate()
            check(
                phases == ["ApplyIntent"] and head == expected_event_head,
                "S1SocketLeaseEventHeadChanged",
            )
            actual = self._current()
            check(
                self._transition_matches(actual, self.header["leased"]),
                "S1SocketLeaseApplyOutcomeUnknown",
            )
            head = self._append("Applied", actual, head)
            self.c.commit()
            return head
        except BaseException:
            self.c.rollback()
            raise

    def apply(self, *, expected_event_head):
        intent_head = self.begin_apply(expected_event_head=expected_event_head)
        original = self.header["original"]
        check(self._current() == original, "S1SocketLeaseOriginalMismatch")
        os.chown(self.socket_path, -1, self.policy["leased_gid"], follow_symlinks=False)
        partial = self._current()
        check(
            self._transition_matches(partial, self._partial()),
            "S1SocketLeaseApplyOutcomeUnknown",
        )
        os.chmod(self.socket_path, self.policy["leased_mode"], follow_symlinks=False)
        head = self._record_applied(intent_head)
        return {**self.snapshot(), "result": "LeaseApplied", "event_head": head}

    def _begin_restore(self, expected_event_head):
        self.c.execute("BEGIN IMMEDIATE")
        try:
            phases, events, head = self._validate()
            check(head == expected_event_head, "S1SocketLeaseEventHeadChanged")
            check(phases and phases[0] == "ApplyIntent", "S1SocketLeaseApplyIntentRequired")
            if phases[-1] == "Restored":
                check(
                    self._current() == events[-1]["socket"],
                    "S1SocketLeaseRestoredStateChanged",
                )
                self.c.commit()
                return head, True
            actual = self._current()
            if phases[-1] == "RestoreIntent":
                allowed = self._restore_progress_allowed(actual, events[-1]["socket"])
            elif phases[-1] == "Applied":
                allowed = actual == events[-1]["socket"]
            else:
                # With only ApplyIntent recorded, an object that still has the
                # original permissions must also be the exact original snapshot.
                # A newer ctime with those permissions can be an unlinked and
                # immediately recreated Unix socket that reused the inode.
                check(
                    not self._same_permissions(actual, self.header["original"])
                    or actual == self.header["original"],
                    "S1SocketLeaseTargetChanged",
                )
                allowed = self._apply_unknown_allowed(actual)
            check(allowed, "S1SocketLeaseRestoreCASFailed")
            if phases[-1] != "RestoreIntent":
                head = self._append("RestoreIntent", actual, head)
            self.c.commit()
            return head, False
        except BaseException:
            self.c.rollback()
            raise

    def _record_restored(self, expected_event_head):
        self.c.execute("BEGIN IMMEDIATE")
        try:
            phases, events, head = self._validate()
            check(
                phases[-1] == "RestoreIntent" and head == expected_event_head,
                "S1SocketLeaseEventHeadChanged",
            )
            actual = self._current()
            check(
                self._transition_matches(
                    actual,
                    self.header["original"],
                    minimum_ctime=events[-1]["socket"]["ctime_ns"],
                ),
                "S1SocketLeaseRestoreOutcomeUnknown",
            )
            head = self._append("Restored", actual, head)
            self.c.commit()
            return head
        except BaseException:
            self.c.rollback()
            raise

    def restore(self, *, expected_event_head):
        intent_head, already = self._begin_restore(expected_event_head)
        if already:
            return {**self.snapshot(), "result": "AlreadyRestored"}
        original = self.header["original"]
        # Remove group write before changing ownership back.
        os.chmod(self.socket_path, original["mode"], follow_symlinks=False)
        partial = self._current()
        check(
            self._same_permissions(partial, original)
            or self._same_permissions(partial, self._partial()),
            "S1SocketLeaseRestoreOutcomeUnknown",
        )
        os.chown(
            self.socket_path,
            original["uid"],
            original["gid"],
            follow_symlinks=False,
        )
        head = self._record_restored(intent_head)
        return {**self.snapshot(), "result": "LeaseRestored", "event_head": head}

    def snapshot(self):
        phases, events, head = self._validate()
        try:
            actual = self._current()
        except ValueError:
            actual = None
        if not phases:
            state = "Prepared"
        elif phases[-1] == "ApplyIntent":
            state = "ApplyOutcomeUnknown"
        elif phases[-1] == "Applied":
            state = "Leased"
        elif phases[-1] == "RestoreIntent":
            state = "RestoreOutcomeUnknown"
        else:
            state = "Restored"
        if actual is None:
            physical = "DriftOrMissing"
            currentness_verified = False
        elif state == "Prepared":
            physical = "Original" if actual == self.header["original"] else "DriftOrMissing"
            currentness_verified = physical == "Original"
        elif state == "Leased":
            physical = "Leased" if actual == events[-1]["socket"] else "DriftOrMissing"
            currentness_verified = physical == "Leased"
        elif state == "Restored":
            physical = "Original" if actual == events[-1]["socket"] else "DriftOrMissing"
            currentness_verified = physical == "Original"
        elif state == "ApplyOutcomeUnknown":
            if actual == self.header["original"]:
                physical = "Original"
            elif self._transition_matches(actual, self.header["leased"]):
                physical = "Leased"
            elif self._transition_matches(actual, self._partial()):
                physical = "Partial"
            else:
                physical = "DriftOrMissing"
            currentness_verified = self._apply_unknown_allowed(actual)
        else:
            before = events[-1]["socket"]
            if self._same_permissions(actual, self.header["original"]):
                physical = "Original"
            elif self._same_permissions(actual, self._partial()):
                physical = "Partial"
            else:
                physical = "DriftOrMissing"
            currentness_verified = self._restore_progress_allowed(actual, before)
        return {
            "contract": CONTRACT,
            "source_id": self.header["source_id"],
            "node_uid": self.header["node_uid"],
            "boot_id": self.header["boot_id"],
            "socket_path": self.header["socket_path"],
            "original": self.header["original"],
            "leased": self.header["leased"],
            "state": state,
            "physical_state": physical,
            "event_head": head,
            "apply_intent_durable": "ApplyIntent" in phases,
            "applied_durable": "Applied" in phases,
            "restore_intent_durable": "RestoreIntent" in phases,
            "restored_durable": "Restored" in phases,
            "actual_socket": actual,
            "currentness_verified": currentness_verified,
            "runtime_authority": False,
            "allocation_or_fence_authority": False,
            "gpu_released": False,
            "accounting_touched": False,
        }


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--registration-file", required=True)
    parser.add_argument("--journal-directory", required=True)
    parser.add_argument("--expected-event-head")
    actions = parser.add_mutually_exclusive_group(required=True)
    actions.add_argument("--prepare", action="store_true")
    actions.add_argument("--apply", action="store_true")
    actions.add_argument("--restore", action="store_true")
    actions.add_argument("--status", action="store_true")
    actions.add_argument("--coordinate-prepare", action="store_true")
    actions.add_argument("--coordinate-run", action="store_true")
    actions.add_argument("--coordinate-status", action="store_true")
    parser.add_argument("--attempt-id")
    parser.add_argument("--ready-timeout-seconds", type=int)
    args = parser.parse_args(argv)
    registered = json.loads(
        _owner_file(Path(args.registration_file), 32768), object_pairs_hook=_unique_pairs
    )
    coordinate = args.coordinate_prepare or args.coordinate_run or args.coordinate_status
    if coordinate:
        from gpu_platform_agent.nri_s1_socket_lease_session import (
            prepare_session,
            run_session,
            session_status,
        )

        check(args.expected_event_head is None, "S1SocketLeaseEventHeadUnexpected")
        if args.coordinate_prepare:
            check(
                args.attempt_id is not None and args.ready_timeout_seconds is not None,
                "S1SocketLeaseSessionArgumentsRequired",
            )
            result = prepare_session(
                args.journal_directory,
                registered,
                attempt_id=args.attempt_id,
                timeout_seconds=args.ready_timeout_seconds,
            )
        elif args.coordinate_run:
            check(
                args.attempt_id is not None and args.ready_timeout_seconds is None,
                "S1SocketLeaseSessionArgumentsRequired",
            )
            result = run_session(
                args.journal_directory,
                registered,
                attempt_id=args.attempt_id,
            )
        else:
            check(
                args.attempt_id is None and args.ready_timeout_seconds is None,
                "S1SocketLeaseSessionArgumentsRequired",
            )
            result = session_status(args.journal_directory, registered)
        print(json.dumps(result, sort_keys=True))
        return
    check(
        args.attempt_id is None and args.ready_timeout_seconds is None,
        "S1SocketLeaseSessionArgumentsUnexpected",
    )
    if args.prepare:
        check(args.expected_event_head is None, "S1SocketLeaseEventHeadUnexpected")
        lease = S1SocketLease.prepare(
            args.journal_directory,
            registered,
            socket_path=S1_SOCKET,
            expected_source_uid=S1_OBSERVER_UID,
            policy=S1_POLICY,
            boot_reader=current_boot_id,
        )
    else:
        lease = S1SocketLease.open(
            args.journal_directory,
            registered,
            socket_path=S1_SOCKET,
            expected_source_uid=S1_OBSERVER_UID,
            policy=S1_POLICY,
            boot_reader=current_boot_id,
            read_only=args.status,
        )
    try:
        if args.prepare or args.status:
            result = lease.snapshot()
        else:
            check(
                type(args.expected_event_head) is str
                and len(args.expected_event_head) == 64
                and all(character in "0123456789abcdef" for character in args.expected_event_head),
                "S1SocketLeaseEventHeadRequired",
            )
            result = (
                lease.apply(expected_event_head=args.expected_event_head)
                if args.apply
                else lease.restore(expected_event_head=args.expected_event_head)
            )
        print(json.dumps(result, sort_keys=True))
    finally:
        lease.close()


if __name__ == "__main__":
    main()
