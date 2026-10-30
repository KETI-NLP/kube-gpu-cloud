"""Create ONLY a final verified rootfs, never 76 cumulative native copies.

Installer preparation before reservation. Same full OCI/tree verifier; no new
image/config/digest, content store, snapshot lineage, grant or accounting path.
Only a fresh child of an owner-private parent may be written. Failures retain
that child; retry never adopts/cleans it. Existing native/current checks remain.
"""

import fcntl
import gzip
import hashlib
import io
import os
import stat
from contextlib import contextmanager
from typing import Any

from gpu_platform_agent.runtime_image import (
    CHUNK,
    MAX_ENTRIES,
    MAX_EXPANDED,
    ImageRootfs,
    _archive_tree,
    _storage_tree,
    identity,
)
from gpu_platform_agent.scoped_runc import directory_identity, opened, path_parts


class ImagePreparationError(ValueError):
    def __init__(self):
        super().__init__("RuntimeImagePreparationRejected")


def check(value):
    if not value:
        raise ImagePreparationError()


class _Slice(io.RawIOBase):
    """Read only an already verified blob range from the original held FD."""

    def __init__(self, fd, start, size):
        self.fd, self.start, self.size, self.position = fd, start, size, 0

    def readable(self):
        return True

    def seekable(self):
        return True

    def tell(self):
        return self.position

    def seek(self, offset, whence=os.SEEK_SET):
        at = offset + (
            0 if whence == os.SEEK_SET else self.position if whence == os.SEEK_CUR else self.size
        )
        check(whence in {os.SEEK_SET, os.SEEK_CUR, os.SEEK_END} and 0 <= at <= self.size)
        self.position = at
        return at

    def read(self, size=-1):
        check(type(size) is int and 0 <= size <= CHUNK)
        size = min(size, self.size - self.position)
        raw = os.pread(self.fd, size, self.start + self.position)
        check(len(raw) == size)
        self.position += size
        return raw


def _metadata(fd, node, stamp):
    # chown clears set-ID/capabilities: restore mode/xattrs only afterwards.
    at = os.fstat(fd)
    if (at.st_uid, at.st_gid) != (node["uid"], node["gid"]):
        os.fchown(fd, node["uid"], node["gid"])
    os.fchmod(fd, node["mode"])
    for name, raw in node["xattrs"].items():
        os.setxattr(fd, name, bytes.fromhex(raw))
    os.utime(fd, ns=(stamp, stamp))
    check(os.fstat(fd).st_mtime_ns == stamp)
    os.fsync(fd)


class _Destination:
    def __init__(self, parent, name, root):
        self.parent, self.name, self.root = parent, name, root
        self.pins = {"": directory_identity(os.fstat(root))}

    def current(self):
        check(directory_identity(os.fstat(self.root)) == self.pins[""])
        check(
            directory_identity(os.stat(self.name, dir_fd=self.parent, follow_symlinks=False))
            == self.pins[""]
        )

    @contextmanager
    def directory(self, path):
        fd = os.dup(self.root)
        try:
            self.current()
            at = ""
            for part in path.split("/") if path else ():
                next_fd = os.open(
                    part, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW | os.O_CLOEXEC, dir_fd=fd
                )
                os.close(fd)
                fd = next_fd
                at = (at + "/" if at else "") + part
                check(directory_identity(os.fstat(fd)) == self.pins[at])
            yield fd
            self.current()
        finally:
            os.close(fd)

    @contextmanager
    def parent_of(self, path):
        parent, _, name = path.rpartition("/")
        with self.directory(parent) as fd:
            yield fd, name


