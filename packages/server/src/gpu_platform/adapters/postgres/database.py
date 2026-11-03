import hashlib
import random
import sys
import time
from collections.abc import Callable
from contextlib import contextmanager
from importlib.resources import files

import psycopg
from psycopg import sql
from psycopg.rows import dict_row
from psycopg_pool import ConnectionPool

from gpu_platform.adapters.postgres.access_credentials import AccessCredentials
from gpu_platform.adapters.postgres.access_leases import AccessLeases
from gpu_platform.adapters.postgres.accounting import Accounting
from gpu_platform.adapters.postgres.agents import Agents
from gpu_platform.adapters.postgres.allocation_authority import AllocationAuthority
from gpu_platform.adapters.postgres.checkpoints import Checkpoints
from gpu_platform.adapters.postgres.cluster_sessions import ClusterSessions
from gpu_platform.adapters.postgres.credit_corrections import CreditCorrections
from gpu_platform.adapters.postgres.credit_execution import CreditExecution
from gpu_platform.adapters.postgres.credit_management import CreditManagement
from gpu_platform.adapters.postgres.credit_periods import CreditPeriods
from gpu_platform.adapters.postgres.credits import Credits
from gpu_platform.adapters.postgres.execution_objects import ExecutionObjects
from gpu_platform.adapters.postgres.identity import Identity
from gpu_platform.adapters.postgres.inventory import Inventory
from gpu_platform.adapters.postgres.inventory_links import InventoryLinks
from gpu_platform.adapters.postgres.investigations import Investigations
from gpu_platform.adapters.postgres.invocation_recovery import InvocationRecovery
from gpu_platform.adapters.postgres.observation_archive import ObservationArchive
from gpu_platform.adapters.postgres.observation_review import ObservationReview
from gpu_platform.adapters.postgres.observations import Observations
from gpu_platform.adapters.postgres.policy import Policy
from gpu_platform.adapters.postgres.reader_providers import ReaderProviders
from gpu_platform.adapters.postgres.recovery import Recovery
from gpu_platform.adapters.postgres.release_authority import ReleaseAuthority
from gpu_platform.adapters.postgres.reports import Reports
from gpu_platform.adapters.postgres.repositories import Operations, Workloads
from gpu_platform.adapters.postgres.serving import Serving
from gpu_platform.adapters.postgres.serving_backends import ServingBackends
from gpu_platform.adapters.postgres.serving_drains import ServingDrains
from gpu_platform.adapters.postgres.serving_engine_profiles import ServingEngineProfiles
from gpu_platform.adapters.postgres.serving_groups import ServingGroups
from gpu_platform.adapters.postgres.serving_incidents import ServingIncidents
from gpu_platform.adapters.postgres.serving_invocations import ServingInvocations
from gpu_platform.adapters.postgres.serving_metering import ServingMetering
from gpu_platform.adapters.postgres.serving_observations import ServingObservations
from gpu_platform.adapters.postgres.serving_placements import ServingPlacements
from gpu_platform.adapters.postgres.serving_scopes import ServingScopes
from gpu_platform.adapters.postgres.user_checkpoints import UserCheckpoints
from gpu_platform.adapters.postgres.user_serving_routes import UserServingRoutes
from gpu_platform.adapters.postgres.user_workloads import UserWorkloads
from gpu_platform.domain.models import Problem
from gpu_platform.modules.observations.ports import ObservationArchiveStore


class Database:
    def __init__(
        self,
        dsn: str,
        max_size: int = 8,
        archive_store: ObservationArchiveStore | None = None,
        identity_verifier=None,
    ):
        self.archive_store = archive_store
        self.identity_verifier = identity_verifier
        self.dsn = dsn
        self.pool = ConnectionPool(
            dsn,
            min_size=0,
            max_size=max_size,
            timeout=3,
            kwargs={"row_factory": dict_row, "connect_timeout": 3},
            open=True,
        )

    def close(self):
        self.pool.close()

    def uow(self):
        return PgUnitOfWork(self.pool, self.archive_store, self.identity_verifier)

    def run(self, callback: Callable):
        for attempt in range(3):
            try:
                return callback()
            except (psycopg.errors.DeadlockDetected, psycopg.errors.SerializationFailure):
                if attempt == 2:
                    raise Problem(
                        "TransactionRetryExhausted", 503, "트랜잭션을 다시 시도하세요.", True
                    ) from None
                time.sleep(random.uniform(0.01, 0.05) * (attempt + 1))
        raise AssertionError("unreachable")

    def ready(self):
        with self.pool.connection() as connection:
            verify_schema_connection(connection)
        return True


