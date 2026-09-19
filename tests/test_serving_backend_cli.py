"""Real API/Python/CLI with private credential files; no real engine or cluster is used."""

import json
import os
import socket
import subprocess
import sys
import threading
import time

import pytest
import uvicorn
from gpu_platform.transport.api import create_app
from gpu_platform_cli.main import app as cli_app
from gpu_platform_client.client import Client
from test_quota_accounting import query
from test_serving_backends import registered as _registered
from typer.testing import CliRunner

registered = _registered


@pytest.fixture
def live_backend(h, registered, tmp_path):
    f = registered
    app = create_app(
        h.service, h.db.run, "backend-cli-secret-over-32-bytes-long", completion_catalog=f.catalog
    )
    sock = socket.socket()
    sock.bind(("127.0.0.1", 0))
    url = f"http://127.0.0.1:{sock.getsockname()[1]}"
    server = uvicorn.Server(uvicorn.Config(app, log_level="error"))
    thread = threading.Thread(target=server.run, kwargs={"sockets": [sock]}, daemon=True)
    thread.start()
    for _ in range(100):
        if server.started:
            break
        time.sleep(0.02)
    assert server.started
    try:
        files = {}
        for name, token in (("alice", h.token), ("operator", h.operator)):
            p = tmp_path / name
            p.write_text(token)
            p.chmod(0o600)
            files[name] = p
        yield f, url, files
    finally:
        server.should_exit = True
        thread.join(5)
        sock.close()
        assert not thread.is_alive()


def cli(url, token, *args, status=0):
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
            *map(str, args),
        ],
        text=True,
        capture_output=True,
        timeout=20,
    )
    assert r.returncode == status, r.stderr
    return r


def test_backend_client_cli_token_permissions_rotation_and_revoke(h, live_backend, tmp_path):
    f, url, files = live_backend
    dep = f.row["id"]
    registration = json.loads(
        cli(
            url,
            files["operator"],
            "backend-register",
            dep,
            f.catalog.profile_id,
            "--revision",
            0,
            "--reason",
            "fixture",
            "--key",
            "cli-register",
        ).stdout
    )
    assert registration["state"] == "Active"
    assert json.loads(cli(url, files["alice"], "backend", dep).stdout) == registration
    output = tmp_path / "invoke.token"
    result = cli(url, files["alice"], "invocation-token", dep, "--output", output)
    info = json.loads(result.stdout)
    token = output.read_text().strip()
    assert os.stat(output).st_mode & 0o777 == 0o600
    assert token not in result.stdout + result.stderr and "token" not in info
    duplicate = cli(url, files["alice"], "invocation-token", dep, "--output", output, status=2)
    assert token not in duplicate.stdout + duplicate.stderr
    assert len(query(h, "SELECT * FROM control.serving_invocation_credentials")) == 1
    spec = tmp_path / "prompt.json"
    spec.write_text(json.dumps({"prompt": "cli scoped"}))
    value = json.loads(cli(url, output, "complete", dep, spec, "--key", "scoped").stdout)
    assert value["state"] == "Succeeded"
    with Client(url, h.token) as client:
        fresh = client.issue_invocation_credential(dep)
        assert fresh["token"] != token
        assert client.revoke_invocation_credential(dep, fresh["id"])["revoked_at"]
    cli(url, output, "invocation", dep, value["id"], status=3)
    cli(url, files["alice"], "invocation-token-revoke", dep, info["id"])
    with Client(url, h.operator) as client:
        assert client.serving_backend(dep) == registration
        replacement = client.register_serving_backend(
            dep, f.catalog.profile_id, 1, "replace", "python-replace"
        )
        assert replacement["revision"] == 3
        assert client.revoke_serving_backend(dep, 3, "revoke", "python-revoke")["revision"] == 4
    response = cli(
        url,
        files["operator"],
        "backend-revoke",
        dep,
        "--revision",
        4,
        "--reason",
        "already revoked",
        "--key",
        "cli-revoke",
    )
    assert json.loads(response.stdout)["state"] == "Revoked"


def test_cli_write_failure_cleans_file_and_never_prints_secret(
    h, live_backend, tmp_path, monkeypatch
):
    f, url, files = live_backend
    with Client(url, h.operator) as client:
        client.register_serving_backend(f.row["id"], f.catalog.profile_id, 0, "fixture", "register")
    secret = "gpi_" + "PRIVATE" * 7
    with monkeypatch.context() as patch:
        original = Client.issue_invocation_credential

        def issue(self, dep):
            result = original(self, dep)
            result["token"] = secret
            return result

        patch.setattr(Client, "issue_invocation_credential", issue)
        patch.setattr(os, "fsync", lambda _: (_ for _ in ()).throw(OSError("write failed")))
        output = tmp_path / "failed.token"
        result = CliRunner().invoke(
            cli_app,
            [
                "--url",
                url,
                "--token-file",
                str(files["alice"]),
                "serving",
                "invocation-token",
                f.row["id"],
                "--output",
                str(output),
            ],
        )
        assert result.exit_code == 2
        assert secret not in result.output
        assert not output.exists()
    target = tmp_path / "keep"
    target.write_text("unchanged")
    link = tmp_path / "linked.token"
    link.symlink_to(target)
    cli(url, files["alice"], "invocation-token", f.row["id"], "--output", link, status=2)
    assert target.read_text() == "unchanged"
    assert len(query(h, "SELECT * FROM control.serving_invocation_credentials")) == 1
