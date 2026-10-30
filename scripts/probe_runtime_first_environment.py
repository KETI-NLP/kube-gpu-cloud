"""Current independent FIRST kernel inputs, not custody or execution authority.

Trusted operator read on an already approved helper. Only the invoking thread's
original cgroup view is entered/restored; no host writes, unit/daemon, source,
credential, BPF, CNI execution, GPU computation/reset or accounting operation.
GPU inventory is the existing pinned read-only NVIDIA XML query.
"""

import base64
import hashlib
import json
import os
import platform
import re
import stat
import sys
from dataclasses import asdict
from pathlib import Path

from gpu_platform_agent.gpu_device_spec import capture_mapping
from gpu_platform_agent.runtime_cgroup_view import OriginalCgroupView, OriginalCgroupViewPolicy
from gpu_platform_agent.runtime_cri_peer import KernelProcessHandle, ShimIdentity
from gpu_platform_agent.runtime_gpu_host_plan import identity
from gpu_platform_agent.scoped_runc import file_identity, opened, path_parts
from gpu_platform_agent.strict_json import decode_json
from gpu_platform_evidence import canonical
from gpu_platform_evidence.allocation_lifecycle import NodeScope
from gpu_platform_evidence.node_observation import sha, shape

PROFILE = "gpu-platform-first-independent-environment/v1"


def check(value):
    if not value:
        raise ValueError("FirstIndependentEnvironmentRejected")


def inputs(value):
    value = json.loads(canonical(value))
    shape(value, "profile prefix manifest_sha256 scope manager kubelet cgroup_namespace resolver")
    check(value["profile"] == PROFILE)
    path_parts(value["prefix"])
    prefix = Path(value["prefix"])
    check(prefix.parent == Path("/var/lib/gpu-platform"))
    check(prefix.name.startswith("runtime-pilot-") and len(prefix.name) <= 128)
    sha(value["manifest_sha256"])
    scope = NodeScope(**value["scope"])
    manager, kubelet = identity(value["manager"]), identity(value["kubelet"])
    check(manager.pid == 1 and manager.parent_pid == 0 and kubelet.pid > 1)
    check(manager.boot_id == kubelet.boot_id == scope.boot_id)
    check(manager.uid == manager.gid == kubelet.uid == kubelet.gid == 0)
    check(manager.namespaces[1:] == kubelet.namespaces[1:])
    ns = value["cgroup_namespace"]
    check(type(ns) is list and len(ns) == 2)
    check(all(type(n) is int and n > 0 for n in ns))
    check(value["resolver"] in {"/etc/resolv.conf", "/run/systemd/resolve/resolv.conf"})
    return value


def read_file(path, maximum=8 * 1024**2):
    """Bounded original regular FD, stable content/path; never credentials."""
    check(type(maximum) is int and 0 < maximum <= 128 * 1024**2)
    with opened(str(path), directory=False) as fd:
        before = os.fstat(fd)
        check(stat.S_ISREG(before.st_mode) and before.st_uid == before.st_gid == 0)
        check(before.st_nlink == 1 and not before.st_mode & 0o6022)
        check(0 < before.st_size <= maximum)
        raw = b""
        while part := os.read(fd, min(65536, before.st_size + 1 - len(raw))):
            raw += part
            check(len(raw) <= before.st_size)
        after = os.fstat(fd)
        check(len(raw) == before.st_size and file_identity(before) == file_identity(after))
        check((before.st_mtime_ns, before.st_ctime_ns) == (after.st_mtime_ns, after.st_ctime_ns))
        with opened(str(path), directory=False) as current:
            named = os.fstat(current)
            check(file_identity(named) == file_identity(before))
            check(
                (named.st_mtime_ns, named.st_ctime_ns) == (before.st_mtime_ns, before.st_ctime_ns)
            )
        return raw, dict(
            path=str(path),
            device=before.st_dev,
            inode=before.st_ino,
            owner=before.st_uid,
            mode=before.st_mode,
            bytes=before.st_size,
            sha256=hashlib.sha256(raw).hexdigest(),
        )


def cpu_numbers(raw):
    check(type(raw) is str and len(raw) <= 32768)
    check(re.fullmatch(r"[0-9]+(?:-[0-9]+)?(?:,[0-9]+(?:-[0-9]+)?)*\n?", raw))
    numbers: list[int] = []
    for part in raw.strip().split(","):
        pair = [int(n) for n in part.split("-")]
        start, end = (pair[0], pair[0]) if len(pair) == 1 else pair
        check(0 <= start <= end < 4096)
        numbers.extend(range(start, end + 1))
    check(numbers == sorted(set(numbers)))
    return numbers


