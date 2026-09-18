"""Safety and evidence failures of the opt-in live journey; no live cluster access."""

import importlib

import pytest


@pytest.fixture
def harness(monkeypatch):
    from pathlib import Path

    monkeypatch.syspath_prepend(str(Path(__file__).resolve().parents[1] / "scripts"))
    return importlib.import_module("validate_inventory_live")


@pytest.mark.parametrize("name", ["postgres", "agent", "config.json", "result.json"])
def test_existing_evidence_is_rejected_before_remote_access(harness, tmp_path, name):
    (tmp_path / name).touch()
    with pytest.raises(ValueError, match="new validation directory"):
        harness.InventoryRun(tmp_path)


def example():
    return {
        "ledger": [{"cpu_millicore_ms": 2500000, "gpu_ms": 0}],
        "hold": {
            "state": "Released",
            "finalized_microcredits": 10000,
            "unconsumed_microcredits": 0,
            "provisional_microcredits": 0,
        },
        "balance": {"held_microcredits": "0", "available_microcredits": "190000"},
        "reconciliation": {"consistent": True},
        "usage": {
            "reserved_cpu_millicores": 0,
            "reserved_gpu_units": 0,
            "reserved_memory_bytes": 0,
        },
    }


def test_cpu_accounting_matches_actual_allocation_and_wallet(harness):
    assert harness.reconcile(example()) == {
        "cpu_millicore_ms": 2500000,
        "charged_microcredits": 10000,
        "gpu_ms": 0,
    }


@pytest.mark.parametrize("fault", ["empty", "gpu", "hold", "charge", "wallet", "quota", "open"])
def test_inconsistent_evidence_cannot_be_reported_passed(harness, fault):
    record = example()
    if fault == "empty":
        record["ledger"] = []
    elif fault == "gpu":
        record["ledger"][0]["gpu_ms"] = 1
    elif fault == "hold":
        record["hold"]["state"] = "Consuming"
    elif fault == "charge":
        record["hold"]["finalized_microcredits"] -= 1
    elif fault == "wallet":
        record["balance"]["available_microcredits"] = "200000"
    elif fault == "quota":
        record["usage"]["reserved_cpu_millicores"] = 250
    elif fault == "open":
        record["reconciliation"]["consistent"] = False
    with pytest.raises(ValueError):
        harness.reconcile(record)
