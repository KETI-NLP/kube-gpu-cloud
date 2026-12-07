"""Publish a checked pair of OCI archives on a dedicated volume."""

import hashlib
import json
import os
import stat
import tempfile
from pathlib import Path

CHUNK = 1024 * 1024
WRITE_WINDOW = 8 * CHUNK


def sync_directory(path):
    fd = os.open(path, os.O_RDONLY | os.O_DIRECTORY)
    try:
        os.fsync(fd)
    finally:
        os.close(fd)


def validate(path, row):
    with path.open("rb") as stream:
        st = os.fstat(stream.fileno())
        if not stat.S_ISREG(st.st_mode) or st.st_size != row["size"]:
            raise ValueError(f"Unexpected archive size: {path.name}")
        digest = hashlib.sha256()
        while block := stream.read(CHUNK):
            digest.update(block)
            os.posix_fadvise(
                stream.fileno(), stream.tell() - len(block), len(block), os.POSIX_FADV_DONTNEED
            )
        if digest.hexdigest() != row["sha256"]:
            raise ValueError(f"Archive digest mismatch: {path.name}")


def install(directory, sources, plan):
    if set(plan) != {"application", "sandbox"}:
        raise ValueError("Expected application and sandbox archives")
    final = directory / "verified"
    if final.exists():
        for role, row in plan.items():
            validate(final / (role + ".tar"), row)
        return
    with tempfile.TemporaryDirectory(dir=directory) as stage:
        prepared = Path(stage) / "verified"
        prepared.mkdir(mode=0o755)
        for role, row in plan.items():
            target = prepared / (role + ".tar")
            with (sources / (role + ".tar")).open("rb") as src, target.open("xb") as out:
                st = os.fstat(src.fileno())
                if not stat.S_ISREG(st.st_mode) or st.st_size != row["size"]:
                    raise ValueError(f"Unexpected source size: {role}")
                remaining = st.st_size
                synced = 0
                while remaining:
                    block = src.read(min(remaining, CHUNK))
                    if not block:
                        raise ValueError(f"Source truncated: {role}")
                    out.write(block)
                    remaining -= len(block)
                    written = st.st_size - remaining
                    if written - synced >= WRITE_WINDOW or not remaining:
                        out.flush()
                        os.fdatasync(out.fileno())
                        for fd in (src.fileno(), out.fileno()):
                            os.posix_fadvise(fd, synced, written - synced, os.POSIX_FADV_DONTNEED)
                        synced = written
                if src.read(1):
                    raise ValueError(f"Source grew: {role}")
                out.flush()
                os.fchmod(out.fileno(), 0o444)
                os.fsync(out.fileno())
            validate(target, row)
        sync_directory(prepared)
        prepared.rename(final)
        sync_directory(directory)


if __name__ == "__main__":
    plan = json.loads(Path("/install/archives.json").read_bytes())
    install(Path("/volume"), Path("/inputs"), plan)
    Path("/dev/termination-log").write_text(json.dumps(plan))
