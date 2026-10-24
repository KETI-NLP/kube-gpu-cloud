"""Real CLI exec and private local SQLite; no cluster/PG/source authority.

Recovery/status may inspect an existing outbox, never create or repair one.
The constructor's explicit writer/bootstrap mode remains independently usable.
"""

import hashlib
import json
import os
import sqlite3
import subprocess
import sys
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

import pytest
from gpu_platform_agent.observation_outbox import ObservationOutbox
from gpu_platform_evidence import canonical
from test_observation_ingest import batches, registration
from test_observation_outbox import put


@pytest.fixture
def cli(tmp_path):
    requests = []

    class Handler(BaseHTTPRequestHandler):
        def log_message(self, *_args):
            pass

        def do_GET(self):
            requests.append(self.path)
            assert self.headers["Authorization"] == "Bearer TEST-empty-source-transport"
            data = canonical({"items": []})
            self.send_response(200)
            self.send_header("Content-Length", str(len(data)))
            self.end_headers()
            self.wfile.write(data)

    server = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    key, registered = registration()
    conf, token = tmp_path / "registration.json", tmp_path / "token"
    conf.write_bytes(canonical(registered))
    token.write_text("TEST-empty-source-transport")
    conf.chmod(0o600)
    token.chmod(0o600)

    def call(directory, action, *, relative=False):
        environment = {
            k: v
            for k, v in os.environ.items()
            if k in {"PATH", "HOME", "LANG", "LC_ALL", "PYTHONPATH", "PYTHONDONTWRITEBYTECODE"}
        }
        return subprocess.run(
            [
                sys.executable,
                "-B",
                "-m",
                "gpu_platform_agent.observation_outbox",
                action,
                "--directory",
                directory.name if relative else str(directory),
                "--registration",
                str(conf),
                "--url",
                f"http://127.0.0.1:{server.server_port}",
                "--token-file",
                str(token),
            ],
            cwd=directory.parent if relative else None,
            env=environment,
            capture_output=True,
            timeout=15,
        )

    try:
        yield call, key, registered, requests
    finally:
        server.shutdown()
        server.server_close()
        thread.join(5)
        assert not thread.is_alive()


def snapshot(directory):
    if not directory.exists():
        return None
    return {
        p.name: (
            p.stat().st_dev,
            p.stat().st_ino,
            p.stat().st_mode,
            hashlib.sha256(p.read_bytes()).hexdigest(),
        )
        for p in directory.iterdir()
    }


@pytest.mark.parametrize("action", ["status", "flush"])
@pytest.mark.parametrize(
    "fault", ["absent-directory", "absent-database", "empty-database", "missing-scope", "archive"]
)
def test_cli_never_creates_or_repairs_missing_original_outbox(cli, tmp_path, action, fault):
    call, key, registered, requests = cli
    directory = tmp_path / "original-outbox"
    path = directory / "observation.sqlite"
    if fault != "absent-directory":
        directory.mkdir(mode=0o700)
    if fault == "empty-database":
        path.touch(mode=0o600)
    elif fault in {"missing-scope", "archive"}:
        box = ObservationOutbox(directory, registered, key)
        box.close()
        # Damage only our new TEST SQLite. Never use SQL to repair a production store.
        with sqlite3.connect(path) as connection:
            connection.execute(
                "DELETE FROM scope" if fault == "missing-scope" else "DROP TABLE archive_witnesses"
            )
    before = snapshot(directory)
    result = call(directory, action)
    assert result.returncode != 0, "missing original outbox must not become successful empty state"
    assert not result.stdout and requests == [], "local failure must precede central I/O"
    assert snapshot(directory) == before, "CLI must neither create nor repair original storage"


@pytest.mark.parametrize("relative", [False, True])
@pytest.mark.parametrize("action,count", [("status", 0), ("status", 2), ("flush", 0)])
def test_cli_existing_writer_output_remains_usable_and_keyless(
    cli, tmp_path, relative, action, count
):
    call, key, registered, requests = cli
    directory = tmp_path / "original-outbox"
    box = ObservationOutbox(directory, registered, key)  # Creation stays explicit in the writer.
    for body in batches(registered)[:count]:
        put(box, body)
    box.close()
    before = snapshot(directory)
    result = call(directory, action, relative=relative)
    assert result.returncode == 0, result.stderr
    report = json.loads(result.stdout)
    assert report["retained"] == count and report["acknowledged"] == 0
    assert not any(report[k] for k in ("quarantined", "accounting_eligible", "execution_enabled"))
    assert requests == (["/internal/v1/observation-sessions"] if action == "flush" else [])
    assert snapshot(directory) == before
    reader = ObservationOutbox(directory, registered, existing_only=True)
    try:
        assert reader.private_key is None and reader.status()["retained"] == count
    finally:
        reader.close()
