"""Bounded original installer archive reads, never runtime/accounting authority.

Keep the original read-only FD and stdin session alive until the receiver has
verified/persisted each response. This avoids relying on exec exit0 as a bulk
transfer receipt or on a helper's possibly 32-bit tail implementation.
No extraction, arbitrary commands, credentials, file writes, GPU or journal.
"""

import base64
import hashlib
import json
import os
import re
import stat
import sys
from contextlib import contextmanager
from pathlib import Path

from gpu_platform_agent.scoped_runc import file_bytes, opened, path_parts
from gpu_platform_agent.strict_json import decode_json
from gpu_platform_evidence import canonical, digest
from gpu_platform_evidence.node_observation import sha, shape, uuid

PROFILE = "gpu-platform-original-installer-archive-slices/v1"
MAX_SLICE = 65536
PIN_FIELDS = "device inode owner group mode size links mtime_ns ctime_ns"


def check(value):
    if not value:
        raise ValueError("OriginalInstallerArchiveReadRejected")


def pin(info):
    return dict(
        zip(
            PIN_FIELDS.split(),
            (
                info.st_dev,
                info.st_ino,
                info.st_uid,
                info.st_gid,
                info.st_mode,
                info.st_size,
                info.st_nlink,
                info.st_mtime_ns,
                info.st_ctime_ns,
            ),
            strict=True,
        )
    )


def declaration(value):
    value = json.loads(canonical(value))
    shape(value, "profile prefix manifest_sha256 boot_id path pin")
    check(value["profile"] == PROFILE)
    path_parts(value["prefix"])
    root = Path(value["prefix"])
    check(root.parent == Path("/var/lib/gpu-platform") and root.name.startswith("runtime-pilot-"))
    check(len(root.name) <= 128)
    path_parts(value["path"])
    path = Path(value["path"])
    check(path.parent == root / "images")
    check(re.fullmatch(r"approved-user-(?:amd64|arm64)-[a-f0-9]{12}\.tar", path.name))
    sha(value["manifest_sha256"])
    uuid(value["boot_id"])
    fields = value["pin"]
    shape(fields, PIN_FIELDS)
    check(all(type(n) is int and 0 <= n < 2**64 for n in fields.values()))
    check(fields["inode"] > 0 and fields["owner"] == fields["group"] == 0)
    check(fields["mode"] == stat.S_IFREG | 0o600 and fields["links"] == 1)
    check(0 < fields["size"] <= 64 * 1024**3)
    return value


def request(value, size):
    shape(
        value,
        "operation"
        + (
            " offset count"
            if value.get("operation") == "read"
            else " count"
            if value.get("operation") == "hash-prefix"
            else ""
        ),
    )
    check(value["operation"] in {"read", "hash-prefix", "close"})
    if value["operation"] == "close":
        return value
    count = value["count"]
    check(type(count) is int and 0 <= count <= size)
    if value["operation"] == "read":
        offset = value["offset"]
        check(type(offset) is int and 0 <= offset < size)
        check(0 < count <= MAX_SLICE and offset + count <= size)
    return value


def read_range(fd, offset, count):
    """64-bit pread; only bounded bytes, no seek position or file writes."""
    check(type(offset) is type(count) is int and 0 <= offset <= 64 * 1024**3)
    check(0 < count <= MAX_SLICE and offset + count <= 64 * 1024**3)
    result = b""
    while len(result) < count:
        part = os.pread(fd, count - len(result), offset + len(result))
        check(part)
        result += part
    return result


def prefix_hash(fd, count):
    check(type(count) is int and 0 <= count <= 64 * 1024**3)
    head = hashlib.sha256()
    for offset in range(0, count, MAX_SLICE):
        head.update(read_range(fd, offset, min(MAX_SLICE, count - offset)))
    return head.hexdigest()


def decode_slice(value, declaration_sha256, offset, count):
    check(type(offset) is type(count) is int and 0 <= offset < 64 * 1024**3)
    check(0 < count <= MAX_SLICE and offset + count <= 64 * 1024**3)
    shape(value, "profile declaration_sha256 operation offset count data_base64 sha256 authority")
    check(value["profile"] == PROFILE and value["declaration_sha256"] == declaration_sha256)
    sha(declaration_sha256)
    check(value["operation"] == "read" and value["authority"] is False)
    check(type(value["offset"]) is type(value["count"]) is int)
    check(value["offset"] == offset and value["count"] == count and 0 < count <= MAX_SLICE)
    raw = base64.b64decode(value["data_base64"], validate=True)
    check(base64.b64encode(raw).decode() == value["data_base64"] and len(raw) == count)
    check(hashlib.sha256(raw).hexdigest() == value["sha256"])
    return raw


@contextmanager
def original(value):
    value = declaration(value)
    check(os.getuid() == os.getgid() == 0)
    boot = Path("/proc/sys/kernel/random/boot_id")
    manifest_path = value["prefix"] + "/manifest.json"
    with opened(manifest_path, directory=False) as manifest:
        info = os.fstat(manifest)
        check(info.st_uid == info.st_gid == 0 and info.st_nlink == 1 and not info.st_mode & 0o022)
        check(
            hashlib.sha256(file_bytes(manifest, 2 * 1024**2)).hexdigest()
            == value["manifest_sha256"]
        )
        manifest_pin = pin(info)
        with opened(value["path"], directory=False) as fd:

            def current():
                check(boot.read_text().strip() == value["boot_id"])
                check(pin(os.fstat(manifest)) == manifest_pin)
                with opened(manifest_path, directory=False) as named_manifest:
                    check(pin(os.fstat(named_manifest)) == manifest_pin)
                check(pin(os.fstat(fd)) == value["pin"])
                with opened(value["path"], directory=False) as named:
                    check(pin(os.fstat(named)) == value["pin"])

            current()
            yield fd, current
            current()


def serve(value, incoming, outgoing):
    value = declaration(value)
    with original(value) as (fd, current):
        while True:
            raw = incoming.readline(16385)
            check(raw.endswith(b"\n") and len(raw) <= 16384)
            query = request(decode_json(raw, PROFILE), value["pin"]["size"])
            current()
            if query["operation"] == "close":
                return 0  # All prior data replies were acknowledged by subsequent input.
            result = dict(
                profile=PROFILE, declaration_sha256=digest(value), authority=False, **query
            )
            if query["operation"] == "read":
                data = read_range(fd, query["offset"], query["count"])
                result.update(
                    data_base64=base64.b64encode(data).decode(),
                    sha256=hashlib.sha256(data).hexdigest(),
                )
            else:
                result["sha256"] = prefix_hash(fd, query["count"])
            current()
            outgoing.write(canonical(result) + b"\n")
            outgoing.flush()


def main():
    try:
        raw = sys.stdin.buffer.readline(16385)
        check(raw.endswith(b"\n") and len(raw) <= 16384)
        return serve(decode_json(raw, PROFILE), sys.stdin.buffer, sys.stdout.buffer)
    except Exception:
        print('{"error":"OriginalInstallerArchiveReadRejected"}', flush=True)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
