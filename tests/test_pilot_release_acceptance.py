import hashlib
import json
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from uuid import uuid4

import pytest
from gpu_platform.entrypoints.release_acceptance import (
    BUDGET_FIELDS,
    ENVIRONMENT_IDS,
    GATE_CONTRACT,
    OBJECTIVE_FIELDS,
    PREREQUISITE_GATES,
    RECOVERY_FIELDS,
    RETENTION_FIELDS,
    SPEC_CONTRACT,
    TARGET_FIELDS,
    acceptance_bundle,
    acceptance_plan,
    verify_acceptance_bundle,
)

ROOT = Path(__file__).resolve().parents[1]


def private(path, value):
    path.write_text(value)
    path.chmod(0o600)
    return path


def evidence(tmp_path, name):
    path = private(tmp_path / f"{name}.json", f'{{"synthetic":"{name}-private-marker"}}')
    return {
        "evidence_file": str(path),
        "evidence_sha256": hashlib.sha256(path.read_bytes()).hexdigest(),
    }


def inputs(tmp_path, *, resolved=True):
    tmp_path.mkdir(parents=True, exist_ok=True)
    references = {
        name: evidence(tmp_path, name.lower()) for name in (*ENVIRONMENT_IDS, *PREREQUISITE_GATES)
    }
    target = {
        "tenant_count": 1,
        "team_count": 1,
        "project_count": 2,
        "user_count": 2,
        "worker_nodes": 4,
        "gpu_nodes": 4,
        "gpus_per_node": 1,
        "max_queued_workloads": 4,
        "max_concurrent_training_groups": 1,
        "max_concurrent_serving_groups": 1,
        "training_nodes": 2,
        "training_gpus_per_rank": 1,
        "training_max_seconds": 60,
        "serving_nodes": 2,
        "serving_gpus_per_rank": 1,
        "serving_max_seconds": 870,
        "invocation_slots_per_group": 2,
    }
    objectives = {
        "api_p95_ms": 500,
        "invocation_p95_ms": 1000,
        "state_lag_seconds": 30,
        "eta_freshness_seconds": 30,
        "revocation_seconds": 60,
    }
    retention = {
        "raw_bytes_per_source": 1024 * 1024,
        "raw_total_bytes": 1024 * 1024 * 32,
        "raw_seconds": 86400,
        "audit_seconds": 86400 * 30,
    }
    recovery = {"rpo_seconds": 60, "rto_seconds": 600}
    budget = {
        "repetitions": 2,
        "training_group_runs": 6,
        "serving_group_runs": 6,
        "fault_injection_runs": 14,
        "upgrade_runs": 2,
        "backup_restore_runs": 2,
        "upgrade_seconds_per_run": 300,
        "setup_cleanup_seconds_per_run": 30,
        "gpu_seconds": 37080,
        "wall_seconds": 20460,
        "namespaces": 4,
    }
    if not resolved:
        target = dict.fromkeys(TARGET_FIELDS)
        objectives = dict.fromkeys(OBJECTIVE_FIELDS)
        retention = dict.fromkeys(RETENTION_FIELDS)
        recovery = dict.fromkeys(RECOVERY_FIELDS)
        budget = dict.fromkeys(BUDGET_FIELDS)
    spec_value = {
        "contract": SPEC_CONTRACT,
        "envelope_id": str(uuid4()),
        "revision": 1,
        "target": target,
        "objectives": objectives,
        "retention": retention,
        "recovery": recovery,
        "test_budget": budget,
        "environment": {
            name: {
                "status": "resolved" if resolved else "unresolved",
                **(
                    references[name]
                    if resolved
                    else {"evidence_file": None, "evidence_sha256": None}
                ),
            }
            for name in ENVIRONMENT_IDS
        },
    }
    gate_value = {
        "contract": GATE_CONTRACT,
        "gates": {
            name: {
                "status": "accepted" if resolved else "blocked",
                **(
                    references[name]
                    if resolved
                    else {"evidence_file": None, "evidence_sha256": None}
                ),
            }
            for name in PREREQUISITE_GATES
        },
    }
    spec = private(tmp_path / "support.json", json.dumps(spec_value))
    gates = private(tmp_path / "gates.json", json.dumps(gate_value))
    return spec, gates, spec_value, gate_value


def rewrite(path, value):
    path.write_text(json.dumps(value))
    path.chmod(0o600)


def test_unresolved_inputs_remain_blocked_without_invented_values(tmp_path):
    spec, gates, _, _ = inputs(tmp_path, resolved=False)
    result = acceptance_plan(spec, gates)
    assert result["declared_ready_for_acceptance_run"] is False
    assert result["support_accepted"] is False
    assert result["minimum_test_budget"] is None
    assert len([item for item in result["blockers"] if item.startswith("unresolved:")]) == 50
    assert {item for item in result["blockers"] if item.startswith("gate:")} == {
        f"gate:{name}" for name in PREREQUISITE_GATES
    }


def test_complete_envelope_compiles_exact_minimum_and_never_claims_acceptance(tmp_path):
    spec, gates, _, _ = inputs(tmp_path)
    result = acceptance_plan(spec, gates)
    assert result["declared_ready_for_acceptance_run"] is True
    assert result["support_accepted"] is False
    assert result["evidence_semantics_validated"] is False
    assert result["blockers"] == []
    assert result["minimum_test_budget"] == {
        "training_group_runs": 6,
        "serving_group_runs": 6,
        "fault_injection_runs": 14,
        "upgrade_runs": 2,
        "backup_restore_runs": 2,
        "gpu_seconds": 37080,
        "wall_seconds": 20460,
        "namespaces": 4,
    }


