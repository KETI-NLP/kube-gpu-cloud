"""Installed isolated-host materialization, process reconcile and health journey.

The target is a private /tmp filesystem fixture.  Product host/service/health
contracts are loaded by the supplied installed Python.  The local manager starts
real installed processes from materialized unit and credential bytes, but it is
not systemd and does not claim real host account enforcement.
"""

import argparse
import hashlib
import json
import os
import re
import shlex
import subprocess
import time
from pathlib import Path
from uuid import uuid4

if __package__:
    from scripts.release_pilot_database_journey import _json_command, _write
else:
    from release_pilot_database_journey import _json_command, _write

CONTRACT = "gpu-platform-release-pilot-host-journey/v1"
UNITS = (
    "gpu-platform-api.service",
    "gpu-platform-worker.service",
    "gpu-platform-user-serving-worker.service",
    "gpu-platform-serving-scope-worker.service",
)
MAX_UNIT = 64 * 1024
MAX_PRIVATE = 1024 * 1024
SAFE_ERROR = re.compile(r"[A-Za-z][A-Za-z0-9 -]{0,119}")


def _private_replace(path: Path, raw: bytes, mode: int = 0o600):
    path.parent.mkdir(parents=True, exist_ok=True, mode=0o700)
    temporary = path.with_name(f".{path.name}.{uuid4().hex}.tmp")
    descriptor = os.open(
        temporary,
        os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW,
        mode,
    )
    try:
        os.fchmod(descriptor, mode)
        with os.fdopen(descriptor, "wb", closefd=False) as stream:
            stream.write(raw)
            stream.flush()
            os.fsync(stream.fileno())
    finally:
        os.close(descriptor)
    os.replace(temporary, path)


def _bounded(path: Path, maximum: int, *, private: bool):
    info = path.lstat()
    if not path.is_file() or path.is_symlink() or info.st_size > maximum:
        raise ValueError("invalid isolated host journey file")
    if private and info.st_mode & 0o077:
        raise ValueError("private isolated host journey file required")
    return path.read_bytes()


def _replace_runtime_paths(value, unit: str, runtime: Path):
    prefix = f"/run/credentials/{unit}/"
    if isinstance(value, str) and value.startswith(prefix):
        name = value.removeprefix(prefix)
        if not name or "/" in name or name in {".", ".."}:
            raise ValueError("invalid systemd credential target")
        return str(runtime / name)
    if isinstance(value, list):
        return [_replace_runtime_paths(item, unit, runtime) for item in value]
    if isinstance(value, dict):
        return {key: _replace_runtime_paths(item, unit, runtime) for key, item in value.items()}
    return value


