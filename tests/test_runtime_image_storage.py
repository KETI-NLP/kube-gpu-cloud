"""Real local OCI bytes, synthetic layers, no host/runtime/accounting grants."""

import json
import os
import subprocess
import sys
import tempfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import pytest
import test_runtime_image as fixtures
from gpu_platform_agent import runtime_image as module
from gpu_platform_agent.runtime_image import RuntimeImageError, archive_storage


@pytest.mark.parametrize("architecture", ["amd64", "arm64"])
@pytest.mark.parametrize("multi", [False, True])
@pytest.mark.parametrize("zipped", [False, True])
@pytest.mark.parametrize("block_size", [512, 4096, 65536])
def test_report_uses_same_full_verifier_and_explicit_geometry(
    tmp_path, architecture, multi, zipped, block_size
):
    path, ref, selected, manifest, _ = fixtures.make_archive(
        tmp_path, architecture=architecture, multi=multi, zipped=zipped
    )
    result = archive_storage(path, ref, architecture, block_size=block_size)
    assert result["manifest_sha256"] == selected["digest"][7:]
    assert result["config_sha256"] == manifest["config"]["digest"][7:]
    assert (
        result["manifest_sha256"],
        result["config_sha256"],
        result["tree_sha256"],
    ) == module.archive_tree(path, ref, architecture)
    assert result["archive_pin"] == list(module.identity(os.stat(path)))
    assert result["archive_bytes"] == Path(path).stat().st_size
    assert result["block_size"] == block_size and len(result["layers"]) == len(manifest["layers"])
    assert result["native_committed_regular_copy_bytes"] == sum(
        row["regular_copy_bytes"] for row in result["layers"]
    )
    assert (
        result["native_one_active_regular_copy_bytes"] == result["final_tree"]["regular_copy_bytes"]
    )
    assert result["final_tree"] == result["layers"][-1]
    assert (
        result["physical_usage_measured"]
        is result["space_reserved"]
        is result["allocation_fence_release_accounting_authority"]
        is False
    )
    assert set(result["final_tree"]) == set(
        "entries directories symlinks regular_paths regular_inodes regular_payload_bytes regular_copy_bytes".split()
    )


def test_full_copy_estimate_counts_original_hardlinks_once_not_equal_content(tmp_path):
    e = fixtures.entry
    layers = [
        fixtures.tar(
            [
                e("d", "directory"),
                e("d/a", content=b"x" * 4097),
                e("h", "hardlink", "d/a"),
                e("copy", content=b"x" * 4097),
                e("s", "symlink", "d/a"),
            ]
        ),
        fixtures.tar([e("d/.wh.a", content=b""), e("copy", content=b"last")]),
        fixtures.tar([e(".wh..wh..opq", content=b"")]),
    ]
    path, ref, *_ = fixtures.make_archive(tmp_path, layers)
    result = archive_storage(path, ref, "amd64", block_size=4096)
    lower, middle, final = result["layers"]
    assert lower == dict(
        entries=5,
        directories=1,
        symlinks=1,
        regular_paths=3,
        regular_inodes=2,
        regular_payload_bytes=8194,
        regular_copy_bytes=16384,
    )
    assert middle == dict(
        entries=4,
        directories=1,
        symlinks=1,
        regular_paths=2,
        regular_inodes=2,
        regular_payload_bytes=4101,
        regular_copy_bytes=12288,
    )
    assert not any(final.values())
    assert result["native_committed_regular_copy_bytes"] == 28672
    assert result["native_one_active_regular_copy_bytes"] == 0
    assert result["decoded_layer_bytes"] == sum(map(len, layers))
    assert "d/a" not in json.dumps(result)


@pytest.mark.parametrize(
    "bad", [None, True, False, 0, -1, 1, 511, 513, 4095, 1048577, 2**64, "4096", 4096.0]
)
def test_geometry_rejected_before_any_file_or_other_IO(monkeypatch, bad):
    monkeypatch.setattr(module, "opened", lambda *_a, **_k: pytest.fail("IO"))
    with pytest.raises(RuntimeImageError):
        archive_storage("not-opened", "not-opened", "amd64", block_size=bad)


