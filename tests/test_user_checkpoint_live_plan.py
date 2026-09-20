import base64
import copy
import json
import sys
import zlib
from pathlib import Path

import pytest
from gpu_platform_contracts.workloads import WorkloadSpec

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from user_checkpoint_live_plan import bootstrap, plan, results, spec, storage_id
from validate_user_checkpoint_live import CheckpointRun, UserCheckpointScope
from validate_user_training_live import UserTrainingScope

TAG = "8321b012ab"


def test_plan_pins_actual_sdk_and_caps_cluster_impact():
    reviewed = plan(TAG)
    assert reviewed == plan(TAG)
    assert reviewed["body"]["bounds"]["gpu"] == 0
    assert reviewed["body"]["bounds"]["training_rank_jobs"] == 6
    assert len(reviewed["body"]["bootstrap"]) == 17  # plus four observed-PV RBAC bindings
    for workload in reviewed["body"]["workloads"]:
        WorkloadSpec.model_validate(workload)
        assert workload["resources"]["gpu_per_node"] == 0
        packed = json.loads(zlib.decompress(base64.b64decode("".join(workload["argv"][2:]))))
        assert set(packed["modules"]) == {"spool", "user_reporting", "user_checkpoint"}
        compile(packed["program"], "user-checkpoint.py", "exec")
    source = spec(TAG, "save")
    assert source["checkpoint"]["storage_id"] == storage_id(TAG)
    assert source["storage_refs"][0]["purpose"] == "checkpoint"
    with pytest.raises(ValueError):
        spec(TAG, "restore")
    for body in bootstrap(TAG):
        if body["kind"] == "ResourceQuota":
            assert body["spec"]["hard"]["persistentvolumeclaims"] == "2"


@pytest.mark.parametrize("fault", ["missing", "duplicate", "weight", "mode", "start", "backend"])
def test_numeric_comparison_rejects_incomplete_or_wrong_restore(fault):
    rows = [
        {
            "rank": rank,
            "mode": "restore",
            "start": 2,
            "stop": 4,
            "weight": 1.875,
            "device": "cpu",
            "backend": "gloo",
        }
        for rank in (0, 1)
    ]

    def logs(values):
        return ["USER_CHECKPOINT_RESULT " + json.dumps(r) for r in values]

    assert results(logs(rows), "restore") == rows
    bad = copy.deepcopy(rows)
    if fault == "missing":
        bad.pop()
    elif fault == "duplicate":
        bad[1]["rank"] = 0
    else:
        bad[0][fault] = {"weight": 1.5, "mode": "baseline", "start": 0, "backend": "nccl"}[fault]
    with pytest.raises(ValueError):
        results(logs(bad), "restore")


def test_checkpoint_scope_keeps_user_configuration_and_observed_volume_uids(monkeypatch):
    scope = UserCheckpointScope.__new__(UserCheckpointScope)
    scope.tag = TAG
    scope.storage = {
        "ranks": [
            {
                "claim_name": f"cp-{r}",
                "claim_uid": f"claim-{r}",
                "volume_name": f"pv-{r}",
                "volume_uid": f"volume-{r}",
            }
            for r in (0, 1)
        ]
    }
    monkeypatch.setattr(
        UserTrainingScope, "execution", lambda self: {"report_profile": "user-training-report-v1"}
    )
    import validate_user_checkpoint_live as module

    class Config:
        def __init__(self, values):
            self.values = values

    monkeypatch.setattr(module, "UserTrainingConfig", Config)
    cfg = scope.execution()
    assert cfg["checkpoint_profile"] == "user-checkpoint-v1"
    assert [
        (r["rank"], r["claim"]["uid"], r["volume"]["uid"]) for r in cfg["references"]["storage"]
    ] == [(0, "claim-0", "volume-0"), (1, "claim-1", "volume-1")]
    assert all(r["storage_id"] == storage_id(TAG) for r in cfg["references"]["storage"])


def test_existing_checkpoint_database_is_never_reopened(tmp_path):
    from types import SimpleNamespace

    run = CheckpointRun.__new__(CheckpointRun)
    run.directory = tmp_path / "agent"
    run.db = SimpleNamespace(data=tmp_path)
    with pytest.raises(ValueError, match="fresh checkpoint"):
        run.open()
