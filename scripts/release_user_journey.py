"""Run a bounded API/CLI user journey from one installed release environment.

This is a local packaging acceptance.  It deliberately uses a new PostgreSQL
fixture under /tmp and never claims cluster execution, GPU allocation, or
physical release authority.
"""

import json
import os
import socket
import stat
import subprocess
import tempfile
import time
import urllib.error
import urllib.request
from datetime import UTC, datetime, timedelta
from pathlib import Path

if __package__:
    from scripts.local_postgres import LocalPostgres
else:
    from local_postgres import LocalPostgres

CONTRACT = "gpu-platform-release-user-journey/v1"
EXECUTION_CONTRACT = "gpu-platform-release-accounting-journey/v1"
TENANT = "11111111-1111-4111-8111-111111111110"
PROJECT = "11111111-1111-4111-8111-111111111111"
ALICE = "11111111-1111-4111-8111-111111111112"
POOL = "33333333-3333-4333-8333-333333333333"
RATE_VERSION = "77777777-7777-4777-8777-777777777777"
MAX_OUTPUT = 1024 * 1024
ACCOUNTING_PROBE = r'''import json,sys
import psycopg
with psycopg.connect(sys.argv[1]) as connection:
 row=connection.execute("""SELECT
  (SELECT count(*) FROM control.credit_holds),
  (SELECT count(*) FROM control.ledger)""").fetchone()
print(json.dumps({'credit_holds':row[0],'ledger':row[1]},sort_keys=True))
'''
SETTLEMENT_PROBE = r'''import json,sys
import psycopg
with psycopg.connect(sys.argv[1]) as connection:
 row=connection.execute("""SELECT
  (SELECT count(*) FROM control.credit_holds),
  (SELECT count(*) FROM control.credit_holds WHERE state='Released'),
  (SELECT coalesce(sum(finalized_microcredits),0)::bigint FROM control.credit_holds),
  (SELECT count(*) FROM control.ledger),
  (SELECT count(*) FROM control.credit_postings WHERE kind='Charge'),
  (SELECT coalesce(sum(amount_microcredits),0)::bigint FROM control.credit_postings WHERE kind='Charge'),
  (SELECT count(*) FROM control.reservations WHERE state<>'Released')""").fetchone()
print(json.dumps(dict(zip(
 ['holds','released_holds','finalized_microcredits','ledger_rows','charge_rows','charged_microcredits','active_reservations'],row
)),sort_keys=True))
'''


def _write_private(path: Path, value: bytes) -> None:
    descriptor = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW, 0o600)
    try:
        with os.fdopen(descriptor, "wb", closefd=False) as stream:
            stream.write(value)
            stream.flush()
            os.fsync(stream.fileno())
    finally:
        os.close(descriptor)


def _executable(environment: Path, name: str) -> Path:
    path = environment / "bin" / name
    try:
        resolved = path.resolve(strict=True)
        info = path.stat(follow_symlinks=False)
    except OSError:
        raise ValueError("release journey executable is unavailable") from None
    if (
        not resolved.is_relative_to(environment.resolve())
        or not stat.S_ISREG(info.st_mode)
        or not info.st_mode & 0o111
    ):
        raise ValueError("release journey executable is invalid")
    return path


def _run(command, *, env, expect_success=True):
    try:
        result = subprocess.run(
            [str(item) for item in command],
            stdin=subprocess.DEVNULL,
            capture_output=True,
            env=env,
            timeout=60,
            check=False,
        )
    except (OSError, subprocess.TimeoutExpired):
        raise ValueError("release user journey subprocess failed") from None
    if len(result.stdout) > MAX_OUTPUT or len(result.stderr) > MAX_OUTPUT:
        raise ValueError("release user journey subprocess output exceeded limit")
    if (result.returncode == 0) is not expect_success:
        raise ValueError("release user journey subprocess result changed")
    return result.stdout


