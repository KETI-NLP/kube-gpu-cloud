"""Populated schema035/036 evidence and hold policy survive archive migration037."""

import hashlib
from importlib.resources import files
from uuid import uuid4

import psycopg
import pytest
from gpu_platform.adapters.postgres.bootstrap import PROJECT, seed
from gpu_platform.adapters.postgres.database import Database, migrate
from gpu_platform.application.observations import ObservationService
from gpu_platform_evidence.observation import signed
from psycopg import sql
from psycopg.rows import dict_row
from test_observation_ingest import batches, registration


@pytest.mark.parametrize("boundary", ["036", "037"])
def test_populated035_036_upgrade_preserves_receipts_and_old_source_ingest(postgres, boundary):
    name = "obs_upgrade_" + uuid4().hex[:16]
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
                if p.name.endswith(".sql") and p.name < boundary:
                    text = p.read_text()
                    c.execute(text)
                    c.execute(
                        "INSERT INTO public.schema_migrations VALUES (%s,%s)",
                        (p.name, hashlib.sha256(text.encode()).hexdigest()),
                    )
        seed(dsn, {"alice": "alice", "bob": "bob", "operator": "operator"}, "local")
        db = Database(dsn, max_size=2)
        svc = ObservationService(db.uow)
        key, reg = registration()
        svc.register(
            "operator",
            {
                "project_id": str(PROJECT),
                "registration": reg,
                "token_hash": hashlib.sha256(b"observer").hexdigest(),
                "reason": "v58 source",
            },
            0,
            "register",
        )
        if boundary == "037":
            from uuid import UUID

            from gpu_platform.application.observation_review import ObservationReviewService

            ObservationReviewService(db.uow).mutate(
                "operator",
                UUID(reg["registration"]["source_id"]),
                "policy",
                {
                    "freshness_seconds": 60,
                    "retention_days": 30,
                    "hold": True,
                    "reason": "hold before upgrade",
                },
                "policy",
                0,
            )
        bs = batches(reg)
        receipt = svc.ingest("observer", signed(key, reg, bs[0]))
        with psycopg.connect(dsn, row_factory=dict_row) as c:
            before = {
                t: c.execute(f"SELECT * FROM control.{t}").fetchall()
                for t in (
                    "observation_sources",
                    "observation_registrations",
                    "observation_sessions",
                    "observation_batches",
                )
            }
        migrate(dsn)
        with psycopg.connect(dsn, row_factory=dict_row) as c:
            assert before == {t: c.execute(f"SELECT * FROM control.{t}").fetchall() for t in before}
            assert (
                c.execute("SELECT count(*) AS n FROM public.schema_migrations").fetchone()["n"]
                == 37
            )
            policies = c.execute("SELECT * FROM control.observation_policies").fetchall()
            assert (
                (len(policies) == 1 and policies[0]["hold"])
                if boundary == "037"
                else policies == []
            )
        assert svc.ingest("observer", signed(key, reg, bs[0])) == receipt
        assert svc.ingest("observer", signed(key, reg, bs[1]))["head_sequence"] == 2
    finally:
        if db:
            db.close()
        with psycopg.connect(postgres, autocommit=True) as c:
            c.execute(sql.SQL("DROP DATABASE {}").format(sql.Identifier(name)))
