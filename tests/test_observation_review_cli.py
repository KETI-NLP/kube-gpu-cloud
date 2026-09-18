"""Actual HTTP, separate CLI process and Python review client."""

# ruff: noqa: F811
import json
import socket
import subprocess
import sys
import threading
import time

import uvicorn
from gpu_platform_client.client import Client
from gpu_platform_client.observations import ObservationClient
from gpu_platform_evidence.observation import signed
from test_observation_ingest import obs  # noqa: F401
from test_observation_review import populated, revoke


def test_real_http_review_client_and_cli(h, obs, tmp_path):
    bs = populated(h, obs)
    sid = bs[0]["session_id"]
    source = obs[1]["registration"]["source_id"]
    sock = socket.socket()
    sock.bind(("127.0.0.1", 0))
    url = f"http://127.0.0.1:{sock.getsockname()[1]}"
    server = uvicorn.Server(uvicorn.Config(h.app, log_level="error"))
    thread = threading.Thread(target=server.run, kwargs={"sockets": [sock]}, daemon=True)
    thread.start()
    token = tmp_path / "operator.token"
    token.write_text(h.operator)
    token.chmod(0o600)

    def cli(*args, user=False):
        token.write_text(h.token if user else h.operator)
        r = subprocess.run(
            [
                sys.executable,
                "-m",
                "gpu_platform_cli.main",
                "--url",
                url,
                "--token-file",
                str(token),
                "observation",
                *args,
            ],
            capture_output=True,
            text=True,
            timeout=15,
        )
        assert r.returncode == 0, r.stderr
        return json.loads(r.stdout)

    try:
        for _ in range(100):
            if server.started:
                break
            time.sleep(0.02)
        assert server.started
        assert cli("session", "decision", sid, user=True)["state"] == "RecentReceipt"
        assert cli("session", "export", sid, "1")["envelope"] == signed(obs[0], obs[1], bs[0])
        config = tmp_path / "policy.json"
        config.write_text(
            json.dumps(
                {
                    "freshness_seconds": 300,
                    "retention_days": 10,
                    "hold": True,
                    "reason": "CLI investigation",
                }
            )
        )
        assert (
            cli("source", "policy", source, str(config), "--revision", "0", "--key", "cli-policy")[
                "revision"
            ]
            == 1
        )
        with Client(url, h.token) as raw:
            c = ObservationClient(raw)
            assert c.retention_plan(source)["policy"]["hold"]
            assert c.decision(sid)["policy_revision"] == 1
            assert c.bindings(sid)["items"] == []
        revoke(h, obs)
        file = tmp_path / "envelope.json"
        file.write_text(json.dumps(signed(obs[0], obs[1], bs[0])))
        receipt = cli(
            "source",
            "retain",
            source,
            str(file),
            "--reason",
            "offline evidence",
            "--key",
            "cli-retain",
        )
        assert receipt["decision"] == "RetainedUntrusted"
        assert cli("source", "retained", source, receipt["id"])["receipt"] == receipt
        assert "InvestigationHold" in cli("source", "retention-plan", source, user=True)["blockers"]
    finally:
        server.should_exit = True
        thread.join(10)
        sock.close()
