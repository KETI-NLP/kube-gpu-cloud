"""Durable systemd reconciliation for an already verified host materialization."""

import re
import stat
import subprocess
from datetime import UTC, datetime
from pathlib import Path
from typing import Protocol

from gpu_platform.entrypoints.deployment import SERVICE_COMMANDS
from gpu_platform.entrypoints.deployment_config import SCHEMA_VERSION
from gpu_platform.entrypoints.deployment_host import (
    EVENT_NAME,
    _actual_matches,
    _applied,
    _canonical,
    _digest,
    _directory,
    _events,
    _json,
    _locked,
    _read,
    _replace,
    _sha,
    _sync,
    _target,
    _uuid,
    _write_new,
)

EVENT_CONTRACT = "gpu-platform-service-reconcile-event/v1"
INTENT_CONTRACT = "gpu-platform-service-reconcile-intent/v1"
RECEIPT_CONTRACT = "gpu-platform-service-reconcile-receipt/v1"
FAILURE_CONTRACT = "gpu-platform-service-reconcile-failure/v1"
SAFE_ERROR = re.compile(r"[a-z][a-z0-9-]{0,63}")
UNIT_FIELDS = {
    "unit",
    "enabled",
    "load_state",
    "active_state",
    "sub_state",
    "result",
    "exec_main_status",
    "fragment_sha256",
}


class ServiceManager(Protocol):
    def stop(self, unit: str) -> None: ...

    def daemon_reload(self) -> None: ...

    def enable(self, unit: str) -> None: ...

    def disable(self, unit: str) -> None: ...

    def start(self, unit: str) -> None: ...

    def inspect(self, unit: str) -> dict: ...


class ServiceManagerFailure(RuntimeError):
    def __init__(self, code: str):
        if SAFE_ERROR.fullmatch(code) is None:
            code = "service-manager-failed"
        self.code = code
        super().__init__(code)


class ServiceReconcileInterrupted(RuntimeError):
    """Testable process-interruption boundary; durable intent must remain."""


class SystemctlManager:
    """Real-host-only systemctl adapter with bounded, non-interactive calls."""

    def __init__(self):
        self.executable = Path("/usr/bin/systemctl")
        info = self.executable.lstat()
        if (
            not stat.S_ISREG(info.st_mode)
            or info.st_uid != 0
            or info.st_mode & 0o022
            or not info.st_mode & 0o111
            or info.st_nlink != 1
        ):
            raise ValueError("trusted systemctl executable required")

    def _run(self, *arguments: str):
        try:
            result = subprocess.run(
                [str(self.executable), "--no-pager", "--no-ask-password", *arguments],
                stdin=subprocess.DEVNULL,
                capture_output=True,
                text=True,
                timeout=30,
                env={"LANG": "C", "LC_ALL": "C", "PATH": "/usr/sbin:/usr/bin:/sbin:/bin"},
                check=False,
            )
        except (OSError, subprocess.SubprocessError):
            raise ServiceManagerFailure("systemctl-execution-failed") from None
        if result.returncode != 0:
            verb = arguments[0] if arguments else "command"
            raise ServiceManagerFailure(f"systemctl-{verb}-failed")
        if len(result.stdout.encode()) > 64 * 1024:
            raise ServiceManagerFailure("systemctl-output-too-large")
        return result.stdout

    def stop(self, unit: str) -> None:
        load_state = self._run("show", unit, "--property=LoadState").strip()
        if load_state == "LoadState=not-found":
            return
        if load_state != "LoadState=loaded":
            raise ServiceManagerFailure("systemctl-load-state-invalid")
        self._run("stop", unit)

    def daemon_reload(self) -> None:
        self._run("daemon-reload")

    def enable(self, unit: str) -> None:
        self._run("enable", unit)

    def disable(self, unit: str) -> None:
        self._run("disable", unit)

    def start(self, unit: str) -> None:
        self._run("start", unit)

    def inspect(self, unit: str) -> dict:
        output = self._run(
            "show",
            unit,
            "--property=LoadState,ActiveState,SubState,Result,ExecMainStatus,UnitFileState,FragmentPath",
        )
        values = {}
        for line in output.splitlines():
            key, separator, value = line.partition("=")
            if not separator or key in values:
                raise ServiceManagerFailure("systemctl-show-invalid")
            values[key] = value
        expected = {
            "LoadState",
            "ActiveState",
            "SubState",
            "Result",
            "ExecMainStatus",
            "UnitFileState",
            "FragmentPath",
        }
        if set(values) != expected:
            raise ServiceManagerFailure("systemctl-show-incomplete")
        fragment = Path(values["FragmentPath"])
        expected_fragment = Path("/etc/systemd/system") / unit
        if fragment != expected_fragment:
            raise ServiceManagerFailure("systemctl-fragment-changed")
        try:
            status = int(values["ExecMainStatus"])
        except ValueError:
            raise ServiceManagerFailure("systemctl-status-invalid") from None
        return {
            "unit": unit,
            "enabled": values["UnitFileState"] == "enabled",
            "load_state": values["LoadState"],
            "active_state": values["ActiveState"],
            "sub_state": values["SubState"],
            "result": values["Result"],
            "exec_main_status": status,
            "fragment_sha256": _sha(_read(fragment, "systemd fragment", private=False)),
        }


