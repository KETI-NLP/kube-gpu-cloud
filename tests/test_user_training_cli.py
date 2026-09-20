"""Training public CLI over a real local HTTP process; no live Kubernetes."""

import json
import socket
import subprocess
import sys
import time

import httpx
import pytest
from gpu_platform.adapters.agent_runtime import RoutedRuntime
from gpu_platform.application.worker import Worker
from gpu_platform_agent.cpu_journal import CpuJournal
from test_user_cpu_execution import drive_user
from test_user_submissions import sql
from test_user_training_execution import training_execution as training_execution
from test_user_training_jobs import training as training


def test_training_cli_register_submit_start_cancel(h, training_execution, tmp_path):
    r = training_execution
    with socket.socket() as listener:
        listener.bind(("127.0.0.1", 0))
        port = listener.getsockname()[1]
    config = tmp_path / "config.json"
    config.write_text(
        json.dumps(
            {
                "profile": "local",
                "database_url": h.dsn,
                "cursor_secret": "user-workload-process-test-at-least-32-bytes",
            }
        )
    )
    token = tmp_path / "actor.token"
    token.write_text(h.operator)
    document = tmp_path / "spec.json"
    document.write_text(json.dumps(r.spec))
    routing = tmp_path / "route.json"
    routing.write_text(json.dumps(r.route))
    url = f"http://127.0.0.1:{port}"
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
                *args,
            ],
            capture_output=True,
            text=True,
            timeout=20,
        )
        assert result.returncode == 0, result.stderr
        return json.loads(result.stdout)

    try:
        with httpx.Client(base_url=url, trust_env=False) as http:
            for _ in range(100):
                try:
                    if http.get("/api/v1/capabilities", headers=h.headers).status_code == 200:
                        break
                except httpx.HTTPError:
                    pass
                time.sleep(0.05)
            else:
                pytest.fail("local API did not start")
        # Same durable registration is exercised through CLI/client transport.
        registered = cli(
            "agent",
            "register",
            str(r.directory),
            "--project",
            h.project,
            "--cluster-uid",
            r.cfg["cluster_uid"],
            "--namespace",
            r.cfg["namespace"],
            "--routing",
            str(routing),
            "--reason",
            "route test fixture",
            "--key",
            r.identity["agent_id"],
        )
        assert registered["runtime"] == "kubernetes-user-training-experimental"
        token.write_text(h.token)
        row = cli("user-workload", "submit", str(document), "--key", "cli-submit")
        assert cli("user-workload", "submit", str(document), "--key", "cli-submit") == row
        active = cli("user-workload", "start", row["id"], "--revision", "1", "--key", "cli-start")
        assert active["execution"]["agent_id"] == r.identity["agent_id"]
        assert (
            cli("user-workload", "start", row["id"], "--revision", "1", "--key", "cli-start")
            == active
        )
        assert cli("user-workload", "status", row["id"])["execution_enabled"]
        progress = cli("user-workload", "progress", row["id"])
        assert progress["aggregation"] == "slowest-rank-phase"
        assert len(progress["ranks"]) == 2 and progress["eta"]["seconds"] is None
        assert not progress["affects_accounting"] and not progress["affects_deadline"]
        stopped = cli(
            "user-workload",
            "cancel",
            row["id"],
            "--revision",
            str(active["revision"]),
            "--reason",
            "done",
            "--key",
            "cli-cancel",
        )
        worker = Worker(h.db.uow, RoutedRuntime(h.db.uow, h.runtime))
        with CpuJournal(r.directory, r.backend, clock=lambda: r.now[0]) as journal:
            done = drive_user(h, worker, journal, r.http, row, "Finished")
        assert stopped["state"] == "ExecutionRequested"
        assert stopped["execution"]["desired"] == "Cancel"
        assert done["execution"]["outcome"] == "Cancelled"
        assert sql(h, "SELECT state,finalized_microcredits FROM control.credit_holds") == [
            ("Released", 0)
        ]
        assert not r.api.objects
    finally:
        server.terminate()
        server.wait(timeout=10)
