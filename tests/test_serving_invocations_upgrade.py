"""Populated schema037 groups, Unknown holds, and audit survive the additive migration038."""

import hashlib
from importlib.resources import files
from types import SimpleNamespace
from uuid import uuid4

import psycopg
from fastapi.testclient import TestClient
from gpu_platform.adapters.postgres.bootstrap import OTHER_PROJECT, PROJECT, seed
from gpu_platform.adapters.postgres.database import Database, migrate
from gpu_platform.application.service import Service
from gpu_platform.application.serving_invocations import ServingInvocationService
from gpu_platform.transport.api import create_app
from psycopg import sql
from test_quota_accounting import query
from test_serving_groups import prepared_group, worker
from test_serving_invocations import Engine


def test_populated037_upgrade_preserves_submitted_group_and_credit(postgres):
    name = "invoke_upgrade_" + uuid4().hex[:16]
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
                if p.name.endswith(".sql") and p.name < "038":
                    body = p.read_text()
                    c.execute(body)
                    c.execute(
                        "INSERT INTO public.schema_migrations VALUES (%s,%s)",
                        (p.name, hashlib.sha256(body.encode()).hexdigest()),
                    )
        tokens = {
            "alice": "test-alice-token",
            "bob": "test-bob-token",
            "operator": "test-operator-token",
        }
        seed(dsn, tokens, "local")
        db = Database(dsn)
        svc = Service(db.uow)
        app = create_app(svc, db.run, "invocation-upgrade-test-cursor-over-32-bytes")
        with TestClient(app) as client:
            h = SimpleNamespace(
                dsn=dsn,
                db=db,
                service=svc,
                client=client,
                token=tokens["alice"],
                bob=tokens["bob"],
                operator=tokens["operator"],
                project=str(PROJECT),
                other_project=str(OTHER_PROJECT),
                headers={"Authorization": "Bearer " + tokens["alice"]},
            )
            row, binding, _ = prepared_group(h)
            w, _ = worker(h, binding)
            assert w.once()
            before = {
                t: query(h, f"SELECT * FROM control.{t} ORDER BY 1")
                for t in (
                    "serving_deployments",
                    "serving_groups",
                    "serving_commands",
                    "serving_group_events",
                    "workloads",
                    "attempts",
                    "ledger",
                    "credit_holds",
                    "credit_postings",
                    "reservations",
                    "audit",
                )
            }
            checksums = query(h, "SELECT * FROM public.schema_migrations ORDER BY name")
            assert len(checksums) == 37
            migrate(dsn)
            migrate(dsn)
            assert (
                query(h, "SELECT * FROM public.schema_migrations ORDER BY name")[:37] == checksums
            )
            for t, value in before.items():
                assert query(h, f"SELECT * FROM control.{t} ORDER BY 1") == value
            assert query(h, "SELECT * FROM control.serving_invocations") == []
            manager = ServingInvocationService(db.uow, Engine())
            result = manager.complete(h.token, row["id"], {"prompt": "after upgrade"}, "upgrade")
            assert result["state"] == "Succeeded"
            assert ServingInvocationService(db.uow).get(h.token, row["id"], result["id"]) == result
    finally:
        if db:
            db.close()
        with psycopg.connect(postgres, autocommit=True) as c:
            c.execute(sql.SQL("DROP DATABASE {}").format(sql.Identifier(name)))
