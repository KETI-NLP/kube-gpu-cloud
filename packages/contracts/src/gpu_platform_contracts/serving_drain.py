"""A bounded, irreversible graceful stop request; no lease extension."""

from pydantic import Field

from gpu_platform_contracts.workloads import Contract


class ServingDrainInput(Contract):
    grace_seconds: int = Field(ge=0, le=30, strict=True)
    reason: str = Field(min_length=1, max_length=500)
