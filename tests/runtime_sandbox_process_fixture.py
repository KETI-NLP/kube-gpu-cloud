"""Explicit synthetic native-init kernel fixture, NOT pause/runc authority."""

from pathlib import Path

from gpu_platform_agent import runtime_sandbox_process as p
from gpu_platform_evidence import canonical


def configure_process(s, monkeypatch):
    target = s["target"]
    group = (
        s["adapter"].oci_deadline.group
        if type(target) is p.RuntimeTarget
        else (s["policy"].deadline_parent_group or "/gpu-platform")
        + "/pause-"
        + target.container_id
    )
    original = p.NativeProcessIdentity(
        200,
        321,
        target.scope.boot_id,
        target.binding.run_as_user if type(target) is p.RuntimeTarget else 0,
        target.binding.run_as_group if type(target) is p.RuntimeTarget else 0,
        group,
        ((1, 2), (3, 4), (5, 6), (7, 8), (9, 10), (11, 12), (13, 14)),
    )
    state = {
        "process": original,
        "group": p.CgroupIdentity(21, 23, 0, 0, 0o40755),
        "live": True,
        "handles": [],
        "captures": 0,
    }
    actual_inspect = p.NativeProcessIdentity.inspect_kernel

    def inspect(pid):
        if pid == 200:
            state["captures"] += 1
            if not state["live"]:
                raise OSError("TEST original init exited")
            return state["process"]
        return actual_inspect(pid)

    class Held:
        def __init__(self, original):
            self.original, self.closed = original, False
            state["handles"].append(self)
            self.inspect()

        def inspect(self):
            if self.closed or not state["live"]:
                raise OSError("TEST original held init gone")
            value = state["process"]
            if value != self.original:
                raise OSError("TEST init incarnation changed")
            return self.original

        def close(self):
            self.closed = True

    class Group(Held):
        def __init__(self, path, original):
            self.original, self.closed = original, False
            assert path == group
            state["handles"].append(self)
            self.inspect()

        def inspect(self):
            if self.closed or self.original != state["group"]:
                raise OSError("TEST original init cgroup replaced")
            return self.original

    actual_open = p.opened

    def opened(path, **kwargs):
        # Real existing directory FD, but its positive cgroup identity is a TEST projection.
        return actual_open(str(s["root"]) if path == "/sys/fs/cgroup" + group else path, **kwargs)

    monkeypatch.setattr(p.NativeProcessIdentity, "inspect_kernel", inspect)
    monkeypatch.setattr(p, "_InitHandle", Held)
    monkeypatch.setattr(p, "CgroupHandle", Group)
    monkeypatch.setattr(p, "opened", opened)
    monkeypatch.setattr(p, "read_cgroup", lambda _fd: state["group"])
    s["process_fixture"] = state
    state_output(s)
    return state


def state_output(s, *, pid=200, status="created"):
    Path(s["root"]).joinpath("state-output").write_bytes(
        canonical(
            {
                "id": s["target"].container_id,
                "bundle": str(s["bundle"]),
                "status": status,
                "pid": pid,
            }
        )
    )
