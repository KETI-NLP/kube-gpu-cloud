"""Offline review plan must not grant wildcard storage authority or imply observed UIDs."""

import json
import sys
from pathlib import Path
from uuid import uuid4

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from plan_volcano_checkpoint import build


def test_unbound_plan_cannot_claim_execution_readiness():
    value = build("5619a012ab")
    assert len(value["items"]) == 18 and not value["execution_enabled"]
    assert value["storage_bindings"] is None
    assert value["phase"] == "NeedsObservedStorageBindings"
    assert value["limits"]["gpu_limit"] == 2 and value["limits"]["gpu_attempts_max"] == 3
    assert value["limits"]["per_workload_max_allocated_ms"] == 60000
    classes = [i for i in value["items"] if i["kind"] == "StorageClass"]
    assert len(classes) == 1 and classes[0]["parameters"]["numberOfReplicas"] == "2"
    assert not classes[0]["metadata"].get("annotations")


def test_bound_reader_has_only_named_pv_get_and_own_namespace_logs():
    storage = {
        "profile": "rank-pvc-v1",
        "ranks": [
            {
                "claim_name": f"checkpoint-r{i}",
                "claim_uid": str(uuid4()),
                "volume_name": f"actual-pv-{i}",
                "volume_uid": str(uuid4()),
            }
            for i in (0, 1)
        ],
    }
    value = build("5619a012ab", storage)
    assert len(value["items"]) == 22 and not value["execution_enabled"]
    roles = value["items"][-4:]
    assert roles[2]["rules"] == [
        {
            "apiGroups": [""],
            "resources": ["persistentvolumes"],
            "resourceNames": ["actual-pv-0", "actual-pv-1"],
            "verbs": ["get"],
        }
    ]
    assert all(r["verbs"] == ["get"] for r in roles[0]["rules"])
    assert "*" not in json.dumps(roles) and "secrets" not in json.dumps(roles)
    storage["ranks"][0]["claim_name"] = "existing-user-claim"
    with pytest.raises(ValueError):
        build("5619a012ab", storage)
