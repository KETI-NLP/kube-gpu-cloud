"""Real local child pidfd exit; cgroup2 end positives are explicit TEST ports.

No host unlink, GPU, current permission, fence, physical return or settlement.
"""

import os
import select
from dataclasses import replace
from types import SimpleNamespace

import pytest
from gpu_platform_agent import runtime_kernel_end as end
from gpu_platform_agent.runtime_cri_peer import KernelProcessHandle, ShimIdentity
from gpu_platform_agent.runtime_sandbox_kernel import CgroupHandle, CgroupIdentity


@pytest.fixture
def child():
    read, write = os.pipe()
    pid = os.fork()
    if pid == 0:
        os.close(write)
        os.read(read, 1)
        os._exit(0)
    os.close(read)
    handle = KernelProcessHandle(ShimIdentity.inspect_kernel(pid))
    try:
        yield handle, write, pid
    finally:
        os.close(write)
        try:
            os.waitpid(pid, 0)
        except ChildProcessError:
            pass
        handle.close()


def finish(child):
    handle, write, pid = child
    os.write(write, b"x")
    os.waitpid(pid, 0)
    return handle


def test_live_original_pidfd_is_not_exited(child):
    with pytest.raises(ValueError):
        end.pidfd_exit(child[0])


def test_original_pidfd_positive_after_actual_child_exit_and_reaping(child):
    handle = finish(child)
    proof = end.pidfd_exit(handle)
    assert proof["exited"] is True and proof["original_sha256"] == handle.original.sha256
    assert proof["inode"] == handle.fd_identity[1]
    assert end.pidfd_exit(handle) == proof
    assert "physical_release_verified" not in proof


@pytest.mark.parametrize("fault", ["owner", "identity", "boot", "type", "closed", "FD-replaced"])
def test_end_never_reopens_reusable_PID_or_adopts_lost_fd(child, fault):
    handle = finish(child)
    if fault == "owner":
        handle.owner_pid += 1
    elif fault == "identity":
        handle.fd_identity = (0, 0, 0)
    elif fault == "boot":
        handle.original = replace(handle.original, boot_id="ffffffff-ffff-4fff-8fff-ffffffffffff")
    elif fault == "type":
        handle = SimpleNamespace(**handle.__dict__)
    elif fault == "closed":
        handle.close()
    else:
        os.close(handle.fd)
        file = os.open("/dev/null", os.O_RDONLY)
        if file != handle.fd:
            os.dup2(file, handle.fd)
            os.close(file)
    with pytest.raises((ValueError, OSError)):
        end.pidfd_exit(handle)


@pytest.fixture
def group(monkeypatch):
    identity = CgroupIdentity(1, 2, 0, 0, 0o40755)
    held = object.__new__(CgroupHandle)
    held.group, held.original, held.owner_pid, held.fd = "/original", identity, os.getpid(), 123
    held.policy = held.group, identity, held.owner_pid
    held.inspect = lambda: identity
    value = dict(nlink=0, events=b"populated 0\nfrozen 0\n", changed=False, calls=0)
    monkeypatch.setattr(end.CgroupIdentity, "read", lambda _: identity)

    def stat(_):
        value["calls"] += 1
        return SimpleNamespace(
            st_nlink=value["nlink"] + int(value["changed"] and value["calls"] > 1)
        )

    monkeypatch.setattr(end.os, "fstat", stat)
    monkeypatch.setattr(end.os, "readlink", lambda _: "/sys/fs/cgroup" + held.group)
    monkeypatch.setattr(end.os, "open", lambda *args, **kwargs: 124)
    monkeypatch.setattr(end.os, "close", lambda _: None)
    reads = []

    def read(*_):
        reads.append(True)
        return value["events"] if len(reads) % 2 else b""

    monkeypatch.setattr(end.os, "read", read)
    return held, value


def test_retained_kernel_inode_unlink_not_path_absence(group):
    held, _ = group
    assert end.cgroup_end(held) == {"state": "Retired", "identity": held.original.__dict__}


def test_same_still_linked_empty_cgroup_kernel_events(group):
    held, state = group
    state["nlink"] = 2
    assert end.cgroup_end(held)["state"] == "Empty"


@pytest.mark.parametrize(
    "events",
    [
        b"",
        b"populated 1\n",
        b"populated 0\npopulated 0\n",
        b"populated 0\nother 0\n",
        b"populated 0\nfrozen 2\n",
        b"populated 0 extra\n",
        b"x" * 4097,
    ],
)
def test_unreadable_unknown_or_populated_cgroup_never_empty(group, events):
    held, state = group
    state.update(nlink=2, events=events)
    with pytest.raises(ValueError):
        end.cgroup_end(held)


@pytest.mark.parametrize(
    "fault", ["owner", "identity", "policy", "closed", "nlink-race", "path-replaced"]
)
def test_original_cgroup_end_cannot_adopt_different_or_racing_inode(group, monkeypatch, fault):
    held, state = group
    if fault == "owner":
        held.owner_pid += 1
    elif fault == "identity":
        monkeypatch.setattr(end.CgroupIdentity, "read", lambda _: replace(held.original, inode=3))
    elif fault == "policy":
        held.group = "/other"
    elif fault == "closed":
        held.fd = None
    elif fault == "nlink-race":
        state["changed"] = True
    else:
        state["nlink"] = 2
        held.inspect = lambda: (_ for _ in ()).throw(OSError("TEST replacement"))
    with pytest.raises((ValueError, OSError)):
        end.cgroup_end(held)


@pytest.mark.parametrize(
    "mask", [0, select.POLLHUP, select.POLLERR, select.POLLNVAL, select.POLLIN | select.POLLERR]
)
def test_error_hangup_or_zero_poll_is_not_original_process_exit(child, monkeypatch, mask):
    handle = finish(child)
    monkeypatch.setattr(
        end.select,
        "poll",
        lambda: SimpleNamespace(register=lambda *_: None, poll=lambda _: [(handle.fd, mask)]),
    )
    with pytest.raises(ValueError):
        end.pidfd_exit(handle)
