"""Read-only, OID-independent database object privilege snapshots for restore audit.

No passwords, role settings, SQL bodies, table data, DDL or activation. A trusted
current snapshot is not proof that an older dump captured privileges at that time.
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

if __package__ in (None, ""):
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import psycopg  # noqa: E402
from gpu_platform.adapters.postgres.database import verify_schema_connection  # noqa: E402
from gpu_platform.entrypoints.database_backup_capture import _parameters, _trust  # noqa: E402
from gpu_platform.entrypoints.deployment import _write_new  # noqa: E402
from gpu_platform.entrypoints.deployment_config import SCHEMA_VERSION  # noqa: E402
from gpu_platform.entrypoints.restore_quarantine import _canonical, _json, _sha  # noqa: E402
from psycopg.rows import tuple_row  # noqa: E402

from scripts.exact_artifact_files import read_private  # noqa: E402
from scripts.isolated_restore_drill import _output  # noqa: E402
from scripts.verify_local_database_role_restore import (  # noqa: E402
    _explicit_pg_routing,
    _principals,
)

CONTRACT = "gpu-platform-database-object-privileges/v1"
MAXIMUM = 8 * 1024 * 1024
SCHEMAS = ("control", "public", "fake_runtime")


def _acl(expression):
    # Catalog-only expressions below, never caller SQL. NULL means the hard-wired
    # default, not current pg_default_acl. Explode before sorting to avoid OIDs,
    # ACL array ordering and identifier quoting differences across restores.
    return (
        "CASE WHEN cardinality(" + expression + ")=0 THEN '[]'::jsonb ELSE "
        """COALESCE((SELECT jsonb_agg(jsonb_build_array(
        pg_get_userbyid(a.grantor),
        CASE WHEN a.grantee=0 THEN NULL ELSE pg_get_userbyid(a.grantee) END,
        a.privilege_type,a.is_grantable)
        ORDER BY pg_get_userbyid(a.grantor),
        CASE WHEN a.grantee=0 THEN 'PUBLIC' ELSE pg_get_userbyid(a.grantee) END,
        a.privilege_type,a.is_grantable)
        FROM aclexplode(""" + expression + ") a),'[]'::jsonb) END"
    )


def snapshot(connection, principals):
    """Caller owns a stable READ ONLY transaction; ambient row factories ignored."""
    principals = _principals(principals)
    with connection.cursor(row_factory=tuple_row) as cursor:
        if cursor.execute("SHOW transaction_read_only").fetchone() != ("on",):
            raise ValueError("privilege snapshot requires read-only transaction")
        if cursor.execute("SHOW transaction_isolation").fetchone() != ("repeatable read",):
            raise ValueError("privilege snapshot requires repeatable read transaction")
        cursor.execute("SET LOCAL search_path=pg_catalog")
        if cursor.execute(
            "SELECT EXISTS(SELECT FROM pg_namespace WHERE left(nspname,3)<>'pg_' "
            "AND nspname<>'information_schema' AND NOT nspname=ANY(%s))",
            (list(SCHEMAS),),
        ).fetchone() != (False,):
            raise ValueError("unsupported privilege schema scope")
        if verify_schema_connection(connection) != SCHEMA_VERSION:
            raise ValueError("current privilege schema required")
        identity = cursor.execute(
            "SELECT current_user,session_user,pg_get_userbyid(datdba) "
            "FROM pg_database WHERE datname=current_database()"
        ).fetchone()
        if identity[:2] != (principals["migration"],) * 2 or identity[2] != principals["migration"]:
            raise ValueError("privilege capture requires current database owner credential")
        roles = cursor.execute(
            "SELECT rolname,rolsuper,rolinherit,rolcreaterole,rolcreatedb,rolcanlogin,"
            "rolreplication,rolbypassrls FROM pg_roles WHERE rolname=ANY(%s) ORDER BY rolname",
            (list(principals.values()),),
        ).fetchall()
        if {r[0] for r in roles} != set(principals.values()) or any(
            r[1:] != (False, True, False, False, True, False, False) for r in roles
        ):
            raise ValueError("privilege role separation differs")
        rows = {}
        queries = {
            "database": (
                "SELECT '$database',pg_get_userbyid(d.datdba),"
                + _acl("COALESCE(d.datacl,acldefault('d',d.datdba))")
                + " FROM pg_database d WHERE datname=current_database()",
                (),
            ),
            "schemas": (
                "SELECT n.nspname,pg_get_userbyid(n.nspowner),"
                + _acl("COALESCE(n.nspacl,acldefault('n',n.nspowner))")
                + " FROM pg_namespace n WHERE n.nspname=ANY(%s) ORDER BY n.nspname",
                (list(SCHEMAS),),
            ),
            "relations": (
                "SELECT n.nspname,c.relname,c.relkind,pg_get_userbyid(c.relowner),"
                + _acl(
                    "COALESCE(c.relacl,acldefault(CASE WHEN c.relkind='S' THEN 'S'::\"char\" ELSE 'r'::\"char\" END,c.relowner))"
                )
                + " FROM pg_class c JOIN pg_namespace n ON n.oid=c.relnamespace "
                "WHERE n.nspname=ANY(%s) AND c.relkind IN ('r','p','v','m','S','f') "
                "ORDER BY n.nspname,c.relname,c.relkind",
                (list(SCHEMAS),),
            ),
            "columns": (
                "SELECT n.nspname,c.relname,a.attname,"
                + _acl("COALESCE(a.attacl,'{}'::aclitem[])")
                + " FROM pg_attribute a JOIN pg_class c ON c.oid=a.attrelid "
                "JOIN pg_namespace n ON n.oid=c.relnamespace WHERE n.nspname=ANY(%s) "
                "AND c.relkind IN ('r','p','v','m','f') AND a.attnum>0 AND NOT a.attisdropped "
                "ORDER BY n.nspname,c.relname,a.attname",
                (list(SCHEMAS),),
            ),
            "routines": (
                "SELECT n.nspname,p.proname,p.prokind,pg_get_function_identity_arguments(p.oid),"
                "pg_get_userbyid(p.proowner),"
                + _acl("COALESCE(p.proacl,acldefault('f',p.proowner))")
                + " FROM pg_proc p JOIN pg_namespace n ON n.oid=p.pronamespace "
                "WHERE n.nspname=ANY(%s) ORDER BY n.nspname,p.proname,p.prokind,"
                "pg_get_function_identity_arguments(p.oid)",
                (list(SCHEMAS),),
            ),
            "types": (
                "SELECT n.nspname,t.typname,t.typtype,pg_get_userbyid(t.typowner),"
                + _acl("COALESCE(t.typacl,acldefault('T',t.typowner))")
                + " FROM pg_type t JOIN pg_namespace n ON n.oid=t.typnamespace "
                "LEFT JOIN pg_class c ON c.oid=t.typrelid WHERE n.nspname=ANY(%s) "
                "AND (t.typtype IN ('d','e','r','m') OR t.typtype='c' AND c.relkind='c') "
                "ORDER BY n.nspname,t.typname,t.typtype",
                (list(SCHEMAS),),
            ),
            "default_acls": (
                "SELECT pg_get_userbyid(d.defaclrole),COALESCE(n.nspname,'$global'),"
                "d.defaclobjtype,"
                + _acl("d.defaclacl")
                + " FROM pg_default_acl d LEFT JOIN pg_namespace n ON n.oid=d.defaclnamespace "
                "WHERE n.nspname=ANY(%s) OR d.defaclnamespace=0 ORDER BY "
                "pg_get_userbyid(d.defaclrole),COALESCE(n.nspname,'$global'),d.defaclobjtype",
                (list(SCHEMAS),),
            ),
        }
        for name, (query, params) in queries.items():
            rows[name] = [list(row) for row in cursor.execute(query, params).fetchall()]
    return dict(
        contract=CONTRACT,
        schema_version=SCHEMA_VERSION,
        principals=principals,
        scopes=list(SCHEMAS),
        objects=rows,
        activation_allowed=False,
        global_roles_passwords_settings_memberships_restored=False,
    )


def load(path, expected_sha256, principals):
    raw = read_private(path, maximum=MAXIMUM)
    value = _json(raw)
    if (
        not isinstance(expected_sha256, str)
        or not re.fullmatch(r"[a-f0-9]{64}", expected_sha256)
        or _sha(raw) != expected_sha256
        or raw != _canonical(value)
        or set(value)
        != {
            "contract",
            "schema_version",
            "principals",
            "scopes",
            "objects",
            "activation_allowed",
            "global_roles_passwords_settings_memberships_restored",
        }
        or value["contract"] != CONTRACT
        or type(value["schema_version"]) is not int
        or value["schema_version"] != SCHEMA_VERSION
        or value["principals"] != _principals(principals)
        or value["scopes"] != list(SCHEMAS)
        or value["activation_allowed"] is not False
        or value["global_roles_passwords_settings_memberships_restored"] is not False
        or not isinstance(value["objects"], dict)
        or set(value["objects"])
        != {"database", "schemas", "relations", "columns", "routines", "types", "default_acls"}
    ):
        raise ValueError("privilege snapshot binding differs")
    return value


def capture(credential, profile, principals, output):
    """Stable catalog snapshot only; no dump, secret copy or database write."""
    _explicit_pg_routing()
    principals = _principals(principals)
    output = _output(output)
    params = _parameters(credential, profile)
    trust = _trust(params, profile)
    with psycopg.connect(
        **params,
        connect_timeout=3,
        passfile="/dev/null",
        sslcert="",
        sslkey="",
        options="-c default_transaction_read_only=on -c timezone=UTC",
    ) as connection:
        connection.execute("SET TRANSACTION ISOLATION LEVEL REPEATABLE READ READ ONLY")
        connection.execute("SET LOCAL lock_timeout='2s'")
        connection.execute("SET LOCAL statement_timeout='20s'")
        value = snapshot(connection, principals)
        if _parameters(credential, profile) != params or _trust(params, profile) != trust:
            raise ValueError("privilege capture credential changed")
    raw = _canonical(value)
    if len(raw) > MAXIMUM:
        raise ValueError("privilege snapshot budget exceeded")
    _write_new(output, raw, 0o600)
    return dict(
        contract=CONTRACT, snapshot_sha256=_sha(raw), read_only=True, activation_allowed=False
    )


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--credential", required=True, type=Path)
    parser.add_argument("--principals", required=True, type=Path)
    parser.add_argument("--profile", required=True, choices=("local", "pilot"))
    parser.add_argument("--output", required=True, type=Path)
    args = parser.parse_args()
    try:
        result = capture(
            args.credential,
            args.profile,
            _json(read_private(args.principals, maximum=MAXIMUM)),
            args.output,
        )
    except Exception as error:
        parser.error(type(error).__name__ + ": privilege capture failed")
    print(json.dumps(result, sort_keys=True))


if __name__ == "__main__":
    main()
