"""Durable multi-replica state store for v1.1-v1.5 platform extensions.

Supports three storage backends without altering core SQL migrations 001..068:
1. PostgreSQL (`platform_ext.kv_records`): shared across HPA replicas, survives Pod restarts,
   and preserves `verify_schema() == 68` and least-privilege `verify_pilot_role()`.
2. SQLite WAL (`sqlite:///...`): zero-migration local/PVC durability across restarts.
3. In-memory fallback: zero-dependency default for unit tests when no durable store is provisioned.
"""

from __future__ import annotations

import builtins
import json
import os
import sqlite3
import threading
from datetime import UTC, datetime
from pathlib import Path
from typing import Any, Protocol

import psycopg
from psycopg import sql

EXTENSION_SCHEMA = "platform_ext"
EXTENSION_TABLE = "kv_records"

_POSTGRES_DDL = f"""
CREATE SCHEMA IF NOT EXISTS {EXTENSION_SCHEMA};
CREATE TABLE IF NOT EXISTS {EXTENSION_SCHEMA}.{EXTENSION_TABLE} (
    namespace text NOT NULL,
    record_key text NOT NULL,
    tenant_id text NOT NULL DEFAULT '',
    payload jsonb NOT NULL,
    updated_at timestamptz NOT NULL DEFAULT now(),
    PRIMARY KEY (namespace, record_key)
);
CREATE INDEX IF NOT EXISTS idx_platform_ext_kv_ns_tenant
    ON {EXTENSION_SCHEMA}.{EXTENSION_TABLE} (namespace, tenant_id);
CREATE INDEX IF NOT EXISTS idx_platform_ext_kv_ns_updated
    ON {EXTENSION_SCHEMA}.{EXTENSION_TABLE} (namespace, updated_at);
"""


def init_platform_extensions(dsn: str, *, runtime_roles: list[str] | None = None) -> dict[str, Any]:
    """Idempotently initialize `platform_ext.kv_records` and grant least-privilege DML."""
    granted: list[str] = []
    with psycopg.connect(dsn, connect_timeout=5) as conn:
        with conn.transaction():
            conn.execute(_POSTGRES_DDL)
            conn.execute(
                sql.SQL("REVOKE ALL ON SCHEMA {} FROM PUBLIC").format(
                    sql.Identifier(EXTENSION_SCHEMA)
                )
            )
            conn.execute(
                sql.SQL("REVOKE ALL ON ALL TABLES IN SCHEMA {} FROM PUBLIC").format(
                    sql.Identifier(EXTENSION_SCHEMA)
                )
            )
            for role in runtime_roles or []:
                clean = role.strip()
                if not clean:
                    continue
                ident = sql.Identifier(clean)
                conn.execute(
                    sql.SQL("GRANT USAGE ON SCHEMA {} TO {}").format(
                        sql.Identifier(EXTENSION_SCHEMA), ident
                    )
                )
                conn.execute(
                    sql.SQL(
                        "GRANT SELECT, INSERT, UPDATE, DELETE ON ALL TABLES IN SCHEMA {} TO {}"
                    ).format(sql.Identifier(EXTENSION_SCHEMA), ident)
                )
                granted.append(clean)
    return {
        "schema": EXTENSION_SCHEMA,
        "table": f"{EXTENSION_SCHEMA}.{EXTENSION_TABLE}",
        "granted_roles": granted,
        "initialized": True,
    }


class PlatformStateStore(Protocol):
    backend_name: str

    def put(
        self, namespace: str, key: str, payload: dict[str, Any], *, tenant_id: str = ""
    ) -> None: ...

    def get(self, namespace: str, key: str) -> dict[str, Any] | None: ...

    def delete(self, namespace: str, key: str) -> bool: ...

    def list(self, namespace: str, *, tenant_id: str | None = None) -> list[dict[str, Any]]: ...

    def increment(
        self, namespace: str, key: str, deltas: dict[str, int], *, tenant_id: str = ""
    ) -> dict[str, Any]: ...


