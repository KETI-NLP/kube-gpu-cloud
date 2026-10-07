"""Pinned GPU node mapping and closed OCI privilege checks, not allocation authority.

The privileged compiler/provisioner MUST separately approve image/rootfs,
command, managed mount content, network namespace and exclusive device custody.
No key, store, new allocation, device open/modprobe/reset or positive provider.
"""

import hashlib
import os
import re
import stat
import subprocess
import time
from dataclasses import asdict, dataclass

from gpu_platform_evidence import canonical, digest
from gpu_platform_evidence.allocation_lifecycle import NodeScope
from gpu_platform_evidence.node_observation import sha, uuid

from gpu_platform_agent.cgroup_devices import CharacterRule, DevicePolicy
from gpu_platform_agent.gpu_inventory import NvidiaInventory
from gpu_platform_agent.node_runtime import bounded_output
from gpu_platform_agent.runtime_image import ImageRootfs
from gpu_platform_agent.runtime_program import ServingProgram
from gpu_platform_agent.scoped_runc import opened, path_parts, sealed_binary
from gpu_platform_agent.scoped_runtime_guard import RuntimeTarget
from gpu_platform_agent.strict_json import decode_json
from gpu_platform_agent.systemd_deadline import local_boot

BASE = {
    "null": (1, 3),
    "zero": (1, 5),
    "full": (1, 7),
    "random": (1, 8),
    "urandom": (1, 9),
    "tty": (5, 0),
}
SHARED = {"nvidiactl", "nvidia-uvm"}
CAPS = {"bounding", "effective", "permitted", "inheritable", "ambient"}
NAMESPACES = {"mount", "pid", "ipc", "uts", "network", "cgroup"}


class GPUSpecError(ValueError):
    def __init__(self):
        super().__init__("RuntimeGPUDeviceSpecRejected")


def check(value):
    if not value:
        raise GPUSpecError()


@dataclass(frozen=True, order=True)
class DeviceNode:
    path: str
    major: int
    minor: int
    device: int
    inode: int
    owner: int
    mode: int

    def __post_init__(self):
        check(type(self.path) is str and self.path.startswith("/dev/"))
        name = self.path[5:]
        check(name in BASE.keys() | SHARED or re.fullmatch(r"nvidia(?:0|[1-9][0-9]{0,2})", name))
        check(
            all(
                type(v) is int and 0 <= v < 2**63
                for v in (self.major, self.minor, self.device, self.inode, self.owner, self.mode)
            )
        )
        check(
            self.owner == 0
            and self.inode > 0
            and stat.S_ISCHR(self.mode)
            and not self.mode & 0o6000
        )
        CharacterRule(self.major, self.minor, "rw")
        check(name not in BASE or (self.major, self.minor) == BASE[name])
        check(not name.startswith("nvidia") or name in SHARED or self.minor == int(name[6:]))

    @classmethod
    def capture(cls, path):
        # Inspect metadata only. Opening GPU/default devices is not necessary.
        check(type(path) is str and path.startswith("/dev/"))
        name = path[5:]
        check(name in BASE.keys() | SHARED or re.fullmatch(r"nvidia(?:0|[1-9][0-9]{0,2})", name))
        with opened("/dev", directory=True) as fd:
            parent = os.fstat(fd)
            check(parent.st_uid == 0 and not parent.st_mode & 0o022)
            value = os.stat(path[5:], dir_fd=fd, follow_symlinks=False)
            return cls(
                path,
                os.major(value.st_rdev),
                os.minor(value.st_rdev),
                value.st_dev,
                value.st_ino,
                value.st_uid,
                value.st_mode,
            )


