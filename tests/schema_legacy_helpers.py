"""Construct pre-068 TEST fixtures only, never an operational downgrade tool."""

from pathlib import Path

import psycopg


def without_incident_schema(dsn):
    params = psycopg.conninfo.conninfo_to_dict(dsn)
    assert params.get("host", "").startswith("/tmp/gputest-")
    assert params.get("dbname", "").startswith("test_")
    root = (
        Path(__file__).resolve().parents[1]
        / "packages/server/src/gpu_platform/adapters/postgres/migrations"
    )
    old_slot = (root / "041_invocation_recovery.sql").read_text()
    slot_function = old_slot.split("CREATE FUNCTION control.guard_invocation_slot()", 1)[1].split(
        "CREATE TRIGGER invocation_slot_guard", 1
    )[0]
    old_credit = (root / "010_credit_corrections.sql").read_text()
    source_constraint = old_credit.split(
        "ALTER TABLE control.credit_postings ADD CONSTRAINT credit_posting_source", 1
    )[1].split("CREATE FUNCTION control.validate_correction_posting", 1)[0]
    with psycopg.connect(dsn) as c:
        assert (
            c.execute(
                "SELECT 1 FROM control.serving_group_events WHERE kind='LostEvidenceIncidentResolved' LIMIT 1"
            ).fetchone()
            is None
        )
        assert (
            c.execute(
                "SELECT 1 FROM control.credit_postings WHERE incident_position IS NOT NULL LIMIT 1"
            ).fetchone()
            is None
        )
        c.execute("DROP FUNCTION control.guard_incident_disposition_posting() CASCADE")
        c.execute("DROP FUNCTION control.check_incident_disposition() CASCADE")
        c.execute("DROP INDEX control.serving_incident_one_resolution")
        c.execute("ALTER TABLE control.credit_postings DROP COLUMN incident_position CASCADE")
        c.execute(
            "ALTER TABLE control.credit_postings ADD CONSTRAINT credit_posting_source"
            + source_constraint
        )
        c.execute("CREATE OR REPLACE FUNCTION control.guard_invocation_slot()" + slot_function)
        c.execute("DELETE FROM public.schema_migrations WHERE name='068_incident_disposition.sql'")
