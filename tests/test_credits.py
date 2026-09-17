from concurrent.futures import ThreadPoolExecutor
from datetime import UTC, datetime, timedelta
from fractions import Fraction
from uuid import UUID, uuid4

import psycopg
import pytest
from conftest import query
from gpu_platform.adapters.postgres.bootstrap import ALICE, PROJECT, TENANT
from gpu_platform.adapters.postgres.database import Database, migrate
from gpu_platform.domain.credits import Rate
from gpu_platform.domain.models import Problem

CLASSES = {"gpu": "test-gpu", "cpu": "test-cpu", "memory": "test-ram"}
RATES = tuple(Rate("test", CLASSES[m], m, 1, 3, 1 if m == "gpu" else 0) for m in CLASSES)
START = datetime(2026, 9, 1, tzinfo=UTC)


def setup_credit(h, submit):
    wid = UUID(submit().json()["workload_id"])
    aid = query(h, "SELECT id FROM control.attempts WHERE workload_id=%s", (wid,))[0]["id"]
    version = uuid4()
    with h.db.uow() as u:
        u.credits.publish(TENANT, version, datetime(2020, 1, 1, tzinfo=UTC), RATES)
        snapshot = u.credits.pin(TENANT, wid, version, "test", CLASSES)
        u.commit()
    return wid, aid, version, snapshot


def source(h, aid, start=START, gpu_ms=1):
    iid, lid = uuid4(), uuid4()
    finish = start + timedelta(milliseconds=1)
    with psycopg.connect(h.dsn) as c:
        c.execute(
            "INSERT INTO control.usage_intervals(id,tenant_id,project_id,attempt_id,gpu,cpu,memory,started_at,ended_at,observed_until) VALUES (%s,%s,%s,%s,1,1,1,%s,%s,%s)",
            (iid, TENANT, PROJECT, aid, start, finish, finish),
        )
        c.execute(
            "INSERT INTO control.ledger(id,tenant_id,project_id,attempt_id,event_key,gpu_ms,interval_id,segment_start,segment_end,cpu_millicore_ms,memory_byte_ms,billing_team_id) VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,1,1,%s)",
            (lid, TENANT, PROJECT, aid, str(lid), gpu_ms, iid, start, finish, PROJECT),
        )
    return lid


def test_durable_rounding_concurrent_replay_and_restart(h, submit):
    wid, aid, version, snapshot = setup_credit(h, submit)
    ids = [source(h, aid) for _ in range(12)]

    def price(lid):
        with h.db.uow() as u:
            posting = u.credits.price(TENANT, lid)
            u.commit()
            return posting["id"]

    with ThreadPoolExecutor(max_workers=8) as pool:
        posted = list(pool.map(price, ids * 4))
    assert len(set(posted)) == 12
    group = query(h, "SELECT * FROM control.credit_rounding_groups")[0]
    assert Fraction(int(group["exact_numerator"]), int(group["exact_denominator"])) == 4
    assert group["posted_microcredits"] == 4
    assert (
        query(h, "SELECT sum(amount_microcredits) AS n FROM control.credit_postings")[0]["n"] == 4
    )
    db = Database(h.dsn)
    try:
        with db.uow() as u:
            assert u.credits.price(TENANT, ids[0])["id"] == posted[0]
            assert u.credits.pin(TENANT, wid, version, "test", CLASSES) == snapshot
            u.commit()
    finally:
        db.close()
    migrate(h.dsn)
    assert query(h, "SELECT count(*) AS n FROM control.priced_usage")[0]["n"] == 12


def test_period_split_membership_snapshot_and_unknown_preserved(h, submit):
    wid, aid, version, snapshot = setup_credit(h, submit)
    with psycopg.connect(h.dsn) as c:
        new_team = uuid4()
        c.execute("INSERT INTO control.teams(id,tenant_id) VALUES (%s,%s)", (new_team, TENANT))
        c.execute("UPDATE control.projects SET billing_team_id=%s WHERE id=%s", (new_team, PROJECT))
        c.execute(
            "UPDATE control.attempts SET health='Unknown',release_state='ReleaseUnknown' WHERE id=%s",
            (aid,),
        )
        c.execute(
            "INSERT INTO control.reservations(id,tenant_id,project_id,workload_id,attempt_id,state,gpu,cpu,memory) VALUES (%s,%s,%s,%s,%s,'Unknown',1,1,1)",
            (uuid4(), TENANT, PROJECT, wid, aid),
        )
    ids = [
        source(h, aid, datetime(2026, 12, 31, 23, 59, 59, tzinfo=UTC)),
        source(h, aid, datetime(2027, 1, 1, tzinfo=UTC)),
    ]
    with h.db.uow() as u:
        for lid in ids:
            assert u.credits.price(TENANT, lid)["amount_microcredits"] == 1
        u.commit()
    assert query(h, "SELECT billing_team_id,principal_id FROM control.credit_snapshots")[0] == {
        "billing_team_id": PROJECT,
        "principal_id": ALICE,
    }
    assert len(query(h, "SELECT * FROM control.credit_periods")) == 2
    assert query(h, "SELECT state FROM control.reservations")[0]["state"] == "Unknown"
    assert query(h, "SELECT health,release_state FROM control.attempts")[0] == {
        "health": "Unknown",
        "release_state": "ReleaseUnknown",
    }


