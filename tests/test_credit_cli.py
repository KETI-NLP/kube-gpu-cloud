import json
import socket
import subprocess
import sys
import time
from pathlib import Path
from uuid import uuid4

import httpx
from conftest import query
from gpu_platform.adapters.postgres.bootstrap import ALICE
from test_credit_management import rate_body

ROOT = Path(__file__).resolve().parents[1]


def test_credit_cli_separate_http_process_without_worker(h, tmp_path):
    with socket.socket() as listener:
        listener.bind(("127.0.0.1", 0))
        port = listener.getsockname()[1]
    url = f"http://127.0.0.1:{port}"
    config = tmp_path / "config.json"
    config.write_text(
        json.dumps(
            {
                "profile": "local",
                "database_url": h.dsn,
                "cursor_secret": "credit-process-test-secret-at-least-32",
            }
        )
    )
    token = tmp_path / "operator.token"
    token.write_text(h.operator)
    version = str(uuid4())
    rates = tmp_path / "rates.json"
    rates.write_text(json.dumps(rate_body()))
    binding = tmp_path / "binding.json"
    binding.write_text(
        json.dumps(
            {
                "version_id": version,
                "tier": "test",
                "classes": {"gpu": "gpu", "cpu": "cpu", "memory": "memory"},
                "cleanup_margin_ms": 30000,
                "reason": "local binding",
            }
        )
    )
    spec = tmp_path / "spec.json"
    spec.write_text(json.dumps({"project_id": h.project}))
    server = subprocess.Popen(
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
                "credit",
                *args,
            ],
            capture_output=True,
            text=True,
            timeout=15,
            cwd=ROOT,
        )
        assert result.returncode == 0, result.stderr
        return json.loads(result.stdout)

    try:
        deadline = time.monotonic() + 10
        while True:
            try:
                if httpx.get(url + "/health/live", timeout=0.25).status_code == 200:
                    break
            except httpx.HTTPError:
                pass
            assert server.poll() is None and time.monotonic() < deadline
            time.sleep(0.05)
        assert (
            cli("rates", "publish", version, str(rates), "--revision", "0", "--key", "publish")[
                "state"
            ]
            == "Published"
        )
        assert (
            cli(
                "rates",
                "bind",
                h.project,
                "training",
                str(binding),
                "--revision",
                "0",
                "--key",
                "bind",
            )["revision"]
            == 1
        )
        assert (
            cli(
                "grant",
                h.project,
                "--amount",
                "2000000",
                "--source",
                "local-test",
                "--reason",
                "test allocation",
                "--revision",
                "0",
                "--key",
                "grant",
            )["revision"]
            == 1
        )
        assert (
            cli(
                "budget",
                "set",
                "principal",
                str(ALICE),
                "--limit",
                "1500000",
                "--reason",
                "user cap",
                "--revision",
                "0",
                "--key",
                "budget",
            )["revision"]
            == 1
        )
        assert cli("balance", h.project)["granted_microcredits"] == "2000000"
        assert cli("entries", h.project)["items"][0]["kind"] == "Grant"
        token.write_text(h.token)
        assert cli("budget", "show", "principal", str(ALICE))["limit_microcredits"] == "1500000"
        assert cli("rates", "show", h.project)["version_id"] == version
        assert cli("quote", str(spec))["estimated_hold_microcredits"] == "630000"
        assert cli("balance", h.project)["available_microcredits"] is None
        assert not query(h, "SELECT * FROM control.workloads")
        assert not query(h, "SELECT * FROM control.reservations")
    finally:
        server.terminate()
        try:
            server.wait(5)
        except subprocess.TimeoutExpired:
            server.kill()
            server.wait(5)
