"""Boot-scoped NEW install, never old receipt/Unknown adoption. Syscalls TEST."""

import copy
import io
import os
from concurrent.futures import ThreadPoolExecutor
from uuid import UUID, uuid4

import pytest
from gpu_platform_agent import runtime_link_mount as m
from test_runtime_link_mount import local as local


def boot(value):
    value["profile"] = m.BOOT_PROFILE
    return m.BOOT_LEAF + UUID(value["scope"]["boot_id"]).hex


def test_new_boot_install_preserves_old_paths_unknown_and_original_receipts(local):
    parent, value, effects = local
    for leaf in (m.LEAF, m.FRESH_LEAF, m.BOOT_LEAF + "a" * 32):
        (parent / leaf).mkdir(mode=0o700)
        (parent / leaf / "retained-Unknown").write_bytes(b"TEST original")
    leaf = boot(value)
    r = m.OriginalRuntimeLinkMount(value).install()
    assert r["profile"] == m.BOOT_PROFILE and r["plan"] == value
    assert m.OriginalRuntimeLinkMount(value).verify(r) == r
    assert (parent / leaf / m.PRIVATE).stat().st_mode == 0o40700
    assert effects == dict(mounts=1, entered=2, restored=2)
    for old in (m.LEAF, m.FRESH_LEAF, m.BOOT_LEAF + "a" * 32):
        assert (parent / old / "retained-Unknown").read_bytes() == b"TEST original"
    assert all(
        r[k] is False
        for k in (
            "allocation_authority_verified",
            "physical_release_verified",
            "settlement_authorized",
        )
    )
    with pytest.raises(m.LinkMountError):
        m.OriginalRuntimeLinkMount(value).install()


def test_boot_name_is_deterministic_not_retry_nonce_or_arbitrary_path(local):
    _, value, _ = local
    leaf = boot(value)
    assert m.output_leaf(value) == m.output_leaf(copy.deepcopy(value)) == leaf
    other = copy.deepcopy(value)
    other["scope"]["boot_id"] = str(uuid4())
    assert m.output_leaf(other) != leaf
    other["leaf"] = "caller-choice"
    with pytest.raises(m.LinkMountError):
        m.output_leaf(other)


@pytest.mark.parametrize("field", ["leaf", "point", "boot", "profile", "parent"])
def test_controller_policy_mutation_before_effect_refused(local, field):
    parent, value, effects = local
    leaf = boot(value)
    c = m.OriginalRuntimeLinkMount(value)
    if field == "leaf":
        c.leaf = m.BOOT_LEAF + "a" * 32
    elif field == "point":
        c.point = m.PARENT + "/caller-path"
    elif field == "boot":
        c.plan["scope"]["boot_id"] = str(uuid4())
    elif field == "profile":
        c.plan["profile"] = m.FRESH_PROFILE
    else:
        c.plan["platform_parent_pin"]["inode"] += 1
    with pytest.raises(m.LinkMountError):
        c.install()
    assert effects["mounts"] == 0 and not (parent / leaf).exists()


def test_actual_other_boot_is_not_a_new_install_permission(local, monkeypatch):
    parent, value, effects = local
    value["profile"] = m.BOOT_PROFILE
    value["scope"]["boot_id"] = str(uuid4())
    with pytest.raises(m.LinkMountError):
        m.OriginalRuntimeLinkMount(value).install()
    assert not list(parent.iterdir()) and effects["mounts"] == 0


def test_competing_instances_and_restart_have_one_consumed_name(local):
    parent, value, effects = local
    leaf = boot(value)

    def run(_):
        try:
            return m.OriginalRuntimeLinkMount(value).install()
        except m.LinkMountError:
            return None

    with ThreadPoolExecutor(max_workers=8) as p:
        results = list(p.map(run, range(32)))
    assert sum(r is not None for r in results) == effects["mounts"] == 1
    assert (parent / leaf / m.PRIVATE).exists()
    with pytest.raises(m.LinkMountError):
        m.OriginalRuntimeLinkMount(value).install()


@pytest.mark.parametrize("when", ["mount", "private", "receipt"])
def test_effect_response_loss_keeps_unknown_no_new_profile_or_retry(local, monkeypatch, when):
    parent, value, effects = local
    leaf = boot(value)
    c = m.OriginalRuntimeLinkMount(value)
    if when == "mount":

        def lost(fd):
            effects["mounts"] += 1
            raise OSError("TEST mount response lost")

        monkeypatch.setattr(m, "_mount", lost)
    elif when == "private":
        mkdir = os.mkdir

        def lost(path, mode=0o777, *, dir_fd=None):
            mkdir(path, mode, dir_fd=dir_fd)
            if path == m.PRIVATE:
                raise OSError("TEST private result lost")

        monkeypatch.setattr(m.os, "mkdir", lost)
    else:
        monkeypatch.setattr(
            c, "verify", lambda _: (_ for _ in ()).throw(OSError("TEST receipt lost"))
        )
    with pytest.raises((m.LinkMountError, OSError)):
        c.install()
    for instance in (c, m.OriginalRuntimeLinkMount(value)):
        with pytest.raises(m.LinkMountError):
            instance.install()
    assert (parent / leaf).exists() and effects["mounts"] == 1


@pytest.mark.parametrize("change", ["boot", "profile", "mount", "private", "authority"])
def test_receipt_cannot_cross_boot_or_substitute_current_mount(local, change):
    _, value, _ = local
    boot(value)
    r = m.OriginalRuntimeLinkMount(value).install()
    if change == "boot":
        r["plan"]["scope"]["boot_id"] = str(uuid4())
    elif change == "profile":
        r["profile"] = m.FRESH_PROFILE
    elif change == "mount":
        r["mount_id"] += 1
    elif change == "private":
        r["private_directory_pin"]["inode"] += 1
    else:
        r["physical_release_verified"] = True
    with pytest.raises(m.LinkMountError):
        m.OriginalRuntimeLinkMount(value).verify(r)


@pytest.mark.parametrize("suffix", ["", "a" * 31, "A" * 32, "a" * 32 + "/child", "../outside"])
def test_mountinfo_closed_boot_point_cannot_widen_to_arbitrary_path(monkeypatch, suffix):
    monkeypatch.setattr("builtins.open", lambda *_: pytest.fail("invalid path read mountinfo"))
    with pytest.raises(m.LinkMountError):
        m._mount_record(m.PARENT + "/" + m.BOOT_LEAF + suffix)


def test_exact_new_boot_mountinfo_no_duplicate_non_bpf_or_missing_flags(monkeypatch):
    point = m.PARENT + "/" + m.BOOT_LEAF + "a" * 32
    good = f"123 4 0:42 / {point} rw,nosuid,nodev,noexec - bpf bpf rw\n"
    for raw, ok in [
        (good, True),
        (good + good, False),
        (good.replace(" - bpf ", " - ext4 "), False),
        (good.replace("nosuid,", ""), False),
    ]:
        monkeypatch.setattr("builtins.open", lambda *_, raw=raw: io.StringIO(raw))
        if ok:
            assert m._mount_record(point) == 123
        else:
            with pytest.raises(m.LinkMountError):
                m._mount_record(point)
