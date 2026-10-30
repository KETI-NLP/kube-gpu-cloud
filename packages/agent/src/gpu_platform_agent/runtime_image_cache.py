"""Offline first-cache preparation using the SAME installed shim and stores.

Before original daemon startup/reservation, not a CRI member endpoint. Native
views, image metadata and GC leases are cache artifacts, NEVER workload/native
owner, allocation/fence, credit, release or accounting authority. No pulls/SQL.
"""

import base64
import fcntl
import hashlib
import json
import os
import secrets
import subprocess
from contextlib import ExitStack
from dataclasses import replace

from gpu_platform_agent.runtime_image import (
    MAX_ENTRIES,
    MAX_EXPANDED,
    ImageRootfs,
    _archive_tree,
    identity,
)
from gpu_platform_agent.runtime_image_prepare import (
    _prepare_image,
    cache_storage_policy,
    cache_storage_preflight,
    validate_metadata_access,
)
from gpu_platform_agent.scoped_runc import opened, sealed_binary
from gpu_platform_agent.strict_json import decode_json

PROFILE = "gpu-platform-offline-final-image-cache/v1"
PIN_FIELDS = {"device", "inode", "owner", "group", "mode"}
INPUT_FIELDS = {"archive", "reference", "architecture"}


class ImageCacheError(ValueError):
    def __init__(self):
        super().__init__("RuntimeOfflineImageCacheRejected")


def check(value):
    if not value:
        raise ImageCacheError()


def pin(fd):
    s = os.fstat(fd)
    return dict(device=s.st_dev, inode=s.st_ino, owner=s.st_uid, group=s.st_gid, mode=s.st_mode)


def root_pin(image):
    return dict(
        device=image.device, inode=image.inode, owner=image.uid, group=image.gid, mode=image.mode
    )


def current_root(root, expected, fd):
    check(type(expected) is dict and set(expected) == PIN_FIELDS)
    check(all(type(v) is int and v >= 0 for v in expected.values()))
    check(expected["owner"] == os.getuid() and expected["mode"] == 0o40700)
    check(pin(fd) == expected)
    with opened(root, directory=True) as named:
        check(pin(named) == expected)


def archive_current(path, expected):
    with opened(path, directory=False) as fd:
        check(identity(os.fstat(fd)) == expected)


def blobs(documents):
    return [
        dict(
            media_type=d["media_type"],
            digest=d["digest"],
            data=base64.b64encode(d["data"]).decode("ascii"),
        )
        for _, d in sorted(documents.items())
    ]


def request(source, image, documents, parent_fd, name):
    return dict(
        reference=source["reference"],
        architecture=source["architecture"],
        parent_fd=parent_fd,
        name=name,
        root_pin=root_pin(image),
        tree_sha256=image.tree_sha256,
        manifest_digest="sha256:" + image.manifest_sha256,
        config_digest="sha256:" + image.config_sha256,
        blobs=blobs(documents),
    )