class IsolatedProcessManager:
    """Small service-manager adapter backed by real installed subprocesses."""

    def __init__(self, target_root: Path, environment: dict[str, str], failure_type):
        self.root = target_root
        self.environment = environment
        self.failure_type = failure_type
        self.runtime_root = target_root / "var/lib/gpu-platform/isolated-runtime"
        self.runtime_root.mkdir(mode=0o700)
        self.enabled = {unit: False for unit in UNITS}
        self.processes: dict[str, subprocess.Popen] = {}
        self.specs: dict[str, dict] = {}
        self.fail_unit: str | None = None
        self.failure_injected = False
        self.starts = 0
        self.preflights = 0
        self.calls = 0

    def _unit(self, unit: str):
        if unit not in UNITS:
            raise self.failure_type("isolated-unit-invalid")
        raw = _bounded(
            self.root / "etc/systemd/system" / unit,
            MAX_UNIT,
            private=False,
        )
        try:
            lines = raw.decode("utf-8").splitlines()
        except UnicodeDecodeError:
            raise self.failure_type("isolated-unit-invalid") from None
        loads = {}
        user = None
        preflight = None
        start = None
        for line in lines:
            if line.startswith("User="):
                user = line.removeprefix("User=")
            elif line.startswith("LoadCredential="):
                target, separator, source = line.removeprefix("LoadCredential=").partition(":")
                if (
                    not separator
                    or not target
                    or not source
                    or "/" in target
                    or "/" in source
                    or target in loads
                ):
                    raise self.failure_type("isolated-unit-invalid")
                loads[target] = source
            elif line.startswith("ExecStartPre="):
                preflight = shlex.split(line.removeprefix("ExecStartPre="))
            elif line.startswith("ExecStart="):
                start = shlex.split(line.removeprefix("ExecStart="))
        if not user or not loads or preflight is None or start is None:
            raise self.failure_type("isolated-unit-incomplete")
        if (
            len(preflight) != 6
            or preflight[1:3] != ["preflight", "--config"]
            or preflight[4] != "--process"
            or len(start) != 4
            or start[2] != "--config"
            or preflight[5] != start[1]
            or preflight[3] != start[3]
        ):
            raise self.failure_type("isolated-unit-command-invalid")
        return {
            "raw": raw,
            "loads": loads,
            "user": user,
            "preflight": preflight,
            "start": start,
        }

    def _prepare(self, unit: str, spec: dict):
        runtime = self.runtime_root / unit
        runtime.mkdir(mode=0o700, exist_ok=True)
        for target, source in spec["loads"].items():
            raw = _bounded(
                self.root / "etc/credstore" / source,
                MAX_PRIVATE,
                private=True,
            )
            _private_replace(runtime / target, raw)
        for target in spec["loads"]:
            path = runtime / target
            try:
                document = json.loads(path.read_bytes())
            except (UnicodeDecodeError, json.JSONDecodeError):
                continue
            projected_document = _replace_runtime_paths(document, unit, runtime)
            if projected_document != document:
                _private_replace(
                    path,
                    json.dumps(
                        projected_document,
                        sort_keys=True,
                        separators=(",", ":"),
                    ).encode()
                    + b"\n",
                )
        config_path = runtime / "pilot-config"
        if "pilot-config" not in spec["loads"]:
            raise self.failure_type("isolated-config-credential-missing")
        try:
            value = json.loads(config_path.read_bytes())
        except (UnicodeDecodeError, json.JSONDecodeError):
            raise self.failure_type("isolated-config-invalid") from None
        projected = _replace_runtime_paths(value, unit, runtime)
        runtime_config = runtime / "pilot-config.runtime.json"
        _private_replace(
            runtime_config,
            json.dumps(projected, sort_keys=True, separators=(",", ":")).encode() + b"\n",
        )
        preflight = list(spec["preflight"])
        start = list(spec["start"])
        preflight[3] = str(runtime_config)
        start[3] = str(runtime_config)
        return preflight, start

    def stop(self, unit: str):
        self.calls += 1
        process = self.processes.pop(unit, None)
        if process is None or process.poll() is not None:
            return
        process.terminate()
        try:
            process.wait(timeout=10)
        except subprocess.TimeoutExpired:
            process.kill()
            process.wait(timeout=5)

    def daemon_reload(self):
        self.calls += 1
        self.specs = {unit: self._unit(unit) for unit in UNITS}

    def enable(self, unit: str):
        self.calls += 1
        if unit not in self.enabled:
            raise self.failure_type("isolated-unit-invalid")
        self.enabled[unit] = True

    def disable(self, unit: str):
        self.calls += 1
        if unit not in self.enabled:
            raise self.failure_type("isolated-unit-invalid")
        self.enabled[unit] = False

    def start(self, unit: str):
        self.calls += 1
        if self.fail_unit == unit and not self.failure_injected:
            self.failure_injected = True
            raise self.failure_type("isolated-start-failed")
        spec = self.specs.get(unit)
        if spec is None or not self.enabled.get(unit):
            raise self.failure_type("isolated-unit-not-loaded")
        preflight, start = self._prepare(unit, spec)
        try:
            checked = subprocess.run(
                preflight,
                stdin=subprocess.DEVNULL,
                capture_output=True,
                env=self.environment,
                timeout=30,
                check=False,
            )
        except (OSError, subprocess.SubprocessError):
            raise self.failure_type("isolated-preflight-failed") from None
        if checked.returncode != 0 or len(checked.stdout + checked.stderr) > MAX_PRIVATE:
            raise self.failure_type("isolated-preflight-failed")
        try:
            process = subprocess.Popen(
                start,
                stdin=subprocess.DEVNULL,
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
                env=self.environment,
            )
        except OSError:
            raise self.failure_type("isolated-start-failed") from None
        self.processes[unit] = process
        self.preflights += 1
        self.starts += 1
        time.sleep(0.15)
        if process.poll() is not None:
            raise self.failure_type("isolated-process-exited")

    def inspect(self, unit: str):
        self.calls += 1
        process = self.processes.get(unit)
        active = process is not None and process.poll() is None
        raw = _bounded(
            self.root / "etc/systemd/system" / unit,
            MAX_UNIT,
            private=False,
        )
        return {
            "unit": unit,
            "enabled": self.enabled.get(unit, False),
            "load_state": "loaded",
            "active_state": "active" if active else "inactive",
            "sub_state": "running" if active else "dead",
            "result": "success" if active else "exit-code",
            "exec_main_status": 0 if active else 1,
            "fragment_sha256": hashlib.sha256(raw).hexdigest(),
        }

    def close(self):
        for unit in reversed(UNITS):
            self.stop(unit)


