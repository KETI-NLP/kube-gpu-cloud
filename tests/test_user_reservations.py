from concurrent.futures import ThreadPoolExecutor
from datetime import UTC, datetime, timedelta
from uuid import uuid4

import psycopg
import pytest
from gpu_platform.adapters.postgres.bootstrap import ALICE, BOB, PROJECT, TENANT
from gpu_platform.adapters.postgres.credit_management import CreditManagement
from gpu_platform.adapters.postgres.repositories import Operations
from gpu_platform.application.scheduler import Scheduler
from gpu_platform.application.user_reservations import UserReservations
from gpu_platform.domain.models import Problem
from test_credit_execution import budget
from test_quota_accounting import prepared, query
from test_serving_plans import snapshot
from test_user_submissions import (
    PATH,
    cancel,
    configure_credit,
    create,
    installed,
    policy,
    publish,
    spec,
    sql,
)


def draft(h, key="create", training=False, amount="2000000"):
    installed(h)
    configure_credit(h, "user-torchrun" if training else "user-container", amount)
    body = spec(h, training)
    body["resources"].update(gpu_per_node=1, gpu_class="nvidia-full")
    if training:
        body["resources"]["processes_per_node"] = 1
    result = create(h, body, key)
    assert result.status_code == 201, result.text
    return result.json()


def reserve(h, row, revision=1, key="reserve", credential=None):
    return h.client.post(
        f"{PATH}/{row['id']}:reserve",
        headers={
            "Authorization": "Bearer " + (credential or h.token),
            "If-Match": f'"{revision}"',
            "Idempotency-Key": key,
        },
    )


def reserved(h, row):
    result = reserve(h, row)
    assert result.status_code == 200, result.text
    return result.json()


def subject(h, row):
    with h.db.uow() as u:
        actor = u.identity.for_admission(TENANT, ALICE)
        return u.workloads.get(actor, row["reservation"]["workload_id"])


@pytest.mark.parametrize("training", [False, True])
def test_reserve_cancel_shared_accounting_and_no_dispatch(h, training):
    row = draft(h, training=training)
    held = reserved(h, row)
    assert held["state"] == "Reserved" and held["revision"] == 2
    assert held["reservation_created"] and held["reservation_active"]
    assert not held["execution_enabled"] and not held["admission_required"]
    assert reserve(h, row).json() == held
    assert h.client.get(f"{PATH}/{row['id']}", headers=h.headers).json() == held
    w = subject(h, held)
    assert w["coordinator"] == "user-reservation" and w["execution_mode"] == "user-reservation-only"
    assert w["phase"] == "Preparing" and w["release_state"] == "Held"
    assert query(h, "SELECT agent_id FROM control.attempts")[0]["agent_id"] is None
    assert "private-argument" not in str(w) and "private-value" not in str(w)
    assert len(query(h, "SELECT * FROM control.reservation_buckets")) == 6
    assert len(query(h, "SELECT * FROM control.credit_hold_budgets")) == 4
    nodes = 2 if training else 1
    assert query(h, "SELECT gpu FROM control.reservations")[0]["gpu"] == nodes
    assert query(h, "SELECT kind FROM control.credit_rate_bindings WHERE kind LIKE 'user-%%'")[0][
        "kind"
    ] == ("user-torchrun" if training else "user-container")
    assert not h.worker.cycle()
    for table in (
        "outbox",
        "operations",
        "agent_commands",
        "usage_intervals",
        "ledger",
        "execution_objects",
    ):
        assert not query(h, f"SELECT * FROM control.{table}")
    stopped = cancel(h, held, revision=2)
    assert stopped.status_code == 200, stopped.text
    assert stopped.json()["state"] == "Cancelled" and stopped.json()["revision"] == 3
    assert stopped.json()["reservation_created"] and not stopped.json()["reservation_active"]
    assert cancel(h, held, revision=2).json() == stopped.json()
    assert reserve(h, row).json() == held  # Historical receipt, not a renewed reservation.
    assert query(h, "SELECT state FROM control.credit_holds")[0]["state"] == "Released"
    assert subject(h, held)["release_state"] == "ReleaseVerified"
    assert all(r["reserved_gpu"] == 0 for r in query(h, "SELECT * FROM control.quota_buckets"))
    assert not query(h, "SELECT * FROM control.ledger")


