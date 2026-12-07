"""Operator-resolved names and UIDs for offline compilation; not admission authority."""

from typing import Annotated, Literal
from uuid import UUID

from pydantic import AwareDatetime, Field, IPvAnyAddress, StringConstraints, model_validator

from gpu_platform_contracts.serving_scopes import (
    DRA_TEMPLATE,
    ServingScopePodDefaults,
    ServingScopeResources,
)
from gpu_platform_contracts.workloads import Architecture, Contract, Name

KubeName = Annotated[
    str, StringConstraints(strict=True, pattern=r"^[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?$")
]
Digest = Annotated[str, StringConstraints(strict=True, pattern=r"^[a-f0-9]{64}$")]


class ObjectRef(Contract):
    name: KubeName
    uid: UUID


class ServingRuntimeClassBinding(Contract):
    """CRI selector identity, never allocation, deadline or fence authority."""

    contract: Literal["user-serving-runtime-class-v1"]
    object: ObjectRef
    handler: KubeName


class NodeBinding(ObjectRef):
    rank: int = Field(strict=True, ge=0, le=1023)
    architecture: Architecture


class StorageBinding(Contract):
    storage_id: UUID
    rank: int = Field(strict=True, ge=0, le=1023)
    claim: ObjectRef
    volume: ObjectRef
    access_mode: Literal["ReadWriteOnce", "ReadWriteOncePod", "ReadOnlyMany", "ReadWriteMany"]


class SecretBinding(Contract):
    secret_id: UUID
    object: ObjectRef
    resource_version: Annotated[str, StringConstraints(strict=True, min_length=1, max_length=128)]


class NetworkBinding(Contract):
    profile: Name
    contract: Literal["attempt-peers-dns-v1"]
    dns_addresses: tuple[IPvAnyAddress, ...] = Field(min_length=1, max_length=4)


class ScopeResourceBinding(Contract):
    contract: Literal["user-serving-scope-resources-v1"]
    claim_template: ObjectRef | None = Field(default=None, exclude_if=lambda v: v is None)
    quota: ObjectRef
    limit_range: ObjectRef
    resources: ServingScopeResources
    pod_defaults: ServingScopePodDefaults

    @model_validator(mode="after")
    def bounded(self):
        if self.claim_template and (
            self.claim_template.name != DRA_TEMPLATE or self.resources.gpu < 2
        ):
            raise ValueError("invalid DRA scope template or GPU budget")
        if self.quota.name != "user-serving" or self.limit_range.name != "user-serving":
            raise ValueError("product-owned resource objects required")
        if not self.pod_defaults.within(self.resources):
            raise ValueError("two Pod defaults exceed aggregate scope budget")
        return self


