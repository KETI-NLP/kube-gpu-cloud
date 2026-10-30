"""Synthetic original metadata + actual local filesystem; never GPU authority."""

import copy
import os
from types import SimpleNamespace

import pytest
from gpu_platform_agent import runtime_image as image
from gpu_platform_agent import runtime_image_prepare as prepare
from gpu_platform_agent import runtime_sandbox_current as current
from test_runtime_image import make_archive


def node(**changes):
    return (
        dict(type="file", uid=os.getuid(), gid=os.getgid(), mode=0o644, xattrs={}, size=1, **{})
        | changes
    )


@pytest.mark.parametrize(
    "changes,mask",
    [
        ({}, 0),
        ({"uid": 42}, (1 << 0) | (1 << 1) | (1 << 3)),
        ({"gid": 424242}, 1 << 0),
        ({"gid": 424242, "mode": 0o2644}, (1 << 0) | (1 << 4)),
        ({"mode": 0}, 1 << 1),
        ({"type": "directory", "mode": 0o400}, 1 << 1),
        ({"type": "symlink", "mode": 0o777}, 0),
        ({"xattrs": {"security.capability": "00"}}, 1 << 31),
        ({"xattrs": {"trusted.overlay.test": "00"}}, 1 << 21),
        ({"xattrs": {"user.test": "00"}}, 0),
    ],
)
def test_requirements_derive_original_metadata_not_caller_mask(changes, mask):
    assert prepare.metadata_requirements({"file": node(**changes)}) == mask


@pytest.mark.parametrize("bit", [0, 1, 3, 4, 31])
@pytest.mark.parametrize("field", [0, 1, 2])
def test_each_required_E_P_B_bit_missing_is_denied(monkeypatch, bit, field):
    original = node(uid=42, gid=424242, mode=0o2644, xattrs={"security.capability": "00"})
    required = sum(1 << b for b in (0, 1, 3, 4, 31))
    values = [required] * 3
    values[field] &= ~(1 << bit)
    monkeypatch.setattr(current, "capabilities", lambda: values)
    with pytest.raises(prepare.ImagePreparationError):
        prepare.validate_metadata_access({"original": original})


def test_recheck_observes_revocation_and_does_not_remap_original(monkeypatch):
    tree = {"original": node(uid=42)}
    before = copy.deepcopy(tree)
    values = [11] * 3
    monkeypatch.setattr(current, "capabilities", lambda: values)
    assert prepare.validate_metadata_access(tree) == 11  # TEST seam, no privilege grant
    values[0] = 0
    with pytest.raises(prepare.ImagePreparationError):
        prepare.validate_metadata_access(tree)
    assert tree == before


def layout(tmp_path):
    path, ref, *_ = make_archive(tmp_path)
    return image._archive_tree(path, ref, "amd64", preparation=True)[4]