@dataclass(frozen=True)
class GPUMap:
    scope: NodeScope
    binary: str
    binary_sha256: str
    gpus: tuple[tuple[str, int], ...]
    nodes: tuple[DeviceNode, ...]

    def __post_init__(self):
        check(type(self.scope) is NodeScope)
        path_parts(self.binary)
        sha(self.binary_sha256)
        check(
            type(self.gpus) is tuple
            and 0 < len(self.gpus) <= 64
            and tuple(sorted(self.gpus)) == self.gpus
        )
        for entry in self.gpus:
            check(
                type(entry) is tuple
                and len(entry) == 2
                and type(entry[0]) is str
                and entry[0].startswith("GPU-")
            )
            uuid(entry[0][4:])
            check(type(entry[1]) is int and 0 <= entry[1] < 255)
        check(len({g[0] for g in self.gpus}) == len({g[1] for g in self.gpus}) == len(self.gpus))
        check(type(self.nodes) is tuple and all(type(n) is DeviceNode for n in self.nodes))
        check(tuple(sorted(self.nodes)) == self.nodes)
        expected = {"/dev/" + n for n in BASE.keys() | SHARED} | {
            "/dev/nvidia" + str(n) for _, n in self.gpus
        }
        check({n.path for n in self.nodes} == expected and len(self.nodes) == len(expected))
        check(len({(n.major, n.minor) for n in self.nodes}) == len(self.nodes))
        ctl = next(n for n in self.nodes if n.path == "/dev/nvidiactl")
        check(ctl.minor == 255)
        check(
            all(
                n.major == ctl.major
                for n in self.nodes
                if re.fullmatch(r"/dev/nvidia[0-9]+", n.path)
            )
        )

    def policy(self, devices):
        check(
            type(devices) is tuple
            and devices
            and tuple(sorted(devices)) == devices
            and len(set(devices)) == len(devices)
        )
        pairs = dict(self.gpus)
        check(set(devices) <= pairs.keys())
        paths = {"/dev/" + n for n in BASE.keys() | SHARED} | {
            "/dev/nvidia" + str(pairs[g]) for g in devices
        }
        return DevicePolicy(
            tuple(
                sorted(
                    CharacterRule(n.major, n.minor, "rwm") for n in self.nodes if n.path in paths
                )
            )
        )

    def record(self):
        return asdict(self)

    @classmethod
    def from_record(cls, value):
        check(
            type(value) is dict
            and set(value) == {"scope", "binary", "binary_sha256", "gpus", "nodes"}
        )
        return cls(
            NodeScope(**value["scope"]),
            value["binary"],
            value["binary_sha256"],
            tuple(tuple(g) for g in value["gpus"]),
            tuple(DeviceNode(**n) for n in value["nodes"]),
        )


def capture_mapping(scope, binary, binary_sha256):
    """Two exact inventory reads and original boot/node metadata, no caching."""
    try:
        check(type(scope) is NodeScope and local_boot() == scope.boot_id)
        began = time.monotonic()

        def run(args):
            check(args == [binary, "-q", "-x"])
            with sealed_binary(binary, binary_sha256) as fd:
                with subprocess.Popen(
                    [f"/proc/self/fd/{fd}", "-q", "-x"],
                    pass_fds=(fd,),
                    stdin=subprocess.DEVNULL,
                    stdout=subprocess.PIPE,
                    stderr=subprocess.DEVNULL,
                    env={"PATH": "/usr/bin:/bin", "LANG": "C"},
                    start_new_session=True,
                ) as child:
                    raw, code = bounded_output(child, timeout=8, limit=1048576)
                    check(code == 0)
                    return raw

        reader = NvidiaInventory(binary, run=run)
        first = reader.device_minors()
        paths = {"/dev/" + n for n in BASE.keys() | SHARED} | {
            "/dev/nvidia" + str(n) for _, n in first
        }
        nodes = tuple(sorted(DeviceNode.capture(path) for path in paths))
        check(reader.device_minors() == first and local_boot() == scope.boot_id)
        check(tuple(DeviceNode.capture(n.path) for n in nodes) == nodes)
        check(0 <= time.monotonic() - began <= 30)
        return GPUMap(scope, binary, binary_sha256, first, nodes)
    except Exception:
        raise GPUSpecError() from None


