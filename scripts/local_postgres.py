"""Isolated development PostgreSQL. Unix socket only, owner-only directory, no Docker/root."""

import json
import os
import secrets
import subprocess
import sys
from importlib.util import find_spec
from pathlib import Path


class LocalPostgres:
    def __init__(self, path: Path):
        self.root = path.resolve()
        self.data = self.root / "data"
        self.socket = self.root / "socket"
        package = find_spec("pgserver")
        if package is None or package.origin is None:
            raise RuntimeError("isolated PostgreSQL package is unavailable")
        self.bin = Path(package.origin).parent / "pginstall" / "bin"
        self.dsn = f"host={self.socket} user=postgres dbname=postgres"

    def start(self):
        self.root.mkdir(parents=True, exist_ok=True, mode=0o700)
        self.root.chmod(0o700)
        self.socket.mkdir(exist_ok=True, mode=0o700)
        self.socket.chmod(0o700)
        if not (self.data / "PG_VERSION").exists():
            subprocess.run(
                [
                    str(self.bin / "initdb"),
                    "-D",
                    str(self.data),
                    "-A",
                    "trust",
                    "-U",
                    "postgres",
                    "--no-locale",
                    "--encoding=UTF8",
                ],
                check=True,
                stdout=subprocess.DEVNULL,
            )
        status = subprocess.run(
            [str(self.bin / "pg_ctl"), "-D", str(self.data), "status"],
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
        )
        if status.returncode != 0:
            subprocess.run(
                [
                    str(self.bin / "pg_ctl"),
                    "-D",
                    str(self.data),
                    "-l",
                    str(self.root / "postgres.log"),
                    "-o",
                    f"-h '' -k {self.socket} -c max_connections=100",
                    "-w",
                    "start",
                ],
                check=True,
                stdout=subprocess.DEVNULL,
            )
        return self.dsn

    def stop(self):
        subprocess.run(
            [str(self.bin / "pg_ctl"), "-D", str(self.data), "-m", "fast", "-w", "stop"],
            check=True,
            stdout=subprocess.DEVNULL,
        )


def main():
    root = Path(__file__).resolve().parents[1]
    db = LocalPostgres(root / ".local" / "postgres")
    if len(sys.argv) > 1 and sys.argv[1] == "stop":
        db.stop()
        print("Local PostgreSQL stopped; data retained.")
        return
    dsn = db.start()
    config = root / ".local" / "config.json"
    if not config.exists():
        fd = os.open(config, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
        with os.fdopen(fd, "w") as f:
            json.dump(
                {
                    "profile": "local",
                    "database_url": dsn,
                    "cursor_secret": secrets.token_urlsafe(48),
                },
                f,
                indent=2,
            )
    print("Local PostgreSQL ready; configuration: " + str(config))


if __name__ == "__main__":
    main()
