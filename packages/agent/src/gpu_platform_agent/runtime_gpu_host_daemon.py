"""Pre-CID original daemon lifecycle records; no GPU ownership or release."""

import stat
from dataclasses import asdict

from gpu_platform_evidence.node_observation import sha, shape

from gpu_platform_agent.runtime_daemon_process import (
    CNI_PROFILES,
    METADATA_ONLY,
    image_store_request,
)
from gpu_platform_agent.runtime_gpu_host_plan import check, identity
from gpu_platform_agent.scoped_runc import DirectoryPin, path_parts


def request(value):
    check(type(value) is dict)
    shape(
        value,
        "binary binary_sha256 config config_sha256 prefix prefix_pin timeout execution_profile"
        + (" image_store" if "image_store" in value else ""),
    )
    for name in ("binary", "config", "prefix"):
        path_parts(value[name])
    check(value["binary"] == value["prefix"] + "/bin/containerd")
    check(value["config"] == value["prefix"] + "/runtime.toml")
    sha(value["binary_sha256"])
    sha(value["config_sha256"])
    shape(value["prefix_pin"], "device inode owner mode")
    pin = value["prefix_pin"]
    check(all(type(v) is int for v in pin.values()))
    check(pin["device"] >= 0 and pin["inode"] > 0 and pin["owner"] == 0)
    check(stat.S_ISDIR(pin["mode"]) and not pin["mode"] & 0o077)
    DirectoryPin(**value["prefix_pin"])
    check(type(value["timeout"]) in {int, float} and 0 < value["timeout"] <= 60)
    check(value["execution_profile"] in {METADATA_ONLY, *CNI_PROFILES})
    if "image_store" in value:
        image_store_request(value["image_store"])
    return value


def response(plan, declared, creator, value):
    request(declared)
    shape(value, "daemon")
    daemon, owner = identity(value["daemon"]), identity(creator)
    check(daemon.pid > 1 and daemon.pid != owner.pid and daemon.parent_pid == owner.pid)
    check(daemon.boot_id == owner.boot_id == plan["boot_id"])
    check(daemon.uid == owner.uid == daemon.gid == owner.gid == 0)
    check(daemon.cgroup == owner.cgroup and daemon.namespaces == owner.namespaces)
    check(daemon.executable_sha256 == declared["binary_sha256"])
    return value


def recorded(process):
    value = {
        name: getattr(process, name)
        for name in (
            "binary",
            "binary_sha256",
            "config",
            "config_sha256",
            "prefix",
            "timeout",
            "execution_profile",
        )
    }
    value["prefix_pin"] = asdict(process.prefix_pin)
    if process.image_store is not None:
        value["image_store"] = image_store_request(process.image_store)
    return request(value)


def unknown(host):
    return any(
        s["response"] is None or (s.get("stop_requested") and not s.get("exited"))
        for s in host.values()
    )


def event(value, host, header):
    """Append-only reconstruction under existing S1 transaction/hash chain."""
    from gpu_platform_agent.runtime_gpu_host_plan import validate

    phase = value["phase"]
    shape(value, "phase plan request response")
    validate(value["plan"], header)
    declared = request(value["request"])
    if "host_bootstrap" in header:
        check(declared == header["host_bootstrap"]["daemon"])
    check(host.get("creator", {}).get("response") is not None)
    check(all(s["plan"] == value["plan"] for s in host.values()))
    if phase == "HostDaemonIntent":
        check(set(host) == {"parent", "creator"} and value["response"] is None)
        host["daemon"] = dict(
            plan=value["plan"],
            request=declared,
            response=None,
            stop_requested=False,
            exited=False,
            exit_code=None,
            stop_origin=None,
        )
        return
    old = host.get("daemon")
    check(old is not None and old["request"] == declared)
    if phase == "HostDaemonKnown":
        check(old["response"] is None and not old["stop_requested"])
        response(
            value["plan"], declared, host["creator"]["response"]["controller"], value["response"]
        )
        old["response"] = value["response"]
    elif phase == "HostDaemonStopIntent":
        check(not old["stop_requested"])
        if old["response"] is not None:
            check(value["response"] is None)
        else:
            shape(value["response"], "origin_pid pidfd_inode")
            check(all(type(v) is int and v > 1 for v in value["response"].values()))
            old["stop_origin"] = value["response"]
        old["stop_requested"] = True
    else:
        check(phase == "HostDaemonExited" and old["stop_requested"] and not old["exited"])
        shape(value["response"], "exit_code")
        code = value["response"]["exit_code"]
        check(type(code) is int and -64 <= code < 256)
        old["exited"], old["exit_code"] = True, code