def _service_event_directory(state: Path, *, create: bool):
    directory = state / "service-events"
    if not directory.exists():
        if not create:
            return None
        directory.mkdir(mode=0o700)
        _sync(state)
    return _directory(directory, "service reconcile events", private=True)


def _service_events(state: Path, marker, *, create: bool):
    directory = _service_event_directory(state, create=create)
    if directory is None:
        return []
    result = []
    previous = None
    operations: dict[str, list[str]] = {}
    for sequence, path in enumerate(sorted(directory.iterdir()), 1):
        match = EVENT_NAME.fullmatch(path.name)
        raw = _read(path, "service reconcile event", private=True)
        if match is None or int(match.group(1)) != sequence or _sha(raw) != match.group(2):
            raise ValueError("service reconcile event chain changed")
        value = _json(raw, "service reconcile event")
        fields = {
            "contract",
            "sequence",
            "deployment_id",
            "kind",
            "operation_id",
            "request_sha256",
            "previous_sha256",
            "recorded_at",
            "data",
        }
        if (
            not isinstance(value, dict)
            or set(value) != fields
            or value.get("contract") != EVENT_CONTRACT
            or value.get("sequence") != sequence
            or value.get("deployment_id") != marker["deployment_id"]
            or value.get("previous_sha256") != previous
            or value.get("kind") not in {"Requested", "Succeeded", "Failed"}
            or not isinstance(value.get("data"), dict)
        ):
            raise ValueError("invalid service reconcile event")
        operation_id = _uuid(value["operation_id"], "service reconcile operation")
        _digest(value["request_sha256"], "service reconcile request")
        observed = datetime.fromisoformat(value["recorded_at"])
        if observed.utcoffset() is None:
            raise ValueError("aware service reconcile event timestamp required")
        kinds = operations.setdefault(operation_id, [])
        if value["kind"] == "Requested":
            if kinds:
                raise ValueError("duplicate service reconcile request event")
            if set(value["data"]) != {"desired_bundle_sha256", "expected_current"}:
                raise ValueError("invalid service reconcile request event")
            _digest(value["data"]["desired_bundle_sha256"], "desired service bundle")
            if value["data"]["expected_current"] is not None:
                _digest(value["data"]["expected_current"], "expected service bundle")
        elif kinds != ["Requested"]:
            raise ValueError("service reconcile terminal event without request")
        elif value["kind"] == "Succeeded":
            if set(value["data"]) != {"bundle_sha256"}:
                raise ValueError("invalid service reconcile success event")
            _digest(value["data"]["bundle_sha256"], "successful service bundle")
        else:
            if set(value["data"]) != {"error_code", "rollback_stop_complete"}:
                raise ValueError("invalid service reconcile failure event")
            if (
                not isinstance(value["data"]["error_code"], str)
                or SAFE_ERROR.fullmatch(value["data"]["error_code"]) is None
                or type(value["data"]["rollback_stop_complete"]) is not bool
            ):
                raise ValueError("invalid service reconcile failure data")
        kinds.append(value["kind"])
        result.append((value, match.group(2)))
        previous = match.group(2)
    return result


