"""Author original compute mounts, never adopt CDI/OCI or grant native effects.

The operator independently selects a driver version/architecture and supplies
five current root-owned ELF inputs. Only the existing original OCI renderer
consumes these mounts. No NVIDIA hook, persistence socket, MPS, graphics/RDMA
device, image mutation, loader environment or new accounting path is enabled.
Snapshots/hashes are inputs, not live custody; original admission still runs.
"""

import hashlib
import json
import os
import re
import stat
import struct

from gpu_platform_agent.gpu_device_spec import BASE, GPUMap, approved_mounts
from gpu_platform_agent.scoped_runc import file_identity, opened
from gpu_platform_evidence import canonical
from gpu_platform_evidence.node_observation import sha, shape

PROFILE = "runtime-original-compute-mount-inputs/v1"
FAMILIES = {"amd64": "x86_64-linux-gnu", "arm64": "aarch64-linux-gnu"}
LIBRARIES = {
    "libcuda": "1",
    "libnvidia-gpucomp": "",
    "libnvidia-ml": "1",
    "libnvidia-nvvm": "4",
    "libnvidia-ptxjitcompiler": "1",
}


def check(value):
    if not value:
        raise ValueError("RuntimeOriginalComputeMountInputsRejected")


def directory(architecture, version):
    check(type(architecture) is str and architecture in FAMILIES)
    check(type(version) is str and re.fullmatch(r"[1-9][0-9]{1,3}(?:\.[0-9]{1,3}){1,3}", version))
    return "/usr/lib/" + FAMILIES[architecture]


def read_libraries(architecture, version, *, current):
    """Five explicit files, no enumeration/dlopen/GPU call or symlink adoption.

    Reuse original no-follow FD traversal. Root-owned 512MiB/file bound also
    fits the compute compiler library; ELF64 target and content are read only.
    Caller must independently authenticate its current host/boot before/after.
    """
    parent = directory(architecture, version)
    check(callable(current))
    result = []
    current()
    for name in LIBRARIES:
        path = parent + "/" + name + ".so." + version
        current()
        with opened(path, directory=False) as fd:
            before = os.fstat(fd)
            check(stat.S_ISREG(before.st_mode) and before.st_uid == before.st_gid == 0)
            check(before.st_nlink == 1 and not before.st_mode & 0o6022)
            check(64 <= before.st_size <= 512 * 1024**2)
            prefix = os.read(fd, 64)
            check(len(prefix) == 64 and prefix[:7] == b"\x7fELF\x02\x01\x01")
            kind, machine, abi_version = struct.unpack_from("<HHI", prefix, 16)
            check(kind == 3 and machine == {"amd64": 62, "arm64": 183}[architecture])
            check(abi_version == 1)
            hashed, size = hashlib.sha256(prefix), len(prefix)
            while part := os.read(fd, min(65536, before.st_size + 1 - size)):
                size += len(part)
                check(size <= before.st_size)
                hashed.update(part)
            check(size == before.st_size and file_identity(os.fstat(fd)) == file_identity(before))
            with opened(path, directory=False) as fresh:
                check(file_identity(os.fstat(fresh)) == file_identity(before))
            result.append(dict(name=name, source=path, sha256=hashed.hexdigest(), bytes=size))
        current()
    return result


def mounts(value):
    """Closed independent authoring only; original GPUMap privilege gate reused."""
    value = json.loads(canonical(value))
    shape(value, "profile architecture driver_version shm_size_bytes mapping libraries")
    check(value["profile"] == PROFILE)
    parent = directory(value["architecture"], value["driver_version"])
    mapping = GPUMap.from_record(value["mapping"])
    size = value["shm_size_bytes"]
    check(type(size) is int and 65536 <= size <= 1024**3 and size % 4096 == 0)
    libraries = value["libraries"]
    check(type(libraries) is list and len(libraries) == len(LIBRARIES))
    check([row["name"] for row in libraries] == list(LIBRARIES))
    result = []

    def add(destination, kind, source, options):
        result.append(dict(destination=destination, type=kind, source=source, options=options))

    add("/proc", "proc", "proc", ["nosuid", "nodev", "noexec"])
    add("/dev", "tmpfs", "tmpfs", ["nosuid", "strictatime", "mode=755", "size=65536k"])
    add(
        "/dev/pts",
        "devpts",
        "devpts",
        ["nosuid", "noexec", "newinstance", "ptmxmode=0666", "mode=0620", "gid=5"],
    )
    add(
        "/dev/shm",
        "tmpfs",
        "tmpfs",
        ["nosuid", "nodev", "noexec", "mode=1777", "size=" + str(size)],
    )
    add("/dev/mqueue", "mqueue", "mqueue", ["nosuid", "nodev", "noexec"])
    add("/sys", "sysfs", "sysfs", ["nosuid", "nodev", "noexec", "ro"])
    add("/sys/fs/cgroup", "cgroup2", "cgroup2", ["nosuid", "nodev", "noexec", "ro"])
    add("/run", "tmpfs", "tmpfs", ["nosuid", "nodev", "noexec", "mode=755", "size=16777216"])
    # Bind only existing mapped BASE devices, no additional mknod definitions.
    for name in sorted(BASE):
        add("/dev/" + name, "bind", "/dev/" + name, ["bind", "nosuid", "noexec"])
    for row in libraries:
        shape(row, "name source sha256 bytes")
        name = row["name"]
        check(row["source"] == parent + "/" + name + ".so." + value["driver_version"])
        sha(row["sha256"])
        check(type(row["bytes"]) is int and 64 <= row["bytes"] <= 512 * 1024**2)
        aliases = [name + ".so." + value["driver_version"], name + ".so"]
        if LIBRARIES[name]:
            aliases.append(name + ".so." + LIBRARIES[name])
        for alias in aliases:
            add(parent + "/" + alias, "bind", row["source"], ["bind", "nosuid", "nodev", "ro"])
    approved_mounts(result, mapping, tuple(sorted(g for g, _ in mapping.gpus)))
    return result


def prepare_template(document, policy):
    """Fill only an explicitly empty independent mount list before reservation.

    Not a complete actual template or reusable approval. Actual Pod scratch,
    hosts/termination/TLS, source/current/leases/FDs and original creation checks
    are separate existing obligations; this does not invent future Pod paths.
    """
    from gpu_platform_agent.runtime_member_compile import prepare_template as original_prepare

    document = json.loads(canonical(document))
    execution = document["execution"]
    check("member_selector" not in execution and "pod_name" not in execution["rpc"])
    check(execution["gpu"]["mounts"] == [])
    check(canonical(execution["gpu"]["mapping"]) == canonical(policy["mapping"]))
    check(policy["shm_size_bytes"] <= execution["allocation_plan"]["memory"])
    execution["gpu"]["mounts"] = mounts(policy)
    return original_prepare(document)
