"""Durable allocation credentials, not native authority or history repair.

Prepare once, then register/replay using the existing admin CAS/idempotency API.
Declared node/device/build binding is metadata, NOT proof of an allocation.
Operator credentials never enter the material directory. Partial roots survive.
The existing FIRST source installer separately creates the empty outbox.
Explicit v2 prepares a new epoch for the same source through existing CAS.
The release-only wrapper shares this sealed engine; v1 retains its FIRST
profile, paths, bytes and false flags.
"""

import argparse
import hashlib
import json
import os
import secrets
import sys
from dataclasses import asdict
from uuid import UUID, uuid4

from gpu_platform_evidence import canonical, digest, generate
from gpu_platform_evidence.allocation_authority import registration
from gpu_platform_evidence.node_observation import public_key, sha, shape, uuid
from gpu_platform_evidence.release_authority import registration as release_registration

from gpu_platform_agent.authority_relay import AuthorityRemote
from gpu_platform_agent.runtime_allocation_source_install import _fresh
from gpu_platform_agent.runtime_sandbox_service import BundleParentPin
from gpu_platform_agent.scoped_runc import DirectoryPin, file_bytes, opened, path_parts
from gpu_platform_agent.strict_json import decode_json

PROFILE = "gpu-platform-runtime-allocation-material/v1"
RELEASE_PROFILE = "gpu-platform-runtime-release-material/v1"
ROTATION_PROFILE = "gpu-platform-runtime-allocation-material/v2"
RELEASE_ROTATION_PROFILE = "gpu-platform-runtime-release-material/v2"
NAME = "material.json"
FILES = ("private.key", "source.token", "registration.json", "request.json")
MAX = 32768


class AllocationMaterialError(ValueError):
    def __init__(self):
        super().__init__("RuntimeAllocationMaterialRejected")


def check(value):
    if not value:
        raise AllocationMaterialError()


def _json(raw):
    value = decode_json(raw, "allocation material")
    check(canonical(value) == raw)
    return value


def _read(path, maximum=MAX):
    with opened(path, directory=False) as fd:
        return file_bytes(fd, maximum)


def _parent(value):
    path_parts(value["parent"])
    shape(value["parent_pin"], "device inode owner mode")
    pin = BundleParentPin(**value["parent_pin"])
    check(pin.owner == os.getuid() and pin.inode > 0)
    return pin


def _current(value, parent, parent_fd, directory, fd):
    parent.matches(parent_fd)
    directory.matches(fd)
    with opened(value["parent"], directory=True) as now:
        parent.matches(now)
    with opened(value["directory"], directory=True) as now:
        directory.matches(now)


def _write(fd, name, raw):
    leaf = os.open(
        name, os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW | os.O_CLOEXEC, 0o600, dir_fd=fd
    )
    try:
        while raw:
            written = os.write(leaf, raw)
            check(written > 0)
            raw = raw[written:]
        os.fsync(leaf)
    finally:
        os.close(leaf)
    os.fsync(fd)


def _profile(kind):
    check(kind in {"allocation", "release"})
    return PROFILE if kind == "allocation" else RELEASE_PROFILE


def _rotation_profile(kind):
    _profile(kind)
    return ROTATION_PROFILE if kind == "allocation" else RELEASE_ROTATION_PROFILE


def _revision(registered, profile, kind, previous=None):
    """Prior public bytes are a declaration, never a current CAS/launch grant."""
    _registration(registered, kind)
    r = registered["registration"]
    if profile == _profile(kind):
        check(previous is None and type(r["revision"]) is int and r["revision"] == 1)
        return 0
    check(profile == _rotation_profile(kind) and previous is not None)
    _registration(previous, kind)
    before = previous["registration"]
    check(type(r["revision"]) is int and r["revision"] >= 2)
    check(
        before["revision"] < r["revision"]
        and before["source_id"] == r["source_id"]
        and before["epoch"] != r["epoch"]
        and before["public_key"] != r["public_key"]
        and before["profile"] == r["profile"]
        and before["capabilities"] == r["capabilities"]
    )
    # Revocation may have advanced central revision beyond the public body.
    # The existing admin API remains authoritative for expected=current CAS.
    return r["revision"] - 1


def _registration(registered, kind):
    _profile(kind)
    (registration if kind == "allocation" else release_registration)(registered)


def _leaf(registered, kind="allocation"):
    r = registered["registration"]
    return kind + "-material-" + UUID(r["source_id"]).hex + "-" + UUID(r["epoch"]).hex


def prepare(value):
    return _prepare(value, "allocation")


