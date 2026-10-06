"""Bounded original pause execution inputs, never a GPU allocation or grant.

Installer-owned image/config/OCI and the accepted original store receipt are
required. No spec is rewritten, no image is pulled and no positive reader exists
here. Native effects still enter the existing guard and signed dispatch journal.
"""

import hashlib
from dataclasses import asdict, dataclass, replace

from gpu_platform_contracts.workload_bindings import WorkloadBinding
from gpu_platform_evidence import canonical, digest
from gpu_platform_evidence.allocation_lifecycle import NodeScope
from gpu_platform_evidence.node_observation import sha

from gpu_platform_agent.runtime_image import ImageRootfs
from gpu_platform_agent.runtime_sandbox_member import SandboxMemberTarget
from gpu_platform_agent.runtime_sandbox_user import SandboxUserPolicy
from gpu_platform_agent.strict_json import decode_json

PROFILE = "gpu-platform-runtime-sandbox-execution/v1"
BASE_DEVICES = {(1, 3), (1, 5), (1, 7), (1, 8), (1, 9), (5, 0)}
DEADLINE_NAMINGS = {"receipt-v1", "original-cid-v1"}


class SandboxExecutionError(ValueError):
    def __init__(self):
        super().__init__("RuntimeSandboxExecutionRejected")


def check(value):
    if not value:
        raise SandboxExecutionError()


def sandbox_program(image_config, user_policy=None):
    """Same bounded image command policy for approval rendering and execution."""
    check(type(image_config) is bytes and 0 < len(image_config) <= 1048576)
    config = decode_json(image_config, PROFILE)
    check(config["os"] == "linux" and config["architecture"] in {"amd64", "arm64"})
    program = config["config"]
    args = program.get("Entrypoint", []) + program.get("Cmd", [])
    check(type(args) is list and 0 < len(args) <= 16)
    check(all(type(a) is str and a and "\x00" not in a for a in args))
    check(args[0].startswith("/"))
    if user_policy is None:
        check(program.get("User", "") in {"", "0", "0:0"})
    else:
        check(type(user_policy) is SandboxUserPolicy)
        user_policy.image(program.get("User", ""))
    env = program.get("Env", [])
    check(type(env) is list and len(env) <= 32)
    check(all(type(e) is str and "=" in e and "\x00" not in e for e in env))
    check(len({e.split("=", 1)[0] for e in env}) == len(env))
    cwd = program.get("WorkingDir") or "/"
    check(type(cwd) is str and cwd.startswith("/") and "\x00" not in cwd)
    return config["architecture"], args, env, cwd


@dataclass(frozen=True, repr=False)
class SandboxExecutionTarget:
    member: SandboxMemberTarget
    receipt_sha256: str
    container_id: str
    spec_sha256: str
    policy_sha256: str
    deadline_naming: str = "receipt-v1"

    def __post_init__(self):
        check(type(self.member) is SandboxMemberTarget)
        for name in ("receipt_sha256", "container_id", "spec_sha256", "policy_sha256"):
            sha(getattr(self, name))
        check(self.deadline_naming in DEADLINE_NAMINGS)

    def __repr__(self):
        return "SandboxExecutionTarget()"

    @property
    def binding(self):
        return self.member.binding

    @property
    def scope(self):
        return self.member.scope

    @property
    def start_before(self):
        return self.member.start_before

    def detached(self):
        return replace(
            self,
            member=replace(
                self.member,
                binding=WorkloadBinding.model_validate_json(self.binding.model_dump_json()),
            ),
        )

    def record(self):
        value = {
            "profile": PROFILE,
            "member": self.member.record(),
            **{k: getattr(self, k) for k in self.__dataclass_fields__ if k != "member"},
        }
        if self.deadline_naming == "receipt-v1":
            value.pop("deadline_naming")  # Preserve every legacy signed target byte.
        return value

    @property
    def sha256(self):
        return digest(self.record())

    @classmethod
    def from_record(cls, value):
        try:
            fields = {"profile", *cls.__dataclass_fields__}
            check(type(value) is dict and set(value) in (fields, fields - {"deadline_naming"}))
            check("deadline_naming" not in value or value["deadline_naming"] == "original-cid-v1")
            check(value["profile"] == PROFILE)
            data = {k: v for k, v in value.items() if k != "profile"}
            data["member"] = SandboxMemberTarget.from_record(data["member"])
            result = cls(**data)
            check(result.record() == value)
            return result
        except Exception:
            raise SandboxExecutionError() from None


