"""Upgrade populated schema044 without rewriting legacy identities or receipts."""

import hashlib
from importlib.resources import files
from uuid import uuid4

import psycopg
from gpu_platform.adapters.postgres.bootstrap import ALICE, PROJECT, TENANT, seed
from gpu_platform.adapters.postgres.database import migrate
from psycopg import sql


def test_044_agent_and_receipt_survive_route_upgrade(postgres):
    name = "route_upgrade_" + uuid4().hex[:12]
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
                if p.name.endswith(".sql") and int(p.name[:3]) <= 44:
                    body = p.read_text()
                    c.execute(body)
                    c.execute(
                        "INSERT INTO public.schema_migrations VALUES (%s,%s)",
                        (p.name, hashlib.sha256(body.encode()).hexdigest()),
                    )
        seed(dsn, {"alice": "test-alice", "bob": "test-bob", "operator": "test-operator"}, "local")
        aid = str(uuid4())
        with psycopg.connect(dsn) as c:
            c.execute(
                "INSERT INTO control.agents(id,tenant_id,project_id,source_id,cluster_uid,namespace,token_hash,runtime) VALUES (%s,%s,%s,%s,'old-cluster','old-namespace','old-hash','kubernetes-user-cpu-experimental')",
                (aid, TENANT, PROJECT, uuid4()),
            )
            before = c.execute("SELECT to_jsonb(a) FROM control.agents a").fetchone()[0]
            c.execute(
                "INSERT INTO control.admin_commands(tenant_id,actor_id,action,key,request_hash,response) VALUES (%s,%s,'agent.register','old-receipt','old-request-hash','{\"id\":\"old-receipt\"}'::jsonb)",
                (TENANT, ALICE),
            )
            receipts = c.execute("SELECT to_jsonb(i) FROM control.admin_commands i").fetchall()
        migrate(dsn)
        migrate(dsn)
        with psycopg.connect(dsn) as c:
            assert (
                c.execute("SELECT to_jsonb(a)-'routing' FROM control.agents a").fetchone()[0]
                == before
            )
            assert c.execute("SELECT routing FROM control.agents").fetchone()[0] is None
            assert (
                c.execute("SELECT to_jsonb(i) FROM control.admin_commands i").fetchall() == receipts
            )
            assert c.execute("SELECT count(*) FROM public.schema_migrations").fetchone()[0] == 45
    finally:
        with psycopg.connect(postgres, autocommit=True) as c:
            c.execute(sql.SQL("DROP DATABASE {}").format(sql.Identifier(name)))
