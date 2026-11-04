"""Offline, database-owner provisioning; never an unauthenticated HTTP bootstrap."""

import argparse
import json
from pathlib import Path
from uuid import UUID, uuid4

import psycopg
from psycopg.rows import dict_row
from psycopg.types.json import Jsonb

from gpu_platform.adapters.oidc import https_url


def bind(dsn: str, issuer: str, subject: str, principal: UUID, operator: UUID, reason: str):
    https_url(issuer)
    if len(issuer) > 2048 or not 1 <= len(subject) <= 512 or not 1 <= len(reason.strip()) <= 512:
        raise ValueError("Explicit issuer, subject and change reason required")
    with psycopg.connect(dsn, row_factory=dict_row) as conn:
        owner = conn.execute(
            "SELECT current_user AS effective,session_user AS session,"
            "pg_get_userbyid(datdba) AS owner FROM pg_database WHERE datname=current_database()"
        ).fetchone()
        if (
            owner is None
            or owner["effective"] != owner["owner"]
            or owner["session"] != owner["owner"]
        ):
            raise ValueError("External identity binding requires the database owner")
        actor = conn.execute(
            "SELECT tenant_id FROM control.principals WHERE id=%s", (operator,)
        ).fetchone()
        if not actor:
            raise ValueError("Existing administrator required")
        conn.execute("SELECT id FROM control.tenants WHERE id=%s FOR UPDATE", (actor["tenant_id"],))
        actor = conn.execute(
            "SELECT * FROM control.principals WHERE id=%s FOR SHARE", (operator,)
        ).fetchone()
        if actor is None or actor["disabled"] or not actor["policy_admin"]:
            raise ValueError("Active administrator required")
        target = conn.execute(
            "SELECT id FROM control.principals WHERE id=%s AND tenant_id=%s AND NOT disabled FOR SHARE",
            (principal, actor["tenant_id"]),
        ).fetchone()
        if not target:
            raise ValueError("Active same-tenant principal required")
        inserted = conn.execute(
            "INSERT INTO control.external_identities(issuer,subject,tenant_id,principal_id) "
            "VALUES (%s,%s,%s,%s) ON CONFLICT DO NOTHING RETURNING principal_id",
            (issuer, subject, actor["tenant_id"], principal),
        ).fetchone()
        existing = conn.execute(
            "SELECT principal_id FROM control.external_identities WHERE issuer=%s AND subject=%s",
            (issuer, subject),
        ).fetchone()
        if existing is None or existing["principal_id"] != principal:
            raise ValueError("External identity already bound; reassignment forbidden")
        if inserted:
            conn.execute(
                "INSERT INTO control.audit(id,tenant_id,actor_id,action,target_id,detail) "
                "VALUES (%s,%s,%s,'identity.external.bind.offline',%s,%s)",
                (
                    uuid4(),
                    actor["tenant_id"],
                    operator,
                    principal,
                    Jsonb(
                        {
                            "issuer": issuer,
                            "subject": subject,
                            "reason": reason,
                            "authority": "database-owner-offline",
                        }
                    ),
                ),
            )
    return {"principal_id": str(principal), "created": bool(inserted)}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("command", choices=["bind"])
    parser.add_argument("--config", type=Path, required=True)
    parser.add_argument("--subject", required=True)
    parser.add_argument("--principal", type=UUID, required=True)
    parser.add_argument("--operator", type=UUID, required=True)
    parser.add_argument("--reason", required=True)
    args = parser.parse_args()
    config = json.loads(args.config.read_text())
    if config.get("auth_mode") != "oidc-access-token":
        parser.error("Explicit oidc-access-token configuration required")
    print(
        json.dumps(
            bind(
                config["database_url"],
                config["oidc"]["issuer"],
                args.subject,
                args.principal,
                args.operator,
                args.reason,
            )
        )
    )


if __name__ == "__main__":
    main()