@pytest.mark.parametrize(
    "fault,code",
    [
        ("disabled", "CreditEnforcementDisabled"),
        ("price", "Unpriced"),
        ("account", "CreditInsufficient"),
        ("budget", "BudgetExceeded"),
        ("quota", "QuotaUnavailable"),
        ("cap", "QuotaRequestTooLarge"),
        ("time", "TimeLimitExceeded"),
        ("policy", "UserWorkloadPolicyUnavailable"),
        ("policy-window", "PolicyWindowTooShort"),
        ("revoked", "PermissionRevoked"),
    ],
)
def test_failed_reserve_revalidates_and_rolls_back_every_write(h, fault, code):
    if fault == "disabled":
        installed(h)
        row = create(h).json()
    else:
        row = draft(h, amount="1" if fault == "account" else "2000000")
    if fault == "price":
        sql(h, "DELETE FROM control.credit_rate_bindings WHERE kind='user-container'")
    elif fault == "budget":
        budget(h, "principal", ALICE, limit="1", revision=1)
    elif fault == "quota":
        sql(h, "UPDATE control.quota_buckets SET reserved_gpu=gpu_cap WHERE scope_type='physical'")
    elif fault == "cap":
        sql(h, "UPDATE control.quota_buckets SET memory_cap=1 WHERE scope_type='principal'")
    elif fault == "time":
        sql(h, "UPDATE control.quota_buckets SET max_elapsed_ms=1 WHERE scope_type='tenant'")
    elif fault in {"policy", "policy-window"}:
        value = policy(h, 2)
        if fault == "policy":
            value["enabled"] = False
        else:
            value["policy"]["expires_at"] = (datetime.now(UTC) + timedelta(seconds=15)).isoformat()
        assert publish(h, value, revision=1).status_code == 200
    elif fault == "revoked":
        sql(
            h,
            "INSERT INTO control.revocations(id,tenant_id,principal_id,project_id,cutoff_revision) VALUES (%s,%s,%s,%s,2)",
            (uuid4(), TENANT, ALICE, PROJECT),
        )
        sql(h, "UPDATE control.memberships SET revision=3 WHERE principal_id=%s", (ALICE,))
    before = snapshot(h)
    result = reserve(h, row)
    assert result.json()["error"]["code"] == code, result.text
    assert snapshot(h) == before
    assert not query(h, "SELECT * FROM control.user_workload_reservations")
    assert not query(h, "SELECT * FROM control.workloads")


@pytest.mark.parametrize(
    "scope,target",
    [("tenant", TENANT), ("principal", ALICE), ("team", PROJECT), ("project", PROJECT)],
)
def test_every_budget_scope_enforced(h, scope, target):
    row = draft(h)
    budget(h, scope, target, limit="1", revision=1)
    assert reserve(h, row).json()["error"]["code"] == "BudgetExceeded"
    assert not query(h, "SELECT * FROM control.credit_holds")


def test_concurrent_replay_and_cancel_only_one_effect(h):
    row = draft(h)
    with ThreadPoolExecutor(max_workers=6) as pool:
        results = list(pool.map(lambda _: reserve(h, row), range(12)))
    assert all(r.status_code == 200 for r in results)
    assert all(r.json() == results[0].json() for r in results)
    assert len(query(h, "SELECT * FROM control.workloads")) == 1
    with ThreadPoolExecutor(max_workers=6) as pool:
        results = list(pool.map(lambda _: cancel(h, row, revision=2), range(12)))
    assert all(r.status_code == 200 for r in results)
    assert len(query(h, "SELECT * FROM control.audit WHERE action='user-workload.reserve'")) == 1
    assert len(query(h, "SELECT * FROM control.audit WHERE action='user-workload.cancel'")) == 1


