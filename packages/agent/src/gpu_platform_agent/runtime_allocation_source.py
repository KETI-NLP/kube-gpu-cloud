"""Closed operational inputs for an EXISTING allocation source.

No registration/key/session/schema creation, HTTP request, flush or native effect
occurs while opening. Existing custody must serialize readers/writers and drain
borrowers before close. A source/head is not allocation or fence authority.
"""

import argparse
import json
import os
import stat
import sys
import threading
from datetime import timedelta
from urllib.parse import urlsplit

from gpu_platform_evidence import canonical, digest
from gpu_platform_evidence.allocation_authority import registration
from gpu_platform_evidence.node_observation import public_key, sha, shape, uuid

from gpu_platform_agent.allocation_outbox import AllocationOutbox
from gpu_platform_agent.authority_relay import AuthorityRemote, read_registration, read_token
from gpu_platform_agent.pinned_https import literal_address
from gpu_platform_agent.runtime_allocation_head import RuntimeAllocationHeadInputs
from gpu_platform_agent.runtime_allocation_publish import RuntimeAllocationPublisher
from gpu_platform_agent.runtime_bootstrap import key_at
from gpu_platform_agent.scoped_runc import DirectoryPin, file_bytes, opened, path_parts
from gpu_platform_agent.strict_json import decode_json

PROFILE = "gpu-platform-runtime-allocation-source/v1"


class AllocationSourceError(ValueError):
    def __init__(self):
        super().__init__("RuntimeAllocationSourceRejected")


def check(value):
    if not value:
        raise AllocationSourceError()


def inputs(value, *, owner_uid=None):
    """Validate/detach all JSON fields BEFORE opening any file or connection."""
    return _inputs(value, pinned=True, owner_uid=owner_uid)


def initial_policy_inputs(value):
    """Pure FIRST-install policy only; cannot open/adopt an unpinned source."""
    return _inputs(value, pinned=False)


def _inputs(value, *, pinned, owner_uid=None):
    try:
        check(type(value) is dict)
        raw = canonical(value)
        check(len(raw) <= 32768)
        value = json.loads(raw)
        check(
            set(value)
            == set(
                (
                    "profile directory registration_file registration_sha256 "
                    "key_file session_id max_age_us transport"
                    + (" directory_pin" if pinned else "")
                ).split()
            )
        )
        check(value["profile"] == PROFILE)
        for name in ("directory", "registration_file", "key_file"):
            path_parts(value[name])
        sha(value["registration_sha256"])
        uuid(value["session_id"])
        check(type(value["max_age_us"]) is int and 0 < value["max_age_us"] < 2**63)
        if pinned:
            pin = value["directory_pin"]
            check(type(pin) is dict and set(pin) == {"device", "inode", "owner", "mode"})
            check(all(type(v) is int and v >= 0 for v in pin.values()))
            check(
                pin["inode"] > 0
                and pin["owner"] == (os.getuid() if owner_uid is None else owner_uid)
            )
            check(stat.S_ISDIR(pin["mode"]) and pin["mode"] & 0o077 == 0)
        transport = value["transport"]
        check(
            type(transport) is dict
            and set(transport)
            == {"server", "token_file", "ca_file", "ca_sha256"}
            | ({"connect_address"} if "connect_address" in transport else set())
        )
        path_parts(transport["token_file"])
        check(type(transport["server"]) is str)
        origin = urlsplit(transport["server"])
        check(
            origin.scheme in {"https", "http"}
            and origin.hostname
            and origin.username is origin.password is None
            and not origin.query
            and not origin.fragment
            and origin.path in {"", "/"}
        )
        # Force port syntax validation even though transport opens no socket yet.
        check(origin.port is None or 0 < origin.port <= 65535)
        if origin.scheme == "http":
            check(origin.hostname in {"127.0.0.1", "localhost", "::1"})
            check(transport["ca_file"] is transport["ca_sha256"] is None)
        else:
            path_parts(transport["ca_file"])
            sha(transport["ca_sha256"])
        if "connect_address" in transport:
            check(origin.scheme == "https")
            literal_address(transport["connect_address"])
        return value
    except Exception:
        raise AllocationSourceError() from None