def test_bundle_verifies_sources_and_exact_files(tmp_path):
    spec, gates, _, _ = inputs(tmp_path)
    output = tmp_path / "bundle"
    created = acceptance_bundle(spec, gates, output)
    assert created["declared_ready_for_acceptance_run"] is True
    assert created["support_accepted"] is False
    verified = verify_acceptance_bundle(output, created["bundle_sha256"])
    assert verified["files_verified"] == 4
    assert verified["pinned_inputs_verified"] == 17
    assert verified["cluster_contacted"] is False
    assert {item.name for item in output.iterdir()} == {
        "support-spec.json",
        "gate-register.json",
        "acceptance-plan.json",
        "bundle.json",
    }


@pytest.mark.parametrize(
    "change,reason",
    [
        (lambda value: value["target"].update({"training_nodes": 3}), "current-contract"),
        (lambda value: value["target"].update({"serving_max_seconds": 871}), "first-release"),
        (lambda value: value["target"].update({"gpu_nodes": 1}), "concurrent_gpu_capacity"),
        (lambda value: value["target"].update({"max_queued_workloads": 1}), "below-concurrent"),
        (lambda value: value["test_budget"].update({"gpu_seconds": 1}), "requires-at-least"),
    ],
)
def test_contract_capacity_and_budget_shortfalls_block(tmp_path, change, reason):
    spec, gates, value, _ = inputs(tmp_path)
    change(value)
    rewrite(spec, value)
    result = acceptance_plan(spec, gates)
    assert result["declared_ready_for_acceptance_run"] is False
    assert any(reason in blocker for blocker in result["blockers"])


@pytest.mark.parametrize(
    "change,reason",
    [
        (lambda value: value.update({"unexpected": True}), "exact pilot support"),
        (lambda value: value["target"].update({"tenant_count": True}), "positive integer"),
        (lambda value: value["environment"].pop("ENV-11"), "ENV-01 through ENV-11"),
    ],
)
def test_invalid_support_schema_fails_closed(tmp_path, change, reason):
    spec, gates, value, _ = inputs(tmp_path)
    change(value)
    rewrite(spec, value)
    with pytest.raises(ValueError, match=reason):
        acceptance_plan(spec, gates)


def test_evidence_hash_and_bundle_tamper_fail_closed(tmp_path):
    spec, gates, _, gate_value = inputs(tmp_path)
    gate_value["gates"]["P1-O3"]["evidence_sha256"] = "0" * 64
    rewrite(gates, gate_value)
    with pytest.raises(ValueError, match="hash mismatch"):
        acceptance_plan(spec, gates)

    spec, gates, _, _ = inputs(tmp_path / "second")
    output = tmp_path / "bundle"
    created = acceptance_bundle(spec, gates, output)
    plan = output / "acceptance-plan.json"
    plan.write_bytes(plan.read_bytes() + b"changed")
    plan.chmod(0o600)
    with pytest.raises(ValueError, match="file changed"):
        verify_acceptance_bundle(output, created["bundle_sha256"])


def test_pinned_input_change_fails_after_bundle_creation(tmp_path):
    spec, gates, _, _ = inputs(tmp_path)
    output = tmp_path / "bundle"
    created = acceptance_bundle(spec, gates, output)
    gates.write_text(gates.read_text() + " ")
    gates.chmod(0o600)
    with pytest.raises(ValueError, match="pinned acceptance input changed"):
        verify_acceptance_bundle(output, created["bundle_sha256"])


def test_concurrent_bundle_creation_has_exactly_one_winner(tmp_path):
    spec, gates, _, _ = inputs(tmp_path)
    output = tmp_path / "bundle"

    def create(_):
        try:
            return acceptance_bundle(spec, gates, output)
        except FileExistsError:
            return None

    with ThreadPoolExecutor(max_workers=8) as executor:
        results = list(executor.map(create, range(8)))
    winners = [result for result in results if result is not None]
    assert len(winners) == 1
    verify_acceptance_bundle(output, winners[0]["bundle_sha256"])


def test_cli_output_has_no_paths_or_evidence_content(tmp_path):
    spec, gates, _, _ = inputs(tmp_path)
    output = tmp_path / "bundle"

    def command(*arguments):
        return subprocess.run(
            [sys.executable, "-m", "gpu_platform.entrypoints.deployment", *arguments],
            cwd=ROOT,
            capture_output=True,
            text=True,
            timeout=20,
        )

    plan = command("acceptance-plan", "--spec", str(spec), "--gates", str(gates))
    assert plan.returncode == 0, plan.stderr
    bundle = command(
        "acceptance-bundle",
        "--spec",
        str(spec),
        "--gates",
        str(gates),
        "--output",
        str(output),
    )
    assert bundle.returncode == 0, bundle.stderr
    digest = json.loads(bundle.stdout)["bundle_sha256"]
    verify = command(
        "verify-acceptance-bundle",
        "--directory",
        str(output),
        "--bundle-sha256",
        digest,
    )
    assert verify.returncode == 0, verify.stderr
    combined = (
        plan.stdout + plan.stderr + bundle.stdout + bundle.stderr + verify.stdout + verify.stderr
    )
    assert str(tmp_path) not in combined
    assert "private-marker" not in combined
