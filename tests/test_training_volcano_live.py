"""Safety boundaries for the opt-in CPU live harness; no cluster access."""

import json
import sys
from pathlib import Path
from types import SimpleNamespace

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import validate_training_volcano_live as live  # noqa: E402


@pytest.mark.parametrize("duration", [0, 61, True, 1.5])
def test_invalid_duration(duration):
    with pytest.raises(ValueError):
        live.probe("ns", "q", "probe", duration)


def test_cpu_scope_and_owner_binding():
    group, jobs = live.probe("ns", "q", "probe")
    assert "nvidia.com/gpu" not in json.dumps([group, jobs])
    for job in jobs:
        spec = job["spec"]["template"]["spec"]
        assert spec["automountServiceAccountToken"] is False
        assert spec["containers"][0]["imagePullPolicy"] == "Never"
        assert spec["containers"][0]["env"][0]["value"] == "void"
        assert spec["schedulerName"] == "volcano"
        assert job["spec"]["activeDeadlineSeconds"] == 90
    group["metadata"]["uid"] = "root-uid"
    bound = live.bind_jobs(jobs, group)
    assert "ownerReferences" not in jobs[0]["metadata"]
    assert bound[1]["metadata"]["ownerReferences"][0]["uid"] == "root-uid"


def test_lost_create_response_keeps_uncertain_intent(tmp_path):
    def call(*args):
        assert (
            json.loads((tmp_path / "result.json").read_text())["intents"][0]["state"] == "Uncertain"
        )
        raise OSError("lost response")

    trial = live.Trial(SimpleNamespace(call=call), tmp_path)
    with pytest.raises(OSError):
        trial.create("/api/v1/namespaces", {"metadata": {"name": trial.ns}})
    assert trial.record["created"] == []
    trial.cleanup()
    assert not trial.record["cleanup_complete"]


def test_cleanup_never_deletes_queue_after_namespace_delete_failure(tmp_path):
    trial = live.Trial(None, tmp_path)
    trial.record["created"] = [
        {"path": trial.base, "uid": "ns"},
        {"path": trial.queues + "/" + trial.queue, "uid": "q"},
    ]
    calls = []

    def remove(item):
        calls.append(item)
        raise OSError("namespace still terminating")

    trial.remove = remove
    trial.cleanup()
    assert calls == trial.record["created"][:1]
    assert not trial.record["cleanup_complete"]


def test_queue_replacement_prevents_write(tmp_path):
    calls = []

    def call(method, path):
        calls.append(method)
        return {"metadata": {"uid": "replacement"}}

    trial = live.Trial(SimpleNamespace(call=call), tmp_path)
    trial.record["created"] = [{"path": trial.queues + "/" + trial.queue, "uid": "original"}]
    with pytest.raises(ValueError, match="Queue replaced"):
        trial.capacity("1")
    assert calls == ["GET"]


def test_cluster_identity_gate_before_any_mutation(tmp_path):
    calls = []

    def call(method, path):
        calls.append(method)
        return {"metadata": {"uid": "other-cluster"}}

    trial = live.Trial(SimpleNamespace(call=call), tmp_path)
    with pytest.raises(ValueError, match="cluster identity"):
        trial.preflight({"ready": True})
    assert calls == ["GET"]
    assert trial.record["created"] == []


def test_delete_has_uid_precondition():
    assert live.delete_options("known-uid")["preconditions"] == {"uid": "known-uid"}