def _prepare(value, kind):
    """Atomic fresh leaf only. Never regenerate/adopt existing or partial keys."""
    try:
        check(len(canonical(value)) <= MAX)
        value = json.loads(canonical(value))
        profile = value["profile"]
        rotating = profile == _rotation_profile(kind)
        shape(
            value,
            "profile parent parent_pin registration project_id reason"
            + (" previous_registration" if rotating else ""),
        )
        check(profile in {_profile(kind), _rotation_profile(kind)})
        parent = _parent(value)
        uuid(value["project_id"])
        check(type(value["reason"]) is str and 1 <= len(value["reason"]) <= 500)
        supplied = value["registration"]
        with_dra = kind == "allocation" and "dra_public_key" in supplied
        fields = "registration"
        if with_dra:
            fields += " dra_public_key"
            if "serving_scope" in supplied:
                fields += " serving_scope"
        shape(supplied, fields)
        template = value["registration"]["registration"]
        check(type(template) is dict and "public_key" not in template)
        # Validate BEFORE creating a leaf or generating/persisting secrets.
        registered = {**supplied, "registration": template | {"public_key": "0" * 64}}
        previous = value.get("previous_registration")
        expected = _revision(registered, profile, kind, previous)
        value["directory"] = value["parent"] + "/" + _leaf(registered, kind)
        with opened(value["parent"], directory=True) as parent_fd:
            parent.matches(parent_fd)
            with opened(value["parent"], directory=True) as now:
                parent.matches(now)
            os.mkdir(_leaf(registered, kind), 0o700, dir_fd=parent_fd)
            os.fsync(parent_fd)
            directory = DirectoryPin.capture(value["directory"])
            with opened(value["directory"], directory=True) as fd:
                _current(value, parent, parent_fd, directory, fd)
                private, public = generate()
                token = secrets.token_hex(32).encode("ascii")
                registered["registration"]["public_key"] = public
                check(_revision(registered, profile, kind, previous) == expected)
                request = {
                    "revision": expected,
                    "idempotency_key": kind + "-material-" + str(uuid4()),
                    "values": {
                        "project_id": value["project_id"],
                        "reason": value["reason"],
                        "registration": registered,
                        "token_hash": hashlib.sha256(token).hexdigest(),
                    },
                }
                blobs = (bytes.fromhex(private), token, canonical(registered), canonical(request))
                for name, raw in zip(FILES, blobs, strict=True):
                    _current(value, parent, parent_fd, directory, fd)
                    _write(fd, name, raw)
                manifest = {
                    "profile": profile,
                    "parent": value["parent"],
                    "parent_pin": value["parent_pin"],
                    "directory": value["directory"],
                    "directory_pin": asdict(directory),
                    "files": {
                        n: hashlib.sha256(b).hexdigest() for n, b in zip(FILES, blobs, strict=True)
                    },
                }
                if rotating:
                    manifest["previous_registration"] = previous
                _current(value, parent, parent_fd, directory, fd)
                _write(fd, NAME, canonical(manifest))
                pinned = {k: v for k, v in manifest.items() if k != "files"}
                pinned["manifest_sha256"] = digest(manifest)
                _load(pinned, kind)
                _current(value, parent, parent_fd, directory, fd)
                return _result(pinned, registered, False, kind)
    except Exception:
        raise AllocationMaterialError() from None


def _load(value, kind="allocation", *, enrolled_volume_request_sha256=None):
    check(len(canonical(value)) <= MAX)
    profile = value["profile"]
    rotating = profile == _rotation_profile(kind)
    shape(
        value,
        "profile parent parent_pin directory directory_pin manifest_sha256"
        + (" previous_registration" if rotating else ""),
    )
    check(profile in {_profile(kind), _rotation_profile(kind)})
    parent = _parent(value)
    path_parts(value["directory"])
    check(value["directory"].rsplit("/", 1)[0] == value["parent"])
    shape(value["directory_pin"], "device inode owner mode")
    check(all(type(v) is int and v >= 0 for v in value["directory_pin"].values()))
    directory = DirectoryPin(**value["directory_pin"])
    if enrolled_volume_request_sha256 is not None:
        # A reattached persistent volume can have a different OS device number.
        # Keep both inode/owner/mode pins, and authenticate the entire enrollment
        # request (including the token hash) against its external receipt.
        sha(enrolled_volume_request_sha256)
        current_parent = BundleParentPin.capture(value["parent"])
        current_directory = DirectoryPin.capture(value["directory"])
        check(
            parent.device == directory.device and current_parent.device == current_directory.device
        )
        for old, current in ((parent, current_parent), (directory, current_directory)):
            check((old.inode, old.owner, old.mode) == (current.inode, current.owner, current.mode))
        parent, directory = current_parent, current_directory
    sha(value["manifest_sha256"])
    with opened(value["parent"], directory=True) as parent_fd:
        with opened(value["directory"], directory=True) as fd:
            _current(value, parent, parent_fd, directory, fd)
            check(set(os.listdir(fd)) == {*FILES, NAME})
            raw = _read(value["directory"] + "/" + NAME)
            check(hashlib.sha256(raw).hexdigest() == value["manifest_sha256"])
            manifest = _json(raw)
            shape(
                manifest,
                "profile parent parent_pin directory directory_pin files"
                + (" previous_registration" if rotating else ""),
            )
            check(
                {k: v for k, v in manifest.items() if k != "files"}
                == {k: v for k, v in value.items() if k != "manifest_sha256"}
            )
            shape(manifest["files"], " ".join(FILES))
            blobs = {}
            for name in FILES:
                blobs[name] = _read(value["directory"] + "/" + name)
                check(hashlib.sha256(blobs[name]).hexdigest() == manifest["files"][name])
            registered, request = _json(blobs["registration.json"]), _json(blobs["request.json"])
            if enrolled_volume_request_sha256 is not None:
                check(digest(request) == enrolled_volume_request_sha256)
            expected = _revision(registered, profile, kind, manifest.get("previous_registration"))
            check(len(blobs["private.key"]) == 32)
            check(
                public_key(blobs["private.key"].hex()) == registered["registration"]["public_key"]
            )
            token = blobs["source.token"].decode("ascii")
            sha(token)
            shape(request, "revision idempotency_key values")
            check(type(request["revision"]) is int and request["revision"] == expected)
            check(
                type(request["idempotency_key"]) is str
                and request["idempotency_key"].startswith(kind + "-material-")
            )
            uuid(request["idempotency_key"].removeprefix(kind + "-material-"))
            shape(request["values"], "project_id reason registration token_hash")
            uuid(request["values"]["project_id"])
            check(
                type(request["values"]["reason"]) is str
                and 1 <= len(request["values"]["reason"]) <= 500
            )
            check(request["values"]["registration"] == registered)
            check(
                request["values"]["token_hash"] == hashlib.sha256(blobs["source.token"]).hexdigest()
            )
            check(value["directory"] == value["parent"] + "/" + _leaf(registered, kind))
            _current(value, parent, parent_fd, directory, fd)
            return registered, request, token


