"""Real loopback API plus separate CLI processes and Python client; synthetic cluster."""

import json
import socket
import subprocess
import sys
import threading
import time

import uvicorn
from gpu_platform.transport.api import create_app
from gpu_platform_client.client import Client
from test_serving_placement_registry import registry_case as registry_case
from test_user_serving_prepare import placement_case as placement_case


def test_registry_cli_publish_prepare_revoke_and_python_history(h, registry_case, tmp_path):
    c = registry_case
    c.catalog._placements.clear()
    app = create_app(
        h.service,
        h.db.run,
        "registry-cli-test-secret-over-32-bytes",
        user_serving_catalog=c.catalog,
    )
    sock = socket.socket()
    sock.bind(("127.0.0.1", 0))
    url = f"http://127.0.0.1:{sock.getsockname()[1]}"
    server = uvicorn.Server(uvicorn.Config(app, log_level="error"))
    thread = threading.Thread(target=server.run, kwargs={"sockets": [sock]}, daemon=True)
    token = tmp_path / "operator.token"
    token.write_text(h.operator)
    token.chmod(0o600)
    spec = tmp_path / "profile.json"
    spec.write_text(json.dumps({"profile": c.profile, "reason": "CLI approval"}))
    spec.chmod(0o600)

    def cli(*args):
        r = subprocess.run(
            [
                sys.executable,
                "-m",
                "gpu_platform_cli.main",
                "--url",
                url,
                "--token-file",
                str(token),
                "serving",
                *args,
            ],
            capture_output=True,
            text=True,
            timeout=15,
        )
        assert r.returncode == 0, r.stderr
        assert h.operator not in r.stdout
        return json.loads(r.stdout)

    thread.start()
    try:
        for _ in range(100):
            if server.started:
                break
            time.sleep(0.02)
        assert server.started
        dep, pid = c.row["id"], c.profile["profile_id"]
        one = cli(
            "placement-publish", dep, pid, str(spec), "--revision", "0", "--key", "publish-cli"
        )
        assert one["generation"] == 1
        with Client(url, h.operator) as client:
            assert client.user_serving_placement(dep, pid) == one
            assert client.user_serving_placements(dep)["items"] == [one]
            two = client.publish_user_serving_placement(
                dep, pid, {"profile": c.profile, "reason": "replacement"}, 1, "replace"
            )
            assert two["generation"] == 2
        assert cli("placements", dep)["items"][0]["generation"] == 2
        assert len(cli("placement-history", dep, pid)["items"]) == 2
        checked = cli("placement-check", dep, pid, "--revision", "2", "--generation", "2")
        assert checked["placement_dependencies_observed"] and not checked["admission_authorized"]
        with Client(url, h.operator) as client:
            assert client.check_user_serving_placement(dep, pid, 2, 2) == checked
        prepared = cli("prepare-user", dep, pid, "--revision", "2", "--key", "prepare-cli")
        assert prepared["deployment"]["state"] == "ExecutionPending"
        assert (
            cli(
                "placement-revoke",
                dep,
                pid,
                "--revision",
                "2",
                "--reason",
                "withdraw",
                "--key",
                "revoke-cli",
            )["state"]
            == "Revoked"
        )
        assert cli("placement", dep, pid)["generation"] == 3
        with Client(url, h.operator) as client:
            assert (
                client.prepare_user_serving(dep, pid, 2, "prepare-cli")["deployment"]["state"]
                == "Stopped"
            )
            assert len(client.user_serving_placement_history(dep, pid)["items"]) == 3
    finally:
        server.should_exit = True
        thread.join(5)
        sock.close()
        assert not thread.is_alive()
