"""User-chosen workload intent and offline policy snapshots, not execution admission."""

import posixpath
from typing import Annotated, Literal
from uuid import UUID

from pydantic import (
    AfterValidator,
    AwareDatetime,
    BaseModel,
    ConfigDict,
    Field,
    StringConstraints,
    field_validator,
    model_validator,
)


def no_nul(value: str) -> str:
    if "\x00" in value:
        raise ValueError("NUL is not allowed")
    return value


Text = Annotated[str, StringConstraints(strict=True, max_length=8192), AfterValidator(no_nul)]
Name = Annotated[str, StringConstraints(pattern=r"^[a-z][a-z0-9-]{0,62}$", strict=True)]
EnvName = Annotated[str, StringConstraints(pattern=r"^[A-Za-z_][A-Za-z0-9_]{0,127}$", strict=True)]
Architecture = Literal["amd64", "arm64"]
# Explicit registry and digest are required; tags/URLs/ambient registry aliases aren't resolved.
PinnedImage = Annotated[
    str,
    StringConstraints(
        strict=True,
        max_length=512,
        pattern=r"^[a-z0-9]+(?:[.-][a-z0-9]+)*(?::[1-9][0-9]{0,4})?/"
        r"[a-z0-9]+(?:[._-][a-z0-9]+)*(?:/[a-z0-9]+(?:[._-][a-z0-9]+)*)*"
        r"@sha256:[a-f0-9]{64}$",
    ),
]


class Contract(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True, revalidate_instances="always")


def absolute_path(value: str) -> str:
    if (
        not value.startswith("/")
        or value.startswith("//")
        or posixpath.normpath(value) != value
        or ".." in value.split("/")
        or any(ord(c) < 32 or ord(c) == 127 for c in value)
    ):
        raise ValueError("canonical absolute container path required")
    return value


class Image(Contract):
    architecture: Architecture
    reference: PinnedImage

    @field_validator("reference")
    @classmethod
    def port(cls, value):
        registry = value.split("/", 1)[0]
        if ":" in registry and int(registry.rsplit(":", 1)[1]) > 65535:
            raise ValueError("invalid registry port")
        return value


class Environment(Contract):
    name: EnvName
    value: Text


class SecretReference(Contract):
    environment_name: EnvName
    secret_id: UUID
    key: Annotated[str, StringConstraints(pattern=r"^[A-Za-z0-9_.-]{1,128}$", strict=True)]


class StorageReference(Contract):
    storage_id: UUID
    purpose: Literal["data", "model", "output", "checkpoint"]
    mount_path: Annotated[str, StringConstraints(strict=True, max_length=1024)]
    read_only: bool = Field(strict=True, default=True)

    @field_validator("mount_path")
    @classmethod
    def mount(cls, value):
        absolute_path(value)
        reserved = ("/proc", "/sys", "/dev", "/run/gpu-platform", "/var/run/secrets")
        if value == "/" or any(
            value == root or value.startswith(root + "/") or root.startswith(value + "/")
            for root in reserved
        ):
            raise ValueError("mount overlaps runtime-owned paths")
        return value

    @model_validator(mode="after")
    def writable_output(self):
        if self.purpose in {"output", "checkpoint"} and self.read_only:
            raise ValueError("output/checkpoint storage must be writable")
        return self


class Resources(Contract):
    pool_id: UUID
    nodes: int = Field(strict=True, ge=1, le=1024)
    processes_per_node: int = Field(strict=True, ge=1, le=256, default=1)
    gpu_per_node: int = Field(strict=True, ge=0, le=256)
    cpu_millicores_per_node: int = Field(strict=True, ge=1, le=1_000_000)
    memory_bytes_per_node: int = Field(strict=True, ge=1, le=2**50)
    gpu_class: Name | None = None
    sharing: Literal["exclusive"] = "exclusive"

    @model_validator(mode="after")
    def gpu_class_required(self):
        if (self.gpu_per_node > 0) != (self.gpu_class is not None):
            raise ValueError("GPU class must be specified exactly when GPUs are requested")
        return self


class Reporting(Contract):
    mode: Literal["none", "sdk-v1"] = "none"


class Checkpoint(Contract):
    mode: Literal["none", "sdk-v1"] = "none"
    storage_id: UUID | None = None

    @model_validator(mode="after")
    def reference(self):
        if (self.mode != "none") != (self.storage_id is not None):
            raise ValueError("checkpoint mode requires exactly one storage reference")
        return self