@pytest.mark.parametrize("operation", ["reserve", "cancel", "reconcile"])
def test_audit_failure_rolls_back_and_retry_safe(h, monkeypatch, operation):
    row = draft(h)
    if operation != "reserve":
        row = reserved(h, row)
    if operation == "reconcile":
        expiry = datetime.fromisoformat(row["reservation"]["expires_at"])
        monkeypatch.setattr(CreditManagement, "now", lambda _: expiry + timedelta(seconds=1))
    service = UserReservations(h.db.uow)

    def run():
        return (
            reserve(h, row)
            if operation == "reserve"
            else cancel(h, row, revision=2)
            if operation == "cancel"
            else service.reconcile()
        )

    before = snapshot(h)

    def fail(*args, **kwargs):
        raise RuntimeError("audit unavailable")

    with monkeypatch.context() as context:
        context.setattr(Operations, "audit", fail)
        with pytest.raises(RuntimeError, match="audit unavailable"):
            run()
    assert snapshot(h) == before
    result = run()
    assert result == 1 if operation == "reconcile" else result.status_code == 200


@pytest.mark.parametrize("cause", ["expiry", "principal", "membership", "regrant", "policy"])
def test_worker_reclaims_without_owner_token(h, monkeypatch, cause):
    row = reserved(h, draft(h))
    if cause == "expiry":
        expiry = datetime.fromisoformat(row["reservation"]["expires_at"])
        monkeypatch.setattr(CreditManagement, "now", lambda _: expiry + timedelta(seconds=1))
    elif cause == "principal":
        sql(h, "UPDATE control.principals SET disabled=true WHERE id=%s", (ALICE,))
    elif cause == "membership":
        sql(h, "UPDATE control.memberships SET active=false WHERE principal_id=%s", (ALICE,))
    elif cause == "regrant":
        sql(
            h,
            "INSERT INTO control.revocations(id,tenant_id,principal_id,project_id,cutoff_revision) VALUES (%s,%s,%s,%s,2)",
            (uuid4(), TENANT, ALICE, PROJECT),
        )
        sql(h, "UPDATE control.memberships SET revision=3 WHERE principal_id=%s", (ALICE,))
    else:
        value = policy(h, 2)
        value["enabled"] = False
        assert publish(h, value, revision=1).status_code == 200

    def forbidden(*args, **kwargs):
        raise AssertionError("runtime must not see user reservations")

    monkeypatch.setattr(h.runtime, "apply", forbidden)
    monkeypatch.setattr(h.runtime, "observe", forbidden)
    assert h.worker.cycle()
    assert not h.worker.cycle()
    assert query(h, "SELECT state FROM control.credit_holds")[0]["state"] == "Released"
    assert (
        query(h, "SELECT state FROM control.user_workload_submissions")[0]["state"] == "Cancelled"
    )


@pytest.mark.parametrize("fault", ["quota", "credit", "runtime", "allocation", "agent"])
def test_uncertainty_retains_both_holds_and_never_invents_usage(h, tmp_path, fault):
    row = reserved(h, draft(h))
    w = subject(h, row)
    if fault == "quota":
        sql(h, "UPDATE control.reservations SET state='Unknown'")
    elif fault == "credit":
        sql(h, "UPDATE control.credit_holds SET state='Unknown'")
    elif fault == "runtime":
        sql(
            h,
            "INSERT INTO fake_runtime.executions(attempt_id,epoch,generation,desired) VALUES (%s,1,1,'Run')",
            (w["attempt_id"],),
        )
    elif fault == "agent":
        from test_agent_transport import register

        register(h, tmp_path)
        sql(
            h,
            "UPDATE control.attempts SET agent_id=(SELECT id FROM control.agents WHERE project_id=%s)",
            (PROJECT,),
        )
        assert query(h, "SELECT agent_id FROM control.attempts")[0]["agent_id"] is not None
    else:
        sql(
            h,
            "INSERT INTO control.usage_intervals(id,tenant_id,project_id,attempt_id,gpu,cpu,memory,started_at,observed_until) VALUES (%s,%s,%s,%s,1,2000,8589934592,clock_timestamp(),clock_timestamp())",
            (uuid4(), TENANT, PROJECT, w["attempt_id"]),
        )
    result = cancel(h, row, revision=2)
    assert result.status_code == 200, result.text
    assert result.json()["state"] == "ReservationUnknown"
    assert result.json()["reservation_active"] and result.json()["cancelled_at"] is None
    assert query(h, "SELECT state FROM control.credit_holds")[0]["state"] == "Unknown"
    assert query(h, "SELECT state FROM control.reservations")[0]["state"] == "Unknown"
    buckets = query(
        h,
        "SELECT b.reserved_gpu FROM control.quota_buckets b JOIN control.reservation_buckets r ON r.bucket_id=b.id",
    )
    assert len(buckets) == 6 and all(b["reserved_gpu"] == 1 for b in buckets)
    assert not query(h, "SELECT * FROM control.ledger")
    assert cancel(h, row, revision=3, key="again").status_code == 409
    assert not h.worker.cycle()


