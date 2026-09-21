"""Operator-owned execution-scope plans; this contract never carries credentials."""

from datetime import datetime
from typing import Literal
from uuid import UUID

from pydantic import AwareDatetime, Field, model_validator

from gpu_platform_contracts.workloads import Contract, Name


class ServingScopeResources(Contract):
    cpu_millicores: int = Field(strict=True, ge=100, le=256_000)
    memory_bytes: int = Field(strict=True, ge=128 * 1024 * 1024, le=2**50)
    gpu: int = Field(strict=True, ge=0, le=64)
    ephemeral_storage_bytes: int = Field(strict=True, ge=0, le=2**50)
    pods: int = Field(strict=True, ge=2, le=512)
    groups: int = Field(strict=True, ge=1, le=128)


class ServingScopePlanInput(Contract):
    contract: Literal["user-serving-scope-plan-v1"] = "user-serving-scope-plan-v1"
    cluster_uid: UUID
    resources: ServingScopeResources
    gateway_namespace: Name
    engine_port: int = Field(strict=True, ge=1024, le=65535)
    node_names: tuple[Name, Name]
    secret_names: tuple[Name, ...] = Field(default=(), max_length=64)
    persistent_volume_claim_names: tuple[Name, ...] = Field(default=(), max_length=64)
    persistent_volume_names: tuple[Name, ...] = Field(default=(), max_length=64)
    expires_at: AwareDatetime
    reason: str = Field(strict=True, min_length=1, max_length=500)

    @model_validator(mode="after")
    def unique_refs(self):
        if len(set(self.node_names)) != 2:
            raise ValueError("two distinct node names required")
        for values in (
            self.secret_names,
            self.persistent_volume_claim_names,
            self.persistent_volume_names,
        ):
            if len(set(values)) != len(values):
                raise ValueError("object references must be unique")
        return self


class ServingScopeAction(Contract):
    reason: str = Field(strict=True, min_length=1, max_length=500)


class ServingScopeObjectView(Contract):
    logical_key: str
    ordinal: int
    api_version: str
    kind: str
    name: str
    collection_path: str
    object_path: str
    desired_sha256: str
    state: Literal["Planned", "Applying", "Ready", "Unknown", "Deleting", "Absent", "Failed"]
    create_attempts: int
    observed_uid: UUID | None
    uncertain_reason: str | None
    error_code: str | None


class ServingScopeView(Contract):
    scope_id: UUID
    tenant_id: UUID
    project_id: UUID
    revision: int
    state: Literal["Planned", "Applying", "Ready", "Failed", "Unknown", "Deleting", "Absent"]
    plan_sha256: str
    cluster_uid: UUID
    namespace: str
    queue: str
    service_account: str
    executor_service_account: str
    approved_by: UUID
    approver_revision: int
    expires_at: datetime
    resources: dict
    network: dict
    secret_references: list[str]
    cleanup: dict
    objects: list[ServingScopeObjectView]


class ServingScopePage(Contract):
    items: list[ServingScopeView]
    next_after_id: UUID | None