class MemoryStateStore:
    """Thread-safe ephemeral state store."""

    backend_name = "memory"

    def __init__(self) -> None:
        self._lock = threading.Lock()
        self._data: dict[tuple[str, str], tuple[str, dict[str, Any], str]] = {}

    def put(
        self, namespace: str, key: str, payload: dict[str, Any], *, tenant_id: str = ""
    ) -> None:
        encoded = json.loads(json.dumps(payload))
        now_iso = datetime.now(UTC).isoformat()
        with self._lock:
            self._data[(namespace, key)] = (tenant_id, encoded, now_iso)

    def get(self, namespace: str, key: str) -> dict[str, Any] | None:
        with self._lock:
            item = self._data.get((namespace, key))
            return json.loads(json.dumps(item[1])) if item is not None else None

    def delete(self, namespace: str, key: str) -> bool:
        with self._lock:
            return self._data.pop((namespace, key), None) is not None

    def list(self, namespace: str, *, tenant_id: str | None = None) -> list[dict[str, Any]]:
        with self._lock:
            out = [
                json.loads(json.dumps(val))
                for (ns, _k), (tid, val, _ts) in self._data.items()
                if ns == namespace and (tenant_id is None or tid == tenant_id)
            ]
        return out

    def increment(
        self, namespace: str, key: str, deltas: dict[str, int], *, tenant_id: str = ""
    ) -> dict[str, Any]:
        now_iso = datetime.now(UTC).isoformat()
        with self._lock:
            cur_tid, cur, _ts = self._data.get((namespace, key), (tenant_id, {}, now_iso))
            updated = dict(cur)
            for field, delta in deltas.items():
                updated[field] = int(updated.get(field, 0)) + int(delta)
            self._data[(namespace, key)] = (tenant_id or cur_tid, updated, now_iso)
            return dict(updated)

    def set_updated_at_for_test(self, namespace: str, key: str, updated_at_iso: str) -> None:
        with self._lock:
            item = self._data.get((namespace, key))
            if item is not None:
                self._data[(namespace, key)] = (item[0], item[1], updated_at_iso)

    def namespace_stats(self) -> builtins.list[dict[str, Any]]:
        buckets: dict[str, dict[str, Any]] = {}
        with self._lock:
            for (ns, _k), (_tid, _val, ts) in self._data.items():
                b = buckets.setdefault(
                    ns,
                    {
                        "namespace": ns,
                        "records": 0,
                        "oldest_updated_at": ts,
                        "newest_updated_at": ts,
                    },
                )
                b["records"] += 1
                if ts < b["oldest_updated_at"]:
                    b["oldest_updated_at"] = ts
                if ts > b["newest_updated_at"]:
                    b["newest_updated_at"] = ts
        return sorted(buckets.values(), key=lambda x: (-int(x["records"]), str(x["namespace"])))

    def prune_older_than(self, namespace: str, cutoff_iso: str, *, dry_run: bool = False) -> int:
        with self._lock:
            to_remove = [
                (ns, k)
                for (ns, k), (_tid, _val, ts) in self._data.items()
                if ns == namespace and ts < cutoff_iso
            ]
            if not dry_run:
                for key_pair in to_remove:
                    self._data.pop(key_pair, None)
            return len(to_remove)


