"""Real local TLS/API processes, central PostgreSQL and retained archive/outbox.

Identity tokens and signed NRI events are fixtures. This is not actual pilot,
node-side ACK, GPU allocation/fence or an OIDC provider acceptance test.
"""

# ruff: noqa: F811
import hashlib
import json
import os
import signal
import socket
import subprocess
import sys
import time
from contextlib import closing, contextmanager
from pathlib import Path

import httpx
from cli_tls_helpers import tls_files
from conftest import query
from gpu_platform.application.scheduler import Scheduler
from gpu_platform_agent.observation_outbox import ObservationOutbox
from gpu_platform_client.client import Client
from gpu_platform_client.loopback_tls import LoopbackTLSTransport, pinned_context
from gpu_platform_client.observations import ObservationSourceClient
from gpu_platform_evidence import canonical
from test_credit_execution import setup
from test_observation_archive import archived  # noqa: F401
from test_observation_ingest import append, obs  # noqa: F401
from test_observation_outbox import put
from test_quota_accounting import prepared

HOST = "gpu-platform-api.fixture.test"
ROOT = Path(__file__).resolve().parents[1]
ACCOUNT_TABLES = ("usage_intervals", "ledger", "credit_holds", "reservations", "quota_buckets")
API_CHILD = """
import json, sys, uvicorn
from gpu_platform.entrypoints.main import build
config = json.load(sys.stdin)
db, app = build(config['product'])
class LoseVerifyResponse:
    def __init__(self, wrapped):
        self.wrapped, self.lost = wrapped, False
    async def __call__(self, scope, receive, send):
        async def fault_send(message):
            if (not self.lost and scope.get('path', '').endswith('/archive/1:verify')
                and message['type'] == 'http.response.start' and message['status'] == 200):
                self.lost = True
                raise RuntimeError('fixture response lost after central commit')
            await send(message)
        await self.wrapped(scope, receive, fault_send)
if config.get('lose_verify_response'):
    app = LoseVerifyResponse(app)
try:
    uvicorn.run(app, host='127.0.0.1', port=config['port'], access_log=False,
                log_level='error', proxy_headers=False, timeout_graceful_shutdown=2,
                ssl_certfile=config['cert_file'], ssl_keyfile=config['key_file'])
finally:
    db.close()
"""


@contextmanager
def api_process(config, origin, files):
    process = subprocess.Popen(
        [sys.executable, "-c", API_CHILD],
        cwd=ROOT,
        stdin=subprocess.PIPE,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
    )
    try:
        process.stdin.write(canonical(config))
        process.stdin.close()
        deadline = time.monotonic() + 15
        while True:
            assert process.poll() is None, "local archive API exited before readiness"
            try:
                with Client(origin, "fixture-health-token", transport=tunnel(origin, files)) as c:
                    if c.request("GET", "/health/live")["status"] == "alive":
                        break
            except httpx.HTTPError:
                assert time.monotonic() < deadline, "local archive API readiness deadline"
                time.sleep(0.05)
        yield process.pid
    finally:
        if process.poll() is None:
            process.terminate()
        try:
            # Uvicorn restores and re-raises the handled SIGTERM after shutdown.
            assert process.wait(timeout=10) in {0, -signal.SIGTERM}
        except subprocess.TimeoutExpired:
            process.kill()
            process.wait(timeout=5)
            raise AssertionError("local archive API did not stop cleanly") from None


def tunnel(origin, files):
    digest = hashlib.sha256(Path(files["ca_file"]).read_bytes()).hexdigest()
    return LoopbackTLSTransport(origin, "127.0.0.1", pinned_context(files["ca_file"], digest))


