"""Durable service-manager reconciliation, failure containment and rollback."""

import hashlib
import json
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from uuid import uuid4

import pytest
from gpu_platform.entrypoints.deployment import SERVICE_COMMANDS
from gpu_platform.entrypoints.deployment_accounts import (
    ACCOUNT_CONTRACT,
    isolated_service_bundle,
)
from gpu_platform.entrypoints.deployment_services import (
    ServiceManagerFailure,
    ServiceReconcileInterrupted,
    host_service_status,
    reconcile_host_services,
    recover_host_services,
    service_reconcile_plan,
)
from test_pilot_deployment import ROOT, private
from test_pilot_host_install import apply, host_root, initialize, render
from test_pilot_service_accounts import ACCOUNTS


class FakeManager:
    def __init__(self, root, state=None, *, fail=None):
        self.root = root
        self.state = state or {
            unit: {"enabled": False, "active": False} for unit in SERVICE_COMMANDS
        }
        self.fail = fail
        self.failed = False
        self.calls = []

    def _failure(self, action, unit=None):
        if not self.failed and self.fail == (action, unit):
            self.failed = True
            raise ServiceManagerFailure(f"fake-{action}-failed")

    def stop(self, unit):
        self.calls.append(("stop", unit))
        self._failure("stop", unit)
        self.state[unit]["active"] = False

    def daemon_reload(self):
        self.calls.append(("daemon-reload", None))
        self._failure("daemon-reload", None)

    def enable(self, unit):
        self.calls.append(("enable", unit))
        self._failure("enable", unit)
        self.state[unit]["enabled"] = True

    def disable(self, unit):
        self.calls.append(("disable", unit))
        self._failure("disable", unit)
        self.state[unit]["enabled"] = False

    def start(self, unit):
        self.calls.append(("start", unit))
        self._failure("start", unit)
        self.state[unit]["active"] = True

    def inspect(self, unit):
        self.calls.append(("inspect", unit))
        self._failure("inspect", unit)
        current = self.state[unit]
        raw = (self.root / "etc/systemd/system" / unit).read_bytes()
        return {
            "unit": unit,
            "enabled": current["enabled"],
            "load_state": "loaded",
            "active_state": "active" if current["active"] else "inactive",
            "sub_state": "running" if current["active"] else "dead",
            "result": "success",
            "exec_main_status": 0,
            "fragment_sha256": hashlib.sha256(raw).hexdigest(),
        }


def materialized(tmp_path):
    _, _, _, _, bundle, result = render(tmp_path / "bundle")
    root = host_root(tmp_path)
    initialize(root, bundle)
    apply(root, bundle, result["bundle_sha256"], None)
    return root, bundle, result


def reconcile(root, manager, expected=None, *, operation_id=None, fail_after=None):
    return reconcile_host_services(
        root,
        expected,
        operation_id or str(uuid4()),
        manager,
        execute=True,
        fail_after=fail_after,
    )


def test_plan_and_status_are_durable_read_only_views(tmp_path):
    root, _, result = materialized(tmp_path)
    plan = service_reconcile_plan(root)
    assert plan["desired_bundle_sha256"] == result["bundle_sha256"]
    assert plan["current_running_bundle_sha256"] is None
    assert plan["service_manager_contacted"] is False
    assert plan["api_readiness_validated"] is False
    assert not (root / "var/lib/gpu-platform/host-install/service-events").exists()
    status = host_service_status(root)
    assert status["status_is_durable_receipt_only"] is True
    assert status["event_count"] == 0


def test_reconcile_uses_stop_reload_enable_start_order_and_process_health(tmp_path):
    root, _, result = materialized(tmp_path)
    manager = FakeManager(root)
    applied = reconcile(root, manager)
    units = list(SERVICE_COMMANDS)
    assert manager.calls[: len(units)] == [("stop", unit) for unit in reversed(units)]
    assert manager.calls[len(units)] == ("daemon-reload", None)
    assert manager.calls[len(units) + 1 :] == [
        item for unit in units for item in (("enable", unit), ("start", unit), ("inspect", unit))
    ]
    assert applied["bundle_sha256"] == result["bundle_sha256"]
    assert applied["service_manager_contacted"] is True
    assert applied["services_started"] is True
    assert applied["process_health_validated"] is True
    assert applied["api_readiness_validated"] is False
    assert applied["cluster_readiness_validated"] is False
    call_count = len(manager.calls)
    status = host_service_status(root)
    assert len(manager.calls) == call_count
    assert status["current_running_bundle_sha256"] == result["bundle_sha256"]
    assert status["event_count"] == 2


