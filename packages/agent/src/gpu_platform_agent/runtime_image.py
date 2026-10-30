"""Verify offline OCI content against an unpacked, read-only runtime rootfs.

No extraction, pull, grant, device access or new journal. The trusted provisioner
supplies the original approved reference; the existing signed custody retains it.
This verifies Linux amd64/arm64 OCI/Docker schema2 tar/gzip images, not arbitrary
OCI artifacts, special files, sparse files, nested indexes or snapshot immutability.
"""

import gzip
import hashlib
import io
import os
import re
import stat
import tarfile
from dataclasses import asdict, dataclass
from decimal import Decimal
from typing import Any

from gpu_platform_evidence import digest
from gpu_platform_evidence.node_observation import sha

from gpu_platform_agent.scoped_runc import opened, path_parts
from gpu_platform_agent.strict_json import decode_json

PROFILE = "runtime-image-rootfs/v1"
MANIFESTS = {
    "application/vnd.oci.image.manifest.v1+json",
    "application/vnd.docker.distribution.manifest.v2+json",
}
INDEXES = {
    "application/vnd.oci.image.index.v1+json",
    "application/vnd.docker.distribution.manifest.list.v2+json",
}
CONFIGS = {
    "application/vnd.oci.image.config.v1+json",
    "application/vnd.docker.container.image.v1+json",
}
LAYERS = {
    "application/vnd.oci.image.layer.v1.tar": False,
    "application/vnd.oci.image.layer.v1.tar+gzip": True,
    "application/vnd.oci.image.layer.nondistributable.v1.tar": False,
    "application/vnd.oci.image.layer.nondistributable.v1.tar+gzip": True,
    "application/vnd.docker.image.rootfs.diff.tar.gzip": True,
    "application/vnd.docker.image.rootfs.foreign.diff.tar.gzip": True,
}
CHUNK = 1048576
MAX_BYTES = 64 * 1024**3
MAX_EXPANDED = 128 * 1024**3
MAX_ENTRIES = 1000000


class RuntimeImageError(ValueError):
    def __init__(self):
        super().__init__("RuntimeImageRootfsRejected")


def check(value):
    if not value:
        raise RuntimeImageError()


def relative(value, *, root=False):
    check(type(value) is str and len(value.encode()) <= 4096 and "\x00" not in value)
    check(not value.startswith("/"))
    parts = value.rstrip("/").split("/")
    while parts and parts[0] == ".":
        parts.pop(0)
    check(all(p and p not in {".", ".."} for p in parts))
    check(parts or root)
    return "/".join(parts)


def identity(s):
    return (
        s.st_dev,
        s.st_ino,
        s.st_mode,
        s.st_uid,
        s.st_gid,
        s.st_size,
        s.st_nlink,
        s.st_mtime_ns,
        s.st_ctime_ns,
    )


class BoundedReads(io.RawIOBase):
    """Bound tar's extension-header reads too, before tarfile allocates payloads."""

    def __init__(self, source):
        self.source = source

    def read(self, size=-1):
        check(type(size) is int and 0 <= size <= CHUNK)
        return self.source.read(size)

    def seek(self, *args):
        return self.source.seek(*args)

    def tell(self):
        return self.source.tell()

    def seekable(self):
        # tarfile's original blob view and gzip rewind consult this flag.
        # Delegate the real capability; do not advertise a stream as seekable.
        return self.source.seekable()


def hashed(source, *, maximum):
    h, count = hashlib.sha256(), 0
    while chunk := source.read(CHUNK):
        count += len(chunk)
        check(count <= maximum)
        h.update(chunk)
    return h.hexdigest(), count


def descriptor(value, media):
    check(type(value) is dict and value.get("mediaType") in media)
    check(type(value.get("size")) is int and 0 < value["size"] <= MAX_BYTES)
    check(
        type(value.get("digest")) is str and re.fullmatch(r"sha256:[0-9a-f]{64}", value["digest"])
    )
    return "blobs/sha256/" + value["digest"][7:]


