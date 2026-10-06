"""Pre-CID host installation identity, not a member/allocator/fence grant."""

import json
from dataclasses import asdict, dataclass

from gpu_platform_evidence import canonical, digest
from gpu_platform_evidence.allocation_lifecycle import NodeScope
from gpu_platform_evidence.node_observation import sha, shape, uuid

from gpu_platform_agent.runtime_cri_peer import ShimIdentity
from gpu_platform_agent.runtime_gpu_slice import managed_parent

PROFILE = "gpu-platform-original-gpu-host-install/v1"
ROLES = ("parent", "creator")


def check(value):
    if not value:
        raise ValueError("RuntimeGPUHostInstallRejected")


def identity(value):
    shape(value, "pid parent_pid start_ticks boot_id uid gid executable_sha256 cgroup namespaces")
    fields = dict(value)
    fields["namespaces"] = tuple(tuple(pair) for pair in fields["namespaces"])
    return ShimIdentity(**fields)


def validate(value, header):
    shape(value, "profile attempt_id manifest_digest cluster_uid node_uid boot_id controller init")
    check(value["profile"] == PROFILE)
    for name in ("attempt_id", "cluster_uid", "node_uid", "boot_id"):
        uuid(value[name])
    sha(value["manifest_digest"])
    check(
        all(
            value[k] == header[k]
            for k in ("attempt_id", "manifest_digest", "cluster_uid", "node_uid", "boot_id")
        )
    )
    controller, init = identity(value["controller"]), identity(value["init"])
    check(controller.pid > 1 and controller.uid == controller.gid == 0)
    check(init.pid == 1 and init.parent_pid == init.uid == init.gid == 0)
    check(controller.boot_id == init.boot_id == value["boot_id"])
    check(controller.namespaces[1:] == init.namespaces[1:])
    return value


@dataclass(frozen=True)
class GPUHostPlan:
    scope: NodeScope
    attempt_id: str
    manifest_digest: str
    controller: ShimIdentity
    init: ShimIdentity

    def __post_init__(self):
        check(
            type(self.scope) is NodeScope
            and type(self.controller) is type(self.init) is ShimIdentity
        )
        validate(self.record(), self.record())

    def record(self):
        return json.loads(
            canonical(
                {
                    "profile": PROFILE,
                    "attempt_id": self.attempt_id,
                    "manifest_digest": self.manifest_digest,
                    **asdict(self.scope),
                    "controller": asdict(self.controller),
                    "init": asdict(self.init),
                }
            )
        )

    @property
    def sha256(self):
        return digest(self.record())

    @property
    def parent_unit(self):
        return managed_parent(self.scope).rsplit("/", 1)[1]

    @property
    def creator_unit(self):
        return "gp-gpucreator" + self.sha256 + ".scope"

    @property
    def address(self):
        return "unix:path=/run/systemd/private"

    def unit(self, role):
        check(role in ROLES)
        return self.parent_unit if role == "parent" else self.creator_unit

    def group(self, role):
        check(role in ROLES)
        return managed_parent(self.scope) + ("" if role == "parent" else "/" + self.creator_unit)

    def description(self, role):
        check(role in ROLES)
        return PROFILE + ":" + self.sha256 + ":" + role

    def properties(self, role):
        result = [("Description", "s", self.description(role))]
        if role == "creator":
            result += [
                ("Slice", "s", self.parent_unit),
                ("Delegate", "b", True),
                ("PIDs", "au", [self.controller.pid]),
            ]
        return result


def response(plan, role, value):
    check(role in ROLES)
    shape(
        value,
        "unit invocation cgroup cgroup_identity" + (" controller" if role == "creator" else ""),
    )
    declared = GPUHostPlan(
        NodeScope(plan["cluster_uid"], plan["node_uid"], plan["boot_id"]),
        plan["attempt_id"],
        plan["manifest_digest"],
        identity(plan["controller"]),
        identity(plan["init"]),
    )
    check(value["unit"] == declared.unit(role) and value["cgroup"] == declared.group(role))
    pin = value["invocation"]
    check(
        type(pin) is str
        and len(pin) == 32
        and pin != "0" * 32
        and all(c in "0123456789abcdef" for c in pin)
    )
    shape(value["cgroup_identity"], "device inode owner group mode")
    fields = value["cgroup_identity"]
    check(all(type(v) is int and v >= 0 for v in fields.values()))
    check(
        fields["inode"] > 0
        and fields["owner"] == fields["group"] == 0
        and fields["mode"] & 0o170000 == 0o040000
        and not fields["mode"] & 0o022
    )
    if role == "creator":
        before, after = declared.controller, identity(value["controller"])
        check(after.cgroup == declared.group(role))
        check(
            {k: v for k, v in asdict(after).items() if k != "cgroup"}
            == {k: v for k, v in asdict(before).items() if k != "cgroup"}
        )
    return value
