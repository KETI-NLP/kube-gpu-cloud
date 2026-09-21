"""Real TLS PostgreSQL wire handshake to a fresh Unix-only SCRAM database."""

import socket
import struct
import subprocess
import sys
from pathlib import Path

import psycopg
import pytest
from test_user_gateway_https import engine_tls as engine_tls


def test_tls_required_ca_name_scram_and_unix_backend(tmp_path, engine_tls):
    sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
    try:
        from local_postgres import LocalPostgres
        from serving_composition_db_tls import DatabaseTLS
    finally:
        sys.path.pop(0)
    _, _, _, cfg, _ = engine_tls
    pg = LocalPostgres(tmp_path / "postgres")
    dsn = pg.start()
    proxy = None
    try:
        with psycopg.connect(dsn) as c:
            c.execute("CREATE ROLE tls_app LOGIN PASSWORD 'test-only-password'")
        pg.data.joinpath("pg_hba.conf").write_text(
            "local all tls_app scram-sha-256\nlocal all postgres trust\n"
        )
        subprocess.run(
            [str(pg.bin / "pg_ctl"), "-D", str(pg.data), "reload"], check=True, capture_output=True
        )
        proxy = DatabaseTLS(
            "127.0.0.1",
            pg.socket / ".s.PGSQL.5432",
            cfg["ca_file"],
            tmp_path / "key.pem",
            {"127.0.0.1"},
        )
        opts = dict(
            hostaddr="127.0.0.1",
            host="engine.unit.internal",
            port=proxy.port,
            dbname="postgres",
            user="tls_app",
            password="test-only-password",
            sslmode="verify-full",
            sslrootcert=cfg["ca_file"],
            gssencmode="disable",
            connect_timeout=3,
        )
        with psycopg.connect(**opts) as c:
            assert c.execute("SELECT current_user").fetchone()[0] == "tls_app"
            assert (
                c.execute("SELECT ssl FROM pg_stat_ssl WHERE pid=pg_backend_pid()").fetchone()[0]
                is False
            )
        for change in (
            {"password": "incorrect"},
            {"host": "wrong.unit.internal"},
            {"sslmode": "disable"},
        ):
            with pytest.raises(psycopg.OperationalError):
                psycopg.connect(**{**opts, **change})
        assert proxy.events and all(e["tls"] in ("TLSv1.2", "TLSv1.3") for e in proxy.events)
        with socket.create_connection(("127.0.0.1", proxy.port), timeout=3) as raw:
            raw.sendall(struct.pack("!II", 8, 196608))
            assert raw.recv(1) == b""
    finally:
        if proxy:
            proxy.close()
        pg.stop()
