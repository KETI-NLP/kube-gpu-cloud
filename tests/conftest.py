import hashlib
import importlib.util
import tempfile
from importlib.resources import files
from pathlib import Path
from types import SimpleNamespace
from uuid import uuid4

import psycopg
import pytest
from fastapi.testclient import TestClient
from gpu_platform.adapters.fake_runtime import DurableFakeRuntime
from gpu_platform.adapters.postgres.bootstrap import OTHER_PROJECT, PROJECT, seed
from gpu_platform.adapters.postgres.database import Database, migrate
from gpu_platform.application.service import Service
from gpu_platform.application.worker import Worker
from gpu_platform.transport.api import create_app
from psycopg import sql
from psycopg.rows import dict_row, tuple_row


def assert_all_migrations_applied(conn):
    expected = {
        (p.name, hashlib.sha256(p.read_bytes()).hexdigest())
        for p in files("gpu_platform.adapters.postgres").joinpath("migrations").iterdir()
        if p.name.endswith(".sql")
    }
    with conn.cursor(row_factory=tuple_row) as cursor:
        actual = set(
            cursor.execute("SELECT name,checksum FROM public.schema_migrations").fetchall()
        )
    assert actual == expected


@pytest.fixture(scope="session")
def postgres():
    path = Path(__file__).resolve().parents[1] / "scripts/local_postgres.py"
    spec = importlib.util.spec_from_file_location("local_pg", path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    with tempfile.TemporaryDirectory(prefix="gputest-") as directory:
        instance = module.LocalPostgres(Path(directory))
        try:
            yield instance.start()
        finally:
            instance.stop()


@pytest.fixture
def h(postgres):
    name = "test_" + uuid4().hex[:16]
    with psycopg.connect(postgres, autocommit=True) as c:
        c.execute(sql.SQL("CREATE DATABASE {}").format(sql.Identifier(name)))
    dsn = postgres.replace("dbname=postgres", "dbname=" + name)
    migrate(dsn)
    tokens = {
        "alice": "test-alice-token",
        "bob": "test-bob-token",
        "operator": "test-operator-token",
    }
    seed(dsn, tokens, "local")
    db = Database(dsn, max_size=8)
    svc = Service(db.uow)
    runtime = DurableFakeRuntime(dsn)
    app = create_app(svc, db.run, "test-cursor-secret-that-is-over-32-bytes")
    with TestClient(app) as client:
        yield SimpleNamespace(
            dsn=dsn,
            db=db,
            service=svc,
            runtime=runtime,
            worker=Worker(db.uow, runtime),
            client=client,
            token=tokens["alice"],
            bob=tokens["bob"],
            operator=tokens["operator"],
            project=str(PROJECT),
            other_project=str(OTHER_PROJECT),
            headers={"Authorization": "Bearer " + tokens["alice"]},
            app=app,
        )
    db.close()
    with psycopg.connect(postgres, autocommit=True) as c:
        c.execute(sql.SQL("DROP DATABASE {}").format(sql.Identifier(name)))


@pytest.fixture
def submit(h):
    def call(key="test-submit", body=None):
        return h.client.post(
            "/api/v1/workloads",
            json=body or {"project_id": h.project},
            headers={**h.headers, "Idempotency-Key": key},
        )

    return call


def query(h, statement, args=()):
    with psycopg.connect(h.dsn, row_factory=dict_row) as c:
        return c.execute(statement, args).fetchall()