def _exchange(
    root,
    expected,
    root_fd,
    sources,
    images,
    archives,
    requests,
    *,
    helper,
    helper_sha256,
    pass_fds,
    check_only,
):
    plan = dict(profile=PROFILE, root=root, root_fd=root_fd, root_pin=expected, images=requests)
    raw = json.dumps(plan, sort_keys=True, separators=(",", ":"), allow_nan=False).encode() + b"\n"
    check(len(raw) <= 64 * 1024 * 1024)
    plan_sha = hashlib.sha256(raw).hexdigest()
    current_root(root, expected, root_fd)
    moved = []
    with sealed_binary(helper, helper_sha256) as binary:
        mode = "--gpu-platform-image-cache-check" if check_only else "--gpu-platform-image-cache"
        with subprocess.Popen(
            ["/proc/self/fd/" + str(binary), mode],
            pass_fds=(binary, root_fd, *pass_fds),
            stdin=subprocess.PIPE,
            stdout=subprocess.PIPE,
            stderr=subprocess.DEVNULL,
            env={"PATH": "/usr/bin:/bin", "LANG": "C"},
        ) as child:
            check(child.stdin is not None and child.stdout is not None)
            assert child.stdin is not None and child.stdout is not None
            child.stdin.write(raw)
            child.stdin.flush()
            first = decode_json(child.stdout.readline(65537), PROFILE)
            check(
                type(first) is dict
                and set(first)
                == {
                    "profile",
                    "phase",
                    "plan_sha256",
                    "images",
                    "layer_content_bytes",
                    "native_authority",
                }
            )
            check(
                first["profile"] == PROFILE
                and first["phase"] == "prepared"
                and first["plan_sha256"] == plan_sha
            )
            check(first["native_authority"] is False and first["layer_content_bytes"] == 0)
            check(type(first["images"]) is list and len(first["images"]) == len(images))
            current_root(root, expected, root_fd)
            for source, image, archive_pin, row, req in zip(
                sources, images, archives, first["images"], requests, strict=True
            ):
                check(type(row) is dict and set(row) == {"reference", "root", "pin", "chain_id"})
                check(row["reference"] == source["reference"])
                # Exact same original inode; path changes only after the fresh
                # offline snapshot exchange. Never rebase a native owner pin.
                check(
                    row["root"].startswith(root + "/io.containerd.snapshotter.v1.native/snapshots/")
                )
                check(row["root"].rsplit("/", 1)[1].isdigit())
                if image is not None:
                    check(row["pin"] == root_pin(image))
                    changed = replace(image, root=row["root"])
                else:
                    # Explicit completed-cache recovery: a new artifact proof
                    # from original OCI bytes + official committed image/view,
                    # NEVER discovery/adoption of a native/GPU owner.
                    with opened(row["root"], directory=True) as directory:
                        check(pin(directory) == row["pin"])
                        info = os.fstat(directory)
                        changed = ImageRootfs(
                            source["reference"],
                            source["architecture"],
                            req["manifest_digest"][7:],
                            req["config_digest"][7:],
                            req["tree_sha256"],
                            row["root"],
                            info.st_dev,
                            info.st_ino,
                            info.st_uid,
                            info.st_gid,
                            info.st_mode,
                        )
                changed.current()
                archive_current(source["archive"], archive_pin)
                moved.append(changed)
            current_root(root, expected, root_fd)
            ack = (
                json.dumps(dict(commit=True, plan_sha256=plan_sha), separators=(",", ":")).encode()
                + b"\n"
            )
            child.stdin.write(ack)
            child.stdin.flush()
            child.stdin.close()
            child.stdin = None
            final = decode_json(child.stdout.readline(65537), PROFILE)
            check(final == first | {"phase": "complete"})
            check(child.stdout.read(1) == b"" and child.wait() == 0)
    current_root(root, expected, root_fd)
    for source, image, archive_pin in zip(sources, moved, archives, strict=True):
        image.current()
        archive_current(source["archive"], archive_pin)
    return dict(
        profile=PROFILE,
        cache_root=root,
        cache_pin=expected,
        images=[
            dict(**s, archive_pin=list(a), rootfs=i.record())
            for s, i, a in zip(sources, moved, archives, strict=True)
        ],
        status="OfflineImageCacheVerifiedNotAdmitted",
        layer_content_bytes=0,
        daemon_started=False,
        native_owner_or_allocation_fence_release_accounting_authority=False,
        check_only=check_only,
    )


