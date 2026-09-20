"""Real CLI process -> loopback HTTP -> signed JWT -> current PostgreSQL permissions."""

import json
import socket
import subprocess
import sys
import threading
import time

import uvicorn
from test_administration import principal
from test_oidc_identity import auth, oidc, signing_keys

oidc = oidc
signing_keys = signing_keys


def test_cli_oidc_token_file_and_immediate_revocation(h, oidc, signing_keys, tmp_path):
    client, _ = oidc
    token = tmp_path / "access.token"
    raw = auth(signing_keys)["Authorization"][7:]
    token.write_text(raw)
    token.chmod(0o600)
    with socket.socket() as listener:
        listener.bind(("127.0.0.1", 0))
        port = listener.getsockname()[1]
        server = uvicorn.Server(uvicorn.Config(client.app, access_log=False, log_level="error"))
        thread = threading.Thread(target=server.run, kwargs={"sockets": [listener]}, daemon=True)
        thread.start()
        try:
            end = time.monotonic() + 5
            while not server.started and time.monotonic() < end:
                time.sleep(0.01)
            assert server.started
            argv = [
                sys.executable,
                "-m",
                "gpu_platform_cli.main",
                "--url",
                f"http://127.0.0.1:{port}",
                "--token-file",
                str(token),
                "whoami",
            ]
            result = subprocess.run(argv, capture_output=True, text=True, timeout=15)
            assert result.returncode == 0, result.stderr
            assert json.loads(result.stdout)["auth_mode"] == "oidc-access-token"
            assert raw not in result.stdout + result.stderr
            assert principal(h).status_code == 200
            result = subprocess.run(argv, capture_output=True, text=True, timeout=15)
            assert result.returncode == 3 and "Unauthenticated" in result.stderr
            assert raw not in result.stdout + result.stderr
        finally:
            server.should_exit = True
            thread.join(timeout=5)
            assert not thread.is_alive()