def _json_command(command, *, env):
    raw = _run(command, env=env)
    try:
        value = json.loads(raw)
    except (UnicodeDecodeError, json.JSONDecodeError):
        raise ValueError("invalid release user journey response") from None
    if not isinstance(value, dict):
        raise ValueError("invalid release user journey response")
    return value


def _wait_ready(url: str, process: subprocess.Popen) -> None:
    deadline = time.monotonic() + 15
    while time.monotonic() < deadline:
        if process.poll() is not None:
            raise ValueError("release user journey API exited before readiness")
        try:
            with urllib.request.urlopen(url + "/health/live", timeout=0.25) as response:
                if response.status == 200:
                    return
        except (OSError, urllib.error.URLError):
            pass
        time.sleep(0.05)
    raise ValueError("release user journey API readiness timed out")


def _unauthorized_hidden(url: str, token: Path, identity: str) -> bool:
    request = urllib.request.Request(
        url + "/api/v1/user-workloads/" + identity,
        headers={"Authorization": "Bearer " + token.read_text().strip()},
    )
    try:
        urllib.request.urlopen(request, timeout=2)
    except urllib.error.HTTPError as error:
        return error.code == 404
    except OSError:
        return False
    return False


def _policy():
    policy = {
        "contract": "user-workload-policy-v1",
        "project_id": PROJECT,
        "pool_id": POOL,
        "revision": 1,
        "expires_at": (datetime.now(UTC) + timedelta(hours=1)).isoformat(),
        "allowed_adapters": ["container-v1"],
        "allowed_registries": ["ghcr.io"],
        "allowed_architectures": ["amd64"],
        "allowed_gpu_classes": ["nvidia-full"],
        "allowed_network_profiles": ["project-private"],
        "storage_grants": [],
        "secret_grants": [],
        "ceiling": {
            "nodes": 1,
            "gpu": 0,
            "cpu_millicores": 500,
            "memory_bytes": 536870912,
            "max_allocated_seconds": 60,
        },
    }
    return {"policy": policy, "enabled": True, "reason": "installed release journey"}


def _workload():
    return {
        "contract": "user-workload-v1",
        "project_id": PROJECT,
        "network_profile": "project-private",
        "max_allocated_seconds": 30,
        "working_directory": "/workspace",
        "storage_refs": [],
        "kind": "batch",
        "adapter": "container-v1",
        "images": [
            {
                "architecture": "amd64",
                "reference": "ghcr.io/example/release-journey@sha256:" + "a" * 64,
            }
        ],
        "argv": ["python", "-c", "journey-private-argument"],
        "resources": {
            "pool_id": POOL,
            "nodes": 1,
            "gpu_per_node": 0,
            "cpu_millicores_per_node": 250,
            "memory_bytes_per_node": 268435456,
        },
    }


def _rates():
    return {
        "effective_at": "2020-01-01T00:00:00Z",
        "reason": "installed release accounting journey",
        "rates": [
            {
                "tier": "release-journey",
                "resource_class": meter,
                "meter": meter,
                "basis_quantity": "1",
                "basis_ms": "3600000",
                "price_microcredits": "3600000" if meter == "gpu" else "0",
            }
            for meter in ("gpu", "cpu", "memory")
        ],
    }


def _binding():
    return {
        "version_id": RATE_VERSION,
        "tier": "release-journey",
        "classes": {"gpu": "gpu", "cpu": "cpu", "memory": "memory"},
        "cleanup_margin_ms": 30000,
        "reason": "installed release accounting journey",
    }


def _simulated_workload():
    return {
        "project_id": PROJECT,
        "kind": "training",
        "resources": {
            "pool_id": POOL,
            "nodes": 1,
            "gpu_per_node": 1,
            "cpu_millicores_per_node": 250,
            "memory_bytes_per_node": 268435456,
            "sharing": "exclusive",
        },
        "limits": {"max_allocated_ms": 60000},
    }


