"""Immutable template-v3 checkpoint format. Standard library only; no pickle loading."""

import hashlib
import json
import os
import re
import uuid
from pathlib import Path

FORMAT = "ddp-linear-momentum-v1"
MAX_SHARD = 1048576
MARKER = "GPU_PLATFORM_CHECKPOINT_V1 "


def canonical(value):
    return json.dumps(value, sort_keys=True, separators=(",", ":")).encode()


def digest(value):
    return hashlib.sha256(canonical(value)).hexdigest()


def validate_manifest(value):
    if not isinstance(value, dict) or set(value) != {
        "format",
        "source_attempt",
        "binding_digest",
        "step",
        "world_size",
        "shards",
    }:
        raise ValueError("invalid checkpoint manifest fields")
    uuid.UUID(value["source_attempt"])
    if (
        value["format"] != FORMAT
        or type(value["step"]) is not int
        or value["step"] != 2
        or type(value["world_size"]) is not int
        or value["world_size"] != 2
        or not re.fullmatch("[a-f0-9]{64}", value["binding_digest"])
    ):
        raise ValueError("checkpoint format/scope mismatch")
    shards = value["shards"]
    if not isinstance(shards, list) or len(shards) != 2:
        raise ValueError("both checkpoint shards required")
    for rank, shard in enumerate(shards):
        if not isinstance(shard, dict) or set(shard) != {
            "rank",
            "pod_uid",
            "file",
            "size",
            "sha256",
        }:
            raise ValueError("invalid shard fields")
        uuid.UUID(shard["pod_uid"])
        if (
            type(shard["rank"]) is not int
            or shard["rank"] != rank
            or shard["file"] != f"rank-{rank}.bin"
            or type(shard["size"]) is not int
            or not 0 < shard["size"] <= MAX_SHARD
            or not re.fullmatch("[a-f0-9]{64}", shard["sha256"])
        ):
            raise ValueError("invalid shard scope/size/hash")
    if shards[0]["pod_uid"] == shards[1]["pod_uid"]:
        raise ValueError("distinct rank Pods required")
    return value


class CheckpointStore:
    def __init__(self, root, source_attempt, *, create=True):
        uuid.UUID(source_attempt)
        root = Path(root)
        if not root.is_dir() or root.is_symlink():
            raise ValueError("mounted checkpoint root required")
        self.path = root / source_attempt
        if create:
            self.path.mkdir(mode=0o700, exist_ok=True)
            fd = os.open(root, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW)
            try:
                os.fsync(fd)
            finally:
                os.close(fd)
        if self.path.is_symlink() or not self.path.is_dir():
            raise ValueError("checkpoint directory replaced")

    def read(self, name, limit=MAX_SHARD):
        if name not in {"rank-0.bin", "rank-1.bin", "manifest.json"}:
            raise ValueError("invalid checkpoint filename")
        fd = os.open(self.path / name, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK)
        try:
            import stat

            if not stat.S_ISREG(os.fstat(fd).st_mode) or os.fstat(fd).st_size > limit:
                raise ValueError("invalid checkpoint file/size")
            with os.fdopen(fd, "rb", closefd=False) as f:
                data = f.read(limit + 1)
            if len(data) > limit:
                raise ValueError("checkpoint too large")
            return data
        finally:
            os.close(fd)

    def publish(self, name, data):
        if (
            name not in {"rank-0.bin", "rank-1.bin", "manifest.json"}
            or not 0 < len(data) <= MAX_SHARD
        ):
            raise ValueError("invalid checkpoint object")
        temporary = self.path / ("staging-" + uuid.uuid4().hex)
        try:
            fd = os.open(temporary, os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW, 0o600)
            with os.fdopen(fd, "wb") as f:
                f.write(data)
                f.flush()
                os.fsync(f.fileno())
            try:
                os.link(temporary, self.path / name)
            except FileExistsError:
                if self.read(name) != data:
                    raise ValueError("immutable checkpoint object conflict") from None
            fd = os.open(self.path, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW)
            try:
                os.fsync(fd)
            finally:
                os.close(fd)
        finally:
            temporary.unlink(missing_ok=True)

    def shard(self, rank, pod_uid, data):
        if type(rank) is not int or rank not in (0, 1):
            raise ValueError("invalid rank")
        uuid.UUID(pod_uid)
        name = f"rank-{rank}.bin"
        self.publish(name, data)
        return {
            "rank": rank,
            "pod_uid": pod_uid,
            "file": name,
            "size": len(data),
            "sha256": hashlib.sha256(data).hexdigest(),
        }

    def commit(self, manifest, rank):
        validate_manifest(manifest)
        self.verify_shard(manifest, rank)
        self.publish("manifest.json", canonical(manifest))
        return digest(manifest)

    def verify_shard(self, manifest, rank):
        validate_manifest(manifest)
        if rank not in (0, 1) or self.path.name != manifest["source_attempt"]:
            raise ValueError("checkpoint source/rank mismatch")
        shard = manifest["shards"][rank]
        data = self.read(shard["file"])
        if len(data) != shard["size"] or hashlib.sha256(data).hexdigest() != shard["sha256"]:
            raise ValueError("checkpoint shard missing or changed")
        return data

    def restore(self, expected, rank):
        manifest = validate_manifest(json.loads(self.read("manifest.json", 16384)))
        if manifest != expected:
            raise ValueError("checkpoint manifest replaced")
        return self.verify_shard(manifest, rank)
