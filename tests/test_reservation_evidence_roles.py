"""Synthetic local proof only: never allocation/fence or physical release authority."""

from uuid import uuid4

import psycopg
import pytest
from gpu_platform.adapters.postgres import reservation_evidence
from gpu_platform.adapters.postgres.serving_groups import ServingGroups
from psycopg import sql
from psycopg.rows import dict_row
from test_quota_accounting import query
from test_serving_groups import group_row, prepared_group
from test_user_reservations import draft, reserved, subject


@pytest.mark.parametrize("path", ["user-reservation", "serving-group"])
def test_restricted_role_unissued_proof_blocks_fake_history_and_unknown_holds(h, path):
    if path == "user-reservation":
        row = subject(h, reserved(h, draft(h)))
    else:
        deployment, _, _ = prepared_group(h)
        row = group_row(h, deployment)
    attempt = row["attempt_id"]
    role = "evidence_" + uuid4().hex[:16]
    with psycopg.connect(h.dsn) as c:
        c.execute(sql.SQL("CREATE ROLE {} NOLOGIN").format(sql.Identifier(role)))
        c.execute(sql.SQL("GRANT USAGE ON SCHEMA control TO {}").format(sql.Identifier(role)))
        c.execute(
            sql.SQL("GRANT SELECT ON ALL TABLES IN SCHEMA control TO {}").format(
                sql.Identifier(role)
            )
        )
        c.execute(
            sql.SQL(
                "GRANT EXECUTE ON FUNCTION control.reservation_has_fake_execution(uuid) TO {}"
            ).format(sql.Identifier(role))
        )

    def proof():
        with psycopg.connect(h.dsn, row_factory=dict_row) as c:
            c.execute(sql.SQL("SET LOCAL ROLE {}").format(sql.Identifier(role)))
            # A caller-controlled lookup path must not change the definer lookup.
            c.execute("SET LOCAL search_path TO pg_temp")
            assert (
                c.execute(
                    "SELECT has_schema_privilege(current_user,'fake_runtime','USAGE') AS ok"
                ).fetchone()["ok"]
                is False
            )
            if path == "user-reservation":
                return reservation_evidence.unissued(c, row, "user-reservation")
            return ServingGroups(c).unissued(row)

    assert proof() is True
    query(
        h,
        "INSERT INTO fake_runtime.executions(attempt_id,epoch,generation,desired) VALUES (%s,1,1,'Run')",
        (attempt,),
    )
    assert proof() is False
    # This is fixture mutation, not an operational means to release a hold.
    query(h, "DELETE FROM fake_runtime.executions WHERE attempt_id=%s", (attempt,))
    query(h, "UPDATE control.credit_holds SET state='Unknown' WHERE attempt_id=%s", (attempt,))
    assert proof() is False
    assert (
        query(h, "SELECT state FROM control.reservations WHERE attempt_id=%s", (attempt,))[0][
            "state"
        ]
        == "Held"
    )
    assert not query(h, "SELECT * FROM control.ledger WHERE attempt_id=%s", (attempt,))
