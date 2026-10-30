"""Local synthetic archives and real files, NOT native/GPU/cluster evidence."""

import errno
import hashlib
import json
import os
import subprocess
import sys
import threading
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from types import SimpleNamespace

import pytest
from gpu_platform_agent import runtime_image as image
from gpu_platform_agent import runtime_image_prepare as prepare
from test_runtime_image import entry, make_archive, tar


def run(path, reference, tmp_path, **kwargs):
    return prepare.prepare_image(
        path,
        reference=reference,
        architecture=kwargs.pop("architecture", "amd64"),
        parent=str(tmp_path),
        name=kwargs.pop("name", "rootfs"),
        max_regular_bytes=kwargs.pop("max_regular_bytes", 1024**2),
        max_entries=kwargs.pop("max_entries", 1000),
        **kwargs,
    )


@pytest.mark.parametrize("architecture", ["amd64", "arm64"])
@pytest.mark.parametrize("multi", [False, True])
@pytest.mark.parametrize("zipped", [False, True])
def test_final_root_uses_original_full_verifier_and_original_image(
    tmp_path, architecture, multi, zipped
):
    path, reference, *_ = make_archive(
        tmp_path, architecture=architecture, multi=multi, zipped=zipped
    )
    before = hashlib.sha256(Path(path).read_bytes()).hexdigest()
    result = run(path, reference, tmp_path, architecture=architecture)
    assert os.stat(result.root).st_mode & 0o777 == 0o755
    assert tmp_path.stat().st_mode & 0o777 == 0o700
    assert result == image.ImageRootfs.prepare(
        path, reference=reference, architecture=architecture, root=result.root
    )
    assert result.reference == reference
    assert (Path(result.root) / "bin/program").read_bytes() == b"original program\n"
    assert (
        os.stat(Path(result.root) / "bin/program").st_ino
        == os.stat(Path(result.root) / "bin/alias").st_ino
    )
    assert os.readlink(Path(result.root) / "command") == "/bin/program"
    assert hashlib.sha256(Path(path).read_bytes()).hexdigest() == before


@pytest.mark.parametrize("zipped", [False, True])
def test_76_layers_write_only_final_unique_inode_not_cumulative_copies(
    tmp_path, monkeypatch, zipped
):
    layers = [tar([entry("dir", "directory"), entry("dir/old", content=b"x" * 32768)])]
    layers += [tar([entry("dir/final", content=(str(i) + "!").encode())]) for i in range(74)]
    layers.append(tar([entry("dir/.wh.old", content=b""), entry("alias", "hardlink", "dir/final")]))
    path, reference, *_ = make_archive(tmp_path, layers, zipped=zipped)
    copies, original = [], os.posix_fallocate

    def allocate(fd, at, size):
        copies.append(size)
        return original(fd, at, size)

    monkeypatch.setattr(os, "posix_fallocate", allocate)
    result = run(path, reference, tmp_path, max_regular_bytes=4096, max_entries=3)
    assert copies == [3]
    assert not (Path(result.root) / "dir/old").exists()
    assert (Path(result.root) / "alias").read_bytes() == b"73!"
    result.current()


@pytest.mark.parametrize("zipped", [False, True])
def test_whiteouts_opaque_virtual_symlinks_forward_links_and_overwrites(tmp_path, zipped):
    layers = [
        tar([entry("real", "directory"), entry("real/old"), entry("via", "symlink", "/real")]),
        tar(
            [
                entry("via/new", content=b"new"),
                entry("via/.wh..wh..opq", content=b""),
                entry("forward", "hardlink", "later"),
                entry("later", content=b"later"),
            ]
        ),
        tar([entry("real/new", content=b"last")]),
    ]
    path, reference, *_ = make_archive(tmp_path, layers, zipped=zipped)
    result = run(path, reference, tmp_path)
    assert sorted(p.name for p in (Path(result.root) / "real").iterdir()) == ["new"]
    assert (Path(result.root) / "real/new").read_bytes() == b"last"
    assert (Path(result.root) / "forward").read_bytes() == b"later"
    result.current()


def test_equal_content_separate_files_do_not_become_hardlinks(tmp_path):
    path, reference, *_ = make_archive(tmp_path, [tar([entry("a"), entry("b")])])
    result = run(path, reference, tmp_path)
    assert os.stat(Path(result.root) / "a").st_ino != os.stat(Path(result.root) / "b").st_ino


