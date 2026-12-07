"""Central proof for reservation-only subjects, never physical release evidence."""


def unissued(conn, workload, coordinator):
    # This is a central non-dispatch proof, never an observation of physical GPU release.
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
        AND NOT control.reservation_has_fake_execution(a.id)) AS ok""",
        (workload["attempt_id"], coordinator),
    ).fetchone()["ok"]


# Correlated to reservation r. One audited decision applies once even across
# retries. The full reservation remains available to historical disposition.
GPU_QUOTA_RELEASED = """EXISTS (
    SELECT 1 FROM control.serving_groups g
    JOIN control.audit a ON a.target_id=g.id AND a.project_id=g.project_id
       AND a.tenant_id=g.tenant_id AND a.action='user-serving.release-gpu-quota:'||g.deployment_id::text
    JOIN control.serving_group_events e ON e.group_id=g.id
       AND e.kind='LostEvidenceIncidentFutureAllocationsReadmitted'
       AND e.body->>'id'=a.detail->>'readmission_id'
    WHERE g.attempt_id=r.attempt_id AND g.workload_id=r.workload_id
       AND a.detail->>'reservation_id'=r.id::text AND a.detail->>'gpu'=r.gpu::text
)"""

EFFECTIVE_QUOTA_BUCKETS = f"""SELECT q.id,q.scope_type,q.scope_id,q.tenant_id,
    q.gpu_cap,q.cpu_cap,q.memory_cap,q.reserved_cpu,q.reserved_memory,q.max_elapsed_ms,q.revision,
    q.reserved_gpu - coalesce((SELECT sum(r.gpu) FROM control.reservations r
        JOIN control.reservation_buckets b ON b.reservation_id=r.id
        WHERE b.bucket_id=q.id AND r.state<>'Released' AND {GPU_QUOTA_RELEASED}),0)::bigint
    AS reserved_gpu FROM control.quota_buckets q"""