def _append_event(state, marker, events, kind, operation_id, request_sha256, data):
    directory = _service_event_directory(state, create=True)
    assert directory is not None
    value = {
        "contract": EVENT_CONTRACT,
        "sequence": len(events) + 1,
        "deployment_id": marker["deployment_id"],
        "kind": kind,
        "operation_id": operation_id,
        "request_sha256": request_sha256,
        "previous_sha256": events[-1][1] if events else None,
        "recorded_at": datetime.now(UTC).isoformat(),
        "data": data,
    }
    raw = _canonical(value)
    digest = _sha(raw)
    _write_new(directory / f"{len(events) + 1:020d}-{digest}.json", raw, 0o600)
    _sync(directory)
    events.append((value, digest))
    return value


def _snapshot(value, expected_sha256=None):
    if (
        not isinstance(value, dict)
        or set(value) != UNIT_FIELDS
        or value.get("unit") not in SERVICE_COMMANDS
        or type(value.get("enabled")) is not bool
        or value.get("load_state") != "loaded"
        or value.get("active_state") != "active"
        or value.get("sub_state") != "running"
        or value.get("result") != "success"
        or type(value.get("exec_main_status")) is not int
        or value.get("exec_main_status") != 0
    ):
        raise ServiceManagerFailure("service-process-health-failed")
    _digest(value.get("fragment_sha256"), "systemd fragment")
    if expected_sha256 is not None and value["fragment_sha256"] != expected_sha256:
        raise ServiceManagerFailure("systemd-fragment-changed")
    return value


def _receipt(state: Path, marker):
    path = state / "service-receipt.json"
    if not path.exists():
        return None
    value = _json(_read(path, "service reconcile receipt", private=True), "service receipt")
    fields = {
        "contract",
        "deployment_id",
        "schema_version",
        "bundle_sha256",
        "materialization_sha256",
        "operation_id",
        "request_sha256",
        "units",
        "service_manager_contacted",
        "services_started",
        "process_health_validated",
        "api_readiness_validated",
        "cluster_readiness_validated",
    }
    if (
        not isinstance(value, dict)
        or set(value) != fields
        or value.get("contract") != RECEIPT_CONTRACT
        or value.get("deployment_id") != marker["deployment_id"]
        or value.get("schema_version") != SCHEMA_VERSION
        or not isinstance(value.get("units"), dict)
        or set(value["units"]) != set(SERVICE_COMMANDS)
        or value.get("service_manager_contacted") is not True
        or value.get("services_started") is not True
        or value.get("process_health_validated") is not True
        or value.get("api_readiness_validated") is not False
        or value.get("cluster_readiness_validated") is not False
    ):
        raise ValueError("invalid service reconcile receipt")
    for name in ("bundle_sha256", "materialization_sha256", "request_sha256"):
        _digest(value[name], f"service receipt {name}")
    _uuid(value["operation_id"], "service reconcile operation")
    for unit, snapshot in value["units"].items():
        if snapshot.get("unit") != unit:
            raise ValueError("service reconcile receipt unit changed")
        _snapshot(snapshot)
    return value


