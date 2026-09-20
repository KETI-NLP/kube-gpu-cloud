"""Explicit initial execution capability; arbitrary image/argv, bounded CPU resources."""

from pydantic import BaseModel, ConfigDict, Field, model_validator

from gpu_platform_contracts.planning import DraftError
from gpu_platform_contracts.workload_bindings import SecretBinding, StorageBinding
from gpu_platform_contracts.workloads import WorkloadSpec

RUNTIME = "kubernetes-user-cpu-experimental"


class ApprovedStorage(StorageBinding):
    writable: bool = Field(strict=True, default=False)


class ApprovedSecret(SecretBinding):
    keys: tuple[str, ...] = Field(min_length=1, max_length=128)


class UserCpuReferences(BaseModel):
    """Trusted operator configuration, never supplied by a workload author."""

    model_config = ConfigDict(extra="forbid", frozen=True)
    storage: tuple[ApprovedStorage, ...] = Field(default=(), max_length=256)
    secrets: tuple[ApprovedSecret, ...] = Field(default=(), max_length=256)

    @model_validator(mode="after")
    def unambiguous(self):
        if any(r.rank != 0 for r in self.storage):
            raise ValueError("single rank storage required")
        for values, attributes in (
            (self.storage, ("storage_id", "claim.name", "claim.uid", "volume.name", "volume.uid")),
            (self.secrets, ("secret_id", "object.name", "object.uid")),
        ):
            for attribute in attributes:
                identities = []
                for value in values:
                    for part in attribute.split("."):
                        value = getattr(value, part)
                    identities.append(value)
                if len(set(identities)) != len(identities):
                    raise ValueError("duplicate reference mapping")
        return self

    def resolve(self, spec):
        storage = {r.storage_id: r for r in self.storage}
        secrets = {r.secret_id: r for r in self.secrets}
        if any(
            r.storage_id not in storage or (not r.read_only and not storage[r.storage_id].writable)
            for r in spec.storage_refs
        ) or any(
            r.secret_id not in secrets or r.key not in secrets[r.secret_id].keys
            for r in spec.secret_refs
        ):
            raise DraftError("UserCpuReferenceUnavailable", ("references",))
        return {
            "storage": [
                storage[key].model_dump(mode="json", exclude={"writable"})
                for key in sorted({r.storage_id for r in spec.storage_refs})
            ],
            "secrets": [
                secrets[key].model_dump(mode="json", exclude={"keys"})
                for key in sorted({r.secret_id for r in spec.secret_refs})
            ],
        }


def require_cpu_execution(spec):
    s = WorkloadSpec.model_validate(spec)
    if not (
        s.adapter == "container-v1"
        and s.resources.nodes == 1
        and s.resources.gpu_per_node == 0
        and s.resources.gpu_class is None
        and s.resources.cpu_millicores_per_node <= 32000
        and s.resources.memory_bytes_per_node <= 137438953472
        and s.max_allocated_seconds <= 60
        and s.reporting.mode == "none"
        and s.checkpoint.mode == "none"
    ):
        raise DraftError("UserCpuCapabilityUnavailable", ("adapter",))
    return s
