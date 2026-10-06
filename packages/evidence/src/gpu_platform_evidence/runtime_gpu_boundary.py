"""Original host boundary installation history; never allocation or release."""

from gpu_platform_evidence import digest
from gpu_platform_evidence.node_observation import require, sha, shape

PROFILE = "runtime-gpu-kernel-installation/v1"
KINDS = frozenset({"GPUKernelAttempt", "GPUKernelProgram", "GPUKernelReady"})


def record_id(binding, kind, value):
    require(kind in KINDS)
    return digest({"scope": binding, "kind": kind, "payload": digest(value)})


def attempt(value, binding, operations):
    from gpu_platform_evidence.runtime_dispatch import device_group

    shape(
        value,
        "profile target_sha256 creator_sha256 daemon_sha256 host_init_sha256 namespace_inode"
        " parent_group policy policy_sha256 root parent",
    )
    require(value["profile"] == PROFILE and value["target_sha256"] == binding["target_sha256"])
    for name in ("creator_sha256", "daemon_sha256", "host_init_sha256", "policy_sha256"):
        sha(value[name])
    require(type(value["namespace_inode"]) is int and value["namespace_inode"] > 0)
    scope = {name: binding[name] for name in ("cluster_uid", "node_uid", "boot_id")}
    token = digest({"profile": "runtime-gpu-managed-parent/v1", "scope": scope})
    require(value["parent_group"] == "/system.slice/system-gpugpu" + token + ".slice")
    for name in ("root", "parent"):
        device_group(value[name])
        require(value[name]["owner"] == 0)
    require(value["root"]["inode"] == 1 and value["parent"]["inode"] > 1)
    policy = value["policy"]
    shape(policy, "protected_majors ancestor_level ancestor_id")
    majors = policy["protected_majors"]
    require(type(majors) is list and 0 < len(majors) <= 16)
    require(all(type(v) is int and 1 < v < 2**31 and v != 5 for v in majors))
    require(majors == sorted(set(majors)))
    require(type(policy["ancestor_level"]) is int and policy["ancestor_level"] == 2)
    require(
        type(policy["ancestor_id"]) is int and policy["ancestor_id"] == value["parent"]["inode"]
    )
    require(
        value["policy_sha256"] == digest({"profile": "cgroup-managed-device-boundary/v1", **policy})
    )
    require(
        not operations.keys()
        & {
            "device-allow",
            "device-deny",
            "create",
            "start",
            "terminate",
            "kill",
            "delete",
            "deadline-stop-anchor",
            "deadline-stop-timer",
            "deadline-stop-helper",
        }
    )


def program(value, original):
    from gpu_platform_evidence.runtime_dispatch import device_program

    shape(value, "attempt_sha256 program")
    require(value["attempt_sha256"] == digest(original))
    device_program(value["program"])
    require(value["program"]["owner"] == 0)
