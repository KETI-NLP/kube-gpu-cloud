"""Copy committed original allocation raw after owner loss; never adopt custody.

The original signed bootstrap/hash, journal/public key and existing writer lock
are required. Native journal is READ ONLY. No private native key, runtime
binary, bundle, PID, new observation, timestamp, session or authority is used.
The existing source outbox/relay remains the only transport/accounting path.
"""

import argparse
import fcntl
import json
import os
import sqlite3
import stat
import sys
import threading
from contextlib import closing
from datetime import datetime
from urllib.parse import quote

from gpu_platform_contracts.workload_bindings import WorkloadBinding
from gpu_platform_evidence import canonical, digest
from gpu_platform_evidence import runtime_dispatch as contract
from gpu_platform_evidence.allocation_authority import verify
from gpu_platform_evidence.node_observation import sha
from gpu_platform_evidence.runtime_allocation import INTENT

from gpu_platform_agent import runtime_allocation_raw as raw
from gpu_platform_agent import runtime_bootstrap as bootstrap
from gpu_platform_agent.allocation_outbox import decode
from gpu_platform_agent.authority_relay import read_registration, read_token
from gpu_platform_agent.runtime_allocation_source import RuntimeAllocationSource
from gpu_platform_agent.runtime_allocation_source import inputs as source_inputs
from gpu_platform_agent.runtime_dispatch_journal import binding
from gpu_platform_agent.scoped_runc import (
    DirectoryPin,
    file_bytes,
    file_identity,
    opened,
    path_parts,
)
from gpu_platform_agent.scoped_runtime_guard import RuntimeTarget
from gpu_platform_agent.strict_json import decode_json

PROFILE = "gpu-platform-runtime-allocation-raw-recovery/v1"
DATABASE = "boundary.sqlite3"
SCHEMA = {
    "identity": "CREATE TABLE identity (body TEXT NOT NULL)",
    "records": "CREATE TABLE records (sequence INTEGER PRIMARY KEY, body TEXT NOT NULL)",
    **{
        table + "_no_" + action: f"CREATE TRIGGER {table}_no_{action} BEFORE {action.upper()} "
        f"ON {table} BEGIN SELECT RAISE(ABORT,'immutable'); END"
        for table in ("identity", "records")
        for action in ("update", "delete")
    },
}


class AllocationRecoveryError(ValueError):
    def __init__(self):
        super().__init__("RuntimeAllocationRawRecoveryRejected")


def check(value):
    if not value:
        raise AllocationRecoveryError()


def inputs(value):
    """Closed inputs, validated/detached before any file/connection access."""
    try:
        check(type(value) is dict and len(canonical(value)) <= 65536)
        value = decode_json(canonical(value), "allocation recovery inputs")
        check(set(value) == {"profile", "directory", "bootstrap_sha256", "source"})
        check(value["profile"] == PROFILE)
        path_parts(value["directory"])
        sha(value["bootstrap_sha256"])
        value["source"] = source_inputs(value["source"])
        check(value["directory"] != value["source"]["directory"])
        return value
    except Exception:
        raise AllocationRecoveryError() from None


