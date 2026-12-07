from datetime import datetime
from typing import Annotated, Literal
from uuid import UUID

from pydantic import AwareDatetime, BaseModel, Field

from gpu_platform.domain.execution_window import DEFAULT_START_WINDOW_MS, MAX_START_WINDOW_MS
from gpu_platform.transport.schemas import Input

Amount = Annotated[str, Field(strict=True, pattern=r"^(0|[1-9][0-9]{0,37})$", max_length=38)]
PositiveAmount = Annotated[str, Field(strict=True, pattern=r"^[1-9][0-9]{0,37}$", max_length=38)]
Label = Annotated[
    str, Field(strict=True, pattern=r"^[A-Za-z0-9][A-Za-z0-9._:/-]{0,99}$", max_length=100)
]
Kind = Literal[
    "training",
    "cpu-smoke",
    "gpu-smoke",
    "ddp-smoke",
    "ddp-volcano-smoke",
    "serving-lws",
    "user-container",
    "user-torchrun",
    "user-lws",
]
Scope = Literal["tenant", "principal", "team", "project"]


class Reason(Input):
    reason: str = Field(min_length=1, max_length=500, pattern=r"\S")


class RateInput(Input):
    tier: Label
    resource_class: Label
    meter: Literal["gpu", "cpu", "memory"]
    basis_quantity: PositiveAmount
    basis_ms: PositiveAmount
    price_microcredits: Amount


class Publish(Reason):
    effective_at: AwareDatetime
    rates: list[RateInput] = Field(min_length=1, max_length=100)


class Classes(Input):
    gpu: Label
    cpu: Label
    memory: Label


class Binding(Reason):
    version_id: UUID
    tier: Label
    classes: Classes
    cleanup_margin_ms: int = Field(strict=True, ge=0, le=3600000)
    start_window_ms: int = Field(
        default=DEFAULT_START_WINDOW_MS,
        strict=True,
        ge=DEFAULT_START_WINDOW_MS,
        le=MAX_START_WINDOW_MS,
    )


class Grant(Reason):
    project_id: UUID
    amount_microcredits: PositiveAmount
    source: Label


class Budget(Reason):
    limit_microcredits: Amount


class PublishedView(BaseModel):
    id: UUID
    state: Literal["Published"]
    effective_at: datetime
    content_hash: str
    revision: int


class BindingView(BaseModel):
    project_id: UUID
    kind: Kind
    version_id: UUID
    tier: str
    classes: Classes
    cleanup_margin_ms: int
    start_window_ms: int = DEFAULT_START_WINDOW_MS
    revision: int


class RatesView(BaseModel):
    project_id: UUID
    kind: Kind
    configured: bool
    revision: int
    version_id: UUID | None
    tier: str | None
    classes: Classes | None
    cleanup_margin_ms: int | None
    start_window_ms: int | None = None
    effective_at: datetime | None
    rates: list[RateInput]


class GrantView(BaseModel):
    id: UUID
    project_id: UUID
    account_id: UUID
    amount_microcredits: str
    valid_from: datetime
    expires_at: datetime
    source: str
    reason: str
    revision: int


class BudgetView(BaseModel):
    id: UUID | None
    scope_type: Scope
    scope_id: UUID
    revision: int
    limit_microcredits: str | None
    period_start: datetime
    period_end: datetime
    materialized: bool
    enforced: bool


class BalanceView(BaseModel):
    project_id: UUID
    scope: Literal["self", "project"]
    account_id: UUID | None
    revision: int | None
    period_start: datetime
    period_end: datetime
    granted_microcredits: str | None
    charged_microcredits: str
    unreserved_net_microcredits: str | None
    available_microcredits: str | None
    held_microcredits: str | None
    provisional_microcredits: str | None
    exposure_blocked: bool = False
    exposure_as_of: datetime | None = None
    debt_microcredits: str | None = None
    prior_debt_microcredits: str | None = None
    unpriced_segments: int
    open_intervals: int
    enforced: bool
    as_of: datetime


class EntryView(BaseModel):
    id: UUID
    kind: Literal["Grant", "Charge", "DebitAdjustment", "CreditAdjustment", "IncidentDisposition"]
    group_id: UUID | None
    correction_id: UUID | None
    amount_microcredits: str
    created_at: datetime
    workload_id: UUID | None
    version_id: UUID | None
    period_start: datetime | None
    reason: str | None


class EntryPage(BaseModel):
    items: list[EntryView]
    next_cursor: str | None


class QuoteView(BaseModel):
    project_id: UUID
    version_id: UUID
    binding_revision: int
    tier: str
    estimated_hold_microcredits: str
    cleanup_margin_ms: int
    start_window_ms: int
    period_start: datetime
    period_end: datetime
    fits_current_period: bool
    reason: str
    binding: Literal[False]
    enforced: bool
    as_of: datetime
    expires_at: datetime


class EnforcementView(BaseModel):
    enabled: bool
    revision: int
    enabled_at: datetime | None


class CorrectionRequest(Reason):
    group_id: UUID
    direction: Literal["Debit", "Credit"]
    amount_microcredits: PositiveAmount
    evidence_ref: str = Field(min_length=1, max_length=500, pattern=r"\S")
    evidence_sha256: str = Field(pattern=r"^[a-f0-9]{64}$")


class CorrectionDecision(Reason):
    decision: Literal["Approved", "Rejected"]


class CorrectionView(BaseModel):
    id: UUID
    project_id: UUID
    group_id: UUID
    requester_id: UUID
    direction: Literal["Debit", "Credit"]
    amount_microcredits: str
    source_charged: str
    source_net: str
    source_corrections: int
    reason: str
    evidence_ref: str
    evidence_sha256: str
    created_at: datetime
    state: Literal["Pending", "Approved", "Rejected"]
    revision: int
    decider_id: UUID | None
    decision_reason: str | None
    decided_at: datetime | None


class CorrectionPage(BaseModel):
    items: list[CorrectionView]
    next_cursor: str | None


class PeriodView(BaseModel):
    project_id: UUID
    period_id: UUID | None
    period_start: datetime
    period_end: datetime
    as_of: datetime
    expired: bool
    granted_microcredits: str
    net_charged_microcredits: str
    exposure_microcredits: str
    debt_microcredits: str
    unfunded_exposure_microcredits: str
    expired_unused_microcredits: str
    unreserved_microcredits: str


class GrantAllocationView(BaseModel):
    id: UUID
    created_at: datetime
    valid_from: datetime
    expires_at: datetime
    amount_microcredits: str
    consumed_microcredits: str
    reserved_microcredits: str
    expired_unused_microcredits: str
    unreserved_microcredits: str
    as_of: datetime


class GrantAllocationPage(BaseModel):
    items: list[GrantAllocationView]
    next_cursor: str | None