class PgUnitOfWork:
    def __init__(
        self, pool, archive_store: ObservationArchiveStore | None = None, identity_verifier=None
    ):
        self.pool = pool
        self.archive_store = archive_store
        self.identity_verifier = identity_verifier

    def __enter__(self):
        self.context = self.pool.connection()
        self.conn = self.context.__enter__()
        try:
            self.conn.execute("SET LOCAL lock_timeout='2s'")
            self.conn.execute("SET LOCAL statement_timeout='5s'")
        except BaseException:
            self.context.__exit__(*sys.exc_info())
            raise
        self.identity = Identity(self.conn, self.identity_verifier)
        self.access_leases = AccessLeases(self.conn)
        self.allocation_authority = AllocationAuthority(self.conn)
        self.cluster_sessions = ClusterSessions(self.conn)
        self.access_credentials = AccessCredentials(self.conn)
        self.execution_objects = ExecutionObjects(self.conn)
        self.reader_providers = ReaderProviders(self.conn)
        self.workloads = Workloads(self.conn)
        self.user_workloads = UserWorkloads(self.conn)
        self.serving = Serving(self.conn)
        self.serving_backends = ServingBackends(self.conn)
        self.serving_groups = ServingGroups(self.conn)
        self.serving_incidents = ServingIncidents(self.conn)
        self.serving_drains = ServingDrains(self.conn)
        self.serving_engine_profiles = ServingEngineProfiles(self.conn)
        self.user_serving_routes = UserServingRoutes(self.conn)
        self.serving_placements = ServingPlacements(self.conn)
        self.serving_scopes = ServingScopes(self.conn)
        self.serving_invocations = ServingInvocations(self.conn)
        self.invocation_recovery = InvocationRecovery(self.conn)
        self.serving_metering = ServingMetering(self.conn)
        self.serving_observations = ServingObservations(self.conn, self.archive_store)
        self.operations = Operations(self.conn)
        self.accounting = Accounting(self.conn)
        self.credits = Credits(self.conn)
        self.credit_execution = CreditExecution(self.conn)
        self.credit_corrections = CreditCorrections(self.conn)
        self.credit_periods = CreditPeriods(self.conn)
        self.credit_management = CreditManagement(self.conn)
        self.policy = Policy(self.conn)
        self.agents = Agents(self.conn)
        self.investigations = Investigations(self.conn)
        self.inventory = Inventory(self.conn)
        self.inventory_links = InventoryLinks(self.conn)
        self.recovery = Recovery(self.conn)
        self.release_authority = ReleaseAuthority(self.conn)
        self.reports = Reports(self.conn)
        self.checkpoints = Checkpoints(self.conn)
        self.user_checkpoints = UserCheckpoints(self.conn)
        self.observations = Observations(self.conn, self.archive_store)
        self.observation_archive = ObservationArchive(self.conn, self.archive_store)
        self.observation_review = ObservationReview(self.conn, self.archive_store)
        return self

    def commit(self):
        self.conn.commit()

    def __exit__(self, exc_type, exc, tb):
        # Default rollback: read paths and abandoned mutations never implicitly commit.
        try:
            self.conn.rollback()
        finally:
            self.context.__exit__(exc_type, exc, tb)


@contextmanager
def migration_connection(dsn):
    with psycopg.connect(dsn, autocommit=True) as c:
        c.execute("SELECT pg_advisory_lock(73488321)")
        try:
            yield c
        finally:
            c.execute("SELECT pg_advisory_unlock(73488321)")


