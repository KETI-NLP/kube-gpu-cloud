"""Explicit allocator FD-export profile, never silently rewrite approved OCI.

Requires native ABI and denies sendmsg/sendmmsg, io_uring and cross-process FD
extraction. FD-sharing runtimes MUST NOT be claimed compatible with this profile.
Installer/compiler approves full OCI first; this check cannot invent that approval.
"""

from gpu_platform_evidence import canonical

from gpu_platform_agent.cgroup_devices import check

DENIED = (
    "io_uring_enter",
    "io_uring_register",
    "io_uring_setup",
    "pidfd_getfd",
    "process_vm_readv",
    "process_vm_writev",
    "ptrace",
    "sendmmsg",
    "sendmsg",
)
ARCHES = {"amd64": "SCMP_ARCH_X86_64", "arm64": "SCMP_ARCH_AARCH64"}


def fd_export_policy(architecture):
    check(type(architecture) is str and architecture in ARCHES)
    return {
        "defaultAction": "SCMP_ACT_ALLOW",
        "architectures": [ARCHES[architecture]],
        "syscalls": [{"names": list(DENIED), "action": "SCMP_ACT_ERRNO", "errnoRet": 1}],
    }


def inspect(spec, architecture):
    check(
        type(spec) is dict
        and type(spec.get("linux")) is dict
        and type(spec.get("process")) is dict
        and canonical(spec["linux"].get("seccomp")) == canonical(fd_export_policy(architecture))
    )
    # Original GPU spec separately requires all capabilities empty, nonroot,
    # private namespaces, noNewPrivileges, approved mounts/rootfs/command.
    check(spec.get("process", {}).get("noNewPrivileges") is True)
    return True
