import json
import socket
import subprocess
import sys
import time
from datetime import UTC, datetime
from pathlib import Path
from uuid import uuid4

import httpx
from conftest import query
from gpu_platform.adapters.postgres.bootstrap import ALICE, TENANT
from gpu_platform.domain.credits import utc_month
from test_credit_corrections import approver
from test_credit_management import rate_body

ROOT = Path(__file__).resolve().parents[1]


def test_credit_cli_separate_http_process_and_enforced_worker(h, tmp_path):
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

    def start_server():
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

    server = start_server()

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

    def wait_ready():
        deadline = time.monotonic() + 10
        while True:
            try:
                if httpx.get(url + "/health/live", timeout=0.25).status_code == 200:
                    break
            except httpx.HTTPError:
                pass
            assert server.poll() is None and time.monotonic() < deadline
            time.sleep(0.05)

    try:
        wait_ready()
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
        for scope, target in [("tenant", TENANT), ("team", h.project), ("project", h.project)]:
            cli(
                "budget",
                "set",
                scope,
                str(target),
                "--limit",
                "2000000",
                "--reason",
                "scope cap",
                "--revision",
                "0",
                "--key",
                "budget-" + scope,
            )
        assert cli("enforcement")["enabled"] is False
        assert (
            cli("enable", "--reason", "test cutover", "--revision", "0", "--key", "enable")[
                "enabled"
            ]
            is True
        )
        token.write_text(h.token)
        assert cli("budget", "show", "principal", str(ALICE))["limit_microcredits"] == "1500000"
        assert cli("rates", "show", h.project)["version_id"] == version
        assert cli("quote", str(spec))["estimated_hold_microcredits"] == "660000"
        assert cli("balance", h.project)["available_microcredits"] is None
        assert not query(h, "SELECT * FROM control.workloads")
        assert not query(h, "SELECT * FROM control.reservations")

        def workload_cli(*args):
            result = subprocess.run(
                [
                    sys.executable,
                    "-m",
                    "gpu_platform_cli.main",
                    "--url",
                    url,
                    "--token-file",
                    str(token),
                    "workload",
                    *args,
                ],
                capture_output=True,
                text=True,
                timeout=15,
                cwd=ROOT,
            )
            assert result.returncode == 0, result.stderr
            return json.loads(result.stdout)

        def worker():
            result = subprocess.run(
                [
                    sys.executable,
                    "-m",
                    "gpu_platform.entrypoints.main",
                    "worker",
                    "--config",
                    str(config),
                    "--once",
                ],
                check=False,
                capture_output=True,
                text=True,
                timeout=15,
                cwd=ROOT,
            )

            assert result.returncode == 0, result.stderr

        job = workload_cli("submit", str(spec), "--key", "enforced-job")
        worker()
        worker()
        assert workload_cli("status", job["workload_id"])["credit_enforced"] is True
        assert cli("balance", h.project)["enforced"] is True
        assert query(h, "SELECT state FROM control.credit_holds")[0]["state"] == "Consuming"
        workload_cli("cancel", job["workload_id"], "--revision", "1", "--key", "stop")
        worker()
        assert query(h, "SELECT state FROM control.credit_holds")[0]["state"] == "Released"
        assert cli("entries", h.project)["items"][0]["kind"] == "Charge"
        approver(h)
        token.write_text(h.operator)
        source = cli("entries", h.project)["items"][0]
        correction_file = tmp_path / "correction.json"
        correction_file.write_text(
            json.dumps(
                {
                    "group_id": source["group_id"],
                    "direction": "Credit",
                    "amount_microcredits": "1",
                    "reason": "CLI financial test",
                    "evidence_ref": "fixture:cli",
                    "evidence_sha256": "a" * 64,
                }
            )
        )
        pending = cli(
            "correction", "request", str(correction_file), "--revision", "0", "--key", "correction"
        )
        server.terminate()
        server.wait(5)
        server = start_server()
        wait_ready()
        assert cli("correction", "show", pending["id"])["state"] == "Pending"
        assert cli("correction", "list", h.project)["items"][0]["id"] == pending["id"]
        token.write_text(h.bob)
        decided = cli(
            "correction",
            "decide",
            pending["id"],
            "--decision",
            "Approved",
            "--reason",
            "separate reviewer",
            "--revision",
            "1",
            "--key",
            "approve",
        )
        assert decided["state"] == "Approved"
        assert (
            cli(
                "correction",
                "decide",
                pending["id"],
                "--decision",
                "Approved",
                "--reason",
                "separate reviewer",
                "--revision",
                "1",
                "--key",
                "approve",
            )
            == decided
        )
        start = utc_month(datetime.now(UTC))[0].isoformat()
        report = cli("period", h.project, "--start", start)
        assert int(report["net_charged_microcredits"]) == int(source["amount_microcredits"]) - 1
        assert len(cli("allocations", h.project, "--start", start)["items"]) == 1
        assert cli("entries", h.project)["items"][0]["kind"] == "CreditAdjustment"
    finally:
        server.terminate()
        try:
            server.wait(5)
        except subprocess.TimeoutExpired:
            server.kill()
            server.wait(5)