def approved_mounts(mounts, mapping, devices):
    """Existing pure privilege allowlist; no mount/target/native approval."""
    check(type(mapping) is GPUMap)
    mapping.policy(devices)
    check(type(mounts) is list and len(mounts) <= 256 and len(canonical(mounts)) <= 65536)
    destinations = set()
    for m in mounts:
        check(type(m) is dict and set(m) == {"destination", "type", "source", "options"})
        path_parts(m["destination"])
        check(m["destination"] not in destinations)
        destinations.add(m["destination"])
        check(
            m["type"] in {"bind", "proc", "tmpfs", "devpts", "sysfs", "mqueue", "cgroup", "cgroup2"}
        )
        options = m["options"]
        check(type(options) is list and all(type(o) is str and "\x00" not in o for o in options))
        check(not set(options) & {"shared", "rshared", "slave", "rslave", "suid", "dev"})
        check("nosuid" in options)
        if m["type"] in {"sysfs", "cgroup", "cgroup2"} or m["destination"].startswith("/sys"):
            check("ro" in options and "rw" not in options and "nodev" in options)
        if m["type"] == "bind":
            path_parts(m["source"])
            check(m["source"] != "/" and not m["source"].startswith(("/proc", "/sys/fs/cgroup")))
            # A trusted mount allowlist is still not permission to expose
            # host control sockets or another Pod's credentials.
            check(
                m["source"] not in {"/var/run", "/var/lib/rancher", "/var/lib/containerd", "/run"}
                and not m["source"].startswith(
                    ("/var/run/", "/var/lib/rancher/", "/var/lib/containerd/")
                )
            )
            check(
                not m["source"].startswith("/run/")
                or m["source"].startswith("/run/nvidia/driver/")
                and "ro" in options
                and "rw" not in options
            )
            if m["source"].startswith("/dev/") or m["source"] == "/dev":
                paths = {"/dev/" + n for n in BASE.keys() | SHARED} | {
                    "/dev/nvidia" + str(dict(mapping.gpus)[g]) for g in devices
                }
                check(m["source"] in paths)
            check("bind" in options or "rbind" in options)
        else:
            check(
                m["source"] == m["type"]
                or m["type"] in {"cgroup", "cgroup2"}
                and m["source"] == "cgroup"
            )


