"""Per-node native + separately pinned NRI domains, never live GPU authority."""

import copy
import hashlib
import json
import time
from datetime import UTC, datetime
from pathlib import Path
from uuid import uuid4

import pytest
from gpu_platform_agent.authority_acceptance import (
    accept_authority_relay,
    read_authority_acceptance_receipt,
)
from gpu_platform_evidence import canonical
from gpu_platform_evidence.authority_acceptance import (
    NODE_RECEIPT_CONTRACT,
    validate_authority_acceptance_receipt,
)
from test_authority_acceptance import fixture as relay_fixture
from test_quota_accounting import query
from test_runtime_settlement_receipt import post, request, unchanged
from test_serving_observation_bridge_usage import assess
from test_serving_observation_bridge_usage import fixture as usage_fixture
from test_serving_settlement_bridge import (
    bridge_files,
    durable_settlement,
    serving_settlement_bridge,
)
from test_user_serving_metering import metered_user as metered_user


def test_per_node_relay_raw_ACK_restart_and_closed_v2_receipt(tmp_path):
    spec, _, receipt, _, factory = relay_fixture(tmp_path, node_bindings=("a" * 64, "c" * 64))
    result = accept_authority_relay(spec, receipt, remote_factory=factory)
    assert result["contract"] == NODE_RECEIPT_CONTRACT and "authority_binding" not in result
    assert len(result["node_authority_bindings"]) == 2
    assert {v["authority_binding"] for v in result["node_authority_bindings"].values()} == {
        "a" * 64,
        "c" * 64,
    }
    assert result["first_pass_delivered"] == 8 and result["restart_pass_delivered"] == 0
    assert (
        read_authority_acceptance_receipt(receipt, result["receipt_sha256"])["contract"]
        == NODE_RECEIPT_CONTRACT
    )
    assert not result["accounting_eligible"] and not result["physical_gpu_release_claimed"]


@pytest.mark.parametrize(
    "fault", ["missing", "extra-node", "boot", "digest", "global", "authority"]
)
def test_v2_receipt_closed_node_map_and_false_ceiling(tmp_path, fault):
    spec, _, receipt, _, factory = relay_fixture(tmp_path, node_bindings=("a" * 64, "c" * 64))
    value = read_authority_acceptance_receipt(
        receipt, accept_authority_relay(spec, receipt, remote_factory=factory)["receipt_sha256"]
    )
    node = next(iter(value["node_authority_bindings"]))
    if fault == "missing":
        del value["node_authority_bindings"][node]
    elif fault == "extra-node":
        value["node_authority_bindings"][str(uuid4())] = value["node_authority_bindings"][node]
    elif fault == "boot":
        value["node_authority_bindings"][node]["boot_id"] = True
    elif fault == "digest":
        value["node_authority_bindings"][node]["authority_binding"] = "invalid"
    elif fault == "global":
        value["authority_binding"] = "a" * 64
    else:
        value["accounting_eligible"] = True
    with pytest.raises(ValueError):
        validate_authority_acceptance_receipt(value)


@pytest.mark.parametrize("fault", ["binding", "boot", "devices", "key"])
def test_within_node_binding_scope_and_global_key_independence_reject_before_IO(tmp_path, fault):
    spec, value, receipt, _, factory = relay_fixture(tmp_path, node_bindings=("a" * 64, "c" * 64))
    files = [Path(r["registration_file"]) for r in value["sources"]]
    reg = json.loads(files[1].read_bytes())
    if fault == "binding":
        reg["registration"]["authority_binding"] = "d" * 64
    elif fault == "boot":
        reg["registration"]["scope"]["boot_id"] = str(uuid4())
    elif fault == "devices":
        reg["registration"]["devices"] = ["GPU-" + str(uuid4())]
    else:
        reg["registration"]["public_key"] = json.loads(files[0].read_bytes())["registration"][
            "public_key"
        ]
    files[1].write_bytes(canonical(reg))  # TEST public metadata, not raw/real authority.
    calls = []
    with pytest.raises(ValueError):
        accept_authority_relay(spec, receipt, remote_factory=lambda *a, **k: calls.append(a))
    assert not calls and not receipt.exists()


def distinct_usage():
    values = usage_fixture()
    _, links, bundle, _ = values
    for rank in (0, 1):
        runtime = bundle["runtime_sources"][rank]["source"]
        runtime["authority_binding"] = ("d" if rank == 0 else "e") * 64
        links[rank]["body"]["source_authority_binding"] = runtime["authority_binding"]
        bundle["allocations"][rank]["source"]["authority_binding"] = (
            "a" if rank == 0 else "c"
        ) * 64
    return values


def test_distinct_NRI_and_native_node_bindings_use_exact_signed_identity_join():
    values = distinct_usage()
    before = copy.deepcopy(values)
    result = assess(values)
    assert result["state"] == "EligibleForMeteringValidation" and not result["accounting_eligible"]
    assert values == before


