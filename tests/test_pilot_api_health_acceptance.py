"""Pinned HTTPS health acceptance, durable recovery and stale-receipt rejection."""

import hashlib
import json
import ssl
import subprocess
import sys
import threading
from concurrent.futures import ThreadPoolExecutor
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from uuid import uuid4

import pytest
from gpu_platform.entrypoints.deployment_config import load
from gpu_platform.entrypoints.deployment_health import (
    APIHealthFailure,
    APIHealthInterrupted,
    PinnedTLSAPIHealthProbe,
    _certificate_der,
    accept_api_health,
    api_health_acceptance_plan,
    api_health_status,
    recover_api_health,
)
from gpu_platform.entrypoints.deployment_services import ServiceManagerFailure
from test_pilot_deployment import ROOT, deployment
from test_pilot_host_install import apply, host_root, initialize, render
from test_pilot_service_reconcile import FakeManager, reconcile


class FakeProbe:
    def __init__(self, peer_sha256, *, fail_path=None, wrong_body=False):
        self.peer_sha256 = peer_sha256
        self.fail_path = fail_path
        self.wrong_body = wrong_body
        self.calls = []

    def probe(self, path, expected):
        self.calls.append(path)
        if path == self.fail_path:
            raise APIHealthFailure("api-health-connection-failed")
        body = {**expected, **({"status": "wrong"} if self.wrong_body else {})}
        raw = json.dumps(body, sort_keys=True, separators=(",", ":")).encode() + b"\n"
        return {
            "path": path,
            "status": 200,
            "body_sha256": hashlib.sha256(raw).hexdigest(),
            "peer_certificate_sha256": self.peer_sha256,
            "tls_version": "TLSv1.3",
        }


def running(tmp_path):
    config, value, _, _, bundle, result = render(tmp_path / "bundle")
    root = host_root(tmp_path)
    initialize(root, bundle)
    apply(root, bundle, result["bundle_sha256"], None)
    reconcile(root, FakeManager(root))
    peer = hashlib.sha256(_certificate_der(value["api_tls"]["certificate_file"])).hexdigest()
    return root, config, value, result, peer


def accept(root, config, probe, expected=None, *, operation_id=None, fail_after=None):
    return accept_api_health(
        root,
        config,
        expected,
        operation_id or str(uuid4()),
        probe,
        execute=True,
        fail_after=fail_after,
    )


def test_plan_is_read_only_and_success_binds_current_service_config_and_tls(tmp_path):
    root, config, _, result, peer = running(tmp_path)
    plan = api_health_acceptance_plan(root, config)
    assert plan["bundle_sha256"] == result["bundle_sha256"]
    assert plan["network_contacted"] is False
    assert plan["api_readiness_validated"] is False
    assert not (root / "var/lib/gpu-platform/host-install/health-events").exists()

    probe = FakeProbe(peer)
    receipt = accept(root, config, probe)
    assert probe.calls == ["/health/live", "/health/ready"]
    assert receipt["api_readiness_validated"] is True
    assert receipt["cluster_readiness_validated"] is False
    assert receipt["gpu_physical_return_validated"] is False
    status = api_health_status(root, config)
    assert status["api_readiness_validated"] is True
    assert status["event_count"] == 2
    assert status["status_is_durable_receipt_only"] is True


@pytest.mark.parametrize("failure", ["intent", "live", "receipt", "event"])
def test_interruption_recovers_by_rechecking_current_bindings(tmp_path, failure):
    root, config, _, _, peer = running(tmp_path)
    probe = FakeProbe(peer)
    with pytest.raises(APIHealthInterrupted):
        accept(root, config, probe, fail_after=failure)
    assert api_health_status(root, config)["pending_recovery"] is True
    recovered = recover_api_health(root, config, probe, execute=True)
    assert recovered["recovered"] is True
    assert api_health_status(root, config)["pending_recovery"] is False


@pytest.mark.parametrize("failure", ["failure-receipt", "failure-event"])
def test_failed_probe_has_durable_terminal_recovery(tmp_path, failure):
    root, config, _, _, peer = running(tmp_path)
    failing = FakeProbe(peer, fail_path="/health/ready")
    with pytest.raises(APIHealthInterrupted):
        accept(root, config, failing, fail_after=failure)
    if failure == "failure-receipt":
        recovered = recover_api_health(root, config, FakeProbe(peer), execute=True)
        assert recovered["api_readiness_validated"] is True
    else:
        with pytest.raises(APIHealthFailure, match="api-health-connection-failed"):
            recover_api_health(root, config, FakeProbe(peer), execute=True)
        status = api_health_status(root, config)
        assert status["failed_acceptance"] is True
        assert status["pending_recovery"] is False


def test_failure_wrong_snapshot_and_retry_do_not_promote_readiness(tmp_path):
    root, config, _, _, peer = running(tmp_path)
    first = accept(root, config, FakeProbe(peer))
    with pytest.raises(APIHealthFailure, match="api-health-snapshot-invalid"):
        accept(
            root,
            config,
            FakeProbe(peer, wrong_body=True),
            first["service_receipt_sha256"],
        )
    status = api_health_status(root, config)
    assert status["api_readiness_validated"] is False
    assert status["failed_acceptance"] is True
    assert (
        api_health_acceptance_plan(root, config)["current_accepted_service_receipt_sha256"] is None
    )
    with pytest.raises(APIHealthInterrupted):
        accept(root, config, FakeProbe(peer), fail_after="event")
    receipt = recover_api_health(root, config, FakeProbe(peer), execute=True)
    assert receipt["api_readiness_validated"] is True
    assert api_health_status(root, config)["failed_acceptance"] is False


