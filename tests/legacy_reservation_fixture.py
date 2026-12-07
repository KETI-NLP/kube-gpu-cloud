"""Pre062 reservation proof for populating historical test databases ONLY.

Historical upgrade fixtures run as their isolated DB owner and must populate
old schemas without adding a future function or using a production fallback.
This is the frozen pre062 SQL; callers patch only the historical setup interval.
"""

from psycopg.types.json import Jsonb


def legacy_binding(self, actor, project, kind, revision, values):
    """Pre067 writer for historical TEST setup only, never a product fallback."""
    assert revision == 0 and self.binding(actor, project, kind) is None
    assert values.get("start_window_ms", 30000) == 30000
    assert (
        self.c.execute(
            "SELECT 1 FROM information_schema.columns WHERE table_schema='control' "
            "AND table_name='credit_rate_bindings' AND column_name='start_window_ms'"
        ).fetchone()
        is None
    )
    return self.c.execute(
        """INSERT INTO control.credit_rate_bindings
        (tenant_id,project_id,kind,version_id,tier,classes,cleanup_margin_ms,revision)
        VALUES (%s,%s,%s,%s,%s,%s,%s,1) RETURNING *""",
        (
            actor.tenant_id,
            project,
            kind,
            values["version_id"],
            values["tier"],
            Jsonb(values["classes"]),
            values["cleanup_margin_ms"],
        ),
    ).fetchone()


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


def legacy_uncertain(self, tenant, *, serving_project=None):
    """Credit exposure check used to populate the historical pre-group schema."""
    assert (
        self.c.execute("SELECT to_regclass('control.serving_groups') AS rel").fetchone()["rel"]
        is None
    )
    active = self.c.execute(
        "SELECT 1 FROM control.credit_holds WHERE tenant_id=%s AND state<>'Released' AND (state='Unknown' OR valid_until<=clock_timestamp()) LIMIT 1",
        (tenant,),
    ).fetchone()
    # Approved corrections affect the original period; a new month never forgives old debt.
    debt = self.c.execute(
        """SELECT 1 FROM control.credit_rounding_groups g
        JOIN control.credit_periods t ON t.id=g.period_id JOIN control.workloads w ON w.id=g.workload_id
        JOIN control.credit_costs costs ON costs.group_id=g.id
        WHERE g.tenant_id=%s AND w.credit_enforced AND t.ends_at<=clock_timestamp()
        GROUP BY g.account_id,g.period_id HAVING sum(costs.cost_microcredits)>
        (SELECT coalesce(sum(c.amount_microcredits),0) FROM control.credit_grants c WHERE c.account_id=g.account_id AND c.period_id=g.period_id) LIMIT 1""",
        (tenant,),
    ).fetchone()
    return active is not None or debt is not None