def test_no_legacy_repricing_and_no_client_price_override(h, submit):
    wid, aid, version, _ = setup_credit(h, submit)
    with h.db.uow() as u:
        with pytest.raises(Problem, match="CreditSnapshotConflict"):
            u.credits.pin(TENANT, wid, version, "discount", CLASSES)
    other = UUID(submit(key="legacy").json()["workload_id"])
    other_aid = query(h, "SELECT id FROM control.attempts WHERE workload_id=%s", (other,))[0]["id"]
    lid = source(h, other_aid)
    with h.db.uow() as u:
        with pytest.raises(Problem, match="Unpriced"):
            u.credits.pin(TENANT, other, version, "test", CLASSES)
        with pytest.raises(Problem, match="Unpriced"):
            u.credits.price(TENANT, lid)
        with pytest.raises(Problem, match="NotFound"):
            u.credits.price(uuid4(), lid)
    assert not query(h, "SELECT * FROM control.credit_postings")


def test_published_rates_and_history_are_immutable(h, submit):
    _, aid, version, _ = setup_credit(h, submit)
    with h.db.uow() as u:
        first = u.credits.publish(
            TENANT, version, datetime(2020, 1, 1, tzinfo=UTC), tuple(reversed(RATES))
        )
        assert first["state"] == "Published"
        with pytest.raises(Problem, match="RateVersionConflict"):
            u.credits.publish(TENANT, version, datetime(2021, 1, 1, tzinfo=UTC), RATES)
    lid = source(h, aid)
    with h.db.uow() as u:
        u.credits.price(TENANT, lid)
        u.commit()
    statements = [
        "UPDATE control.rate_versions SET effective_at=clock_timestamp()",
        "DELETE FROM control.rate_versions",
        "UPDATE control.rate_rows SET price_microcredits=0",
        "DELETE FROM control.rate_rows",
        "INSERT INTO control.rate_rows SELECT tenant_id,version_id,'new',resource_class,meter,basis_quantity,basis_ms,price_microcredits FROM control.rate_rows LIMIT 1",
    ]
    for table in (
        "billing_accounts",
        "credit_periods",
        "credit_snapshots",
        "priced_usage",
        "credit_postings",
    ):
        statements.extend(
            [f"DELETE FROM control.{table}", f"UPDATE control.{table} SET tenant_id=tenant_id"]
        )
    for statement in statements:
        with pytest.raises(psycopg.errors.RaiseException), psycopg.connect(h.dsn) as c:
            c.execute(statement)


def test_atomic_posting_failure_rolls_back_all_projections(h, submit):
    _, aid, _, _ = setup_credit(h, submit)
    lid = source(h, aid)
    with psycopg.connect(h.dsn) as c:
        c.execute(
            "CREATE TRIGGER inject_posting_failure BEFORE INSERT ON control.credit_postings FOR EACH ROW EXECUTE FUNCTION control.forbid_history_mutation()"
        )
    with pytest.raises(psycopg.errors.RaiseException), h.db.uow() as u:
        u.credits.price(TENANT, lid)
        u.commit()
    for table in ("credit_periods", "credit_rounding_groups", "priced_usage", "credit_postings"):
        assert not query(h, f"SELECT * FROM control.{table}")
    with psycopg.connect(h.dsn) as c:
        c.execute("DROP TRIGGER inject_posting_failure ON control.credit_postings")
    with h.db.uow() as u:
        assert u.credits.price(TENANT, lid)["amount_microcredits"] == 1
        u.commit()


