from datetime import datetime
from typing import Literal
from uuid import UUID

from pydantic import BaseModel, Field

from gpu_platform.transport.schemas import Input


class ScopeBind(Input):
    namespace_uid: UUID
    reason: str = Field(min_length=1, max_length=256, pattern=r"\S")


class ScopeReview(Input):
    scan_digest: str = Field(pattern=r"^[a-f0-9]{64}$")
    reason: str = Field(min_length=1, max_length=256, pattern=r"\S")


class InventoryCounts(Input):
    jobs: int = Field(strict=True, ge=0, le=1000)
    pods: int = Field(strict=True, ge=0, le=1000)
    services: int = Field(strict=True, ge=0, le=1000)


class InventoryIssue(Input):
    kind: Literal["Job", "Pod", "Service"]
    name: str | None = Field(max_length=253)
    uid: str | None = Field(max_length=128)
    reason: Literal[
        "UnjournaledObject",
        "UIDConflict",
        "SpecConflict",
        "MissingEvidence",
        "UnjournaledOwner",
        "LatePodAfterRelease",
    ]


class InventoryEvidence(Input):
    namespace_uid: UUID
    scan_complete: bool = Field(strict=True)
    quarantined: bool = Field(strict=True)
    counts: InventoryCounts
    issues: list[InventoryIssue] = Field(max_length=200)
    objects_digest: str = Field(pattern=r"^[a-f0-9]{64}$")


class InventoryScan(InventoryEvidence):
    source_id: UUID
    seq: int = Field(strict=True, ge=1, le=2**63 - 1)


class InventoryAck(Input):
    ack_seq: int
    scan_digest: str


class ScopeView(BaseModel):
    cluster_uid: str
    namespace: str
    source_id: UUID
    agent_id: UUID
    tenant_id: UUID
    project_id: UUID
    namespace_uid: UUID
    state: Literal["Quarantined", "ClearRequested", "Clear"]
    revision: int
    scan_seq: int
    scan_digest: str | None
    scan: InventoryEvidence | None
    scanned_at: datetime | None
    request_id: UUID | None


class ClearCommand(Input):
    request_id: UUID
    agent_id: UUID
    namespace_uid: UUID
    scan_digest: str


class InventoryControl(Input):
    scope: ScopeView
    command: ClearCommand | None
    permit: bool


class InventoryDecision(Input):
    decision: Literal["Accept", "Reject"]
    scan_seq: int = Field(strict=True, ge=1, le=2**63 - 1)
    scan_digest: str = Field(pattern=r"^[a-f0-9]{64}$")


class InventoryReceipt(Input):
    request_id: UUID
    agent_id: UUID
    namespace_uid: UUID
    outcome: Literal["Accepted", "Rejected"]
    reason: str
    scan_digest: str


class InventoryDecisionView(InventoryControl):
    receipt: InventoryReceipt


class InventoryEvent(BaseModel):
    revision: int
    kind: str
    body: dict
    created_at: datetime


class InventoryEvents(BaseModel):
    items: list[InventoryEvent]
    next_after_revision: int | None


class InventoryScopes(BaseModel):
    items: list[ScopeView]
    next_after_id: UUID | None
