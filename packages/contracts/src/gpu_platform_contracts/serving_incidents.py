"""Lost-evidence incident intake. A request is never a release authorization."""

from typing import Literal
from uuid import UUID

from pydantic import Field

from gpu_platform_contracts.workload_bindings import Digest
from gpu_platform_contracts.workloads import Contract

PROFILE = "user-serving-lost-evidence-incident/v1"
POLICY = "operator-borne-unmeasured-usage/v1"
EVENT = "LostEvidenceIncidentRequested"
REPLAN_EVENT = "LostEvidenceIncidentReplanned"
DRIVER_READ_EVENT = "LostEvidenceDriverReadDelegated"
DRIVER_SOURCE_READ_PROFILE = "incident-driver-source-read/v1"
RESOLVED_EVENT = "LostEvidenceIncidentResolved"
READMITTED_EVENT = "LostEvidenceIncidentFutureAllocationsReadmitted"
RESOLUTION_PROFILE = "incident-operator-disposition/v1"


class ServingIncidentInput(Contract):
    plan_sha256: Digest
    policy: Literal["operator-borne-unmeasured-usage/v1"]
    reason: str = Field(strict=True, min_length=1, max_length=500, pattern=r"\S")


class ServingIncidentReplanInput(ServingIncidentInput):
    incident_id: UUID
    previous_request_sha256: Digest


class ServingIncidentMaintenanceInput(Contract):
    incident_id: UUID
    request_sha256: Digest
    plan_sha256: Digest
    impact_sha256: Digest
    checkpoints: list[dict] = Field(min_length=1, max_length=16)
    reason: str = Field(strict=True, min_length=1, max_length=500, pattern=r"\S")


class ServingIncidentMaintenanceObserveInput(Contract):
    maintenance_id: UUID
    receipt_sha256: Digest
    journals: list[dict] = Field(min_length=1, max_length=16)


class ServingIncidentMaintenanceReviewInput(Contract):
    maintenance_id: UUID
    receipt_sha256: Digest
    plan_sha256: Digest
    reason: str = Field(strict=True, min_length=1, max_length=500, pattern=r"\S")


class ServingIncidentRebootInput(Contract):
    maintenance_id: UUID
    receipt_sha256: Digest
    impact_sha256: Digest
    node_uid: UUID
    systemctl_sha256: Digest
    journal: dict
    nonce: UUID
    reason: str = Field(strict=True, min_length=1, max_length=500, pattern=r"\S")


class ServingIncidentRebootCheckInput(Contract):
    command_id: UUID
    node_uid: UUID
    ticket: str = Field(strict=True, min_length=43, max_length=43, pattern=r"^[A-Za-z0-9_-]{43}$")
    nonce: UUID


class ServingIncidentRebootRevokeInput(Contract):
    command_id: UUID
    node_uid: UUID
    command_sha256: Digest
    reason: str = Field(strict=True, min_length=1, max_length=500, pattern=r"\S")


class ServingIncidentDriverInput(Contract):
    journals: list[dict] = Field(min_length=1, max_length=2)
    reason: str = Field(strict=True, min_length=1, max_length=500, pattern=r"\S")


class ServingIncidentDriverReviewInput(Contract):
    probe_id: UUID
    receipt_sha256: Digest
    reason: str = Field(strict=True, min_length=1, max_length=500, pattern=r"\S")


class ServingIncidentDriverDelegateInput(Contract):
    node_uid: UUID
    plan_sha256: Digest
    reason: str = Field(strict=True, min_length=1, max_length=500, pattern=r"\S")


class ServingIncidentReadmitInput(Contract):
    incident_id: UUID
    review_sha256: Digest
    reason: str = Field(strict=True, min_length=1, max_length=500, pattern=r"\S")


class ServingGpuQuotaReleaseInput(Contract):
    readmission_id: UUID
    readmission_sha256: Digest
    reason: str = Field(strict=True, min_length=1, max_length=500, pattern=r"\S")


class ServingCpuReuseInput(ServingGpuQuotaReleaseInput):
    predecessor_deployment_id: UUID | None = None
    predecessor_cpu_review_sha256: Digest | None = None
    supersedes_receipt_sha256: Digest | None = None
    successor_deployment_id: UUID
    cpu_millicores: int = Field(strict=True, gt=0)


class ServingIncidentResolveInput(ServingIncidentInput):
    """CAS the whole current evidence AND financial cut; never supply authority flags."""

    incident_id: UUID
    resolution_sha256: Digest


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
