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


def metadata_requirements(tree):
    """Necessary invoking-thread access, NOT kernel/LSM or admission proof.

    Derive only from this full verifier's original nodes. No caller mask,
    chmod/chown remap, xattr stripping or cached privilege grant.
    """
    uid, gid = os.getuid(), os.getgid()
    groups = {gid, *os.getgroups()}
    required = 0
    for node in tree.values():
        foreign = node["uid"] != uid
        if foreign or node["gid"] not in groups:
            required |= 1 << 0  # CHOWN
        if foreign:
            required |= (1 << 1) | (1 << 3)  # DAC_OVERRIDE, FOWNER after chown
        mode = node["mode"]
        if node["type"] == "directory" and mode & 0o500 != 0o500:
            required |= 1 << 1
        if node["type"] == "file" and mode & 0o400 == 0:
            required |= 1 << 1
        if mode & 0o2000 and node["gid"] not in groups:
            required |= 1 << 4  # FSETID: chmod must not silently strip SGID
        for name in node["xattrs"]:
            if name == "security.capability":
                required |= 1 << 31  # Never silently discard file capabilities
            elif name.startswith(("security.", "trusted.")):
                required |= 1 << 21
    return required


def validate_metadata_access(tree):
    required = metadata_requirements(tree)
    if required:
        from gpu_platform_agent.runtime_sandbox_current import capabilities

        check(all(value & required == required for value in capabilities()))
    return required


def cache_storage_policy(policy, count):
    """Operator installation budget, never workload quota/credit or reservation."""
    if policy is None:
        policy = dict(
            active_copies=[1] * count,
            archive_copies_to_write=[0] * count,
            additional_bytes=0,
            additional_inodes=0,
            headroom_bytes=16 * 1024**2,
            headroom_inodes=1024,
        )
    check(
        type(policy) is dict
        and set(policy)
        == {
            "active_copies",
            "archive_copies_to_write",
            "additional_bytes",
            "additional_inodes",
            "headroom_bytes",
            "headroom_inodes",
        }
    )
    policy = {k: list(v) if type(v) is list else v for k, v in policy.items()}
    for key, minimum, maximum in (("active_copies", 1, 32), ("archive_copies_to_write", 0, 1)):
        values = policy[key]
        check(type(values) is list and len(values) == count)
        check(all(type(v) is int and minimum <= v <= maximum for v in values))
    for key in ("additional_bytes", "additional_inodes", "headroom_bytes", "headroom_inodes"):
        check(type(policy[key]) is int and 0 <= policy[key] <= MAX_EXPANDED)
    check(policy["headroom_bytes"] >= 16 * 1024**2 and policy["headroom_inodes"] >= 1024)
    return policy


def cache_storage_preflight(layouts, fs, policy, *, prepared=0):
    """Aggregate base+active+new archives+operator extras BEFORE any rootfs write.

    One block/path for directory entries plus directory/symlink/xattr allowance;
    journal/extents/other filesystem costs require explicit extra/headroom.
    This is a conservative plan, NOT a measured upper bound or space lock.
    Already present archive/capsule bytes are in f_bavail, not charged twice.
    """
    block = fs.f_frsize
    check(type(block) is int and block > 0)
    policy = cache_storage_policy(policy, len(layouts))
    check(type(prepared) is int and 0 <= prepared <= len(layouts))
    rows, total_bytes, total_inodes = [], 0, 0
    for index, (layout, active, archive_copies) in enumerate(
        zip(layouts, policy["active_copies"], policy["archive_copies_to_write"], strict=True)
    ):
        tree = layout["tree"]
        stats = _storage_tree(tree, block)
        count = stats["directories"] + stats["regular_inodes"] + stats["symlinks"] + 1
        # Same original hardlink object once for inode xattrs, paths separately.
        nodes = {id(n): n for n in tree.values()}.values()
        symlink_bytes = sum(
            ((len(n["target"].encode()) + block - 1) // block) * block
            for n in nodes
            if n["type"] == "symlink"
        )
        xattrs = sum(
            (
                (
                    sum(len(k.encode()) + len(bytes.fromhex(v)) for k, v in n["xattrs"].items())
                    + block
                    - 1
                )
                // block
                + 1
            )
            * block
            for n in nodes
            if n["xattrs"]
        )
        allowance = (stats["entries"] + stats["directories"] + 1) * block + symlink_bytes + xattrs
        archive_bytes = ((layout["archive_pin"][5] + block - 1) // block) * block * archive_copies
        copies_remaining = active + int(index >= prepared)
        needed = (stats["regular_copy_bytes"] + allowance) * copies_remaining + archive_bytes
        inodes = count * copies_remaining + archive_copies
        total_bytes += needed
        total_inodes += inodes
        rows.append(
            dict(
                base_regular_bytes=stats["regular_copy_bytes"],
                base_metadata_allowance=allowance,
                active_copies=active,
                copies_remaining=copies_remaining,
                new_archive_bytes=archive_bytes,
                bytes=needed,
                inodes=inodes,
            )
        )
    total_bytes += policy["additional_bytes"] + policy["headroom_bytes"]
    total_inodes += policy["additional_inodes"] + policy["headroom_inodes"]
    check(total_bytes <= fs.f_bavail * block and total_inodes <= fs.f_favail)
    return dict(
        policy=policy,
        images=rows,
        planned_bytes=total_bytes,
        planned_inodes=total_inodes,
        observed_available_bytes=fs.f_bavail * block,
        observed_available_inodes=fs.f_favail,
        physical_usage_measured=False,
        capacity_reserved=False,
        admission_or_accounting_authority=False,
    )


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
    archive,
    *,
    reference,
    architecture,
    parent,
    name,
    max_regular_bytes,
    max_entries,
    _verified=None,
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
            manifest, config, expected, _, layout = (
                _verified
                if _verified is not None
                else _archive_tree(archive, reference, architecture, preparation=True)
            )
            check(before == layout["archive_pin"] == identity(os.fstat(source)))
            validate_metadata_access(layout["tree"])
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