def _result(value, registered, central, kind="allocation"):
    r = registered["registration"]
    return {
        "material": value,
        "source_id": r["source_id"],
        "epoch": r["epoch"],
        "registration_digest": digest(registered),
        "current_registration_verified": central,
        **(
            {"pending_first_allocation": True}
            if kind == "allocation"
            else {"pending_first_fact": True, "settlement_authorized": False}
        ),
        "accounting_eligible": False,
        "release_verified": False,
        "execution_enabled": False,
    }


def show(value):
    return _show(value, "allocation")


def _show(value, kind):
    try:
        value = json.loads(canonical(value))
        registered, _, _ = _load(value, kind)
        return _result(value, registered, False, kind)
    except Exception:
        raise AllocationMaterialError() from None


def register(value):
    return _register(value, "allocation")


def _register(value, kind):
    """Replay the SAME immutable request; existing central API rechecks admin/CAS.

    No local ACK/journal/accountant. A lost reply uses central immutable operation
    replay. Registration success without current scoped auth/catalog is rejected.
    """
    try:
        check(len(canonical(value)) <= MAX)
        value = json.loads(canonical(value))
        shape(value, "material transport")
        registered, request, token = _load(value["material"], kind)
        transport = value["transport"]
        shape(
            transport,
            "server token_file ca_file ca_sha256"
            + (" connect_address" if "connect_address" in transport else ""),
        )
        path_parts(transport["token_file"])
        # Never stage/copy admin credentials into durable source custody.
        check(not transport["token_file"].startswith(value["material"]["directory"] + "/"))
        operator_raw = _read(transport["token_file"], 16384)
        operator = operator_raw.decode("ascii").strip()
        check(operator != token)
        options = {k: v for k, v in transport.items() if k != "token_file"}
        remote = AuthorityRemote(kind, token=operator, **options)
        response = remote.register_source(
            request["values"], request["revision"], request["idempotency_key"]
        )
        r = registered["registration"]
        check(
            canonical(response)
            == canonical(
                {
                    "source_id": r["source_id"],
                    "epoch": r["epoch"],
                    "revision": r["revision"],
                    "registration_digest": digest(registered),
                    "revoked": False,
                    "accounting_eligible": False,
                    "release_verified": False,
                    **(
                        {
                            "capability": r["capabilities"][0],
                            "settlement_authorized": False,
                        }
                        if kind == "release"
                        else {}
                    ),
                }
            )
        )
        check(_read(transport["token_file"], 16384) == operator_raw)
        check(_load(value["material"], kind) == (registered, request, token))
        source = AuthorityRemote(kind, token=token, **options)
        _fresh(source, registered)
        check(_load(value["material"], kind) == (registered, request, token))
        return _result(value["material"], registered, True, kind)
    except Exception:
        raise AllocationMaterialError() from None


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    action = parser.add_mutually_exclusive_group(required=True)
    for name in ("prepare", "show", "register"):
        action.add_argument("--" + name, metavar="PRIVATE_CONFIG")
    args = parser.parse_args()
    try:
        name = next(n for n in ("prepare", "show", "register") if getattr(args, n))
        value = decode_json(_read(getattr(args, name)), "allocation material config")
        print(canonical(globals()[name](value)).decode("ascii"))
    except Exception:
        print("RuntimeAllocationMaterialRejected", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
