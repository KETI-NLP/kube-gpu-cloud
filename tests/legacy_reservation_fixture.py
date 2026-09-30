"""Pre062 reservation proof for populating historical test databases ONLY.

Historical upgrade fixtures run as their isolated DB owner and must populate
old schemas without adding a future function or using a production fallback.
This is the frozen pre062 SQL; callers patch only the historical setup interval.
"""


def legacy_unissued(conn, workload, coordinator):
    assert (
        conn.execute(
            "SELECT to_regprocedure('control.reservation_has_fake_execution(uuid)') AS fn"
        ).fetchone()["fn"]
        is None
    )
    return conn.execute(
        """SELECT EXISTS(SELECT 1 FROM control.attempts a
        JOIN control.workloads w ON w.id=a.workload_id
        JOIN control.reservations r ON r.attempt_id=a.id
        JOIN control.credit_holds h ON h.attempt_id=a.id
        WHERE a.id=%s AND w.coordinator=%s AND w.generation=1
        AND w.desired='Run' AND a.agent_id IS NULL AND a.phase='Preparing'
        AND a.health='Healthy' AND a.release_state='Held' AND r.state='Held'
        AND h.state='Held'
        AND NOT EXISTS(SELECT 1 FROM control.outbox o WHERE o.workload_id=w.id)
        AND NOT EXISTS(SELECT 1 FROM control.usage_intervals i WHERE i.attempt_id=a.id)
        AND NOT EXISTS(SELECT 1 FROM control.ledger l WHERE l.attempt_id=a.id)
        AND NOT EXISTS(SELECT 1 FROM control.execution_objects e WHERE e.attempt_id=a.id)
        AND NOT EXISTS(SELECT 1 FROM control.agent_commands c WHERE c.attempt_id=a.id)
        AND NOT EXISTS(SELECT 1 FROM fake_runtime.executions e WHERE e.attempt_id=a.id)) AS ok""",
        (workload["attempt_id"], coordinator),
    ).fetchone()["ok"]