class WorkloadReferences(Contract):
    """Resolved references shared by approval and execution; no attempt authority."""

    contract: Literal["user-workload-binding-v1"]
    revision_sha256: Digest
    policy_sha256: Digest
    cluster_uid: UUID
    namespace: ObjectRef
    scope_id: UUID
    service_account: ObjectRef
    nodes: tuple[NodeBinding, ...] = Field(min_length=1, max_length=1024)
    queue: ObjectRef | None = None
    storage: tuple[StorageBinding, ...] = Field(default=(), max_length=65536)
    secrets: tuple[SecretBinding, ...] = Field(default=(), max_length=64)
    network: NetworkBinding
    runtime_class: ServingRuntimeClassBinding | None = Field(
        default=None, exclude_if=lambda value: value is None
    )
    scope_baseline_policy: ObjectRef | None = Field(
        default=None, exclude_if=lambda value: value is None
    )
    scope_resource_budget: ScopeResourceBinding | None = Field(
        default=None, exclude_if=lambda value: value is None
    )
    gpu_class: Name | None = None
    gpu_resource: (
        Annotated[
            str,
            StringConstraints(
                strict=True,
                max_length=128,
                pattern=r"^[a-z0-9]+(?:[.-][a-z0-9]+)+/[a-zA-Z0-9][a-zA-Z0-9_.-]*$",
            ),
        ]
        | None
    ) = None
    checkpoint_profile: Literal["user-checkpoint-v1"] | None = None
    checkpoint_restore: dict | None = None
    report_profile: Literal["user-training-report-v1"] | None = None
    run_as_user: int = Field(strict=True, ge=1, le=2**31 - 1, default=65532)
    run_as_group: int = Field(strict=True, ge=1, le=2**31 - 1, default=65532)

    @model_validator(mode="after")
    def consistent(self):
        if self.namespace.name == "default" or self.namespace.name.startswith("kube-"):
            raise ValueError("dedicated workload namespace required")
        if self.namespace.name.startswith("gpu-platform-p-") and self.scope_baseline_policy is None:
            raise ValueError("product-owned scope requires its pinned default-deny policy")
        if self.scope_baseline_policy is not None and (
            not self.namespace.name.startswith("gpu-platform-p-")
            or self.scope_baseline_policy.name != "default-deny"
        ):
            raise ValueError("baseline policy belongs only to a product-owned scope")
        if self.scope_resource_budget is not None and (
            self.scope_baseline_policy is None
            or self.gpu_resource not in {None, "nvidia.com/gpu"}
            or len(self.nodes) != 2
        ):
            raise ValueError(
                "resource budget requires a two-rank product scope and NVIDIA resource"
            )
        if [n.rank for n in self.nodes] != list(range(len(self.nodes))):
            raise ValueError("complete ordered node ranks required")
        if len({n.uid for n in self.nodes}) != len(self.nodes) or len(
            {n.name for n in self.nodes}
        ) != len(self.nodes):
            raise ValueError("distinct nodes required")
        if len({(s.rank, s.storage_id) for s in self.storage}) != len(self.storage):
            raise ValueError("duplicate rank storage binding")
        if len({s.secret_id for s in self.secrets}) != len(self.secrets):
            raise ValueError("duplicate secret binding")
        if (
            self.scope_resource_budget
            and self.scope_resource_budget.claim_template
            and self.gpu_resource != "nvidia.com/gpu"
        ):
            raise ValueError("DRA requires a bounded full NVIDIA GPU request")
        if (self.gpu_class is None) != (self.gpu_resource is None):
            raise ValueError("GPU class and extended resource must be paired")
        if self.gpu_resource and self.gpu_resource.startswith(("kubernetes.io/", "k8s.io/")):
            raise ValueError("reserved resource domain")
        return self


class WorkloadBinding(WorkloadReferences):
    """An actual execution: attempt and deadline remain mandatory everywhere."""

    attempt_id: UUID
    issued_at: AwareDatetime
    deadline: AwareDatetime
    expires_at: AwareDatetime

    @model_validator(mode="after")
    def lifetime(self):
        if not self.issued_at < self.expires_at <= self.deadline:
            raise ValueError("invalid binding lifetime")
        return self


class PlacementBinding(WorkloadReferences):
    """Location approval, not an execution. Legacy fields are inert history.

    Admission supplies the real attempt/deadline atomically, and caps execution
    expiration by both approval expiration and the real execution deadline.
    Do not subclass WorkloadBinding: native/compiler validation must reject an
    approval instance, even when a caller filled its legacy fields.
    """

    issued_at: AwareDatetime
    expires_at: AwareDatetime
    attempt_id: UUID | None = Field(default=None, exclude_if=lambda value: value is None)
    deadline: AwareDatetime | None = Field(default=None, exclude_if=lambda value: value is None)

    @model_validator(mode="after")
    def lifetime(self):
        if not self.issued_at < self.expires_at:
            raise ValueError("invalid placement approval lifetime")
        if self.deadline is not None and self.expires_at > self.deadline:
            raise ValueError("invalid legacy placement lifetime")
        return self
