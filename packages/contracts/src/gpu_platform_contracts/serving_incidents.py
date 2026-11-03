"""Lost-evidence incident intake. A request is never a release authorization."""

from typing import Literal

from pydantic import Field

from gpu_platform_contracts.workload_bindings import Digest
from gpu_platform_contracts.workloads import Contract

PROFILE = "user-serving-lost-evidence-incident/v1"
POLICY = "operator-borne-unmeasured-usage/v1"
EVENT = "LostEvidenceIncidentRequested"


class ServingIncidentInput(Contract):
    plan_sha256: Digest
    policy: Literal["operator-borne-unmeasured-usage/v1"]
    reason: str = Field(strict=True, min_length=1, max_length=500, pattern=r"\S")


def pending_authority():
    """Even persisted incident intent cannot establish any of these facts."""
    return {
        "execution_enabled": False,
        "fencing_verified": False,
        "device_reaccepted": False,
        "historical_usage_verified": False,
        "physical_return_verified": False,
        "reservation_released": False,
        "credit_hold_released": False,
        "settlement_approved": False,
    }
