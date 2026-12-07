from uuid import uuid4

from gpu_platform.adapters.postgres.reservation_evidence import GPU_QUOTA_RELEASED
from gpu_platform.domain.accounting import duration_ms, month_segments, union_ms
from gpu_platform.domain.models import Problem


class Accounting:
    def __init__(self, conn):
        self.c = conn

    def record(self, workload, result, reservation) -> bool:
        """Caller holds workload and reservation bucket locks. Return complete release proof."""
        if self.c.execute(
            """SELECT 1 FROM control.serving_group_events e JOIN control.serving_groups g ON g.id=e.group_id
            WHERE g.attempt_id=%s AND e.kind='LostEvidenceIncidentResolved'""",
            (workload["attempt_id"],),
        ).fetchone():
            raise Problem(
                "ServingIncidentResolved", 409, "사고 종결을 정상 측정으로 덮어쓸 수 없습니다."
            )
        observed = result.observed_at
        if result.allocations and (reservation is None or observed is None):
            raise Problem("InvalidAllocationEvidence", 409, "예약/시각 없는 할당 증거입니다.")
        seen = set()
        for evidence in result.allocations:
            if evidence.id in seen:
                raise Problem("DuplicateAllocationIdentity", 409, "snapshot 내 할당 ID 중복입니다.")
            seen.add(evidence.id)
            if any(
                type(v) is not int or v < minimum
                for v, minimum in [(evidence.gpu, 0), (evidence.cpu, 1), (evidence.memory, 1)]
            ):
                raise Problem("InvalidAllocationEvidence", 409, "잘못된 자원 수량입니다.")
            try:
                duration_ms(evidence.started_at, evidence.ended_at or observed)
                duration_ms(evidence.started_at, observed)
                if evidence.ended_at and evidence.ended_at > observed:
                    raise ValueError("future release")
            except (ValueError, TypeError):
                raise Problem(
                    "InvalidAllocationEvidence", 409, "할당 시각/구간이 유효하지 않습니다."
                ) from None
            old = self.c.execute(
                "SELECT * FROM control.usage_intervals WHERE id=%s FOR UPDATE", (evidence.id,)
            ).fetchone()
            if old:
                same = (
                    old["attempt_id"] == workload["attempt_id"]
                    and old["started_at"] == evidence.started_at
                    and all(old[k] == getattr(evidence, k) for k in ("gpu", "cpu", "memory"))
                )
                if not same or (
                    old["ended_at"] is not None
                    and evidence.ended_at is not None
                    and old["ended_at"] != evidence.ended_at
                ):
                    raise Problem(
                        "AllocationConflict", 409, "같은 할당 ID의 증거가 변경되었습니다."
                    )
                # An older open snapshot may not reopen an already closed interval.
                self.c.execute(
                    "UPDATE control.usage_intervals SET ended_at=coalesce(ended_at,%s),observed_until=greatest(observed_until,%s) WHERE id=%s",
                    (evidence.ended_at, observed, evidence.id),
                )
            else:
                if reservation["state"] == "Released":
                    raise Problem(
                        "LateAllocationAfterRelease",
                        409,
                        "반환 확인 후 새 할당 증거입니다. 격리가 필요합니다.",
                    )
                self.c.execute(
                    "INSERT INTO control.usage_intervals(id,tenant_id,project_id,attempt_id,gpu,cpu,memory,started_at,ended_at,observed_until) VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s)",
                    (
                        evidence.id,
                        workload["tenant_id"],
                        workload["project_id"],
                        workload["attempt_id"],
                        evidence.gpu,
                        evidence.cpu,
                        evidence.memory,
                        evidence.started_at,
                        evidence.ended_at,
                        observed,
                    ),
                )
        rows = self.c.execute(
            "SELECT * FROM control.usage_intervals WHERE attempt_id=%s ORDER BY id",
            (workload["attempt_id"],),
        ).fetchall()
        if reservation:
            # Check peak simultaneous resources, including late closed evidence.
            for resource in ("gpu", "cpu", "memory"):
                events = []
                for row in rows:
                    end = row["ended_at"]
                    if end == row["started_at"]:
                        continue
                    events.append((row["started_at"], int(row[resource])))
                    if end:
                        events.append((end, -int(row[resource])))
                current = 0
                for _, delta in sorted(events, key=lambda e: (e[0], e[1])):
                    current += delta
                    if current > reservation[resource]:
                        raise Problem(
                            "AllocationEnvelopeExceeded", 409, "예약 자원보다 큰 할당 증거입니다."
                        )
        for row in rows:
            if row["ended_at"] is None:
                continue
            for start, end, elapsed in month_segments(row["started_at"], row["ended_at"]):
                self.c.execute(
                    "INSERT INTO control.ledger(id,tenant_id,project_id,attempt_id,event_key,gpu_ms,interval_id,segment_start,segment_end,cpu_millicore_ms,memory_byte_ms,billing_team_id) VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s) ON CONFLICT(interval_id,segment_start) DO NOTHING",
                    (
                        uuid4(),
                        row["tenant_id"],
                        row["project_id"],
                        row["attempt_id"],
                        f"{row['id']}:{start.isoformat()}",
                        int(row["gpu"]) * elapsed,
                        row["id"],
                        start,
                        end,
                        int(row["cpu"]) * elapsed,
                        int(row["memory"]) * elapsed,
                        workload["billing_team_id"],
                    ),
                )
        # Absence alone cannot close known allocations; full evidence must include every ID.
        return bool(
            result.release_verified
            and all(row["ended_at"] is not None and row["id"] in seen for row in rows)
        )

    def workload_time(self, workload):
        rows = self.c.execute(
            "SELECT i.* FROM control.usage_intervals i JOIN control.attempts a ON a.id=i.attempt_id WHERE a.workload_id=%s ORDER BY i.started_at",
            (workload["id"],),
        ).fetchall()
        now = self.c.execute("SELECT clock_timestamp() AS now").fetchone()["now"]
        periods = [(r["started_at"], r["ended_at"] or max(now, r["observed_until"])) for r in rows]
        consumed = union_ms(periods)
        maximum = workload["spec"].get("limits", {}).get("max_allocated_ms", 600000)
        return {
            "consumed_ms": consumed,
            "remaining_ms": max(0, maximum - consumed),
            "overrun_ms": max(0, consumed - maximum),
            "provisional": any(r["ended_at"] is None for r in rows),
        }

    def usage(self, actor, project_id):
        # One MVCC snapshot avoids missing/double-counting an interval closed concurrently.
        snapshot = self.c.execute(
            f"""WITH observed AS (SELECT clock_timestamp() AS now),
            settled AS (
                SELECT coalesce(sum(gpu_ms),0) AS gpu,
                       coalesce(sum(cpu_millicore_ms),0) AS cpu,
                       coalesce(sum(memory_byte_ms),0) AS memory
                FROM control.ledger WHERE tenant_id=%(tenant)s AND project_id=%(project)s
            ), provisional AS (
                SELECT coalesce(sum(gpu * elapsed),0) AS gpu,
                       coalesce(sum(cpu * elapsed),0) AS cpu,
                       coalesce(sum(memory * elapsed),0) AS memory
                FROM (
                    SELECT gpu,cpu,memory,
                           floor(extract(epoch FROM (greatest(now,observed_until)-started_at))*1000) AS elapsed
                    FROM control.usage_intervals CROSS JOIN observed
                    WHERE tenant_id=%(tenant)s AND project_id=%(project)s AND ended_at IS NULL
                ) i
            ), reserved AS (
                SELECT coalesce(sum(gpu) FILTER (WHERE NOT {GPU_QUOTA_RELEASED}),0) AS gpu,coalesce(sum(cpu),0) AS cpu,
                       coalesce(sum(memory),0) AS memory
                FROM control.reservations r
                WHERE tenant_id=%(tenant)s AND project_id=%(project)s AND state<>'Released'
            )
            SELECT row_to_json(settled) AS settled,row_to_json(provisional) AS provisional,
                   row_to_json(reserved) AS reserved,
                   (SELECT count(*) FROM control.usage_intervals
                    WHERE tenant_id=%(tenant)s AND project_id=%(project)s) AS count,
                   (SELECT CASE WHEN count(DISTINCT execution_mode)>1 THEN 'mixed' ELSE coalesce(min(execution_mode),'fake') END FROM control.workloads WHERE tenant_id=%(tenant)s AND project_id=%(project)s) AS mode
            FROM settled,provisional,reserved""",
            {"tenant": actor.tenant_id, "project": project_id},
        ).fetchone()
        settled, provisional, reserved = (
            snapshot["settled"],
            snapshot["provisional"],
            snapshot["reserved"],
        )
        count = snapshot["count"]
        return {
            "project_id": str(project_id),
            "settled_gpu_ms": str(settled["gpu"]),
            "provisional_gpu_ms": str(provisional["gpu"]),
            "settled_cpu_millicore_ms": str(settled["cpu"]),
            "provisional_cpu_millicore_ms": str(provisional["cpu"]),
            "settled_memory_byte_ms": str(settled["memory"]),
            "provisional_memory_byte_ms": str(provisional["memory"]),
            "reserved_gpu_units": int(reserved["gpu"]),
            "reserved_cpu_millicores": int(reserved["cpu"]),
            "reserved_memory_bytes": str(reserved["memory"]),
            "execution_mode": snapshot["mode"],
            "evidence": (
                "simulated_allocation"
                if snapshot["mode"] == "fake"
                else "kubernetes_api_observation"
                if snapshot["mode"]
                in {
                    "kubernetes-cpu-experimental",
                    "kubernetes-user-cpu-experimental",
                    "kubernetes-user-training-experimental",
                    "kubernetes-gpu-experimental",
                    "kubernetes-ddp-experimental",
                    "kubernetes-ddp-volcano-experimental",
                }
                else "mixed_runtime_observations"
            )
            if count
            else "not_allocated",
            "allocation_supported": True,
            "billing_timezone": "UTC",
        }