class RetryingPinnedProbe:
    """Composition wrapper keeps the product real-host type gate explicit."""

    def __init__(self, delegate, failure_type):
        self.delegate = delegate
        self.failure_type = failure_type
        self.successful_probes = 0

    def probe(self, path: str, expected: dict):
        last = None
        for _ in range(80):
            try:
                result = self.delegate.probe(path, expected)
                self.successful_probes += 1
                return result
            except self.failure_type as error:
                last = error
            time.sleep(0.1)
        assert last is not None
        raise last


def _installed_helper(args):
    from gpu_platform.entrypoints.deployment import SERVICE_COMMANDS
    from gpu_platform.entrypoints.deployment_config import load
    from gpu_platform.entrypoints.deployment_health import (
        APIHealthFailure,
        PinnedTLSAPIHealthProbe,
        accept_api_health,
        api_health_acceptance_plan,
        api_health_status,
    )
    from gpu_platform.entrypoints.deployment_host import (
        apply_host_release,
        host_install_plan,
        host_install_status,
        initialize_host_install_root,
    )
    from gpu_platform.entrypoints.deployment_services import (
        ServiceManagerFailure,
        host_service_status,
        reconcile_host_services,
        service_reconcile_plan,
    )

    if tuple(SERVICE_COMMANDS) != UNITS:
        raise ValueError("installed service unit set changed")
    root = args.target_root.resolve()
    if not root.is_relative_to(Path("/tmp")):
        raise ValueError("isolated host root must be under /tmp")
    first_manifest = json.loads((args.first_bundle / "bundle.json").read_bytes())
    plan = host_install_plan(args.first_bundle, args.first_sha256, root)
    initialized = initialize_host_install_root(
        root,
        first_manifest["deployment_id"],
        execute=True,
    )
    first_operation = str(uuid4())
    first = apply_host_release(
        root,
        args.first_bundle,
        args.first_sha256,
        None,
        first_operation,
        execute=True,
    )
    first_replay = apply_host_release(
        root,
        args.first_bundle,
        args.first_sha256,
        None,
        first_operation,
        execute=True,
    )
    manager = IsolatedProcessManager(root, dict(os.environ), ServiceManagerFailure)
    health_acceptances = 0
    service_cycles = 0
    stale_cas_rejected = False
    failure_status = None
    rollback_apply = None
    rollback_apply_replay = None
    final_health = None
    try:
        service_plan = service_reconcile_plan(root)
        service_operation = str(uuid4())
        service = reconcile_host_services(
            root,
            None,
            service_operation,
            manager,
            execute=True,
        )
        service_cycles += 1
        before_replay = manager.calls
        service_replay = reconcile_host_services(
            root,
            None,
            service_operation,
            manager,
            execute=True,
        )
        service_replay_no_contact = manager.calls == before_replay
        try:
            reconcile_host_services(
                root,
                None,
                str(uuid4()),
                manager,
                execute=True,
            )
        except ValueError as error:
            stale_cas_rejected = str(error) == "service reconcile current compare-and-swap failed"
        checked = load(args.config, "api")
        probe = RetryingPinnedProbe(PinnedTLSAPIHealthProbe(checked), APIHealthFailure)
        health_plan = api_health_acceptance_plan(root, args.config)
        health_operation = str(uuid4())
        health = accept_api_health(
            root,
            args.config,
            None,
            health_operation,
            probe,
            execute=True,
        )
        health_acceptances += 1
        health_replay = accept_api_health(
            root,
            args.config,
            None,
            health_operation,
            probe,
            execute=True,
        )
        restarted = reconcile_host_services(
            root,
            args.first_sha256,
            str(uuid4()),
            manager,
            execute=True,
        )
        service_cycles += 1
        restarted_health = accept_api_health(
            root,
            args.config,
            None,
            str(uuid4()),
            probe,
            execute=True,
        )
        health_acceptances += 1
        second = apply_host_release(
            root,
            args.second_bundle,
            args.second_sha256,
            args.first_sha256,
            str(uuid4()),
            execute=True,
        )
        manager.fail_unit = "gpu-platform-user-serving-worker.service"
        try:
            reconcile_host_services(
                root,
                args.first_sha256,
                str(uuid4()),
                manager,
                execute=True,
            )
        except ServiceManagerFailure as error:
            if str(error) != "isolated-start-failed":
                raise
        failure_status = host_service_status(root)
        manager.fail_unit = None
        rollback_operation = str(uuid4())
        rollback_apply = apply_host_release(
            root,
            args.first_bundle,
            args.first_sha256,
            args.second_sha256,
            rollback_operation,
            execute=True,
        )
        rollback_apply_replay = apply_host_release(
            root,
            args.first_bundle,
            args.first_sha256,
            args.second_sha256,
            rollback_operation,
            execute=True,
        )
        rollback_service = reconcile_host_services(
            root,
            None,
            str(uuid4()),
            manager,
            execute=True,
        )
        service_cycles += 1
        final_health = accept_api_health(
            root,
            args.config,
            None,
            str(uuid4()),
            probe,
            execute=True,
        )
        health_acceptances += 1
        host_status = host_install_status(root)
        service_status = host_service_status(root)
        health_status = api_health_status(root, args.config)
        return {
            "contract": CONTRACT,
            "host_plan_accounts": len(plan["accounts"]),
            "host_plan_ready": plan["materialization_ready"],
            "host_root_initialized": initialized["event_count"] == 1,
            "accounts_resolved": first["accounts_resolved"],
            "units_materialized": first["units_materialized"],
            "credentials_materialized": first["credentials_materialized"],
            "host_apply_replay": first_replay.get("replay") is True,
            "service_plan_read_only": service_plan["service_manager_contacted"] is False,
            "service_manager_adapter_contacted": service["service_manager_contacted"],
            "service_reconcile_replay": service_replay.get("replay") is True,
            "service_replay_no_manager_contact": service_replay_no_contact,
            "stale_service_cas_rejected": stale_cas_rejected,
            "successful_service_cycles": service_cycles,
            "actual_process_starts": manager.starts,
            "actual_process_preflights": manager.preflights,
            "health_plan_read_only": health_plan["network_contacted"] is False,
            "health_acceptances": health_acceptances,
            "health_replay": health_replay.get("replay") is True,
            "initial_api_readiness": health["api_readiness_validated"],
            "restart_api_readiness": restarted_health["api_readiness_validated"],
            "restart_service_process_health": restarted["process_health_validated"],
            "candidate_bundle_distinct": second["bundle_sha256"] != first["bundle_sha256"],
            "partial_upgrade_failure_recorded": bool(
                failure_status
                and failure_status["failed_reconcile"]
                and failure_status["rollback_required"]
                and failure_status["current_running_bundle_sha256"] is None
                and failure_status["last_known_healthy_bundle_sha256"] == args.first_sha256
            ),
            "reviewed_bundle_rollback_applied": bool(
                rollback_apply and rollback_apply["bundle_sha256"] == args.first_sha256
            ),
            "rollback_apply_replay": bool(
                rollback_apply_replay and rollback_apply_replay.get("replay") is True
            ),
            "rollback_service_process_health": rollback_service["process_health_validated"],
            "rollback_api_readiness": bool(
                final_health and final_health["api_readiness_validated"]
            ),
            "final_host_bundle_current": host_status["current_bundle_sha256"] == args.first_sha256,
            "final_service_bundle_current": service_status["current_running_bundle_sha256"]
            == args.first_sha256,
            "final_health_current": health_status["api_readiness_validated"],
            "actual_tls_health_probes": probe.successful_probes,
            "systemd_contacted": False,
            "host_accounts_created": False,
            "process_user_identity_enforced": False,
            "managed_database_contacted": False,
            "cluster_contacted": False,
            "gpu_execution_attempted": False,
            "pilot_host_accepted": False,
        }
    finally:
        manager.close()