@dataclass(frozen=True)
class CurrentSandboxRuntime:
    """Explicit trusted native read under custody, not central preparation/ACK.

    CPU launch needs original source and independent deadline, not allocation.
    Owned cleanup still needs current permission and ownership, not NewAdmission.
    """

    target_sha256: str
    scope: NodeScope
    permission_current: bool
    ownership_current: bool
    source_current: bool
    independent_deadline_current: bool
    launch_fenced: bool

    def __post_init__(self):
        sha(self.target_sha256)
        check(type(self.scope) is NodeScope)
        for name in tuple(self.__dataclass_fields__)[2:]:
            check(type(getattr(self, name)) is bool)


@dataclass(frozen=True, repr=False)
class SandboxSpec:
    member_sha256: str
    receipt_sha256: str
    container_id: str
    spec_sha256: str
    image: ImageRootfs
    image_config_json: str
    bundle: str
    network_namespace: str
    cpu_milli: int
    memory_bytes: int
    deadline_parent_group: str | None = None
    user_policy: SandboxUserPolicy | None = None

    def __repr__(self):
        return "SandboxSpec()"

    @property
    def sha256(self):
        value = asdict(self) | {"profile": PROFILE + "-policy"}
        if self.deadline_parent_group is None:
            value.pop("deadline_parent_group")
        if self.user_policy is None:
            value.pop("user_policy")
        else:
            value["user_policy"] = self.user_policy.record()
        return digest(value)

    def record(self):
        value = asdict(self) | {"image": self.image.record(), "profile": PROFILE + "-policy"}
        if self.deadline_parent_group is None:
            value.pop("deadline_parent_group")
        if self.user_policy is None:
            value.pop("user_policy")
        else:
            value["user_policy"] = self.user_policy.record()
        return value

    def binding(self, target, *, bundle):
        """Pure retained input binding, NOT a fresh image/source/OS read.

        Bootstrap Owned recovery must still work with vanished config/rootfs.
        Admission separately calls spec() and image.current() under custody.
        """
        check(type(target) is SandboxExecutionTarget and type(self.image) is ImageRootfs)
        check(bundle == self.bundle and self.image.root == bundle + "/rootfs")
        check(target.member.sha256 == self.member_sha256)
        check(target.receipt_sha256 == self.receipt_sha256)
        check(target.container_id == self.container_id and target.spec_sha256 == self.spec_sha256)
        check(target.policy_sha256 == self.sha256)
        check(self.image.architecture == target.binding.nodes[target.member.rank].architecture)
        check(type(self.image_config_json) is str)
        if self.user_policy is not None:
            check(type(self.user_policy) is SandboxUserPolicy)
            check(self.user_policy.member_sha256 == self.member_sha256)
            self.user_policy.validate()
        check(
            hashlib.sha256(self.image_config_json.encode()).hexdigest() == self.image.config_sha256
        )
        check(type(self.cpu_milli) is int and 1 <= self.cpu_milli <= 1000)
        check(type(self.memory_bytes) is int and 4 * 1024**2 <= self.memory_bytes <= 256 * 1024**2)
        check(type(self.network_namespace) is str and self.network_namespace.startswith("/"))
        check("\x00" not in self.network_namespace)
        if self.deadline_parent_group is not None:
            from gpu_platform_agent.systemd_deadline import sandbox_service

            check(
                self.deadline_parent_group
                == "/system.slice/"
                + sandbox_service(
                    target.member,
                    target.receipt_sha256,
                    target.container_id,
                    naming=target.deadline_naming,
                )
            )
        else:
            check(target.deadline_naming == "receipt-v1")

    @classmethod
    def from_record(cls, value):
        try:
            fields = {"profile", *cls.__dataclass_fields__}
            check(
                type(value) is dict
                and fields - {"deadline_parent_group", "user_policy"} <= set(value) <= fields
            )
            check(
                "deadline_parent_group" not in value or type(value["deadline_parent_group"]) is str
            )
            check(value["profile"] == PROFILE + "-policy")
            data = {k: v for k, v in value.items() if k != "profile"}
            data["image"] = ImageRootfs.from_record(data["image"])
            if "user_policy" in data:
                data["user_policy"] = SandboxUserPolicy.from_record(data["user_policy"])
            result = cls(**data)
            check(result.record() == value)
            return result
        except Exception:
            raise SandboxExecutionError() from None

    def spec(self, raw, target, *, bundle):
        """Recheck exact original bytes and materialized image before/after I/O."""
        try:
            self.binding(target, bundle=bundle)
            check(type(raw) is bytes and self.spec_sha256 == hashlib.sha256(raw).hexdigest())
            config_raw = self.image_config_json.encode()
            architecture, args, env, cwd = sandbox_program(config_raw, self.user_policy)
            check(architecture == self.image.architecture)
            body = decode_json(raw, PROFILE)
            check(set(body) == {"ociVersion", "root", "process", "linux", "mounts"})
            check(body["ociVersion"] in {"1.0.2", "1.1.0"})
            check(canonical(body["root"]) == canonical({"path": "rootfs", "readonly": True}))
            process = body["process"]
            check(
                set(process)
                == {"terminal", "args", "env", "cwd", "user", "capabilities", "noNewPrivileges"}
            )
            check(process["terminal"] is False and process["noNewPrivileges"] is True)
            check(process["args"] == args and process["env"] == env)
            check(process["cwd"] == cwd)
            expected_user = (
                {"uid": 0, "gid": 0} if self.user_policy is None else self.user_policy.process()
            )
            check(canonical(process["user"]) == canonical(expected_user))
            check(
                process["capabilities"]
                == {k: [] for k in ("bounding", "effective", "permitted", "inheritable", "ambient")}
            )
            linux = body["linux"]
            check(set(linux) == {"namespaces", "resources", "devices", "cgroupsPath"})
            parent = (
                "/gpu-platform"
                if self.deadline_parent_group is None
                else self.deadline_parent_group
            )
            check(linux["cgroupsPath"] == parent + "/pause-" + self.container_id)
            expected = [{"type": k} for k in ("mount", "pid", "ipc", "uts", "cgroup")]
            check(
                linux["namespaces"]
                == expected + [{"type": "network", "path": self.network_namespace}]
            )
            check(linux["devices"] == [] and body["mounts"] == [])
            # Deny all by default; only six standard character pairs. No GPU,
            # wildcard allow, device creation, host bind or alternate namespace.
            rules = [{"allow": False, "access": "rwm"}] + [
                {"allow": True, "type": "c", "major": a, "minor": b, "access": "rw"}
                for a, b in sorted(BASE_DEVICES)
            ]
            check(
                canonical(linux["resources"])
                == canonical(
                    {
                        "cpu": {"period": 100000, "quota": self.cpu_milli * 100},
                        "memory": {"limit": self.memory_bytes},
                        "devices": rules,
                    }
                )
            )
            self.image.current()
        except Exception:
            raise SandboxExecutionError() from None


