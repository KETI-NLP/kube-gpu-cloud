"""Synthetic OCI descriptors/layers + real local rootfs, NOT allocation authority."""

import gzip
import hashlib
import io
import json
import os
import subprocess
import sys
import tarfile
import tempfile
from concurrent.futures import ThreadPoolExecutor
from copy import deepcopy
from dataclasses import FrozenInstanceError, replace
from pathlib import Path

import pytest
from gpu_platform_agent import runtime_image as image
from gpu_platform_agent.runtime_image import ImageRootfs, RuntimeImageError
from gpu_platform_evidence import canonical


@pytest.mark.parametrize("architecture", ["amd64", "arm64"])
@pytest.mark.parametrize("multi", [False, True])
@pytest.mark.parametrize("zipped", [False, True])
def test_archive_verification_never_needs_writable_temporary_storage(
    tmp_path, monkeypatch, architecture, multi, zipped
):
    path, reference, selected, manifest, _ = make_archive(
        tmp_path, architecture=architecture, multi=multi, zipped=zipped
    )
    original = Path(path).read_bytes()

    def denied(*_args, **_kwargs):
        raise AssertionError("unexpected scratch storage")

    monkeypatch.setattr(tempfile, "TemporaryFile", denied)
    monkeypatch.setattr(tempfile, "gettempdir", denied)
    result = image.archive_tree(path, reference, architecture)
    assert result[:2] == (selected["digest"][7:], manifest["config"]["digest"][7:])
    assert Path(path).read_bytes() == original


@pytest.mark.parametrize("zipped", [False, True])
def test_second_pass_reads_original_stream_and_rejects_archive_incarnation_drift(
    tmp_path, monkeypatch, zipped
):
    path, reference, *_ = make_archive(tmp_path, zipped=zipped)
    original = image.layer_tree
    calls = []

    def drift(source, tree):
        calls.append(source)
        original(source, tree)
        with open(path, "ab") as stream:
            stream.write(b"changed")

    monkeypatch.setattr(image, "layer_tree", drift)
    with pytest.raises(RuntimeImageError):
        image.archive_tree(path, reference, "amd64")
    assert len(calls) == 1


@pytest.mark.parametrize("zipped", [False, True])
def test_decoded_limit_still_covers_full_padding_and_all_layers(tmp_path, monkeypatch, zipped):
    layer = tar([entry("file", content=b"x")])
    path, reference, *_ = make_archive(tmp_path, [layer, layer], zipped=zipped)
    monkeypatch.setattr(image, "MAX_EXPANDED", len(layer) * 2 - 1)
    with pytest.raises(RuntimeImageError):
        image.archive_tree(path, reference, "amd64")


@pytest.mark.parametrize("zipped", [False, True])
def test_full_diff_id_includes_nonsemantic_trailing_bytes(tmp_path, zipped):
    layer = tar([entry("file", content=b"x")])

    def mutate(m, config, _bodies, add):
        config["rootfs"]["diff_ids"] = ["sha256:" + hashlib.sha256(layer).hexdigest()]
        m["config"] = add(canonical(config), CONFIG)

    path, reference, *_ = make_archive(
        tmp_path, [layer + b"trailing original bytes"], zipped=zipped, mutate=mutate
    )
    with pytest.raises(RuntimeImageError):
        image.archive_tree(path, reference, "amd64")


def test_32_independent_readers_and_new_process_preserve_same_archive(tmp_path):
    path, reference, *_ = make_archive(tmp_path)
    before = Path(path).read_bytes()
    expected = image.archive_tree(path, reference, "amd64")
    with ThreadPoolExecutor(max_workers=32) as pool:
        results = list(pool.map(lambda _: image.archive_tree(path, reference, "amd64"), range(32)))
    assert results == [expected] * 32
    code = """import json,sys,tempfile
from gpu_platform_agent.runtime_image import archive_tree
def denied(*_a, **_k):raise AssertionError('temporary write')
tempfile.TemporaryFile=tempfile.gettempdir=denied
print(json.dumps(archive_tree(sys.argv[1],sys.argv[2],'amd64')))
"""
    result = subprocess.run(
        [sys.executable, "-I", "-B", "-c", code, path, reference],
        capture_output=True,
        timeout=15,
    )
    assert result.returncode == 0, result.stderr
    assert tuple(json.loads(result.stdout)) == expected
    assert Path(path).read_bytes() == before