def test_cas_concurrency_replay_and_stale_service_receipt(tmp_path):
    root, config, _, result, peer = running(tmp_path)

    def attempt(_):
        try:
            return accept(root, config, FakeProbe(peer))
        except ValueError as error:
            return str(error)

    with ThreadPoolExecutor(max_workers=8) as executor:
        values = list(executor.map(attempt, range(8)))
    assert len([value for value in values if isinstance(value, dict)]) == 1
    assert [value for value in values if isinstance(value, str)] == [
        "API health current compare-and-swap failed"
    ] * 7
    current = api_health_acceptance_plan(root, config)["current_accepted_service_receipt_sha256"]
    operation_id = str(uuid4())
    accepted = accept(root, config, FakeProbe(peer), current, operation_id=operation_id)
    replay = accept(root, config, FakeProbe(peer), current, operation_id=operation_id)
    assert accepted["replay"] is False and replay["replay"] is True

    reconcile(root, FakeManager(root), expected=result["bundle_sha256"])
    status = api_health_status(root, config)
    assert status["api_readiness_validated"] is False
    assert (
        api_health_acceptance_plan(root, config)["current_accepted_service_receipt_sha256"] is None
    )
    with pytest.raises(ServiceManagerFailure):
        reconcile(
            root,
            FakeManager(root, fail=("start", "gpu-platform-api.service")),
            expected=result["bundle_sha256"],
        )
    failed_status = api_health_status(root, config)
    assert failed_status["service_reconcile_current"] is False
    assert failed_status["api_readiness_validated"] is False


def test_config_service_and_receipt_drift_fail_closed(tmp_path):
    root, config, value, _, peer = running(tmp_path)
    original = config.read_bytes()
    value["oidc"]["audience"] = "changed"
    config.write_text(json.dumps(value))
    config.chmod(0o600)
    with pytest.raises(ValueError, match="not the materialized source"):
        api_health_acceptance_plan(root, config)
    config.write_bytes(original)
    config.chmod(0o600)

    accept(root, config, FakeProbe(peer))
    receipt = root / "var/lib/gpu-platform/host-install/health-receipt.json"
    body = json.loads(receipt.read_text())
    body["cluster_readiness_validated"] = True
    receipt.write_text(json.dumps(body))
    receipt.chmod(0o600)
    with pytest.raises(ValueError, match="invalid API health receipt"):
        api_health_status(root, config)


class HealthHandler(BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"

    def do_GET(self):
        values = {
            "/health/live": {"status": "alive", "profile": "pilot"},
            "/health/ready": {"status": "ready", "profile": "pilot"},
        }
        body = json.dumps(values[self.path], separators=(",", ":")).encode()
        self.send_response(200)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def log_message(self, *args):
        pass


class QuietHTTPServer(ThreadingHTTPServer):
    def handle_error(self, request, client_address):
        pass


def test_real_probe_uses_tls_and_rejects_changed_leaf(tmp_path):
    config, value = deployment(tmp_path)
    certificate = config.parent.joinpath("api.pem").read_bytes()
    assert _certificate_der(certificate + certificate) == _certificate_der(certificate)
    server = QuietHTTPServer(("127.0.0.1", 0), HealthHandler)
    context = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
    context.load_cert_chain(
        value["api_tls"]["certificate_file"], value["api_tls"]["private_key_file"]
    )
    server.socket = context.wrap_socket(server.socket, server_side=True)
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    try:
        value["api_tls"]["listen_port"] = server.server_address[1]
        config.write_text(json.dumps(value))
        config.chmod(0o600)
        probe = PinnedTLSAPIHealthProbe(load(config, "api"))
        live = probe.probe("/health/live", {"status": "alive", "profile": "pilot"})
        ready = probe.probe("/health/ready", {"status": "ready", "profile": "pilot"})
        assert live["tls_version"] in {"TLSv1.2", "TLSv1.3"}
        assert live["peer_certificate_sha256"] == ready["peer_certificate_sha256"]
        probe.peer_sha256 = "0" * 64
        with pytest.raises(APIHealthFailure, match="api-peer-certificate-changed"):
            probe.probe("/health/live", {"status": "alive", "profile": "pilot"})
    finally:
        server.shutdown()
        server.server_close()
        thread.join(timeout=3)


def test_cli_plan_status_and_execution_gate_hide_paths(tmp_path):
    root, config, value, _, _ = running(tmp_path)

    def command(*arguments):
        return subprocess.run(
            [sys.executable, "-m", "gpu_platform.entrypoints.deployment", *arguments],
            cwd=ROOT,
            capture_output=True,
            text=True,
            timeout=30,
        )

    plan = command(
        "api-health-acceptance-plan", "--target-root", str(root), "--config", str(config)
    )
    status = command("api-health-status", "--target-root", str(root), "--config", str(config))
    denied = command(
        "accept-api-health",
        "--target-root",
        str(root),
        "--config",
        str(config),
        "--expected-current",
        "none",
        "--operation-id",
        str(uuid4()),
        "--execute",
    )
    assert plan.returncode == 0, plan.stderr
    assert status.returncode == 0, status.stderr
    assert denied.returncode == 2
    output = (
        plan.stdout + plan.stderr + status.stdout + status.stderr + denied.stdout + denied.stderr
    )
    assert str(root) not in output
    assert str(config) not in output
    assert value["database"]["dsn_files"]["api"] not in output
    assert "private-password" not in output
