from datetime import datetime
from typing import Literal
from uuid import UUID

from gpu_platform_contracts.agent_routes import AgentRoute
from gpu_platform_contracts.training_routes import TrainingAgentRoute, TrainingGroupReference
from pydantic import AwareDatetime, BaseModel, Field

from gpu_platform.transport.group_schemas import GroupReference
from gpu_platform.transport.schemas import Input


class AgentRegistration(Input):
    routing: AgentRoute | TrainingAgentRoute | None = None
    volcano_checkpoint_profile: Literal["rank-pvc-report-v1"] | None = None
    fault_probe_profile: Literal["gpu-ready-delay-v1"] | None = None
    rendezvous_profile: Literal["cluster-ip-v1"] | None = None
    report_profile: Literal["pod-log-v1", "pod-log-v2"] | None = None
    checkpoint_profile: Literal["rank-pvc-v1"] | None = None
    id: UUID
    project_id: UUID
    source_id: UUID
    cluster_uid: str = Field(min_length=1, max_length=128, pattern=r"^[a-zA-Z0-9._:-]+$")
    namespace: str = Field(min_length=1, max_length=63, pattern=r"^[a-z0-9]([-a-z0-9]*[a-z0-9])?$")
    token_digest: str = Field(pattern=r"^[a-f0-9]{64}$")
    reason: str = Field(min_length=1, max_length=500)
    runtime: Literal[
        "local-simulated",
        "kubernetes-cpu-experimental",
        "kubernetes-user-cpu-experimental",
        "kubernetes-user-training-experimental",
        "kubernetes-gpu-experimental",
        "kubernetes-ddp-experimental",
        "kubernetes-ddp-volcano-experimental",
    ] = "local-simulated"


class AgentUpdate(Input):
    disabled: bool = Field(strict=True)
    reason: str = Field(min_length=1, max_length=500)


class AgentView(BaseModel):
    routing: AgentRoute | TrainingAgentRoute | None = None
    volcano_checkpoint_profile: Literal["rank-pvc-report-v1"] | None = None
    fault_probe_profile: Literal["gpu-ready-delay-v1"] | None = None
    rendezvous_profile: Literal["cluster-ip-v1"] | None = None
    report_profile: Literal["pod-log-v1", "pod-log-v2"] | None = None
    checkpoint_profile: Literal["rank-pvc-v1"] | None = None
    id: UUID
    project_id: UUID
    source_id: UUID
    cluster_uid: str
    namespace: str
    disabled: bool
    revision: int
    ack_seq: int
    last_seen_at: datetime | None = None
    runtime: Literal[
        "local-simulated",
        "kubernetes-cpu-experimental",
        "kubernetes-user-cpu-experimental",
        "kubernetes-user-training-experimental",
        "kubernetes-gpu-experimental",
        "kubernetes-ddp-experimental",
        "kubernetes-ddp-volcano-experimental",
    ]


class Allocation(Input):
    id: UUID
    gpu: int = Field(strict=True, ge=0, le=4)
    cpu: int = Field(strict=True, ge=1, le=32000)
    memory: int = Field(strict=True, ge=1, le=137438953472)
    started_at: AwareDatetime
    ended_at: AwareDatetime | None


class ExecutionReference(Input):
    namespace_uid: UUID
    job_uid: UUID | None
    pod_uids: list[UUID] = Field(max_length=128)


class Result(Input):
    execution: ExecutionReference | None = None
    group: GroupReference | TrainingGroupReference | None = None
    applied_generation: int = Field(strict=True, ge=1, le=2**63 - 1)
    desired: Literal["Run", "Cancel"]
    release_verified: bool = Field(strict=True)
    evidence: Literal[
        "local-simulated",
        "kubernetes-cpu-experimental",
        "kubernetes-user-cpu-experimental",
        "kubernetes-user-training-experimental",
        "kubernetes-gpu-experimental",
        "kubernetes-ddp-experimental",
        "kubernetes-ddp-volcano-experimental",
    ]
    allocations: list[Allocation] = Field(max_length=128)
    observed_at: AwareDatetime
    stop_reason: Literal["TimedOut", "StartWindowExpired"] | None
    outcome: Literal["Succeeded", "Failed"] | None = None


class Observation(Input):
    schema_version: int = Field(strict=True, ge=1, le=1)
    source_id: UUID
    seq: int = Field(strict=True, ge=1, le=2**63 - 1)
    command_id: UUID
    result: Result


class ObservationAck(BaseModel):
    source_id: UUID
    ack_seq: int
    stored_seq: int


class CommandBody(Input):
    schema_version: int = Field(strict=True, ge=1, le=1)
    agent_id: UUID
    source_id: UUID
    cluster_uid: str
    namespace: str
    command_id: UUID
    workload_id: UUID
    attempt_id: UUID
    epoch: int = Field(strict=True, ge=1, le=1)
    generation: int = Field(strict=True, ge=1, le=2**63 - 1)
    action: Literal["Prepare", "Authorize", "Stop"]
    payload: dict


class CommandEnvelope(BaseModel):
    body: CommandBody
    body_hash: str


class CommandPage(BaseModel):
    items: list[CommandEnvelope]
    source_id: UUID
    ack_seq: int