@pytest.mark.parametrize(
    "fault", ["pin", "missing", "boot", "pod", "CID", "context", "node", "key"]
)
def test_distinct_domains_never_loosen_original_link_boot_identity_or_independence(fault):
    values = distinct_usage()
    _, links, bundle, _ = values
    if fault == "pin":
        links[0]["body"]["source_authority_binding"] = "f" * 64
    elif fault == "missing":
        del links[0]["body"]["source_authority_binding"]
    elif fault == "boot":
        boot = str(uuid4())
        bundle["allocations"][0]["boot_id"] = boot
        bundle["allocations"][0]["source"]["scope"]["boot_id"] = boot
    elif fault in {"pod", "CID"}:
        bundle["allocations"][0]["pod_uid" if fault == "pod" else "container_id"] = (
            str(uuid4()) if fault == "pod" else "f" * 64
        )
    elif fault == "context":
        links[0]["body"]["context_hash"] = "f" * 64
    elif fault == "node":
        bundle["allocations"][0]["source"]["scope"]["node_uid"] = str(uuid4())
    else:
        bundle["allocations"][0]["source"]["public_key"] = bundle["runtime_sources"][0]["source"][
            "public_key"
        ]
    result = assess(values)
    assert result["state"] == "Ineligible" and result["metering_handoff"] is None


@pytest.fixture
def node_settled(h, metered_user, monkeypatch):
    import test_serving_usage_candidate_adapter as usage
    import test_user_serving_observations as observations
    from test_observation_ingest import registration

    def NRI(marker):
        def make():
            key, reg = registration()
            reg["registration"]["authority_binding"] = marker * 64
            return key, reg

        return make

    monkeypatch.setattr(observations, "registration", NRI("d"))
    monkeypatch.setattr(usage, "registration", NRI("e"))
    observed = observations.observed.__wrapped__(h, metered_user)
    return durable_settlement(h, observed, monkeypatch, native_bindings=("a" * 64, "c" * 64))


def test_full_existing_atomic_metering_credit_bridge_and_runtime_reader_per_node(
    h, node_settled, tmp_path
):
    f = node_settled
    spec, credential, directory, _, authority = bridge_files(h, f, tmp_path)
    assert authority["contract"] == NODE_RECEIPT_CONTRACT
    before = unchanged(h)
    first = serving_settlement_bridge(spec, credential, directory / "first.json")
    second = serving_settlement_bridge(spec, credential, directory / "restart.json")
    assert (
        first["ledger_sha256"] == second["ledger_sha256"]
        and first["credit_charge_microcredits"] > 0
    )
    assert unchanged(h) == before and not first["physical_gpu_release_claimed"]
    ended = datetime.fromisoformat(f["allocation_sources"][0][3]["allocation"]["ended_at"])
    delay = (ended - datetime.now(UTC)).total_seconds()
    assert delay < 10
    if delay > 0:
        time.sleep(delay + 0.01)
    for rank in (0, 1):
        response = post(h, request(f, h, rank))
        assert response.status_code == 200, response.text
    assert unchanged(h) == before


@pytest.mark.parametrize("fault", ["binding", "boot", "swap", "missing", "revoke", "head"])
def test_closed_v2_bridge_rejects_node_alias_or_currentness_drift_without_accounting(
    h, node_settled, tmp_path, fault
):
    f = node_settled
    spec_file, credential, directory, spec, authority = bridge_files(h, f, tmp_path)
    before = unchanged(h)
    mapping = authority["node_authority_bindings"]
    nodes = list(mapping)
    if fault == "binding":
        mapping[nodes[0]]["authority_binding"] = "f" * 64
    elif fault == "boot":
        mapping[nodes[0]]["boot_id"] = str(uuid4())
    elif fault == "swap":
        mapping[nodes[0]], mapping[nodes[1]] = mapping[nodes[1]], mapping[nodes[0]]
    elif fault == "missing":
        del mapping[nodes[0]]
    else:
        row = authority["sources"][0]
        domain = "allocation" if row["kind"] == "allocation" else "release"
        if fault == "revoke":
            query(
                h,
                f"UPDATE control.{domain}_authority_sources SET revoked=true WHERE id=%s",
                (row["source_id"],),
            )
        else:
            query(
                h,
                f"UPDATE control.{domain}_authority_sessions SET head_hash=%s WHERE id=%s",
                ("f" * 64, row["sessions"][0]["session_id"]),
            )
        before = unchanged(h)  # TEST currentness mutation, not accounting.
    path = Path(spec["authority_receipt_file"])
    path.write_bytes(canonical(authority))
    spec["authority_receipt_sha256"] = hashlib.sha256(path.read_bytes()).hexdigest()
    spec_file.write_bytes(canonical(spec))
    with pytest.raises(ValueError):
        serving_settlement_bridge(spec_file, credential, directory / "denied.json")
    assert not (directory / "denied.json").exists() and unchanged(h) == before
