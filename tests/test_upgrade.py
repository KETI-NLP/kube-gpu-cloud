import hashlib
from importlib.resources import files
from uuid import uuid4

import psycopg
from gpu_platform.adapters.postgres.bootstrap import ALICE, PROJECT, TENANT, seed
from gpu_platform.adapters.postgres.database import Database, migrate
from gpu_platform.application.scheduler import Scheduler
from gpu_platform.domain.models import Actor
from psycopg import sql


def test_populated_v03_upgrade_preserves_work_and_backfills_billing_team(postgres):
    name = "upgrade_" + uuid4().hex[:16]
    with psycopg.connect(postgres, autocommit=True) as c:
        c.execute(sql.SQL("CREATE DATABASE {}").format(sql.Identifier(name)))
    dsn = postgres.replace("dbname=postgres", "dbname=" + name)
    try:
        body = (
            files("gpu_platform.adapters.postgres")
            .joinpath("migrations/001_initial.sql")
            .read_text()
        )
        wid, aid = uuid4(), uuid4()
        with psycopg.connect(dsn) as c:
            c.execute(body)
            c.execute(
                "CREATE TABLE public.schema_migrations(name text PRIMARY KEY,checksum text NOT NULL)"
            )
            c.execute(
                "INSERT INTO public.schema_migrations VALUES (%s,%s)",
                ("001_initial.sql", hashlib.sha256(body.encode()).hexdigest()),
            )
            c.execute("INSERT INTO control.tenants(id) VALUES (%s)", (TENANT,))
            c.execute(
                "INSERT INTO control.principals(id,tenant_id,subject,token_hash) VALUES (%s,%s,'alice','old-token-hash')",
                (ALICE, TENANT),
            )
            c.execute(
                "INSERT INTO control.projects(id,tenant_id,name) VALUES (%s,%s,'old-project')",
                (PROJECT, TENANT),
            )
            c.execute(
                "INSERT INTO control.memberships(tenant_id,project_id,principal_id,role) VALUES (%s,%s,%s,'researcher')",
                (TENANT, PROJECT, ALICE),
            )
            c.execute(
                "INSERT INTO control.workloads(id,tenant_id,project_id,submitter_id,spec) VALUES (%s,%s,%s,%s,'{}')",
                (wid, TENANT, PROJECT, ALICE),
            )
            c.execute(
                "INSERT INTO control.attempts(id,tenant_id,project_id,workload_id,phase) VALUES (%s,%s,%s,%s,'Preparing')",
                (aid, TENANT, PROJECT, wid),
            )
            c.execute(
                "INSERT INTO control.ledger(id,tenant_id,project_id,attempt_id,event_key,gpu_ms) VALUES (%s,%s,%s,%s,'legacy',0)",
                (uuid4(), TENANT, PROJECT, aid),
            )
        migrate(dsn)
        seed(
            dsn,
            {"alice": "unused-replacement", "bob": "new-bob", "operator": "new-operator"},
            "local",
        )
        migrate(dsn)
        with psycopg.connect(dsn) as c:
            assert c.execute("SELECT id,billing_team_id FROM control.workloads").fetchone() == (
                wid,
                PROJECT,
            )
            assert (
                c.execute(
                    "SELECT token_hash FROM control.principals WHERE id=%s", (ALICE,)
                ).fetchone()[0]
                == "old-token-hash"
            )
            assert c.execute("SELECT event_key,gpu_ms FROM control.ledger").fetchone() == (
                "legacy",
                0,
            )
            assert c.execute("SELECT count(*) FROM public.schema_migrations").fetchone()[0] == 2
        db = Database(dsn)
        try:
            with db.uow() as u:
                w = u.workloads.get(Actor(TENANT, ALICE, "alice"), wid)
            assert Scheduler(db.uow, None).admit(w)
        finally:
            db.close()
    finally:
        with psycopg.connect(postgres, autocommit=True) as c:
            c.execute(sql.SQL("DROP DATABASE {}").format(sql.Identifier(name)))
