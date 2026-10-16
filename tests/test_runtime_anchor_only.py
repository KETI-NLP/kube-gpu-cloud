"""Real local directory FDs with explicit TEST cgroup2/process ports.

No actual cgroup mutation, original host custody, GPU/fence or physical return.
"""

import os
from dataclasses import replace
from types import SimpleNamespace

import pytest
from gpu_platform_agent import runtime_kernel_end as end
from gpu_platform_agent.runtime_cri_peer import KernelProcessHandle, ShimIdentity
from gpu_platform_agent.runtime_sandbox_kernel import CgroupHandle, CgroupIdentity


@pytest.fixture
def member(tmp_path, monkeypatch):
    root = tmp_path / "anchor"
    root.mkdir(mode=0o700)
    child = root / "empty-child"
    child.mkdir(mode=0o700)
    pid = os.getpid()
    for name in ("cgroup.procs", "cgroup.threads"):
        (root / name).write_text(f"{pid}\n")
    (child / "cgroup.events").write_text("populated 0\nfrozen 0\n")
    descriptor = os.open(root, os.O_RDONLY | os.O_DIRECTORY | os.O_CLOEXEC)

    def identity(fd):
        info = os.fstat(fd)
        # TEST kernfs/superblock/root-ownership port, not a host cgroup.
        return CgroupIdentity(info.st_dev, info.st_ino, 0, 0, info.st_mode)

    monkeypatch.setattr(end.CgroupIdentity, "read", identity)
    group = object.__new__(CgroupHandle)
    group.group, group.original = "/TEST/anchor", identity(descriptor)
    group.owner_pid, group.fd = os.getpid(), descriptor
    group.policy = group.group, group.original, group.owner_pid

    def inspect():
        assert group.policy == (group.group, group.original, group.owner_pid)
        assert identity(group.fd) == group.original
        return group.original

    group.inspect = inspect
    anchor = object.__new__(KernelProcessHandle)
    anchor.owner_pid = os.getpid()
    anchor.original = replace(ShimIdentity.inspect_kernel(pid), cgroup=group.group)
    original = anchor.original
    anchor.inspect = lambda: original
    try:
        yield SimpleNamespace(root=root, child=child, group=group, anchor=anchor, fd=descriptor)
    finally:
        try:
            os.close(descriptor)
        except OSError:
            pass  # TEST closed-original negative case only.


def test_only_same_original_live_anchor_with_recursively_empty_child_returns_no_fact(member):
    assert end.anchor_only(member.group, member.anchor) is None
    assert end.anchor_only(member.group, member.anchor) is None
    assert sorted(os.listdir(member.fd)) == ["cgroup.procs", "cgroup.threads", "empty-child"]


def test_no_children_is_valid_without_proc_or_global_pid_stability(member, monkeypatch):
    (member.child / "cgroup.events").unlink()
    member.child.rmdir()
    real = end.os.listdir

    def no_proc(path):
        assert isinstance(path, int), "TEST guard must use the ORIGINAL cgroup FD, not /proc"
        return real(path)

    monkeypatch.setattr(end.os, "listdir", no_proc)
    assert end.anchor_only(member.group, member.anchor) is None


@pytest.mark.parametrize("leaf", ["cgroup.procs", "cgroup.threads"])
@pytest.mark.parametrize("extra", ["", "1\n", "999\n", "0\n", "-1\n", "x\n", "2147483648\n"])
def test_missing_or_foreign_member_or_thread_denies(member, leaf, extra):
    (member.root / leaf).write_text(extra)
    with pytest.raises(ValueError, match="^RuntimeOriginalAnchorOnlyRejected$"):
        end.anchor_only(member.group, member.anchor)


@pytest.mark.parametrize("leaf", ["cgroup.procs", "cgroup.threads"])
@pytest.mark.parametrize("fault", ["duplicate", "unterminated", "oversized", "missing", "symlink"])
def test_unknown_or_incomplete_member_lists_cannot_be_an_empty_snapshot(member, leaf, fault):
    path = member.root / leaf
    pid = member.anchor.original.pid
    if fault == "duplicate":
        path.write_text(f"{pid}\n{pid}\n")
    elif fault == "unterminated":
        path.write_text(str(pid))
    elif fault == "oversized":
        path.write_bytes(b"1" * 1048577)
    else:
        path.unlink()
        if fault == "symlink":
            path.symlink_to(
                member.root / ("cgroup.threads" if leaf == "cgroup.procs" else "cgroup.procs")
            )
    with pytest.raises(ValueError):
        end.anchor_only(member.group, member.anchor)


@pytest.mark.parametrize(
    "events",
    [
        b"",
        b"populated 1\n",
        b"populated 0\npopulated 0\n",
        b"frozen 0\n",
        b"populated 0\nfrozen 2\n",
        b"populated 0\nother 0\n",
        b"x" * 4097,
    ],
    ids=["missing", "populated", "duplicate", "no-population", "bad-frozen", "unknown", "overflow"],
)
def test_hidden_or_unreadable_descendant_population_never_means_empty(member, events):
    (member.child / "cgroup.events").write_bytes(events)
    with pytest.raises(ValueError):
        end.anchor_only(member.group, member.anchor)