@pytest.mark.parametrize(
    "bad", ["reference", "architecture", "layer-hash", "diffID", "footer", "path"]
)
def test_storage_report_never_weakens_original_image_rejection(tmp_path, bad):
    def change(manifest, config, bodies, add):
        if bad == "layer-hash":
            descriptor = manifest["layers"][0]
            bodies["blobs/sha256/" + descriptor["digest"][7:]] += b"changed"
        elif bad == "diffID":
            config["rootfs"]["diff_ids"][0] = "sha256:" + "f" * 64
            manifest["config"] = add(fixtures.canonical(config), fixtures.CONFIG)
        elif bad == "footer":
            descriptor = manifest["layers"][0]
            raw = bytearray(bodies["blobs/sha256/" + descriptor["digest"][7:]])
            raw[-8] ^= 1
            manifest["layers"][0] = add(bytes(raw), descriptor["mediaType"])

    layers = [fixtures.tar([fixtures.entry("../escape")])] if bad == "path" else None
    path, ref, *_ = fixtures.make_archive(tmp_path, layers, zipped=True, mutate=change)
    if bad == "reference":
        ref = "test@sha256:" + "0" * 64
    with pytest.raises(RuntimeImageError):
        archive_storage(path, ref, "arm64" if bad == "architecture" else "amd64", block_size=4096)


def test_no_writable_scratch_or_extraction_and_no_layer_callback(tmp_path, monkeypatch):
    path, ref, *_ = fixtures.make_archive(tmp_path)
    before = Path(path).read_bytes()
    real_open = os.open

    def readonly(path, flags, *args, **kwargs):
        assert not flags & (os.O_WRONLY | os.O_RDWR | os.O_CREAT | os.O_TRUNC)
        return real_open(path, flags, *args, **kwargs)

    monkeypatch.setattr(module.os, "open", readonly)
    monkeypatch.setattr(tempfile, "TemporaryFile", lambda *_a, **_k: pytest.fail("scratch"))
    monkeypatch.setattr(
        fixtures.tarfile.TarFile, "extractall", lambda *_a, **_k: pytest.fail("extract")
    )
    result = archive_storage(path, ref, "amd64", block_size=4096)
    assert result["space_reserved"] is False and Path(path).read_bytes() == before
    with pytest.raises(TypeError):
        archive_storage(path, ref, "amd64", block_size=4096, provider=lambda *_: True)


def test_original_incarnation_changed_during_layer_metric_is_rejected(tmp_path, monkeypatch):
    path, ref, *_ = fixtures.make_archive(tmp_path)
    real = module._storage_tree

    def change(tree, block_size):
        result = real(tree, block_size)
        with open(path, "ab") as stream:
            stream.write(b"changed")
        return result

    monkeypatch.setattr(module, "_storage_tree", change)
    with pytest.raises(RuntimeImageError):
        archive_storage(path, ref, "amd64", block_size=4096)


def test_named_file_rechecked_after_original_verifier_return(tmp_path, monkeypatch):
    path, ref, *_ = fixtures.make_archive(tmp_path)
    real = module._archive_tree

    def replace_name(*args, **kwargs):
        result = real(*args, **kwargs)
        Path(path).rename(Path(path).with_suffix(".original"))
        Path(path).write_bytes(b"foreign")
        return result

    monkeypatch.setattr(module, "_archive_tree", replace_name)
    with pytest.raises(RuntimeImageError):
        archive_storage(path, ref, "amd64", block_size=4096)


def test_parallel_reports_and_fresh_process_recompute_not_adopt_previous_report(tmp_path):
    path, ref, *_ = fixtures.make_archive(tmp_path)
    with ThreadPoolExecutor(max_workers=8) as pool:
        rows = list(
            pool.map(lambda _: archive_storage(path, ref, "amd64", block_size=4096), range(8))
        )
    assert all(row == rows[0] for row in rows)
    rows[0]["space_reserved"] = True
    assert archive_storage(path, ref, "amd64", block_size=4096)["space_reserved"] is False
    code = "import json,sys;from gpu_platform_agent.runtime_image import archive_storage;print(json.dumps(archive_storage(sys.argv[1],sys.argv[2],'amd64',block_size=4096)))"
    child = subprocess.run(
        [sys.executable, "-B", "-c", code, path, ref], capture_output=True, timeout=15
    )
    assert child.returncode == 0 and json.loads(child.stdout) == rows[1]


def test_cli_failure_does_not_print_private_input(tmp_path):
    script = Path(__file__).resolve().parents[1] / "scripts/inspect_runtime_image_storage.py"
    child = subprocess.run(
        [
            sys.executable,
            "-B",
            str(script),
            "--archive",
            str(tmp_path / "PRIVATE-input"),
            "--reference",
            "PRIVATE-reference",
            "--architecture",
            "amd64",
            "--block-size",
            "4096",
        ],
        capture_output=True,
        timeout=15,
    )
    assert child.returncode == 1 and child.stdout == b""
    assert child.stderr == b"RuntimeImageStorageInspectionRejected\n"