def _materialize(fd, destination, layout):
    tree, locations = layout["tree"], layout["locations"]
    directories = sorted(
        (p for p, n in tree.items() if n["type"] == "directory"), key=lambda p: (p.count("/"), p)
    )
    for path in directories:
        with destination.parent_of(path) as (parent, name):
            os.mkdir(name, 0o700, dir_fd=parent)
            child = os.stat(name, dir_fd=parent, follow_symlinks=False)
            check(stat.S_ISDIR(child.st_mode) and child.st_dev == os.fstat(destination.root).st_dev)
            destination.pins[path] = directory_identity(child)
    groups: dict[int, list[str]] = {}
    for path, node in tree.items():
        if node["type"] == "file":
            groups.setdefault(id(node), []).append(path)
    by_blob: dict[tuple[int, int, bool], list[tuple[int, dict[str, Any], list[str]]]] = {}
    for key, paths in groups.items():
        node, start, size, zipped, at = locations[key]
        check(node is tree[paths[0]])
        by_blob.setdefault((start, size, zipped), []).append((at, node, sorted(paths)))
    for (start, size, zipped), files in sorted(by_blob.items()):
        with _Slice(fd, start, size) as blob:
            stream = gzip.GzipFile(fileobj=blob) if zipped else blob
            try:
                for at, node, paths in sorted(files, key=lambda row: row[0]):
                    destination.current()
                    check(identity(os.fstat(fd)) == layout["archive_pin"])
                    # Forward seeks decode, but never store, skipped old data.
                    stream.seek(at)
                    with destination.parent_of(paths[0]) as (parent, name):
                        out = os.open(
                            name,
                            os.O_RDWR | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW | os.O_CLOEXEC,
                            0o600,
                            dir_fd=parent,
                        )
                        try:
                            check(os.fstat(out).st_nlink == 1)
                            left, h = node["size"], hashlib.sha256()
                            if left:
                                os.posix_fallocate(out, 0, left)
                            while left:
                                raw = stream.read(min(left, CHUNK))
                                check(raw)
                                h.update(raw)
                                left -= len(raw)
                                pending = memoryview(raw)
                                while pending:
                                    written = os.write(out, pending)
                                    check(written > 0)
                                    pending = pending[written:]
                            check(
                                h.hexdigest() == node["sha256"]
                                and os.fstat(out).st_size == node["size"]
                            )
                            for alias in paths[1:]:
                                with destination.parent_of(alias) as (other, leaf):
                                    os.link(
                                        name,
                                        leaf,
                                        src_dir_fd=parent,
                                        dst_dir_fd=other,
                                        follow_symlinks=False,
                                    )
                            _metadata(out, node, layout["timestamps"][id(node)][1])
                        finally:
                            os.close(out)
            finally:
                if zipped:
                    stream.close()
    # Symlinks are created last and are NEVER traversed by the writer.
    for path, node in sorted(tree.items()):
        if node["type"] == "symlink":
            with destination.parent_of(path) as (parent, name):
                os.symlink(node["target"], name, dir_fd=parent)
                info = os.stat(name, dir_fd=parent, follow_symlinks=False)
                if (info.st_uid, info.st_gid) != (node["uid"], node["gid"]):
                    os.chown(name, node["uid"], node["gid"], dir_fd=parent, follow_symlinks=False)
                # Linux symlink mode is fixed; unsupported metadata fails closed.
                check(stat.S_IMODE(info.st_mode) == node["mode"])
                for key, raw in node["xattrs"].items():
                    os.setxattr(
                        f"/proc/self/fd/{parent}/{name}",
                        key,
                        bytes.fromhex(raw),
                        follow_symlinks=False,
                    )
                stamp = layout["timestamps"][id(node)][1]
                os.utime(name, ns=(stamp, stamp), dir_fd=parent, follow_symlinks=False)
                check(os.stat(name, dir_fd=parent, follow_symlinks=False).st_mtime_ns == stamp)
    for path in reversed(directories):
        with destination.directory(path) as child:
            _metadata(child, tree[path], layout["timestamps"][id(tree[path])][1])
        destination.pins[path] = directory_identity(
            os.stat(path, dir_fd=destination.root, follow_symlinks=False)
        )
    os.fsync(destination.root)


