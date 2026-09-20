from typing import Literal
from uuid import UUID

from fastapi import Header, Query
from pydantic import AwareDatetime, Field, model_validator

from gpu_platform.application.reports import ReportService
from gpu_platform.transport.schemas import Input


class Producer(Input):
    source: Literal[
        "local-spool",
        "kubernetes-pod-log-v1",
        "kubernetes-checkpoint-log-v1",
        "kubernetes-user-training-log-v1",
    ] = "local-spool"
    id: UUID
    attempt_id: UUID
    epoch: int = Field(strict=True, ge=1, le=2**63 - 1)
    rank: int = Field(strict=True, ge=0, le=1)
    pod_uid: UUID
    boot_id: UUID
    token_digest: str = Field(pattern=r"^[a-f0-9]{64}$")


class ProgressReport(Input):
    schema_version: Literal[1] = 1
    attempt_id: UUID
    epoch: int = Field(strict=True, ge=1, le=2**63 - 1)
    producer_boot_id: UUID
    rank: int = Field(strict=True, ge=0, le=1)
    seq: int = Field(strict=True, ge=1, le=10000)
    phase_revision: int = Field(strict=True, ge=1, le=10000)
    phase: str = Field(min_length=1, max_length=64, pattern=r"^[a-zA-Z0-9_.-]+$")
    unit: Literal["step", "epoch", "sample", "token"] = "step"
    completed: int = Field(strict=True, ge=0, le=10**15)
    total: int | None = Field(default=None, strict=True, ge=0, le=10**15)
    observed_at: AwareDatetime

    @model_validator(mode="after")
    def valid_progress(self):
        if self.total is not None and self.completed > self.total:
            raise ValueError("completed exceeds total")
        return self


class CollectionStatus(Input):
    seq: int = Field(strict=True, ge=1, le=2**63 - 1)
    state: Literal["Healthy", "LogsUnavailable", "InvalidEvidence", "CapacityExceeded", "Complete"]
    collected_seq: int = Field(strict=True, ge=0, le=64)


class CollectionView(Input):
    body: CollectionStatus
    received_at: AwareDatetime


class CollectionAck(Input):
    producer_id: UUID
    ack_seq: int


class RevocationView(Input):
    producer_id: UUID
    revoked: Literal[True]


class ProducerView(Input):
    source: Literal[
        "local-spool",
        "kubernetes-pod-log-v1",
        "kubernetes-checkpoint-log-v1",
        "kubernetes-user-training-log-v1",
    ]
    id: UUID
    attempt_id: UUID
    rank: int
    expires_at: AwareDatetime
    audience: Literal["progress-report"]
    max_reports: int


class ReportAck(Input):
    producer_id: UUID
    ack_seq: int
    stored_seq: int


class RetainedReport(Input):
    seq: int = Field(strict=True, ge=1, le=64)
    body_hash: str = Field(pattern=r"^[a-f0-9]{64}$")


class RetirementRequest(Input):
    state: Literal["Complete", "Expired", "Quarantined"]
    reason: str = Field(min_length=1, max_length=256, pattern=r".*\S.*")
    collected_seq: int = Field(strict=True, ge=0, le=64)
    acknowledged_seq: int = Field(strict=True, ge=0, le=64)
    pending: list[RetainedReport] = Field(max_length=64)


class RetirementReceipt(Input):
    producer_id: UUID
    state: Literal["Complete", "Expired", "Quarantined"]
    revoked: Literal[True]
    request_digest: str
    collected_seq: int
    confirmed_seq: int
    retained_count: int
    retired_at: AwareDatetime


class UnregisteredRetirement(Input):
    producer: Producer
    retirement: RetirementRequest


class ProducerStatus(Input):
    producer_id: UUID
    attempt_id: UUID
    expires_at: AwareDatetime
    expired: bool
    retirement: RetirementReceipt | None


class ReceivedReport(Input):
    body: ProgressReport
    received_at: AwareDatetime


class ReportPage(Input):
    items: list[ReceivedReport]
    next_after_seq: int | None


class EtaView(Input):
    seconds: int | None
    scope: Literal["phase", "execution-stage"]
    method: Literal["positive-window-v1"]
    reason: str
    window_samples: int


class RankProgress(Input):
    eta: EtaView | None = None
    retirement: RetirementReceipt | None = None
    rank: int
    producer_id: UUID | None
    latest: ReceivedReport | None
    health: Literal["disabled", "expired", "revoked", "missing", "stale", "fresh"]
    source: (
        Literal[
            "local-spool",
            "kubernetes-pod-log-v1",
            "kubernetes-checkpoint-log-v1",
            "kubernetes-user-training-log-v1",
        ]
        | None
    ) = None
    collection: CollectionView | None = None