def prepare_cache(
    images,
    *,
    root,
    expected_root_pin,
    stage,
    helper,
    helper_sha256,
    max_regular_bytes,
    max_entries,
    storage_policy=None,
):
    """Fresh empty root only; keep partial roots/GC leases on any uncertainty."""
    try:
        check(type(images) is list and 0 < len(images) <= 16)
        check(all(type(s) is dict and set(s) == INPUT_FIELDS for s in images))
        check(type(max_regular_bytes) is int and 0 <= max_regular_bytes <= MAX_EXPANDED)
        check(type(max_entries) is int and 0 < max_entries <= MAX_ENTRIES)
        sources = json.loads(json.dumps(images))
        storage_policy = cache_storage_policy(storage_policy, len(sources))
        with ExitStack() as stack:
            root_fd = stack.enter_context(opened(root, directory=True))
            current_root(root, expected_root_pin, root_fd)
            fcntl.flock(root_fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
            check(os.listdir(root_fd) == [])
            parent = stack.enter_context(opened(stage, directory=True))
            parent_pin = pin(parent)
            check(parent_pin["owner"] == os.getuid() and parent_pin["mode"] == 0o40700)
            check(parent_pin["device"] == expected_root_pin["device"])
            # Reject a missing/wrong ELF before expensive image writes. The
            # original sealed binary is independently rechecked at execution.
            with sealed_binary(helper, helper_sha256):
                pass
            verified = []
            for source in sources:
                value = _archive_tree(
                    source["archive"], source["reference"], source["architecture"], preparation=True
                )
                validate_metadata_access(value[4]["tree"])
                verified.append(value)
                check(sum(len(v[4]["tree"]) for v in verified) <= max_entries)
            storage = cache_storage_preflight(
                [v[4] for v in verified], os.fstatvfs(parent), storage_policy
            )
            check(sum(row["base_regular_bytes"] for row in storage["images"]) <= max_regular_bytes)
            prepared: list[ImageRootfs] = []
            archives, requests = [], []
            remaining_bytes, remaining_entries = max_regular_bytes, max_entries
            for source, verified_image in zip(sources, verified, strict=True):
                current_root(root, expected_root_pin, root_fd)
                name = "image-" + secrets.token_hex(16)
                # Recheck the entire batch's still-required capacity, not only
                # this one rootfs. Already written bases are in current free.
                cache_storage_preflight(
                    [v[4] for v in verified],
                    os.fstatvfs(parent),
                    storage_policy,
                    prepared=len(prepared),
                )
                image, documents, counts = _prepare_image(
                    source["archive"],
                    reference=source["reference"],
                    architecture=source["architecture"],
                    parent=stage,
                    name=name,
                    max_regular_bytes=remaining_bytes,
                    max_entries=remaining_entries,
                    _verified=verified_image,
                )
                remaining_bytes -= counts["regular_copy_bytes"]
                remaining_entries -= counts["entries"]
                prepared.append(image)
                archives.append(counts["archive_pin"])
                requests.append(request(source, image, documents, parent, name))
            check(pin(parent) == parent_pin and os.listdir(root_fd) == [])
            cache_storage_preflight(
                [v[4] for v in verified],
                os.fstatvfs(parent),
                storage_policy,
                prepared=len(prepared),
            )
            result = _exchange(
                root,
                expected_root_pin,
                root_fd,
                sources,
                prepared,
                archives,
                requests,
                helper=helper,
                helper_sha256=helper_sha256,
                pass_fds=(parent,),
                check_only=False,
            )
            return result | {"storage_preflight": storage}
    except Exception:
        raise ImageCacheError() from None


def verify_cache(record, *, helper, helper_sha256):
    """Explicit completed-cache recheck after restart; not daemon/native adoption.

    Official temporary native views are metadata writes, not a GET-only query.
    Only their exact own keys are removed after the same full rootfs check.
    No implicit migration, cache repair, partial resume or workload cleanup.
    """
    try:
        check(type(record) is dict and record["profile"] == PROFILE)
        entries = record["images"]
        check(type(entries) is list and 0 < len(entries) <= 16)
        sources = []
        prepared = []
        archives = []
        requests = []
        root, expected = record["cache_root"], record["cache_pin"]
        with opened(root, directory=True) as root_fd:
            current_root(root, expected, root_fd)
            fcntl.flock(root_fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
            for entry in entries:
                check(
                    type(entry) is dict and set(entry) == INPUT_FIELDS | {"rootfs", "archive_pin"}
                )
                source = {k: entry[k] for k in INPUT_FIELDS}
                image = ImageRootfs.from_record(entry["rootfs"])
                # An explicit restart/backup recheck may use a restored OCI
                # file. Re-derive ALL content hashes, never adopt its old FD
                # pin as a live native owner. Keep the old record untouched;
                # this new verification pins the current file through ACK.
                manifest, config, tree, _, layout = _archive_tree(
                    source["archive"], source["reference"], source["architecture"], preparation=True
                )
                check(
                    (
                        image.reference,
                        image.architecture,
                        image.manifest_sha256,
                        image.config_sha256,
                        image.tree_sha256,
                    )
                    == (source["reference"], source["architecture"], manifest, config, tree)
                )
                image.current()
                sources.append(source)
                prepared.append(image)
                archives.append(layout["archive_pin"])
                requests.append(request(source, image, layout["documents"], -1, "cached"))
            return _exchange(
                root,
                expected,
                root_fd,
                sources,
                prepared,
                archives,
                requests,
                helper=helper,
                helper_sha256=helper_sha256,
                pass_fds=(),
                check_only=True,
            )
    except Exception:
        raise ImageCacheError() from None


def recover_cache(images, *, root, expected_root_pin, helper, helper_sha256):
    """Lost completion reply: original OCI + official committed cache + full FS.

    No old live owner/FD inference, partial takeover, root replacement, data
    deletion, daemon start, admission or accounting. Missing required image or
    uncommitted preparation fails closed and remains preserved.
    """
    try:
        check(type(images) is list and 0 < len(images) <= 16)
        check(all(type(s) is dict and set(s) == INPUT_FIELDS for s in images))
        sources = json.loads(json.dumps(images))
        archives = []
        requests = []
        with opened(root, directory=True) as root_fd:
            current_root(root, expected_root_pin, root_fd)
            fcntl.flock(root_fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
            for source in sources:
                manifest, config, tree, _, layout = _archive_tree(
                    source["archive"], source["reference"], source["architecture"], preparation=True
                )
                archives.append(layout["archive_pin"])
                requests.append(
                    dict(
                        reference=source["reference"],
                        architecture=source["architecture"],
                        parent_fd=-1,
                        name="cached",
                        root_pin={k: 0 for k in PIN_FIELDS},
                        tree_sha256=tree,
                        manifest_digest="sha256:" + manifest,
                        config_digest="sha256:" + config,
                        blobs=blobs(layout["documents"]),
                    )
                )
            result = _exchange(
                root,
                expected_root_pin,
                root_fd,
                sources,
                [None] * len(sources),
                archives,
                requests,
                helper=helper,
                helper_sha256=helper_sha256,
                pass_fds=(),
                check_only=True,
            )
            return result | {"completed_cache_recovered": True}
    except Exception:
        raise ImageCacheError() from None
