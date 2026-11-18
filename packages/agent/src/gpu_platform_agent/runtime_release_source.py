"""Existing independent release raw/ACK custody, never native return authority.

Opening is local only. The original issuer/relay must serialize use and close;
this is not an OS lock against a hostile owner. No fact is synthesized here.
"""

import argparse
import json
import os
import stat
import sys
import threading
from urllib.parse import urlsplit

from gpu_platform_evidence import canonical, digest
from gpu_platform_evidence.node_observation import public_key, sha, shape
from gpu_platform_evidence.release_authority import registration

from gpu_platform_agent.authority_relay import AuthorityRemote, read_registration, read_token
from gpu_platform_agent.pinned_https import literal_address
from gpu_platform_agent.release_outbox import ReleaseOutbox
from gpu_platform_agent.runtime_bootstrap import key_at
from gpu_platform_agent.scoped_runc import DirectoryPin, file_bytes, opened, path_parts
from gpu_platform_agent.strict_json import decode_json

PROFILE = "gpu-platform-runtime-release-source/v1"


class ReleaseSourceError(ValueError):
    def __init__(self):
        super().__init__("RuntimeReleaseSourceRejected")


def check(value):
    if not value:
        raise ReleaseSourceError()


def inputs(value, *, owner_uid=None):
    return _inputs(value, pinned=True, owner_uid=owner_uid)


def initial_policy_inputs(value):
    return _inputs(value, pinned=False)


def _inputs(value, *, pinned, owner_uid=None):
    try:
        raw = canonical(value)
        check(len(raw) <= 32768)
        value = json.loads(raw)
        shape(
            value,
            "profile directory registration_file registration_sha256 key_file transport"
            + (" directory_pin" if pinned else ""),
        )
        check(value["profile"] == PROFILE)
        for name in ("directory", "registration_file", "key_file"):
            path_parts(value[name])
        sha(value["registration_sha256"])
        if pinned:
            shape(value["directory_pin"], "device inode owner mode")
            p = value["directory_pin"]
            check(all(type(v) is int and v >= 0 for v in p.values()))
            check(
                p["inode"] > 0 and p["owner"] == (os.getuid() if owner_uid is None else owner_uid)
            )
            check(stat.S_ISDIR(p["mode"]) and p["mode"] & 0o077 == 0)
        t = value["transport"]
        shape(
            t,
            "server token_file ca_file ca_sha256"
            + (" connect_address" if type(t) is dict and "connect_address" in t else ""),
        )
        path_parts(t["token_file"])
        check(type(t["server"]) is str)
        origin = urlsplit(t["server"])
        check(
            origin.scheme in {"http", "https"}
            and origin.hostname
            and origin.username is origin.password is None
            and not origin.query
            and not origin.fragment
            and origin.path in {"", "/"}
            and (origin.port is None or 0 < origin.port <= 65535)
        )
        if origin.scheme == "http":
            check(origin.hostname in {"127.0.0.1", "localhost", "::1"})
            check(t["ca_file"] is t["ca_sha256"] is None)
        else:
            path_parts(t["ca_file"])
            sha(t["ca_sha256"])
        if "connect_address" in t:
            check(origin.scheme == "https")
            literal_address(t["connect_address"])
        return value
    except Exception:
        raise ReleaseSourceError() from None


class RuntimeReleaseSource:
    def __init__(self, value, *, threadsafe=False):
        box = None
        try:
            check(type(threadsafe) is bool)
            self._value = inputs(value)
            self._policy = canonical(self._value)
            self.pid, self.closed = os.getpid(), False
            self._replay_mutex = threading.RLock()
            self._pin = DirectoryPin(**self._value["directory_pin"])
            self._directory()
            self._registered = read_registration(self._value["registration_file"])
            registration(self._registered)
            check(digest(self._registered) == self._value["registration_sha256"])
            self._key = key_at(self._value["key_file"])
            check(public_key(self._key) == self._registered["registration"]["public_key"])
            t = self._value["transport"]
            self.remote = self._remote = AuthorityRemote(
                "release",
                t["server"],
                read_token(t["token_file"]),
                ca_file=t["ca_file"],
                ca_sha256=t["ca_sha256"],
                **({"connect_address": t["connect_address"]} if "connect_address" in t else {}),
            )
            self._token = self.remote.token
            self._destination = (self.remote.kind, self.remote.server, self.remote.connect_address)
            box = ReleaseOutbox(
                self._value["directory"],
                self._registered,
                self._key,
                create=False,
                threadsafe=threadsafe,
            )
            self.box = self._box = box
            self.current()
        except BaseException as error:
            self.closed = True
            try:
                if box is not None:
                    box.close()
            finally:
                if isinstance(error, Exception):
                    raise ReleaseSourceError() from None
                raise error

    def __repr__(self):
        return "RuntimeReleaseSource()"

    def _directory(self):
        with opened(self._value["directory"], directory=True) as fd:
            self._pin.matches(fd)

    def current(self):
        """Local custody only, not current remote authorization or release proof."""
        try:
            check(self.pid == os.getpid() and not self.closed)
            check(canonical(self._value) == self._policy)
            check(self.box is self._box and self.remote is self._remote)
            check(
                (self.remote.kind, self.remote.server, self.remote.connect_address)
                == self._destination
            )
            self._directory()
            self.box.current()
            for path in (
                self._value["registration_file"],
                self._value["key_file"],
                self._value["transport"]["token_file"],
            ):
                with opened(path, directory=False):
                    pass
            check(digest(self.box.registered) == self._value["registration_sha256"])
            check(read_registration(self._value["registration_file"]) == self._registered)
            check(key_at(self._value["key_file"]) == self.box.private_key == self._key)
            check(
                read_token(self._value["transport"]["token_file"])
                == self.remote.token
                == self._token
            )
            check(not self.box.status()["quarantined"])
        except Exception:
            raise ReleaseSourceError() from None

    def flush(self):
        """Reuse authenticated registration and original lookup-before-retry relay."""
        from gpu_platform_agent.runtime_source_replay import flush_retained

        try:
            return flush_retained(self)
        except Exception:
            raise ReleaseSourceError() from None

    def close(self):
        check(self.pid == os.getpid())
        with self._replay_mutex:
            if not self.closed:
                self.box.close()
                self.closed = True


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source", required=True, metavar="PINNED_PRIVATE_CONFIG")
    parser.add_argument("--flush", action="store_true")
    args = parser.parse_args(argv)
    source = None
    try:
        with opened(args.source, directory=False) as fd:
            value = decode_json(file_bytes(fd, 32768), "existing release source")
        source = RuntimeReleaseSource(value)
        result = source.flush() if args.flush else source.box.status()
        source.current()
    except Exception:
        print("RuntimeReleaseSourceRejected", file=sys.stderr)
        return 1
    finally:
        if source is not None:
            source.close()
    print(json.dumps(result, sort_keys=True))
    return 0


if __name__ == "__main__":
    from gpu_platform_agent.runtime_release_source import main as canonical_main

    raise SystemExit(canonical_main())
