from datetime import datetime
from typing import Annotated, Literal
from uuid import UUID

from pydantic import AwareDatetime, BaseModel, Field

from gpu_platform.transport.schemas import Input

Amount = Annotated[str, Field(strict=True, pattern=r"^(0|[1-9][0-9]{0,37})$", max_length=38)]
PositiveAmount = Annotated[str, Field(strict=True, pattern=r"^[1-9][0-9]{0,37}$", max_length=38)]
Label = Annotated[
    str, Field(strict=True, pattern=r"^[A-Za-z0-9][A-Za-z0-9._:/-]{0,99}$", max_length=100)
]
Kind = Literal["training", "cpu-smoke"]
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
    unpriced_segments: int
    open_intervals: int
    enforced: bool
    as_of: datetime


class EntryView(BaseModel):
    id: UUID
    kind: Literal["Grant", "Charge"]
    amount_microcredits: str
    created_at: datetime
    workload_id: UUID | None
    version_id: UUID | None
    period_start: datetime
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
