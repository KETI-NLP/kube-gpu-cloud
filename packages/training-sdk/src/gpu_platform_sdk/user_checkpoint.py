"""Opaque node-rank checkpoints. No deserialization; anchored, no-follow file access."""

import hashlib
import json
import os
import re
import stat
from uuid import UUID, uuid4

from gpu_platform_sdk.user_reporting import identity

PROFILE = "user-checkpoint-v1"
MARKER = "GPU_PLATFORM_USER_CHECKPOINT_V1 "
MAX_BYTES = 64 * 1024 * 1024
PROGRESS_KEYS = ("phase_revision", "phase", "unit", "completed", "total")


def canonical(body):
    return json.dumps(body, sort_keys=True, separators=(",", ":"), allow_nan=False).encode()


def digest(body):
    return hashlib.sha256(canonical(body)).hexdigest()


def validate_manifest(body):
    if not isinstance(body, dict) or set(body) != {
        "contract",
        "attempt_id",
        "rank",
        "pod_uid",
        "storage_id",
        "producer_id",
        "compatibility",
        "report_seq",
        "progress",
        "artifact",
    }:
        raise ValueError("invalid checkpoint fields")
    for field in ("attempt_id", "pod_uid", "storage_id", "producer_id"):
        if not isinstance(body[field], str) or str(UUID(body[field])) != body[field]:
            raise ValueError("canonical checkpoint UUID required")
    who = identity(body["attempt_id"], body["pod_uid"], body["rank"])
    if (
        body["contract"] != PROFILE
        or who["producer_id"] != body["producer_id"]
        or not isinstance(body["compatibility"], str)
        or not re.fullmatch(r"[a-zA-Z0-9_.-]{1,64}", body["compatibility"])
        or type(body["report_seq"]) is not int
        or not 1 <= body["report_seq"] <= 64
    ):
        raise ValueError("invalid checkpoint scope")
    p, a = body["progress"], body["artifact"]
    if (
        not isinstance(p, dict)
        or set(p) != set(PROGRESS_KEYS)
        or type(p["phase_revision"]) is not int
        or not 1 <= p["phase_revision"] <= 64
        or not isinstance(p["phase"], str)
        or not re.fullmatch(r"[a-zA-Z0-9_.-]{1,64}", p["phase"])
        or p["unit"] not in ("step", "epoch", "sample", "token")
        or type(p["completed"]) is not int
        or not 0 <= p["completed"] <= 10**15
        or (
            p["total"] is not None
            and (type(p["total"]) is not int or not p["completed"] <= p["total"] <= 10**15)
        )
    ):
        raise ValueError("invalid checkpoint progress")
    if (
        not isinstance(a, dict)
        or set(a) != {"file", "size", "sha256"}
        or a["file"] != "state.bin"
        or type(a["size"]) is not int
        or not 0 < a["size"] <= MAX_BYTES
        or not isinstance(a["sha256"], str)
        or not re.fullmatch(r"[a-f0-9]{64}", a["sha256"])
    ):
        raise ValueError("invalid checkpoint artifact")
    return body


def validate_pair(manifests):
    if not isinstance(manifests, list) or len(manifests) != 2:
        raise ValueError("two node-rank manifests required")
    for rank, m in enumerate(manifests):
        validate_manifest(m)
        if m["rank"] != rank:
            raise ValueError("ordered node ranks required")
    if (
        any(
            manifests[0][k] != manifests[1][k]
            for k in ("attempt_id", "storage_id", "compatibility", "progress")
        )
        or manifests[0]["pod_uid"] == manifests[1]["pod_uid"]
    ):
        raise ValueError("incompatible checkpoint ranks")
    return manifests


def receipt(text):
    if len(text.encode()) >= 262144:
        raise ValueError("checkpoint logs truncated")
    lines = [line[len(MARKER) :] for line in text.splitlines() if line.startswith(MARKER)]
    if not 1 <= len(lines) <= 64 or any(len(line) > 8192 for line in lines):
        raise ValueError("bounded checkpoint receipts required")
    manifests = [validate_manifest(json.loads(line)) for line in lines]
    if any(m != manifests[0] for m in manifests[1:]):
        raise ValueError("conflicting checkpoint receipts")
    return manifests[0]


