"""Log readiness is a bounded injection gate, never accounting/release authority."""

import copy
import json
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from gpu_platform_agent.volcano_probe import PROFILE
from validate_volcano_probe_live import plan, readiness


def fixture():
    pods, logs = [], []
    for rank in (0, 1):
        pods.append(
            {
                "metadata": {"uid": f"pod{rank}", "labels": {"gpu-platform.dev/rank": str(rank)}},
                "status": {"phase": "Running"},
            }
        )
        event = {
            "profile": PROFILE,
            "event": "GPUReady",
            "rank": rank,
            "attempt_id": "attempt",
            "pod_uid": f"pod{rank}",
            "wait_seconds": 20,
        }
        logs.append(
            {
                "pod_uid": f"pod{rank}",
                "rank": str(rank),
                "available": True,
                "text": "unrelated line\n" + json.dumps(event),
            }
        )
    return pods, logs


def test_ready_requires_both_bound_events():
    pods, logs = fixture()
    result = readiness("attempt", pods, logs)
    assert len(result["events"]) == 2
    assert not readiness("other-attempt", pods, logs)


@pytest.mark.parametrize(
    "mutation",
    [
        "one-rank",
        "unavailable",
        "foreign-uid",
        "foreign-profile",
        "duplicate-ready",
        "collective-started",
        "deleting",
        "terminal",
        "duplicate-pod",
        "bad-rank",
    ],
)
def test_unsafe_readiness_is_not_an_injection_gate(mutation):
    pods, logs = fixture()
    if mutation == "one-rank":
        logs.pop()
    elif mutation == "unavailable":
        logs[1]["available"] = False
    elif mutation == "foreign-uid":
        logs[1]["text"] = logs[1]["text"].replace("pod1", "other-pod")
    elif mutation == "foreign-profile":
        logs[1]["text"] = logs[1]["text"].replace(PROFILE, "ddp-smoke-v1")
    elif mutation == "duplicate-ready":
        logs[1]["text"] += "\n" + logs[1]["text"]
    elif mutation == "collective-started":
        logs[1]["text"] += "\n" + json.dumps({"profile": PROFILE, "event": "CollectiveStarting"})
    elif mutation == "deleting":
        pods[1]["metadata"]["deletionTimestamp"] = "now"
    elif mutation == "terminal":
        pods[1]["status"]["phase"] = "Succeeded"
    elif mutation == "duplicate-pod":
        pods.append(copy.deepcopy(pods[1]))
    else:
        logs[1]["text"] = logs[1]["text"].replace('"rank": 1', '"rank": true')
    assert readiness("attempt", pods, logs) is None


def test_reviewed_probe_plan_never_expands_budget_or_rbac():
    value = plan("5519a012ab")
    assert len(value["items"]) == 15
    assert value["attempts_max"] == 1 and value["rank_jobs_max"] == value["gpu_limit"] == 2
    assert value["per_attempt_max_allocated_ms"] == 60000
    assert value["credit_grant_microcredits"] == 1000000
    assert "pods/exec" not in json.dumps(value["items"])


def test_terminal_log_unavailability_is_explicit_not_negative_proof():
    from validate_volcano_probe_live import ProbeRun

    run = object.__new__(ProbeRun)
    run.logs = lambda pods: [{"pod_uid": "p1", "available": False, "text": ""}]
    record = {
        "injection": {
            "gpu_readiness": {"events": [{}, {}]},
            "dispatch_monotonic_ns": 10,
            "response_monotonic_ns": 20,
            "preconditions": {"uid": "p1"},
        },
        "pods": [
            {
                "metadata": {"uid": f"p{i}"},
                "status": {
                    "containerStatuses": [
                        {"state": {"terminated": {"exitCode": 137, "finishedAt": "fixture"}}}
                    ]
                },
            }
            for i in (0, 1)
        ],
    }
    run.validate_rank_loss(record)
    assert (
        record["fault_acceptance"]["target_collective_start_at_terminal"]
        == "UnknownLogsUnavailable"
    )
    assert record["fault_acceptance"]["target_exit_code"] == 137
    record["pods"][1]["status"]["containerStatuses"][0]["state"]["terminated"]["exitCode"] = 0
    with pytest.raises(ValueError, match="completion race"):
        run.validate_rank_loss(record)


@pytest.mark.parametrize("change", ["attempt", "phase", "outcome", "release"])
def test_finalization_refuses_nonterminal_or_other_incident(change):
    from types import SimpleNamespace

    from validate_volcano_probe_live import finalize

    view = {
        "attempt_id": "same",
        "phase": "Finished",
        "outcome": "Failed",
        "release_state": "ReleaseVerified",
    }
    altered = dict(view)
    key = {
        "attempt": "attempt_id",
        "phase": "phase",
        "outcome": "outcome",
        "release": "release_state",
    }[change]
    altered[key] = "other"
    run = SimpleNamespace(request=lambda *args, **kwargs: altered)
    with pytest.raises(ValueError, match="terminal incident changed"):
        finalize(run, {"submission": {"workload_id": "workload"}, "final": view})