def attributes(member):
    check(all(type(v) is int and 0 <= v < 2**32 for v in (member.uid, member.gid, member.mode)))
    check(member.mode <= 0o7777 and not member.issparse())
    attrs = {}
    for key, value in member.pax_headers.items():
        if key == "hdrcharset":
            check(value in {"BINARY", "ISO-IR 10646 2000 UTF-8"})
        elif key.startswith("SCHILY.xattr."):
            name = key[len("SCHILY.xattr.") :]
            check(name and len(name.encode()) <= 255 and "\x00" not in name)
            raw = value.encode("utf-8", "surrogateescape")
            check(len(raw) <= 65536)
            attrs[name] = raw.hex()
        else:
            # Unknown ACL/capability encodings must not silently disappear.
            check(
                key
                in {
                    "path",
                    "linkpath",
                    "mtime",
                    "atime",
                    "ctime",
                    "uid",
                    "gid",
                    "uname",
                    "gname",
                    "size",
                }
            )
    check(len(attrs) <= 64)
    return {"mode": member.mode, "uid": member.uid, "gid": member.gid, "xattrs": attrs}


def parent_path(tree, path):
    """Resolve image symlinks virtually; never follow one in the host filesystem."""
    pieces = path.split("/")
    pending, turns = pieces[:-1], 0
    done: list[str] = []
    while pending:
        part, pending = pending[0], pending[1:]
        if part in {"", "."}:
            continue
        if part == "..":
            check(done)
            done.pop()
            continue
        at = "/".join(done + [part])
        node = tree.get(at)
        check(node is not None)
        if node["type"] == "symlink":
            turns += 1
            check(turns <= 40)
            link = node["target"]
            if link.startswith("/"):
                done = []
            pending = link.split("/") + pending
        else:
            check(node["type"] == "directory")
            done.append(part)
    return "/".join(done + [pieces[-1]])


def erase(tree, path, *, children=False):
    for name in tuple(tree):
        if name.startswith(path + "/") or not children and name == path or children and not path:
            del tree[name]


class _LayerTreeIndex:
    """Index only virtual names; preserve exact nodes and hardlink identity.

    Building once per layer avoids a full-tree scan for every new regular file.
    Include implicit ancestors too, so deletion retains prefix semantics even
    when a caller supplies a sparse lower tree. Never access a host pathname.
    """

    def __init__(self, tree):
        self.tree = tree
        self.children: dict[str, set[str]] = {}
        for path in tree:
            self._add(path)

    def _add(self, path):
        while path:
            parent = path.rpartition("/")[0]
            children = self.children.setdefault(parent, set())
            if path in children:
                break
            children.add(path)
            path = parent

    def put(self, path, node):
        self.tree[path] = node
        self._add(path)

    def erase(self, path, *, children=False):
        # erase("", children=False) historically removes only the empty key.
        if not path and not children:
            self.tree.pop("", None)
            return
        pending = list(self.children.get(path, ())) if children else [path]
        if children and not path:
            self.tree.pop("", None)
        while pending:
            at = pending.pop()
            pending.extend(self.children.pop(at, ()))
            siblings = self.children.get(at.rpartition("/")[0])
            if siblings is not None:
                siblings.discard(at)
            self.tree.pop(at, None)


