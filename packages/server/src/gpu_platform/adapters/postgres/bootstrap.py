"""Explicit local-only fixture provisioning, never an operating API for permissions."""

import hashlib
import os
import secrets
from pathlib import Path
from uuid import UUID

import psycopg

TENANT = UUID("11111111-1111-4111-8111-111111111110")
ALICE = UUID("11111111-1111-4111-8111-111111111112")
BOB = UUID("11111111-1111-4111-8111-111111111113")
PROJECT = UUID("11111111-1111-4111-8111-111111111111")
OTHER_PROJECT = UUID("11111111-1111-4111-8111-111111111114")


def seed(dsn: str, tokens: dict[str, str], profile: str):
    if profile != "local":
        raise RuntimeError("Local fixtures cannot be used in production")
    with psycopg.connect(dsn) as c:
        c.execute("INSERT INTO control.tenants(id) VALUES (%s) ON CONFLICT DO NOTHING", (TENANT,))
        for subject, pid, project in [("alice", ALICE, PROJECT), ("bob", BOB, OTHER_PROJECT)]:
            c.execute(
                "INSERT INTO control.principals(id,tenant_id,subject,token_hash) VALUES (%s,%s,%s,%s) ON CONFLICT DO NOTHING",
                (pid, TENANT, subject, hashlib.sha256(tokens[subject].encode()).hexdigest()),
            )
            c.execute(
                "INSERT INTO control.projects(id,tenant_id,name) VALUES (%s,%s,%s) ON CONFLICT DO NOTHING",
                (project, TENANT, subject + "-project"),
            )
            c.execute(
                "INSERT INTO control.memberships(tenant_id,project_id,principal_id,role) VALUES (%s,%s,%s,'researcher') ON CONFLICT DO NOTHING",
                (TENANT, project, pid),
            )


def create_tokens(directory: Path):
    directory.mkdir(parents=True, exist_ok=True, mode=0o700)
    tokens = {}
    for subject in ["alice", "bob"]:
        path = directory / (subject + ".token")
        if not path.exists():
            fd = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
            with os.fdopen(fd, "w") as f:
                f.write(secrets.token_urlsafe(32))
        tokens[subject] = path.read_text().strip()
    return tokens