class Store:
    def __init__(self, root, attempt, rank, *, create=False):
        UUID(attempt)
        if str(UUID(attempt)) != attempt or type(rank) is not int or rank not in (0, 1):
            raise ValueError("canonical attempt and node rank required")
        root = os.fspath(root)
        if not root.startswith("/") or any(p in (".", "..") for p in root.split("/")):
            raise ValueError("absolute checkpoint mount required")
        self.fds = []
        self.names = []
        self.attempt, self.rank = attempt, rank
        try:
            fd = os.open("/", os.O_RDONLY | os.O_DIRECTORY)
            self.fds.append(fd)
            for name in [p for p in root.split("/") if p] + [attempt, f"rank-{rank}"]:
                if create and name in (attempt, f"rank-{rank}"):
                    try:
                        os.mkdir(name, 0o700, dir_fd=fd)
                        os.fsync(fd)
                    except FileExistsError:
                        pass
                fd = os.open(name, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW, dir_fd=fd)
                self.fds.append(fd)
                self.names.append(name)
            self.fd = fd
        except BaseException:
            self.close()
            raise

    def __enter__(self):
        return self

    def __exit__(self, *args):
        self.close()

    def close(self):
        for fd in reversed(self.fds):
            os.close(fd)
        self.fds = []

    def anchored(self):
        for parent, child, name in zip(self.fds, self.fds[1:], self.names, strict=False):
            current, opened = os.stat(name, dir_fd=parent, follow_symlinks=False), os.fstat(child)
            if (current.st_dev, current.st_ino) != (
                opened.st_dev,
                opened.st_ino,
            ) or not stat.S_ISDIR(current.st_mode):
                raise ValueError("checkpoint directory replaced")

    def read(self, name, limit):
        if name not in ("state.bin", "manifest.json"):
            raise ValueError("fixed artifact name required")
        self.anchored()
        fd = os.open(name, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK, dir_fd=self.fd)
        try:
            before = os.fstat(fd)
            if (
                not stat.S_ISREG(before.st_mode)
                or before.st_nlink != 1
                or not 0 < before.st_size <= limit
            ):
                raise ValueError("invalid checkpoint file")
            with os.fdopen(fd, "rb", closefd=False) as stream:
                data = stream.read(limit + 1)
            after = os.fstat(fd)
            if len(data) != before.st_size or any(
                getattr(before, k) != getattr(after, k)
                for k in ("st_size", "st_mtime_ns", "st_ctime_ns", "st_nlink")
            ):
                raise ValueError("checkpoint changed while reading")
            current = os.stat(name, dir_fd=self.fd, follow_symlinks=False)
            if (current.st_dev, current.st_ino) != (after.st_dev, after.st_ino):
                raise ValueError("checkpoint path replaced")
            self.anchored()
            return data
        finally:
            os.close(fd)

    def publish(self, name, data):
        if (
            name not in ("state.bin", "manifest.json")
            or not isinstance(data, bytes)
            or not 0 < len(data) <= (MAX_BYTES if name == "state.bin" else 8192)
        ):
            raise ValueError("invalid bounded artifact")
        self.anchored()
        temporary = "staging-" + uuid4().hex
        fd = os.open(
            temporary, os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW, 0o600, dir_fd=self.fd
        )
        try:
            with os.fdopen(fd, "wb") as stream:
                stream.write(data)
                stream.flush()
                os.fsync(stream.fileno())
            try:
                os.link(
                    temporary, name, src_dir_fd=self.fd, dst_dir_fd=self.fd, follow_symlinks=False
                )
            except FileExistsError:
                if self.read(name, MAX_BYTES if name == "state.bin" else 8192) != data:
                    raise ValueError("immutable artifact conflict") from None
            os.unlink(temporary, dir_fd=self.fd)
            os.fsync(self.fd)
            self.anchored()
        finally:
            try:
                os.unlink(temporary, dir_fd=self.fd)
            except FileNotFoundError:
                pass

    def verify(self, manifest):
        validate_manifest(manifest)
        if (
            manifest["attempt_id"] != self.attempt
            or manifest["rank"] != self.rank
            or self.read("manifest.json", 8192) != canonical(manifest)
        ):
            raise ValueError("checkpoint manifest replaced")
        data = self.read("state.bin", MAX_BYTES)
        a = manifest["artifact"]
        if len(data) != a["size"] or hashlib.sha256(data).hexdigest() != a["sha256"]:
            raise ValueError("checkpoint bytes changed")
        return data


def save(data, compatibility, report, *, stream=None):
    import sys

    if (
        os.environ.get("LOCAL_RANK", "0") != "0"
        or os.environ.get("GPU_PLATFORM_CHECKPOINT_PROFILE") != PROFILE
    ):
        raise ValueError("authorized node leader checkpoint required")
    attempt, rank, pod = (
        os.environ["GPU_PLATFORM_ATTEMPT_ID"],
        int(os.environ["GPU_PLATFORM_NODE_RANK"]),
        os.environ["GPU_PLATFORM_POD_UID"],
    )
    who = identity(attempt, pod, rank)
    if any(report.get(k) != v for k, v in who.items() if k != "producer_id"):
        raise ValueError("report source mismatch")
    manifest = validate_manifest(
        {
            "contract": PROFILE,
            "attempt_id": attempt,
            "rank": rank,
            "pod_uid": pod,
            "storage_id": os.environ["GPU_PLATFORM_CHECKPOINT_STORAGE_ID"],
            "producer_id": who["producer_id"],
            "compatibility": compatibility,
            "report_seq": report["seq"],
            "progress": {k: report[k] for k in PROGRESS_KEYS},
            "artifact": {
                "file": "state.bin",
                "size": len(data),
                "sha256": hashlib.sha256(data).hexdigest(),
            },
        }
    )
    with Store(os.environ["GPU_PLATFORM_CHECKPOINT_ROOT"], attempt, rank, create=True) as store:
        store.publish("state.bin", data)
        store.publish("manifest.json", canonical(manifest))
        store.verify(manifest)
    output = stream or sys.stdout
    output.write("\n" + MARKER + canonical(manifest).decode() + "\n")
    output.flush()
    return manifest


def restore(compatibility):
    if (
        os.environ.get("GPU_PLATFORM_CHECKPOINT_PROFILE") != PROFILE
        or os.environ.get("LOCAL_RANK", "0") != "0"
    ):
        raise ValueError("authorized node leader checkpoint required")
    manifest = validate_manifest(json.loads(os.environ["GPU_PLATFORM_RESTORE_MANIFEST"]))
    if (
        manifest["rank"] != int(os.environ["GPU_PLATFORM_NODE_RANK"])
        or manifest["storage_id"] != os.environ["GPU_PLATFORM_CHECKPOINT_STORAGE_ID"]
        or manifest["compatibility"] != compatibility
        or digest(manifest) != os.environ["GPU_PLATFORM_RESTORE_SHA256"]
    ):
        raise ValueError("restore compatibility/binding mismatch")
    with Store(
        os.environ["GPU_PLATFORM_CHECKPOINT_ROOT"], manifest["attempt_id"], manifest["rank"]
    ) as store:
        return store.verify(manifest)