def fs(bytes=2**40, inodes=2**30):
    return SimpleNamespace(f_frsize=4096, f_bavail=bytes // 4096, f_favail=inodes)


def test_total_base_active_new_archive_extras_headroom_and_no_double_count(tmp_path):
    value = layout(tmp_path)
    policy = prepare.cache_storage_policy(None, 1)
    policy.update(
        active_copies=[2],
        archive_copies_to_write=[1],
        additional_bytes=123456,
        additional_inodes=45,
    )
    before = copy.deepcopy(policy)
    plan = prepare.cache_storage_preflight([value], fs(), policy)
    row = plan["images"][0]
    assert row["copies_remaining"] == 3
    assert (
        row["bytes"]
        == (row["base_regular_bytes"] + row["base_metadata_allowance"]) * 3
        + row["new_archive_bytes"]
    )
    assert row["new_archive_bytes"] == (value["archive_pin"][5] + 4095) // 4096 * 4096
    assert plan["planned_bytes"] == row["bytes"] + 123456 + policy["headroom_bytes"]
    residual = prepare.cache_storage_preflight([value], fs(), policy, prepared=1)
    assert (
        residual["planned_bytes"]
        == plan["planned_bytes"] - row["base_regular_bytes"] - row["base_metadata_allowance"]
    )
    assert (
        policy == before
        and not plan["capacity_reserved"]
        and not plan["admission_or_accounting_authority"]
    )


@pytest.mark.parametrize("resource", ["bytes", "inodes"])
def test_individually_fits_but_batch_total_does_not(tmp_path, resource):
    value = layout(tmp_path)
    one = prepare.cache_storage_preflight([value], fs(), None)
    two = prepare.cache_storage_preflight([value, value], fs(), None)
    assert two["planned_bytes"] > one["planned_bytes"]
    observed = (
        fs(bytes=one["planned_bytes"] + 4096)
        if resource == "bytes"
        else fs(inodes=one["planned_inodes"])
    )
    prepare.cache_storage_preflight([value], observed, None)
    with pytest.raises(prepare.ImagePreparationError):
        prepare.cache_storage_preflight([value, value], observed, None)


@pytest.mark.parametrize(
    "fault",
    ["unknown", "zero-active", "bool-active", "missing", "negative", "headroom", "inodes", "count"],
)
def test_closed_policy_rejects_bad_or_weakened_budget(fault):
    policy = prepare.cache_storage_policy(None, 1)
    if fault == "unknown":
        policy["reserve_GPU"] = True
    elif fault == "zero-active":
        policy["active_copies"] = [0]
    elif fault == "bool-active":
        policy["active_copies"] = [True]
    elif fault == "missing":
        policy.pop("additional_bytes")
    elif fault == "negative":
        policy["additional_bytes"] = -1
    elif fault == "headroom":
        policy["headroom_bytes"] = 0
    elif fault == "inodes":
        policy["headroom_inodes"] = 0
    else:
        policy["archive_copies_to_write"] = []
    with pytest.raises(prepare.ImagePreparationError):
        prepare.cache_storage_policy(policy, 1)


def test_foreign_ownership_denied_before_any_rootfs_write(tmp_path, monkeypatch):
    archive = tmp_path / "archive"
    archive.mkdir(mode=0o700)
    path, ref, *_ = make_archive(archive)
    original = prepare._archive_tree

    def foreign(*args, **kwargs):
        result = original(*args, **kwargs)
        next(iter(result[4]["tree"].values()))["uid"] = 42  # TEST original metadata seam only
        return result

    monkeypatch.setattr(prepare, "_archive_tree", foreign)
    monkeypatch.setattr(current, "capabilities", lambda: (0, 0, 0))
    with pytest.raises(prepare.ImagePreparationError):
        prepare.prepare_image(
            path,
            reference=ref,
            architecture="amd64",
            parent=str(tmp_path),
            name="rootfs",
            max_regular_bytes=1024**2,
            max_entries=1000,
        )
    assert set(tmp_path.iterdir()) == {archive}


def test_hardlinks_count_one_inode_not_one_path(tmp_path):
    value = layout(tmp_path)
    stats = image._storage_tree(value["tree"], 4096)
    assert stats["regular_paths"] > stats["regular_inodes"]
    result = prepare.cache_storage_preflight([value], fs(), None)
    assert result["images"][0]["inodes"] == 2 * (
        stats["directories"] + stats["regular_inodes"] + stats["symlinks"] + 1
    )


def test_aggregate_capacity_failure_has_no_cache_or_staging_effect(tmp_path, monkeypatch):
    from gpu_platform_agent import runtime_image_cache as cache

    source_dir = tmp_path / "source"
    source_dir.mkdir(mode=0o700)
    path, ref, *_ = make_archive(source_dir)
    root, stage = tmp_path / "cache", tmp_path / "stage"
    root.mkdir(mode=0o700)
    stage.mkdir(mode=0o700)
    from contextlib import nullcontext

    monkeypatch.setattr(cache, "sealed_binary", lambda *_: nullcontext())  # TEST ELF seam; no exec
    monkeypatch.setattr(cache.os, "fstatvfs", lambda _: fs(bytes=4096, inodes=4096))
    with pytest.raises(cache.ImageCacheError):
        with cache.opened(str(root), directory=True) as fd:
            cache.prepare_cache(
                [dict(archive=path, reference=ref, architecture="amd64")],
                root=str(root),
                expected_root_pin=cache.pin(fd),
                stage=str(stage),
                helper="TEST-not-executed",
                helper_sha256="0" * 64,
                max_regular_bytes=1024**2,
                max_entries=1000,
            )
    assert not list(root.iterdir()) and not list(stage.iterdir())


@pytest.mark.parametrize("resource", ["bytes", "inodes"])
def test_capacity_drop_before_second_image_preserves_first_without_cache_commit(
    tmp_path, monkeypatch, resource
):
    from contextlib import nullcontext

    from gpu_platform_agent import runtime_image_cache as cache

    sources = []
    for name in ("one", "two"):
        at = tmp_path / name
        at.mkdir(mode=0o700)
        path, reference, *_ = make_archive(at)
        sources.append(dict(archive=path, reference=reference, architecture="amd64"))
    root, stage = tmp_path / "cache", tmp_path / "stage"
    root.mkdir(mode=0o700)
    stage.mkdir(mode=0o700)
    original_fs = os.fstatvfs

    def observed(fd):
        if list(stage.iterdir()):
            return fs(bytes=0) if resource == "bytes" else fs(inodes=0)
        return original_fs(fd)

    monkeypatch.setattr(cache, "sealed_binary", lambda *_: nullcontext())
    monkeypatch.setattr(cache.os, "fstatvfs", observed)
    with pytest.raises(cache.ImageCacheError):
        with cache.opened(str(root), directory=True) as fd:
            cache.prepare_cache(
                sources,
                root=str(root),
                expected_root_pin=cache.pin(fd),
                stage=str(stage),
                helper="TEST-not-executed",
                helper_sha256="0" * 64,
                max_regular_bytes=1024**2,
                max_entries=1000,
            )
    assert not list(root.iterdir())
    children = list(stage.iterdir())
    assert (
        len(children) == 1 and (children[0] / "bin/program").read_bytes() == b"original program\n"
    )