def _failure(state: Path, marker):
    path = state / "service-failure.json"
    if not path.exists():
        return None
    value = _json(_read(path, "service reconcile failure", private=True), "service failure")
    fields = {
        "contract",
        "deployment_id",
        "schema_version",
        "desired_bundle_sha256",
        "previous_healthy_bundle_sha256",
        "operation_id",
        "request_sha256",
        "error_code",
        "rollback_stop_complete",
        "current_running_bundle_sha256",
    }
    if (
        not isinstance(value, dict)
        or set(value) != fields
        or value.get("contract") != FAILURE_CONTRACT
        or value.get("deployment_id") != marker["deployment_id"]
        or value.get("schema_version") != SCHEMA_VERSION
        or value.get("current_running_bundle_sha256") is not None
        or not isinstance(value.get("error_code"), str)
        or SAFE_ERROR.fullmatch(value["error_code"]) is None
        or type(value.get("rollback_stop_complete")) is not bool
    ):
        raise ValueError("invalid service reconcile failure")
    for name in ("desired_bundle_sha256", "request_sha256"):
        _digest(value[name], f"service failure {name}")
    if value["previous_healthy_bundle_sha256"] is not None:
        _digest(value["previous_healthy_bundle_sha256"], "previous healthy service bundle")
    _uuid(value["operation_id"], "service reconcile operation")
    return value


def _intent(state: Path, marker):
    value = _json(
        _read(state / "service-intent.json", "service reconcile intent", private=True),
        "service intent",
    )
    fields = {
        "contract",
        "deployment_id",
        "schema_version",
        "operation_id",
        "request_sha256",
        "desired_bundle_sha256",
        "expected_current",
        "previous_healthy_bundle_sha256",
        "materialization_sha256",
        "units",
    }
    if (
        not isinstance(value, dict)
        or set(value) != fields
        or value.get("contract") != INTENT_CONTRACT
        or value.get("deployment_id") != marker["deployment_id"]
        or value.get("schema_version") != SCHEMA_VERSION
        or not isinstance(value.get("units"), dict)
        or set(value["units"]) != set(SERVICE_COMMANDS)
    ):
        raise ValueError("invalid service reconcile intent")
    _uuid(value["operation_id"], "service reconcile operation")
    for name in ("request_sha256", "desired_bundle_sha256", "materialization_sha256"):
        _digest(value[name], f"service intent {name}")
    for name in ("expected_current", "previous_healthy_bundle_sha256"):
        if value[name] is not None:
            _digest(value[name], f"service intent {name}")
    for unit, item in value["units"].items():
        if (
            not isinstance(item, dict)
            or set(item) != {"sha256", "mode"}
            or item.get("mode") != "0644"
        ):
            raise ValueError("invalid service intent unit")
        _digest(item["sha256"], f"service intent {unit}")
    request = {
        "desired_bundle_sha256": value["desired_bundle_sha256"],
        "expected_current": value["expected_current"],
        "materialization_sha256": value["materialization_sha256"],
    }
    if _sha(_canonical(request)) != value["request_sha256"]:
        raise ValueError("service reconcile intent request binding changed")
    return value


def _operation(events, operation_id, request_sha256):
    matches = [value for value, _ in events if value["operation_id"] == operation_id]
    if not matches:
        return None
    if any(value["request_sha256"] != request_sha256 for value in matches):
        raise ValueError("service reconcile operation replay conflict")
    return matches[-1]


def _materialization(state, marker, target):
    _events(state, marker)
    applied = _applied(state, marker)
    if applied is None:
        raise ValueError("host materialization required before service reconcile")
    _actual_matches(target, applied)
    return applied, _sha(_canonical(applied))