def test_database_numeric_period_and_tenant_constraints(h, submit):
    _, aid, _, snapshot = setup_credit(h, submit)
    lid = source(h, aid)
    with h.db.uow() as u:
        u.credits.price(TENANT, lid)
        u.commit()
    for bad in ("-1", "0.5", "NaN", "Infinity", "-Infinity"):
        with pytest.raises(psycopg.errors.CheckViolation), psycopg.connect(h.dsn) as c:
            c.execute("SELECT %s::control.credit_integer", (bad,))
    with pytest.raises(psycopg.errors.CheckViolation), psycopg.connect(h.dsn) as c:
        c.execute(
            "INSERT INTO control.credit_periods VALUES (%s,%s,%s,%s,%s)",
            (
                uuid4(),
                TENANT,
                snapshot["account_id"],
                START + timedelta(days=1),
                datetime(2026, 10, 1, tzinfo=UTC),
            ),
        )
    with pytest.raises(psycopg.errors.ForeignKeyViolation), psycopg.connect(h.dsn) as c:
        c.execute(
            "INSERT INTO control.billing_accounts(id,tenant_id,project_id) VALUES (%s,%s,%s)",
            (uuid4(), uuid4(), PROJECT),
        )
    with pytest.raises(psycopg.errors.ForeignKeyViolation), psycopg.connect(h.dsn) as c:
        c.execute(
            "INSERT INTO control.priced_usage(id,tenant_id,project_id,group_id,ledger_id,exact_numerator,exact_denominator) SELECT %s,%s,project_id,group_id,%s,0,1 FROM control.priced_usage LIMIT 1",
            (uuid4(), uuid4(), uuid4()),
        )


def test_future_missing_price_and_allocation_without_end_fail_closed(h, submit):
    wid = UUID(submit().json()["workload_id"])
    aid = query(h, "SELECT id FROM control.attempts WHERE workload_id=%s", (wid,))[0]["id"]
    version = uuid4()
    with h.db.uow() as u:
        u.credits.publish(TENANT, version, datetime(9998, 1, 1, tzinfo=UTC), RATES)
        with pytest.raises(Problem, match="Unpriced"):
            u.credits.pin(TENANT, wid, version, "test", CLASSES)
        u.commit()
    current = uuid4()
    with h.db.uow() as u:
        u.credits.publish(TENANT, current, datetime(2020, 1, 1, tzinfo=UTC), RATES)
        with pytest.raises(Problem, match="Unpriced"):
            u.credits.pin(TENANT, wid, current, "test", {**CLASSES, "gpu": "unknown"})
        u.credits.pin(TENANT, wid, current, "test", CLASSES)
        u.commit()
    lid = source(h, aid)
    with psycopg.connect(h.dsn) as c:
        c.execute("UPDATE control.usage_intervals SET ended_at=NULL")
    with h.db.uow() as u, pytest.raises(Problem, match="Unpriced"):
        u.credits.price(TENANT, lid)
    assert not query(h, "SELECT * FROM control.credit_postings")


def test_multiple_attempts_share_rounding_and_projection_rebuild(h, submit):
    wid, aid, _, _ = setup_credit(h, submit)
    first = source(h, aid)
    with psycopg.connect(h.dsn) as c:
        c.execute("UPDATE control.attempts SET phase='Finished' WHERE id=%s", (aid,))
        second_aid = uuid4()
        c.execute(
            "INSERT INTO control.attempts(id,tenant_id,project_id,workload_id,ordinal) VALUES (%s,%s,%s,%s,2)",
            (second_aid, TENANT, PROJECT, wid),
        )
    second = source(h, second_aid)
    with h.db.uow() as u:
        assert u.credits.price(TENANT, first)["amount_microcredits"] == 1
        assert u.credits.price(TENANT, second)["amount_microcredits"] == 0
        u.commit()
    rows = query(h, "SELECT * FROM control.priced_usage")
    exact = sum(
        (Fraction(int(r["exact_numerator"]), int(r["exact_denominator"])) for r in rows), Fraction()
    )
    assert exact == Fraction(2, 3)
    group = query(h, "SELECT * FROM control.credit_rounding_groups")[0]
    assert (
        int(group["exact_numerator"]),
        int(group["exact_denominator"]),
        group["posted_microcredits"],
    ) == (2, 3, 1)
    # Deliberate projection damage is detected before another entry can be appended.
    with psycopg.connect(h.dsn) as c:
        c.execute("UPDATE control.credit_rounding_groups SET posted_microcredits=0")
    third = source(h, second_aid)
    with h.db.uow() as u, pytest.raises(ValueError, match="projection"):
        u.credits.price(TENANT, third)
    assert len(query(h, "SELECT * FROM control.credit_postings")) == 2


def test_concurrent_publish_has_one_immutable_version(h):
    version = uuid4()

    def publish(_):
        with h.db.uow() as u:
            row = u.credits.publish(TENANT, version, datetime(2020, 1, 1, tzinfo=UTC), RATES)
            u.commit()
            return row["content_hash"]

    with ThreadPoolExecutor(max_workers=8) as pool:
        hashes = list(pool.map(publish, range(20)))
    assert len(set(hashes)) == 1
    assert len(query(h, "SELECT * FROM control.rate_versions")) == 1
    assert len(query(h, "SELECT * FROM control.rate_rows")) == 3