@dataclass(frozen=True)
class GPUSpec:
    target_sha256: str
    uid: int
    gid: int
    root: str
    mounts_json: str
    network_namespace: str | None
    mapping: GPUMap
    devices: tuple[str, ...]
    program: ServingProgram | None = None
    image: ImageRootfs | None = None

    def __post_init__(self):
        if self.program is not None:
            check(type(self.program) is ServingProgram)
        if self.image is not None:
            check(type(self.image) is ImageRootfs and self.program is not None)
            # Only the shim's fixed relative leaf is supported. spec() MUST
            # resolve it against the pinned native bundle, never process cwd.
            check(self.root == self.image.root or self.root == "rootfs")
        sha(self.target_sha256)
        check(all(type(v) is int and 0 < v < 2**31 for v in (self.uid, self.gid)))
        check(type(self.mapping) is GPUMap)
        self.mapping.policy(self.devices)
        path_parts("/" + self.root if not self.root.startswith("/") else self.root)
        check(type(self.mounts_json) is str and len(self.mounts_json.encode()) <= 65536)
        mounts = decode_json(self.mounts_json.encode(), "approved mounts")
        check(
            type(mounts) is list
            and len(mounts) <= 256
            and canonical(mounts).decode() == self.mounts_json
        )
        approved_mounts(mounts, self.mapping, self.devices)
        if self.network_namespace is not None:
            path_parts(self.network_namespace)

    @property
    def policy(self):
        return self.mapping.policy(self.devices)

    @property
    def sha256(self):
        return digest(self.record())

    def record(self):
        result = {k: v for k, v in asdict(self).items() if k not in {"program", "image"}}
        if self.program is None:
            return result | {"profile": "runtime-gpu-device-spec/v1"}
        if self.image is None:
            return result | {
                "profile": "runtime-gpu-device-spec/v2",
                "program": self.program.record(),
            }
        return result | {
            "profile": "runtime-gpu-device-spec/v3",
            "program": self.program.record(),
            "image": self.image.record(),
        }

    @classmethod
    def from_record(cls, value):
        check(type(value) is dict)
        imaged = value.get("profile") == "runtime-gpu-device-spec/v3"
        upgraded = imaged or value.get("profile") == "runtime-gpu-device-spec/v2"
        check(
            type(value) is dict
            and set(value)
            == {
                "profile",
                "target_sha256",
                "uid",
                "gid",
                "root",
                "mounts_json",
                "network_namespace",
                "mapping",
                "devices",
            }
            | ({"program"} if upgraded else set())
            | ({"image"} if imaged else set())
        )
        check(
            value["profile"]
            in {
                "runtime-gpu-device-spec/v1",
                "runtime-gpu-device-spec/v2",
                "runtime-gpu-device-spec/v3",
            }
        )
        return cls(
            **{
                k: v
                for k, v in value.items()
                if k not in {"profile", "mapping", "devices", "program", "image"}
            },
            mapping=GPUMap.from_record(value["mapping"]),
            devices=tuple(value["devices"]),
            program=ServingProgram.from_record(value["program"]) if upgraded else None,
            image=ImageRootfs.from_record(value["image"]) if imaged else None,
        )

    @classmethod
    def prepare(
        cls,
        target,
        allocation,
        mapping,
        *,
        root,
        mounts,
        network_namespace=None,
        program=None,
        image=None,
    ):
        check(
            type(target) is RuntimeTarget and type(allocation) is dict and type(mapping) is GPUMap
        )
        check(target.matches_allocation(allocation) and mapping.scope == target.scope)
        check(
            all(
                allocation.get(k) == v
                for k, v in {
                    "allocation_id": target.allocation_id,
                    "generation": target.generation,
                    "rank": target.rank,
                    "group_id": target.group_id,
                    "attempt_id": str(target.binding.attempt_id),
                    "pod_uid": target.pod_uid,
                    "container_id": target.container_id,
                    "node_uid": target.scope.node_uid,
                    "boot_id": target.boot_id,
                    "ended_at": None,
                }.items()
            )
        )
        devices = allocation.get("device_uuids")
        check(
            type(devices) is list
            and type(allocation.get("gpu")) is int
            and allocation["gpu"] == len(devices)
        )
        if program is not None:
            check(type(program) is ServingProgram)
            program.binding(target)
            resources = program.draft.spec.resources
            check(resources.gpu_per_node == len(devices))
            check(
                type(allocation.get("cpu")) is int
                and allocation["cpu"] == resources.cpu_millicores_per_node
            )
            check(
                type(allocation.get("memory")) is int
                and allocation["memory"] == resources.memory_bytes_per_node
            )
        if image is not None:
            check(type(image) is ImageRootfs and type(program) is ServingProgram)
            check(image.reference == program.binding(target))
            check(image.architecture == target.binding.nodes[target.rank].architecture)
            check(image.root == root or root == "rootfs")
            image.current()
        return cls(
            target.sha256,
            target.binding.run_as_user,
            target.binding.run_as_group,
            root,
            canonical(mounts).decode(),
            network_namespace,
            mapping,
            tuple(sorted(devices)),
            program,
            image,
        )

    def spec(self, raw, target, *, bundle=None):
        try:
            check(
                type(target) is RuntimeTarget
                and target.sha256 == self.target_sha256
                and target.scope == self.mapping.scope
            )
            check((self.uid, self.gid) == (target.binding.run_as_user, target.binding.run_as_group))
            check(type(raw) is bytes and hashlib.sha256(raw).hexdigest() == target.spec_sha256)
            body = decode_json(raw, "GPU OCI spec")
            if self.program is not None:
                self.program.spec(body, target)
                check(self.program.draft.spec.resources.gpu_per_node == len(self.devices))
            if self.image is not None:
                check(self.program is not None)
                assert self.program is not None
                check(self.image.reference == self.program.binding(target))
                check(self.image.architecture == target.binding.nodes[target.rank].architecture)
                if self.root == "rootfs":
                    path_parts(bundle)
                    check(self.image.root == bundle + "/rootfs")
                self.image.current()
            check(
                type(body) is dict
                and body.keys()
                <= {"ociVersion", "process", "root", "hostname", "mounts", "linux", "annotations"}
            )
            check(body.get("ociVersion") in {"1.0.0", "1.0.1", "1.0.2", "1.1.0", "1.2.0"})
            check(
                body.get("root") == {"path": self.root, "readonly": True}
                and body["root"]["readonly"] is True
            )
            check(canonical(body.get("mounts")) == self.mounts_json.encode())
            for mount in body["mounts"]:
                source = mount["source"]
                if mount["type"] == "bind" and source.startswith("/var/lib/kubelet/pods/"):
                    check(source.split("/")[5] == target.pod_uid)
            process = body["process"]
            check(
                type(process) is dict
                and process.keys()
                <= {
                    "terminal",
                    "user",
                    "args",
                    "env",
                    "cwd",
                    "capabilities",
                    "noNewPrivileges",
                    "rlimits",
                    "apparmorProfile",
                    "selinuxLabel",
                    "oomScoreAdj",
                }
            )
            check(
                type(process) is dict
                and process.get("noNewPrivileges") is True
                and process.get("terminal", False) is False
            )
            caps = process.get("capabilities")
            check(
                type(caps) is dict and caps.keys() <= CAPS and all(v == [] for v in caps.values())
            )
            user = process["user"]
            check(type(user) is dict and user.keys() <= {"uid", "gid", "additionalGids", "umask"})
            check(
                type(user.get("uid")) is int
                and type(user.get("gid")) is int
                and user["uid"] == self.uid
                and user["gid"] == self.gid
            )
            check(
                type(user.get("additionalGids", [])) is list
                and all(type(g) is int and g == self.gid for g in user.get("additionalGids", []))
            )
            linux = body["linux"]
            check(
                type(linux) is dict
                and linux.keys()
                <= {
                    "namespaces",
                    "cgroupsPath",
                    "devices",
                    "resources",
                    "maskedPaths",
                    "readonlyPaths",
                    "seccomp",
                    "rootfsPropagation",
                    "mountLabel",
                }
            )
            check(linux.get("rootfsPropagation", "private") in {"private", "rprivate"})
            namespaces = linux["namespaces"]
            expected = [
                {"type": n}
                | (
                    {"path": self.network_namespace}
                    if n == "network" and self.network_namespace
                    else {}
                )
                for n in sorted(NAMESPACES)
            ]
            check(
                type(namespaces) is list and sorted(namespaces, key=lambda n: n["type"]) == expected
            )
            nodes = {n.path: n for n in self.mapping.nodes}
            selected = {"/dev/nvidia" + str(dict(self.mapping.gpus)[g]) for g in self.devices} | {
                "/dev/" + n for n in BASE.keys() | SHARED
            }
            definitions = linux.get("devices", [])
            check(type(definitions) is list and len(definitions) <= len(selected))
            seen = set()
            for d in definitions:
                check(
                    type(d) is dict
                    and d.keys() <= {"path", "type", "major", "minor", "fileMode", "uid", "gid"}
                )
                check(d.get("path") in selected and d["path"] not in seen and d.get("type") == "c")
                seen.add(d["path"])
                node = nodes[d["path"]]
                check(
                    type(d.get("major")) is int
                    and type(d.get("minor")) is int
                    and (d["major"], d["minor"]) == (node.major, node.minor)
                )
            check(selected - {"/dev/" + n for n in BASE} <= seen)
            rules = linux.get("resources", {}).get("devices", [])
            check(type(rules) is list and len(rules) <= 65)
            for rule in rules:
                check(
                    type(rule) is dict
                    and rule.keys() <= {"allow", "type", "major", "minor", "access"}
                )
                check(type(rule.get("allow")) is bool)
                if rule["allow"]:
                    check(rule.get("type") == "c")
                    requested = CharacterRule(rule["major"], rule["minor"], rule["access"])
                    check(
                        any(
                            (r.major, r.minor) == (requested.major, requested.minor)
                            and not requested.mask & ~r.mask
                            for r in self.policy.rules
                        )
                    )
            check(
                capture_mapping(self.mapping.scope, self.mapping.binary, self.mapping.binary_sha256)
                == self.mapping
            )
            return {
                "spec_sha256": target.spec_sha256,
                "device_policy_sha256": self.policy.sha256,
                "allocation_authority_verified": False,
                "physical_release_verified": False,
                "settlement_authorized": False,
            }
        except Exception:
            raise GPUSpecError() from None
