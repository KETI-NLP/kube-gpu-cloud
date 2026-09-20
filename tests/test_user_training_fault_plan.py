"""No-network plan tests for the bounded lifecycle matrix."""

import base64
import json
import sys
import zlib
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from gpu_platform_contracts.workloads import WorkloadSpec  # noqa: E402
from user_training_fault_plan import CASES, fault_workload, plan  # noqa: E402


@pytest.mark.parametrize("case", list(CASES))
def test_fault_cases_are_cpu_only_and_use_exact_user_code(case):
    spec = WorkloadSpec.model_validate(fault_workload(case))
    assert spec.resources.nodes == 2 and spec.resources.gpu_per_node == 0
    assert spec.max_allocated_seconds == 60 and not spec.storage_refs and not spec.secret_refs
    payload = json.loads(zlib.decompress(base64.b64decode("".join(spec.argv[2:]))))
    assert (
        payload["program"]
        == (
            Path(__file__).resolve().parents[1]
            / "examples/user-workloads/cpu_training_fault_probe.py"
        ).read_text()
    )
    compile(payload["program"], "probe", "exec")
    assert all(len(a) <= 8192 for a in spec.argv)
    assert any(e.name == "TRAINING_CASE" and e.value == case for e in spec.environment)


def test_fault_plan_covers_bounded_effects_and_exact_outcomes():
    result = plan("8221a012ab")
    assert result == plan("8221a012ab")
    assert result["sha256"] != plan("8221b012ab")["sha256"]
    body = result["body"]
    assert len(body["bootstrap"]) == 14 and len(body["workloads"]) == 4
    assert body["bounds"]["jobs_total"] == 8 and body["bounds"]["jobs_concurrent"] == 2
    assert body["bounds"]["host_changes"] == body["bounds"]["pvc"] == body["bounds"]["gpu"] == 0
    assert body["expected_outcomes"] == {
        "cancel": "Cancelled",
        "deadline": "TimedOut",
        "rank-failure": "Failed",
        "restart": "Succeeded",
    }
    with pytest.raises(ValueError):
        fault_workload("arbitrary-command")


def test_single_restart_plan_keeps_global_bounds_and_rejects_duplicate_cases():
    body = plan("8221b012ab", ["restart"])["body"]
    assert len(body["workloads"]) == 1 and body["bounds"]["jobs_total"] == 2
    assert body["expected_outcomes"] == {"restart": "Succeeded"}
    for bad in [[], ["restart", "restart"], ["unknown"]]:
        with pytest.raises(ValueError):
            plan("8221b012ab", bad)


@pytest.mark.parametrize("fault", [None, "preparing", "unobserved", "pod-replaced"])
def test_restart_requires_central_running_and_durable_rank_binding(tmp_path, fault):
    import sqlite3

    from validate_user_training_fault_live import FaultRun

    run = object.__new__(FaultRun)
    run.directory = tmp_path
    state = {
        "ranks": [{"activation_observed": True}, {"activation_observed": fault != "unobserved"}],
        "pod_uids": ["p0", "p1"],
    }
    with sqlite3.connect(tmp_path / "journal.sqlite3") as c:
        c.execute("CREATE TABLE executions(attempt_id TEXT,state TEXT)")
        c.execute("INSERT INTO executions VALUES (?,?)", ("attempt", json.dumps(state)))
    pods = [{"metadata": {"uid": p}} for p in ["p0", "other" if fault == "pod-replaced" else "p1"]]
    row = {"execution": {"phase": "Preparing" if fault == "preparing" else "Running"}}
    assert run.restart_ready("attempt", pods, row) is (fault is None)
