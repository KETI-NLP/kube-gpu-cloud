"""Original host boundary installation history; never allocation or release."""

from gpu_platform_evidence import digest
from gpu_platform_evidence.node_observation import require, sha, shape

PROFILE = "runtime-gpu-kernel-installation/v1"
LINK_PROFILE = "runtime-gpu-kernel-link-installation/v1"
PIN_PROFILE = "runtime-gpu-kernel-pinned-link-installation/v1"
KINDS = frozenset(
    {
        "GPUKernelAttempt",
        "GPUKernelLink",
        "GPUKernelPinIntent",
        "GPUKernelPin",
        "GPUKernelProgram",
        "GPUKernelReady",
    }
)


def record_id(binding, kind, value):
    require(kind in KINDS)
    return digest({"scope": binding, "kind": kind, "payload": digest(value)})


def attempt(value, binding, operations):
    from gpu_platform_evidence.runtime_dispatch import device_group

    require(type(value) is dict)
    pinned = value.get("profile") == PIN_PROFILE
    shape(
        value,
        "profile target_sha256 creator_sha256 daemon_sha256 host_init_sha256 namespace_inode"
        " parent_group policy policy_sha256 root parent" + (" pin_destination" if pinned else ""),
    )
    require(value["profile"] in {PROFILE, LINK_PROFILE, PIN_PROFILE})
    if pinned:
        destination(value["pin_destination"], binding)
    require(value["target_sha256"] == binding["target_sha256"])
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
    infrastructure = "infrastructure" in policy
    shape(
        policy,
        "protected_majors ancestor_level ancestor_id"
        + (" infrastructure" if infrastructure else ""),
    )
    majors = policy["protected_majors"]
    require(type(majors) is list and 0 < len(majors) <= 16)
    require(all(type(v) is int and 1 < v < 2**31 and v != 5 for v in majors))
    require(majors == sorted(set(majors)))
    require(type(policy["ancestor_level"]) is int and policy["ancestor_level"] == 2)
    require(
        type(policy["ancestor_id"]) is int and policy["ancestor_id"] == value["parent"]["inode"]
    )
    if infrastructure:
        from gpu_platform_evidence.runtime_gpu_infrastructure import boundary

        expected = boundary(policy)
        require(policy["infrastructure"]["scope"] == scope)
        require(
            all(
                not m["process"]["cgroup"].startswith(value["parent_group"] + "/")
                and m["process"]["cgroup"] != value["parent_group"]
                for m in policy["infrastructure"]["participants"]
            )
        )
    else:
        expected = digest({"profile": "cgroup-managed-device-boundary/v1", **policy})
    require(value["policy_sha256"] == expected)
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


def link(value, original):
    """Original creation receipt, not adoption/detach/physical-return evidence."""
    shape(value, "attempt_sha256 program link")
    require(original["profile"] in {LINK_PROFILE, PIN_PROFILE})
    program({k: value[k] for k in ("attempt_sha256", "program")}, original)
    pin = value["link"]
    shape(pin, "link_id program_id cgroup_id attach_type")
    require(all(type(pin[k]) is int and 0 < pin[k] < 2**32 for k in ("link_id", "program_id")))
    require(pin["program_id"] == value["program"]["program_id"])
    require(type(pin["cgroup_id"]) is int and pin["cgroup_id"] == original["root"]["inode"])
    require(type(pin["attach_type"]) is int and pin["attach_type"] == 6)


def destination(value, binding):
    shape(value, "directory directory_pin leaf")
    path = value["directory"]
    require(type(path) is str and path.startswith("/") and "\x00" not in path)
    require(all(v not in {"", ".", ".."} for v in path.split("/")[1:]))
    require(value["leaf"] == "gpu_root_" + digest(binding))
    pin = value["directory_pin"]
    shape(pin, "device inode owner mode")
    require(all(type(v) is int and v >= 0 for v in pin.values()))
    require(pin["inode"] > 0 and pin["owner"] == 0 and pin["mode"] == 0o40700)


def pin_intent(value, original, original_link):
    shape(value, "attempt_sha256 link_sha256")
    require(original["profile"] == PIN_PROFILE)
    require(value["attempt_sha256"] == digest(original))
    require(value["link_sha256"] == digest(original_link))


def pinned(value, original, original_link):
    shape(value, "attempt_sha256 link_sha256 file_pin")
    pin_intent({k: value[k] for k in ("attempt_sha256", "link_sha256")}, original, original_link)
    pin = value["file_pin"]
    shape(pin, "device inode owner mode links size mtime_ns ctime_ns")
    require(all(type(v) is int and v >= 0 for v in pin.values()))
    require(pin["inode"] > 0 and pin["owner"] == 0 and pin["mode"] == 0o100600)
    require(pin["links"] == 1 and pin["size"] == 0)
    require(pin["device"] == original["pin_destination"]["directory_pin"]["device"])
