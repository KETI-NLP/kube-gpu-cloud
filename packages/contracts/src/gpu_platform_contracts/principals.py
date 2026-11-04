"""Register a tenant principal, without credentials, bindings or automatic grants."""

from pydantic import Field, field_validator

from gpu_platform_contracts.workloads import Contract, no_nul


class PrincipalCreate(Contract):
    subject: str = Field(
        strict=True, min_length=1, max_length=128, pattern=r"^[^\s\x00-\x1f\x7f]+$"
    )
    reason: str = Field(strict=True, min_length=1, max_length=500, pattern=r"\S")

    @field_validator("reason")
    @classmethod
    def valid_reason(cls, value):
        return no_nul(value)