class SqliteStateStore:
    """Durable WAL-mode SQLite store for single-node PVC persistence."""

    backend_name = "sqlite"

    def __init__(self, path: str | Path) -> None:
        self._path = Path(path)
        self._path.parent.mkdir(parents=True, exist_ok=True)
        self._lock = threading.Lock()
        self._conn = sqlite3.connect(str(self._path), check_same_thread=False)
        with self._lock:
            self._conn.execute("PRAGMA journal_mode=WAL")
            self._conn.execute("PRAGMA synchronous=NORMAL")
            self._conn.execute(
                """
                CREATE TABLE IF NOT EXISTS kv_records (
                    namespace TEXT NOT NULL,
                    record_key TEXT NOT NULL,
                    tenant_id TEXT NOT NULL DEFAULT '',
                    payload TEXT NOT NULL,
                    updated_at TEXT NOT NULL,
                    PRIMARY KEY (namespace, record_key)
                )
                """
            )
            self._conn.execute(
                "CREATE INDEX IF NOT EXISTS idx_kv_ns_tenant ON kv_records (namespace, tenant_id)"
            )
            self._conn.execute(
                "CREATE INDEX IF NOT EXISTS idx_kv_ns_updated ON kv_records (namespace, updated_at)"
            )
            self._conn.commit()

    def close(self) -> None:
        with self._lock:
            self._conn.close()

    def put(
        self, namespace: str, key: str, payload: dict[str, Any], *, tenant_id: str = ""
    ) -> None:
        raw = json.dumps(payload, separators=(",", ":"))
        now = datetime.now(UTC).isoformat()
        with self._lock:
            self._conn.execute(
                """
                INSERT INTO kv_records (namespace, record_key, tenant_id, payload, updated_at)
                VALUES (?, ?, ?, ?, ?)
                ON CONFLICT(namespace, record_key) DO UPDATE SET
                    tenant_id = excluded.tenant_id,
                    payload = excluded.payload,
                    updated_at = excluded.updated_at
                """,
                (namespace, key, tenant_id, raw, now),
            )
            self._conn.commit()

    def get(self, namespace: str, key: str) -> dict[str, Any] | None:
        with self._lock:
            row = self._conn.execute(
                "SELECT payload FROM kv_records WHERE namespace = ? AND record_key = ?",
                (namespace, key),
            ).fetchone()
        return json.loads(row[0]) if row is not None else None

    def delete(self, namespace: str, key: str) -> bool:
        with self._lock:
            cur = self._conn.execute(
                "DELETE FROM kv_records WHERE namespace = ? AND record_key = ?",
                (namespace, key),
            )
            self._conn.commit()
            return cur.rowcount > 0

    def list(self, namespace: str, *, tenant_id: str | None = None) -> list[dict[str, Any]]:
        with self._lock:
            if tenant_id is None:
                rows = self._conn.execute(
                    "SELECT payload FROM kv_records WHERE namespace = ?", (namespace,)
                ).fetchall()
            else:
                rows = self._conn.execute(
                    "SELECT payload FROM kv_records WHERE namespace = ? AND tenant_id = ?",
                    (namespace, tenant_id),
                ).fetchall()
        return [json.loads(r[0]) for r in rows]

    def increment(
        self, namespace: str, key: str, deltas: dict[str, int], *, tenant_id: str = ""
    ) -> dict[str, Any]:
        now = datetime.now(UTC).isoformat()
        with self._lock:
            row = self._conn.execute(
                "SELECT payload FROM kv_records WHERE namespace = ? AND record_key = ?",
                (namespace, key),
            ).fetchone()
            cur = json.loads(row[0]) if row is not None else {}
            for field, delta in deltas.items():
                cur[field] = int(cur.get(field, 0)) + int(delta)
            raw = json.dumps(cur, separators=(",", ":"))
            self._conn.execute(
                """
                INSERT INTO kv_records (namespace, record_key, tenant_id, payload, updated_at)
                VALUES (?, ?, ?, ?, ?)
                ON CONFLICT(namespace, record_key) DO UPDATE SET
                    tenant_id = excluded.tenant_id,
                    payload = excluded.payload,
                    updated_at = excluded.updated_at
                """,
                (namespace, key, tenant_id, raw, now),
            )
            self._conn.commit()
            return dict(cur)

    def namespace_stats(self) -> builtins.list[dict[str, Any]]:
        with self._lock:
            rows = self._conn.execute(
                """
                SELECT namespace, COUNT(*), MIN(updated_at), MAX(updated_at)
                FROM kv_records
                GROUP BY namespace
                ORDER BY COUNT(*) DESC, namespace ASC
                """
            ).fetchall()
        return [
            {
                "namespace": str(r[0]),
                "records": int(r[1]),
                "oldest_updated_at": str(r[2]) if r[2] is not None else None,
                "newest_updated_at": str(r[3]) if r[3] is not None else None,
            }
            for r in rows
        ]

    def prune_older_than(self, namespace: str, cutoff_iso: str, *, dry_run: bool = False) -> int:
        with self._lock:
            if dry_run:
                row = self._conn.execute(
                    "SELECT COUNT(*) FROM kv_records WHERE namespace = ? AND updated_at < ?",
                    (namespace, cutoff_iso),
                ).fetchone()
                return int(row[0]) if row is not None else 0
            cur = self._conn.execute(
                "DELETE FROM kv_records WHERE namespace = ? AND updated_at < ?",
                (namespace, cutoff_iso),
            )
            self._conn.commit()
            return max(0, int(cur.rowcount))


