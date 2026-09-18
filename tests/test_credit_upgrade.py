import hashlib
from datetime import UTC, datetime
from importlib.resources import files
from types import SimpleNamespace
from uuid import uuid4

import psycopg
from gpu_platform.adapters.postgres.bootstrap import ALICE, PROJECT, TENANT, seed
from gpu_platform.adapters.postgres.database import Database, migrate
from gpu_platform.application.credits import CreditService
from psycopg import sql
from test_credits import CLASSES, RATES, source


def test_v010_charge_survives_management_upgrade_and_new_grant(postgres):
    name = "credit_upgrade_" + uuid4().hex[:16]
    with psycopg.connect(postgres, autocommit=True) as c:
        c.execute(sql.SQL("CREATE DATABASE {}").format(sql.Identifier(name)))
    dsn = postgres.replace("dbname=postgres", "dbname=" + name)
    db = None
    try:
        with psycopg.connect(dsn) as c:
            c.execute(
                "CREATE TABLE public.schema_migrations(name text PRIMARY KEY,checksum text NOT NULL)"
            )
            for p in sorted(
                files("gpu_platform.adapters.postgres").joinpath("migrations").iterdir(),
                key=lambda p: p.name,
            ):
                if p.name.endswith(".sql") and p.name < "008":
                    body = p.read_text()
                    c.execute(body)
                    c.execute(
                        "INSERT INTO public.schema_migrations VALUES (%s,%s)",
                        (p.name, hashlib.sha256(body.encode()).hexdigest()),
                    )
        seed(
            dsn,
            {"alice": "upgrade-alice", "bob": "upgrade-bob", "operator": "upgrade-operator"},
            "local",
        )
        db = Database(dsn)
        # Build the old schema fixture without running a newer writer against it.
        wid, aid = uuid4(), uuid4()
        with psycopg.connect(dsn) as c:
            c.execute(
                "INSERT INTO control.workloads(id,tenant_id,project_id,submitter_id,spec,billing_team_id) VALUES (%s,%s,%s,%s,'{}',%s)",
                (wid, TENANT, PROJECT, ALICE, PROJECT),
            )
            c.execute(
                "INSERT INTO control.attempts(id,tenant_id,project_id,workload_id) VALUES (%s,%s,%s,%s)",
                (aid, TENANT, PROJECT, wid),
            )
        with db.uow() as u:
            version = uuid4()
            u.credits.publish(TENANT, version, datetime(2020, 1, 1, tzinfo=UTC), RATES)
            u.credits.pin(TENANT, wid, version, "test", CLASSES)
            aid = u.conn.execute(
                "SELECT id FROM control.attempts WHERE workload_id=%s", (wid,)
            ).fetchone()["id"]
            u.commit()
        lid = source(SimpleNamespace(dsn=dsn), aid)
        with db.uow() as u:
            old = u.credits.price(TENANT, lid)
            u.commit()
        migrate(dsn)
        migrate(dsn)
        with db.uow() as u:
            updated = u.credits.price(TENANT, lid)
            assert {k: updated[k] for k in old} == old
            assert updated["grant_id"] is None
            u.commit()
        grant = CreditService(db.uow).change(
            "upgrade-operator",
            "grant",
            PROJECT,
            {"amount_microcredits": "5", "source": "upgrade-test", "reason": "post migration"},
            0,
            "new-grant",
        )
        assert grant["amount_microcredits"] == "5"
        with psycopg.connect(dsn) as c:
            assert c.execute(
                "SELECT kind,count(*) FROM control.credit_postings GROUP BY kind ORDER BY kind"
            ).fetchall() == [("Charge", 1), ("Grant", 1)]
            assert c.execute("SELECT count(*) FROM public.schema_migrations").fetchone()[0] == 29
    finally:
        if db:
            db.close()
        with psycopg.connect(postgres, autocommit=True) as c:
            c.execute(sql.SQL("DROP DATABASE {}").format(sql.Identifier(name)))
