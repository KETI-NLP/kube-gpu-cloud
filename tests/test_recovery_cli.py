import json
import socket
import subprocess
import sys
import time
from pathlib import Path

import httpx
from gpu_platform_evidence import sign
from test_release_recovery import pending

ROOT = Path(__file__).resolve().parents[1]


def test_recovery_cli_http_restart_and_duplicate_approval(h, submit, tmp_path):
    w, issuer, private, challenge, proof, _, _ = pending(h, submit)
    with socket.socket() as listener:
        listener.bind(("127.0.0.1", 0))
        port = listener.getsockname()[1]
    config = tmp_path / "config.json"
    config.write_text(
        json.dumps(
            {
                "profile": "local",
                "database_url": h.dsn,
                "cursor_secret": "recovery-process-test-at-least-32-characters",
            }
        )
    )
    token = tmp_path / "operator.token"
    token.write_text(h.operator)
    evidence = tmp_path / "proof.json"
    evidence.write_text(
        json.dumps(
            {
                "body": proof,
                "signature": sign(private, proof),
                "reason": "fixture terminal evidence",
            }
        )
    )
    url = f"http://127.0.0.1:{port}"

    def start():
        return subprocess.Popen(
            [
                sys.executable,
                "-m",
                "gpu_platform.entrypoints.main",
                "api",
                "--config",
                str(config),
                "--port",
                str(port),
            ],
            cwd=ROOT,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
        )

    def ready(server):
        deadline = time.monotonic() + 10
        while time.monotonic() < deadline:
            try:
                if httpx.get(url + "/health/live", timeout=0.25).status_code == 200:
                    return
            except httpx.HTTPError:
                pass
            assert server.poll() is None
            time.sleep(0.05)
        raise AssertionError("server not ready")

    def cli(*args):
        result = subprocess.run(
            [
                sys.executable,
                "-m",
                "gpu_platform_cli.main",
                "--url",
                url,
                "--token-file",
                str(token),
                "recovery",
                *args,
            ],
            cwd=ROOT,
            capture_output=True,
            text=True,
            timeout=15,
        )
        assert result.returncode == 0, result.stderr
        return json.loads(result.stdout)

    server = start()
    try:
        ready(server)
        assert cli("show", challenge["id"])["state"] == "Pending"
        assert cli("list", str(w["id"]))["items"][0]["id"] == challenge["id"]
        assert cli("issuers", h.project)["items"][0]["id"] == issuer["id"]
        assert (
            cli("evidence", challenge["id"], str(evidence), "--revision", "1", "--key", "upload")[
                "state"
            ]
            == "EvidenceReady"
        )
        server.terminate()
        server.wait(timeout=10)
        server = start()
        ready(server)
        token.write_text(h.bob)
        args = (
            "decide",
            challenge["id"],
            "--decision",
            "Approved",
            "--reason",
            "review verified",
            "--revision",
            "2",
            "--key",
            "approve",
        )
        result = cli(*args)
        assert result["state"] == "Approved" and cli(*args) == result
        report = cli("reconcile", h.project)
        assert report["consistent"] and not report["repair_performed"]
    finally:
        server.terminate()
        server.wait(timeout=10)
