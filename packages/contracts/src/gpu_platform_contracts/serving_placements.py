"""Private, deployment-scoped placement approvals and public profile selection."""

from typing import Literal
from uuid import UUID

from pydantic import Field, model_validator

from gpu_platform_contracts.serving_gateway import GatewayBinding
from gpu_platform_contracts.workload_bindings import PlacementBinding
from gpu_platform_contracts.workloads import Contract


class ServingPrepareInput(Contract):
    profile_id: UUID


class ServingPlacementProfile(Contract):
    contract: Literal["user-serving-placement-v1"]
    profile_id: UUID
    tenant_id: UUID
    project_id: UUID
    pool_id: UUID
    deployment_id: UUID
    revision: int = Field(strict=True, ge=1, le=2**63 - 1)
    runtime: PlacementBinding
    gateway: GatewayBinding | None = None

    @model_validator(mode="after")
    def scope(self):
        if len(self.runtime.nodes) != 2 or self.runtime.queue is None:
            raise ValueError("two pinned nodes and Volcano queue required")
        if self.gateway and self.gateway.namespace.name == self.runtime.namespace.name:
            raise ValueError("separate gateway namespace required")
        return self


class ServingPlacementPublication(Contract):
    profile: ServingPlacementProfile
    reason: str = Field(strict=True, min_length=1, max_length=500)


class ServingPlacementRevocation(Contract):
    reason: str = Field(strict=True, min_length=1, max_length=500)