@pytest.mark.parametrize(
    "fault",
    [
        "group-owner",
        "anchor-owner",
        "group-fd",
        "group-policy",
        "group-pin",
        "anchor-pin",
        "foreign-group",
        "group-type",
        "anchor-type",
    ],
)
def test_original_handle_or_process_identity_loss_never_adopts_a_replacement(member, fault):
    group, anchor = member.group, member.anchor
    if fault == "group-owner":
        group.owner_pid += 1
    elif fault == "anchor-owner":
        anchor.owner_pid += 1
    elif fault == "group-fd":
        os.close(group.fd)
        group.fd = None
    elif fault == "group-policy":
        group.policy = ()
    elif fault == "group-pin":
        group.original = replace(group.original, inode=group.original.inode + 1)
    elif fault == "anchor-pin":
        anchor.original = replace(anchor.original, start_ticks=anchor.original.start_ticks + 1)
    elif fault == "foreign-group":
        anchor.original = replace(anchor.original, cgroup="/TEST/foreign")
    elif fault == "group-type":
        group = SimpleNamespace(**group.__dict__)
    else:
        anchor = SimpleNamespace(**anchor.__dict__)
    with pytest.raises(ValueError):
        end.anchor_only(group, anchor)


@pytest.mark.parametrize(
    "fault",
    [
        "new-child",
        "replaced-child",
        "new-thread",
        "child-symlink",
        "child-events-missing",
        "current-lost",
    ],
)
def test_member_tree_and_identity_races_fail_without_retry(member, monkeypatch, fault):
    real = end._child_groups
    calls = []

    def changed(fd):
        rows = real(fd)
        calls.append(True)
        if len(calls) == 1:
            if fault == "new-child":
                (member.root / "new-child").mkdir()
            elif fault == "replaced-child":
                (member.child / "cgroup.events").unlink()
                member.child.rmdir()
                member.child.mkdir()
                (member.child / "cgroup.events").write_text("populated 0\n")
                # A replacement, even if the filesystem immediately reuses an inode.
                rows["empty-child"] = (0, 1, 0)
            elif fault == "new-thread":
                (member.root / "cgroup.threads").write_text(f"{member.anchor.original.pid}\n999\n")
            elif fault == "child-symlink":
                (member.child / "cgroup.events").unlink()
                member.child.rmdir()
                member.child.symlink_to(member.root)
            elif fault == "child-events-missing":
                (member.child / "cgroup.events").unlink()
            else:
                member.anchor.owner_pid += 1
        return rows

    monkeypatch.setattr(end, "_child_groups", changed)
    with pytest.raises(ValueError):
        end.anchor_only(member.group, member.anchor)
    assert len(calls) <= 2  # No automatic retry/adoption of the new tree.


def test_failed_observation_does_not_supply_restart_or_cached_success(member):
    end.anchor_only(member.group, member.anchor)
    (member.child / "cgroup.events").write_text("populated 1\n")
    with pytest.raises(ValueError):
        end.anchor_only(member.group, member.anchor)


def test_second_full_snapshot_must_repeat_positive_descendant_empty_read(member, monkeypatch):
    real = end._member_file
    reads = []

    def changed(fd, name, limit):
        data = real(fd, name, limit)
        if name == "cgroup.events":
            reads.append(True)
            if len(reads) == 2:
                return b"populated 1\n"
        return data

    monkeypatch.setattr(end, "_member_file", changed)
    with pytest.raises(ValueError):
        end.anchor_only(member.group, member.anchor)
    assert len(reads) == 2


def test_unlinked_original_group_is_not_a_live_anchor_fallback(member):
    (member.root / "cgroup.procs").unlink()
    (member.root / "cgroup.threads").unlink()
    (member.child / "cgroup.events").unlink()
    member.child.rmdir()
    member.root.rmdir()
    assert os.fstat(member.fd).st_nlink == 0
    with pytest.raises(ValueError):
        end.anchor_only(member.group, member.anchor)


def test_owned_child_descriptors_close_on_positive_and_denied_reads(member, monkeypatch):
    real_open, real_close = end.os.open, end.os.close
    opened, closed = [], []

    def owned(*args, **kwargs):
        fd = real_open(*args, **kwargs)
        opened.append(fd)
        return fd

    def close(fd):
        closed.append(fd)
        real_close(fd)

    monkeypatch.setattr(end.os, "open", owned)
    monkeypatch.setattr(end.os, "close", close)
    end.anchor_only(member.group, member.anchor)
    assert len(opened) == len(closed) and sorted(opened) == sorted(closed)
    opened.clear()
    closed.clear()
    (member.child / "cgroup.events").write_text("populated 1\n")
    with pytest.raises(ValueError):
        end.anchor_only(member.group, member.anchor)
    assert len(opened) == len(closed) and sorted(opened) == sorted(closed)
    assert member.fd not in closed  # Caller-owned original handle remains retained.