def layer_tree(source, tree, *, locations=None, timestamps=None):
    """Lower-layer-only whiteouts, exact metadata and real hardlink relations."""
    entries: list[tuple[str, dict[str, Any]]] = []
    times: dict[str, int] = {}
    seen = set()
    with tarfile.open(fileobj=BoundedReads(source), mode="r:") as archive:
        for member in archive:
            check(len(entries) < MAX_ENTRIES)
            path = relative(member.name, root=True)
            check(path not in seen)
            seen.add(path)
            attrs = attributes(member)
            check(member.isdir() or member.isfile() or member.issym() or member.islnk())
            if not path:
                check(member.isdir())
                continue  # OCI initial root attributes are not part of this profile.
            if timestamps is not None:
                value = Decimal(str(member.pax_headers.get("mtime", member.mtime))) * 1000000000
                check(value.is_finite() and -(2**63) < value < 2**63)
                times[path] = int(value)
            basename = path.rsplit("/", 1)[-1]
            if basename.startswith(".wh."):
                check(member.isfile() and member.size == 0)
                entries.append((path, {"type": "whiteout"}))
            elif member.isdir():
                check(member.size == 0)
                entries.append((path, attrs | {"type": "directory"}))
            elif member.issym():
                check(
                    member.size == 0
                    and type(member.linkname) is str
                    and member.linkname
                    and "\x00" not in member.linkname
                    and len(member.linkname.encode()) <= 4096
                )
                entries.append((path, attrs | {"type": "symlink", "target": member.linkname}))
            elif member.islnk():
                check(member.size == 0)
                entries.append(
                    (path, attrs | {"type": "hardlink", "target": relative(member.linkname)})
                )
            else:
                payload = archive.extractfile(member)
                check(payload is not None)
                content, size = hashed(payload, maximum=MAX_BYTES)
                check(size == member.size)
                node = attrs | {"type": "file", "size": size, "sha256": content}
                entries.append((path, node))
                if locations is not None:
                    # Retain the original object too: overwritten nodes must
                    # not have their Python id reused for another file origin.
                    locations[id(node)] = (node, member.offset_data)
    # Whiteouts apply before all new entries, independent of tar entry order.
    lower = tree.copy()
    indexed = _LayerTreeIndex(tree)
    for path, node in entries:
        if node["type"] == "whiteout":
            basename = path.rsplit("/", 1)[-1]
            parent = path.rsplit("/", 1)[0] if "/" in path else ""
            if parent:
                parent = parent_path(lower, parent + "/placeholder").rsplit("/", 1)[0]
            if basename == ".wh..wh..opq":
                indexed.erase(parent, children=True)
            else:
                check(basename[4:])
                indexed.erase((parent + "/" if parent else "") + basename[4:])
    pending = []

    def remember(node, at):
        if timestamps is not None:
            timestamps[id(node)] = (node, at)

    for path, node in entries:
        if node["type"] == "whiteout":
            continue
        stamp = times.get(path)
        path = parent_path(tree, path)
        old = tree.get(path)
        if node["type"] != "directory" or old is None or old["type"] != "directory":
            indexed.erase(path)
        if node["type"] == "hardlink":
            target = parent_path(tree, node["target"])
            other = tree.get(target)
            if other is None:
                pending.append((path, target, node, stamp))
                continue
            check(other["type"] == "file")
            check(all(node[k] == other[k] for k in ("mode", "uid", "gid", "xattrs")))
            indexed.put(path, other)
            remember(other, stamp)
        else:
            indexed.put(path, node)
            remember(node, stamp)
        check(len(tree) <= MAX_ENTRIES)
    while pending:
        rest = []
        for path, target, node, stamp in pending:
            other = tree.get(target)
            if other is None:
                rest.append((path, target, node, stamp))
            else:
                check(other["type"] == "file")
                check(all(node[k] == other[k] for k in ("mode", "uid", "gid", "xattrs")))
                indexed.put(path, other)
                remember(other, stamp)
        check(len(rest) < len(pending))
        pending = rest


def tree_digest(tree, groups):
    by_group: dict[Any, list[str]] = {}
    for path, key in groups.items():
        by_group.setdefault(key, []).append(path)
    return digest(
        {
            "profile": PROFILE,
            "entries": {
                p: n | ({"links": sorted(by_group[groups[p]])} if p in groups else {})
                for p, n in sorted(tree.items())
            },
        }
    )