def test_owner_manager_authority_and_pinned_owner_budget(h):
    row = draft(h)
    assert reserve(h, row, credential=h.bob).status_code == 404
    sql(
        h,
        "INSERT INTO control.memberships(tenant_id,project_id,principal_id,role) VALUES (%s,%s,%s,'researcher')",
        (TENANT, PROJECT, BOB),
    )
    assert reserve(h, row, credential=h.bob).status_code == 403
    sql(
        h,
        "UPDATE control.memberships SET role='manager' WHERE principal_id=%s AND project_id=%s",
        (BOB, PROJECT),
    )
    assert reserve(h, row, credential=h.bob).status_code == 200
    assert query(h, "SELECT principal_id FROM control.credit_snapshots")[0]["principal_id"] == ALICE
    sql(h, "UPDATE control.principals SET disabled=true WHERE id=%s", (ALICE,))
    assert reserve(h, row, credential=h.bob).status_code == 403
    assert cancel(h, row, revision=2, credential=h.bob).status_code == 200


def test_batch_paths_and_raw_outbox_cannot_execute_user_subject(h):
    row = reserved(h, draft(h))
    w = subject(h, row)
    scheduler = Scheduler(h.db.uow, h.runtime)
    for action in (
        lambda: scheduler.admit(w),
        lambda: scheduler.observe(w),
        lambda: scheduler.stop(w, "Cancelled"),
    ):
        with pytest.raises(Problem, match="CoordinatorMismatch"):
            action()
    assert h.client.get(f"/api/v1/workloads/{w['id']}", headers=h.headers).status_code == 409
    with h.db.uow() as u:
        actor = u.identity.for_admission(TENANT, ALICE)
        assert u.workloads.candidates() == [] and u.workloads.candidates(active=True) == []
        with pytest.raises(Problem, match="CoordinatorMismatch"):
            u.operations.create(actor, PROJECT, w["id"], w["attempt_id"], "Authorize", 1)
    with (
        pytest.raises(psycopg.errors.RaiseException, match="batch dispatch"),
        psycopg.connect(h.dsn) as c,
    ):
        op = uuid4()
        c.execute(
            "INSERT INTO control.operations(id,tenant_id,project_id,workload_id,action,generation) VALUES (%s,%s,%s,%s,'Authorize',1)",
            (op, TENANT, PROJECT, w["id"]),
        )
        c.execute(
            "INSERT INTO control.outbox(id,command_id,tenant_id,project_id,workload_id,attempt_id,operation_id,action,generation,payload) VALUES (%s,%s,%s,%s,%s,%s,%s,'Authorize',1,'{}')",
            (uuid4(), uuid4(), TENANT, PROJECT, w["id"], w["attempt_id"], op),
        )
    assert h.client.post(f"{PATH}/{row['id']}:activate", headers=h.headers).status_code in {
        404,
        405,
    }


def test_database_guards_preserve_binding_and_state(h):
    row = reserved(h, draft(h))
    for statement in (
        "UPDATE control.user_workload_reservations SET expires_at=expires_at+interval '1 hour'",
        "DELETE FROM control.user_workload_reservations",
        "UPDATE control.user_workload_submissions SET state='Cancelled',cancelled_at=clock_timestamp()",
        "UPDATE control.user_workload_submissions SET state='AwaitingAdmission',revision=revision+1",
        "UPDATE control.workloads SET coordinator='batch',execution_mode='fake'",
        "UPDATE control.workloads SET spec=jsonb_set(spec,'{submission_id}','\"forged\"')",
    ):
        with pytest.raises(psycopg.errors.RaiseException), psycopg.connect(h.dsn) as c:
            c.execute(statement)
    assert cancel(h, row, revision=2).status_code == 200


