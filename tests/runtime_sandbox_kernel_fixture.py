"""Explicit synthetic CPU kernel adapter for unit fixtures, never an authority."""

import os
from contextlib import contextmanager
from dataclasses import replace

from gpu_platform_agent import runtime_sandbox_kernel as k
from gpu_platform_agent.runtime_cri_peer import ShimIdentity
from gpu_platform_agent.scoped_runc import opened


def configure_kernel(s, monkeypatch):
    plan = s["plan"]
    anchor = ShimIdentity(
        100,
        1,
        123,
        plan.target.scope.boot_id,
        0,
        0,
        plan.anchor_sha256,
        "/system.slice/" + plan.service,
        ((1, 2), (3, 4), (5, 6)),
    )
    group = k.CgroupIdentity(17, 19, 0, 0, 0o40755)
    state = {"anchor": anchor, "group": group, "live": True, "captures": 0, "handles": []}

    class Held:
        def __init__(self, original):
            self.original, self.closed = original, False
            state["handles"].append(self)
            self.inspect()

        def inspect(self):
            if self.closed or not state["live"]:
                raise OSError("TEST original kernel object lost")
            return state["anchor"] if type(self.original) is ShimIdentity else state["group"]

        def close(self):
            self.closed = True

    actual = ShimIdentity.inspect_kernel

    def identity(pid):
        if pid == 100:
            state["captures"] += 1
            return state["anchor"]
        if pid == 1:
            return replace(state["anchor"], pid=1, parent_pid=0)
        return actual(pid)  # Original real Go/CRI caller handles stay real.

    @contextmanager
    def capture_group(path, *, directory):
        assert path == "/sys/fs/cgroup" + anchor.cgroup and directory
        # TEST path projection only; no real leaf creation or inode authority.
        with opened("/sys/fs/cgroup", directory=True) as fd:
            yield fd

    monkeypatch.setattr(k, "KernelProcessHandle", Held)

    def held_group(_path, original, *, kernel_fd=None):
        if kernel_fd is not None:
            assert os.fstat(kernel_fd).st_ino > 0  # TEST projection still held during capture.
        return Held(original)

    monkeypatch.setattr(k, "CgroupHandle", held_group)
    monkeypatch.setattr(k.ShimIdentity, "inspect_kernel", identity)
    monkeypatch.setattr(k, "opened", capture_group)
    monkeypatch.setattr(k.CgroupIdentity, "read", lambda _fd: state["group"])
    s["kernel_fixture"] = state
    return s