def migrate(dsn: str):
    with migration_connection(dsn) as c:
        _migrate_connection(c)


def _migrate_connection(c):
    c.execute(
        "CREATE TABLE IF NOT EXISTS public.schema_migrations(name text PRIMARY KEY, checksum text NOT NULL)"
    )
    source = files("gpu_platform.adapters.postgres").joinpath("migrations")
    for path in sorted(source.iterdir(), key=lambda p: p.name):
        if not path.name.endswith(".sql"):
            continue
        body = path.read_text()
        digest = hashlib.sha256(body.encode()).hexdigest()
        old = c.execute(
            "SELECT checksum FROM public.schema_migrations WHERE name=%s", (path.name,)
        ).fetchone()
        if old:
            if old[0] != digest:
                raise RuntimeError("Migration checksum mismatch: " + path.name)
            continue
        with c.transaction():
            c.execute(body)
            c.execute("INSERT INTO public.schema_migrations VALUES (%s,%s)", (path.name, digest))


def expected_migrations():
    source = files("gpu_platform.adapters.postgres").joinpath("migrations")
    return {
        path.name: hashlib.sha256(path.read_text().encode()).hexdigest()
        for path in source.iterdir()
        if path.name.endswith(".sql")
    }


def verify_schema_connection(connection):
    expected = expected_migrations()
    rows = connection.execute("SELECT name,checksum FROM public.schema_migrations").fetchall()
    actual = {
        row["name"] if isinstance(row, dict) else row[0]: row["checksum"]
        if isinstance(row, dict)
        else row[1]
        for row in rows
    }
    if actual != expected:
        raise RuntimeError("Database schema is not the exact installed release")
    return len(actual)


def verify_schema(dsn: str):
    with psycopg.connect(dsn, row_factory=dict_row, connect_timeout=3) as connection:
        return verify_schema_connection(connection)


