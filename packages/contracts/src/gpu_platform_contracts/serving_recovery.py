"""Cleanup-only logical object recovery, never a physical return receipt."""

from typing import Literal
from uuid import UUID

from pydantic import Field

from gpu_platform_contracts.workloads import Contract


class ServingObjectRecoveryInput(Contract):
    command_id: UUID
    lease_epoch: int = Field(strict=True, ge=1, le=2**63 - 1)
    reason: str = Field(strict=True, min_length=1, max_length=500, pattern=r"\S")


class ServingObjectRecoveryView(Contract):
    deployment_id: UUID
    group_id: UUID
    command_id: UUID
    lease_epoch: int
    lws_uid: UUID
    revision: int
    purpose: Literal["cleanup-only"]
    create_outcome: Literal["Unknown"]
    execution_enabled: Literal[False]
    physical_return_verified: Literal[False]
    reservation_released: Literal[False]
