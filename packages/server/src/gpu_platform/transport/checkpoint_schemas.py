from datetime import datetime
from typing import Literal
from uuid import UUID

from gpu_platform_sdk.checkpoint_v1 import validate_manifest
from pydantic import Field, model_validator

from gpu_platform.transport.reports import ProgressReport
from gpu_platform.transport.schemas import Input


class Shard(Input):
    rank: int = Field(strict=True, ge=0, le=1)
    pod_uid: UUID
    file: Literal["rank-0.bin", "rank-1.bin"]
    size: int = Field(strict=True, ge=1, le=1048576)
    sha256: str = Field(pattern="^[a-f0-9]{64}$")


class CheckpointManifest(Input):
    format: Literal["ddp-linear-momentum-v1"]
    source_attempt: UUID
    binding_digest: str = Field(pattern="^[a-f0-9]{64}$")
    step: Literal[2]
    world_size: Literal[2]
    shards: list[Shard] = Field(min_length=2, max_length=2)

    @model_validator(mode="after")
    def valid(self):
        validate_manifest(self.model_dump(mode="json"))
        return self


class CheckpointExecution(Input):
    mode: Literal["baseline", "save", "restore"]
    restore: CheckpointManifest | None = None


class ClaimBinding(Input):
    claim_name: str = Field(pattern="^[a-z0-9][a-z0-9.-]{0,252}$")
    claim_uid: UUID
    volume_name: str = Field(pattern="^[a-z0-9][a-z0-9.-]{0,252}$")
    volume_uid: UUID


class CheckpointStorage(Input):
    profile: Literal["rank-pvc-v1"]
    ranks: list[ClaimBinding] = Field(min_length=2, max_length=2)


class Receipt(Input):
    rank: int = Field(strict=True, ge=0, le=1)
    pod_uid: UUID
    manifest_digest: str = Field(pattern="^[a-f0-9]{64}$")


class CheckpointCommit(Input):
    manifest: CheckpointManifest
    receipts: list[Receipt] = Field(min_length=2, max_length=2)


class CheckpointView(Input):
    id: UUID
    workload_id: UUID
    state: Literal["Requested", "Staging", "Unverified", "Failed", "Complete"]
    body: CheckpointCommit | None
    body_hash: str | None
    created_at: datetime
    completed_at: datetime | None
    resumed_workload_id: UUID | None


class CheckpointPage(Input):
    items: list[CheckpointView]


class Resume(Input):
    checkpoint_id: UUID
    reason: str = Field(min_length=1, max_length=500)


class LineageTime(Input):
    limit_ms: int
    consumed_ms: int
    remaining_ms: int
    provisional: bool


class LineageUsage(Input):
    gpu_ms: str
    cpu_millicore_ms: str
    memory_byte_ms: str


class LineageHold(Input):
    state: Literal["Held", "Consuming", "Unknown", "Released"]
    initial_microcredits: str
    unconsumed_microcredits: str
    provisional_microcredits: str
    finalized_microcredits: str


class LineageItem(Input):
    workload_id: UUID
    attempt_id: UUID
    parent_workload_id: UUID | None
    checkpoint_id: UUID | None
    phase: str
    outcome: str | None
    release_state: str
    baseline_step: int
    time: LineageTime
    settled_usage: LineageUsage
    provisional_usage: LineageUsage
    charged_microcredits: str
    hold: LineageHold | None
    latest_report: ProgressReport | None
    completed_this_attempt: int | None


class LineageTotals(Input):
    original_limit_ms: int
    consumed_ms: int
    remaining_ms: int
    provisional: bool
    settled_gpu_ms: str
    charged_microcredits: str


class LineageView(Input):
    requested_workload_id: UUID
    root_workload_id: UUID
    as_of: datetime
    max_items: Literal[2]
    items: list[LineageItem] = Field(min_length=1, max_length=2)
    totals: LineageTotals
    affects_accounting: Literal[False]
    affects_deadline: Literal[False]
