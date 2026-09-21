"""Real CLI process -> loopback HTTP -> signed JWT -> current PostgreSQL permissions."""

import json
import socket
import subprocess
import sys
import threading
import time

import uvicorn
from cli_credential_helpers import credential_context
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


def test_cli_helper_context_ignores_claimed_admin_and_rechecks_disable(
    h, oidc, signing_keys, tmp_path
):
    client, _ = oidc
    raw = auth(signing_keys, roles=["admin"], policy_admin=True)["Authorization"][7:]
    credential = credential_context(tmp_path, raw)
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
            prefix = [
                sys.executable,
                "-m",
                "gpu_platform_cli.main",
                "--url",
                f"http://127.0.0.1:{port}",
                "--credential-context",
                str(credential["config"]),
            ]

            def cli(*arguments, expected=0):
                result = subprocess.run(
                    [*prefix, *arguments], capture_output=True, text=True, timeout=15
                )
                assert result.returncode == expected, result.stderr
                assert raw not in result.stdout + result.stderr
                return json.loads(result.stdout) if result.stdout else None

            login = cli("auth", "login")
            assert login["context_id"] == "alice" and "access_token" not in login
            assert cli("whoami")["auth_mode"] == "oidc-access-token"
            cli("principal", "list", expected=3)  # IdP role/admin claims are not DB authority.
            assert principal(h).status_code == 200
            cli("whoami", expected=3)  # Cached token does not bypass current DB disable.
            assert cli("auth", "logout") == {"context_id": "alice", "logged_in": False}
            cli("whoami", expected=2)
        finally:
            server.should_exit = True
            thread.join(timeout=5)
            assert not thread.is_alive()