def _host_root(root: Path, accounts: list[str]):
    target = root / "isolated-host-root"
    target.mkdir(mode=0o700)
    (target / "etc/systemd/system").mkdir(parents=True, mode=0o755)
    (target / "etc/credstore").mkdir(mode=0o700)
    (target / "var/lib/gpu-platform").mkdir(parents=True, mode=0o700)
    passwd = []
    groups = []
    for index, account in enumerate(accounts, 1):
        uid = 3100 + index
        gid = 4100 + index
        passwd.append(f"{account}:x:{uid}:{gid}::/nonexistent:/usr/sbin/nologin")
        groups.append(f"{account}:x:{gid}:")
    _write(target / "etc/passwd", "\n".join(passwd) + "\n", 0o644)
    _write(target / "etc/group", "\n".join(groups) + "\n", 0o644)
    return target


def _validate_host(result: dict, external_contacts: int):
    if (
        result.get("contract") != CONTRACT
        or result.get("host_plan_accounts") != 4
        or result.get("host_plan_ready") is not True
        or result.get("host_root_initialized") is not True
        or result.get("accounts_resolved") is not True
        or result.get("units_materialized") is not True
        or result.get("credentials_materialized") is not True
        or result.get("host_apply_replay") is not True
        or result.get("service_plan_read_only") is not True
        or result.get("service_manager_adapter_contacted") is not True
        or result.get("service_reconcile_replay") is not True
        or result.get("service_replay_no_manager_contact") is not True
        or result.get("stale_service_cas_rejected") is not True
        or result.get("successful_service_cycles") != 3
        or result.get("actual_process_starts", 0) < 12
        or result.get("actual_process_preflights") != result.get("actual_process_starts")
        or result.get("health_plan_read_only") is not True
        or result.get("health_acceptances") != 3
        or result.get("health_replay") is not True
        or result.get("initial_api_readiness") is not True
        or result.get("restart_api_readiness") is not True
        or result.get("restart_service_process_health") is not True
        or result.get("candidate_bundle_distinct") is not True
        or result.get("partial_upgrade_failure_recorded") is not True
        or result.get("reviewed_bundle_rollback_applied") is not True
        or result.get("rollback_apply_replay") is not True
        or result.get("rollback_service_process_health") is not True
        or result.get("rollback_api_readiness") is not True
        or result.get("final_host_bundle_current") is not True
        or result.get("final_service_bundle_current") is not True
        or result.get("final_health_current") is not True
        or result.get("actual_tls_health_probes", 0) < 6
        or result.get("systemd_contacted") is not False
        or result.get("host_accounts_created") is not False
        or result.get("process_user_identity_enforced") is not False
        or result.get("managed_database_contacted") is not False
        or result.get("cluster_contacted") is not False
        or result.get("gpu_execution_attempted") is not False
        or result.get("pilot_host_accepted") is not False
        or external_contacts != 0
    ):
        raise ValueError("installed pilot host journey contract changed")