def service_reconcile_plan(target_root: Path):
    target = _target(target_root, mutate=False)
    with _locked(target) as (state, marker):
        applied, materialization_sha256 = _materialization(state, marker, target)
        receipt = _receipt(state, marker)
        failure = _failure(state, marker)
        pending = (state / "service-intent.json").exists()
        if pending:
            _intent(state, marker)
        _service_events(state, marker, create=False)
        return {
            "contract": RECEIPT_CONTRACT,
            "deployment_id": marker["deployment_id"],
            "schema_version": SCHEMA_VERSION,
            "desired_bundle_sha256": applied["bundle_sha256"],
            "materialization_sha256": materialization_sha256,
            "current_running_bundle_sha256": None
            if failure is not None
            else (None if receipt is None else receipt["bundle_sha256"]),
            "last_known_healthy_bundle_sha256": None
            if receipt is None
            else receipt["bundle_sha256"],
            "pending_recovery": pending,
            "failed_reconcile": failure is not None,
            "operations": [
                "stop-reverse",
                "daemon-reload",
                "enable",
                "start-ordered",
                "inspect-process-health",
            ],
            "service_manager_contacted": False,
            "services_started": False,
            "process_health_validated": False,
            "api_readiness_validated": False,
            "cluster_readiness_validated": False,
        }


def _converge(target, intent, manager: ServiceManager, *, fail_after=None):
    units = list(SERVICE_COMMANDS)
    for unit in reversed(units):
        manager.stop(unit)
    if fail_after == "stop":
        raise ServiceReconcileInterrupted("injected interruption after service stop")
    manager.daemon_reload()
    if fail_after == "daemon-reload":
        raise ServiceReconcileInterrupted("injected interruption after daemon reload")
    snapshots = {}
    for index, unit in enumerate(units):
        manager.enable(unit)
        manager.start(unit)
        snapshots[unit] = _snapshot(manager.inspect(unit), intent["units"][unit]["sha256"])
        if fail_after == "partial-start" and index == 0:
            raise ServiceReconcileInterrupted("injected interruption during service start")
    _actual_matches(target, intent["host_receipt"])
    return snapshots


def _stop_after_failure(manager: ServiceManager, *, first_install: bool):
    complete = True
    for unit in reversed(list(SERVICE_COMMANDS)):
        try:
            manager.stop(unit)
        except Exception:
            complete = False
    if first_install:
        for unit in reversed(list(SERVICE_COMMANDS)):
            try:
                manager.disable(unit)
            except Exception:
                complete = False
    return complete


def _complete(state, marker, target, intent, events, manager, *, fail_after=None):
    runtime_intent = {**intent, "host_receipt": _applied(state, marker)}
    assert runtime_intent["host_receipt"] is not None
    try:
        snapshots = _converge(target, runtime_intent, manager, fail_after=fail_after)
    except ServiceReconcileInterrupted:
        raise
    except Exception as error:
        code = error.code if isinstance(error, ServiceManagerFailure) else "service-manager-failed"
        stopped = _stop_after_failure(
            manager, first_install=intent["previous_healthy_bundle_sha256"] is None
        )
        failure = {
            "contract": FAILURE_CONTRACT,
            "deployment_id": marker["deployment_id"],
            "schema_version": SCHEMA_VERSION,
            "desired_bundle_sha256": intent["desired_bundle_sha256"],
            "previous_healthy_bundle_sha256": intent["previous_healthy_bundle_sha256"],
            "operation_id": intent["operation_id"],
            "request_sha256": intent["request_sha256"],
            "error_code": code,
            "rollback_stop_complete": stopped,
            "current_running_bundle_sha256": None,
        }
        _replace(
            state / "service-failure.json",
            _canonical(failure),
            0o600,
            intent["operation_id"],
        )
        if fail_after == "failure-receipt":
            raise ServiceReconcileInterrupted(
                "injected interruption after service failure receipt"
            ) from None
        _append_event(
            state,
            marker,
            events,
            "Failed",
            intent["operation_id"],
            intent["request_sha256"],
            {"error_code": code, "rollback_stop_complete": stopped},
        )
        if fail_after == "failure-event":
            raise ServiceReconcileInterrupted(
                "injected interruption after service failure event"
            ) from None
        (state / "service-intent.json").unlink()
        _sync(state)
        raise ServiceManagerFailure(code) from None
    receipt = {
        "contract": RECEIPT_CONTRACT,
        "deployment_id": marker["deployment_id"],
        "schema_version": SCHEMA_VERSION,
        "bundle_sha256": intent["desired_bundle_sha256"],
        "materialization_sha256": intent["materialization_sha256"],
        "operation_id": intent["operation_id"],
        "request_sha256": intent["request_sha256"],
        "units": snapshots,
        "service_manager_contacted": True,
        "services_started": True,
        "process_health_validated": True,
        "api_readiness_validated": False,
        "cluster_readiness_validated": False,
    }
    _replace(state / "service-receipt.json", _canonical(receipt), 0o600, intent["operation_id"])
    if fail_after == "receipt":
        raise ServiceReconcileInterrupted("injected interruption after service receipt")
    terminal = _operation(events, intent["operation_id"], intent["request_sha256"])
    if terminal is None or terminal["kind"] == "Requested":
        _append_event(
            state,
            marker,
            events,
            "Succeeded",
            intent["operation_id"],
            intent["request_sha256"],
            {"bundle_sha256": intent["desired_bundle_sha256"]},
        )
    if fail_after == "event":
        raise ServiceReconcileInterrupted("injected interruption after service event")
    (state / "service-failure.json").unlink(missing_ok=True)
    (state / "service-intent.json").unlink()
    _sync(state)
    return receipt


