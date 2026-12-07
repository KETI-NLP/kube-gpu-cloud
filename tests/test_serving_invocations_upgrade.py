"""Populated schema037/038/039 groups, invocations, erasures, and Unknown holds survive upgrades."""

import hashlib
from datetime import timedelta
from importlib.resources import files
from types import SimpleNamespace
from uuid import uuid4

import psycopg
import pytest
from fastapi.testclient import TestClient
from gpu_platform.adapters.postgres import serving
from gpu_platform.adapters.postgres.bootstrap import OTHER_PROJECT, PROJECT, seed
from gpu_platform.adapters.postgres.credit_management import CreditManagement
from gpu_platform.adapters.postgres.database import Database, migrate
from gpu_platform.application.service import Service
from gpu_platform.application.serving import ServingDeployments
from gpu_platform.application.serving_invocation_disposition import ServingInvocationDisposition
from gpu_platform.application.serving_invocations import ServingInvocationService
from gpu_platform.domain.models import Problem
from gpu_platform.domain.serving_invocations import completion_output
from gpu_platform.transport.api import create_app
from legacy_reservation_fixture import legacy_binding, legacy_unissued
from psycopg import sql
from test_quota_accounting import query
from test_serving_groups import prepared_group, worker
from test_serving_invocations import Engine, answer


@pytest.mark.parametrize(
    "version,stored_state",
    [
        (37, "Succeeded"),
        (38, "Succeeded"),
        (39, "Succeeded"),
        (40, "Succeeded"),
        (40, "Issued"),
        (40, "Unknown"),
        (40, "Withheld"),
    ],
)
def test_populated_upgrade_preserves_submitted_group_credit_and_invocations(
    postgres, version, stored_state, monkeypatch
):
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
                if p.name.endswith(".sql") and p.name[:3].isdigit() and int(p.name[:3]) <= version:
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
            with monkeypatch.context() as m:
                m.setattr(serving, "unissued", legacy_unissued)
                m.setattr(CreditManagement, "set_binding", legacy_binding)
                row, binding, _ = prepared_group(h)
                w, _ = worker(h, binding)
                assert w.once()
            prior_invocations = []
            if version >= 38:
                # Seed through operations present in schema038; current read queries require039.
                with db.uow() as u:
                    actor = ServingDeployments.actor(u, h.token)
                    group = u.serving_groups.get(actor.tenant_id, row["id"])
                    now = u.credit_management.now()
                    request = u.serving_invocations.issue(
                        actor,
                        group,
                        "before-upgrade",
                        Service.digest({"prompt": "old"}),
                        Engine().witness(group),
                        min(group["deadline"], now + timedelta(seconds=30)),
                        now,
                    )
                    if stored_state != "Issued":
                        u.serving_invocations.finish(
                            request["id"],
                            stored_state,
                            response=completion_output(answer(), 8)
                            if stored_state == "Succeeded"
                            else None,
                            reason=None if stored_state == "Succeeded" else "FixtureUnresolved",
                        )
                    u.commit()
                if version >= 39 and stored_state == "Succeeded":
                    with db.uow() as u:
                        actor = ServingDeployments.actor(u, h.token)
                        u.serving_invocations.withdraw(actor, request["id"])
                        u.serving_invocations.erase(actor, request["id"])
                        u.commit()
                prior_invocations = query(h, "SELECT * FROM control.serving_invocations")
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
            if version >= 39:
                for table in ("serving_invocation_withdrawals", "serving_invocation_erasures"):
                    before[table] = query(h, f"SELECT * FROM control.{table} ORDER BY 1")
            checksums = query(h, "SELECT * FROM public.schema_migrations ORDER BY name")
            assert len(checksums) == version
            migrate(dsn)
            migrate(dsn)
            assert (
                query(h, "SELECT * FROM public.schema_migrations ORDER BY name")[:version]
                == checksums
            )
            for t, value in before.items():
                after = query(h, f"SELECT * FROM control.{t} ORDER BY 1")
                if t == "credit_postings":
                    assert all(row.get("incident_position") is None for row in after)
                    after = [
                        {k: v for k, v in row.items() if k != "incident_position"} for row in after
                    ]
                assert after == value
            upgraded = query(h, "SELECT * FROM control.serving_invocations")
            assert [
                {k: v for k, v in i.items() if version >= 39 or k != "response_erased_at"}
                for i in upgraded
            ] == prior_invocations
            if version == 38:
                assert (
                    ServingInvocationService(db.uow).get(h.token, row["id"], request["id"])[
                        "response"
                    ]["text"]
                    == "Paris"
                )
                erased = ServingInvocationDisposition(db.uow).change(
                    h.token, row["id"], request["id"], erase=True
                )
                assert erased["response_sha256"] and not erased["output_retained"]
            if version >= 39 and stored_state == "Succeeded":
                old = ServingInvocationService(db.uow).get(h.token, row["id"], request["id"])
                assert old["response"] is None and old["reason"] == "ResponseErased"
            assert query(h, "SELECT * FROM control.serving_backends") == []
            assert query(h, "SELECT * FROM control.serving_invocation_credentials") == []
            manager = ServingInvocationService(db.uow, Engine())
            if stored_state != "Succeeded":
                assert len(query(h, "SELECT * FROM control.serving_invocation_slots")) == 1
                with pytest.raises(Problem, match="InvocationUnresolved"):
                    manager.complete(h.token, row["id"], {"prompt": "after upgrade"}, "upgrade")
                return
            result = manager.complete(h.token, row["id"], {"prompt": "after upgrade"}, "upgrade")
            assert result["state"] == "Succeeded"
            assert ServingInvocationService(db.uow).get(h.token, row["id"], result["id"]) == result
    finally:
        if db:
            db.close()
        with psycopg.connect(postgres, autocommit=True) as c:
            c.execute(sql.SQL("DROP DATABASE {}").format(sql.Identifier(name)))
