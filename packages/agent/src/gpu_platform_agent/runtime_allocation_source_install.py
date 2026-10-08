"""FIRST empty source installation only; never repair/adopt history or grant GPU.

Reuse registered key, existing central intake auth and AllocationOutbox schema.
Every partial/new directory is retained; a second initialize always rejects.
Signed runtime bootstrap later retains the SAME source/session under its owner.
"""

import argparse
import json
import os
import sys
from dataclasses import asdict
from uuid import UUID

from gpu_platform_evidence import canonical, digest
from gpu_platform_evidence.allocation_authority import registration
from gpu_platform_evidence.node_observation import public_key, shape

from gpu_platform_agent.allocation_outbox import AllocationOutbox
from gpu_platform_agent.authority_relay import AuthorityRemote, read_registration, read_token
from gpu_platform_agent.runtime_allocation_source import (
    RuntimeAllocationSource,
    initial_policy_inputs,
)
from gpu_platform_agent.runtime_bootstrap import key_at
from gpu_platform_agent.runtime_sandbox_service import BundleParentPin
from gpu_platform_agent.scoped_runc import DirectoryPin, file_bytes, opened, path_parts
from gpu_platform_agent.strict_json import decode_json

PROFILE = "gpu-platform-runtime-allocation-source-initialize/v1"
NAME = "source.json"


class AllocationSourceInstallError(ValueError):
    def __init__(self):
        super().__init__("RuntimeAllocationSourceInitializeRejected")


def check(value):
    if not value:
        raise AllocationSourceInstallError()


def inputs(value):
    return _inputs(value, "allocation")


def _domain(kind):
    check(kind in {"allocation", "release"})
    if kind == "allocation":
        return (
            PROFILE,
            initial_policy_inputs,
            registration,
            AllocationOutbox,
            RuntimeAllocationSource,
        )
    from gpu_platform_evidence.release_authority import registration as release_registration

    from gpu_platform_agent.release_outbox import ReleaseOutbox
    from gpu_platform_agent.runtime_release_source import (
        RuntimeReleaseSource,
    )
    from gpu_platform_agent.runtime_release_source import (
        initial_policy_inputs as release_policy,
    )

    return (
        "gpu-platform-runtime-release-source-initialize/v1",
        release_policy,
        release_registration,
        ReleaseOutbox,
        RuntimeReleaseSource,
    )


def _inputs(value, kind):
    try:
        raw = canonical(value)
        check(len(raw) <= 32768)
        value = json.loads(raw)
        shape(value, "profile parent parent_pin source")
        profile, policy, *_ = _domain(kind)
        check(value["profile"] == profile)
        path_parts(value["parent"])
        shape(value["parent_pin"], "device inode owner mode")
        parent = BundleParentPin(**value["parent_pin"])
        check(parent.owner == os.getuid() and parent.inode > 0)
        source = policy(value["source"])
        check(source["directory"].rsplit("/", 1)[0] == value["parent"])
        value["source"] = source
        return value
    except Exception:
        raise AllocationSourceInstallError() from None


def _remote(value, kind="allocation"):
    _domain(kind)
    return AuthorityRemote(
        kind,
        value["server"],
        read_token(value["token_file"]),
        ca_file=value["ca_file"],
        ca_sha256=value["ca_sha256"],
        **({"connect_address": value["connect_address"]} if "connect_address" in value else {}),
    )


def _registered(remote, registered):
    current = remote.get_registration()
    check(
        canonical(current)
        == canonical(
            {
                "registration": registered,
                "registration_digest": digest(registered),
                "current_registration": True,
                "accounting_eligible": False,
                "release_verified": False,
                "execution_enabled": False,
            }
        )
    )


def _fresh(remote, registered):
    _registered(remote, registered)
    # A lost source root must never be reconstructed from central metadata.
    check(remote.list_sessions() == {"items": []})


def _current(value, parent, parent_fd, directory, fd):
    parent.matches(parent_fd)
    directory.matches(fd)
    # Retained descriptors alone cannot authorize a replaced pathname.
    with opened(value["parent"], directory=True) as now:
        parent.matches(now)
    with opened(value["source"]["directory"], directory=True) as now:
        directory.matches(now)


