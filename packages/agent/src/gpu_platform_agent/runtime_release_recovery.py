"""Copy original committed release facts after owner loss, never observe anew.

Uses the SAME read-only bootstrap/S1 lock as allocation raw recovery and the
existing release outbox/registration/lookup-before-retry relay. No native key,
runtime/driver/clock, new source/session, repair, physical grant or accountant.
"""

import argparse
import json
import os
import sys
from typing import cast

from gpu_platform_evidence import canonical, digest
from gpu_platform_evidence.node_observation import sha, shape, uuid
from gpu_platform_evidence.release_authority import verify

from gpu_platform_agent.runtime_allocation_recovery import _OriginalRawJournal
from gpu_platform_agent.runtime_allocation_source_install import NAME, _registered
from gpu_platform_agent.runtime_release_source import RuntimeReleaseSource
from gpu_platform_agent.runtime_release_source import inputs as source_inputs
from gpu_platform_agent.scoped_runc import (
    DirectoryPin,
    file_bytes,
    file_identity,
    opened,
    path_parts,
)
from gpu_platform_agent.strict_json import decode_json

PROFILE = "gpu-platform-runtime-release-raw-recovery/v1"
ROWS = {
    "independent_deadline": "gpu_deadline_facts",
    "launch_fence": "gpu_fence_facts",
    "physical_release": "gpu_physical_facts",
    "operational_release": "gpu_operational_facts",
}


class ReleaseRecoveryError(ValueError):
    def __init__(self):
        super().__init__("RuntimeReleaseRawRecoveryRejected")


def check(value):
    if not value:
        raise ReleaseRecoveryError()


def inputs(value):
    try:
        check(type(value) is dict and len(canonical(value)) <= 65536)
        value = decode_json(canonical(value), "release raw recovery inputs")
        shape(
            value,
            "profile directory bootstrap_sha256 capability session_id source_declaration_sha256 source",
        )
        check(value["profile"] == PROFILE)
        path_parts(value["directory"])
        sha(value["bootstrap_sha256"])
        sha(value["source_declaration_sha256"])
        uuid(value["session_id"])
        check(type(value["capability"]) is str and value["capability"] in ROWS)
        value["source"] = source_inputs(value["source"])
        check(value["directory"] != value["source"]["directory"])
        return value
    except Exception:
        raise ReleaseRecoveryError() from None


