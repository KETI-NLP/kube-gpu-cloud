"""Explicit local-only fixture provisioning, never an operating API for permissions."""

import hashlib
import os
import secrets
from pathlib import Path
from uuid import NAMESPACE_URL, UUID, uuid5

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
                "INSERT INTO control.teams(id,tenant_id) VALUES (%s,%s) ON CONFLICT DO NOTHING",
                (project, TENANT),
            )
            c.execute(
                "INSERT INTO control.projects(id,tenant_id,name,billing_team_id) VALUES (%s,%s,%s,%s) ON CONFLICT DO NOTHING",
                (project, TENANT, subject + "-project", project),
            )
            c.execute(
                "INSERT INTO control.memberships(tenant_id,project_id,principal_id,role) VALUES (%s,%s,%s,'researcher') ON CONFLICT DO NOTHING",
                (TENANT, project, pid),
            )

        pools = [
            UUID("33333333-3333-4333-8333-333333333333"),
            UUID("33333333-3333-4333-8333-333333333334"),
        ]
        physical = UUID("33333333-3333-4333-8333-333333333335")
        for i, pool in enumerate(pools):
            c.execute(
                "INSERT INTO control.pools(id,physical_id,name) VALUES (%s,%s,%s) ON CONFLICT DO NOTHING",
                (pool, physical, "fake-pool-" + str(i)),
            )
        scopes = [
            ("tenant", TENANT),
            ("principal", ALICE),
            ("principal", BOB),
            ("team", PROJECT),
            ("team", OTHER_PROJECT),
            ("project", PROJECT),
            ("project", OTHER_PROJECT),
            *[("pool", p) for p in pools],
            ("physical", physical),
        ]
        if "operator" in tokens:
            scopes.append(("principal", UUID("11111111-1111-4111-8111-111111111115")))
        for kind, scope_id in scopes:
            bucket = uuid5(NAMESPACE_URL, f"gpu-platform:{TENANT}:{kind}:{scope_id}")
            c.execute(
                "INSERT INTO control.quota_buckets(id,tenant_id,scope_type,scope_id,gpu_cap,cpu_cap,memory_cap,max_elapsed_ms) VALUES (%s,%s,%s,%s,2,32000,68719476736,3600000) ON CONFLICT DO NOTHING",
                (bucket, None if kind == "physical" else TENANT, kind, scope_id),
            )
        cpu_pool = UUID("33333333-3333-4333-8333-333333333336")
        cpu_physical = UUID("33333333-3333-4333-8333-333333333337")
        c.execute(
            "INSERT INTO control.pools(id,physical_id,name) VALUES (%s,%s,'experimental-cpu') ON CONFLICT DO NOTHING",
            (cpu_pool, cpu_physical),
        )
        for kind, scope_id in [("pool", cpu_pool), ("physical", cpu_physical)]:
            c.execute(
                "INSERT INTO control.quota_buckets(id,tenant_id,scope_type,scope_id,gpu_cap,cpu_cap,memory_cap,max_elapsed_ms) VALUES (%s,%s,%s,%s,0,500,536870912,60000) ON CONFLICT DO NOTHING",
                (
                    uuid5(NAMESPACE_URL, f"gpu-platform:{TENANT}:{kind}:{scope_id}"),
                    None if kind == "physical" else TENANT,
                    kind,
                    scope_id,
                ),
            )
        gpu_pool = UUID("33333333-3333-4333-8333-333333333338")
        gpu_physical = UUID("33333333-3333-4333-8333-333333333339")
        c.execute(
            "INSERT INTO control.pools(id,physical_id,name) VALUES (%s,%s,'experimental-gpu') ON CONFLICT DO NOTHING",
            (gpu_pool, gpu_physical),
        )
        for kind, scope_id in [("pool", gpu_pool), ("physical", gpu_physical)]:
            c.execute(
                "INSERT INTO control.quota_buckets(id,tenant_id,scope_type,scope_id,gpu_cap,cpu_cap,memory_cap,max_elapsed_ms) VALUES (%s,%s,%s,%s,%s,%s,%s,60000) ON CONFLICT DO NOTHING",
                (
                    uuid5(NAMESPACE_URL, f"gpu-platform:{TENANT}:{kind}:{scope_id}"),
                    None if kind == "physical" else TENANT,
                    kind,
                    scope_id,
                    1 if kind == "pool" else 2,
                    1000 if kind == "pool" else 4000,
                    2147483648 if kind == "pool" else 8589934592,
                ),
            )
        ddp_pool = UUID("33333333-3333-4333-8333-333333333340")
        c.execute(
            "INSERT INTO control.pools(id,physical_id,name) VALUES (%s,%s,'experimental-ddp') ON CONFLICT DO NOTHING",
            (ddp_pool, gpu_physical),
        )
        c.execute(
            "INSERT INTO control.quota_buckets(id,tenant_id,scope_type,scope_id,gpu_cap,cpu_cap,memory_cap,max_elapsed_ms) VALUES (%s,%s,'pool',%s,2,4000,8589934592,60000) ON CONFLICT DO NOTHING",
            (uuid5(NAMESPACE_URL, f"gpu-platform:{TENANT}:pool:{ddp_pool}"), TENANT, ddp_pool),
        )
        volcano_pool = UUID("33333333-3333-4333-8333-333333333342")
        c.execute(
            "INSERT INTO control.pools(id,physical_id,name) VALUES (%s,%s,'experimental-ddp-volcano') ON CONFLICT DO NOTHING",
            (volcano_pool, gpu_physical),
        )
        c.execute(
            "INSERT INTO control.quota_buckets(id,tenant_id,scope_type,scope_id,gpu_cap,cpu_cap,memory_cap,max_elapsed_ms) VALUES (%s,%s,'pool',%s,2,4000,8589934592,60000) ON CONFLICT DO NOTHING",
            (
                uuid5(NAMESPACE_URL, f"gpu-platform:{TENANT}:pool:{volcano_pool}"),
                TENANT,
                volcano_pool,
            ),
        )
        if "operator" in tokens:
            operator = UUID("11111111-1111-4111-8111-111111111115")
            c.execute(
                "INSERT INTO control.principals(id,tenant_id,subject,token_hash,policy_admin) VALUES (%s,%s,%s,%s,true) ON CONFLICT DO NOTHING",
                (
                    operator,
                    TENANT,
                    "local-operator",
                    hashlib.sha256(tokens["operator"].encode()).hexdigest(),
                ),
            )
            for project in [PROJECT, OTHER_PROJECT]:
                c.execute(
                    "INSERT INTO control.memberships(tenant_id,project_id,principal_id,role) VALUES (%s,%s,%s,'manager') ON CONFLICT DO NOTHING",
                    (TENANT, project, operator),
                )


def create_tokens(directory: Path):
    directory.mkdir(parents=True, exist_ok=True, mode=0o700)
    tokens = {}
    for subject in ["alice", "bob", "operator"]:
        path = directory / (subject + ".token")
        if not path.exists():
            fd = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
            with os.fdopen(fd, "w") as f:
                f.write(secrets.token_urlsafe(32))
        tokens[subject] = path.read_text().strip()
    return tokens
