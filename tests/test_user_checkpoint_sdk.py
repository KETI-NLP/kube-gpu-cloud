"""Real local filesystem checkpoint safety; no torch, GPU or opaque payload decoding."""

import copy
import io
import os
from uuid import uuid4

import pytest
from gpu_platform_sdk.user_checkpoint import (
    Store,
    canonical,
    digest,
    receipt,
    restore,
    save,
    validate_manifest,
    validate_pair,
)
from gpu_platform_sdk.user_reporting import Reporter


def environment(monkeypatch, root, attempt, rank, pod, storage):
    for name, value in {
        "GPU_PLATFORM_CHECKPOINT_PROFILE": "user-checkpoint-v1",
        "GPU_PLATFORM_CHECKPOINT_ROOT": str(root),
        "GPU_PLATFORM_ATTEMPT_ID": attempt,
        "GPU_PLATFORM_NODE_RANK": str(rank),
        "GPU_PLATFORM_POD_UID": pod,
        "GPU_PLATFORM_CHECKPOINT_STORAGE_ID": storage,
        "LOCAL_RANK": "0",
    }.items():
        monkeypatch.setenv(name, value)


@pytest.fixture
def artifact(tmp_path, monkeypatch):
    attempt, pod, storage = (str(uuid4()) for _ in range(3))
    root = tmp_path / "volume"
    root.mkdir()
    environment(monkeypatch, root, attempt, 0, pod, storage)
    reporter = Reporter(attempt, 0, pod, stream=io.StringIO())
    report = reporter.report(4, 20, phase="custom")
    stream = io.StringIO()
    manifest = save(b"opaque user data", "custom-v7", report, stream=stream)
    assert receipt(stream.getvalue()) == manifest
    monkeypatch.setenv("GPU_PLATFORM_RESTORE_MANIFEST", canonical(manifest).decode())
    monkeypatch.setenv("GPU_PLATFORM_RESTORE_SHA256", digest(manifest))
    return root, manifest, report


def test_checkpoint_save_reopen_restore_is_opaque_and_immutable(artifact):
    root, manifest, report = artifact
    assert restore("custom-v7") == b"opaque user data"
    assert save(b"opaque user data", "custom-v7", report, stream=io.StringIO()) == manifest
    with pytest.raises(ValueError, match="conflict"):
        save(b"changed data", "custom-v7", report, stream=io.StringIO())
    with Store(root, manifest["attempt_id"], 0) as store:
        assert store.verify(manifest) == b"opaque user data"
    with pytest.raises(ValueError, match="compatibility"):
        restore("custom-v8")


@pytest.mark.parametrize(
    "fault",
    [
        "bytes",
        "size",
        "symlink",
        "hardlink",
        "fifo",
        "missing-marker",
        "marker-changed",
        "directory-replaced",
        "ancestor-symlink",
    ],
)
def test_restore_rejects_unverified_paths_and_bytes(artifact, tmp_path, fault):
    root, m, _ = artifact
    path = root / m["attempt_id"] / "rank-0"
    artifact_path = path / "state.bin"
    if fault == "bytes":
        artifact_path.write_bytes(b"opaque user DATA")
    elif fault == "size":
        artifact_path.write_bytes(b"x")
    elif fault in ("symlink", "hardlink", "fifo"):
        artifact_path.unlink()
        source = tmp_path / "outside"
        source.write_bytes(b"opaque user data")
        if fault == "symlink":
            artifact_path.symlink_to(source)
        elif fault == "hardlink":
            os.link(source, artifact_path)
        else:
            os.mkfifo(artifact_path)
    elif fault == "missing-marker":
        (path / "manifest.json").unlink()
    elif fault == "marker-changed":
        (path / "manifest.json").write_text("{}")
    elif fault == "ancestor-symlink":
        moved = tmp_path / "moved"
        root.rename(moved)
        root.symlink_to(moved, target_is_directory=True)
    else:
        with Store(root, m["attempt_id"], 0) as store:
            path.rename(path.with_name("old-rank"))
            path.mkdir()
            with pytest.raises(ValueError, match="replaced"):
                store.verify(m)
        return
    with pytest.raises((ValueError, OSError)):
        restore("custom-v7")


@pytest.mark.parametrize(
    "field,value",
    [
        ("rank", True),
        ("rank", 2),
        ("report_seq", 0),
        ("storage_id", "wrong"),
        ("storage_id", {}),
        ("pod_uid", 3),
        ("attempt_id", None),
        ("compatibility", "../file"),
        ("artifact", {"file": "../state.bin", "size": 1, "sha256": "a" * 64}),
        ("progress", {}),
    ],
)
def test_manifest_wire_is_bounded_and_rank_bound(artifact, field, value):
    _, m, _ = artifact
    with pytest.raises((ValueError, TypeError, KeyError)):
        validate_manifest({**m, field: value})


def test_partial_publication_has_no_commit_and_does_not_overwrite(tmp_path):
    root = tmp_path / "volume"
    root.mkdir()
    attempt = str(uuid4())
    with Store(root, attempt, 0, create=True) as store:
        store.publish("state.bin", b"partial-stage")
        with pytest.raises(FileNotFoundError):
            store.read("manifest.json", 8192)
        with pytest.raises(ValueError):
            store.publish("../escaped", b"bytes")
        assert store.read("state.bin", 100) == b"partial-stage"


def test_pair_rejects_missing_foreign_or_different_progress(artifact):
    _, m, _ = artifact
    with pytest.raises(ValueError):
        validate_pair([m])
    other = copy.deepcopy(m)
    other["rank"] = 1
    with pytest.raises(ValueError):
        validate_pair([m, other])


def test_repeated_identical_receipts_replay_but_conflicting_receipts_fail(artifact):
    _, manifest, report = artifact
    stream = io.StringIO()
    for _ in range(2):
        save(b"opaque user data", "custom-v7", report, stream=stream)
    assert receipt(stream.getvalue()) == manifest
    from gpu_platform_sdk.user_checkpoint import MARKER

    changed = copy.deepcopy(manifest)
    changed["artifact"]["sha256"] = "a" * 64
    with pytest.raises(ValueError, match="conflicting"):
        receipt(stream.getvalue() + MARKER + canonical(changed).decode())
    with pytest.raises(ValueError):
        receipt((MARKER + canonical(manifest).decode() + "\n") * 65)