@pytest.mark.parametrize("seekable", [False, True])
def test_bounded_reads_delegates_real_seek_capability(seekable):
    class Source(io.BytesIO):
        def seekable(self):
            return seekable

    source = Source(b"original")
    bounded = image.BoundedReads(source)
    assert bounded.seekable() is seekable
    assert bounded.read(1) == b"o"
    bounded.seek(0)
    assert bounded.tell() == 0
    with pytest.raises(RuntimeImageError):
        bounded.read(image.CHUNK + 1)


@pytest.mark.parametrize("footer_byte", [-8, -4])
def test_full_gzip_footer_crc_and_length_are_still_verified(tmp_path, footer_byte):
    def mutate(m, _config, bodies, add):
        descriptor = m["layers"][0]
        body = bytearray(bodies["blobs/sha256/" + descriptor["digest"][7:]])
        body[footer_byte] ^= 1
        m["layers"][0] = add(bytes(body), descriptor["mediaType"])

    path, reference, *_ = make_archive(tmp_path, mutate=mutate)
    with pytest.raises(RuntimeImageError):
        image.archive_tree(path, reference, "amd64")


MANIFEST = "application/vnd.oci.image.manifest.v1+json"
INDEX = "application/vnd.oci.image.index.v1+json"
CONFIG = "application/vnd.oci.image.config.v1+json"
LAYER = "application/vnd.oci.image.layer.v1.tar"


def tar(entries):
    result = io.BytesIO()
    with tarfile.open(fileobj=result, mode="w", format=tarfile.PAX_FORMAT) as archive:
        for name, kind, content, mode, pax in entries:
            m = tarfile.TarInfo(name)
            m.uid, m.gid, m.mode = os.getuid(), os.getgid(), mode
            m.pax_headers = pax
            if kind == "file":
                m.size = len(content)
                archive.addfile(m, io.BytesIO(content))
            else:
                m.type = {
                    "directory": tarfile.DIRTYPE,
                    "symlink": tarfile.SYMTYPE,
                    "hardlink": tarfile.LNKTYPE,
                    "fifo": tarfile.FIFOTYPE,
                }[kind]
                if kind in {"symlink", "hardlink"}:
                    m.linkname = content
                archive.addfile(m)
    return result.getvalue()


def entry(name, kind="file", content=b"original program\n", mode=None, pax=None):
    return (
        name,
        kind,
        content,
        mode
        if mode is not None
        else {
            "file": 0o644,
            "directory": 0o755,
            "symlink": 0o777,
            "hardlink": 0o644,
            "fifo": 0o644,
        }[kind],
        pax or {},
    )


def descriptor(body, media):
    return {
        "mediaType": media,
        "digest": "sha256:" + hashlib.sha256(body).hexdigest(),
        "size": len(body),
    }