def _prepare_image(
    archive, *, reference, architecture, parent, name, max_regular_bytes, max_entries
):
    """Create-only final rootfs. Return existing ImageRootfs, NOT native authority.

    Limits cover regular-file full copies and entries, NOT metadata/physical FS
    use. f_bavail/f_favail are observations, not reservations. ENOSPC or a crash
    leaves a private incomplete directory; no timeout/delete/restart adoption.
    """
    try:
        check(
            type(name) is str
            and name not in {"", ".", ".."}
            and "/" not in name
            and "\x00" not in name
        )
        check(len(name.encode()) <= 255)
        check(type(max_regular_bytes) is int and 0 <= max_regular_bytes <= MAX_EXPANDED)
        check(type(max_entries) is int and 0 < max_entries <= MAX_ENTRIES)
        path_parts(parent)
        with opened(parent, directory=True) as pfd, opened(archive, directory=False) as source:
            pinfo = os.fstat(pfd)
            check(pinfo.st_uid == os.getuid() and not pinfo.st_mode & 0o077)
            fcntl.flock(pfd, fcntl.LOCK_EX | fcntl.LOCK_NB)
            before = identity(os.fstat(source))
            manifest, config, expected, _, layout = _archive_tree(
                archive, reference, architecture, preparation=True
            )
            check(before == layout["archive_pin"] == identity(os.fstat(source)))
            fs = os.fstatvfs(pfd)
            needed = _storage_tree(layout["tree"], fs.f_frsize)
            check(needed["regular_copy_bytes"] <= min(max_regular_bytes, fs.f_bavail * fs.f_frsize))
            inodes = needed["directories"] + needed["symlinks"] + needed["regular_inodes"] + 1
            check(needed["entries"] <= max_entries and inodes <= fs.f_favail)
            with opened(parent, directory=True) as current:
                check(directory_identity(os.fstat(current)) == directory_identity(pinfo))
            os.mkdir(name, 0o700, dir_fd=pfd)
            root = os.open(
                name, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW | os.O_CLOEXEC, dir_fd=pfd
            )
            try:
                destination = _Destination(pfd, name, root)
                _materialize(source, destination, layout)
                # The HOST parent stays private. Inside the container '/' must
                # be searchable by the approved non-root workload UID too.
                # Change only this original inode's mode; never recapture a
                # replacement leaf as a successful artifact.
                destination.current()
                expected_root = (*destination.pins[""][:3], stat.S_IFDIR | 0o755)
                os.fchmod(root, 0o755)
                check(directory_identity(os.fstat(root)) == expected_root)
                destination.pins[""] = expected_root
                destination.current()
                os.fsync(root)
                info = os.fstat(root)
                result = ImageRootfs(
                    reference,
                    architecture,
                    manifest,
                    config,
                    expected,
                    parent + "/" + name,
                    info.st_dev,
                    info.st_ino,
                    info.st_uid,
                    info.st_gid,
                    info.st_mode,
                )
                result.current()  # SAME actual full rootfs/hash/metadata/hardlink verifier.
                destination.current()
                check(before == identity(os.fstat(source)))
                with opened(archive, directory=False) as current:
                    check(before == identity(os.fstat(current)))
                os.fsync(pfd)
                return (
                    result,
                    layout["documents"],
                    dict(
                        regular_copy_bytes=needed["regular_copy_bytes"],
                        entries=needed["entries"],
                        archive_pin=layout["archive_pin"],
                    ),
                )
            finally:
                os.close(root)
    except Exception:
        raise ImagePreparationError() from None


def prepare_image(
    archive, *, reference, architecture, parent, name, max_regular_bytes, max_entries
):
    """Existing rootfs-only API; cache metadata never becomes a native grant."""
    return _prepare_image(
        archive,
        reference=reference,
        architecture=architecture,
        parent=parent,
        name=name,
        max_regular_bytes=max_regular_bytes,
        max_entries=max_entries,
    )[0]


def prepare_cache_image(
    archive, *, reference, architecture, parent, name, max_regular_bytes, max_entries
):
    """Same single full pass plus original JSON blobs, NOT rewritten metadata."""
    return _prepare_image(
        archive,
        reference=reference,
        architecture=architecture,
        parent=parent,
        name=name,
        max_regular_bytes=max_regular_bytes,
        max_entries=max_entries,
    )