def _validate(
    published,
    submitted,
    status,
    private_spec,
    preflight,
    cancelled,
    restarted,
    replayed,
    hidden,
):
    identity = submitted.get("id")
    if (
        published.get("revision") != 1
        or not isinstance(identity, str)
        or submitted.get("state") != "AwaitingAdmission"
        or "journey-private-argument" in json.dumps(submitted)
        or status.get("id") != identity
        or status.get("state") != "AwaitingAdmission"
        or private_spec.get("spec", {}).get("argv", [])[-1:] != ["journey-private-argument"]
        or preflight.get("admission_ready") is not False
        or preflight.get("execution_enabled") is not False
        or preflight.get("credit", {}).get("reason") != "Unpriced"
        or cancelled.get("state") != "Cancelled"
        or restarted.get("state") != "Cancelled"
        or replayed.get("id") != identity
        or replayed.get("state") != "AwaitingAdmission"
        or hidden is not True
    ):
        raise ValueError("release user journey contract changed")
    return identity


def _validate_execution(
    published,
    bound,
    granted,
    budgets,
    enabled,
    quote,
    submitted,
    running,
    progress,
    diagnostics,
    restarted,
    cancelled,
    replayed,
    final,
    usage,
    entries,
    balance,
    settlement,
    stable,
):
    workload_id = submitted.get("workload_id")
    charge = settlement.get("charged_microcredits")
    if (
        published.get("state") != "Published"
        or bound.get("revision") != 1
        or granted.get("revision") != 1
        or len(budgets) != 4
        or any(item.get("revision") != 1 for item in budgets)
        or enabled.get("enabled") is not True
        or quote.get("enforced") is not True
        or not isinstance(quote.get("estimated_hold_microcredits"), str)
        or not isinstance(workload_id, str)
        or running.get("id") != workload_id
        or running.get("phase") != "Running"
        or running.get("credit_enforced") is not True
        or progress.get("eta", {}).get("reason") != "missing-report"
        or progress.get("affects_accounting") is not False
        or progress.get("affects_deadline") is not False
        or diagnostics.get("reservation", {}).get("state") != "Bound"
        or diagnostics.get("credit_hold", {}).get("state") != "Consuming"
        or restarted.get("phase") != "Running"
        or cancelled != replayed
        or final.get("phase") != "Finished"
        or final.get("outcome") != "Cancelled"
        or final.get("release_state") != "ReleaseVerified"
        or usage.get("execution_mode") != "fake"
        or int(usage.get("settled_gpu_ms", "0")) <= 0
        or usage.get("reserved_gpu_units") != 0
        or not entries.get("items")
        or entries["items"][0].get("kind") != "Charge"
        or balance.get("held_microcredits") != "0"
        or settlement.get("holds") != 1
        or settlement.get("released_holds") != 1
        or not isinstance(charge, int)
        or charge <= 0
        or settlement.get("finalized_microcredits") != charge
        or settlement.get("charge_rows") != 1
        or settlement.get("ledger_rows", 0) <= 0
        or settlement.get("active_reservations") != 0
        or stable
        != {
            "usage": usage,
            "entries": entries,
            "settlement": settlement,
        }
    ):
        raise ValueError("release accounting journey contract changed")
    return workload_id


