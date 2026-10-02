import json
import socket
import ssl
import subprocess
import sys
import time
from pathlib import Path

import httpx
import psycopg
import pytest
from cli_tls_helpers import tls_files
from gpu_platform.entrypoints.restore_database_audit import _table_state
from psycopg.rows import dict_row

ROOT = Path(__file__).resolve().parents[1]


@pytest.mark.parametrize(
    ("use_agent", "use_tls"),
    [(False, False), (True, False), (False, True), (True, True)],
    ids=["embedded", "separate-agent", "tls-embedded", "tls-separate-agent"],
)
def test_cli_real_http_and_separate_worker_process(h, tmp_path, use_agent, use_tls):
    with socket.socket() as listener:
        listener.bind(("127.0.0.1", 0))
        port = listener.getsockname()[1]
    config = tmp_path / "config.json"
    url = f"{'https' if use_tls else 'http'}://127.0.0.1:{port}"
    settings = {
        "profile": "local",
        "database_url": h.dsn,
        "cursor_secret": "test-process-key-with-at-least-32-characters",
    }
    ca_file = tmp_path / "client-ca.pem"
    initial_tls = tls_files(tmp_path / "initial-tls") if use_tls else None
    if initial_tls:
        settings["gateway_tls"] = {"origin": url, **initial_tls}
        ca_file.write_bytes(Path(initial_tls["ca_file"]).read_bytes())
        ca_file.chmod(0o600)
    config.write_text(json.dumps(settings))
    token = tmp_path / "alice.token"
    token.write_text(h.token)
    spec = tmp_path / "workload.json"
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

    def stop_server(process):
        process.terminate()
        try:
            process.wait(timeout=5)
        except subprocess.TimeoutExpired:
            process.kill()
            process.wait(timeout=5)

    server = start_server()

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
                *(["--ca-file", str(ca_file)] if use_tls else []),
                *args,
            ],
            capture_output=True,
            text=True,
            timeout=15,
            cwd=ROOT,
        )
        assert h.token not in result.stdout + result.stderr
        assert h.operator not in result.stdout + result.stderr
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
                *(["--ca-file", str(ca_file)] if use_tls else []),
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
        verify = ssl.create_default_context(cafile=str(ca_file)) if use_tls else True
        with httpx.Client(timeout=0.25, verify=verify, trust_env=False) as http:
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
        if use_tls:
            # Restart the same official API against the same new /tmp database.
            # Trust replacement is local fixture work, not pilot CA acceptance.
            replacement_tls = tls_files(tmp_path / "replacement-tls")
            with psycopg.connect(h.dsn, autocommit=True, row_factory=dict_row) as conn:
                before_restart = _table_state(conn)
            before_usage = cli("usage", h.project)
            stop_server(server)
            settings["gateway_tls"] = {"origin": url, **replacement_tls}
            config.write_text(json.dumps(settings))
            server = start_server()
            deadline = time.monotonic() + 10
            with httpx.Client(
                timeout=0.25,
                verify=ssl.create_default_context(cafile=replacement_tls["ca_file"]),
                trust_env=False,
            ) as http:
                while True:
                    try:
                        if http.get(url + "/health/ready").status_code == 200:
                            break
                    except httpx.HTTPError:
                        pass
                    assert server.poll() is None and time.monotonic() < deadline
                    time.sleep(0.05)
            cli("whoami", expected=5)  # Old trust cannot authenticate the new endpoint.
            pending_ca = tmp_path / "pending-client-ca.pem"
            pending_ca.write_bytes(Path(replacement_tls["ca_file"]).read_bytes())
            pending_ca.chmod(0o600)
            pending_ca.replace(ca_file)
            for _ in range(2):
                assert cli("whoami")["id"] == alice["id"]
                settled = cli("workload", "status", item["workload_id"])
                assert settled["release_state"] == "ReleaseVerified"
                assert cli("usage", h.project) == before_usage
                assert int(before_usage["settled_gpu_ms"]) > 0
            with psycopg.connect(h.dsn, autocommit=True, row_factory=dict_row) as conn:
                assert _table_state(conn) == before_restart
    finally:
        stop_server(server)