def prepare(
    preparation,
    *,
    image,
    image_config,
    raw_spec,
    bundle,
    network_namespace,
    cpu_milli,
    memory_bytes,
    deadline_parent_group=None,
    deadline_naming="receipt-v1",
    user_policy=None,
):
    """Same original member lease/graph, no native rights inferred from readiness.

    This bounded profile currently has no mounts/capabilities. Unsupported
    original upstream OCI is rejected, never silently rewritten or downgraded.
    """
    from gpu_platform_agent.runtime_sandbox_member import OriginalSandboxMemberPreparation

    check(type(preparation) is OriginalSandboxMemberPreparation)
    with preparation.mutex:
        try:
            with preparation.creation_lease(preparation.target):
                preparation._refresh()
                receipt = decode_json(preparation.graph.receipt, PROFILE)
                check(type(image_config) is bytes and len(image_config) <= 1024 * 1024)
                check(type(raw_spec) is bytes and 0 < len(raw_spec) <= 1024 * 1024)
                policy = SandboxSpec(
                    preparation.target.sha256,
                    digest(receipt),
                    receipt["container_id"],
                    hashlib.sha256(raw_spec).hexdigest(),
                    image,
                    image_config.decode(),
                    bundle,
                    network_namespace,
                    cpu_milli,
                    memory_bytes,
                    deadline_parent_group,
                    user_policy,
                )
                target = SandboxExecutionTarget(
                    preparation.target,
                    policy.receipt_sha256,
                    policy.container_id,
                    policy.spec_sha256,
                    policy.sha256,
                    deadline_naming,
                ).detached()
                policy.spec(raw_spec, target, bundle=bundle)
                preparation._refresh()
                return target, policy
        except Exception:
            preparation.lost = True
            raise SandboxExecutionError() from None


def validate_preparation_current(current, target, *, now):
    """Effects-free custody/OS installation admission, NOT Create/Start permission.

    Every other original admission gate is kept; the actual runtime guard still
    independently requires deadline currentness after successful OS receipts.
    """
    from gpu_platform_agent.scoped_runtime_guard import validate_current

    check(type(target) is SandboxExecutionTarget)
    validate_current(current, target, launch=False, now=now)
    check(current.scope == target.scope and current.source_current and not current.launch_fenced)
    b = target.binding
    check(b.issued_at <= now < b.expires_at <= b.deadline and now < target.start_before)
