"""Crash-safe API liveness/readiness acceptance for a reconciled pilot host."""

import hashlib
import json
import socket
import ssl
from datetime import UTC, datetime
from pathlib import Path
from typing import Protocol

from gpu_platform.entrypoints.deployment_config import (
    MAX_CONFIG,
    SCHEMA_VERSION,
    _pinned,
    _private_bytes,
    load,
)
from gpu_platform.entrypoints.deployment_host import (
    EVENT_NAME,
    _canonical,
    _digest,
    _directory,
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
from gpu_platform.entrypoints.deployment_services import (
    _failure as _service_failure,
)
from gpu_platform.entrypoints.deployment_services import (
    _materialization,
)
from gpu_platform.entrypoints.deployment_services import (
    _receipt as _service_receipt,
)

EVENT_CONTRACT = "gpu-platform-api-health-event/v1"
INTENT_CONTRACT = "gpu-platform-api-health-intent/v1"
RECEIPT_CONTRACT = "gpu-platform-api-health-receipt/v1"
FAILURE_CONTRACT = "gpu-platform-api-health-failure/v1"
MAX_RESPONSE = 64 * 1024
SNAPSHOT_FIELDS = {
    "path",
    "status",
    "body_sha256",
    "peer_certificate_sha256",
    "tls_version",
}


class APIHealthProbe(Protocol):
    def probe(self, path: str, expected: dict) -> dict: ...


class APIHealthFailure(RuntimeError):
    def __init__(self, code: str):
        if not isinstance(code, str) or not code.startswith("api-") or len(code) > 80:
            code = "api-health-probe-failed"
        self.code = code
        super().__init__(code)


class APIHealthInterrupted(RuntimeError):
    """Testable process interruption; the durable intent remains recoverable."""


def _certificate_der(raw: bytes | Path | str):
    if not isinstance(raw, bytes):
        raw = Path(raw).read_bytes()
    try:
        text = raw.decode("ascii")
    except UnicodeDecodeError:
        raise ValueError("invalid pinned API certificate") from None
    begin = text.find("-----BEGIN CERTIFICATE-----")
    end_marker = "-----END CERTIFICATE-----"
    end = text.find(end_marker, begin)
    if begin < 0 or end < 0:
        raise ValueError("pinned API leaf certificate required")
    leaf = text[begin : end + len(end_marker)]
    try:
        return ssl.PEM_cert_to_DER_cert(leaf)
    except (ValueError, ssl.SSLError):
        raise ValueError("invalid pinned API certificate") from None


class PinnedTLSAPIHealthProbe:
    """Bounded HTTPS GET with exact leaf-certificate pinning before request bytes."""

    def __init__(self, config: dict, timeout: float = 5.0):
        tls = config["api_tls"]
        self.host = tls["listen_host"]
        self.port = tls["listen_port"]
        self.timeout = timeout
        certificate = _pinned(Path(tls["cert_file"]), tls["certificate_sha256"], 1024 * 1024)
        self.peer_sha256 = hashlib.sha256(_certificate_der(certificate)).hexdigest()
        self.context = ssl.SSLContext(ssl.PROTOCOL_TLS_CLIENT)
        self.context.minimum_version = ssl.TLSVersion.TLSv1_2
        self.context.check_hostname = False
        self.context.verify_mode = ssl.CERT_NONE

    def probe(self, path: str, expected: dict):
        try:
            with socket.create_connection((self.host, self.port), timeout=self.timeout) as raw:
                with self.context.wrap_socket(raw, server_hostname=self.host) as stream:
                    peer = stream.getpeercert(binary_form=True)
                    if not peer or hashlib.sha256(peer).hexdigest() != self.peer_sha256:
                        raise APIHealthFailure("api-peer-certificate-changed")
                    tls_version = stream.version()
                    request = (
                        f"GET {path} HTTP/1.1\r\n"
                        f"Host: {self.host}\r\n"
                        "Accept: application/json\r\n"
                        "Connection: close\r\n\r\n"
                    ).encode("ascii")
                    stream.sendall(request)
                    response = bytearray()
                    while True:
                        chunk = stream.recv(8192)
                        if not chunk:
                            break
                        response.extend(chunk)
                        if len(response) > MAX_RESPONSE:
                            raise APIHealthFailure("api-health-response-too-large")
        except APIHealthFailure:
            raise
        except (OSError, ssl.SSLError, TimeoutError):
            raise APIHealthFailure("api-health-connection-failed") from None
        head, separator, body = bytes(response).partition(b"\r\n\r\n")
        lines = head.split(b"\r\n")
        if not separator or not lines or lines[0] != b"HTTP/1.1 200 OK":
            raise APIHealthFailure("api-health-status-invalid")
        headers = {}
        for line in lines[1:]:
            name, colon, value = line.partition(b":")
            key = name.strip().lower()
            if not colon or not key or key in headers:
                raise APIHealthFailure("api-health-headers-invalid")
            headers[key] = value.strip()
        try:
            length = int(headers[b"content-length"])
        except (KeyError, ValueError):
            raise APIHealthFailure("api-health-length-invalid") from None
        if (
            length != len(body)
            or headers.get(b"content-type", b"").split(b";", 1)[0] != b"application/json"
        ):
            raise APIHealthFailure("api-health-body-invalid")
        try:
            value = json.loads(body)
        except (UnicodeDecodeError, json.JSONDecodeError):
            raise APIHealthFailure("api-health-body-invalid") from None
        if value != expected:
            raise APIHealthFailure("api-health-body-invalid")
        return {
            "path": path,
            "status": 200,
            "body_sha256": _sha(_canonical(value)),
            "peer_certificate_sha256": self.peer_sha256,
            "tls_version": tls_version,
        }


def _event_directory(state: Path, *, create: bool):
    directory = state / "health-events"
    if not directory.exists():
        if not create:
            return None
        directory.mkdir(mode=0o700)
        _sync(state)
    return _directory(directory, "API health events", private=True)


def _events(state: Path, marker, *, create: bool):
    directory = _event_directory(state, create=create)
    if directory is None:
        return []
    result = []
    previous = None
    operations: dict[str, list[str]] = {}
    for sequence, path in enumerate(sorted(directory.iterdir()), 1):
        match = EVENT_NAME.fullmatch(path.name)
        raw = _read(path, "API health event", private=True)
        if match is None or int(match.group(1)) != sequence or _sha(raw) != match.group(2):
            raise ValueError("API health event chain changed")
        value = _json(raw, "API health event")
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
            raise ValueError("invalid API health event")
        operation_id = _uuid(value["operation_id"], "API health operation")
        _digest(value["request_sha256"], "API health request")
        if datetime.fromisoformat(value["recorded_at"]).utcoffset() is None:
            raise ValueError("aware API health event timestamp required")
        kinds = operations.setdefault(operation_id, [])
        if value["kind"] == "Requested":
            if kinds or set(value["data"]) != {"service_receipt_sha256", "expected_current"}:
                raise ValueError("invalid API health request event")
            _digest(value["data"]["service_receipt_sha256"], "service receipt")
            if value["data"]["expected_current"] is not None:
                _digest(value["data"]["expected_current"], "expected API health receipt")
        elif kinds != ["Requested"]:
            raise ValueError("API health terminal event without request")
        elif value["kind"] == "Succeeded":
            if set(value["data"]) != {"service_receipt_sha256"}:
                raise ValueError("invalid API health success event")
            _digest(value["data"]["service_receipt_sha256"], "successful service receipt")
        elif (
            set(value["data"]) != {"error_code"}
            or not isinstance(value["data"]["error_code"], str)
            or not value["data"]["error_code"].startswith("api-")
        ):
            raise ValueError("invalid API health failure event")
        kinds.append(value["kind"])
        result.append((value, match.group(2)))
        previous = match.group(2)
    return result


def _append(state, marker, events, kind, operation_id, request_sha256, data):
    directory = _event_directory(state, create=True)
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


def _snapshot(value, path, expected, peer_sha256):
    if (
        not isinstance(value, dict)
        or set(value) != SNAPSHOT_FIELDS
        or value.get("path") != path
        or value.get("status") != 200
        or value.get("body_sha256") != _sha(_canonical(expected))
        or value.get("peer_certificate_sha256") != peer_sha256
        or value.get("tls_version") not in {"TLSv1.2", "TLSv1.3"}
    ):
        raise APIHealthFailure("api-health-snapshot-invalid")
    return value


def _receipt(state, marker):
    path = state / "health-receipt.json"
    if not path.exists():
        return None
    raw = _read(path, "API health receipt", private=True)
    value = _json(raw, "API health receipt")
    fields = {
        "contract",
        "deployment_id",
        "schema_version",
        "bundle_sha256",
        "materialization_sha256",
        "service_receipt_sha256",
        "source_config_sha256",
        "certificate_sha256",
        "peer_certificate_sha256",
        "operation_id",
        "request_sha256",
        "live",
        "ready",
        "api_readiness_validated",
        "cluster_readiness_validated",
        "gpu_physical_return_validated",
    }
    if (
        not isinstance(value, dict)
        or set(value) != fields
        or value.get("contract") != RECEIPT_CONTRACT
        or value.get("deployment_id") != marker["deployment_id"]
        or value.get("schema_version") != SCHEMA_VERSION
        or value.get("api_readiness_validated") is not True
        or value.get("cluster_readiness_validated") is not False
        or value.get("gpu_physical_return_validated") is not False
    ):
        raise ValueError("invalid API health receipt")
    for name in (
        "bundle_sha256",
        "materialization_sha256",
        "service_receipt_sha256",
        "source_config_sha256",
        "certificate_sha256",
        "peer_certificate_sha256",
        "request_sha256",
    ):
        _digest(value[name], f"API health receipt {name}")
    _uuid(value["operation_id"], "API health operation")
    expected_live = {"status": "alive", "profile": "pilot"}
    expected_ready = {"status": "ready", "profile": "pilot"}
    _snapshot(value["live"], "/health/live", expected_live, value["peer_certificate_sha256"])
    _snapshot(value["ready"], "/health/ready", expected_ready, value["peer_certificate_sha256"])
    return value


def _failure(state, marker):
    path = state / "health-failure.json"
    if not path.exists():
        return None
    raw = _read(path, "API health failure", private=True)
    value = _json(raw, "API health failure")
    fields = {
        "contract",
        "deployment_id",
        "schema_version",
        "service_receipt_sha256",
        "operation_id",
        "request_sha256",
        "error_code",
    }
    if (
        not isinstance(value, dict)
        or set(value) != fields
        or value.get("contract") != FAILURE_CONTRACT
        or value.get("deployment_id") != marker["deployment_id"]
        or value.get("schema_version") != SCHEMA_VERSION
        or not isinstance(value.get("error_code"), str)
        or not value["error_code"].startswith("api-")
    ):
        raise ValueError("invalid API health failure")
    for name in ("service_receipt_sha256", "request_sha256"):
        _digest(value[name], f"API health failure {name}")
    _uuid(value["operation_id"], "API health operation")
    return value


def _intent(state, marker):
    raw = _read(state / "health-intent.json", "API health intent", private=True)
    value = _json(raw, "API health intent")
    fields = {
        "contract",
        "deployment_id",
        "schema_version",
        "operation_id",
        "request_sha256",
        "bundle_sha256",
        "materialization_sha256",
        "service_receipt_sha256",
        "source_config_sha256",
        "certificate_sha256",
        "peer_certificate_sha256",
        "listen_host",
        "listen_port",
        "expected_current",
    }
    if (
        not isinstance(value, dict)
        or set(value) != fields
        or value.get("contract") != INTENT_CONTRACT
        or value.get("deployment_id") != marker["deployment_id"]
        or value.get("schema_version") != SCHEMA_VERSION
    ):
        raise ValueError("invalid API health intent")
    _uuid(value["operation_id"], "API health operation")
    for name in (
        "request_sha256",
        "bundle_sha256",
        "materialization_sha256",
        "service_receipt_sha256",
        "source_config_sha256",
        "certificate_sha256",
        "peer_certificate_sha256",
    ):
        _digest(value[name], f"API health intent {name}")
    if value["expected_current"] is not None:
        _digest(value["expected_current"], "expected API health receipt")
    request = {
        key: value[key]
        for key in (
            "bundle_sha256",
            "materialization_sha256",
            "service_receipt_sha256",
            "source_config_sha256",
            "certificate_sha256",
            "peer_certificate_sha256",
            "listen_host",
            "listen_port",
            "expected_current",
        )
    }
    if _sha(_canonical(request)) != value["request_sha256"]:
        raise ValueError("API health intent request binding changed")
    return value


def _operation(events, operation_id, request_sha256):
    matches = [value for value, _ in events if value["operation_id"] == operation_id]
    if not matches:
        return None
    if any(value["request_sha256"] != request_sha256 for value in matches):
        raise ValueError("API health operation replay conflict")
    return matches[-1]


def _bindings(state, marker, target, config: Path, *, require_current: bool = True):
    applied, materialization_sha256 = _materialization(state, marker, target)
    service = _service_receipt(state, marker)
    service_pending = (state / "service-intent.json").exists()
    service_failed = _service_failure(state, marker) is not None
    if (
        service is None
        or service["bundle_sha256"] != applied["bundle_sha256"]
        or service["materialization_sha256"] != materialization_sha256
    ):
        raise ValueError("current successful service reconcile required")
    if require_current and (service_failed or service_pending):
        raise ValueError("current successful service reconcile required")
    config_raw = _private_bytes(config, MAX_CONFIG)
    source_sha256 = _sha(config_raw)
    if source_sha256 != applied["source_config_sha256"]:
        raise ValueError("health configuration is not the materialized source")
    checked = load(config, "api")
    if checked["deployment_id"] != marker["deployment_id"]:
        raise ValueError("health configuration deployment changed")
    service_raw = _read(state / "service-receipt.json", "service receipt", private=True)
    certificate_sha256 = checked["api_tls"]["certificate_sha256"]
    certificate = _pinned(Path(checked["api_tls"]["cert_file"]), certificate_sha256, 1024 * 1024)
    peer_sha256 = hashlib.sha256(_certificate_der(certificate)).hexdigest()
    return (
        applied,
        materialization_sha256,
        _sha(service_raw),
        source_sha256,
        certificate_sha256,
        peer_sha256,
        checked,
    )


def api_health_acceptance_plan(target_root: Path, config: Path):
    target = _target(target_root, mutate=False)
    with _locked(target) as (state, marker):
        values = _bindings(state, marker, target, config)
        (
            applied,
            materialization_sha256,
            service_sha256,
            source_sha256,
            certificate_sha256,
            _,
            checked,
        ) = values
        receipt = _receipt(state, marker)
        failure = _failure(state, marker)
        current = (
            service_sha256
            if failure is None and receipt and receipt["service_receipt_sha256"] == service_sha256
            else None
        )
        if (state / "health-intent.json").exists():
            _intent(state, marker)
        _events(state, marker, create=False)
        return {
            "contract": RECEIPT_CONTRACT,
            "deployment_id": marker["deployment_id"],
            "schema_version": SCHEMA_VERSION,
            "bundle_sha256": applied["bundle_sha256"],
            "materialization_sha256": materialization_sha256,
            "service_receipt_sha256": service_sha256,
            "source_config_sha256": source_sha256,
            "certificate_sha256": certificate_sha256,
            "listen_host": checked["api_tls"]["listen_host"],
            "listen_port": checked["api_tls"]["listen_port"],
            "current_accepted_service_receipt_sha256": current,
            "probe_paths": ["/health/live", "/health/ready"],
            "network_contacted": False,
            "api_readiness_validated": False,
            "cluster_readiness_validated": False,
        }


def _complete(state, marker, intent, events, probe, *, fail_after=None):
    try:
        expected_live = {"status": "alive", "profile": "pilot"}
        expected_ready = {"status": "ready", "profile": "pilot"}
        live = _snapshot(
            probe.probe("/health/live", expected_live),
            "/health/live",
            expected_live,
            intent["peer_certificate_sha256"],
        )
        if fail_after == "live":
            raise APIHealthInterrupted("injected interruption after liveness probe")
        ready = _snapshot(
            probe.probe("/health/ready", expected_ready),
            "/health/ready",
            expected_ready,
            intent["peer_certificate_sha256"],
        )
    except APIHealthInterrupted:
        raise
    except Exception as error:
        code = error.code if isinstance(error, APIHealthFailure) else "api-health-probe-failed"
        failure = {
            "contract": FAILURE_CONTRACT,
            "deployment_id": marker["deployment_id"],
            "schema_version": SCHEMA_VERSION,
            "service_receipt_sha256": intent["service_receipt_sha256"],
            "operation_id": intent["operation_id"],
            "request_sha256": intent["request_sha256"],
            "error_code": code,
        }
        _replace(state / "health-failure.json", _canonical(failure), 0o600, intent["operation_id"])
        if fail_after == "failure-receipt":
            raise APIHealthInterrupted(
                "injected interruption after health failure receipt"
            ) from None
        _append(
            state,
            marker,
            events,
            "Failed",
            intent["operation_id"],
            intent["request_sha256"],
            {"error_code": code},
        )
        if fail_after == "failure-event":
            raise APIHealthInterrupted("injected interruption after health failure event") from None
        (state / "health-intent.json").unlink()
        _sync(state)
        raise APIHealthFailure(code) from None
    receipt = {
        "contract": RECEIPT_CONTRACT,
        "deployment_id": marker["deployment_id"],
        "schema_version": SCHEMA_VERSION,
        "bundle_sha256": intent["bundle_sha256"],
        "materialization_sha256": intent["materialization_sha256"],
        "service_receipt_sha256": intent["service_receipt_sha256"],
        "source_config_sha256": intent["source_config_sha256"],
        "certificate_sha256": intent["certificate_sha256"],
        "peer_certificate_sha256": intent["peer_certificate_sha256"],
        "operation_id": intent["operation_id"],
        "request_sha256": intent["request_sha256"],
        "live": live,
        "ready": ready,
        "api_readiness_validated": True,
        "cluster_readiness_validated": False,
        "gpu_physical_return_validated": False,
    }
    _replace(state / "health-receipt.json", _canonical(receipt), 0o600, intent["operation_id"])
    if fail_after == "receipt":
        raise APIHealthInterrupted("injected interruption after API health receipt")
    terminal = _operation(events, intent["operation_id"], intent["request_sha256"])
    if terminal is None or terminal["kind"] == "Requested":
        _append(
            state,
            marker,
            events,
            "Succeeded",
            intent["operation_id"],
            intent["request_sha256"],
            {"service_receipt_sha256": intent["service_receipt_sha256"]},
        )
    if fail_after == "event":
        raise APIHealthInterrupted("injected interruption after API health event")
    (state / "health-failure.json").unlink(missing_ok=True)
    (state / "health-intent.json").unlink()
    _sync(state)
    return receipt


def accept_api_health(
    target_root: Path,
    config: Path,
    expected_current: str | None,
    operation_id: str,
    probe: APIHealthProbe,
    *,
    execute: bool,
    fail_after: str | None = None,
):
    if execute is not True:
        raise ValueError("explicit API health acceptance execution required")
    operation_id = _uuid(operation_id, "API health operation")
    if expected_current is not None:
        _digest(expected_current, "expected API health receipt")
    if isinstance(probe, PinnedTLSAPIHealthProbe) and Path(target_root) != Path("/"):
        raise ValueError("real API health acceptance requires real host root")
    target = _target(target_root, mutate=True)
    with _locked(target) as (state, marker):
        values = _bindings(state, marker, target, config)
        (
            applied,
            materialization_sha256,
            service_sha256,
            source_sha256,
            certificate_sha256,
            peer_sha256,
            checked,
        ) = values
        receipt = _receipt(state, marker)
        failure = _failure(state, marker)
        events = _events(state, marker, create=True)
        current = (
            service_sha256
            if failure is None and receipt and receipt["service_receipt_sha256"] == service_sha256
            else None
        )
        request = {
            "bundle_sha256": applied["bundle_sha256"],
            "materialization_sha256": materialization_sha256,
            "service_receipt_sha256": service_sha256,
            "source_config_sha256": source_sha256,
            "certificate_sha256": certificate_sha256,
            "peer_certificate_sha256": peer_sha256,
            "listen_host": checked["api_tls"]["listen_host"],
            "listen_port": checked["api_tls"]["listen_port"],
            "expected_current": expected_current,
        }
        request_sha256 = _sha(_canonical(request))
        replay = _operation(events, operation_id, request_sha256)
        if replay is not None:
            if replay["kind"] == "Requested":
                raise ValueError("API health acceptance recovery required")
            if replay["kind"] == "Failed":
                raise APIHealthFailure(replay["data"]["error_code"])
            current_receipt = _receipt(state, marker)
            if current_receipt is None or current_receipt["operation_id"] != operation_id:
                raise ValueError("API health operation result is no longer current")
            return {**current_receipt, "replay": True}
        if (state / "health-intent.json").exists():
            raise ValueError("API health acceptance recovery required")
        if current != expected_current:
            raise ValueError("API health current compare-and-swap failed")
        intent = {
            "contract": INTENT_CONTRACT,
            "deployment_id": marker["deployment_id"],
            "schema_version": SCHEMA_VERSION,
            "operation_id": operation_id,
            "request_sha256": request_sha256,
            **request,
        }
        _replace(state / "health-intent.json", _canonical(intent), 0o600, operation_id)
        _append(
            state,
            marker,
            events,
            "Requested",
            operation_id,
            request_sha256,
            {"service_receipt_sha256": service_sha256, "expected_current": expected_current},
        )
        if fail_after == "intent":
            raise APIHealthInterrupted("injected interruption after API health intent")
        return {
            **_complete(state, marker, intent, events, probe, fail_after=fail_after),
            "replay": False,
        }


def recover_api_health(
    target_root: Path,
    config: Path,
    probe: APIHealthProbe,
    *,
    execute: bool,
    fail_after: str | None = None,
):
    if execute is not True:
        raise ValueError("explicit API health acceptance execution required")
    if isinstance(probe, PinnedTLSAPIHealthProbe) and Path(target_root) != Path("/"):
        raise ValueError("real API health acceptance requires real host root")
    target = _target(target_root, mutate=True)
    with _locked(target) as (state, marker):
        values = _bindings(state, marker, target, config)
        (
            applied,
            materialization_sha256,
            service_sha256,
            source_sha256,
            certificate_sha256,
            peer_sha256,
            checked,
        ) = values
        intent = _intent(state, marker)
        current = {
            "bundle_sha256": applied["bundle_sha256"],
            "materialization_sha256": materialization_sha256,
            "service_receipt_sha256": service_sha256,
            "source_config_sha256": source_sha256,
            "certificate_sha256": certificate_sha256,
            "peer_certificate_sha256": peer_sha256,
            "listen_host": checked["api_tls"]["listen_host"],
            "listen_port": checked["api_tls"]["listen_port"],
        }
        if any(intent[key] != value for key, value in current.items()):
            raise ValueError("API health binding changed during recovery")
        events = _events(state, marker, create=True)
        terminal = _operation(events, intent["operation_id"], intent["request_sha256"])
        if terminal is not None and terminal["kind"] == "Succeeded":
            receipt = _receipt(state, marker)
            if receipt is None or receipt["operation_id"] != intent["operation_id"]:
                raise ValueError("API health receipt changed during recovery")
            (state / "health-failure.json").unlink(missing_ok=True)
            (state / "health-intent.json").unlink()
            _sync(state)
            return {**receipt, "recovered": True}
        if terminal is not None and terminal["kind"] == "Failed":
            failure = _failure(state, marker)
            if failure is None or failure["operation_id"] != intent["operation_id"]:
                raise ValueError("API health failure changed during recovery")
            (state / "health-intent.json").unlink()
            _sync(state)
            raise APIHealthFailure(failure["error_code"])
        return {
            **_complete(state, marker, intent, events, probe, fail_after=fail_after),
            "recovered": True,
        }


def api_health_status(target_root: Path, config: Path):
    target = _target(target_root, mutate=False)
    with _locked(target) as (state, marker):
        values = _bindings(state, marker, target, config, require_current=False)
        _, _, service_sha256, _, _, _, _ = values
        receipt = _receipt(state, marker)
        failure = _failure(state, marker)
        events = _events(state, marker, create=False)
        pending = (state / "health-intent.json").exists()
        if pending:
            _intent(state, marker)
        service_current = (
            _service_failure(state, marker) is None and not (state / "service-intent.json").exists()
        )
        current = (
            service_current
            and failure is None
            and receipt is not None
            and receipt["service_receipt_sha256"] == service_sha256
        )
        return {
            "contract": RECEIPT_CONTRACT,
            "deployment_id": marker["deployment_id"],
            "schema_version": SCHEMA_VERSION,
            "service_receipt_sha256": service_sha256,
            "api_readiness_validated": current,
            "service_reconcile_current": service_current,
            "cluster_readiness_validated": False,
            "gpu_physical_return_validated": False,
            "pending_recovery": pending,
            "failed_acceptance": failure is not None,
            "event_count": len(events),
            "status_is_durable_receipt_only": True,
        }