def make_archive(
    tmp_path,
    layers=None,
    *,
    architecture="amd64",
    zipped=True,
    multi=False,
    mutate=None,
    extras=None,
    index_mutate=None,
):
    layers = (
        layers
        if layers is not None
        else [
            tar(
                [
                    entry("bin", "directory"),
                    entry("bin/program"),
                    entry("bin/alias", "hardlink", "bin/program"),
                    entry("command", "symlink", "/bin/program"),
                ]
            )
        ]
    )
    bodies = {}

    def add(body, media):
        d = descriptor(body, media)
        bodies["blobs/sha256/" + d["digest"][7:]] = body
        return d

    compressed = [gzip.compress(layer, mtime=0) if zipped else layer for layer in layers]
    config = {
        "architecture": architecture,
        "os": "linux",
        "rootfs": {
            "type": "layers",
            "diff_ids": ["sha256:" + hashlib.sha256(layer).hexdigest() for layer in layers],
        },
    }
    descriptors = [add(body, LAYER + ("+gzip" if zipped else "")) for body in compressed]
    manifest = {
        "schemaVersion": 2,
        "mediaType": MANIFEST,
        "config": add(canonical(config), CONFIG),
        "layers": descriptors,
    }
    if mutate:
        mutate(manifest, config, bodies, add)
    selected = add(canonical(manifest), MANIFEST)
    root = selected
    if multi:
        index_body = {
            "schemaVersion": 2,
            "mediaType": INDEX,
            "manifests": [selected | {"platform": {"os": "linux", "architecture": architecture}}],
        }
        if index_mutate:
            index_mutate(index_body)
        root = add(canonical(index_body), INDEX)
    index = {"schemaVersion": 2, "manifests": [root]}
    entries = [
        entry("oci-layout", content=canonical({"imageLayoutVersion": "1.0.0"})),
        entry("index.json", content=canonical(index)),
    ]
    entries += [entry(name, content=body) for name, body in bodies.items()]
    entries += extras or []
    path = tmp_path / "image.tar"
    path.write_bytes(tar(entries))
    path.chmod(0o600)
    return str(path), "local.test/approved@" + root["digest"], selected, manifest, config


def rootfs(tmp_path):
    root = tmp_path / "rootfs"
    root.mkdir(mode=0o755)
    (root / "bin").mkdir(mode=0o755)
    (root / "bin").chmod(0o755)  # Exact OCI entry, independent of the caller's private umask.
    (root / "bin/program").write_bytes(b"original program\n")
    (root / "bin/program").chmod(0o644)
    os.link(root / "bin/program", root / "bin/alias")
    (root / "command").symlink_to("/bin/program")
    return root


@pytest.mark.parametrize("mask", [0o022, 0o077])
def test_rootfs_fixture_matches_OCI_modes_under_caller_umask(tmp_path, mask):
    previous = os.umask(mask)
    try:
        archive, reference, *_ = make_archive(tmp_path)
        root = rootfs(tmp_path)
        pin = ImageRootfs.prepare(
            archive, reference=reference, architecture="amd64", root=str(root)
        )
        pin.current()
        assert (root / "bin").stat().st_mode & 0o777 == 0o755
    finally:
        os.umask(previous)


@pytest.fixture
def prepared(tmp_path):
    archive, reference, *_ = make_archive(tmp_path)
    root = rootfs(tmp_path)
    return ImageRootfs.prepare(
        archive, reference=reference, architecture="amd64", root=str(root)
    ), archive


@pytest.mark.parametrize("architecture", ["amd64", "arm64"])
@pytest.mark.parametrize("multi", [False, True])
@pytest.mark.parametrize("zipped", [False, True])
def test_real_rootfs_exact_manifest_config_diff_id_content_and_links(
    tmp_path, architecture, multi, zipped
):
    path, reference, selected, manifest, _ = make_archive(
        tmp_path, architecture=architecture, multi=multi, zipped=zipped
    )
    root = rootfs(tmp_path)
    pin = ImageRootfs.prepare(path, reference=reference, architecture=architecture, root=str(root))
    assert pin.reference == reference and pin.manifest_sha256 == selected["digest"][7:]
    assert pin.config_sha256 == manifest["config"]["digest"][7:]
    assert pin.config_sha256 != pin.manifest_sha256
    pin.current()
    assert ImageRootfs.from_record(pin.record()).record() == pin.record()
    with pytest.raises(FrozenInstanceError):
        pin.tree_sha256 = "a" * 64


