"""Production entrypoint for Kube GPU Cloud v4.36.0 (Zero Mock Services, TLS & Reconciler Ready)."""

from __future__ import annotations

import os
import secrets
import sys
import time
from pathlib import Path

import uvicorn
from gpu_platform.adapters.postgres.database import Database, migrate
from gpu_platform.application.service import Service
from gpu_platform.application.state_store import init_platform_extensions
from gpu_platform.transport.api import create_app


def _require_env(name: str) -> str:
    val = os.environ.get(name, "").strip()
    if not val:
        print(f"FATAL: Required production environment variable '{name}' is not set.", file=sys.stderr)
        sys.exit(2)
    return val


def main() -> None:
    dsn = _require_env("GPU_PLATFORM_DATABASE_URL")
    host = os.environ.get("GPU_PLATFORM_HOST", "0.0.0.0").strip() or "0.0.0.0"
    port = int(os.environ.get("GPU_PLATFORM_PORT", "8000"))
    profile = os.environ.get("GPU_PLATFORM_PROFILE", "pilot").strip() or "pilot"
    cursor_secret = os.environ.get("GPU_PLATFORM_CURSOR_SECRET", "").strip() or secrets.token_hex(32)
    tls_cert = os.environ.get("GPU_PLATFORM_TLS_CERTFILE", "").strip() or None
    tls_key = os.environ.get("GPU_PLATFORM_TLS_KEYFILE", "").strip() or None

    os.environ.setdefault("GPU_PLATFORM_RECONCILER_ENABLED", "true")
    os.environ.setdefault("GPU_PLATFORM_RECONCILER_INTERVAL_SEC", "60")

    for attempt in range(30):
        try:
            migrate(dsn)
            init_platform_extensions(dsn)
            break
        except Exception as exc:
            if attempt == 29:
                raise
            print(f"Waiting for PostgreSQL ({attempt + 1}/30): {exc}", file=sys.stderr)
            time.sleep(1.5)

    db = Database(dsn, max_size=int(os.environ.get("GPU_PLATFORM_DB_POOL_MAX", "16")))
    try:
        service = Service(db.uow)
        app = create_app(
            service,
            db.run,
            cursor_secret,
            profile=profile,
        )
        scheme = "https" if (tls_cert and tls_key) else "http"
        print(f"[Kube GPU Cloud v4.36.0] Production Control Plane listening on {scheme}://{host}:{port}")
        print(f"  Web Console: {scheme}://{host}:{port}/ui | MCP: {scheme}://{host}:{port}/mcp")
        uv_kwargs: dict[str, object] = {"host": host, "port": port, "log_level": "info"}
        if tls_cert and tls_key and Path(tls_cert).is_file() and Path(tls_key).is_file():
            uv_kwargs["ssl_certfile"] = tls_cert
            uv_kwargs["ssl_keyfile"] = tls_key
        uvicorn.run(app, **uv_kwargs)  # type: ignore[arg-type]
    finally:
        db.close()


if __name__ == "__main__":
    main()