def test_official_archive_cli_source_witness_and_same_store_api_process_restart(
    h, archived, submit, tmp_path
):
    setup(h)
    assert Scheduler(h.db.uow, h.runtime).admit(prepared(h, submit, "archive-active-credit"))
    source, batches, store = archived
    assert append(h, source, batches[3]).status_code == 200  # original Gap is preserved
    before_accounts = {t: query(h, f"SELECT * FROM control.{t}") for t in ACCOUNT_TABLES}
    assert before_accounts["credit_holds"][0]["state"] == "Held"
    assert before_accounts["credit_holds"][0]["initial_microcredits"] > 0
    before_batches = query(h, "SELECT * FROM control.observation_batches ORDER BY sequence")
    files = tls_files(tmp_path / "tls", hostname=HOST, loopback_ip=False)
    with socket.socket() as listener:
        listener.bind(("127.0.0.1", 0))
        port = listener.getsockname()[1]
    origin = f"https://{HOST}:{port}"
    config = {
        "product": {
            "profile": "local",
            "database_url": h.dsn,
            "cursor_secret": "fixture-archive-cursor-secret-at-least-32-bytes",
            "observation_archive": {"root": str(store.root), "store_id": store.store_id},
        },
        "port": port,
        "cert_file": files["cert_file"],
        "key_file": files["key_file"],
    }
    operator = tmp_path / "operator.token"
    operator.write_text(h.operator)
    operator.chmod(0o600)
    user = tmp_path / "user.token"
    user.write_text(h.token)
    user.chmod(0o600)
    env = dict(os.environ, GPU_PLATFORM_CREDENTIAL_CONTEXT="")
    sid = batches[0]["session_id"]

    def cli(*args, token=operator, expected=0):
        result = subprocess.run(
            [
                sys.executable,
                "-m",
                "gpu_platform_cli.main",
                "--url",
                origin,
                "--token-file",
                str(token),
                "--ca-file",
                files["ca_file"],
                "--ca-sha256",
                hashlib.sha256(Path(files["ca_file"]).read_bytes()).hexdigest(),
                "--connect-address",
                "127.0.0.1",
                "observation",
                "archive",
                *args,
            ],
            cwd=ROOT,
            env=env,
            capture_output=True,
            text=True,
            timeout=15,
        )
        assert result.returncode == expected, result.stderr
        for secret in (h.operator, h.token, source[2]):
            assert secret not in result.stdout + result.stderr
        return json.loads(result.stdout) if expected == 0 else None

    directory = tmp_path / "retained-outbox"
    with closing(ObservationOutbox(directory, source[1], source[0])) as box:
        for batch in batches:
            put(box, batch)
    snapshots = []
    for cycle in range(2):
        with api_process({**config, "lose_verify_response": cycle == 0}, origin, files) as pid:
            descriptors = []
            for sequence in range(1, 5):
                for action in ("intent", "verify"):
                    command = (
                        "change",
                        sid,
                        str(sequence),
                        action,
                        "--reason",
                        "same-store fixture",
                        "--key",
                        f"archive-{action}-{sequence}",
                    )
                    if cycle == 0 and sequence == 1 and action == "verify":
                        cli(*command, expected=5)
                        assert (
                            len(query(h, "SELECT * FROM control.observation_archive_verifications"))
                            == 1
                        )
                    response = cli(
                        "change",
                        sid,
                        str(sequence),
                        action,
                        "--reason",
                        "same-store fixture",
                        "--key",
                        f"archive-{action}-{sequence}",
                    )
                    cli(*command, token=user, expected=3)
                    assert response["state"] == (
                        "ArchiveIntent" if action == "intent" else "ArchiveVerified"
                    )
                current = cli("show", sid, str(sequence))
                assert current["state"] == "ArchiveVerified" and current["hot_present"]
                assert not current["execution_enabled"] and not current["accounting_eligible"]
                assert current["store_id"] == store.store_id
                descriptors.append(current)
            with closing(ObservationOutbox(directory, source[1])) as box:
                remote = ObservationSourceClient(origin, source[2], transport=tunnel(origin, files))
                try:
                    result = box.flush(remote, verify_archives=True)
                    assert result["acknowledged"] == 4
                    if cycle:
                        assert result["delivered"] == 0
                    assert (
                        box.c.execute("SELECT count(*) FROM archive_witnesses").fetchone()[0] == 4
                    )
                    session = remote.get_session(sid)
                    assert session["state"] == "Gap" and session["head_sequence"] == 4
                    for sequence, batch in enumerate(before_batches, 1):
                        bundle = remote.get_archive(sid, sequence)["bundle"]
                        assert canonical(bundle["raw"]) == bytes(batch["raw"])
                        assert canonical(bundle["envelope"]) == bytes(batch["envelope"])
                        assert bundle["receipt"] == batch["receipt"]
                finally:
                    remote.close()
            objects = {d["object_hash"]: store.get(d["object_hash"]) for d in descriptors}
            marker = (store.root / "store-id").read_bytes()
            snapshots.append((pid, descriptors, objects, marker))
    assert snapshots[0][0] != snapshots[1][0]
    assert snapshots[0][1:] == snapshots[1][1:]
    assert len(snapshots[1][2]) == 4
    assert before_batches == query(h, "SELECT * FROM control.observation_batches ORDER BY sequence")
    assert before_accounts == {t: query(h, f"SELECT * FROM control.{t}") for t in ACCOUNT_TABLES}
    assert query(h, "SELECT * FROM control.observation_archive_tombstones") == []
    assert len(query(h, "SELECT * FROM control.observation_archives")) == 4
    assert len(query(h, "SELECT * FROM control.observation_archive_verifications")) == 4
    audit = query(
        h, "SELECT action FROM control.audit WHERE action LIKE %s", ("observation.archive.%",)
    )
    assert len(audit) == 8