@pytest.mark.parametrize(
    "change",
    [
        "bytes",
        "missing",
        "extra",
        "mode",
        "symlink",
        "hardlink",
        "external-link",
        "fifo",
        "root-inode",
        "root-mode",
        "xattr",
    ],
)
def test_original_rootfs_pin_rejects_changes_without_recapture(prepared, tmp_path, change):
    pin, _ = prepared
    root = tmp_path / "rootfs"
    path = root / "bin/program"
    if change == "bytes":
        path.write_bytes(b"attacker program\n")
    elif change == "missing":
        path.unlink()
    elif change == "extra":
        (root / "extra").write_bytes(b"other")
    elif change == "mode":
        path.chmod(0o755)
    elif change == "symlink":
        (root / "command").unlink()
        (root / "command").symlink_to("/etc/shadow")
    elif change == "hardlink":
        alias = root / "bin/alias"
        alias.unlink()
        alias.write_bytes(path.read_bytes())
    elif change == "external-link":
        os.link(path, tmp_path / "external")
    elif change == "fifo":
        os.mkfifo(root / "fifo")
    elif change == "root-inode":
        root.rename(tmp_path / "original-root")
        root.mkdir(mode=0o755)
    elif change == "root-mode":
        root.chmod(0o777)
    else:
        os.setxattr(path, "user.changed", b"not in image")
    with pytest.raises(RuntimeImageError, match="^RuntimeImageRootfsRejected$"):
        pin.current()


def test_missing_archive_does_not_require_a_new_pin_after_restore(prepared):
    pin, archive = prepared
    os.unlink(archive)
    restored = ImageRootfs.from_record(pin.record())
    restored.current()


@pytest.mark.parametrize(
    "change",
    [
        "reference",
        "config-as-reference",
        "architecture",
        "size",
        "config-hash",
        "compressed-hash",
        "diff-id",
        "config-architecture",
        "schema",
        "zstd",
        "artifact",
    ],
)
def test_digest_chain_does_not_trust_annotations_or_self_consistent_wrong_diff_ids(
    tmp_path, change
):
    def mutate(m, c, bodies, add):
        if change == "size":
            m["layers"][0]["size"] += 1
        elif change in {"config-hash", "compressed-hash"}:
            d = m["config"] if change == "config-hash" else m["layers"][0]
            key = "blobs/sha256/" + d["digest"][7:]
            bodies[key] = b"x" * len(bodies[key])
        elif change == "diff-id":
            c["rootfs"]["diff_ids"][0] = "sha256:" + "b" * 64
            m["config"] = add(canonical(c), CONFIG)
        elif change == "config-architecture":
            c["architecture"] = "arm64"
            m["config"] = add(canonical(c), CONFIG)
        elif change == "schema":
            m["schemaVersion"] = True
        elif change == "zstd":
            m["layers"][0]["mediaType"] = LAYER + "+zstd"
        elif change == "artifact":
            m["config"]["mediaType"] = "application/vnd.oci.empty.v1+json"
        m["annotations"] = {"verified": "true", "architecture": "amd64"}

    archive, reference, _, manifest, _ = make_archive(tmp_path, mutate=mutate)
    if change == "reference":
        reference = "local.test/approved@sha256:" + "e" * 64
    elif change == "config-as-reference":
        reference = "local.test/approved@" + manifest["config"]["digest"]
    root = rootfs(tmp_path)
    with pytest.raises(RuntimeImageError):
        ImageRootfs.prepare(
            archive,
            reference=reference,
            architecture="arm64" if change == "architecture" else "amd64",
            root=str(root),
        )


@pytest.mark.parametrize(
    "bad", ["../escape", "/absolute", "a/../escape", "bin//program", "bin/program/"]
)
def test_layer_escape_or_duplicate_paths_rejected_without_extract(tmp_path, bad):
    layers = [tar([entry("bin", "directory"), entry("bin/program"), entry(bad)])]
    archive, reference, *_ = make_archive(tmp_path, layers)
    with pytest.raises(RuntimeImageError):
        image.archive_tree(archive, reference, "amd64")
    assert not (tmp_path.parent / "escape").exists()