@pytest.mark.parametrize(
    "failure",
    ["intent", "stop", "daemon-reload", "partial-start", "receipt", "event"],
)
def test_interrupted_reconcile_recovers_idempotently(tmp_path, failure):
    root, _, result = materialized(tmp_path)
    manager = FakeManager(root)
    with pytest.raises(ServiceReconcileInterrupted):
        reconcile(root, manager, fail_after=failure)
    assert host_service_status(root)["pending_recovery"] is True
    before = len(manager.calls)
    recovered = recover_host_services(root, manager, execute=True)
    assert recovered["bundle_sha256"] == result["bundle_sha256"]
    assert recovered["recovered"] is True
    assert host_service_status(root)["pending_recovery"] is False
    if failure == "event":
        assert len(manager.calls) == before


@pytest.mark.parametrize("action", ["start", "inspect"])
def test_manager_failure_stops_and_disables_first_install_then_allows_retry(tmp_path, action):
    root, _, result = materialized(tmp_path)
    first_unit = next(iter(SERVICE_COMMANDS))
    manager = FakeManager(root, fail=(action, first_unit))
    with pytest.raises(ServiceManagerFailure, match=f"fake-{action}-failed"):
        reconcile(root, manager)
    status = host_service_status(root)
    assert status["failed_reconcile"] is True
    assert status["rollback_required"] is True
    assert status["current_running_bundle_sha256"] is None
    assert all(not value["active"] for value in manager.state.values())
    assert all(not value["enabled"] for value in manager.state.values())
    retry = FakeManager(root, manager.state)
    recovered = reconcile(root, retry, expected=None)
    assert recovered["bundle_sha256"] == result["bundle_sha256"]
    assert host_service_status(root)["failed_reconcile"] is False


@pytest.mark.parametrize("failure", ["failure-receipt", "failure-event"])
def test_interrupted_failure_record_is_recovered_without_lost_terminal_state(tmp_path, failure):
    root, _, result = materialized(tmp_path)
    first_unit = next(iter(SERVICE_COMMANDS))
    manager = FakeManager(root, fail=("start", first_unit))
    with pytest.raises(ServiceReconcileInterrupted):
        reconcile(root, manager, fail_after=failure)
    assert host_service_status(root)["pending_recovery"] is True
    if failure == "failure-receipt":
        recovered = recover_host_services(root, manager, execute=True)
        assert recovered["bundle_sha256"] == result["bundle_sha256"]
        assert host_service_status(root)["failed_reconcile"] is False
    else:
        with pytest.raises(ServiceManagerFailure, match="fake-start-failed"):
            recover_host_services(root, manager, execute=True)
        status = host_service_status(root)
        assert status["pending_recovery"] is False
        assert status["failed_reconcile"] is True


def test_cas_concurrency_replay_and_operation_conflict(tmp_path):
    root, _, result = materialized(tmp_path)
    manager = FakeManager(root)

    def attempt(_):
        try:
            return reconcile(root, manager)
        except ValueError as error:
            return str(error)

    with ThreadPoolExecutor(max_workers=8) as executor:
        values = list(executor.map(attempt, range(8)))
    assert len([value for value in values if isinstance(value, dict)]) == 1
    assert [value for value in values if isinstance(value, str)] == [
        "service reconcile current compare-and-swap failed"
    ] * 7
    operation_id = str(uuid4())
    restarted = reconcile(
        root,
        manager,
        expected=result["bundle_sha256"],
        operation_id=operation_id,
    )
    assert restarted["replay"] is False
    replay = reconcile(
        root,
        manager,
        expected=result["bundle_sha256"],
        operation_id=operation_id,
    )
    assert replay["replay"] is True
    with pytest.raises(ValueError, match="replay conflict"):
        reconcile(root, manager, expected=None, operation_id=operation_id)