def initialize(value):
    return _initialize(value, "allocation")


def _initialize(value, kind):
    box = None
    try:
        value = _inputs(value, kind)
        _, _, validate_registration, outbox, loader = _domain(kind)
        source = value["source"]
        parent = BundleParentPin(**value["parent_pin"])
        registered = read_registration(source["registration_file"])
        validate_registration(registered)
        check(digest(registered) == source["registration_sha256"])
        key = key_at(source["key_file"])
        r = registered["registration"]
        check(public_key(key) == r["public_key"])
        leaf = kind + "-source-" + UUID(r["source_id"]).hex + "-" + UUID(r["epoch"]).hex
        check(source["directory"] == value["parent"] + "/" + leaf)
        remote = (
            _remote(source["transport"])
            if kind == "allocation"
            else _remote(source["transport"], kind)
        )
        with opened(value["parent"], directory=True) as parent_fd:
            parent.matches(parent_fd)
            with opened(value["parent"], directory=True) as now:
                parent.matches(now)
            _fresh(remote, registered)
            parent.matches(parent_fd)
            with opened(value["parent"], directory=True) as now:
                parent.matches(now)
            # Atomic creator race. Existing/partial roots NEVER enter create=True.
            os.mkdir(leaf, 0o700, dir_fd=parent_fd)
            os.fsync(parent_fd)
            directory = DirectoryPin.capture(source["directory"])
            with opened(source["directory"], directory=True) as fd:
                _current(value, parent, parent_fd, directory, fd)
                check(
                    os.stat(leaf, dir_fd=parent_fd, follow_symlinks=False).st_ino == directory.inode
                )
                box = outbox(source["directory"], registered, key, create=True)
                check(box.status()["retained"] == box.status()["acknowledged"] == 0)
                box.close()
                box = None
                os.fsync(fd)
                _current(value, parent, parent_fd, directory, fd)
                _fresh(remote, registered)
                check(read_registration(source["registration_file"]) == registered)
                check(key_at(source["key_file"]) == key)
                check(read_token(source["transport"]["token_file"]) == remote.token)
                _current(value, parent, parent_fd, directory, fd)
                declaration = source | {"directory_pin": asdict(directory)}
                # Verify with the unchanged EXISTING-mode loader before publish.
                opened_source = loader(declaration)
                try:
                    opened_source.current()
                    check(opened_source.box.status()["retained"] == 0)
                finally:
                    opened_source.close()
                _current(value, parent, parent_fd, directory, fd)
                raw = canonical(declaration)
                out = os.open(
                    NAME, os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW, 0o600, dir_fd=fd
                )
                try:
                    with os.fdopen(out, "wb", closefd=False) as stream:
                        stream.write(raw)
                        stream.flush()
                        os.fsync(out)
                finally:
                    os.close(out)
                os.fsync(fd)
                _current(value, parent, parent_fd, directory, fd)
                return {
                    "source_declaration_sha256": digest(declaration),
                    "directory_pin": asdict(directory),
                    "source_id": r["source_id"],
                    "epoch": r["epoch"],
                    **({"session_id": source["session_id"]} if kind == "allocation" else {}),
                    "retained": 0,
                    "acknowledged": 0,
                    (
                        "pending_first_allocation" if kind == "allocation" else "pending_first_fact"
                    ): True,
                    "accounting_eligible": False,
                    "release_verified": False,
                    "execution_enabled": False,
                    **({"settlement_authorized": False} if kind == "release" else {}),
                }
    except Exception:
        raise AllocationSourceInstallError() from None
    finally:
        if box is not None:
            box.close()


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--initialize", required=True, metavar="PRIVATE_CONFIG")
    args = parser.parse_args(argv)
    try:
        with opened(args.initialize, directory=False) as fd:
            value = decode_json(file_bytes(fd, 32768), "source initialize")
        result = initialize(value)
    except Exception:
        print("RuntimeAllocationSourceInitializeRejected", file=sys.stderr)
        return 1
    print(json.dumps(result, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
