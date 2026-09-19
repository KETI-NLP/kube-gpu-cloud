"""Independent durable per-request fence testimony. Never proves GPU allocation release."""

from datetime import UTC
from typing import Literal
from uuid import UUID

from gpu_platform_evidence import digest
from pydantic import AwareDatetime, BaseModel, ConfigDict, Field, field_validator

from gpu_platform.domain.serving_backends import Digest

ZERO = "0" * 64


class TerminationAuthority(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)
    source_id: UUID
    epoch: UUID
    tenant_id: UUID
    backend_id: UUID
    backend_descriptor_sha256: Digest
    public_key: Digest
    capability: Literal["durable-request-fence-v1"]
    capability_acceptance_sha256: Digest
    valid_until: AwareDatetime


class TerminationBody(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)
    contract: Literal["invocation-termination-v1"]
    source_id: UUID
    epoch: UUID
    backend_id: UUID
    invocation_id: UUID
    group_id: UUID
    context_sha256: Digest
    credential_epoch: UUID
    pod_uids: tuple[UUID, UUID]
    sequence: int = Field(strict=True, ge=1, lt=2**63)
    previous_sha256: Digest
    terminal_at: AwareDatetime
    observed_at: AwareDatetime
    outcome: Literal["Completed", "Cancelled", "Rejected"]
    fence_id: UUID
    future_execution_fenced: Literal[True]
    no_active_generation: Literal[True]

    @field_validator(
        "source_id",
        "epoch",
        "backend_id",
        "invocation_id",
        "group_id",
        "credential_epoch",
        "fence_id",
        mode="before",
    )
    @classmethod
    def canonical_uid(cls, value):
        if not isinstance(value, str) or str(UUID(value)) != value:
            raise ValueError("canonical UUID string required")
        return value

    @field_validator("pod_uids", mode="before")
    @classmethod
    def canonical_pods(cls, value):
        for item in value:
            cls.canonical_uid(item)
        return value

    @field_validator("terminal_at", "observed_at", mode="before")
    @classmethod
    def timestamp_string(cls, value):
        if not isinstance(value, str) or len(value) > 40:
            raise ValueError("ISO timestamp string required")
        return value

    @field_validator("future_execution_fenced", "no_active_generation", mode="before")
    @classmethod
    def boolean_true(cls, value):
        if value is not True:
            raise ValueError("explicit verified true required")
        return value

    @field_validator("pod_uids")
    @classmethod
    def distinct_pods(cls, value):
        if len(set(value)) != 2:
            raise ValueError("two distinct Pod UIDs required")
        return value


class TerminationEnvelope(BaseModel):
    model_config = ConfigDict(extra="forbid")
    body: TerminationBody
    signature: str = Field(pattern=r"^[a-f0-9]{128}$")


def recovery_context(invocation, backend):
    return digest(
        {
            "invocation_id": str(invocation["id"]),
            "tenant_id": str(invocation["tenant_id"]),
            "deployment_id": str(invocation["deployment_id"]),
            "group_id": str(invocation["group_id"]),
            "request_digest": invocation["request_digest"],
            "created_at": invocation["created_at"].astimezone(UTC).isoformat(),
            "deadline": invocation["deadline"].astimezone(UTC).isoformat(),
            "engine_witness": invocation["engine_witness"],
            "backend_id": str(backend["id"]),
            "backend_descriptor": backend["descriptor"],
        }
    )