@pytest.mark.parametrize(
    "bad",
    ["fifo", "unknown-pax", "hardlink-cycle", "symlink-parent-escape", "duplicate", "large-pax"],
)
def test_unsupported_or_ambiguous_layers_fail_closed(tmp_path, bad):
    entries = [entry("bin", "directory"), entry("bin/program")]
    if bad == "fifo":
        entries.append(entry("fifo", "fifo"))
    elif bad == "unknown-pax":
        entries.append(entry("acl", pax={"SCHILY.acl.access": "unhandled"}))
    elif bad == "hardlink-cycle":
        entries += [entry("a", "hardlink", "b"), entry("b", "hardlink", "a")]
    elif bad == "symlink-parent-escape":
        entries += [entry("outside", "symlink", "../escape"), entry("outside/file")]
    elif bad == "duplicate":
        entries.append(entry("./bin/program"))
    else:
        entries.append(entry("huge", pax={"comment": "x" * (image.CHUNK + 1)}))
    archive, reference, *_ = make_archive(tmp_path, [tar(entries)])
    with pytest.raises(RuntimeImageError):
        image.archive_tree(archive, reference, "amd64")


@pytest.mark.parametrize("opaque", [False, True])
@pytest.mark.parametrize("whiteout_last", [False, True])
def test_whiteouts_hide_only_lower_layers_independent_of_tar_order(tmp_path, opaque, whiteout_last):
    base = tar([entry("bin", "directory"), entry("bin/old"), entry("bin/keep")])
    marker = entry("bin/.wh..wh..opq" if opaque else "bin/.wh.old", content=b"")
    added = entry("bin/old", content=b"new same-layer file")
    second = tar([added, marker] if whiteout_last else [marker, added])
    archive, reference, *_ = make_archive(tmp_path, [base, second])
    root = tmp_path / "rootfs"
    root.mkdir(mode=0o755)
    (root / "bin").mkdir(mode=0o755)
    (root / "bin").chmod(0o755)
    (root / "bin/old").write_bytes(b"new same-layer file")
    (root / "bin/old").chmod(0o644)
    if not opaque:
        (root / "bin/keep").write_bytes(b"original program\n")
        (root / "bin/keep").chmod(0o644)
    pin = ImageRootfs.prepare(archive, reference=reference, architecture="amd64", root=str(root))
    pin.current()
    assert not list(root.rglob(".wh.*"))


def test_forward_hardlink_virtual_parent_symlink_and_xattrs(tmp_path):
    # Link metadata includes the same inode's extended attributes.
    layers = [
        tar(
            [
                entry("usr", "directory"),
                entry("usr/bin", "directory"),
                entry("bin", "symlink", "usr/bin"),
                entry(
                    "bin/alias",
                    "hardlink",
                    "usr/bin/program",
                    pax={"SCHILY.xattr.user.approved": "original"},
                ),
                entry("usr/bin/program", pax={"SCHILY.xattr.user.approved": "original"}),
            ]
        )
    ]
    archive, reference, *_ = make_archive(tmp_path, layers)
    root = tmp_path / "rootfs"
    (root / "usr/bin").mkdir(parents=True, mode=0o755)
    root.chmod(0o755)
    (root / "usr").chmod(0o755)
    (root / "usr/bin").chmod(0o755)
    (root / "bin").symlink_to("usr/bin")
    (root / "usr/bin/program").write_bytes(b"original program\n")
    (root / "usr/bin/program").chmod(0o644)
    os.setxattr(root / "usr/bin/program", "user.approved", b"original")
    os.link(root / "usr/bin/program", root / "usr/bin/alias")
    ImageRootfs.prepare(
        archive, reference=reference, architecture="amd64", root=str(root)
    ).current()


@pytest.mark.parametrize(
    "change", ["profile", "extra", "missing", "root", "bool-inode", "writable-root"]
)
def test_closed_original_record_is_not_a_caller_rootfs_override(prepared, change):
    record = deepcopy(prepared[0].record())
    if change == "profile":
        record["profile"] = "other"
    elif change == "extra":
        record["verified"] = True
    elif change == "missing":
        record.pop("tree_sha256")
    elif change == "root":
        record["root"] = "../rootfs"
    elif change == "bool-inode":
        record["inode"] = True
    else:
        record["mode"] |= 0o022
    with pytest.raises(RuntimeImageError):
        ImageRootfs.from_record(record)


