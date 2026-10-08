"""Explicit original GPU infrastructure participation, NOT GPU return authority."""

import re

from gpu_platform_evidence import digest
from gpu_platform_evidence.node_observation import require, sha, shape, uuid

PROFILE = "gpu-platform-original-gpu-infrastructure/v1"
BOUNDARY_PROFILE = "cgroup-managed-device-infrastructure-boundary/v1"
ROLES = frozenset({"nvidia-device-plugin", "dcgm-exporter", "nvidia-persistenced"})


def declaration(value):
    shape(value, "profile scope participants")
    require(value["profile"] == PROFILE)
    shape(value["scope"], "cluster_uid node_uid boot_id")
    for v in value["scope"].values():
        uuid(v)
    members = value["participants"]
    require(type(members) is list and 1 <= len(members) <= 3)
    roles, pids, groups = set(), set(), set()
    for m in members:
        shape(m, "role process cgroup devices binding")
        require(m["role"] in ROLES and m["role"] not in roles)
        roles.add(m["role"])
        p = m["process"]
        shape(p, "pid parent_pid start_ticks boot_id uid gid executable_sha256 cgroup namespaces")
        require(type(p["pid"]) is int and 1 < p["pid"] < 2**31 and p["pid"] not in pids)
        pids.add(p["pid"])
        require(type(p["parent_pid"]) is int and 0 < p["parent_pid"] < 2**31)
        require(type(p["start_ticks"]) is int and 0 < p["start_ticks"] < 2**64)
        require(p["boot_id"] == value["scope"]["boot_id"])
        require(all(type(p[n]) is int and 0 <= p[n] < 2**32 for n in ("uid", "gid")))
        sha(p["executable_sha256"])
        path = p["cgroup"]
        require(type(path) is str and len(path) <= 4096 and path.isascii() and "\x00" not in path)
        require(
            path.startswith("/") and all(v and v not in {".", ".."} for v in path.split("/")[1:])
        )
        require(path not in groups)
        groups.add(path)
        ns = p["namespaces"]
        require(type(ns) is list and len(ns) == 3)
        require(all(type(pair) is list and len(pair) == 2 for pair in ns))
        require(all(type(v) is int and 0 < v < 2**64 for pair in ns for v in pair))
        g = m["cgroup"]
        shape(g, "device inode owner group mode")
        require(all(type(v) is int and 0 <= v < 2**64 for v in g.values()))
        require(g["inode"] > 1 and g["owner"] == g["group"] == 0)
        require(g["mode"] & 0o170000 == 0o040000 and not g["mode"] & 0o022)
        nodes = m["devices"]
        require(type(nodes) is list and 1 <= len(nodes) <= 16)
        require(all(type(v) is list and len(v) == 2 for v in nodes))
        require(all(type(v) is int and 0 <= v < 2**31 for pair in nodes for v in pair))
        require(all(1 < pair[0] and pair[0] != 5 for pair in nodes))
        require(nodes == sorted(nodes) and len({tuple(v) for v in nodes}) == len(nodes))
        b = m["binding"]
        if m["role"] == "nvidia-persistenced":
            shape(b, "unit invocation")
            require(b["unit"] == "nvidia-persistenced.service")
            require(path == "/system.slice/" + b["unit"])
            from gpu_platform_evidence.runtime_sandbox_kernel import pin

            pin(b["invocation"])
        else:
            shape(
                b,
                "namespace namespace_uid pod_name pod_uid container_name container_id image_id daemonset_name daemonset_uid",
            )
            for n in ("namespace_uid", "pod_uid", "daemonset_uid"):
                uuid(b[n])
            for n in ("namespace", "pod_name", "container_name", "daemonset_name"):
                require(type(b[n]) is str and re.fullmatch(r"[a-z0-9][a-z0-9.-]{0,251}", b[n]))
            require(
                type(b["container_id"]) is str
                and re.fullmatch(r"containerd://[a-f0-9]{64}", b["container_id"])
            )
            require(
                type(b["image_id"]) is str
                and re.fullmatch(r"[a-zA-Z0-9./:_-]+@sha256:[a-f0-9]{64}", b["image_id"])
            )
            token = b["pod_uid"].replace("-", "_")
            require(path.startswith("/kubepods.slice/") and ("pod" + token + ".slice/") in path)
            require(path.endswith("/cri-containerd-" + b["container_id"][13:] + ".scope"))
    require([m["role"] for m in members] == sorted(roles))
    require(len({m["cgroup"]["inode"] for m in members}) == len(members))
    return value


def boundary(value):
    shape(value, "protected_majors ancestor_level ancestor_id infrastructure")
    require(type(value["ancestor_level"]) is int and value["ancestor_level"] == 2)
    require(type(value["ancestor_id"]) is int and 1 < value["ancestor_id"] < 2**64)
    majors = value["protected_majors"]
    require(type(majors) is list and 1 <= len(majors) <= 16)
    require(all(type(v) is int and 1 < v < 2**31 and v != 5 for v in majors))
    require(majors == sorted(set(majors)))
    declaration(value["infrastructure"])
    require(
        all(
            pair[0] in majors
            for m in value["infrastructure"]["participants"]
            for pair in m["devices"]
        )
    )
    require(
        all(
            m["cgroup"]["inode"] != value["ancestor_id"]
            for m in value["infrastructure"]["participants"]
        )
    )
    return digest({"profile": BOUNDARY_PROFILE, **value})