class WorkloadSpec(Contract):
    contract: Literal["user-workload-v1"]
    project_id: UUID
    kind: Literal["batch", "training", "serving"]
    adapter: Name
    images: tuple[Image, ...] = Field(min_length=1, max_length=2)
    argv: tuple[Text, ...] = Field(min_length=1, max_length=256)
    working_directory: Annotated[str, StringConstraints(strict=True, max_length=1024)] = (
        "/workspace"
    )
    environment: tuple[Environment, ...] = Field(default=(), max_length=128)
    secret_refs: tuple[SecretReference, ...] = Field(default=(), max_length=64)
    storage_refs: tuple[StorageReference, ...] = Field(default=(), max_length=64)
    resources: Resources
    max_allocated_seconds: int = Field(strict=True, ge=1, le=604800)
    network_profile: Name
    reporting: Reporting = Field(default_factory=Reporting)
    checkpoint: Checkpoint = Field(default_factory=Checkpoint)

    @field_validator("working_directory")
    @classmethod
    def directory(cls, value):
        return absolute_path(value)

    @model_validator(mode="after")
    def consistent(self):
        if not self.argv[0] or sum(len(a.encode("utf-8")) for a in self.argv) > 65536:
            raise ValueError("nonempty executable and bounded argv required")
        if sum(len(e.value.encode("utf-8")) for e in self.environment) > 65536:
            raise ValueError("environment too large")
        if len({i.architecture for i in self.images}) != len(self.images):
            raise ValueError("duplicate image architecture")
        names = [e.name for e in self.environment] + [r.environment_name for r in self.secret_refs]
        reserved = {
            "RANK",
            "LOCAL_RANK",
            "WORLD_SIZE",
            "LOCAL_WORLD_SIZE",
            "MASTER_ADDR",
            "MASTER_PORT",
            "NODE_RANK",
            "GROUP_RANK",
            "CUDA_VISIBLE_DEVICES",
            "NVIDIA_VISIBLE_DEVICES",
            "NVIDIA_DRIVER_CAPABILITIES",
        }
        if len(set(names)) != len(names) or any(
            n in reserved or n.startswith(("GPU_PLATFORM_", "TORCHELASTIC_", "LWS_")) for n in names
        ):
            raise ValueError("duplicate or runtime-owned environment name")
        paths = sorted(r.mount_path for r in self.storage_refs)
        if any(
            b == a or b.startswith(a + "/") for i, a in enumerate(paths) for b in paths[i + 1 :]
        ):
            raise ValueError("overlapping storage mounts")
        if self.checkpoint.mode != "none" and (
            self.reporting.mode != "sdk-v1"
            or not any(
                r.storage_id == self.checkpoint.storage_id
                and r.purpose == "checkpoint"
                and not r.read_only
                for r in self.storage_refs
            )
        ):
            raise ValueError("checkpoint requires SDK reports and writable checkpoint storage")
        return self


class StorageGrant(Contract):
    storage_id: UUID
    writable: bool = Field(strict=True)


class SecretGrant(Contract):
    secret_id: UUID
    keys: tuple[str, ...] = Field(min_length=1, max_length=128)


class ResourceCeiling(Contract):
    nodes: int = Field(strict=True, ge=0, le=1024)
    gpu: int = Field(strict=True, ge=0, le=262144)
    cpu_millicores: int = Field(strict=True, ge=0, le=1024000000)
    memory_bytes: int = Field(strict=True, ge=0, le=2**60)
    max_allocated_seconds: int = Field(strict=True, ge=0, le=604800)


class PolicySnapshot(Contract):
    """Untrusted offline preview input; authoritative admission must reload current policy."""

    contract: Literal["user-workload-policy-v1"]
    project_id: UUID
    pool_id: UUID
    revision: int = Field(strict=True, ge=1, le=2**63 - 1)
    expires_at: AwareDatetime
    allowed_adapters: tuple[Name, ...] = Field(max_length=32)
    allowed_registries: tuple[
        Annotated[str, StringConstraints(strict=True, max_length=256)], ...
    ] = Field(max_length=64)
    allowed_architectures: tuple[Architecture, ...] = Field(max_length=2)
    allowed_gpu_classes: tuple[Name, ...] = Field(max_length=64)
    allowed_network_profiles: tuple[Name, ...] = Field(max_length=64)
    storage_grants: tuple[StorageGrant, ...] = Field(default=(), max_length=256)
    secret_grants: tuple[SecretGrant, ...] = Field(default=(), max_length=256)
    ceiling: ResourceCeiling

    @model_validator(mode="after")
    def distinct_grants(self):
        if len({g.storage_id for g in self.storage_grants}) != len(self.storage_grants) or len(
            {g.secret_id for g in self.secret_grants}
        ) != len(self.secret_grants):
            raise ValueError("duplicate reference grants")
        return self