def page_names(names):
    check(type(names) is list and len(names) <= 32)
    result = []
    for name in names:
        check(type(name) is str)
        match = re.fullmatch(r"hugepages-([1-9][0-9]{0,12})kB", name)
        check(match)
        assert match is not None
        n = int(match[1])
        check(64 <= n <= 1024**3 and n & (n - 1) == 0)
        result.append(
            str(n // 1024**2) + "GB"
            if n >= 1024**2
            else str(n // 1024) + "MB"
            if n >= 1024
            else str(n) + "KB"
        )
    check(len(result) == len(set(result)))
    return result  # Preserve kernel readdir order, never invent a sorting policy.


def resolver_searches(raw):
    """Kubelet v1.35.5 parseResolvConf searches, not libc resolver semantics.

    Kubelet ignores domain, removes the root search and one trailing dot, and
    recognizes only full-line # comments. Invalid search names still fail in
    the existing independent policy writer; never silently repair them here.
    """
    check(type(raw) is str and len(raw) <= 65536 and "\x00" not in raw)
    result = []
    for line in raw.splitlines():
        line = line.strip()
        if not line or line.startswith("#"):
            continue
        fields = line.split()
        if fields[0] == "search":
            result = [field.removesuffix(".") for field in fields[1:] if field != "."]
        elif fields[0] == "nameserver":
            check(len(fields) >= 2)
    check(len(result) <= 32 and len(" ".join(result)) <= 2048)
    return result


def kernel_text(path, maximum=65536):
    # Fixed call sites below deliberately traverse the held kubelet's kernel
    # root. Ordinary no-follow installation inputs use read_file instead.
    with Path(path).open("rb") as stream:
        raw = stream.read(maximum + 1)
    check(len(raw) <= maximum)
    return raw.decode()


def capture(value):
    value = inputs(value)
    check(os.getuid() == os.getgid() == 0 and sys.prefix == value["prefix"] + "/python")
    prefix = Path(value["prefix"])
    manifest_raw, manifest_pin = read_file(prefix / "manifest.json", 2 * 1024**2)
    check(manifest_pin["sha256"] == value["manifest_sha256"])
    manifest = decode_json(manifest_raw, "FirstIndependentEnvironmentRejected")
    config, config_pin = read_file(prefix / "runtime.toml")
    check(config_pin["sha256"] == manifest["files"]["runtime.toml"]["sha256"])
    policy = OriginalCgroupViewPolicy(
        value["scope"]["boot_id"],
        value["manager"]["executable_sha256"],
        tuple(value["cgroup_namespace"]),
    )
    before_view = os.stat("/proc/thread-self/ns/cgroup")
    with OriginalCgroupView(policy) as view:
        with KernelProcessHandle(identity(value["kubelet"])) as kubelet:
            original = kubelet.inspect()
            check(ShimIdentity.inspect_kernel(1) == identity(value["manager"]))
            root = Path("/proc") / str(original.pid) / "root"
            # Kubelet's own root/view, not the helper's resolver or cgroup.
            cpus = cpu_numbers(kernel_text(root / "sys/devices/system/cpu/possible"))
            thermal = [
                n
                for n in cpus
                if (root / f"sys/devices/system/cpu/cpu{n}/thermal_throttle").exists()
            ]
            pages = page_names(os.listdir(root / "sys/kernel/mm/hugepages"))
            swap = root / ("sys/fs/cgroup" + original.cgroup + "/memory.swap.max")
            searches = resolver_searches(kernel_text(root / value["resolver"].lstrip("/")))
            selinux_registered = any(
                line.split()[-1:] == ["selinuxfs"]
                for line in kernel_text(root / "proc/filesystems").splitlines()
            )
            mounts = kernel_text(f"/proc/{original.pid}/mountinfo", 1024**2).splitlines()
            selinux_mounted = any(" - selinuxfs " in line for line in mounts)
            check(
                not selinux_registered
                and not selinux_mounted
                and not (root / "sys/fs/selinux/enforce").exists()
            )
            family = {"x86_64": "x86_64-linux-gnu", "aarch64": "aarch64-linux-gnu"}[
                platform.machine()
            ]
            library = (Path("/usr/lib") / family / "libsystemd.so.0").resolve(strict=True)
            check(library.parent == Path("/usr/lib") / family)
            _, manager_library = read_file(library)
            _, nvidia_smi = read_file("/usr/bin/nvidia-smi", 64 * 1024**2)
            mapping = capture_mapping(
                NodeScope(**value["scope"]), nvidia_smi["path"], nvidia_smi["sha256"]
            )
            check((root / "sys/fs/cgroup/cgroup.controllers").is_file())
            swap_available = swap.is_file()
            view.current()
            check(kubelet.inspect() == original)
    after_view = os.stat("/proc/thread-self/ns/cgroup")
    check((before_view.st_dev, before_view.st_ino) == (after_view.st_dev, after_view.st_ino))
    check(read_file(prefix / "manifest.json", 2 * 1024**2)[1] == manifest_pin)
    return dict(
        profile=PROFILE,
        scope=value["scope"],
        prefix=str(prefix),
        manifest_sha256=manifest_pin["sha256"],
        runtime_config_base64=base64.b64encode(config).decode(),
        manager_library=manager_library,
        GPU_mapping=mapping.record(),
        kubelet_identity=asdict(original),
        cgroup_version=2,
        swap_controller_available=swap_available,
        hugepage_sizes=pages,
        thermal_throttle_cpus=thermal,
        host_searches=searches,
        selinux_enabled=False,
        cgroup_view_restored=True,
        original_native_lifetime_FDs_obtained=False,
        host_writes=0,
        allocation_fence_release_accounting_authority=False,
    )


def main():
    try:
        raw = sys.stdin.buffer.read(32769)
        check(len(raw) <= 32768)
        result = capture(decode_json(raw, "FirstIndependentEnvironmentRejected"))
        print(json.dumps(result))
        return 0
    except Exception:
        print(json.dumps(dict(error="FirstIndependentEnvironmentRejected")))
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
