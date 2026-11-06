"""Prepare a source's connection address for a NEW lifetime, using GET only.

Never mutate a live source/remote, rewrite source.json, open an outbox, rotate
credentials or grant execution/release/accounting rights. The TLS origin and CA
remain unchanged. The caller supplies independent current scope and input hash;
the subsequent original source constructor and native current checks still run.
"""

import argparse
import json
import os
import sys
from contextlib import ExitStack
from urllib.parse import urlsplit

from gpu_platform_evidence import canonical, digest
from gpu_platform_evidence.allocation_authority import registration as allocation_registration
from gpu_platform_evidence.node_observation import public_key, sha, shape, uuid
from gpu_platform_evidence.release_authority import registration as release_registration

from gpu_platform_agent.authority_relay import _read, read_registration
from gpu_platform_agent.pinned_https import literal_address
from gpu_platform_agent.runtime_allocation_source import inputs as allocation_inputs
from gpu_platform_agent.runtime_allocation_source_install import _registered, _remote
from gpu_platform_agent.runtime_bootstrap import key_at
from gpu_platform_agent.runtime_release_source import inputs as release_inputs
from gpu_platform_agent.scoped_runc import DirectoryPin, file_identity, opened
from gpu_platform_agent.strict_json import decode_json


class SourceTransportPreparationError(ValueError):
    def __init__(self):
        super().__init__("SourceTransportPreparationRejected")


def check(value):
    if not value:
        raise SourceTransportPreparationError()


def prepare(kind, source, *, expected_inputs_sha256, expected_scope, connect_address):
    """Return detached inputs, not a replacement handle or cached authorization.

    All original paths, registration, epoch, key, token and retained history are
    preserved. Existing/used sources are allowed: catalog count is informational,
    not a head/ACK. There is no retry on TLS/auth/read failure or concurrent loss.
    """
    try:
        check(type(kind) is str and kind in {"allocation", "release"})
        validate = allocation_inputs if kind == "allocation" else release_inputs
        original = validate(source)  # rejects live handles; detached canonical copy
        sha(expected_inputs_sha256)
        check(digest(original) == expected_inputs_sha256)
        scope = json.loads(canonical(expected_scope))
        shape(scope, "cluster_uid node_uid boot_id")
        for value in scope.values():
            uuid(value)
        check(urlsplit(original["transport"]["server"]).scheme == "https")
        literal_address(connect_address)
        prepared = json.loads(canonical(original))
        prepared["transport"]["connect_address"] = connect_address
        prepared = validate(prepared)
        with ExitStack() as stack:
            root = stack.enter_context(opened(original["directory"], directory=True))
            pin = DirectoryPin(**original["directory_pin"])
            pin.matches(root)
            paths = (
                original["registration_file"],
                original["key_file"],
                original["transport"]["token_file"],
                original["transport"]["ca_file"],
            )
            held = [stack.enter_context(opened(path, directory=False)) for path in paths]
            identities = [file_identity(os.fstat(fd)) for fd in held]
            registered = read_registration(original["registration_file"])
            (allocation_registration if kind == "allocation" else release_registration)(registered)
            check(digest(registered) == original["registration_sha256"])
            check(registered["registration"]["scope"] == scope)
            check(
                public_key(key_at(original["key_file"])) == registered["registration"]["public_key"]
            )
            remote = _remote(prepared["transport"], kind)

            def local_current():
                pin.matches(root)
                with opened(original["directory"], directory=True) as fresh:
                    pin.matches(fresh)
                for path, fd, identity in zip(paths, held, identities, strict=True):
                    check(file_identity(os.fstat(fd)) == identity)
                    with opened(path, directory=False) as fresh:
                        check(file_identity(os.fstat(fresh)) == identity)
                check(digest(source) == expected_inputs_sha256)

            local_current()
            _registered(remote, registered)
            local_current()
            catalog = remote.list_sessions()
            shape(catalog, "items")
            check(type(catalog["items"]) is list and len(catalog["items"]) <= 10000)
            check(all(type(item) is dict for item in catalog["items"]))
            local_current()
            _registered(remote, registered)
            local_current()
            r = registered["registration"]
            return dict(
                source_inputs=prepared,
                original_inputs_sha256=expected_inputs_sha256,
                prepared_inputs_sha256=digest(prepared),
                source_id=r["source_id"],
                epoch=r["epoch"],
                revision=r["revision"],
                scope=scope,
                central_session_count=len(catalog["items"]),
                new_lifetime_only=True,
                live_source_retargeted=False,
                source_files_written=False,
                outbox_opened=False,
                accounting_eligible=False,
                release_verified=False,
                execution_enabled=False,
            )
    except Exception:
        raise SourceTransportPreparationError() from None


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--kind", choices=("allocation", "release"), required=True)
    parser.add_argument("--source", required=True)
    parser.add_argument("--inputs-sha256", required=True)
    parser.add_argument("--scope-json", required=True)
    parser.add_argument("--connect-address", required=True)
    args = parser.parse_args(argv)
    try:
        raw = _read(args.source, 32768, private=True)
        scope_raw = args.scope_json.encode()
        check(len(scope_raw) <= 1024)
        value = prepare(
            args.kind,
            decode_json(raw, "source transport inputs"),
            expected_inputs_sha256=args.inputs_sha256,
            expected_scope=decode_json(scope_raw, "source transport scope"),
            connect_address=args.connect_address,
        )
        check(_read(args.source, 32768, private=True) == raw)
        print(json.dumps(value, sort_keys=True))
        return 0
    except Exception:
        print("SourceTransportPreparationRejected", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
