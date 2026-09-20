"""Populated schema033 registrations/checkpoints survive the explicit opt-in migration."""

import hashlib
from importlib.resources import files
from uuid import uuid4

import psycopg
import pytest
from gpu_platform.adapters.postgres.bootstrap import ALICE, OTHER_PROJECT, PROJECT, TENANT, seed
from gpu_platform.adapters.postgres.database import migrate
from psycopg import sql
from psycopg.rows import dict_row


def test_populated033_upgrade_preserves_old_capabilities_and_history(postgres):
    name = "volcano_upgrade_" + uuid4().hex[:16]
    with psycopg.connect(postgres, autocommit=True) as c:
        c.execute(sql.SQL("CREATE DATABASE {}").format(sql.Identifier(name)))
    dsn = postgres.replace("dbname=postgres", "dbname=" + name)
    try:
        with psycopg.connect(dsn) as c:
            c.execute(
                "CREATE TABLE public.schema_migrations(name text PRIMARY KEY,checksum text NOT NULL)"
            )
            for p in sorted(
                files("gpu_platform.adapters.postgres").joinpath("migrations").iterdir(),
                key=lambda p: p.name,
            ):
                if p.name.endswith(".sql") and p.name < "034":
                    text = p.read_text()
                    c.execute(text)
                    c.execute(
                        "INSERT INTO public.schema_migrations VALUES (%s,%s)",
                        (p.name, hashlib.sha256(text.encode()).hexdigest()),
                    )
        seed(dsn, {"alice": "old-alice", "bob": "old-bob", "operator": "old-operator"}, "local")
        legacy, volcano, wid, aid = (uuid4() for _ in range(4))
        with psycopg.connect(dsn, row_factory=dict_row) as c:
            for ident, project, runtime, report, checkpoint, rendezvous in (
                (
                    legacy,
                    PROJECT,
                    "kubernetes-ddp-experimental",
                    "pod-log-v2",
                    "rank-pvc-v1",
                    "cluster-ip-v1",
                ),
                (volcano, OTHER_PROJECT, "kubernetes-ddp-volcano-experimental", None, None, None),
            ):
                c.execute(
                    "INSERT INTO control.agents(id,tenant_id,project_id,source_id,cluster_uid,namespace,token_hash,runtime,report_profile,checkpoint_profile,rendezvous_profile) VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s)",
                    (
                        ident,
                        TENANT,
                        project,
                        uuid4(),
                        str(uuid4()),
                        "fixture",
                        hashlib.sha256(str(ident).encode()).hexdigest(),
                        runtime,
                        report,
                        checkpoint,
                        rendezvous,
                    ),
                )
            c.execute(
                "INSERT INTO control.workloads(id,tenant_id,project_id,submitter_id,spec,billing_team_id) VALUES (%s,%s,%s,%s,'{}',%s)",
                (wid, TENANT, PROJECT, ALICE, PROJECT),
            )
            c.execute(
                "INSERT INTO control.attempts(id,tenant_id,project_id,workload_id) VALUES (%s,%s,%s,%s)",
                (aid, TENANT, PROJECT, wid),
            )
            c.execute(
                "INSERT INTO control.checkpoints(id,workload_id,state,body,body_hash,completed_at) VALUES (%s,%s,'Complete','{}',%s,clock_timestamp())",
                (aid, wid, "a" * 64),
            )
            before = c.execute("SELECT * FROM control.agents ORDER BY id").fetchall()
            history = c.execute("SELECT * FROM control.checkpoints").fetchall()
        migrate(dsn)
        migrate(dsn)
        with psycopg.connect(dsn, row_factory=dict_row) as c:
            after = c.execute("SELECT * FROM control.agents ORDER BY id").fetchall()
            assert all(row.pop("volcano_checkpoint_profile") is None for row in after)
            # Migration045 added an opt-in route; legacy registrations remain unrouted.
            assert all(row.pop("routing") is None for row in after)
            assert after == before
            assert c.execute("SELECT * FROM control.checkpoints").fetchall() == history
        for ident, change in (
            (volcano, "report_profile='pod-log-v2'"),
            (volcano, "volcano_checkpoint_profile='rank-pvc-report-v1'"),
            (legacy, "volcano_checkpoint_profile='rank-pvc-report-v1'"),
        ):
            with psycopg.connect(dsn) as c:
                with pytest.raises(psycopg.errors.CheckViolation):
                    c.execute("UPDATE control.agents SET " + change + " WHERE id=%s", (ident,))
        with psycopg.connect(dsn) as c:
            c.execute(
                "UPDATE control.agents SET volcano_checkpoint_profile='rank-pvc-report-v1',report_profile='pod-log-v2',checkpoint_profile='rank-pvc-v1',rendezvous_profile='cluster-ip-v1' WHERE id=%s",
                (volcano,),
            )
    finally:
        with psycopg.connect(postgres, autocommit=True) as c:
            c.execute(sql.SQL("DROP DATABASE {} WITH (FORCE)").format(sql.Identifier(name)))
