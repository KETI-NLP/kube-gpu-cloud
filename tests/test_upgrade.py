import hashlib
from importlib.resources import files
from uuid import uuid4

import psycopg
import pytest
from conftest import assert_all_migrations_applied
from gpu_platform.adapters.postgres.bootstrap import ALICE, PROJECT, TENANT, seed
from gpu_platform.adapters.postgres.database import Database, migrate
from gpu_platform.application.administration import Administration
from gpu_platform.application.scheduler import Scheduler
from gpu_platform.domain.models import Actor, Problem
from psycopg import sql


@pytest.mark.parametrize("revoked", [None, "principal", "membership"])
def test_populated_v03_upgrade_preserves_work_and_backfills_billing_team(postgres, revoked):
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
            if revoked == "principal":
                c.execute("UPDATE control.principals SET disabled=true WHERE id=%s", (ALICE,))
            elif revoked == "membership":
                c.execute(
                    "UPDATE control.memberships SET active=false WHERE principal_id=%s", (ALICE,)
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
            assert_all_migrations_applied(c)
        db = Database(dsn)
        try:
            with db.uow() as u:
                w = u.workloads.get(Actor(TENANT, ALICE, "alice"), wid)
            if revoked:
                admin = Administration(db.uow)
                project = PROJECT if revoked == "membership" else None
                values = (
                    {"active": True, "role": "researcher"}
                    if project
                    else {"disabled": False, "policy_admin": False}
                )
                admin.change(
                    "new-operator",
                    ALICE,
                    project,
                    2,
                    {**values, "reason": "post-upgrade restore"},
                    "restore",
                )
                with pytest.raises(Problem, match="PermissionRevoked"):
                    Scheduler(db.uow, None).admit(w)
            else:
                assert Scheduler(db.uow, None).admit(w)
        finally:
            db.close()
    finally:
        with psycopg.connect(postgres, autocommit=True) as c:
            c.execute(sql.SQL("DROP DATABASE {}").format(sql.Identifier(name)))


@pytest.mark.parametrize(
    "source_schema", [14, 16, 17, 18, 19, 20, 21, 22, 23, 24, 25, 26, 27, 28, 29, 30, 31]
)
def test_populated_report_history_and_checkpoint_survive_upgrade(postgres, source_schema):
    name = "report_upgrade_" + uuid4().hex[:16]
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
                if p.name.endswith(".sql") and int(p.name[:3]) <= source_schema:
                    body = p.read_text()
                    c.execute(body)
                    c.execute(
                        "INSERT INTO public.schema_migrations VALUES (%s,%s)",
                        (p.name, hashlib.sha256(body.encode()).hexdigest()),
                    )
        seed(dsn, {"alice": "old-alice", "bob": "old-bob", "operator": "old-operator"}, "local")
        wid, aid, agent, producer = [uuid4() for _ in range(4)]
        with psycopg.connect(dsn) as c:
            c.execute(
                "INSERT INTO control.workloads(id,tenant_id,project_id,submitter_id,spec,billing_team_id) VALUES (%s,%s,%s,%s,'{}',%s)",
                (wid, TENANT, PROJECT, ALICE, PROJECT),
            )
            c.execute(
                "INSERT INTO control.attempts(id,tenant_id,project_id,workload_id) VALUES (%s,%s,%s,%s)",
                (aid, TENANT, PROJECT, wid),
            )
            c.execute(
                "INSERT INTO control.agents(id,tenant_id,project_id,source_id,cluster_uid,namespace,token_hash) VALUES (%s,%s,%s,%s,'legacy-cluster','legacy-namespace','legacy-token')",
                (agent, TENANT, PROJECT, uuid4()),
            )
            c.execute(
                "INSERT INTO control.report_producers(id,attempt_id,agent_id,epoch,rank,pod_uid,boot_id,token_hash,expires_at) VALUES (%s,%s,%s,1,0,%s,%s,%s,clock_timestamp()+interval '60 seconds')",
                (producer, aid, agent, uuid4(), uuid4(), "a" * 64),
            )
            c.execute(
                "INSERT INTO control.progress_reports(producer_id,seq,body,body_hash) VALUES (%s,1,'{\"preserved\":true}','original-hash')",
                (producer,),
            )
            if source_schema >= 16:
                c.execute(
                    "INSERT INTO control.checkpoints(id,workload_id,state,body,body_hash,completed_at) VALUES (%s,%s,'Complete','{}','original-checkpoint-hash',clock_timestamp())",
                    (aid, wid),
                )
                checkpoint_before = c.execute("SELECT * FROM control.checkpoints").fetchall()
            before = c.execute("SELECT row_to_json(p) FROM control.report_producers p").fetchone()[
                0
            ]
            history = c.execute("SELECT * FROM control.progress_reports").fetchall()
            inventory_before = {}
            if source_schema >= 20:
                c.execute(
                    "INSERT INTO control.inventory_scopes(agent_id,tenant_id,project_id,namespace_uid) VALUES (%s,%s,%s,%s)",
                    (agent, TENANT, PROJECT, str(uuid4())),
                )
                c.execute(
                    "INSERT INTO control.inventory_events(agent_id,revision,kind,body) VALUES (%s,1,'Bound','{}')",
                    (agent,),
                )
                inventory_before = {
                    t: c.execute(f"SELECT * FROM control.{t}").fetchall()
                    for t in ("inventory_scopes", "inventory_events")
                }
            if source_schema >= 21:
                c.execute("UPDATE control.attempts SET agent_id=%s WHERE id=%s", (agent, aid))
                c.execute(
                    "INSERT INTO control.inventory_attempt_links(id,tenant_id,project_id,agent_id,"
                    "workload_id,attempt_id,actor_id,source_id,namespace_uid,scope_revision,"
                    "scan_seq,scan_digest,reason,context) "
                    "SELECT %s,%s,%s,a.id,%s,%s,%s,a.source_id,s.namespace_uid,1,1,%s,"
                    "'preserved context','{\"preserved\":true}' "
                    "FROM control.agents a JOIN control.inventory_scopes s ON s.agent_id=a.id",
                    (uuid4(), TENANT, PROJECT, wid, aid, ALICE, "a" * 64),
                )
                inventory_before["inventory_attempt_links"] = c.execute(
                    "SELECT * FROM control.inventory_attempt_links"
                ).fetchall()
            if source_schema >= 22:
                lease_id = uuid4()
                c.execute(
                    "INSERT INTO control.access_leases(id,tenant_id,project_id,principal_id,agent_id,"
                    "source_id,cluster_uid,namespace,namespace_uid,principal_revision,membership_revision,"
                    "agent_revision,profile,requested_ttl_seconds,expires_at,max_expires_at,reason) "
                    "SELECT %s,%s,%s,%s,a.id,a.source_id,a.cluster_uid,a.namespace,s.namespace_uid,"
                    "1,1,a.revision,'workload-observer',600,clock_timestamp()+interval '600 seconds',"
                    "clock_timestamp()+interval '24 hours','preserved request' "
                    "FROM control.agents a JOIN control.inventory_scopes s ON s.agent_id=a.id",
                    (lease_id, TENANT, PROJECT, ALICE),
                )
                c.execute(
                    "INSERT INTO control.access_lease_events(lease_id,revision,actor_id,kind,body) "
                    "VALUES (%s,1,%s,'Requested','{\"preserved\":true}')",
                    (lease_id, ALICE),
                )
                for table in ("access_leases", "access_lease_events"):
                    inventory_before[table] = c.execute(f"SELECT * FROM control.{table}").fetchall()
            if source_schema >= 28:
                draft = uuid4()
                c.execute(
                    "INSERT INTO control.serving_deployments"
                    "(id,tenant_id,project_id,owner_id,name,pool_id,profile,max_allocated_seconds,plan)"
                    " VALUES (%s,%s,%s,%s,'preserved draft',%s,'qwen25-05b-lws-v1',300,'{}')",
                    (draft, TENANT, PROJECT, ALICE, "33333333-3333-4333-8333-333333333333"),
                )
                inventory_before["serving_deployments"] = c.execute(
                    "SELECT * FROM control.serving_deployments"
                ).fetchall()
        migrate(dsn)
        migrate(dsn)
        with psycopg.connect(dsn) as c:
            after = c.execute("SELECT row_to_json(p) FROM control.report_producers p").fetchone()[0]
            if source_schema >= 16:
                assert (
                    c.execute("SELECT * FROM control.checkpoints").fetchall() == checkpoint_before
                )
            assert {k: after[k] for k in before} == before
            assert after["source"] == "local-spool" and after["not_before"] is None
            assert c.execute(
                "SELECT report_profile,rendezvous_profile FROM control.agents"
            ).fetchone() == (None, None)
            assert c.execute("SELECT * FROM control.progress_reports").fetchall() == history
            assert c.execute("SELECT count(*) FROM control.report_revocations").fetchone() == (0,)
            assert c.execute("SELECT count(*) FROM control.report_retirements").fetchone() == (0,)
            assert c.execute("SELECT count(*) FROM control.inventory_scopes").fetchone() == (
                1 if source_schema >= 20 else 0,
            )
            for table, rows in inventory_before.items():
                cursor = c.execute(f"SELECT * FROM control.{table}")
                upgraded = cursor.fetchall()
                if table == "access_leases":
                    # SQL063 adds nullable serving targets; every legacy agent
                    # field stays exact and no serving authority is backfilled.
                    assert [column.name for column in cursor.description][-2:] == [
                        "serving_group_id",
                        "serving_lws_uid",
                    ]
                    assert all(row[-2:] == (None, None) for row in upgraded)
                    upgraded = [row[:-2] for row in upgraded]
                assert upgraded == rows
            assert c.execute("SELECT count(*) FROM control.inventory_attempt_links").fetchone() == (
                1 if source_schema >= 21 else 0,
            )
            assert c.execute("SELECT count(*) FROM control.access_leases").fetchone() == (
                1 if source_schema >= 22 else 0,
            )
            assert c.execute("SELECT count(*) FROM control.execution_objects").fetchone() == (0,)
            assert c.execute("SELECT count(*) FROM control.reader_providers").fetchone() == (0,)
            assert c.execute("SELECT count(*) FROM control.cluster_sessions").fetchone() == (0,)
            assert c.execute("SELECT count(*) FROM control.cluster_credentials").fetchone() == (0,)
            assert c.execute("SELECT count(*) FROM control.access_credentials").fetchone() == (0,)
            assert c.execute("SELECT count(*) FROM control.access_issuers").fetchone() == (0,)
            assert_all_migrations_applied(c)
    finally:
        with psycopg.connect(postgres, autocommit=True) as c:
            c.execute(sql.SQL("DROP DATABASE {}").format(sql.Identifier(name)))