class PostgresStateStore:
    """Multi-replica durable PostgreSQL store backed by `platform_ext.kv_records`."""

    backend_name = "postgres"

    def __init__(self, uow_factory) -> None:
        self._uow_factory = uow_factory

    def put(
        self, namespace: str, key: str, payload: dict[str, Any], *, tenant_id: str = ""
    ) -> None:
        raw = json.dumps(payload, separators=(",", ":"))
        with self._uow_factory() as u:
            u.conn.execute(
                f"""
                INSERT INTO {EXTENSION_SCHEMA}.{EXTENSION_TABLE}
                    (namespace, record_key, tenant_id, payload, updated_at)
                VALUES (%s, %s, %s, %s::jsonb, now())
                ON CONFLICT (namespace, record_key) DO UPDATE SET
                    tenant_id = EXCLUDED.tenant_id,
                    payload = EXCLUDED.payload,
                    updated_at = now()
                """,
                (namespace, key, tenant_id, raw),
            )
            u.conn.commit()

    def get(self, namespace: str, key: str) -> dict[str, Any] | None:
        with self._uow_factory() as u:
            row = u.conn.execute(
                f"SELECT payload FROM {EXTENSION_SCHEMA}.{EXTENSION_TABLE} WHERE namespace = %s AND record_key = %s",
                (namespace, key),
            ).fetchone()
        if row is None:
            return None
        val = row["payload"] if isinstance(row, dict) else row[0]
        return dict(val) if isinstance(val, dict) else json.loads(val)

    def delete(self, namespace: str, key: str) -> bool:
        with self._uow_factory() as u:
            cur = u.conn.execute(
                f"DELETE FROM {EXTENSION_SCHEMA}.{EXTENSION_TABLE} WHERE namespace = %s AND record_key = %s",
                (namespace, key),
            )
            u.conn.commit()
            return cur.rowcount > 0

    def list(self, namespace: str, *, tenant_id: str | None = None) -> list[dict[str, Any]]:
        with self._uow_factory() as u:
            if tenant_id is None:
                rows = u.conn.execute(
                    f"SELECT payload FROM {EXTENSION_SCHEMA}.{EXTENSION_TABLE} WHERE namespace = %s",
                    (namespace,),
                ).fetchall()
            else:
                rows = u.conn.execute(
                    f"SELECT payload FROM {EXTENSION_SCHEMA}.{EXTENSION_TABLE} WHERE namespace = %s AND tenant_id = %s",
                    (namespace, tenant_id),
                ).fetchall()
        out: list[dict[str, Any]] = []
        for row in rows:
            val = row["payload"] if isinstance(row, dict) else row[0]
            out.append(dict(val) if isinstance(val, dict) else json.loads(val))
        return out

    def increment(
        self, namespace: str, key: str, deltas: dict[str, int], *, tenant_id: str = ""
    ) -> dict[str, Any]:
        with self._uow_factory() as u:
            row = u.conn.execute(
                f"""
                SELECT payload FROM {EXTENSION_SCHEMA}.{EXTENSION_TABLE}
                WHERE namespace = %s AND record_key = %s
                FOR UPDATE
                """,
                (namespace, key),
            ).fetchone()
            cur: dict[str, Any] = {}
            if row is not None:
                val = row["payload"] if isinstance(row, dict) else row[0]
                cur = dict(val) if isinstance(val, dict) else json.loads(val)
            for field, delta in deltas.items():
                cur[field] = int(cur.get(field, 0)) + int(delta)
            raw = json.dumps(cur, separators=(",", ":"))
            u.conn.execute(
                f"""
                INSERT INTO {EXTENSION_SCHEMA}.{EXTENSION_TABLE}
                    (namespace, record_key, tenant_id, payload, updated_at)
                VALUES (%s, %s, %s, %s::jsonb, now())
                ON CONFLICT (namespace, record_key) DO UPDATE SET
                    tenant_id = EXCLUDED.tenant_id,
                    payload = EXCLUDED.payload,
                    updated_at = now()
                """,
                (namespace, key, tenant_id, raw),
            )
            u.conn.commit()
            return cur

    def namespace_stats(self) -> builtins.list[dict[str, Any]]:
        with self._uow_factory() as u:
            rows = u.conn.execute(
                f"""
                SELECT namespace, COUNT(*) AS cnt, MIN(updated_at) AS oldest_ts, MAX(updated_at) AS newest_ts
                FROM {EXTENSION_SCHEMA}.{EXTENSION_TABLE}
                GROUP BY namespace
                ORDER BY cnt DESC, namespace ASC
                """
            ).fetchall()
        out: list[dict[str, Any]] = []
        for r in rows:
            if isinstance(r, dict):
                ns, cnt, oldest, newest = r["namespace"], r["cnt"], r["oldest_ts"], r["newest_ts"]
            else:
                ns, cnt, oldest, newest = r[0], r[1], r[2], r[3]
            out.append(
                {
                    "namespace": str(ns),
                    "records": int(cnt),
                    "oldest_updated_at": oldest.isoformat()
                    if hasattr(oldest, "isoformat")
                    else (str(oldest) if oldest else None),
                    "newest_updated_at": newest.isoformat()
                    if hasattr(newest, "isoformat")
                    else (str(newest) if newest else None),
                }
            )
        return out

    def prune_older_than(self, namespace: str, cutoff_iso: str, *, dry_run: bool = False) -> int:
        with self._uow_factory() as u:
            if dry_run:
                row = u.conn.execute(
                    f"""
                    SELECT COUNT(*) AS cnt FROM {EXTENSION_SCHEMA}.{EXTENSION_TABLE}
                    WHERE namespace = %s AND updated_at < %s::timestamptz
                    """,
                    (namespace, cutoff_iso),
                ).fetchone()
                if row is None:
                    return 0
                return int(row["cnt"] if isinstance(row, dict) else row[0])
            cur = u.conn.execute(
                f"""
                DELETE FROM {EXTENSION_SCHEMA}.{EXTENSION_TABLE}
                WHERE namespace = %s AND updated_at < %s::timestamptz
                """,
                (namespace, cutoff_iso),
            )
            u.conn.commit()
            return max(0, int(cur.rowcount))


