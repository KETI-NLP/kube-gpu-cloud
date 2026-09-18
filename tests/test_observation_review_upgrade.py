"""Populated v0.58 evidence survives schema036 without re-signing or rewriting receipts."""

import hashlib
from importlib.resources import files
from uuid import uuid4

import psycopg
from gpu_platform.adapters.postgres.bootstrap import PROJECT, seed
from gpu_platform.adapters.postgres.database import Database, migrate
from gpu_platform.application.observations import ObservationService
from gpu_platform_evidence.observation import signed
from psycopg import sql
from psycopg.rows import dict_row
from test_observation_ingest import batches, registration


def test_populated035_upgrade_preserves_receipts_and_old_source_ingest(postgres):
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
                if p.name.endswith(".sql") and p.name < "036":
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
                == 36
            )
            assert c.execute("SELECT * FROM control.observation_policies").fetchall() == []
        assert svc.ingest("observer", signed(key, reg, bs[0])) == receipt
        assert svc.ingest("observer", signed(key, reg, bs[1]))["head_sequence"] == 2
    finally:
        if db:
            db.close()
        with psycopg.connect(postgres, autocommit=True) as c:
            c.execute(sql.SQL("DROP DATABASE {}").format(sql.Identifier(name)))