def reconcile_host_services(
    target_root: Path,
    expected_current: str | None,
    operation_id: str,
    manager: ServiceManager,
    *,
    execute: bool,
    fail_after: str | None = None,
):
    if execute is not True:
        raise ValueError("explicit service reconcile execution required")
    operation_id = _uuid(operation_id, "service reconcile operation")
    if expected_current is not None:
        _digest(expected_current, "expected current service bundle")
    if isinstance(manager, SystemctlManager) and Path(target_root) != Path("/"):
        raise ValueError("systemctl reconciliation requires real host root")
    target = _target(target_root, mutate=True)
    with _locked(target) as (state, marker):
        applied, materialization_sha256 = _materialization(state, marker, target)
        receipt = _receipt(state, marker)
        failure = _failure(state, marker)
        events = _service_events(state, marker, create=True)
        current = (
            None if failure is not None else (None if receipt is None else receipt["bundle_sha256"])
        )
        request = {
            "desired_bundle_sha256": applied["bundle_sha256"],
            "expected_current": expected_current,
            "materialization_sha256": materialization_sha256,
        }
        request_sha256 = _sha(_canonical(request))
        replay = _operation(events, operation_id, request_sha256)
        if replay is not None:
            if replay["kind"] == "Requested":
                if not (state / "service-intent.json").exists():
                    raise ValueError("service reconcile request lost its durable intent")
                raise ValueError("service reconcile recovery required")
            if replay["kind"] == "Failed":
                raise ServiceManagerFailure(replay["data"]["error_code"])
            if replay["kind"] == "Succeeded":
                current_receipt = _receipt(state, marker)
                if (
                    current_receipt is None
                    or current_receipt["operation_id"] != operation_id
                    or current_receipt["request_sha256"] != request_sha256
                ):
                    raise ValueError("service reconcile operation result is no longer current")
                return {**current_receipt, "replay": True}
        if (state / "service-intent.json").exists():
            raise ValueError("service reconcile recovery required")
        if current != expected_current:
            raise ValueError("service reconcile current compare-and-swap failed")
        intent = {
            "contract": INTENT_CONTRACT,
            "deployment_id": marker["deployment_id"],
            "schema_version": SCHEMA_VERSION,
            "operation_id": operation_id,
            "request_sha256": request_sha256,
            "desired_bundle_sha256": applied["bundle_sha256"],
            "expected_current": expected_current,
            "previous_healthy_bundle_sha256": None if receipt is None else receipt["bundle_sha256"],
            "materialization_sha256": materialization_sha256,
            "units": applied["units"],
        }
        _replace(state / "service-intent.json", _canonical(intent), 0o600, operation_id)
        _append_event(
            state,
            marker,
            events,
            "Requested",
            operation_id,
            request_sha256,
            {
                "desired_bundle_sha256": applied["bundle_sha256"],
                "expected_current": expected_current,
            },
        )
        if fail_after == "intent":
            raise ServiceReconcileInterrupted("injected interruption after service intent")
        result = _complete(state, marker, target, intent, events, manager, fail_after=fail_after)
        return {**result, "replay": False}


