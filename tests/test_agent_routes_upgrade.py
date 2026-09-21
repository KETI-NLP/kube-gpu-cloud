"""Upgrade populated schema044/045 without rewriting legacy identities or receipts."""

import hashlib
from importlib.resources import files
from uuid import uuid4

import psycopg
import pytest
from gpu_platform.adapters.postgres.bootstrap import ALICE, PROJECT, TENANT, seed
from gpu_platform.adapters.postgres.database import expected_migrations, migrate
from psycopg import sql
from psycopg.types.json import Jsonb


@pytest.mark.parametrize("base", [44, 45, 46, 47])
def test_agent_and_receipt_survive_route_upgrade(postgres, base):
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
                if p.name.endswith(".sql") and int(p.name[:3]) <= base:
                    body = p.read_text()
                    c.execute(body)
                    c.execute(
                        "INSERT INTO public.schema_migrations VALUES (%s,%s)",
                        (p.name, hashlib.sha256(body.encode()).hexdigest()),
                    )
        seed(dsn, {"alice": "test-alice", "bob": "test-bob", "operator": "test-operator"}, "local")
        aid = str(uuid4())
        with psycopg.connect(dsn) as c:
            route = {
                "contract": "user-cpu-route-v1",
                "pool_id": str(uuid4()),
                "scope_id": str(uuid4()),
            }
            columns = ",routing" if base >= 45 else ""
            placeholders = ",%s" if base >= 45 else ""
            values = (aid, TENANT, PROJECT, uuid4()) + ((Jsonb(route),) if base >= 45 else ())
            c.execute(
                "INSERT INTO control.agents(id,tenant_id,project_id,source_id,cluster_uid,namespace,token_hash,runtime"
                + columns
                + ") VALUES (%s,%s,%s,%s,'old-cluster','old-namespace','old-hash','kubernetes-user-cpu-experimental'"
                + placeholders
                + ")",
                values,
            )
            before = c.execute("SELECT to_jsonb(a) FROM control.agents a").fetchone()[0]
            c.execute(
                "INSERT INTO control.admin_commands(tenant_id,actor_id,action,key,request_hash,response) VALUES (%s,%s,'agent.register','old-receipt','old-request-hash','{\"id\":\"old-receipt\"}'::jsonb)",
                (TENANT, ALICE),
            )
            receipts = c.execute("SELECT to_jsonb(i) FROM control.admin_commands i").fetchall()
        reporting_before = {}
        if base >= 46:
            with psycopg.connect(dsn) as c:
                for source in (
                    "local-spool",
                    "kubernetes-pod-log-v1",
                    "kubernetes-checkpoint-log-v1",
                ):
                    wid, attempt, producer = uuid4(), uuid4(), uuid4()
                    c.execute(
                        "INSERT INTO control.workloads(id,tenant_id,project_id,submitter_id,billing_team_id,spec) VALUES (%s,%s,%s,%s,%s,'{}')",
                        (wid, TENANT, PROJECT, ALICE, PROJECT),
                    )
                    c.execute(
                        "INSERT INTO control.attempts(id,tenant_id,project_id,workload_id,agent_id) VALUES (%s,%s,%s,%s,%s)",
                        (attempt, TENANT, PROJECT, wid, aid),
                    )
                    contract = (
                        Jsonb({"baseline": 0, "end": 2, "total": 6})
                        if source == "kubernetes-checkpoint-log-v1"
                        else None
                    )
                    c.execute(
                        "INSERT INTO control.report_producers(id,attempt_id,agent_id,epoch,rank,pod_uid,boot_id,token_hash,expires_at,source,progress_contract) VALUES (%s,%s,%s,1,0,%s,%s,%s,clock_timestamp()+interval '60 seconds',%s,%s)",
                        (producer, attempt, aid, uuid4(), uuid4(), "a" * 64, source, contract),
                    )
                    c.execute(
                        "INSERT INTO control.progress_reports(producer_id,seq,body,body_hash) VALUES (%s,1,'{\"seq\":1}','old-body-hash')",
                        (producer,),
                    )
                    c.execute(
                        'INSERT INTO control.report_collection_status(producer_id,seq,body) VALUES (%s,1,\'{"state":"Complete"}\')',
                        (producer,),
                    )
                    c.execute(
                        "INSERT INTO control.report_revocations(producer_id) VALUES (%s)",
                        (producer,),
                    )
                    c.execute(
                        "INSERT INTO control.report_retirements(producer_id,state,request,request_hash,receipt) VALUES (%s,'Complete','{}',repeat('a',64),'{\"state\":\"Complete\"}')",
                        (producer,),
                    )
                for table in (
                    "report_producers",
                    "progress_reports",
                    "report_collection_status",
                    "report_revocations",
                    "report_retirements",
                ):
                    reporting_before[table] = c.execute(
                        f"SELECT to_jsonb(x) FROM control.{table} x ORDER BY to_jsonb(x)::text"
                    ).fetchall()
        migrate(dsn)
        migrate(dsn)
        with psycopg.connect(dsn) as c:
            assert (
                c.execute(
                    "SELECT to_jsonb(a)"
                    + ("-'routing'" if base == 44 else "")
                    + " FROM control.agents a"
                ).fetchone()[0]
                == before
            )
            if base == 44:
                assert c.execute("SELECT routing FROM control.agents").fetchone()[0] is None
            assert (
                c.execute("SELECT to_jsonb(i) FROM control.admin_commands i").fetchall() == receipts
            )
            for table, rows in reporting_before.items():
                assert (
                    c.execute(
                        f"SELECT to_jsonb(x) FROM control.{table} x ORDER BY to_jsonb(x)::text"
                    ).fetchall()
                    == rows
                )
            assert c.execute("SELECT count(*) FROM public.schema_migrations").fetchone()[0] == len(
                expected_migrations()
            )
    finally:
        with psycopg.connect(postgres, autocommit=True) as c:
            c.execute(sql.SQL("DROP DATABASE {}").format(sql.Identifier(name)))