def archive_tree(path, reference, architecture):
    """Verify manifest/index digest (NOT Docker ImageID), config and both hashes."""
    return _archive_tree(path, reference, architecture)[:3]


def archive_config(path, reference, architecture):
    """Exact config bytes from the SAME fully verified offline image; no rewrite."""
    return _archive_tree(path, reference, architecture)[3]


def _storage_tree(tree, block_size):
    """Full regular-file copies, hardlinks once; NOT measured disk usage.

    No sparse/reflink sharing, inode/directory/xattr/journal overhead, cache
    reuse or concurrent space reservation is assumed. Paths never leave here.
    """
    files = {id(node): node for node in tree.values() if node["type"] == "file"}
    sizes = [node["size"] for node in files.values()]
    return {
        "entries": len(tree),
        "directories": sum(node["type"] == "directory" for node in tree.values()),
        "symlinks": sum(node["type"] == "symlink" for node in tree.values()),
        "regular_paths": sum(node["type"] == "file" for node in tree.values()),
        "regular_inodes": len(files),
        "regular_payload_bytes": sum(sizes),
        "regular_copy_bytes": sum(
            (size + block_size - 1) // block_size * block_size for size in sizes
        ),
    }


def archive_storage(path, reference, architecture, *, block_size):
    """Read-only planning numbers from the SAME complete OCI verifier.

    No extraction/import, snapshotter selection, grant, quota or accountant.
    This report cannot attest existing physical allocation or reserve space.
    """
    try:
        check(type(block_size) is int)
        report = _archive_tree(path, reference, architecture, storage_block_size=block_size)[4]
        with opened(path, directory=False) as fd:
            check(list(identity(os.fstat(fd))) == report["archive_pin"])
        return report
    except Exception:
        raise RuntimeImageError() from None