def verify_pilot_role(dsn: str, principals: dict[str, str], role: str):
    """Check the existing pilot privilege contract without repairing restored grants.

    This is installation readiness, not restore activation or execution authority.
    Always use the process's own credential, including after credential rotation.
    """
    if (
        set(principals)
        != {"migration", "api", "worker", "user-serving-worker", "serving-scope-worker"}
        or len(set(principals.values())) != len(principals)
        or role not in principals
    ):
        raise ValueError("exact distinct pilot database principals required")
    with psycopg.connect(dsn, connect_timeout=3) as connection:
        connection.execute("SET TRANSACTION ISOLATION LEVEL REPEATABLE READ READ ONLY")
        connection.execute("SET LOCAL lock_timeout='2s'")
        connection.execute("SET LOCAL statement_timeout='20s'")
        count = verify_schema_connection(connection)
        identity = connection.execute(
            "SELECT current_user,session_user,pg_get_userbyid(datdba) "
            "FROM pg_database WHERE datname=current_database()"
        ).fetchone()
        flags = connection.execute(
            "SELECT rolname,rolsuper,rolinherit,rolcreaterole,rolcreatedb,rolcanlogin,"
            "rolreplication,rolbypassrls FROM pg_roles WHERE rolname=ANY(%s)",
            (list(principals.values()),),
        ).fetchall()
        if (
            identity != (principals[role], principals[role], principals["migration"])
            or {row[0] for row in flags} != set(principals.values())
            or any(row[1:] != (False, True, False, False, True, False, False) for row in flags)
        ):
            raise ValueError("pilot database identity or role separation differs")
        if role == "migration":
            return count
        # MEMBER also detects NOINHERIT membership usable through SET ROLE.
        # Separate passwords alone do not establish an independent owner boundary.
        membership = connection.execute(
            "SELECT EXISTS (SELECT FROM pg_roles WHERE rolname=ANY(%s) "
            "AND pg_has_role(current_user,oid,'MEMBER'))",
            ([value for key, value in principals.items() if key != role],),
        ).fetchone()
        if membership is None or membership[0]:
            raise ValueError("pilot runtime can assume another deployment role")
        schema = connection.execute(
            "SELECT has_schema_privilege(current_user,'control','USAGE'),"
            "has_schema_privilege(current_user,'control','CREATE'),"
            "has_schema_privilege(current_user,'public','CREATE'),"
            "has_schema_privilege(current_user,'fake_runtime','USAGE'),"
            "has_schema_privilege(current_user,'fake_runtime','CREATE'),"
            "has_database_privilege(current_user,current_database(),'CREATE')"
        ).fetchone()
        if schema != (True, False, False, False, False, False):
            raise ValueError("pilot runtime schema privileges differ")
        tables = connection.execute(
            "SELECT pg_get_userbyid(c.relowner),"
            "has_table_privilege(current_user,c.oid,'SELECT'),"
            "has_table_privilege(current_user,c.oid,'INSERT'),"
            "has_table_privilege(current_user,c.oid,'UPDATE'),"
            "has_table_privilege(current_user,c.oid,'DELETE'),"
            "has_table_privilege(current_user,c.oid,'TRUNCATE'),"
            "has_table_privilege(current_user,c.oid,'REFERENCES'),"
            "has_table_privilege(current_user,c.oid,'TRIGGER') "
            "FROM pg_class c JOIN pg_namespace n ON n.oid=c.relnamespace "
            "WHERE n.nspname='control' AND c.relkind IN ('r','p')"
        ).fetchall()
        history = connection.execute(
            "SELECT has_table_privilege(current_user,'public.schema_migrations','SELECT'),"
            "has_table_privilege(current_user,'public.schema_migrations','INSERT'),"
            "has_table_privilege(current_user,'public.schema_migrations','UPDATE'),"
            "has_table_privilege(current_user,'public.schema_migrations','DELETE'),"
            "has_table_privilege(current_user,'public.schema_migrations','TRUNCATE'),"
            "has_table_privilege(current_user,'public.schema_migrations','REFERENCES'),"
            "has_table_privilege(current_user,'public.schema_migrations','TRIGGER')"
        ).fetchone()
        sequences = connection.execute(
            "SELECT has_sequence_privilege(current_user,c.oid,'USAGE'),"
            "has_sequence_privilege(current_user,c.oid,'SELECT'),"
            "has_sequence_privilege(current_user,c.oid,'UPDATE') "
            "FROM pg_class c JOIN pg_namespace n ON n.oid=c.relnamespace "
            "WHERE n.nspname='control' AND c.relkind='S'"
        ).fetchall()
        functions = connection.execute(
            "SELECT has_function_privilege(current_user,p.oid,'EXECUTE') "
            "FROM pg_proc p JOIN pg_namespace n ON n.oid=p.pronamespace "
            "WHERE n.nspname='control'"
        ).fetchall()
        if (
            not tables
            or any(
                row != (principals["migration"], True, True, True, True, False, False, False)
                for row in tables
            )
            or history != (True, False, False, False, False, False, False)
            or any(row != (True, True, True) for row in sequences)
            or any(row != (True,) for row in functions)
        ):
            raise ValueError("pilot runtime object privileges differ")
        return count


def _pilot_principals(principals):
    if set(principals) != {
        "migration",
        "api",
        "worker",
        "user-serving-worker",
        "serving-scope-worker",
    } or len(set(principals.values())) != len(principals):
        raise ValueError("exact distinct pilot database principals required")


def _pilot_owner(connection, principals):
    roles = connection.execute(
        "SELECT rolname,rolsuper,rolinherit,rolcreaterole,rolcreatedb,rolcanlogin,rolreplication,rolbypassrls "
        "FROM pg_roles WHERE rolname=ANY(%s)",
        (list(principals.values()),),
    ).fetchall()
    if {row[0] for row in roles} != set(principals.values()) or any(
        row[1] or not row[2] or row[3] or row[4] or not row[5] or row[6] or row[7] for row in roles
    ):
        raise ValueError("unprivileged login pilot database principals must exist")
    current = connection.execute(
        "SELECT current_database(),current_user,session_user,pg_get_userbyid(datdba) "
        "FROM pg_database WHERE datname=current_database()"
    ).fetchone()
    if current is None:
        raise RuntimeError("database identity unavailable")
    database, current_user, session_user, owner = current
    if (
        current_user != principals["migration"]
        or session_user != current_user
        or owner != current_user
    ):
        raise ValueError("migration credential must be the current database owner")
    return database