def test_failed_upgrade_requires_rematerialized_reviewed_rollback(tmp_path):
    config, _, bin_dir, _, first_bundle, first = render(tmp_path / "bundle")
    second_accounts = {key: value + "2" for key, value in ACCOUNTS.items()}
    account_file = private(
        tmp_path / "bundle/accounts-second.json",
        json.dumps({"contract": ACCOUNT_CONTRACT, "accounts": second_accounts}),
    )
    second_bundle = tmp_path / "bundle/second"
    second = isolated_service_bundle(config, bin_dir, second_bundle, account_file)
    root = host_root(
        tmp_path,
        {**ACCOUNTS, **{f"second-{key}": value for key, value in second_accounts.items()}},
    )
    initialize(root, first_bundle)
    apply(root, first_bundle, first["bundle_sha256"], None)
    manager = FakeManager(root)
    reconcile(root, manager)
    apply(root, second_bundle, second["bundle_sha256"], first["bundle_sha256"])
    failed = FakeManager(
        root,
        manager.state,
        fail=("start", "gpu-platform-user-serving-worker.service"),
    )
    with pytest.raises(ServiceManagerFailure):
        reconcile(root, failed, expected=first["bundle_sha256"])
    status = host_service_status(root)
    assert status["current_running_bundle_sha256"] is None
    assert status["last_known_healthy_bundle_sha256"] == first["bundle_sha256"]
    apply(root, first_bundle, first["bundle_sha256"], second["bundle_sha256"])
    rollback = FakeManager(root, failed.state)
    restored = reconcile(root, rollback, expected=None)
    assert restored["bundle_sha256"] == first["bundle_sha256"]
    assert host_service_status(root)["rollback_required"] is False


def test_recovery_rejects_changed_intent_and_status_rejects_receipt_tamper(tmp_path):
    root, _, _ = materialized(tmp_path)
    manager = FakeManager(root)
    with pytest.raises(ServiceReconcileInterrupted):
        reconcile(root, manager, fail_after="intent")
    state = root / "var/lib/gpu-platform/host-install"
    intent_path = state / "service-intent.json"
    intent = json.loads(intent_path.read_text())
    intent["expected_current"] = "0" * 64
    private(intent_path, json.dumps(intent))
    with pytest.raises(ValueError, match="request binding changed"):
        recover_host_services(root, manager, execute=True)

    other_root, _, _ = materialized(tmp_path / "receipt")
    reconcile(other_root, FakeManager(other_root))
    receipt_path = other_root / "var/lib/gpu-platform/host-install/service-receipt.json"
    receipt = json.loads(receipt_path.read_text())
    receipt["api_readiness_validated"] = True
    private(receipt_path, json.dumps(receipt))
    with pytest.raises(ValueError, match="invalid service reconcile receipt"):
        host_service_status(other_root)


def test_cli_plan_status_and_real_root_execution_gate_do_not_expose_paths(tmp_path):
    root, bundle, _ = materialized(tmp_path)

    def command(*arguments):
        return subprocess.run(
            [sys.executable, "-m", "gpu_platform.entrypoints.deployment", *arguments],
            cwd=ROOT,
            capture_output=True,
            text=True,
            timeout=30,
        )

    plan = command("service-reconcile-plan", "--target-root", str(root))
    status = command("host-service-status", "--target-root", str(root))
    refused = command(
        "reconcile-host-services",
        "--target-root",
        str(root),
        "--expected-current",
        "none",
        "--operation-id",
        str(uuid4()),
        "--execute",
    )
    assert plan.returncode == 0, plan.stderr
    assert status.returncode == 0, status.stderr
    assert refused.returncode == 2
    combined = (
        plan.stdout + plan.stderr + status.stdout + status.stderr + refused.stdout + refused.stderr
    )
    assert str(root) not in combined
    assert str(bundle) not in combined
    assert "private-password" not in combined