def _archive_tree(path, reference, architecture, *, storage_block_size=None, preparation=False):
    try:
        check(type(preparation) is bool and not (preparation and storage_block_size is not None))
        check(
            storage_block_size is None
            or type(storage_block_size) is int
            and 512 <= storage_block_size <= 1048576
            and storage_block_size & (storage_block_size - 1) == 0
        )
        check(type(reference) is str and re.fullmatch(r"[^\s@]+@sha256:[0-9a-f]{64}", reference))
        check(architecture in {"amd64", "arm64"})
        with opened(path, directory=False) as fd, os.fdopen(os.dup(fd), "rb") as raw:
            before = os.fstat(fd)
            check(
                stat.S_ISREG(before.st_mode)
                and before.st_nlink == 1
                and before.st_size <= MAX_BYTES
            )
            with tarfile.open(fileobj=BoundedReads(raw), mode="r:") as archive:
                original_config = None
                documents = {}
                members: dict[str, tarfile.TarInfo] = {}
                for m in archive:
                    check(len(members) < MAX_ENTRIES)
                    name = relative(m.name, root=True)
                    check(name not in members and (m.isfile() or m.isdir()))
                    check(m.size <= MAX_BYTES)
                    members[name] = m

                def blob(d, media, *, json=False):
                    nonlocal original_config
                    name = descriptor(d, media)
                    m = members.get(name)
                    check(m is not None and m.isfile() and m.size == d["size"])
                    assert m is not None
                    f = archive.extractfile(m)
                    check(f is not None)
                    h, size = hashed(f, maximum=CHUNK if json else MAX_BYTES)
                    check("sha256:" + h == d["digest"] and size == d["size"])
                    f = archive.extractfile(m)
                    if json:
                        assert f is not None
                        document = f.read(CHUNK + 1)
                        if preparation:
                            documents[d["digest"]] = dict(
                                media_type=d["mediaType"], digest=d["digest"], data=document
                            )
                        if media is CONFIGS:
                            original_config = document
                        return decode_json(document, PROFILE)
                    return f

                def document(name):
                    m = members.get(name)
                    check(m is not None and m.isfile() and m.size <= CHUNK)
                    assert m is not None
                    f = archive.extractfile(m)
                    check(f is not None)
                    assert f is not None
                    return decode_json(f.read(CHUNK + 1), PROFILE)

                check(document("oci-layout") == {"imageLayoutVersion": "1.0.0"})
                index = document("index.json")
                check(
                    type(index) is dict
                    and type(index.get("schemaVersion")) is int
                    and index["schemaVersion"] == 2
                )
                roots = index.get("manifests")
                check(type(roots) is list and 0 < len(roots) <= 256)
                root = [
                    d
                    for d in roots
                    if type(d) is dict and d.get("digest") == reference.rsplit("@", 1)[1]
                ]
                check(len(root) == 1)
                selected = root[0]
                content = blob(selected, MANIFESTS | INDEXES, json=True)
                if selected["mediaType"] in INDEXES:
                    check(type(content) is dict and content.get("schemaVersion") == 2)
                    check(content.get("mediaType", selected["mediaType"]) == selected["mediaType"])
                    choices = content.get("manifests")
                    check(type(choices) is list and 0 < len(choices) <= 256)
                    matches = [
                        d
                        for d in choices
                        if type(d) is dict
                        and type(d.get("platform")) is dict
                        and d["platform"].get("os") == "linux"
                        and d["platform"].get("architecture") == architecture
                    ]
                    check(len(matches) == 1)
                    selected = matches[0]
                    platform = selected["platform"]
                    check(platform.keys() <= {"os", "architecture", "variant"})
                    check(
                        platform.get("variant", "")
                        in ({"", "v8"} if architecture == "arm64" else {""})
                    )
                    content = blob(selected, MANIFESTS, json=True)
                check(
                    type(content) is dict
                    and type(content.get("schemaVersion")) is int
                    and content["schemaVersion"] == 2
                )
                check(content.get("mediaType", selected["mediaType"]) == selected["mediaType"])
                config = blob(content["config"], CONFIGS, json=True)
                check(
                    type(config) is dict
                    and config.get("os") == "linux"
                    and config.get("architecture") == architecture
                )
                check(
                    config.get("variant", "") in ({"", "v8"} if architecture == "arm64" else {""})
                )
                check(not config.get("os.features") and not config.get("os.version"))
                layers, rootfs = content["layers"], config["rootfs"]
                check(type(layers) is list and 0 < len(layers) <= 256)
                check(type(rootfs) is dict and rootfs.get("type") == "layers")
                ids = rootfs.get("diff_ids")
                check(type(ids) is list and len(ids) == len(layers))
                tree: dict[str, Any] = {}
                expanded = 0
                storage = []
                locations: dict[int, tuple] = {}
                timestamps: dict[int, tuple] = {}
                for d, expected in zip(layers, ids, strict=True):
                    f = blob(d, LAYERS)
                    decoded = gzip.GzipFile(fileobj=f) if LAYERS[d["mediaType"]] else f
                    # The original archive FD already supplies seekable layer
                    # bytes. Verify ALL decoded bytes (including tar padding /
                    # gzip footer), then rewind the SAME stream for tree rules.
                    # No hidden writable /tmp dependency in a RO host envelope.
                    # Keep r: / BoundedReads: stream-mode tar would bypass the
                    # existing pre-allocation extension-header read limit.
                    h = hashlib.sha256()
                    while chunk := decoded.read(CHUNK):
                        expanded += len(chunk)
                        check(expanded <= MAX_EXPANDED)
                        h.update(chunk)
                    check("sha256:" + h.hexdigest() == expected)
                    check(identity(before) == identity(os.fstat(fd)))
                    decoded.seek(0)
                    if preparation:
                        local: dict[int, tuple] = {}
                        layer_tree(decoded, tree, locations=local, timestamps=timestamps)
                        member = members[descriptor(d, LAYERS)]
                        locations.update(
                            {
                                key: (
                                    node,
                                    member.offset_data,
                                    member.size,
                                    LAYERS[d["mediaType"]],
                                    at,
                                )
                                for key, (node, at) in local.items()
                            }
                        )
                        live = {id(n) for n in tree.values() if n["type"] == "file"}
                        locations = {key: value for key, value in locations.items() if key in live}
                        check(live == locations.keys())
                        all_live = {id(n) for n in tree.values()}
                        timestamps = {
                            key: value for key, value in timestamps.items() if key in all_live
                        }
                        check(all_live == timestamps.keys())
                    else:
                        layer_tree(decoded, tree)
                    check(identity(before) == identity(os.fstat(fd)))
                    if storage_block_size is not None:
                        storage.append(_storage_tree(tree, storage_block_size))
                check(identity(before) == identity(os.fstat(fd)))
                result = (
                    selected["digest"][7:],
                    content["config"]["digest"][7:],
                    tree_digest(tree, {p: id(n) for p, n in tree.items() if n["type"] == "file"}),
                    original_config,
                )
                if preparation:
                    return (
                        *result,
                        dict(
                            tree=tree,
                            locations=locations,
                            timestamps=timestamps,
                            archive_pin=identity(before),
                            documents=documents,
                        ),
                    )
                if storage_block_size is None:
                    return result
                report = {
                    "profile": "runtime-image-storage-plan/v1",
                    "reference": reference,
                    "architecture": architecture,
                    "manifest_sha256": result[0],
                    "config_sha256": result[1],
                    "tree_sha256": result[2],
                    "archive_pin": list(identity(before)),
                    "archive_bytes": before.st_size,
                    "block_size": storage_block_size,
                    "decoded_layer_bytes": expanded,
                    "layers": storage,
                    "final_tree": storage[-1],
                    "native_committed_regular_copy_bytes": sum(
                        s["regular_copy_bytes"] for s in storage
                    ),
                    "native_one_active_regular_copy_bytes": storage[-1]["regular_copy_bytes"],
                    "physical_usage_measured": False,
                    "space_reserved": False,
                    "allocation_fence_release_accounting_authority": False,
                }
                return (*result, report)
    except Exception:
        raise RuntimeImageError() from None