class RuntimeAllocationSource:
    """Own one existing SQLite connection; lend SAME policy to native inputs.

    Retained raw/ACK/quarantine are validated, never repaired. Empty original
    history may remain pending; it does not supply a positive current head.
    Credential transport is existing AuthorityRemote, not a pluggable provider.
    """

    def __init__(self, value):
        box = None
        try:
            value = inputs(value)
            self._value, self._policy = value, canonical(value)
            self.directory, self.pin = value["directory"], DirectoryPin(**value["directory_pin"])
            self._directory_policy = self.directory, self.pin
            self.pid, self.closed = os.getpid(), False
            self._replay_mutex = threading.RLock()
            self._directory()
            registered = read_registration(value["registration_file"])
            registration(registered)
            check(digest(registered) == value["registration_sha256"])
            self._registered = registered
            key = key_at(value["key_file"])
            check(public_key(key) == registered["registration"]["public_key"])
            transport = value["transport"]
            self.remote = AuthorityRemote(
                "allocation",
                transport["server"],
                read_token(transport["token_file"]),
                ca_file=transport["ca_file"],
                ca_sha256=transport["ca_sha256"],
                **(
                    {"connect_address": transport["connect_address"]}
                    if "connect_address" in transport
                    else {}
                ),
            )
            self._directory()
            box = AllocationOutbox(self.directory, registered, key, threadsafe=True, create=False)
            self.box = box
            sessions = {s[0] for s in self.box.c.execute("SELECT DISTINCT session FROM snapshots")}
            check(not sessions or value["session_id"] in sessions)
            check(not self.box.status()["quarantined"])
            self.head_inputs = RuntimeAllocationHeadInputs(
                self.box,
                self.remote,
                value["registration_sha256"],
                value["session_id"],
                timedelta(microseconds=value["max_age_us"]),
            )
            self._box, self._head, self._key = self.box, self.head_inputs, key
            self._token = self.remote.token
            self._destination = (self.remote.kind, self.remote.server, self.remote.connect_address)
            self.current()
        except BaseException as error:
            self.closed = True
            try:
                if box is not None:
                    box.close()
            finally:
                if isinstance(error, Exception):
                    raise AllocationSourceError() from None
                raise error

    def __repr__(self):
        return "RuntimeAllocationSource()"

    def _directory(self):
        with opened(self.directory, directory=True) as fd:
            self.pin.matches(fd)

    def current(self):
        """Original local custody, NOT fresh remote authorization or a head grant."""
        try:
            check(self.pid == os.getpid() and not self.closed)
            check(canonical(self._value) == self._policy)
            check(self.box is self._box and self.head_inputs is self._head)
            check(type(self.directory) is str and self.directory == self._directory_policy[0])
            check(self.pin is self._directory_policy[1])
            check(self.remote is self.head_inputs.remote)
            check(
                (self.remote.kind, self.remote.server, self.remote.connect_address)
                == self._destination
            )
            self._directory()
            for path in (
                self._value["registration_file"],
                self._value["key_file"],
                self._value["transport"]["token_file"],
            ):
                with opened(path, directory=False):
                    pass
            self.box.current()
            check(read_registration(self._value["registration_file"]) == self._registered)
            check(key_at(self._value["key_file"]) == self.box.private_key == self._key)
            check(
                read_token(self._value["transport"]["token_file"])
                == self.remote.token
                == self._token
            )
            check(not self.box.status()["quarantined"])
            self.head_inputs.current()
        except Exception:
            raise AllocationSourceError() from None

    def inspect_current(self):
        """Explicit GET-only registration check around the existing catalog read.

        Counts are observations, not an atomic head/ACK or readiness receipt.
        Used/nonempty history is reported unchanged, never reset or flushed.
        Existing-mode SQLite may do its normal connection housekeeping.
        """
        from gpu_platform_agent.runtime_allocation_source_install import _registered

        try:
            self.current()
            _registered(self.remote, self._registered)
            self.current()
            catalog = self.remote.list_sessions()
            shape(catalog, "items")
            check(type(catalog["items"]) is list)
            check(all(type(item) is dict for item in catalog["items"]))
            self.current()
            _registered(self.remote, self._registered)
            self.current()
            r = self._registered["registration"]
            return self.box.status() | dict(
                source_id=r["source_id"],
                epoch=r["epoch"],
                revision=r["revision"],
                scope=json.loads(canonical(r["scope"])),
                registration_digest=digest(self._registered),
                current_registration_verified=True,
                central_session_count=len(catalog["items"]),
                accounting_eligible=False,
                release_verified=False,
                execution_enabled=False,
            )
        except Exception:
            raise AllocationSourceError() from None

    def publisher(self, authority, target):
        """Existing publisher under original native authority, not a new writer."""
        try:
            self.current()
            self.head_inputs.matches(authority.allocation_head_reader, target.sha256)
            result = RuntimeAllocationPublisher(authority, target)
            self.current()
            return result
        except Exception:
            raise AllocationSourceError() from None

    def flush(self):
        """Original signed outbox ONLY, even if native custody/journal is lost."""
        from gpu_platform_agent.runtime_source_replay import flush_retained

        try:
            return flush_retained(self)
        except Exception:
            raise AllocationSourceError() from None

    def close(self):
        check(self.pid == os.getpid())
        with self._replay_mutex:
            if not self.closed:
                self.box.close()
                self.closed = True


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source", required=True, metavar="PINNED_PRIVATE_CONFIG")
    action = parser.add_mutually_exclusive_group()
    action.add_argument("--check-registration", action="store_true")
    action.add_argument("--flush", action="store_true")
    args = parser.parse_args(argv)
    source = None
    try:
        with opened(args.source, directory=False) as fd:
            value = decode_json(file_bytes(fd, 32768), "existing allocation source")
        source = RuntimeAllocationSource(value)
        result = (
            source.flush()
            if args.flush
            else source.inspect_current()
            if args.check_registration
            else source.box.status()
        )
        source.current()
    except Exception:
        print("RuntimeAllocationSourceRejected", file=sys.stderr)
        return 1
    finally:
        if source is not None:
            source.close()
    print(json.dumps(result, sort_keys=True))
    return 0


if __name__ == "__main__":
    from gpu_platform_agent.runtime_allocation_source import main as canonical_main

    raise SystemExit(canonical_main())