def verify_release_user_journey(
    environment,
    root,
    *,
    base_env=None,
    include_execution=False,
    include_recovery=False,
):
    environment = Path(environment).resolve()
    root = Path(root).resolve()
    if include_recovery and not include_execution:
        raise ValueError("populated recovery journey requires execution journey")
    if not root.is_relative_to(Path("/tmp")):
        raise ValueError("release user journey root must be under /tmp")
    root.mkdir(mode=0o700)
    root.chmod(0o700)
    server_command = _executable(environment, "gpu-platform-server")
    cli_command = _executable(environment, "gpuctl")
    installed_python = environment / "bin" / "python"
    try:
        python_info = installed_python.stat()
    except OSError:
        raise ValueError("release journey Python is invalid") from None
    if not stat.S_ISREG(python_info.st_mode) or not python_info.st_mode & 0o111:
        raise ValueError("release journey Python is invalid")
    env = {
        key: value
        for key, value in (base_env or os.environ).items()
        if key not in {"PYTHONHOME", "PYTHONPATH", "VIRTUAL_ENV"}
    }
    postgres_directory = tempfile.TemporaryDirectory(prefix="gpu-platform-journey-pg-", dir="/tmp")
    postgres = LocalPostgres(Path(postgres_directory.name))
    api = None
    try:
        dsn = postgres.start()
        config = root / "config.json"
        _write_private(
            config,
            json.dumps(
                {
                    "profile": "local",
                    "database_url": dsn,
                    "cursor_secret": "release-user-journey-cursor-secret-32-bytes",
                },
                sort_keys=True,
            ).encode(),
        )
        _run([server_command, "init", "--config", config], env=env)
        alice = root / "alice.token"
        bob = root / "bob.token"
        operator = root / "operator.token"
        if any((path.stat().st_mode & 0o077) != 0 for path in (alice, bob, operator)):
            raise ValueError("release user journey credential mode changed")
        policy = root / "policy.json"
        workload = root / "workload.json"
        _write_private(policy, json.dumps(_policy(), sort_keys=True).encode())
        _write_private(workload, json.dumps(_workload(), sort_keys=True).encode())
        with socket.socket() as listener:
            listener.bind(("127.0.0.1", 0))
            port = listener.getsockname()[1]
        url = f"http://127.0.0.1:{port}"

        def start_api():
            process = subprocess.Popen(
                [str(server_command), "api", "--config", str(config), "--port", str(port)],
                stdin=subprocess.DEVNULL,
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
                env=env,
            )
            _wait_ready(url, process)
            return process

        def cli(token, *args):
            return _json_command([cli_command, "--url", url, "--token-file", token, *args], env=env)

        worker_processes = 0

        def worker():
            nonlocal worker_processes
            _run([server_command, "worker", "--config", config, "--once"], env=env)
            worker_processes += 1

        def restart_api():
            nonlocal api
            assert api is not None
            api.terminate()
            api.wait(timeout=10)
            api = start_api()

        api = start_api()
        published = cli(
            operator,
            "user-workload",
            "publish-policy",
            policy,
            "--revision",
            "0",
            "--key",
            "release-policy",
        )
        submitted = cli(alice, "user-workload", "submit", workload, "--key", "release-submit")
        identity = submitted.get("id", "")
        status = cli(alice, "user-workload", "status", identity)
        private_spec = cli(alice, "user-workload", "spec", identity)
        preflight = cli(alice, "user-workload", "preflight", identity)
        hidden = _unauthorized_hidden(url, bob, identity)
        worker()
        cancelled = cli(
            alice,
            "user-workload",
            "cancel",
            identity,
            "--revision",
            "1",
            "--reason",
            "release journey complete",
            "--key",
            "release-cancel",
        )
        _run(
            [
                cli_command,
                "--url",
                url,
                "--token-file",
                alice,
                "user-workload",
                "cancel",
                identity,
                "--revision",
                "1",
                "--reason",
                "stale competing cancel",
                "--key",
                "release-stale-cancel",
            ],
            env=env,
            expect_success=False,
        )
        restart_api()
        restarted = cli(alice, "user-workload", "status", identity)
        replayed = cli(alice, "user-workload", "submit", workload, "--key", "release-submit")
        worker()
        accounting = _json_command([installed_python, "-c", ACCOUNTING_PROBE, dsn], env=env)
        if accounting != {"credit_holds": 0, "ledger": 0}:
            raise ValueError("release user journey unexpectedly changed accounting")
        _validate(
            published,
            submitted,
            status,
            private_spec,
            preflight,
            cancelled,
            restarted,
            replayed,
            hidden,
        )
        result = {
            "contract": CONTRACT,
            "fresh_postgresql_fixture": True,
            "schema_migrated_and_local_identities_bootstrapped": True,
            "installed_api_process_started": True,
            "installed_cli_process_executed": True,
            "installed_worker_restart_cycles": worker_processes,
            "operator_policy_published": True,
            "user_draft_submitted": True,
            "private_spec_authorized": True,
            "cross_project_lookup_hidden": True,
            "preflight_execution_enabled": False,
            "cas_cancelled": True,
            "stale_cas_rejected": True,
            "api_restart_state_verified": True,
            "idempotency_replay_verified": True,
            "live_cluster_contacted": False,
            "gpu_execution_attempted": False,
            "managed_database_contacted": False,
            "accounting_or_credit_mutated": False,
            "pilot_host_accepted": False,
            "release_candidate_accepted": False,
        }
        if include_execution:
            rates = root / "rates.json"
            binding = root / "binding.json"
            simulated = root / "simulated-workload.json"
            _write_private(rates, json.dumps(_rates(), sort_keys=True).encode())
            _write_private(binding, json.dumps(_binding(), sort_keys=True).encode())
            _write_private(simulated, json.dumps(_simulated_workload(), sort_keys=True).encode())
            published_rate = cli(
                operator,
                "credit",
                "rates",
                "publish",
                RATE_VERSION,
                rates,
                "--revision",
                "0",
                "--key",
                "release-rate",
            )
            bound_rate = cli(
                operator,
                "credit",
                "rates",
                "bind",
                PROJECT,
                "training",
                binding,
                "--revision",
                "0",
                "--key",
                "release-binding",
            )
            granted = cli(
                operator,
                "credit",
                "grant",
                PROJECT,
                "--amount",
                "2000000",
                "--source",
                "installed-release-journey",
                "--reason",
                "internal test allowance",
                "--revision",
                "0",
                "--key",
                "release-grant",
            )
            budgets = []
            for scope, target in (
                ("tenant", TENANT),
                ("principal", ALICE),
                ("team", PROJECT),
                ("project", PROJECT),
            ):
                budgets.append(
                    cli(
                        operator,
                        "credit",
                        "budget",
                        "set",
                        scope,
                        target,
                        "--limit",
                        "10000000",
                        "--reason",
                        "installed release journey cap",
                        "--revision",
                        "0",
                        "--key",
                        "release-budget-" + scope,
                    )
                )
            enabled = cli(
                operator,
                "credit",
                "enable",
                "--reason",
                "installed release journey cutover",
                "--revision",
                "0",
                "--key",
                "release-enable",
            )
            guarded_submission = cli(
                alice, "user-workload", "submit", workload, "--key", "release-agent-guard"
            )
            guarded_id = guarded_submission.get("id", "")
            _run(
                [
                    cli_command,
                    "--url",
                    url,
                    "--token-file",
                    alice,
                    "user-workload",
                    "start",
                    guarded_id,
                    "--revision",
                    "1",
                    "--key",
                    "release-agent-guard-start",
                ],
                env=env,
                expect_success=False,
            )
            guarded_status = cli(alice, "user-workload", "status", guarded_id)
            if (
                guarded_status.get("state") != "AwaitingAdmission"
                or guarded_status.get("execution_enabled") is not False
                or guarded_status.get("reservation_active") is not False
            ):
                raise ValueError("registered agent guard changed")
            quote = cli(alice, "credit", "quote", simulated)
            submitted_execution = cli(
                alice, "workload", "submit", simulated, "--key", "release-execution"
            )
            worker()
            worker()
            workload_id = submitted_execution.get("workload_id", "")
            running = cli(alice, "workload", "status", workload_id)
            progress = cli(alice, "workload", "progress", workload_id)
            diagnostics = cli(alice, "workload", "diagnostics", workload_id)
            restart_api()
            restarted_execution = cli(alice, "workload", "status", workload_id)
            time.sleep(0.02)
            cancelled_execution = cli(
                alice,
                "workload",
                "cancel",
                workload_id,
                "--revision",
                "1",
                "--reason",
                "installed release journey complete",
                "--key",
                "release-execution-cancel",
            )
            replayed_execution = cli(
                alice,
                "workload",
                "cancel",
                workload_id,
                "--revision",
                "1",
                "--reason",
                "installed release journey complete",
                "--key",
                "release-execution-cancel",
            )
            final_execution = None
            for _ in range(4):
                worker()
                final_execution = cli(alice, "workload", "status", workload_id)
                if final_execution.get("release_state") == "ReleaseVerified":
                    break
            assert final_execution is not None
            usage = cli(alice, "usage", PROJECT)
            entries = cli(alice, "credit", "entries", PROJECT)
            balance = cli(alice, "credit", "balance", PROJECT)
            settlement = _json_command([installed_python, "-c", SETTLEMENT_PROBE, dsn], env=env)
            worker()
            stable = {
                "usage": cli(alice, "usage", PROJECT),
                "entries": cli(alice, "credit", "entries", PROJECT),
                "settlement": _json_command(
                    [installed_python, "-c", SETTLEMENT_PROBE, dsn], env=env
                ),
            }
            _validate_execution(
                published_rate,
                bound_rate,
                granted,
                budgets,
                enabled,
                quote,
                submitted_execution,
                running,
                progress,
                diagnostics,
                restarted_execution,
                cancelled_execution,
                replayed_execution,
                final_execution,
                usage,
                entries,
                balance,
                settlement,
                stable,
            )
            result = {
                **result,
                "contract": EXECUTION_CONTRACT,
                "installed_worker_restart_cycles": worker_processes,
                "accounting_or_credit_mutated": True,
                "fixture_accounting_mutated": True,
                "production_accounting_mutated": False,
                "accounting_journey": {
                    "operator_rates_grant_budgets_enabled": True,
                    "registered_agent_required_guard": True,
                    "read_only_quote": True,
                    "simulated_runtime_explicit": True,
                    "durable_running_state_after_api_restart": True,
                    "progress_eta_reason": "missing-report",
                    "progress_affects_accounting": False,
                    "progress_affects_deadline": False,
                    "credit_hold_consumed_and_released": True,
                    "central_ledger_settled": True,
                    "cancel_idempotency_replayed": True,
                    "post_settlement_worker_replay_stable": True,
                    "live_user_program_executed": False,
                    "live_cluster_contacted": False,
                    "gpu_execution_attempted": False,
                },
            }
        if include_recovery:
            if __package__:
                from scripts.release_populated_recovery_journey import (
                    CONTRACT as POPULATED_RECOVERY_CONTRACT,
                )
                from scripts.release_populated_recovery_journey import (
                    verify_release_populated_recovery_journey,
                )
            else:
                from release_populated_recovery_journey import (
                    CONTRACT as POPULATED_RECOVERY_CONTRACT,
                )
                from release_populated_recovery_journey import (
                    verify_release_populated_recovery_journey,
                )

            source_credential = root / "populated-recovery-source.dsn"
            _write_private(source_credential, dsn.encode())
            recovery = verify_release_populated_recovery_journey(
                environment=environment,
                root=root / "populated-recovery",
                env=env,
                source_credential=source_credential,
                postgres_bin=postgres.bin,
                source_socket=postgres.socket,
            )
            result = {
                **result,
                "contract": POPULATED_RECOVERY_CONTRACT,
                "populated_recovery_journey": recovery,
            }
        return result
    finally:
        if api is not None and api.poll() is None:
            api.terminate()
            try:
                api.wait(timeout=10)
            except subprocess.TimeoutExpired:
                api.kill()
                api.wait(timeout=5)
        try:
            postgres.stop()
        except (OSError, subprocess.CalledProcessError):
            pass
        postgres_directory.cleanup()
