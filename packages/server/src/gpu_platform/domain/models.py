from dataclasses import dataclass
from datetime import datetime
from typing import Any
from uuid import UUID


@dataclass(frozen=True)
class Actor:
    tenant_id: UUID
    id: UUID
    subject: str
    policy_admin: bool = False


@dataclass
class Problem(Exception):
    code: str
    status: int
    message: str
    retryable: bool = False
    details: dict | None = None

    def __str__(self) -> str:
        return self.code


@dataclass(frozen=True)
class Delivery:
    id: UUID
    tenant_id: UUID
    workload_id: UUID
    attempt_id: UUID
    command_id: UUID
    action: str
    generation: int
    epoch: int
    lease_epoch: int
    retries: int
    payload: dict[str, Any]


@dataclass(frozen=True)
class RuntimeResult:
    applied_generation: int
    desired: str
    release_verified: bool
    evidence: str
    allocations: tuple["AllocationEvidence", ...] = ()
    observed_at: datetime | None = None
    stop_reason: str | None = None
    outcome: str | None = None


@dataclass(frozen=True)
class AllocationEvidence:
    id: UUID
    gpu: int
    cpu: int
    memory: int
    started_at: datetime
    ended_at: datetime | None