def _postgres_extension_ready(uow_factory, *, auto_init: bool = False) -> bool:
    try:
        with uow_factory() as u:
            row = u.conn.execute(
                "SELECT to_regclass(%s) AS tbl",
                (f"{EXTENSION_SCHEMA}.{EXTENSION_TABLE}",),
            ).fetchone()
            exists = (row["tbl"] if isinstance(row, dict) else row[0]) is not None
            if exists:
                # Verify SELECT privilege for the active runtime role
                u.conn.execute(
                    f"SELECT 1 FROM {EXTENSION_SCHEMA}.{EXTENSION_TABLE} LIMIT 1"
                ).fetchall()
                return True
            if auto_init:
                u.conn.execute(_POSTGRES_DDL)
                u.conn.commit()
                return True
    except Exception:
        return False
    return False


def resolve_state_store(
    uow_factory=None,
    *,
    store_url: str | None = None,
    auto_init_postgres: bool | None = None,
) -> PlatformStateStore:
    """Resolve the active durable state store backend (PostgreSQL > SQLite > Memory)."""
    url = (
        store_url if store_url is not None else os.environ.get("GPU_PLATFORM_STATE_STORE_URL", "")
    ).strip()
    if url.startswith("sqlite:///"):
        return SqliteStateStore(url[len("sqlite:///") :])
    if url == "memory://":
        return MemoryStateStore()

    auto_init = (
        auto_init_postgres
        if auto_init_postgres is not None
        else os.environ.get("GPU_PLATFORM_AUTO_INIT_EXTENSIONS", "false").lower() == "true"
    )
    if uow_factory is not None and _postgres_extension_ready(uow_factory, auto_init=auto_init):
        return PostgresStateStore(uow_factory)
    return MemoryStateStore()