class _CommittedRemote:
    """Deny-only pre/post original S1/source guard around fixed relay methods."""

    def __init__(self, recovery, snapshot):
        self.recovery, self.snapshot = recovery, snapshot

    def _call(self, method, *args):
        check(
            method
            in {"get_registration", "list_sessions", "get_session", "get_receipt", "append_fact"}
        )
        r = self.recovery
        r._guard(self.snapshot)
        if method == "append_fact":
            fact = verify(args[0], r.registered)
            check(any(fact == row["fact"] for row in self.snapshot[r.rows_key]))
            local = r.source.box.c.execute(
                "SELECT envelope FROM facts WHERE session=? AND seq=?",
                (fact["session_id"], fact["sequence"]),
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

    def append_fact(self, envelope):
        return self._call("append_fact", envelope)


class RuntimeReleaseRawRecovery(_OriginalRawJournal):
    """Already committed raw only; signature/ACK/exit is NOT current GPU authority.

    The original initialized source.json + separately pinned declaration SHA
    bind the destination BEFORE credentials. Missing facts remain Unknown.
    The original member writer lock excludes live owners and other recoverers.
    """

    def __init__(self, value, *, parent_custody=None):
        super().__init__(parent_custody=parent_custody)
        try:
            state = self._open_journal(inputs(value))
            self.capability = self.value["capability"]
            self.rows_key = ROWS[self.capability]
            rows = state.get(self.rows_key, [])
            check(rows and state.get("gpu_allocation_close") is not None)
            check(self.body.get("gpu_managed") is True and "gpu_native_installation" in self.body)
            self.source_policy = decode_json(
                canonical(rows[0]["source"]), "original release policy"
            )
            self.source_policy_raw = canonical(self.source_policy)
            self.selection_pin = self.capability, self.rows_key, self.source_policy_raw
            policy = self.source_policy
            check(policy["bootstrap_sha256"] == self.value["bootstrap_sha256"])
            check(
                policy["native_installation_sha256"] == digest(self.body["gpu_native_installation"])
            )
            check(policy["session_id"] == self.value["session_id"])
            registered = policy["registered"]
            check(registered["registration"]["capabilities"] == [self.capability])
            check(registered["registration"]["public_key"] != self.body["public_key"])
            check(digest(registered) == self.value["source"]["registration_sha256"])
            check(all(row["source"] == policy for row in rows))
            if self.capability == "operational_release":
                # The prospective S1 policy also pins the original credential
                # destination. Never re-select it from recovery caller JSON.
                check(
                    digest(self.value["source"])
                    == state["gpu_operating_policy"]["release_source_policy_sha256"]
                )
            self.declaration_identity = None
            self._declaration()  # Original declaration/destination, BEFORE key/token/CA reads.
            self.source = RuntimeReleaseSource(self.value["source"], threadsafe=True)
            self._source = self.source
            self.registered = registered
            check(self.source.box.registered == registered)
            self.current()
            self._prefix(state)
        except BaseException as error:
            try:
                self.close()
            finally:
                if isinstance(error, Exception):
                    raise ReleaseRecoveryError() from None
                raise error

    def __repr__(self):
        return "RuntimeReleaseRawRecovery()"

    def _declaration(self):
        value = self.value["source"]
        with opened(value["directory"], directory=True) as directory:
            DirectoryPin(**value["directory_pin"]).matches(directory)
            fd = os.open(
                NAME, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK | os.O_CLOEXEC, dir_fd=directory
            )
            try:
                info = os.fstat(fd)
                self._private(info)
                identity = file_identity(info)
                check(self.declaration_identity in {None, identity})
                raw = file_bytes(fd, 32768)
                check(raw == canonical(value))
                check(digest(value) == self.value["source_declaration_sha256"])
                check(file_identity(os.fstat(fd)) == identity)
                check(
                    file_identity(os.stat(NAME, dir_fd=directory, follow_symlinks=False))
                    == identity
                )
                self.declaration_identity = identity
            finally:
                os.close(fd)

    def current(self):
        try:
            self._native_current()
            check(
                (self.capability, self.rows_key, canonical(self.source_policy))
                == self.selection_pin
            )
            self._declaration()
            check(self.source is self._source)
            cast(RuntimeReleaseSource, self.source).current()
            check(
                cast(RuntimeReleaseSource, self.source).box.registered
                == self.registered
                == self.source_policy["registered"]
            )
        except Exception:
            raise ReleaseRecoveryError() from None

    def _prefix(self, state):
        self.current()
        rows = state.get(self.rows_key, [])
        check(rows and all(canonical(row["source"]) == self.source_policy_raw for row in rows))
        cast(RuntimeReleaseSource, self.source).box.validate()
        local = (
            cast(RuntimeReleaseSource, self.source)
            .box.c.execute("SELECT session,seq,raw FROM facts ORDER BY session,seq")
            .fetchall()
        )
        check(len(local) <= len(rows))
        for (session, sequence, raw), row in zip(local, rows, strict=False):
            check(session == self.value["session_id"] == row["fact"]["session_id"])
            check(sequence == row["fact"]["sequence"])
            check(raw == canonical(row["fact"]).decode())
        return rows, len(local)

    def _guard(self, snapshot):
        check(self._state() == snapshot)
        self._prefix(snapshot)

    def _recover(self):
        snapshot = self._state()
        rows, retained = self._prefix(snapshot)
        for row in rows[retained:]:
            self._guard(snapshot)
            cast(RuntimeReleaseSource, self.source).box.append(row["fact"])
        self._guard(snapshot)
        return snapshot, {
            "contract": PROFILE,
            "target_sha256": self.target.sha256,
            "bootstrap_sha256": self.value["bootstrap_sha256"],
            "capability": self.capability,
            "committed_release_raw_recovered": True,
            **cast(RuntimeReleaseSource, self.source).box.status(),
            "allocation_authority_verified": False,
            "independent_deadline_verified": False,
            "launch_fence_verified": False,
            "physical_release_verified": False,
            "settlement_authorized": False,
        }

    def recover(self):
        try:
            check(self.pid == os.getpid())  # Before inherited locks.
            with self.mutex:
                return self._recover()[1]
        except Exception:
            raise ReleaseRecoveryError() from None

    def flush(self):
        try:
            check(self.pid == os.getpid())
            with self.mutex:
                snapshot, _ = self._recover()
                remote = _CommittedRemote(self, snapshot)
                _registered(remote, self.registered)
                result = cast(RuntimeReleaseSource, self.source).box.flush(remote)
                self._guard(snapshot)
                _registered(remote, self.registered)
                self._guard(snapshot)
                return self._recover()[1] | {"delivered": result["delivered"]}
        except Exception:
            raise ReleaseRecoveryError() from None

    def close(self):
        try:
            super().close()
        except Exception:
            raise ReleaseRecoveryError() from None


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input", required=True, metavar="PINNED_PRIVATE_CONFIG")
    parser.add_argument("--flush", action="store_true")
    args = parser.parse_args(argv)
    recovery = None
    try:
        with opened(args.input, directory=False) as fd:
            value = decode_json(file_bytes(fd, 65536), "release recovery inputs")
        recovery = RuntimeReleaseRawRecovery(value)
        result = recovery.flush() if args.flush else recovery.recover()
    except Exception:
        print("RuntimeReleaseRawRecoveryRejected", file=sys.stderr)
        return 1
    finally:
        if recovery is not None:
            recovery.close()
    print(json.dumps(result, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
