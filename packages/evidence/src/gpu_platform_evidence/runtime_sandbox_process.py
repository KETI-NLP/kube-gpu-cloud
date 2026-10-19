"""Original CPU Create process continuity, never a grant or release fact."""

from gpu_platform_evidence.node_observation import require, sha, shape, uuid

PROFILE = "original-sandbox-native-process/v1"


def snapshot(value):
    _snapshot(value, PROFILE)


def _snapshot(value, profile, *, root=True):
    shape(value, "profile target_sha256 custody_sha256 process cgroup")
    require(value["profile"] == profile)
    sha(value["target_sha256"])
    sha(value["custody_sha256"])
    process = value["process"]
    shape(process, "pid start_ticks boot_id uid gid cgroup namespaces")
    require(type(process["pid"]) is int and 1 < process["pid"] < 2**31)
    require(type(process["start_ticks"]) is int and 0 < process["start_ticks"] < 2**63)
    uuid(process["boot_id"])
    require(type(process["uid"]) is int and type(process["gid"]) is int)
    require(
        process["uid"] == process["gid"] == 0
        if root
        else all(0 < process[n] < 2**31 for n in ("uid", "gid"))
    )
    require(type(process["cgroup"]) is str and process["cgroup"].startswith("/"))
    require(all(p not in {"", ".", ".."} for p in process["cgroup"].split("/")[1:]))
    namespaces = process["namespaces"]
    require(type(namespaces) is list and len(namespaces) == 7)
    for pair in namespaces:
        require(type(pair) is list and len(pair) == 2)
        require(all(type(n) is int and 0 <= n < 2**64 for n in pair) and pair[1] > 0)
    group = value["cgroup"]
    shape(group, "device inode owner group mode")
    require(all(type(n) is int and 0 <= n < 2**64 for n in group.values()))
    require(group["inode"] > 0 and group["owner"] == group["group"] == 0)
    require(group["mode"] & 0o170000 == 0o040000 and not group["mode"] & 0o022)