def rootfs_tree(fd):
    """Nofollow descriptor walk; no device/special-file open, extraction or writes."""
    tree: dict[str, Any] = {}
    groups: dict[str, tuple[int, int]] = {}
    sizes = [0]

    def attrs(at):
        names = os.listxattr(at, follow_symlinks=False) if type(at) is str else os.listxattr(at)
        check(len(names) <= 64)
        values = {}
        for name in names:
            raw = (
                os.getxattr(at, name, follow_symlinks=False)
                if type(at) is str
                else os.getxattr(at, name)
            )
            check(len(raw) <= 65536)
            values[name] = raw.hex()
        return values

    def walk(parent, prefix):
        before = os.fstat(parent)
        names = sorted(os.listdir(parent))
        check(len(names) + len(tree) <= MAX_ENTRIES)
        for name in names:
            relative(name)
            path = prefix + name
            s = os.stat(name, dir_fd=parent, follow_symlinks=False)
            check(s.st_dev == before.st_dev)
            node: dict[str, Any] = {
                "mode": stat.S_IMODE(s.st_mode),
                "uid": s.st_uid,
                "gid": s.st_gid,
            }
            if stat.S_ISLNK(s.st_mode):
                check(s.st_nlink == 1)
                node |= {
                    "type": "symlink",
                    "target": os.readlink(name, dir_fd=parent),
                    "xattrs": attrs(f"/proc/self/fd/{parent}/{name}"),
                }
            else:
                check(stat.S_ISREG(s.st_mode) or stat.S_ISDIR(s.st_mode))
                flags = os.O_RDONLY | os.O_NOFOLLOW | os.O_CLOEXEC | os.O_NONBLOCK
                child = os.open(
                    name, flags | (os.O_DIRECTORY if stat.S_ISDIR(s.st_mode) else 0), dir_fd=parent
                )
                try:
                    check(identity(s) == identity(os.fstat(child)))
                    node["xattrs"] = attrs(child)
                    if stat.S_ISDIR(s.st_mode):
                        node["type"] = "directory"
                        walk(child, path + "/")
                    else:
                        with os.fdopen(os.dup(child), "rb") as f:
                            content, size = hashed(f, maximum=MAX_BYTES)
                        sizes[0] += size
                        check(sizes[0] <= MAX_EXPANDED and size == s.st_size)
                        node |= {"type": "file", "size": size, "sha256": content}
                        groups[path] = (s.st_dev, s.st_ino)
                        node["link_count"] = s.st_nlink
                    check(identity(s) == identity(os.fstat(child)))
                finally:
                    os.close(child)
            check(identity(s) == identity(os.stat(name, dir_fd=parent, follow_symlinks=False)))
            tree[path] = node
            check(len(tree) <= MAX_ENTRIES)
        check(
            names == sorted(os.listdir(parent)) and identity(before) == identity(os.fstat(parent))
        )

    walk(fd, "")
    counts: dict[tuple[int, int], int] = {}
    for key in groups.values():
        counts[key] = counts.get(key, 0) + 1
    for path, key in groups.items():
        check(tree[path].pop("link_count") == counts[key])  # No external hardlink writer.
    return tree_digest(tree, groups)