def _pilot_migration_prefix(connection):
    if connection.execute("SELECT to_regclass('public.schema_migrations')").fetchone()[0] is None:
        return
    rows = connection.execute("SELECT name,checksum FROM public.schema_migrations").fetchall()
    expected = expected_migrations()
    prefix = {name: expected[name] for name in sorted(expected)[: len(rows)]}
    if len(prefix) != len(rows) or dict(rows) != prefix:
        raise ValueError("pilot database migrations must be an exact installed prefix")


def migrate_pilot(dsn: str, principals: dict[str, str]):
    """Authorize before DDL, then reuse one migration lock through role setup.

    SQL files retain their own transactions; this is not all-or-nothing upgrade
    or runtime quiescence. A valid completed prefix can be explicitly resumed.
    """
    _pilot_principals(principals)
    with migration_connection(dsn) as connection:
        _pilot_owner(connection, principals)
        _pilot_migration_prefix(connection)
        _migrate_connection(connection)
        _provision_pilot_roles(connection, principals)


def provision_pilot_roles(dsn: str, principals: dict[str, str]):
    _pilot_principals(principals)
    with migration_connection(dsn) as connection:
        _provision_pilot_roles(connection, principals)


def _provision_pilot_roles(connection, principals):
    database = _pilot_owner(connection, principals)
    runtime = {key: value for key, value in principals.items() if key != "migration"}
    migration = sql.Identifier(principals["migration"])
    connection.execute("REVOKE ALL ON SCHEMA control FROM PUBLIC")
    connection.execute("REVOKE ALL ON ALL TABLES IN SCHEMA control FROM PUBLIC")
    connection.execute("REVOKE ALL ON ALL SEQUENCES IN SCHEMA control FROM PUBLIC")
    connection.execute("REVOKE ALL ON ALL FUNCTIONS IN SCHEMA control FROM PUBLIC")
    connection.execute("REVOKE CREATE ON SCHEMA public FROM PUBLIC")
    connection.execute("REVOKE ALL ON public.schema_migrations FROM PUBLIC")
    for principal in runtime.values():
        role = sql.Identifier(principal)
        connection.execute(
            sql.SQL("GRANT CONNECT ON DATABASE {} TO {}").format(sql.Identifier(database), role)
        )
        connection.execute(sql.SQL("GRANT USAGE ON SCHEMA control TO {}").format(role))
        connection.execute(
            sql.SQL(
                "GRANT SELECT,INSERT,UPDATE,DELETE ON ALL TABLES IN SCHEMA control TO {}"
            ).format(role)
        )
        connection.execute(
            sql.SQL("GRANT USAGE,SELECT,UPDATE ON ALL SEQUENCES IN SCHEMA control TO {}").format(
                role
            )
        )
        connection.execute(
            sql.SQL("GRANT EXECUTE ON ALL FUNCTIONS IN SCHEMA control TO {}").format(role)
        )
        connection.execute(sql.SQL("GRANT SELECT ON public.schema_migrations TO {}").format(role))
        for kind, privilege in (
            ("TABLES", "SELECT,INSERT,UPDATE,DELETE"),
            ("SEQUENCES", "USAGE,SELECT,UPDATE"),
            ("FUNCTIONS", "EXECUTE"),
        ):
            connection.execute(
                sql.SQL(
                    "ALTER DEFAULT PRIVILEGES FOR ROLE {} IN SCHEMA control GRANT {} ON {} TO {}"
                ).format(migration, sql.SQL(privilege), sql.SQL(kind), role)
            )
        connection.execute(sql.SQL("REVOKE ALL ON SCHEMA fake_runtime FROM {}").format(role))
