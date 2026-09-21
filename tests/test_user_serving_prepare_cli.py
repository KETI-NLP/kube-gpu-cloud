"""Real loopback API, Python client and separate operator CLI process."""

import json
import socket
import subprocess
import sys
import threading
import time

import uvicorn
from gpu_platform.transport.api import create_app
from gpu_platform_client.client import Client
from test_user_serving_prepare import placement_case as placement_case


def test_operator_prepare_cli_client_and_current_replay(h, placement_case, tmp_path):
    row, profile, api, catalog, _ = placement_case
    app = create_app(
        h.service, h.db.run, "prepare-cli-secret-at-least-32-bytes", user_serving_catalog=catalog
    )
    sock = socket.socket()
    sock.bind(("127.0.0.1", 0))
    url = f"http://127.0.0.1:{sock.getsockname()[1]}"
    server = uvicorn.Server(uvicorn.Config(app, log_level="error"))
    thread = threading.Thread(target=server.run, kwargs={"sockets": [sock]}, daemon=True)
    token = tmp_path / "token"
    token.write_text(h.operator)
    token.chmod(0o600)
    thread.start()
    try:
        for _ in range(100):
            if server.started:
                break
            time.sleep(0.02)
        assert server.started
        result = subprocess.run(
            [
                sys.executable,
                "-m",
                "gpu_platform_cli.main",
                "--url",
                url,
                "--token-file",
                str(token),
                "serving",
                "prepare-user",
                row["id"],
                profile["profile_id"],
                "--revision",
                "2",
                "--key",
                "cli-prepare",
            ],
            capture_output=True,
            text=True,
            timeout=15,
        )
        assert result.returncode == 0, result.stderr
        value = json.loads(result.stdout)
        count = len(api.calls)
        with Client(url, h.operator) as client:
            assert (
                client.prepare_user_serving(row["id"], profile["profile_id"], 2, "cli-prepare")
                == value
            )
        assert len(api.calls) == count and all(c[0] == "GET" for c in api.calls)
        assert "token" not in result.stdout and "runtime" not in result.stdout
    finally:
        server.should_exit = True
        thread.join(5)
        sock.close()
        assert not thread.is_alive()
