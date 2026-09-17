from datetime import datetime
from typing import Literal
from uuid import UUID

from pydantic import BaseModel, Field, model_validator

from gpu_platform.transport.schemas import Input


class InvestigationOpen(Input):
    reason: str = Field(min_length=1, max_length=500, pattern=r"\S")


class InvestigationReview(InvestigationOpen):
    kind: Literal["RecordEvidence", "EvidenceUnavailable"]
    evidence_ref: str | None = Field(
        default=None, min_length=1, max_length=200, pattern=r"^[a-zA-Z0-9][a-zA-Z0-9._:/-]*$"
    )
    evidence_sha256: str | None = Field(default=None, pattern=r"^[a-f0-9]{64}$")

    @model_validator(mode="after")
    def evidence_pair(self):
        if (self.evidence_ref is None) != (self.evidence_sha256 is None):
            raise ValueError("evidence reference and digest must be paired")
        if self.kind == "RecordEvidence" and self.evidence_ref is None:
            raise ValueError("RecordEvidence requires a reference and digest")
        return self


class InvestigationView(BaseModel):
    id: UUID
    tenant_id: UUID
    project_id: UUID
    workload_id: UUID
    attempt_id: UUID
    state: Literal["Open", "Recovered"]
    error_code: str
    revision: int
    opened_at: datetime
    updated_at: datetime


class InvestigationPage(BaseModel):
    items: list[InvestigationView]
    next_after_id: UUID | None


class InvestigationEvent(BaseModel):
    revision: int
    actor_id: UUID
    kind: str
    error_code: str
    reason: str | None
    evidence_ref: str | None
    evidence_sha256: str | None
    result_digest: str | None
    created_at: datetime


class InvestigationEvents(BaseModel):
    items: list[InvestigationEvent]
    next_after_revision: int | None
