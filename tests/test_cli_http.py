import json
import socket
import subprocess
import sys
import time
from pathlib import Path

import httpx
import pytest

ROOT = Path(__file__).resolve().parents[1]


@pytest.mark.parametrize("use_agent", [False, True], ids=["embedded", "separate-agent"])
def test_cli_real_http_and_separate_worker_process(h, tmp_path, use_agent):
    with socket.socket() as listener:
        listener.bind(("127.0.0.1", 0))
        port = listener.getsockname()[1]
    config = tmp_path / "config.json"
    config.write_text(
        json.dumps(
            {
                "profile": "local",
                "database_url": h.dsn,
                "cursor_secret": "test-process-key-with-at-least-32-characters",
            }
        )
    )
    token = tmp_path / "alice.token"
    token.write_text(h.token)
    spec = tmp_path / "workload.json"
    spec.write_text(json.dumps({"project_id": h.project}))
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
        cwd=ROOT,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
    )

    def cli(*args, expected=0):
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
            timeout=15,
            cwd=ROOT,
        )
        assert result.returncode == expected, result.stderr
        return json.loads(result.stdout) if result.stdout else None

    agent_dir = tmp_path / "agent"

    def agent(command):
        return subprocess.run(
            [
                sys.executable,
                "-m",
                "gpu_platform_agent.main",
                command,
                "--directory",
                str(agent_dir),
                "--url",
                url,
                "--once",
            ],
            check=True,
            capture_output=True,
            text=True,
            timeout=10,
            cwd=ROOT,
        )

    def tick():
        for _ in range(4 if use_agent else 1):
            subprocess.run(
                [
                    sys.executable,
                    "-m",
                    "gpu_platform.entrypoints.main",
                    "worker",
                    "--config",
                    str(config),
                    "--once",
                ],
                check=True,
                timeout=10,
                cwd=ROOT,
            )
            if use_agent:
                agent("run")  # Every tick restarts the independent agent from its journal.
                time.sleep(0.26)  # Outbox's awaiting-observation defer, not a retry failure.

    try:
        deadline = time.monotonic() + 10
        with httpx.Client(timeout=0.25) as http:
            while True:
                try:
                    if http.get(url + "/health/live").status_code == 200:
                        break
                except httpx.HTTPError:
                    pass
                assert server.poll() is None and time.monotonic() < deadline
                time.sleep(0.05)
        assert cli("capabilities")["gpu_execution"] is False
        inference = cli("serving", "validate", str(spec))
        assert inference["state"] == "PlannedNotAdmitted"
        assert not inference["reservation_created"] and inference["credit_quote"] is None
        serving_spec = tmp_path / "serving.json"
        serving_spec.write_text(
            json.dumps(
                {
                    "project_id": h.project,
                    "name": "cli inference",
                    "pool_id": "33333333-3333-4333-8333-333333333333",
                }
            )
        )
        draft = cli("serving", "create-draft", str(serving_spec), "--key", "serving-cli")
        assert draft["state"] == "Draft"
        assert cli("serving", "get", draft["id"]) == draft
        assert cli("serving", "list", h.project)["items"] == [draft]
        preview = cli("serving", "preflight", draft["id"])
        assert not preview["admission_ready"] and not preview["reservation_created"]
        stopped = cli(
            "serving",
            "stop",
            draft["id"],
            "--revision",
            "1",
            "--reason",
            "cli test complete",
            "--key",
            "serving-stop",
        )
        assert stopped["state"] == "Stopped" and stopped["revision"] == 2
        quotas = cli("quota", "show", h.project)["items"]
        bucket = next(q for q in quotas if q["scope_type"] == "project")
        token.write_text(h.operator)
        changed = cli(
            "quota",
            "set",
            bucket["id"],
            "--project",
            h.project,
            "--gpu",
            "2",
            "--cpu",
            "32000",
            "--memory",
            "68719476736",
            "--max-elapsed-ms",
            "3600000",
            "--revision",
            "1",
            "--key",
            "cli-policy",
            "--reason",
            "integration test",
        )
        assert changed["revision"] == 2
        people = cli("principal", "list")["items"]
        alice = next(p for p in people if p["subject"] == "alice")
        assert cli("principal", "show", alice["id"])["revision"] == 1
        assert cli("membership", "list", h.project)["items"]
        grant = cli(
            "membership",
            "set",
            h.project,
            alice["id"],
            "--active",
            "--role",
            "manager",
            "--revision",
            "1",
            "--key",
            "cli-membership",
            "--reason",
            "project operator",
        )
        assert grant["revision"] == 2
        if use_agent:
            identity = json.loads(agent("init").stdout)
            registered = cli(
                "agent",
                "register",
                str(agent_dir),
                "--project",
                h.project,
                "--cluster-uid",
                "local-process-simulator",
                "--namespace",
                "process-test",
                "--key",
                "agent-register",
                "--reason",
                "process integration",
            )
            assert registered["id"] == identity["agent_id"]
            assert cli("agent", "show", registered["id"])["ack_seq"] == 0
        token.write_text(h.token)
        item = cli("workload", "submit", str(spec), "--key", "cli-1")
        assert cli("workload", "submit", str(spec), "--key", "cli-1") == item
        tick()
        assert (
            cli("operation", "wait", item["operation_id"], "--timeout", "2")["state"] == "Succeeded"
        )
        tick()  # Automatic admission and Authorize in a separate process.
        assert cli("workload", "status", item["workload_id"])["phase"] == "Running"
        assert cli("usage", h.project)["reserved_gpu_units"] == 1
        assert (
            cli("workload", "diagnostics", item["workload_id"])["reservation"]["state"] == "Bound"
        )
        assert "runtime.authorize" in {
            e["action"] for e in cli("workload", "events", item["workload_id"])["items"]
        }
        assert cli("audit", "list", "--project", h.project)["items"]
        cancel = cli(
            "workload", "cancel", item["workload_id"], "--revision", "1", "--key", "cli-cancel"
        )
        cli("operation", "wait", cancel["operation_id"], "--timeout", "0", expected=6)
        tick()
        assert cli("workload", "status", item["workload_id"])["release_state"] == "ReleaseVerified"
        assert int(cli("usage", h.project)["settled_gpu_ms"]) > 0
        cli(
            "workload",
            "cancel",
            item["workload_id"],
            "--revision",
            "1",
            "--key",
            "new-cancel",
            expected=4,
        )
        token.write_text(h.operator)
        disabled = cli(
            "principal",
            "set",
            alice["id"],
            "--disabled",
            "--no-policy-admin",
            "--revision",
            "1",
            "--key",
            "cli-disable",
            "--reason",
            "access test",
        )
        assert disabled["revision"] == 2
        token.write_text(h.token)
        cli("whoami", expected=3)
        token.write_text(h.operator)
        assert (
            cli(
                "principal",
                "set",
                alice["id"],
                "--enabled",
                "--no-policy-admin",
                "--revision",
                "2",
                "--key",
                "cli-restore",
                "--reason",
                "restore access",
            )["revision"]
            == 3
        )
        assert "principal.update" in {e["action"] for e in cli("audit", "list")["items"]}
        token.write_text(h.token)
        assert cli("whoami")["id"] == alice["id"]
    finally:
        server.terminate()
        try:
            server.wait(timeout=5)
        except subprocess.TimeoutExpired:
            server.kill()
            server.wait(timeout=5)
