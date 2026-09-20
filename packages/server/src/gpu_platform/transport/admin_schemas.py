from datetime import datetime
from typing import Literal
from uuid import UUID

from pydantic import BaseModel, Field

from gpu_platform.transport.inventory_schemas import InventoryLinkPage
from gpu_platform.transport.investigation_schemas import InvestigationView
from gpu_platform.transport.schemas import Input


class PrincipalUpdate(Input):
    disabled: bool = Field(strict=True)
    policy_admin: bool = Field(strict=True)
    reason: str = Field(min_length=1, max_length=500)


class MembershipUpdate(Input):
    active: bool = Field(strict=True)
    role: Literal["researcher", "manager"]
    reason: str = Field(min_length=1, max_length=500)


class PrincipalView(BaseModel):
    id: UUID
    tenant_id: UUID
    subject: str
    disabled: bool
    policy_admin: bool
    revision: int


class PrincipalPage(BaseModel):
    items: list[PrincipalView]
    next_after_id: UUID | None


class MembershipView(BaseModel):
    project_id: UUID
    principal_id: UUID
    role: Literal["researcher", "manager"]
    active: bool
    revision: int


class MembershipPage(BaseModel):
    items: list[MembershipView]
    next_after_id: UUID | None


class AuditView(BaseModel):
    id: UUID
    project_id: UUID | None
    actor_id: UUID
    action: str
    target_id: UUID
    detail: dict
    created_at: datetime


class AuditPage(BaseModel):
    items: list[AuditView]
    next_cursor: str | None
    observed_at: datetime


class CommandView(BaseModel):
    id: UUID
    operation_id: UUID
    action: str
    state: str
    retries: int
    error_code: str | None
    available_at: datetime
    lease_until: datetime | None


class ReservationView(BaseModel):
    state: str
    gpu: int
    cpu: int
    memory: str


class DiagnosticsView(BaseModel):
    inventory_links: InventoryLinkPage
    credit_wait_detail: dict | None = None
    credit_hold: dict | None = None
    workload_id: UUID
    phase: str
    health: str
    release_state: str
    stop_reason: str | None
    authorization_revoked: bool
    reasons: list[str]
    time: dict[str, int | bool]
    reservation: ReservationView | None
    commands: list[CommandView]
    commands_truncated: bool
    command_counts: dict[str, int]
    observed_at: datetime
    eta: dict[str, str]
    worker_liveness: Literal["unknown"]
    execution_mode: Literal[
        "fake",
        "kubernetes-cpu-experimental",
        "kubernetes-user-cpu-experimental",
        "kubernetes-user-training-experimental",
        "kubernetes-gpu-experimental",
        "kubernetes-ddp-experimental",
        "kubernetes-ddp-volcano-experimental",
        "serving-reservation-only",
        "kubernetes-serving-experimental",
    ]
    investigation: InvestigationView | None = None