class ExecutionProgress(Input):
    baseline_step: int
    stage_end_step: int
    total_steps: int
    completed_this_attempt: int | None
    remaining_steps: int | None
    stage_complete: bool


class ProgressView(Input):
    execution_progress: ExecutionProgress | None = None
    workload_id: UUID
    attempt_id: UUID
    as_of: AwareDatetime
    aggregation: Literal["rank-0-global", "slowest-rank-phase"]
    ranks: list[RankProgress]
    progress: ProgressReport | None
    eta: EtaView
    affects_deadline: Literal[False]
    affects_accounting: Literal[False]


def register_reports(app, service, run, token):
    reports = ReportService(service.uow)

    @app.post(
        "/api/v1/agents/{agent_id}/report-producers:retire-expired",
        response_model=RetirementReceipt,
    )
    def retire_unregistered(
        agent_id: UUID,
        body: UnregisteredRetirement,
        authorization: str | None = Header(default=None),
    ):
        return run(
            lambda: reports.retire_unregistered(
                token(authorization),
                agent_id,
                body.producer.model_dump(mode="json"),
                body.retirement.model_dump(mode="json"),
            )
        )

    @app.get(
        "/api/v1/agents/{agent_id}/report-producers/{producer_id}", response_model=ProducerStatus
    )
    def producer_status(
        agent_id: UUID, producer_id: UUID, authorization: str | None = Header(default=None)
    ):
        return run(lambda: reports.retirement(token(authorization), agent_id, producer_id))

    @app.post(
        "/api/v1/agents/{agent_id}/report-producers/{producer_id}:retire",
        response_model=RetirementReceipt,
    )
    def retire(
        agent_id: UUID,
        producer_id: UUID,
        body: RetirementRequest,
        authorization: str | None = Header(default=None),
    ):
        return run(
            lambda: reports.retirement(
                token(authorization), agent_id, producer_id, body.model_dump(mode="json")
            )
        )

    @app.post(
        "/api/v1/agents/{agent_id}/report-producers", status_code=201, response_model=ProducerView
    )
    def register(agent_id: UUID, body: Producer, authorization: str | None = Header(default=None)):
        return run(
            lambda: reports.register(token(authorization), agent_id, body.model_dump(mode="json"))
        )

    @app.post("/api/v1/report-producers/{producer_id}/reports", response_model=ReportAck)
    def ingest(
        producer_id: UUID, body: ProgressReport, authorization: str | None = Header(default=None)
    ):
        return run(
            lambda: reports.ingest(token(authorization), producer_id, body.model_dump(mode="json"))
        )

    @app.post(
        "/api/v1/agents/{agent_id}/report-producers/{producer_id}:revoke",
        response_model=RevocationView,
    )
    def revoke(agent_id: UUID, producer_id: UUID, authorization: str | None = Header(default=None)):
        return run(lambda: reports.control(token(authorization), agent_id, producer_id, None))

    @app.post(
        "/api/v1/agents/{agent_id}/report-producers/{producer_id}/collection",
        response_model=CollectionAck,
    )
    def collection(
        agent_id: UUID,
        producer_id: UUID,
        body: CollectionStatus,
        authorization: str | None = Header(default=None),
    ):
        return run(
            lambda: reports.control(
                token(authorization), agent_id, producer_id, body.model_dump(mode="json")
            )
        )

    @app.get("/api/v1/user-workloads/{identity}/progress", response_model=ProgressView)
    def user_latest(identity: UUID, authorization: str | None = Header(default=None)):
        return run(lambda: reports.read(token(authorization), identity, user=True))

    @app.get("/api/v1/workloads/{workload_id}/progress", response_model=ProgressView)
    def latest(workload_id: UUID, authorization: str | None = Header(default=None)):
        return run(lambda: reports.read(token(authorization), workload_id))

    @app.get("/api/v1/workloads/{workload_id}/reports", response_model=ReportPage)
    def history(
        workload_id: UUID,
        rank: int = Query(default=0, ge=0, le=1),
        after_seq: int = Query(default=0, ge=0, le=10000),
        limit: int = Query(default=50, ge=1, le=200),
        authorization: str | None = Header(default=None),
    ):
        return run(
            lambda: reports.read(token(authorization), workload_id, (rank, after_seq, limit))
        )
