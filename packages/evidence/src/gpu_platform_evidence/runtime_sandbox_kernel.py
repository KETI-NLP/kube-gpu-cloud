"""Closed original CPU kernel observation; never execution/fence authority."""

from gpu_platform_evidence.node_observation import require, sha, shape, uuid

PROFILE = "runtime-sandbox-deadline-kernel/v1"
ANCHOR_PROFILE = "runtime-sandbox-deadline-anchor/v1"


def anchor_snapshot(value):
    shape(value, "profile plan_sha256 target_sha256 service_invocation anchor cgroup")
    require(value["profile"] == ANCHOR_PROFILE)
    pin(value["service_invocation"])
    identity(value)


def pin(value):
    require(type(value) is str and len(value) == 32 and value != "0" * 32)
    require(all(c in "0123456789abcdef" for c in value))


def snapshot(value):
    shape(
        value, "profile plan_sha256 target_sha256 service_invocation timer_invocation anchor cgroup"
    )
    require(value["profile"] == PROFILE)
    for name in ("service_invocation", "timer_invocation"):
        pin(value[name])
    require(value["service_invocation"] != value["timer_invocation"])
    identity(value)


def identity(value):
    sha(value["plan_sha256"])
    sha(value["target_sha256"])
    anchor, group = value["anchor"], value["cgroup"]
    shape(anchor, "pid parent_pid start_ticks boot_id uid gid executable_sha256 cgroup namespaces")
    require(type(anchor["pid"]) is int and 1 < anchor["pid"] < 2**31)
    require(type(anchor["parent_pid"]) is int and anchor["parent_pid"] == 1)
    require(type(anchor["start_ticks"]) is int and 0 < anchor["start_ticks"] < 2**64)
    require(all(type(anchor[n]) is int and anchor[n] == 0 for n in ("uid", "gid")))
    uuid(anchor["boot_id"])
    sha(anchor["executable_sha256"])
    path = anchor["cgroup"]
    require(type(path) is str and 0 < len(path) <= 4096 and path.isascii() and "\x00" not in path)
    require(path.startswith("/system.slice/") and path.endswith(".service"))
    require(all(p and p not in {".", ".."} for p in path.split("/")[1:]))
    namespaces = anchor["namespaces"]
    require(type(namespaces) is list and len(namespaces) == 3)
    require(all(type(p) is list and len(p) == 2 for p in namespaces))
    require(all(type(v) is int and 0 <= v < 2**64 for p in namespaces for v in p))
    shape(group, "device inode owner group mode")
    require(all(type(v) is int and 0 <= v < 2**64 for v in group.values()))
    require(group["inode"] > 0 and group["owner"] == group["group"] == 0)
    require(group["mode"] < 2**32 and group["mode"] & 0o170000 == 0o040000)
    require(not group["mode"] & 0o022)