def test_shared_credit_race_with_legacy_training(h, submit):
    row = draft(h, amount="1000000")
    sql(h, "UPDATE control.quota_buckets SET gpu_cap=20,cpu_cap=100000,memory_cap=1000000000000")
    w = prepared(h, submit)
    with ThreadPoolExecutor(max_workers=2) as pool:
        a = pool.submit(reserve, h, row)
        b = pool.submit(Scheduler(h.db.uow, h.runtime).admit, w)
        response, legacy = a.result(), b.result()
    assert sorted([response.status_code == 200, legacy]) == [False, True]
    if response.status_code != 200:
        assert response.json()["error"]["code"] == "CreditInsufficient"
    assert len(query(h, "SELECT * FROM control.credit_holds")) == 1


def test_cancel_expiry_race_returns_once(h, monkeypatch):
    row = reserved(h, draft(h))
    expiry = datetime.fromisoformat(row["reservation"]["expires_at"])
    monkeypatch.setattr(CreditManagement, "now", lambda _: expiry + timedelta(seconds=1))
    with ThreadPoolExecutor(max_workers=2) as pool:
        a = pool.submit(cancel, h, row, revision=2)
        b = pool.submit(UserReservations(h.db.uow).reconcile)
        assert a.result().status_code in {200, 412}
        assert b.result() in {0, 1}
    assert all(r["reserved_gpu"] == 0 for r in query(h, "SELECT * FROM control.quota_buckets"))
    assert query(h, "SELECT state FROM control.credit_holds")[0]["state"] == "Released"


def test_rotating_reconcile_reaches_later_reservations(h, monkeypatch):
    first = reserved(h, draft(h))
    second = reserved(h, create(h, key="second").json())
    service = UserReservations(h.db.uow)
    assert service.reconcile(limit=1) == 0
    assert service.after > 0
    expiry = datetime.fromisoformat(second["reservation"]["expires_at"])
    monkeypatch.setattr(CreditManagement, "now", lambda _: expiry + timedelta(seconds=1))
    assert service.reconcile(limit=1) == 1
    assert h.client.get(f"{PATH}/{first['id']}", headers=h.headers).json()["state"] == "Reserved"
    assert service.reconcile(limit=1) == 0  # Wrap, bounded scan.
    assert service.reconcile(limit=1) == 1


def test_current_policy_pinned_separately_from_submission_policy(h):
    row = draft(h)
    assert publish(h, revision=1).status_code == 200
    held = reserved(h, row)
    assert held["policy_revision"] == 1
    assert held["reservation"]["policy_revision"] == 2
    assert reserve(h, row, revision=2, key="new").status_code == 409
    assert reserve(h, row, key="stale").status_code == 412