def test_actual_file_read_race_is_rejected(prepared, monkeypatch, tmp_path):
    pin, _ = prepared
    original = image.hashed
    changed = [False]

    def racing(source, *, maximum):
        result = original(source, maximum=maximum)
        if not changed[0]:
            changed[0] = True
            (tmp_path / "rootfs/bin/program").write_bytes(b"changed after read")
        return result

    monkeypatch.setattr(image, "hashed", racing)
    with pytest.raises(RuntimeImageError):
        pin.current()


def test_expansion_and_entry_limits_are_enforced(tmp_path, monkeypatch):
    archive, reference, *_ = make_archive(tmp_path)
    monkeypatch.setattr(image, "MAX_EXPANDED", 512)
    with pytest.raises(RuntimeImageError):
        image.archive_tree(archive, reference, "amd64")
    monkeypatch.setattr(image, "MAX_EXPANDED", 128 * 1024**3)
    monkeypatch.setattr(image, "MAX_ENTRIES", 2)
    with pytest.raises(RuntimeImageError):
        image.archive_tree(archive, reference, "amd64")


def test_identical_bytes_from_another_root_cannot_rebase_original_inode(prepared, tmp_path):
    pin, _ = prepared
    (tmp_path / "rootfs").rename(tmp_path / "old")
    rootfs(tmp_path)
    with pytest.raises(RuntimeImageError):
        pin.current()
    # A new dataclass is not an authorization or a signed original custody.
    assert replace(pin, inode=os.stat(tmp_path / "rootfs").st_ino).record() != pin.record()


@pytest.mark.parametrize(
    "change", ["duplicate", "other-os", "other-arch", "features", "variant", "nested", "media-lie"]
)
def test_index_selection_requires_exact_supported_platform(tmp_path, change):
    def mutate(body):
        selected = body["manifests"][0]
        if change == "duplicate":
            body["manifests"].append(deepcopy(selected))
        elif change == "other-os":
            selected["platform"]["os"] = "windows"
        elif change == "other-arch":
            selected["platform"]["architecture"] = "arm64"
        elif change == "features":
            selected["platform"]["os.features"] = ["unapproved"]
        elif change == "variant":
            selected["platform"]["variant"] = "unapproved"
        elif change == "nested":
            selected["mediaType"] = INDEX
        else:
            body["mediaType"] = MANIFEST

    archive, reference, *_ = make_archive(tmp_path, multi=True, index_mutate=mutate)
    with pytest.raises(RuntimeImageError):
        image.archive_tree(archive, reference, "amd64")


@pytest.mark.parametrize("change", ["duplicate", "symlink", "escape", "duplicate-json"])
def test_outer_archive_and_json_are_not_a_mutable_filename_authority(tmp_path, change):
    extras = []
    if change == "duplicate":
        extras = [entry("oci-layout", content=b"{}")]
    elif change == "symlink":
        extras = [entry("unexpected", "symlink", "/etc/shadow")]
    elif change == "escape":
        extras = [entry("../outside", content=b"other")]

    def mutate(m, c, bodies, add):
        if change == "duplicate-json":
            m["config"] = add(
                b'{"architecture":"amd64","architecture":"arm64","os":"linux"}', CONFIG
            )

    archive, reference, *_ = make_archive(tmp_path, extras=extras, mutate=mutate)
    with pytest.raises(RuntimeImageError):
        image.archive_tree(archive, reference, "amd64")


def test_binary_xattr_is_checked_as_bytes_not_annotation(tmp_path):
    value = b"\x00\x01\x80\xff"
    archive, reference, *_ = make_archive(
        tmp_path,
        [
            tar(
                [
                    entry(
                        "program",
                        pax={"SCHILY.xattr.user.binary": value.decode("utf-8", "surrogateescape")},
                    )
                ]
            )
        ],
    )
    root = tmp_path / "rootfs"
    root.mkdir(mode=0o755)
    path = root / "program"
    path.write_bytes(b"original program\n")
    path.chmod(0o644)
    os.setxattr(path, "user.binary", value)
    pin = ImageRootfs.prepare(archive, reference=reference, architecture="amd64", root=str(root))
    pin.current()
    os.setxattr(path, "user.binary", value[:-1])
    with pytest.raises(RuntimeImageError):
        pin.current()