class _OriginalRawJournal:
    """Shared read-only original bootstrap/S1 custody, NOT a native owner.

    No signing key, live creator, new journal, repair, timestamp or OS witness.
    Concrete closed raw recovery classes bind their original transport policy
    before opening any source credentials. This core never produces facts.
    """

    def __init__(self, *, parent_custody=None):
        if parent_custody is not None:
            from gpu_platform_agent.runtime_native_fd_custody import OriginalNativeCustodian

            check(type(parent_custody) is OriginalNativeCustodian)
        self.parent_custody = self.original_parent_custody = parent_custody
        self.source, self.lock_fd = None, None
        self.pid, self.closed = os.getpid(), False
        self.mutex = threading.RLock()

    def _parent_current(self):
        check(self.parent_custody is self.original_parent_custody)
        if self.parent_custody is not None:
            # Concrete original parent, not an injected permission callback.
            # Existing RPC guards bracket this check too, including ACK loss.
            record, _, _ = self.parent_custody.recovery_original()
            ref = record["reference"]
            check(ref["directory"] == self.value["directory"])
            check(ref["bootstrap_sha256"] == self.value["bootstrap_sha256"])

    def _open_journal(self, value):
        self.value = value
        self._policy = canonical(value)
        self._parent_current()  # Before bootstrap or source credential reads.
        self.body = bootstrap.receipt(value["directory"], value["bootstrap_sha256"])
        self.pin = DirectoryPin(**self.body["directory_pin"])
        target = self.body["target"].copy()
        target["binding"] = WorkloadBinding.model_validate(target["binding"])
        target["start_before"] = datetime.fromisoformat(target["start_before"])
        self.target = RuntimeTarget(**target)
        check(self.target.record() == self.body["target"])
        check(self.target.sha256 == self.body["target_sha256"])
        check(self.target.allocation_binding_profile == INTENT)
        self.scope = binding(self.target, self.body["custody_sha256"])
        with opened(value["directory"], directory=True) as fd:
            self.pin.matches(fd)
            info = os.stat(bootstrap.NAME, dir_fd=fd, follow_symlinks=False)
            self._private(info)
            self.bootstrap_identity = file_identity(info)
            # Never O_CREAT, truncate, repair or borrow the original writer.
            self.lock_fd = os.open(
                "writer.lock",
                os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK | os.O_CLOEXEC,
                dir_fd=fd,
            )
            self.lock_identity = file_identity(os.fstat(self.lock_fd))
            self._private(os.fstat(self.lock_fd))
            fcntl.flock(self.lock_fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
        self.database_identity = None
        return self._state()

    @staticmethod
    def _private(info):
        check(stat.S_ISREG(info.st_mode) and info.st_uid == os.getuid())
        check(info.st_nlink == 1 and not info.st_mode & 0o077)

    def _native(self, fd):
        check(self.pid == os.getpid() and not self.closed)
        self._parent_current()
        assert self.lock_fd is not None
        check(canonical(self.value) == self._policy)
        self.pin.matches(fd)
        info = os.stat(bootstrap.NAME, dir_fd=fd, follow_symlinks=False)
        self._private(info)
        check(file_identity(info) == self.bootstrap_identity)
        info = os.stat("writer.lock", dir_fd=fd, follow_symlinks=False)
        self._private(info)
        check(file_identity(info) == self.lock_identity == file_identity(os.fstat(self.lock_fd)))
        for suffix in ("-journal", "-wal", "-shm"):
            try:
                os.stat(DATABASE + suffix, dir_fd=fd, follow_symlinks=False)
            except FileNotFoundError:
                continue
            raise AllocationRecoveryError()  # Hot/uncertain transactions are not facts.
        check(
            bootstrap.receipt(self.value["directory"], self.value["bootstrap_sha256"]) == self.body
        )
        check(self.target.record() == self.body["target"])
        check(self.scope == binding(self.target, self.body["custody_sha256"]))

    def _state(self):
        return self._snapshot()[1]

    def _snapshot(self):
        with opened(self.value["directory"], directory=True) as directory_fd:
            self._native(directory_fd)
            fd = os.open(
                DATABASE,
                os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK | os.O_CLOEXEC,
                dir_fd=directory_fd,
            )
            try:
                info = os.fstat(fd)
                self._private(info)
                check(0 < info.st_size <= contract.MAX_BYTES + 4 * 1024 * 1024)
                identity = file_identity(info)
                check(self.database_identity is None or self.database_identity == identity)
                uri = (
                    "file:" + quote(self.value["directory"] + "/" + DATABASE, safe="/") + "?mode=ro"
                )
                with closing(sqlite3.connect(uri, uri=True, isolation_level=None)) as db:
                    db.execute("PRAGMA query_only=ON")
                    db.execute("PRAGMA trusted_schema=OFF")
                    check(db.execute("PRAGMA journal_mode").fetchone()[0] == "delete")
                    schema = db.execute("SELECT name,sql FROM sqlite_schema").fetchall()
                    check(len(schema) == len(SCHEMA))
                    check({name: " ".join(sql.split()) for name, sql in schema} == SCHEMA)
                    header = db.execute("SELECT body FROM identity").fetchall()
                    check(len(header) == 1 and type(header[0][0]) is str)
                    check(len(header[0][0]) <= 32768)
                    bundle = decode_json(header[0][0].encode(), "native journal identity")
                    check(canonical(bundle).decode() == header[0][0])
                    check(
                        bundle
                        == {
                            "schema_version": 1,
                            "scope": self.scope,
                            "journal_key": self.body["public_key"],
                            "records": [],
                        }
                    )
                    count, size = db.execute(
                        "SELECT count(*),coalesce(sum(length(body)),0) FROM records"
                    ).fetchone()
                    check(0 <= count <= contract.MAX_RECORDS and 0 <= size <= contract.MAX_BYTES)
                    for seq, encoded in db.execute(
                        "SELECT sequence,body FROM records ORDER BY sequence"
                    ):
                        check(seq == len(bundle["records"]) + 1 and type(encoded) is str)
                        record = decode_json(encoded.encode(), "native journal record")
                        check(canonical(record).decode() == encoded)
                        bundle["records"].append(record)
                    state = contract.replay(bundle, self.scope, self.body["public_key"])
                check(file_identity(os.fstat(fd)) == identity)
                check(
                    file_identity(os.stat(DATABASE, dir_fd=directory_fd, follow_symlinks=False))
                    == identity
                )
                self._native(directory_fd)
                self.database_identity = identity
                return bundle, state
            finally:
                os.close(fd)

    def _native_current(self):
        check(self.pid == os.getpid() and not self.closed)
        check(canonical(self.value) == self._policy)
        with opened(self.value["directory"], directory=True) as fd:
            self._native(fd)
            info = os.stat(DATABASE, dir_fd=fd, follow_symlinks=False)
            self._private(info)
            check(file_identity(info) == self.database_identity)

    def close(self):
        check(self.pid == os.getpid())
        with self.mutex:
            if not self.closed:
                self.closed = True
                try:
                    if self.source is not None:
                        self.source.close()
                finally:
                    descriptor, self.lock_fd = self.lock_fd, None
                    if descriptor is not None:
                        os.close(descriptor)


class _CommittedRemote:
    """Same release-recovery pattern: original raw guards around each fixed RPC."""

    def __init__(self, recovery, snapshot):
        self.recovery, self.snapshot = recovery, snapshot

    def _call(self, method, *args):
        check(
            method
            in {
                "get_registration",
                "list_sessions",
                "get_session",
                "get_receipt",
                "append_snapshot",
            }
        )
        r = self.recovery
        r._guard(self.snapshot)
        if method == "append_snapshot":
            snapshot = verify(args[0], r.registered)
            expected = raw.projected(
                self.snapshot, r.registered, r.target, r.value["source"]["session_id"]
            )
            check(any(snapshot == row["snapshot"] for row in expected))
            local = r.source.box.c.execute(
                "SELECT envelope FROM snapshots WHERE session=? AND seq=?",
                (snapshot["session_id"], snapshot["sequence"]),
            ).fetchall()
            check(local == [(canonical(args[0]).decode(),)])
        result = getattr(r.source.remote, method)(*args)
        r._guard(self.snapshot)
        return result

    def get_registration(self):
        return self._call("get_registration")

    def list_sessions(self):
        return self._call("list_sessions")

    def get_session(self, session):
        return self._call("get_session", session)

    def get_receipt(self, session, sequence):
        return self._call("get_receipt", session, sequence)

    def append_snapshot(self, envelope):
        return self._call("append_snapshot", envelope)


class RuntimeAllocationRawRecovery(_OriginalRawJournal):
    """Close-only by default; explicit committed-prefix transport invents no end."""

    def __init__(self, value, *, parent_custody=None, committed_prefix_only=False):
        check(type(committed_prefix_only) is bool)
        self.committed_prefix_only = self._original_prefix_only = committed_prefix_only
        super().__init__(parent_custody=parent_custody)
        try:
            state = self._open_journal(inputs(value))
            bootstrap.validate_policy(self.body["source_policy"])
            declared = self.value["source"]
            check(
                self.body["source_policy"]
                == {k: declared[k] for k in ("registration_sha256", "session_id", "max_age_us")}
            )
            self._committed(state)
            self.source = RuntimeAllocationSource(declared)
            self._source = self.source
            self.key, self.token = self.source.box.private_key, self.source.remote.token
            self.registered = self.source.box.registered
            self.current()
            self._prefix(state)
        except BaseException as error:
            try:
                self.close()
            finally:
                if isinstance(error, Exception):
                    raise AllocationRecoveryError() from None
                raise error

    def __repr__(self):
        return "RuntimeAllocationRawRecovery()"

    def _committed(self, state):
        check(self.committed_prefix_only is self._original_prefix_only)
        check(state.get("gpu_allocation_open") is not None)
        check(self._original_prefix_only or state.get("gpu_allocation_close") is not None)

    def current(self):
        check(self.committed_prefix_only is self._original_prefix_only)
        self._native_current()
        assert self.source is not None
        check(self.source is self._source)
        self.source.current()
        declared = self.value["source"]
        check(
            read_registration(declared["registration_file"])
            == self.registered
            == self.source.box.registered
        )
        check(digest(self.registered) == declared["registration_sha256"])
        check(bootstrap.key_at(declared["key_file"]) == self.key == self.source.box.private_key)
        check(
            read_token(declared["transport"]["token_file"])
            == self.token
            == self.source.remote.token
        )

    def _prefix(self, state):
        assert self.source is not None
        self.current()
        expected = raw.projected(
            state, self.registered, self.target, self.value["source"]["session_id"]
        )
        self._committed(state)
        self.source.box.validate()
        local = self.source.box.c.execute(
            "SELECT session,seq,raw FROM snapshots ORDER BY session,seq"
        ).fetchall()
        check(len(local) <= len(expected))
        for (session, seq, encoded), row in zip(local, expected, strict=False):
            check(session == row["snapshot"]["session_id"] and seq == row["snapshot"]["sequence"])
            check(decode(encoded) == row["snapshot"])
        return expected, len(local)

    def _recover(self):
        assert self.source is not None
        state = self._state()
        rows, retained = self._prefix(state)
        for row in rows[retained:]:
            check(self._state() == state)
            self.current()
            self.source.box.append(row["snapshot"])
        check(self._state() == state)
        self._prefix(state)
        return {
            "contract": PROFILE,
            "target_sha256": self.target.sha256,
            "bootstrap_sha256": self.value["bootstrap_sha256"],
            "committed_close_raw_recovered": state.get("gpu_allocation_close") is not None,
            **({"committed_prefix_raw_recovered": True} if self._original_prefix_only else {}),
            **self.source.box.status(),
            "allocation_authority_verified": False,
            "physical_release_verified": False,
            "settlement_authorized": False,
        }

    def _guard(self, snapshot):
        check(self._state() == snapshot)
        self._prefix(snapshot)

    def recover(self):
        try:
            check(self.pid == os.getpid())  # Before an inherited RLock can block.
            with self.mutex:
                return self._recover()
        except Exception:
            raise AllocationRecoveryError() from None

    def flush(self):
        from gpu_platform_agent.runtime_allocation_source_install import _registered

        try:
            assert self.source is not None
            check(self.pid == os.getpid())
            with self.mutex:
                self._recover()
                self.current()
                snapshot = self._state()
                remote = _CommittedRemote(self, snapshot)
                _registered(remote, self.registered)
                result = self.source.box.flush(remote)
                self._guard(snapshot)
                _registered(remote, self.registered)
                self._guard(snapshot)
                return self._recover() | {"delivered": result["delivered"]}
        except Exception:
            raise AllocationRecoveryError() from None


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input", required=True, metavar="PINNED_PRIVATE_CONFIG")
    parser.add_argument("--flush", action="store_true")
    parser.add_argument(
        "--committed-prefix",
        action="store_true",
        help="Copy original committed prefix even without Close; never infer missing raw or end",
    )
    args = parser.parse_args(argv)
    recovery = None
    try:
        with opened(args.input, directory=False) as fd:
            value = decode_json(file_bytes(fd, 65536), "allocation recovery inputs")
        recovery = RuntimeAllocationRawRecovery(value, committed_prefix_only=args.committed_prefix)
        result = recovery.flush() if args.flush else recovery.recover()
    except Exception:
        print("RuntimeAllocationRawRecoveryRejected", file=sys.stderr)
        return 1
    finally:
        if recovery is not None:
            recovery.close()
    print(json.dumps(result, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
