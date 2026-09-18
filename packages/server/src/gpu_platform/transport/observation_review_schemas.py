"""Public observation context and investigation responses, with explicit authority ceilings."""

from datetime import datetime
from typing import Literal
from uuid import UUID

from gpu_platform.transport.observations import ObservationEnvelope, ObservationReceipt
from gpu_platform.transport.schemas import Input


class ObservationCurrentDecision(Input):
    session_id: UUID
    source_id: UUID
    state: Literal[
        "RevokedOrSuperseded",
        "Conflict",
        "Gap",
        "SyncIncomplete",
        "ClockUncertain",
        "StaleReceipt",
        "RecentReceipt",
    ]
    evaluated_at: datetime
    last_received_at: datetime
    receipt_age_seconds: float
    policy_revision: int
    current_source_revision: int
    head_sequence: int
    head_hash: str
    maximum_sequence: int
    missing_sequences: list[int]
    node_currentness: Literal["Unknown"]
    event_freshness: Literal["Unknown"]
    allocation_generation: None
    accounting_eligible: Literal[False]
    execution_enabled: Literal[False]
    release_verified: Literal[False]


class ObservationPolicyView(Input):
    revision: int
    freshness_seconds: int
    retention_days: int
    hold: bool


class ObservationRetentionPlan(Input):
    source_id: UUID
    policy: ObservationPolicyView
    evaluated_at: datetime
    retain_until: datetime | None
    retention_elapsed: bool
    policy_candidate: bool
    delete_allowed: Literal[False]
    blockers: list[str]
    retained_bytes: int
    accounting_eligible: Literal[False]
    execution_enabled: Literal[False]


class ObservationRawExport(Input):
    registration: dict
    envelope: ObservationEnvelope
    raw: dict
    receipt: ObservationReceipt
    wire_preserved: Literal[False]


class ObservationInvestigationReceipt(Input):
    id: UUID
    source_id: UUID
    epoch: UUID
    session_id: UUID
    sequence: int
    envelope_hash: str
    registration_digest: str
    decision: Literal["RetainedUntrusted"]
    accounting_eligible: Literal[False]
    execution_enabled: Literal[False]


class ObservationRetainedExport(Input):
    registration: dict
    envelope: ObservationEnvelope
    receipt: ObservationInvestigationReceipt
    retained_at: datetime
    actor_id: UUID


class ObservationContextScope(Input):
    cluster_uid: UUID
    node_uid: UUID
    boot_id: UUID


class ObservationContext(Input):
    relation: Literal["OperatorBoundRuntimeObservation"]
    source_revision: int
    source_epoch: UUID
    scope: ObservationContextScope
    workload_id: UUID
    attempt_id: UUID
    attempt_epoch: int
    rank: int
    pod_uid: UUID
    namespace: str
    container_id: str
    container_name: str
    sandbox_id: str
    runtime_handler: str
    batch_hash: str
    assessment: Literal["RecoveredUnproven", "CallbackObserved"]
    agent_id: UUID
    execution_source_id: UUID
    allocation_hash: None
    allocation_generation: None
    runtime_generation: None


class ObservationBindingCreated(Input):
    id: UUID
    body: ObservationContext
    accounting_eligible: Literal[False]
    execution_enabled: Literal[False]


class ObservationBindingRevoked(Input):
    id: UUID
    revoked: Literal[True]


class ObservationBindingView(ObservationBindingCreated):
    session_id: UUID
    sequence: int
    current_state: str
    session_decision: ObservationCurrentDecision


class ObservationBindingPage(Input):
    items: list[ObservationBindingView]
    next_after: UUID | None


class ObservationContainerContext(Input):
    id: str
    pod_sandbox_id: str
    name: str
    state: int
    created_at: int | None
    started_at: int | None
    finished_at: int | None


class ObservationContextEvent(Input):
    sequence: int
    batch_hash: str
    within_contiguous_head: bool
    kind: str
    origin: Literal["callback", "reconcile"]
    assessment: Literal["RecoveredUnproven", "CallbackObserved"]
    container: ObservationContainerContext


class ObservationContextEvents(Input):
    binding: ObservationBindingView
    items: list[ObservationContextEvent]
    next_after_sequence: int | None
