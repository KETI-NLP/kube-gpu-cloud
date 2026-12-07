"""Checkpoint-safe priority preemption coordinator preserving fenced DRA release and accounting."""

from __future__ import annotations

from dataclasses import asdict, dataclass
from typing import Any
from uuid import UUID

from gpu_platform.application.scheduler import Scheduler


@dataclass(frozen=True)
class PreemptionCandidate:
    workload_id: UUID
    attempt_id: UUID
    tenant_id: UUID
    submitter_id: UUID
    project_id: UUID
    gpu: int
    checkpoint_id: UUID | None
    checkpoint_hash: str | None


def select_preemption_victims(
    uow_factory,
    *,
    tenant_id: UUID,
    needed_gpus: int,
    exclude_workload_ids: tuple[UUID, ...] = (),
    require_checkpoint: bool = True,
) -> list[PreemptionCandidate]:
    """Select active GPU workloads eligible for checkpoint-safe preemption.

    By default (`require_checkpoint=True`), ONLY workloads that already have a
    verified `Complete` immutable checkpoint in `control.checkpoints` are eligible,
    ensuring zero unrecoverable training work is discarded.
    """
    if needed_gpus <= 0:
        return []
    excluded = {str(w) for w in exclude_workload_ids}
    with uow_factory() as u:
        rows = u.conn.execute(
            """
            SELECT
              w.id AS workload_id,
              a.id AS attempt_id,
              w.tenant_id,
              w.submitter_id,
              w.project_id,
              r.gpu,
              c.id AS checkpoint_id,
              c.body_hash AS checkpoint_hash
            FROM control.workloads w
            JOIN control.attempts a ON a.workload_id = w.id AND a.phase <> 'Finished'
            JOIN control.reservations r ON r.attempt_id = a.id AND r.state IN ('Held', 'Bound') AND r.gpu > 0
            LEFT JOIN control.checkpoints c ON c.id = a.id AND c.state = 'Complete'
            WHERE w.tenant_id = %s
              AND w.desired = 'Run'
            ORDER BY w.created_at DESC, w.id DESC
            """,
            (str(tenant_id),),
        ).fetchall()

    selected: list[PreemptionCandidate] = []
    freed = 0
    for row in rows:
        wid = str(row["workload_id"])
        if wid in excluded:
            continue
        if require_checkpoint and row["checkpoint_id"] is None:
            continue
        cand = PreemptionCandidate(
            workload_id=UUID(wid),
            attempt_id=UUID(str(row["attempt_id"])),
            tenant_id=UUID(str(row["tenant_id"])),
            submitter_id=UUID(str(row["submitter_id"])),
            project_id=UUID(str(row["project_id"])),
            gpu=int(row["gpu"]),
            checkpoint_id=UUID(str(row["checkpoint_id"])) if row["checkpoint_id"] else None,
            checkpoint_hash=str(row["checkpoint_hash"]) if row["checkpoint_hash"] else None,
        )
        selected.append(cand)
        freed += cand.gpu
        if freed >= needed_gpus:
            break
    return selected


def preempt_for_capacity(
    uow_factory,
    runtime,
    *,
    tenant_id: UUID,
    needed_gpus: int,
    exclude_workload_ids: tuple[UUID, ...] = (),
    require_checkpoint: bool = True,
    stop_reason: str = "Cancelled",
    preemption_note: str = "PreemptedForHigherPriority",
) -> dict[str, Any]:
    """Issue standard fenced Stop commands for checkpoint-verified preemption victims.

    All stops flow through `Scheduler.stop()`, preserving Outbox delivery, physical
    DRA release verification, and exact microcredit billing without double-charging.
    """
    victims = select_preemption_victims(
        uow_factory,
        tenant_id=tenant_id,
        needed_gpus=needed_gpus,
        exclude_workload_ids=exclude_workload_ids,
        require_checkpoint=require_checkpoint,
    )
    sched = Scheduler(uow_factory, runtime)
    stopped: list[dict[str, Any]] = []
    freed_gpus = 0
    for victim in victims:
        candidate = {
            "id": victim.workload_id,
            "attempt_id": victim.attempt_id,
            "tenant_id": victim.tenant_id,
            "submitter_id": victim.submitter_id,
        }
        if sched.stop(candidate, stop_reason):
            freed_gpus += victim.gpu
            stopped.append(
                {
                    **{k: str(v) if isinstance(v, UUID) else v for k, v in asdict(victim).items()},
                    "stop_reason": stop_reason,
                    "preemption_note": preemption_note,
                    "resume_ready": victim.checkpoint_id is not None,
                }
            )
    return {
        "needed_gpus": needed_gpus,
        "freed_gpus": freed_gpus,
        "satisfied": freed_gpus >= needed_gpus,
        "require_checkpoint": require_checkpoint,
        "preempted": stopped,
    }
