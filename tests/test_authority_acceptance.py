"""Authority relay acceptance is restart-safe and never authorizes accounting."""

import json
import os
from concurrent.futures import ThreadPoolExecutor
from datetime import UTC, datetime, timedelta
from uuid import uuid4

import pytest
from gpu_platform_agent.allocation_outbox import AllocationOutbox
from gpu_platform_agent.authority_acceptance import (
    RECEIPT_CONTRACT,
    SPEC_CONTRACT,
    _private_receipt_target,
    _write_receipt,
    accept_authority_relay,
    read_authority_acceptance_receipt,
)
from gpu_platform_agent.release_outbox import ReleaseOutbox
from gpu_platform_evidence import canonical, generate
from test_allocation_authority_provider import snapshot
from test_allocation_outbox import Remote as AllocationRemote
from test_release_authority import allocation, release_fact, source_registration
from test_release_outbox import Remote as ReleaseRemote


def allocation_source(cluster_uid, node_uid, boot_id, binding, device):
    private, public = generate()
    return private, {
        "registration": {
            "source_id": str(uuid4()),
            "epoch": str(uuid4()),
            "revision": 1,
            "profile": "allocation-authority-v1",
            "build_digest": "a" * 64,
            "public_key": public,
            "principal": "allocation-" + str(uuid4()),
            "scope": {
                "cluster_uid": cluster_uid,
                "node_uid": node_uid,
                "boot_id": boot_id,
            },
            "authority_binding": binding,
            "devices": [device],
            "capabilities": ["allocation_authority"],
            "revoked": False,
        }
    }


def fixture(tmp_path, *, node_bindings=None):
    cluster_uid = str(uuid4())
    nodes = [str(uuid4()), str(uuid4())]
    boots = [str(uuid4()), str(uuid4())]
    devices = ["GPU-" + str(uuid4()), "GPU-" + str(uuid4())]
    binding = "b" * 64
    now = datetime.now(UTC)
    context = {
        "now": now,
        "deadline": now + timedelta(seconds=60),
        "binding": {
            "cluster_uid": cluster_uid,
            "ranks": [{"node_uid": node} for node in nodes],
        },
        "group": {"id": str(uuid4()), "attempt_id": str(uuid4())},
        "pods": [str(uuid4()), str(uuid4())],
        "resources": {"gpu": 1, "cpu": 250, "memory": 268435456},
    }
    sources, remotes = [], {}

    def retain(kind, key, registered, value):
        index = len(sources)
        directory = tmp_path / f"source-{index}"
        directory.mkdir(mode=0o700)
        cls = AllocationOutbox if kind == "allocation" else ReleaseOutbox
        box = cls(directory, registered, key)
        try:
            box.append(value)
        finally:
            box.close()
        registration = tmp_path / f"registration-{index}.json"
        registration.write_bytes(canonical(registered))
        registration.chmod(0o644)
        token = tmp_path / f"token-{index}"
        token_value = "token-" + str(uuid4())
        token.write_text(token_value)
        token.chmod(0o600)
        remote = AllocationRemote(registered) if kind == "allocation" else ReleaseRemote(registered)
        remotes[token_value] = remote
        sources.append(
            {
                "kind": kind,
                "directory": str(directory),
                "registration_file": str(registration),
                "token_file": str(token),
            }
        )

    for rank in range(2):
        binding = node_bindings[rank] if node_bindings is not None else "b" * 64
        key, registered = allocation_source(
            cluster_uid, nodes[rank], boots[rank], binding, devices[rank]
        )
        retain("allocation", key, registered, snapshot(context, registered, rank=rank))
        for capability in ("launch_fence", "independent_deadline", "physical_release"):
            key, registered = source_registration(
                context,
                capability,
                rank,
                binding=binding,
                allocation_row={
                    "boot_id": boots[rank],
                    "device_uuids": [devices[rank]],
                },
            )
            retain(
                "release",
                key,
                registered,
                release_fact(context, registered, allocation(context, registered, rank)),
            )
    spec_value = {
        "contract": SPEC_CONTRACT,
        "run_id": str(uuid4()),
        "server": "http://127.0.0.1:8443",
        "ca_file": None,
        "ca_sha256": None,
        "sources": sources,
    }
    spec = tmp_path / "spec.json"
    spec.write_bytes(canonical(spec_value))
    spec.chmod(0o600)
    receipt_directory = tmp_path / "receipt"
    receipt_directory.mkdir(mode=0o700)

    def remote_factory(kind, server, token, **kwargs):
        assert server == spec_value["server"]
        assert kwargs == {"ca_file": None, "ca_sha256": None}
        remote = remotes[token]
        assert (kind == "allocation") == isinstance(remote, AllocationRemote)
        return remote

    return spec, spec_value, receipt_directory / "accepted.json", remotes, remote_factory


