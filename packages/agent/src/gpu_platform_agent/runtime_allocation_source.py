"""Closed operational inputs for an EXISTING allocation source.

No registration/key/session/schema creation, HTTP request, flush or native effect
occurs while opening. Existing custody must serialize readers/writers and drain
borrowers before close. A source/head is not allocation or fence authority.
"""

import json
import os
import stat
from datetime import timedelta
from urllib.parse import urlsplit

from gpu_platform_evidence import canonical, digest
from gpu_platform_evidence.allocation_authority import registration
from gpu_platform_evidence.node_observation import public_key, sha, uuid

from gpu_platform_agent.allocation_outbox import AllocationOutbox
from gpu_platform_agent.authority_relay import AuthorityRemote, read_registration, read_token
from gpu_platform_agent.pinned_https import literal_address
from gpu_platform_agent.runtime_allocation_head import RuntimeAllocationHeadInputs
from gpu_platform_agent.runtime_allocation_publish import RuntimeAllocationPublisher
from gpu_platform_agent.runtime_bootstrap import key_at
from gpu_platform_agent.scoped_runc import DirectoryPin, opened, path_parts

PROFILE = "gpu-platform-runtime-allocation-source/v1"


class AllocationSourceError(ValueError):
    def __init__(self):
        super().__init__("RuntimeAllocationSourceRejected")


def check(value):
    if not value:
        raise AllocationSourceError()


def inputs(value):
    """Validate/detach all JSON fields BEFORE opening any file or connection."""
    return _inputs(value, pinned=True)


def initial_policy_inputs(value):
    """Pure FIRST-install policy only; cannot open/adopt an unpinned source."""
    return _inputs(value, pinned=False)


def _inputs(value, *, pinned):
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
            check(pin["inode"] > 0 and pin["owner"] == os.getuid())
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
            self.directory, self.pin = value["directory"], DirectoryPin(**value["directory_pin"])
            self._directory_policy = self.directory, self.pin
            self.pid, self.closed = os.getpid(), False
            self._directory()
            registered = read_registration(value["registration_file"])
            registration(registered)
            check(digest(registered) == value["registration_sha256"])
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
            self.current()
        except Exception:
            if box is not None:
                box.close()
            raise AllocationSourceError() from None

    def __repr__(self):
        return "RuntimeAllocationSource()"

    def _directory(self):
        with opened(self.directory, directory=True) as fd:
            self.pin.matches(fd)

    def current(self):
        try:
            check(self.pid == os.getpid() and not self.closed)
            check(self.box is self._box and self.head_inputs is self._head)
            check(type(self.directory) is str and self.directory == self._directory_policy[0])
            check(self.pin is self._directory_policy[1])
            check(self.remote is self.head_inputs.remote)
            self._directory()
            self.box.current()
            check(self.box.private_key == self._key)
            check(not self.box.status()["quarantined"])
            self.head_inputs.current()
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

    def close(self):
        check(self.pid == os.getpid())
        if not self.closed:
            self.box.close()
            self.closed = True
