"""Dedicated operator training routes and bounded all-rank observation identities."""

from typing import Literal
from uuid import UUID

from pydantic import AwareDatetime, Field, model_validator

from gpu_platform_contracts.agent_routes import AgentRoute
from gpu_platform_contracts.planning import DraftError
from gpu_platform_contracts.user_training import require_training_execution
from gpu_platform_contracts.workload_bindings import Digest, NodeBinding, ObjectRef, StorageBinding
from gpu_platform_contracts.workloads import Contract, SecretGrant, StorageGrant


class TrainingAgentRoute(Contract):
    contract: Literal["user-training-route-v1"]
    pool_id: UUID
    scope_id: UUID
    namespace_uid: UUID
    configuration_sha256: Digest
    valid_until: AwareDatetime
    queue: ObjectRef
    nodes: tuple[NodeBinding, ...] = Field(min_length=2, max_length=2)
    gpu_class: Literal["nvidia-full"] | None = None
    gpu_resource: Literal["nvidia.com/gpu"] | None = None
    max_gpu_per_node: int = Field(strict=True, ge=0, le=4, default=4)
    max_processes_per_node: int = Field(strict=True, ge=1, le=4, default=4)
    max_cpu_millicores_per_node: int = Field(strict=True, ge=1, le=32000, default=32000)
    max_memory_bytes_per_node: int = Field(strict=True, ge=1, le=137438953472, default=137438953472)

    checkpoint_profile: Literal["user-checkpoint-v1"] | None = None
    report_profile: Literal["user-training-report-v1"] | None = None

    storage_grants: tuple[StorageGrant, ...] | None = Field(default=None, max_length=256)
    secret_grants: tuple[SecretGrant, ...] | None = Field(default=None, max_length=256)

    @model_validator(mode="after")
    def topology(self):
        if (
            [n.rank for n in self.nodes] != [0, 1]
            or len({n.name for n in self.nodes}) != 2
            or len({n.uid for n in self.nodes}) != 2
            or (self.gpu_class is None) != (self.gpu_resource is None)
            or (self.gpu_class is None and self.max_gpu_per_node != 0)
            or (self.checkpoint_profile is not None and self.report_profile is None)
        ):
            raise ValueError("distinct ordered ranks and matching GPU capability required")
        if len({g.storage_id for g in self.storage_grants or ()}) != len(
            self.storage_grants or ()
        ) or len({g.secret_id for g in self.secret_grants or ()}) != len(self.secret_grants or ()):
            raise ValueError("duplicate route reference grants")
        return self

    def accepts(self, spec, now):
        try:
            spec = require_training_execution(spec)
        except DraftError:
            return False
        storage = {g.storage_id: g for g in self.storage_grants or ()}
        secrets = {g.secret_id: g for g in self.secret_grants or ()}
        r = spec.resources
        return (
            (spec.checkpoint.mode == "none" or self.checkpoint_profile == "user-checkpoint-v1")
            and (spec.reporting.mode == "none" or self.report_profile == "user-training-report-v1")
            and self.pool_id == r.pool_id
            and self.valid_until > now
            and {n.architecture for n in self.nodes} <= {i.architecture for i in spec.images}
            and r.gpu_class == self.gpu_class
            and r.gpu_per_node <= self.max_gpu_per_node
            and r.processes_per_node <= self.max_processes_per_node
            and r.cpu_millicores_per_node <= self.max_cpu_millicores_per_node
            and r.memory_bytes_per_node <= self.max_memory_bytes_per_node
            and all(
                ref.storage_id in storage and (ref.read_only or storage[ref.storage_id].writable)
                for ref in spec.storage_refs
            )
            and all(
                ref.secret_id in secrets and ref.key in secrets[ref.secret_id].keys
                for ref in spec.secret_refs
            )
        )


def parse_route(value):
    cls = TrainingAgentRoute if value.get("contract") == "user-training-route-v1" else AgentRoute
    return cls.model_validate(value)


class TrainingRankReference(Contract):
    job_uid: UUID | None
    pod_uids: tuple[UUID, ...] = Field(max_length=1)
    release_verified: bool = Field(strict=True)
    never_started: bool = Field(strict=True)
    nonexecution_pod_uids: tuple[UUID, ...] = Field(max_length=1)


class TrainingGroupReference(Contract):
    checkpoint_storage: tuple[StorageBinding, ...] | None = Field(
        default=None, min_length=2, max_length=2
    )
    contract: Literal["user-training-group-v1"]
    attempt_id: UUID
    namespace_uid: UUID
    configuration_sha256: Digest
    compiled_sha256: Digest
    revision_sha256: Digest
    policy_sha256: Digest
    podgroup_uid: UUID | None
    service_uid: UUID | None
    network_uid: UUID | None
    ranks: tuple[TrainingRankReference, ...] = Field(min_length=2, max_length=2)
