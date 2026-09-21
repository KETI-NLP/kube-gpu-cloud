"""Populated user-serving schemas survive later append-only migrations."""

import hashlib
from importlib.resources import files
from uuid import uuid4

import psycopg
import pytest
from conftest import assert_all_migrations_applied
from gpu_platform.adapters.postgres.bootstrap import ALICE, PROJECT, TENANT, seed
from gpu_platform.adapters.postgres.database import migrate
from gpu_platform.adapters.postgres.serving import Serving
from gpu_platform.domain.models import Actor
from gpu_platform.domain.serving import plan
from psycopg import sql
from psycopg.rows import dict_row


@pytest.mark.parametrize("version", [49, 50, 51, 52, 53, 54, 55])
def test_upgrade_preserves_legacy_draft_and_oidc_mapping(postgres, version):
    name = "serving_upgrade_" + uuid4().hex[:12]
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
                if p.name.endswith(".sql") and int(p.name[:3]) <= version:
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
        with psycopg.connect(dsn, row_factory=dict_row) as c:
            Serving(c).create(
                Actor(TENANT, ALICE, "alice"),
                {
                    "project_id": str(PROJECT),
                    "pool_id": "33333333-3333-4333-8333-333333333333",
                    "name": "old trial",
                    "profile": "qwen25-05b-lws-v1",
                    "max_allocated_seconds": 300,
                },
                plan(PROJECT, 300),
            )
            c.execute(
                "INSERT INTO control.external_identities VALUES ('https://issuer.example','subject',%s,%s,clock_timestamp())",
                (TENANT, ALICE),
            )
            before = {
                table: c.execute(f"SELECT to_jsonb(t) AS value FROM control.{table} t").fetchall()
                for table in ("serving_deployments", "external_identities", "billing_accounts")
            }
        migrate(dsn)
        migrate(dsn)
        with psycopg.connect(dsn, row_factory=dict_row) as c:
            assert_all_migrations_applied(c)
            for table, rows in before.items():
                assert (
                    c.execute(f"SELECT to_jsonb(t) AS value FROM control.{table} t").fetchall()
                    == rows
                )
            assert not c.execute("SELECT * FROM control.user_serving_intents").fetchall()
            assert not c.execute("SELECT * FROM control.user_serving_routes").fetchall()
            assert not c.execute("SELECT * FROM control.user_serving_starts").fetchall()
            assert not c.execute("SELECT * FROM control.user_serving_placements").fetchall()
            assert not c.execute("SELECT * FROM control.user_serving_group_placements").fetchall()
            assert not c.execute("SELECT * FROM control.serving_observation_links").fetchall()
            assert not c.execute(
                "SELECT * FROM control.serving_observation_link_revocations"
            ).fetchall()
            assert not c.execute("SELECT * FROM control.user_serving_engine_profiles").fetchall()
            assert not c.execute("SELECT * FROM control.user_serving_scopes").fetchall()
            assert not c.execute("SELECT * FROM control.user_serving_scope_objects").fetchall()
            assert not c.execute("SELECT * FROM control.user_serving_scope_commands").fetchall()
            assert not c.execute("SELECT * FROM control.user_serving_scope_events").fetchall()
    finally:
        with psycopg.connect(postgres, autocommit=True) as c:
            c.execute(sql.SQL("DROP DATABASE {}").format(sql.Identifier(name)))