@dataclass(frozen=True)
class ImageRootfs:
    reference: str
    architecture: str
    manifest_sha256: str
    config_sha256: str
    tree_sha256: str
    root: str
    device: int
    inode: int
    uid: int
    gid: int
    mode: int

    def __post_init__(self):
        check(
            type(self.reference) is str
            and re.fullmatch(r"[^\s@]+@sha256:[0-9a-f]{64}", self.reference)
        )
        check(self.architecture in {"amd64", "arm64"})
        for v in (self.manifest_sha256, self.config_sha256, self.tree_sha256):
            sha(v)
        path_parts(self.root)
        check(
            all(
                type(v) is int and 0 <= v < 2**63
                for v in (self.device, self.inode, self.uid, self.gid, self.mode)
            )
        )
        check(self.inode > 0 and stat.S_ISDIR(self.mode) and not self.mode & 0o022)
        check(self.uid in {0, os.getuid()})

    def record(self):
        return asdict(self) | {"profile": PROFILE}

    @classmethod
    def from_record(cls, value):
        try:
            check(type(value) is dict and set(value) == {"profile", *cls.__dataclass_fields__})
            check(value["profile"] == PROFILE)
            return cls(**{k: v for k, v in value.items() if k != "profile"})
        except Exception:
            raise RuntimeImageError() from None

    @classmethod
    def prepare(cls, archive, *, reference, architecture, root):
        try:
            manifest, config, expected = archive_tree(archive, reference, architecture)
            with opened(root, directory=True) as fd:
                s = os.fstat(fd)
                result = cls(
                    reference,
                    architecture,
                    manifest,
                    config,
                    expected,
                    root,
                    s.st_dev,
                    s.st_ino,
                    s.st_uid,
                    s.st_gid,
                    s.st_mode,
                )
                check(rootfs_tree(fd) == expected)
                check(identity(s) == identity(os.fstat(fd)))
                return result
        except Exception:
            raise RuntimeImageError() from None

    def current(self):
        """Recheck original root inode/content; never recapture a replacement pin."""
        try:
            with opened(self.root, directory=True) as fd:
                s = os.fstat(fd)
                check(
                    (s.st_dev, s.st_ino, s.st_uid, s.st_gid, s.st_mode)
                    == (self.device, self.inode, self.uid, self.gid, self.mode)
                )
                check(rootfs_tree(fd) == self.tree_sha256)
                check(identity(s) == identity(os.fstat(fd)))
        except Exception:
            raise RuntimeImageError() from None