@pytest.mark.parametrize("zipped", [False, True])
def test_large_chunked_file_zero_file_and_obsolete_data_need_no_layer_scratch(
    tmp_path, monkeypatch, zipped
):
    content = b"0123456789abcdef" * (image.CHUNK // 8)
    path, reference, *_ = make_archive(
        tmp_path,
        [
            tar(
                [
                    entry("obsolete", content=b"discard" * image.CHUNK),
                    entry("program", content=content),
                    entry("empty", content=b""),
                ]
            ),
            tar([entry(".wh.obsolete", content=b"")]),
        ],
        zipped=zipped,
    )
    import tempfile

    def denied(*_a, **_k):
        pytest.fail("unexpected decoded layer or cumulative snapshot scratch")

    monkeypatch.setattr(tempfile, "TemporaryFile", denied)
    monkeypatch.setattr(tempfile, "NamedTemporaryFile", denied)
    result = run(path, reference, tmp_path, max_regular_bytes=len(content), max_entries=2)
    assert sorted(p.name for p in Path(result.root).iterdir()) == ["empty", "program"]
    assert (Path(result.root) / "program").read_bytes() == content
    assert (Path(result.root) / "empty").read_bytes() == b""
    result.current()


def test_completed_artifact_can_only_be_reverified_by_existing_verifier_after_restart(tmp_path):
    path, reference, *_ = make_archive(tmp_path)
    result = run(path, reference, tmp_path)
    code = """import json,sys
from gpu_platform_agent.runtime_image import ImageRootfs
r=ImageRootfs.prepare(sys.argv[1],reference=sys.argv[2],architecture='amd64',root=sys.argv[3]);r.current();print(json.dumps(r.record()))
"""
    child = subprocess.run(
        [sys.executable, "-I", "-B", "-c", code, path, reference, result.root],
        capture_output=True,
        timeout=20,
    )
    assert child.returncode == 0, child.stderr
    assert json.loads(child.stdout) == result.record()
    with pytest.raises(prepare.ImagePreparationError):
        run(path, reference, tmp_path)


def test_zero_write_corrupt_data_and_external_hardlink_cannot_become_success(tmp_path, monkeypatch):
    path, reference, *_ = make_archive(tmp_path)
    original = prepare._materialize

    def changed(*args):
        original(*args)
        os.link(tmp_path / "rootfs/bin/program", tmp_path / "external-writer")

    monkeypatch.setattr(prepare, "_materialize", changed)
    with pytest.raises(prepare.ImagePreparationError):
        run(path, reference, tmp_path)


def test_changed_file_bytes_during_second_read_are_rejected_by_original_file_hash(
    tmp_path, monkeypatch
):
    path, reference, *_ = make_archive(tmp_path, zipped=False)
    original = prepare._Slice.read

    def changed(self, amount=-1):
        raw = original(self, amount)
        return b"X" + raw[1:] if raw else raw

    monkeypatch.setattr(prepare._Slice, "read", changed)
    with pytest.raises(prepare.ImagePreparationError):
        run(path, reference, tmp_path)


def test_image_change_after_success_still_rejected_by_existing_current_check(tmp_path):
    path, reference, *_ = make_archive(tmp_path)
    result = run(path, reference, tmp_path)
    (Path(result.root) / "bin/program").write_bytes(b"different")
    with pytest.raises(image.RuntimeImageError):
        result.current()


def test_hardlink_survives_deletion_of_original_name(tmp_path):
    path, reference, *_ = make_archive(
        tmp_path,
        [
            tar([entry("a"), entry("b", "hardlink", "a")]),
            tar([entry(".wh.a", content=b"")]),
        ],
    )
    result = run(path, reference, tmp_path)
    assert (Path(result.root) / "b").read_bytes() == b"original program\n"
    assert not (Path(result.root) / "a").exists()


def test_mode_and_xattrs_are_checked_by_original_actual_rootfs_verifier(tmp_path):
    path, reference, *_ = make_archive(
        tmp_path,
        [
            tar(
                [
                    entry(
                        "dir",
                        "directory",
                        mode=0o750,
                        pax={"SCHILY.xattr.user.origin": "directory"},
                    ),
                    entry("dir/bin", mode=0o6750, pax={"SCHILY.xattr.user.origin": "program"}),
                ]
            )
        ],
    )
    result = run(path, reference, tmp_path)
    assert os.stat(Path(result.root) / "dir/bin").st_mode & 0o7777 == 0o6750
    assert os.getxattr(Path(result.root) / "dir/bin", "user.origin") == b"program"
    result.current()


@pytest.mark.parametrize("zipped", [False, True])
def test_original_mtime_preserves_pyc_semantics_and_symlink_and_directory_times(tmp_path, zipped):
    stamp = 1700000000123456789
    pax = {"mtime": "1700000000.123456789"}
    path, reference, *_ = make_archive(
        tmp_path,
        [
            tar(
                [
                    entry("dir", "directory", pax=pax),
                    entry("dir/file", pax=pax),
                    entry("alias", "hardlink", "dir/file", pax=pax),
                    entry("link", "symlink", "/dir/file", pax=pax),
                ]
            )
        ],
        zipped=zipped,
    )
    result = run(path, reference, tmp_path)
    assert all(
        os.lstat(Path(result.root) / n).st_mtime_ns == stamp
        for n in ("dir", "dir/file", "alias", "link")
    )
    result.current()


@pytest.mark.parametrize("stamp", ["NaN", "Infinity", "999999999999999999999"])
def test_unrepresentable_timestamp_never_starts_materialization(tmp_path, stamp):
    path, reference, *_ = make_archive(tmp_path, [tar([entry("file", pax={"mtime": stamp})])])
    with pytest.raises(prepare.ImagePreparationError):
        run(path, reference, tmp_path)
    assert not (tmp_path / "rootfs").exists()


def test_hardlink_paths_do_not_require_separate_free_inodes(tmp_path, monkeypatch):
    path, reference, *_ = make_archive(tmp_path)
    # One directory, one symlink, one regular inode plus the root. The two
    # regular names are hardlinks, not two inode reservations.
    monkeypatch.setattr(
        os, "fstatvfs", lambda _fd: SimpleNamespace(f_frsize=4096, f_bavail=1000, f_favail=4)
    )
    run(path, reference, tmp_path).current()


@pytest.mark.parametrize(
    "name", ["", ".", "..", "../escape", "one/two", "/outside", "bad\x00name", "x" * 256]
)
def test_bad_output_name_rejected_before_verification_or_writes(tmp_path, monkeypatch, name):
    monkeypatch.setattr(
        prepare, "_archive_tree", lambda *_a, **_k: pytest.fail("verification started")
    )
    with pytest.raises(prepare.ImagePreparationError):
        run("/missing", "secret", tmp_path, name=name)
    assert list(tmp_path.iterdir()) == []


@pytest.mark.parametrize(
    ("field", "value"),
    [
        ("max_regular_bytes", True),
        ("max_regular_bytes", -1),
        ("max_regular_bytes", 128 * 1024**3 + 1),
        ("max_regular_bytes", "1"),
        ("max_entries", False),
        ("max_entries", 0),
        ("max_entries", 1000001),
    ],
)
def test_bad_budget_rejected_before_writes(tmp_path, field, value):
    with pytest.raises(prepare.ImagePreparationError):
        run("/missing", "secret", tmp_path, **{field: value})
    assert list(tmp_path.iterdir()) == []


@pytest.mark.parametrize(
    ("field", "value"), [("max_regular_bytes", 0), ("max_regular_bytes", 4095), ("max_entries", 3)]
)
def test_verified_plan_exceeding_explicit_limit_creates_nothing(tmp_path, field, value):
    path, reference, *_ = make_archive(tmp_path)
    before = set(tmp_path.iterdir())
    with pytest.raises(prepare.ImagePreparationError):
        run(path, reference, tmp_path, **{field: value})
    assert set(tmp_path.iterdir()) == before


@pytest.mark.parametrize("space", ["bytes", "inodes"])
def test_available_space_is_preflight_not_reservation(tmp_path, monkeypatch, space):
    path, reference, *_ = make_archive(tmp_path)
    monkeypatch.setattr(
        os,
        "fstatvfs",
        lambda _fd: SimpleNamespace(
            f_frsize=4096,
            f_bavail=0 if space == "bytes" else 1000,
            f_favail=0 if space == "inodes" else 1000,
        ),
    )
    with pytest.raises(prepare.ImagePreparationError):
        run(path, reference, tmp_path)
    assert not (tmp_path / "rootfs").exists()


@pytest.mark.parametrize("kind", ["file", "directory", "symlink"])
def test_existing_destination_is_never_adopted_or_overwritten(tmp_path, kind):
    path, reference, *_ = make_archive(tmp_path)
    root = tmp_path / "rootfs"
    if kind == "file":
        root.write_bytes(b"preserve")
    elif kind == "directory":
        root.mkdir()
        (root / "owned").write_bytes(b"preserve")
    else:
        root.symlink_to(tmp_path / "outside")
    before = os.lstat(root)
    with pytest.raises(prepare.ImagePreparationError):
        run(path, reference, tmp_path)
    assert os.lstat(root) == before


@pytest.mark.parametrize("mode", [0o755, 0o770, 0o777])
def test_nonprivate_parent_is_not_chmodded(tmp_path, mode):
    path, reference, *_ = make_archive(tmp_path)
    tmp_path.chmod(mode)
    with pytest.raises(prepare.ImagePreparationError):
        run(path, reference, tmp_path)
    assert tmp_path.stat().st_mode & 0o777 == mode
    assert not (tmp_path / "rootfs").exists()


@pytest.mark.parametrize("mutation", ["hash", "footer", "escape"])
def test_original_archive_rejection_precedes_output_creation(tmp_path, mutation):
    def mutate(m, _config, bodies, add):
        if mutation == "hash":
            m["layers"][0]["digest"] = "sha256:" + "0" * 64
        elif mutation == "footer":
            d = m["layers"][0]
            raw = bytearray(bodies["blobs/sha256/" + d["digest"][7:]])
            raw[-8] ^= 1
            m["layers"][0] = add(bytes(raw), d["mediaType"])

    layers = [tar([entry("../../escape")])] if mutation == "escape" else None
    path, reference, *_ = make_archive(tmp_path, layers, mutate=mutate)
    with pytest.raises(prepare.ImagePreparationError):
        run(path, reference, tmp_path)
    assert not (tmp_path / "rootfs").exists()


def test_partial_writes_are_completed_without_unbounded_reads(tmp_path, monkeypatch):
    path, reference, *_ = make_archive(tmp_path)
    original = os.write
    monkeypatch.setattr(os, "write", lambda fd, raw: original(fd, raw[:3]))
    result = run(path, reference, tmp_path)
    result.current()


@pytest.mark.parametrize("fault", ["ENOSPC", "unsupported", "zero-write", "metadata"])
def test_failed_preparation_retains_private_partial_and_retry_rejects(tmp_path, monkeypatch, fault):
    path, reference, *_ = make_archive(tmp_path)

    def denied(*_a, **_k):
        raise OSError(errno.ENOSPC if fault == "ENOSPC" else errno.EOPNOTSUPP, "secret")

    with monkeypatch.context() as m:
        if fault in {"ENOSPC", "unsupported"}:
            m.setattr(os, "posix_fallocate", denied)
        elif fault == "zero-write":
            m.setattr(os, "write", lambda *_a: 0)
        else:
            m.setattr(prepare, "_metadata", denied)
        with pytest.raises(
            prepare.ImagePreparationError, match="^RuntimeImagePreparationRejected$"
        ):
            run(path, reference, tmp_path)
    assert (tmp_path / "rootfs").stat().st_mode & 0o777 == 0o700
    with pytest.raises(prepare.ImagePreparationError):
        run(path, reference, tmp_path)
    run(path, reference, tmp_path, name="explicit-new-root").current()


@pytest.mark.parametrize("mutation", ["source", "named-archive", "root-name", "root-content"])
def test_effect_time_mutations_are_rejected_not_recaptured(tmp_path, monkeypatch, mutation):
    path, reference, *_ = make_archive(tmp_path)
    original = prepare._materialize

    def changed(fd, destination, layout):
        original(fd, destination, layout)
        if mutation == "source":
            with open(path, "ab") as f:
                f.write(b"drift")
        elif mutation == "named-archive":
            old = Path(path)
            old.rename(old.with_suffix(".before"))
            old.write_bytes(old.with_suffix(".before").read_bytes())
        elif mutation == "root-name":
            (tmp_path / "rootfs").rename(tmp_path / "moved")
            (tmp_path / "rootfs").mkdir(mode=0o700)
        else:
            (tmp_path / "rootfs/bin/program").write_bytes(b"drift")

    monkeypatch.setattr(prepare, "_materialize", changed)
    with pytest.raises(prepare.ImagePreparationError):
        run(path, reference, tmp_path)


def test_root_parent_race_cannot_write_through_inserted_symlink(tmp_path, monkeypatch):
    path, reference, *_ = make_archive(tmp_path)
    outside = tmp_path / "outside"
    outside.mkdir(mode=0o700)
    original = prepare._Destination.parent_of
    calls = []

    def changed(self, path):
        if path == "bin/program" and not calls:
            calls.append(path)
            (tmp_path / "rootfs/bin").rename(tmp_path / "rootfs/original-bin")
            (tmp_path / "rootfs/bin").symlink_to(outside)
        return original(self, path)

    monkeypatch.setattr(prepare._Destination, "parent_of", changed)
    with pytest.raises(prepare.ImagePreparationError):
        run(path, reference, tmp_path)
    assert not list(outside.iterdir())


def test_parallel_writer_is_rejected_by_original_parent_lock(tmp_path, monkeypatch):
    path, reference, *_ = make_archive(tmp_path)
    entered, release = threading.Event(), threading.Event()
    original = prepare._materialize

    def held(*args):
        entered.set()
        assert release.wait(10)
        return original(*args)

    monkeypatch.setattr(prepare, "_materialize", held)
    with ThreadPoolExecutor(max_workers=2) as pool:
        first = pool.submit(run, path, reference, tmp_path)
        try:
            assert entered.wait(10)
            with pytest.raises(prepare.ImagePreparationError):
                run(path, reference, tmp_path, name="other")
            assert not (tmp_path / "other").exists()
        finally:
            release.set()
        first.result().current()


def test_process_crash_retains_partial_and_restart_never_adopts_it(tmp_path):
    path, reference, *_ = make_archive(tmp_path)
    code = """import os,sys
from gpu_platform_agent import runtime_image_prepare as p
def crash(*args): os._exit(23)
p._materialize=crash
p.prepare_image(sys.argv[1],reference=sys.argv[2],architecture='amd64',parent=sys.argv[3],name='rootfs',max_regular_bytes=1048576,max_entries=1000)
"""
    child = subprocess.run(
        [sys.executable, "-I", "-B", "-c", code, path, reference, str(tmp_path)],
        capture_output=True,
        timeout=20,
    )
    assert child.returncode == 23
    assert (tmp_path / "rootfs").is_dir()
    with pytest.raises(prepare.ImagePreparationError):
        run(path, reference, tmp_path)
    run(path, reference, tmp_path, name="new-after-terminal").current()


def test_cli_outputs_existing_rootfs_record_no_native_authority_or_private_input(tmp_path, capsys):
    from scripts.prepare_runtime_image import main

    path, reference, *_ = make_archive(tmp_path)
    main(
        [
            "--archive",
            path,
            "--reference",
            reference,
            "--architecture",
            "amd64",
            "--parent",
            str(tmp_path),
            "--name",
            "rootfs",
            "--max-regular-bytes",
            "1048576",
            "--max-entries",
            "1000",
        ]
    )
    value = json.loads(capsys.readouterr().out)
    assert value["rootfs"]["reference"] == reference
    assert not value["native_snapshot_registered"] and not value["space_reserved"]
    assert not value["allocation_fence_release_accounting_authority"]
    with pytest.raises(SystemExit):
        main(
            [
                "--archive",
                "/secret-credentials",
                "--reference",
                "private-value",
                "--architecture",
                "amd64",
                "--parent",
                str(tmp_path),
                "--name",
                "rootfs",
                "--max-regular-bytes",
                "1048576",
                "--max-entries",
                "1000",
            ]
        )
    output = capsys.readouterr()
    assert output.err == "RuntimeImagePreparationRejected\n" and output.out == ""


def test_slice_has_no_out_of_blob_or_unbounded_reads(tmp_path):
    file = tmp_path / "range"
    file.write_bytes(b"outsideGOODoutside")
    with file.open("rb") as f, prepare._Slice(f.fileno(), 7, 4) as view:
        assert view.read(4) == b"GOOD" and view.read(1) == b""
        view.seek(-4, os.SEEK_END)
        assert view.read(4) == b"GOOD"
        for at in [-1, 5]:
            with pytest.raises(prepare.ImagePreparationError):
                view.seek(at)
        with pytest.raises(prepare.ImagePreparationError):
            view.read()
        with pytest.raises(prepare.ImagePreparationError):
            view.read(image.CHUNK + 1)
