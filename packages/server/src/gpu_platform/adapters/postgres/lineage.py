"""Read-only bounded parent/child view from one PostgreSQL statement snapshot."""

from datetime import datetime

from gpu_platform.domain.accounting import duration_ms, union_ms
from gpu_platform.domain.models import Problem


def lineage(conn, actor, workload):
    rows = conn.execute(
        """WITH root AS (
          SELECT coalesce((SELECT parent_workload_id FROM control.checkpoint_resumes WHERE workload_id=%(id)s),%(id)s) AS id
        ), members AS (
          SELECT id,0 AS position FROM root UNION ALL
          SELECT r.workload_id,1 FROM control.checkpoint_resumes r JOIN root ON r.parent_workload_id=root.id
        )
        SELECT w.id,w.project_id,w.spec,a.id AS attempt_id,a.phase,a.outcome,a.release_state,
          m.position,statement_timestamp() AS as_of,
          (SELECT row_to_json(r) FROM control.checkpoint_resumes r WHERE r.workload_id=w.id) AS origin,
          (SELECT jsonb_agg(to_jsonb(i)) FROM (SELECT started_at,ended_at,observed_until,gpu,cpu,memory
             FROM control.usage_intervals WHERE attempt_id=a.id ORDER BY started_at LIMIT 65) i) AS intervals,
          (SELECT json_build_object('gpu_ms',coalesce(sum(gpu_ms),0)::text,
             'cpu_millicore_ms',coalesce(sum(cpu_millicore_ms),0)::text,
             'memory_byte_ms',coalesce(sum(memory_byte_ms),0)::text) FROM control.ledger WHERE attempt_id=a.id) AS settled,
          (SELECT json_build_object('state',h.state,'initial_microcredits',h.initial_microcredits::text,
             'unconsumed_microcredits',h.unconsumed_microcredits::text,'provisional_microcredits',h.provisional_microcredits::text,
             'finalized_microcredits',h.finalized_microcredits::text) FROM control.credit_holds h WHERE h.attempt_id=a.id) AS hold,
          (SELECT coalesce(sum(p.amount_microcredits),0)::text FROM control.credit_postings p
             JOIN control.priced_usage u ON u.id=p.priced_usage_id JOIN control.ledger l ON l.id=u.ledger_id WHERE l.attempt_id=a.id) AS charged,
          (SELECT r.body FROM control.progress_reports r JOIN control.report_producers p ON p.id=r.producer_id
             WHERE p.attempt_id=a.id AND p.rank=0 ORDER BY r.seq DESC LIMIT 1) AS latest_report
        FROM members m JOIN control.workloads w ON w.id=m.id
        JOIN LATERAL (SELECT * FROM control.attempts WHERE workload_id=w.id ORDER BY ordinal DESC LIMIT 1) a ON true
        WHERE w.tenant_id=%(tenant)s AND w.project_id=%(project)s
        ORDER BY m.position,w.id LIMIT 3""",
        {"id": workload["id"], "tenant": actor.tenant_id, "project": workload["project_id"]},
    ).fetchall()
    if not rows or rows[0]["position"] != 0 or len(rows) > 2:
        raise Problem("LineageUnavailable", 409, "지원 범위를 벗어난 실행 계보입니다.")
    items, all_periods = [], []
    provisional = False
    for row in rows:
        intervals = row["intervals"] or []
        if len(intervals) > 64:
            raise Problem("LineageCapacityExceeded", 409, "계보 조회의 구간 상한을 초과했습니다.")
        periods, pending = [], {"gpu_ms": 0, "cpu_millicore_ms": 0, "memory_byte_ms": 0}
        for interval in intervals:
            start = datetime.fromisoformat(interval["started_at"])
            end = (
                datetime.fromisoformat(interval["ended_at"])
                if interval["ended_at"]
                else max(row["as_of"], datetime.fromisoformat(interval["observed_until"]))
            )
            periods.append((start, end))
            if interval["ended_at"] is None:
                for key, meter in [
                    ("gpu_ms", "gpu"),
                    ("cpu_millicore_ms", "cpu"),
                    ("memory_byte_ms", "memory"),
                ]:
                    pending[key] += int(interval[meter]) * duration_ms(start, end)
        consumed = union_ms(periods)
        all_periods.extend(periods)
        uncertain = (
            any(i["ended_at"] is None for i in intervals)
            or row["release_state"] == "ReleaseUnknown"
        )
        provisional |= uncertain
        limit = row["spec"].get("limits", {}).get("max_allocated_ms", 600000)
        origin = row["origin"]
        report = row["latest_report"]
        baseline = origin["baseline_step"] if origin else 0
        items.append(
            {
                "workload_id": str(row["id"]),
                "attempt_id": str(row["attempt_id"]),
                "parent_workload_id": origin["parent_workload_id"] if origin else None,
                "checkpoint_id": origin["checkpoint_id"] if origin else None,
                "phase": row["phase"],
                "outcome": row["outcome"],
                "release_state": row["release_state"],
                "baseline_step": baseline,
                "time": {
                    "limit_ms": limit,
                    "consumed_ms": consumed,
                    "remaining_ms": max(0, limit - consumed),
                    "provisional": uncertain,
                },
                "settled_usage": row["settled"],
                "provisional_usage": {k: str(v) for k, v in pending.items()},
                "charged_microcredits": row["charged"],
                "hold": row["hold"],
                "latest_report": report,
                "completed_this_attempt": report["completed"] - baseline if report else None,
            }
        )
    limit = items[0]["time"]["limit_ms"]
    elapsed = union_ms(all_periods)
    return {
        "requested_workload_id": str(workload["id"]),
        "root_workload_id": items[0]["workload_id"],
        "as_of": rows[0]["as_of"],
        "max_items": 2,
        "items": items,
        "totals": {
            "original_limit_ms": limit,
            "consumed_ms": elapsed,
            "remaining_ms": max(0, limit - elapsed),
            "provisional": provisional,
            "settled_gpu_ms": str(sum(int(i["settled_usage"]["gpu_ms"]) for i in items)),
            "charged_microcredits": str(sum(int(i["charged_microcredits"]) for i in items)),
        },
        "affects_accounting": False,
        "affects_deadline": False,
    }