def test_v071_stored_intents_survive_v072_upgrade(postgres):
    import hashlib
    from importlib.resources import files
    from types import SimpleNamespace

    from conftest import assert_all_migrations_applied
    from gpu_platform.adapters.postgres.bootstrap import seed
    from gpu_platform.adapters.postgres.database import Database, migrate
    from gpu_platform.application.user_workloads import UserWorkloadService
    from gpu_platform_contracts.planning import canonical, plan_workload, revision_document
    from gpu_platform_contracts.workloads import PolicySnapshot, WorkloadSpec
    from psycopg import sql as pgsql
    from psycopg.types.json import Jsonb

    name = "user_upgrade_" + uuid4().hex[:16]
    with psycopg.connect(postgres, autocommit=True) as c:
        c.execute(pgsql.SQL("CREATE DATABASE {}").format(pgsql.Identifier(name)))
    dsn = postgres.replace("dbname=postgres", "dbname=" + name)
    db = None
    try:
        with psycopg.connect(dsn) as c:
            c.execute(
                "CREATE TABLE public.schema_migrations(name text PRIMARY KEY,checksum text NOT NULL)"
            )
            for path in sorted(
                files("gpu_platform.adapters.postgres").joinpath("migrations").iterdir(),
                key=lambda p: p.name,
            ):
                if path.name.endswith(".sql") and path.name < "043":
                    body = path.read_text()
                    c.execute(body)
                    c.execute(
                        "INSERT INTO public.schema_migrations VALUES (%s,%s)",
                        (path.name, hashlib.sha256(body.encode()).hexdigest()),
                    )
        seed(
            dsn,
            {"alice": "upgrade-alice", "bob": "upgrade-bob", "operator": "upgrade-operator"},
            "local",
        )
        fixture = SimpleNamespace(project=str(PROJECT))
        policy_body = PolicySnapshot.model_validate(policy(fixture)["policy"]).model_dump(
            mode="json"
        )
        spec_body = revision_document(WorkloadSpec.model_validate(spec(fixture)))
        plan = plan_workload(spec_body, policy_body)
        identity = uuid4()
        with psycopg.connect(dsn) as c:
            c.execute(
                "INSERT INTO control.user_workload_policies(tenant_id,project_id,pool_id,revision,enabled,policy,policy_sha256,actor_id) VALUES (%s,%s,%s,1,true,%s,%s,%s)",
                (
                    TENANT,
                    PROJECT,
                    policy_body["pool_id"],
                    Jsonb(policy_body),
                    hashlib.sha256(canonical(policy_body)).hexdigest(),
                    ALICE,
                ),
            )
            c.execute(
                "INSERT INTO control.user_workload_revisions(id,tenant_id,project_id,owner_id,pool_id,policy_revision,revision_sha256,spec,plan,principal_revision,membership_revision) VALUES (%s,%s,%s,%s,%s,1,%s,%s,%s,1,1)",
                (
                    identity,
                    TENANT,
                    PROJECT,
                    ALICE,
                    policy_body["pool_id"],
                    plan["revision_sha256"],
                    Jsonb(spec_body),
                    Jsonb(plan),
                ),
            )
            c.execute(
                "INSERT INTO control.user_workload_submissions(id,tenant_id,project_id) VALUES (%s,%s,%s)",
                (identity, TENANT, PROJECT),
            )
            before = c.execute(
                "SELECT to_jsonb(s) FROM control.user_workload_submissions s"
            ).fetchall()
            history = c.execute(
                "SELECT to_jsonb(r) FROM control.user_workload_revisions r"
            ).fetchall()
        migrate(dsn)
        migrate(dsn)
        with psycopg.connect(dsn) as c:
            assert_all_migrations_applied(c)
            assert (
                c.execute("SELECT to_jsonb(s) FROM control.user_workload_submissions s").fetchall()
                == before
            )
            assert (
                c.execute("SELECT to_jsonb(r) FROM control.user_workload_revisions r").fetchall()
                == history
            )
            assert (
                c.execute("SELECT count(*) FROM control.user_workload_reservations").fetchone()[0]
                == 0
            )
        db = Database(dsn)
        service = UserWorkloadService(db.uow)
        row = service.get("upgrade-alice", identity)
        assert row["state"] == "AwaitingAdmission" and row["reservation"] is None
        assert (
            service.cancel("upgrade-alice", identity, 1, "after upgrade", "cancel")["state"]
            == "Cancelled"
        )
    finally:
        if db is not None:
            db.close()
        with psycopg.connect(postgres, autocommit=True) as c:
            c.execute(pgsql.SQL("DROP DATABASE {} WITH (FORCE)").format(pgsql.Identifier(name)))


def test_v071_idempotency_receipts_remain_readable_by_public_api(h):
    installed(h)
    row = create(h).json()
    sql(
        h,
        "UPDATE control.idempotency SET response=response-'reservation'-'reservation_active' WHERE action='user-workload.submit'",
    )
    replay = create(h)
    assert replay.status_code == 201, replay.text
    assert replay.json() == row
    stopped = cancel(h, row)
    assert stopped.status_code == 200, stopped.text
    sql(
        h,
        "UPDATE control.idempotency SET response=response-'reservation'-'reservation_active' WHERE action LIKE 'user-workload.cancel:%%'",
    )
    replay = cancel(h, row)
    assert replay.status_code == 200, replay.text
    assert replay.json() == stopped.json()
    assert cancel(h, row, revision=2, key="again").json()["error"]["code"] == "AlreadyCancelled"
    assert (
        h.client.post(f"{PATH}/{row['id']}:preflight", headers=h.headers).json()["error"]["code"]
        == "AlreadyCancelled"
    )