def test_exact_source_set_flushes_reopens_and_writes_non_authoritative_receipt(tmp_path):
    spec, value, receipt, _, factory = fixture(tmp_path)
    result = accept_authority_relay(spec, receipt, remote_factory=factory)
    assert result["contract"] == RECEIPT_CONTRACT
    assert result["run_id"] == value["run_id"]
    assert result["source_count"] == result["first_pass_delivered"] == 8
    assert result["restart_pass_delivered"] == 0
    assert result["central_currentness_verified"] is True
    assert result["raw_head_ack_verified"] is True
    assert result["restart_lookup_before_retry_verified"] is True
    assert result["user_lws_execution_verified"] is False
    assert result["accounting_eligible"] is False
    assert result["release_verified"] is False
    assert result["settlement_authorized"] is False
    assert result["physical_gpu_release_claimed"] is False
    assert result["p1_o3_live_accepted"] is False
    assert receipt.stat().st_mode & 0o777 == 0o600
    raw = receipt.read_bytes()
    assert canonical(json.loads(raw)) == raw
    assert b"token-" not in raw and str(tmp_path).encode() not in raw
    assert len(result["sources"]) == 8
    assert all(row["sessions"][0]["fully_acknowledged"] for row in result["sources"])
    reopened = read_authority_acceptance_receipt(receipt, result["receipt_sha256"])
    assert reopened["run_id"] == value["run_id"]
    with pytest.raises(ValueError, match="HashMismatch"):
        read_authority_acceptance_receipt(receipt, "0" * 64)
    with pytest.raises(ValueError, match="ReceiptExists"):
        accept_authority_relay(spec, receipt, remote_factory=factory)


def test_response_loss_is_recovered_by_lookup_on_next_acceptance_run(tmp_path):
    spec, _, receipt, remotes, factory = fixture(tmp_path)
    first = next(iter(remotes.values()))
    first.lose = True
    with pytest.raises(RuntimeError, match="response lost"):
        accept_authority_relay(spec, receipt, remote_factory=factory)
    assert not receipt.exists()
    result = accept_authority_relay(spec, receipt, remote_factory=factory)
    assert result["restart_pass_delivered"] == 0
    assert result["raw_head_ack_verified"] is True


@pytest.mark.parametrize(
    "change",
    [
        lambda result: result.update({"current_registration": False}),
        lambda result: result.update({"source_id": str(uuid4())}),
    ],
)
def test_currentness_or_identity_drift_after_flush_blocks_receipt(tmp_path, change):
    spec, _, receipt, remotes, factory = fixture(tmp_path)
    remote = next(iter(remotes.values()))
    original = remote.get_session
    calls = 0

    def revoked(session):
        nonlocal calls
        calls += 1
        result = original(session)
        if calls >= 2 and result is not None:
            change(result)
        return result

    remote.get_session = revoked
    with pytest.raises(ValueError, match="RemoteSessionConflict|CentralHeadChanged"):
        accept_authority_relay(spec, receipt, remote_factory=factory)
    assert not receipt.exists()


@pytest.mark.parametrize(
    "change,match",
    [
        (lambda value: value["sources"].pop(), "ExactAuthoritySourceSetRequired"),
        (
            lambda value: value["sources"][0].update({"kind": "release"}),
            "InvalidReleaseAuthority|SourceKind|ExactAuthority",
        ),
        (lambda value: value.update({"server": "http://authority.example"}), "FixedAuthority"),
        (lambda value: value.update({"unexpected": True}), "InvalidAuthorityAcceptanceSpec"),
    ],
)
def test_spec_shape_source_set_and_origin_fail_before_remote_contact(tmp_path, change, match):
    spec, value, receipt, _, factory = fixture(tmp_path)
    change(value)
    spec.write_bytes(canonical(value))
    calls = []

    def forbidden(*args, **kwargs):
        calls.append((args, kwargs))
        return factory(*args, **kwargs)

    with pytest.raises(ValueError, match=match):
        accept_authority_relay(spec, receipt, remote_factory=forbidden)
    assert calls == []
    assert not receipt.exists()


def test_private_inputs_and_new_private_receipt_parent_are_required(tmp_path):
    spec, _, receipt, _, factory = fixture(tmp_path)
    spec.chmod(0o640)
    with pytest.raises(ValueError, match="PrivateAuthorityInputRequired"):
        accept_authority_relay(spec, receipt, remote_factory=factory)
    spec.chmod(0o600)
    receipt.parent.chmod(0o750)
    with pytest.raises(ValueError, match="PrivateAuthorityReceiptDirectoryRequired"):
        accept_authority_relay(spec, receipt, remote_factory=factory)


def test_receipt_name_has_one_concurrent_winner(tmp_path):
    directory = tmp_path / "receipts"
    directory.mkdir(mode=0o700)
    path = directory / "accepted.json"
    targets = [_private_receipt_target(path) for _ in range(2)]
    receipt = {"contract": RECEIPT_CONTRACT, "accounting_eligible": False}

    def write(target):
        item, parent = target
        try:
            return _write_receipt(item, parent, receipt)
        except FileExistsError:
            return "lost"
        finally:
            os.close(parent)

    with ThreadPoolExecutor(max_workers=2) as pool:
        results = list(pool.map(write, targets))
    assert results.count("lost") == 1
    assert len([value for value in results if value != "lost"]) == 1
    assert path.stat().st_mode & 0o777 == 0o600