def verify_release_pilot_host_journey(
    *,
    environment,
    root,
    env,
    config,
    bundle_directory,
    bundle_sha256,
    private_values,
    sentinel,
):
    environment = Path(environment)
    root = Path(root)
    manifest = json.loads((Path(bundle_directory) / "bundle.json").read_bytes())
    first_accounts = manifest["accounts"]
    second_accounts = {process: account + "-next" for process, account in first_accounts.items()}
    second_account_file = _write(
        root / "service-accounts-next.json",
        json.dumps(
            {
                "contract": "gpu-platform-service-accounts/v1",
                "accounts": second_accounts,
            },
            sort_keys=True,
        ),
    )
    second_bundle = root / "isolated-service-bundle-next"
    second = _json_command(
        [
            environment / "bin/gpu-platform-deploy",
            "isolated-service-bundle",
            "--config",
            config,
            "--bin-dir",
            environment / "bin",
            "--output",
            second_bundle,
            "--accounts",
            second_account_file,
        ],
        env=env,
        private=private_values,
    )
    target = _host_root(root, [*first_accounts.values(), *second_accounts.values()])
    result = _json_command(
        [
            environment / "bin/python",
            Path(__file__).resolve(),
            "--installed-helper",
            "--target-root",
            target,
            "--config",
            config,
            "--first-bundle",
            bundle_directory,
            "--first-sha256",
            bundle_sha256,
            "--second-bundle",
            second_bundle,
            "--second-sha256",
            second["bundle_sha256"],
        ],
        env=env,
        private=private_values,
    )
    if "helper_error_type" in result:
        raise ValueError(
            "installed pilot host helper failed: "
            + str(result["helper_error_type"])
            + ":"
            + str(result.get("helper_error_code", "unclassified"))
        )
    _validate_host(result, sentinel.contacts)
    return {
        **result,
        "external_adapter_contacts": sentinel.contacts,
        "isolated_host_root": True,
        "actual_host_root": False,
        "processes_stopped_after_verification": True,
    }


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--installed-helper", action="store_true")
    parser.add_argument("--target-root", type=Path)
    parser.add_argument("--config", type=Path)
    parser.add_argument("--first-bundle", type=Path)
    parser.add_argument("--first-sha256")
    parser.add_argument("--second-bundle", type=Path)
    parser.add_argument("--second-sha256")
    args = parser.parse_args()
    required = (
        args.target_root,
        args.config,
        args.first_bundle,
        args.first_sha256,
        args.second_bundle,
        args.second_sha256,
    )
    if not args.installed_helper or any(value is None for value in required):
        parser.error("installed helper arguments required")
    try:
        result = _installed_helper(args)
    except Exception as error:
        code = getattr(error, "code", None)
        if not isinstance(code, str) or SAFE_ERROR.fullmatch(code) is None:
            message = str(error)
            code = message if SAFE_ERROR.fullmatch(message) else "unclassified"
        result = {
            "helper_error_type": type(error).__name__,
            "helper_error_code": code,
        }
    print(json.dumps(result, sort_keys=True, separators=(",", ":")))


if __name__ == "__main__":
    main()
