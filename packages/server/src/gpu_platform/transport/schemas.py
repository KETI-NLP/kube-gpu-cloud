from datetime import datetime
from typing import Literal
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field

FAKE_TEMPLATE = UUID("22222222-2222-4222-8222-222222222222")
FAKE_POOL = UUID("33333333-3333-4333-8333-333333333333")


class Input(BaseModel):
    model_config = ConfigDict(extra="forbid")


class Template(Input):
    id: UUID = FAKE_TEMPLATE
    version: int = Field(strict=True, default=1, ge=1)


class Resources(Input):
    pool_id: UUID = FAKE_POOL
    nodes: int = Field(strict=True, default=1, ge=1, le=2)
    gpu_per_node: int = Field(strict=True, default=1, ge=0, le=2)
    cpu_millicores_per_node: int = Field(strict=True, default=1000, ge=1, le=16000)
    memory_bytes_per_node: int = Field(strict=True, default=1073741824, ge=1, le=68719476736)
    sharing: Literal["exclusive"] = "exclusive"


class Limits(Input):
    max_allocated_ms: int = Field(strict=True, default=600000, ge=1, le=3600000)


class Reporting(Input):
    schema_version: Literal["1"] = "1"
    required: bool = False


class Preemption(Input):
    mode: Literal["none"] = "none"
    checkpoint_required: bool = False


class Parameters(Input):
    epochs: int = Field(strict=True, default=1, ge=1, le=10000)


class CheckpointSelection(Input):
    mode: Literal["baseline", "save"]


class Submit(Input):
    checkpoint: CheckpointSelection | None = None
    project_id: UUID
    kind: Literal["training", "cpu-smoke", "gpu-smoke", "ddp-smoke", "ddp-volcano-smoke"] = (
        "training"
    )
    template: Template = Field(default_factory=Template)
    resources: Resources = Field(default_factory=Resources)
    limits: Limits = Field(default_factory=Limits)
    parameters: Parameters = Field(default_factory=Parameters)
    reporting: Reporting = Field(default_factory=Reporting)
    preemption: Preemption = Field(default_factory=Preemption)


class Cancel(Input):
    reason: str = Field(min_length=1, max_length=500)


class Accepted(BaseModel):
    operation_id: UUID
    workload_id: UUID
    revision: int
    execution_mode: Literal[
        "fake",
        "kubernetes-cpu-experimental",
        "kubernetes-gpu-experimental",
        "kubernetes-ddp-experimental",
        "kubernetes-ddp-volcano-experimental",
        "mixed",
    ]
    links: dict[str, str]


class WorkloadView(BaseModel):
    credit_enforced: bool
    id: UUID
    project_id: UUID
    submitter_id: UUID
    spec: dict
    desired: str
    stop_reason: str | None
    generation: int
    revision: int
    attempt_id: UUID
    created_at: datetime
    phase: str
    outcome: str | None
    health: str
    release_state: str
    observed_generation: int
    execution_mode: Literal[
        "fake",
        "kubernetes-cpu-experimental",
        "kubernetes-gpu-experimental",
        "kubernetes-ddp-experimental",
        "kubernetes-ddp-volcano-experimental",
        "mixed",
    ]
    artifact_state: str
    settlement: str
    wait_reason: str | None
    time: dict[str, int | bool]


class WorkloadPage(BaseModel):
    items: list[WorkloadView]
    next_cursor: str | None
    observed_at: datetime


class OperationView(BaseModel):
    id: UUID
    project_id: UUID
    workload_id: UUID
    action: str
    generation: int
    state: str
    reason: str | None
    created_at: datetime


class UsageView(BaseModel):
    project_id: UUID
    settled_gpu_ms: str
    provisional_gpu_ms: str
    reserved_gpu_units: int
    execution_mode: Literal[
        "fake",
        "kubernetes-cpu-experimental",
        "kubernetes-gpu-experimental",
        "kubernetes-ddp-experimental",
        "kubernetes-ddp-volcano-experimental",
        "serving-reservation-only",
        "kubernetes-serving-experimental",
        "user-reservation-only",
        "kubernetes-user-cpu-experimental",
        "kubernetes-user-training-experimental",
        "mixed",
    ]
    evidence: str
    allocation_supported: bool
    settled_cpu_millicore_ms: str
    provisional_cpu_millicore_ms: str
    settled_memory_byte_ms: str
    provisional_memory_byte_ms: str
    reserved_cpu_millicores: int
    reserved_memory_bytes: str
    billing_timezone: str


class QuotaUpdate(Input):
    project_id: UUID
    gpu_cap: int = Field(strict=True, ge=0, le=1000000)
    cpu_cap: int = Field(strict=True, ge=0, le=1000000000)
    memory_cap: int = Field(strict=True, ge=0, le=10**18)
    max_elapsed_ms: int = Field(strict=True, ge=1, le=31536000000)
    reason: str = Field(min_length=1, max_length=500)