def recover_host_services(
    target_root: Path,
    manager: ServiceManager,
    *,
    execute: bool,
    fail_after: str | None = None,
):
    if execute is not True:
        raise ValueError("explicit service reconcile execution required")
    if isinstance(manager, SystemctlManager) and Path(target_root) != Path("/"):
        raise ValueError("systemctl reconciliation requires real host root")
    target = _target(target_root, mutate=True)
    with _locked(target) as (state, marker):
        applied, materialization_sha256 = _materialization(state, marker, target)
        intent = _intent(state, marker)
        if (
            intent["desired_bundle_sha256"] != applied["bundle_sha256"]
            or intent["materialization_sha256"] != materialization_sha256
            or intent["units"] != applied["units"]
        ):
            raise ValueError("service reconcile materialization changed during recovery")
        events = _service_events(state, marker, create=True)
        terminal = _operation(events, intent["operation_id"], intent["request_sha256"])
        if terminal is None:
            _append_event(
                state,
                marker,
                events,
                "Requested",
                intent["operation_id"],
                intent["request_sha256"],
                {
                    "desired_bundle_sha256": intent["desired_bundle_sha256"],
                    "expected_current": intent["expected_current"],
                },
            )
        elif terminal["kind"] == "Succeeded":
            receipt = _receipt(state, marker)
            if (
                receipt is None
                or receipt["operation_id"] != intent["operation_id"]
                or receipt["request_sha256"] != intent["request_sha256"]
            ):
                raise ValueError("service reconcile receipt changed during recovery")
            (state / "service-failure.json").unlink(missing_ok=True)
            (state / "service-intent.json").unlink()
            _sync(state)
            return {**receipt, "recovered": True}
        elif terminal["kind"] == "Failed":
            failure = _failure(state, marker)
            if (
                failure is None
                or failure["operation_id"] != intent["operation_id"]
                or failure["request_sha256"] != intent["request_sha256"]
            ):
                raise ValueError("service reconcile failure changed during recovery")
            (state / "service-intent.json").unlink()
            _sync(state)
            raise ServiceManagerFailure(failure["error_code"])
        result = _complete(state, marker, target, intent, events, manager, fail_after=fail_after)
        return {**result, "recovered": True}


def host_service_status(target_root: Path):
    target = _target(target_root, mutate=False)
    with _locked(target) as (state, marker):
        applied, materialization_sha256 = _materialization(state, marker, target)
        receipt = _receipt(state, marker)
        failure = _failure(state, marker)
        events = _service_events(state, marker, create=False)
        pending = (state / "service-intent.json").exists()
        if pending:
            _intent(state, marker)
        return {
            "contract": RECEIPT_CONTRACT,
            "deployment_id": marker["deployment_id"],
            "schema_version": SCHEMA_VERSION,
            "materialized_bundle_sha256": applied["bundle_sha256"],
            "materialization_sha256": materialization_sha256,
            "current_running_bundle_sha256": None
            if failure is not None
            else (None if receipt is None else receipt["bundle_sha256"]),
            "last_known_healthy_bundle_sha256": None
            if receipt is None
            else receipt["bundle_sha256"],
            "pending_recovery": pending,
            "failed_reconcile": failure is not None,
            "rollback_required": failure is not None,
            "event_count": len(events),
            "service_manager_contacted": False,
            "status_is_durable_receipt_only": True,
            "api_readiness_validated": False,
            "cluster_readiness_validated": False,
        }
