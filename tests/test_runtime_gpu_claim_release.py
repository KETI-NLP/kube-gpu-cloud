"""Real original pidfds/S1/locks/mTLS. Central and GPU proofs are explicit TEST.

Real central API reconciliation is covered separately; no actual GPU/pilot or
physical-return/Unknown/accounting acceptance is claimed by these fixtures.
"""

import io
import json
import os
from concurrent.futures import ThreadPoolExecutor
from copy import copy, deepcopy
from uuid import uuid4

import pytest
import test_runtime_gpu_physical_fact as fixtures
from gpu_platform_agent.authority_relay import AuthorityRemote
from gpu_platform_agent.runtime_gpu_allocation import GPUAllocationError
from gpu_platform_agent.runtime_gpu_current import InstalledGPUCurrent
from gpu_platform_agent.runtime_permission_reader import (
    CentralRuntimePermissions,
    RuntimePermissionRemote,
)
from gpu_platform_agent.runtime_sandbox_process import OriginalNativeCurrentReader
from gpu_platform_evidence import digest
from gpu_platform_evidence import runtime_dispatch as dispatch
from gpu_platform_evidence import runtime_gpu_claim_release as contract
from gpu_platform_evidence import runtime_permissions as permission
from gpu_platform_evidence import runtime_settlement_receipt as receipt
from test_runtime_control_transport import endpoint
from test_runtime_settlement_receipt_contract import values

elf = fixtures.elf
native_setup = fixtures.native_setup
native_os = fixtures.native_os
head = fixtures.head
handler_setup = fixtures.handler_setup
gpu_setup = fixtures.gpu_setup
image_native = fixtures.image_native
inputs = fixtures.inputs
prepared = fixtures.prepared
setup = fixtures.setup
ended = fixtures.ended
target = fixtures.target
certificates = fixtures.certificates
deadline_installed = fixtures.deadline_installed
fence_installed = fixtures.fence_installed
installed = fixtures.installed


@pytest.fixture
def ready(installed, monkeypatch):
    native, _, physical, _, _, controls, *_ = installed
    _, node, issuer, owner, *_ = native
    authority = node.handler.authority
    for producer in (authority.gpu_deadline_fact_issuer, authority.gpu_fence_fact_issuer, physical):
        producer.observe()
    original = authority.current_reader
    current = authority.gpu_installation_reader
    monkeypatch.setattr(InstalledGPUCurrent, "__call__", lambda self, t, op: original(t, op))
    authority.current_reader = current
    # Same concrete composition as bootstrap; OS/GPU positives remain TEST.
    OriginalNativeCurrentReader(authority, node.handler.native, clock=node.handler.clock)
    snapshot = values()[1]["snapshot"]
    target = issuer.target
    snapshot.update(group_id=target.group_id, attempt_id=str(target.binding.attempt_id))
    state = dict(fault=None, calls=[], after=None)

    class TESTCentral:
        def open(self, req, timeout):
            q = json.loads(req.data)
            state["calls"].append(q)
            if state["fault"] == "network":
                raise OSError("TEST credential must not escape")
            stamp = node.handler.clock().isoformat()
            result = dict(
                profile=q["profile"],
                request_sha256=digest(q),
                target_sha256=q["reference"]["target_sha256"],
                custody_sha256=q["reference"]["custody_sha256"],
                observed_at=stamp,
                permission_current=True,
                ownership_current=True,
                **permission.CEILING,
            )
            if q["profile"] == receipt.PROFILE:
                s = snapshot | dict(database_snapshot_at=stamp, settlement_id=q["settlement_id"])
                result.update(
                    central_settlement_approved=True,
                    snapshot=s,
                    snapshot_sha256=digest(s),
                    allocation=deepcopy(
                        authority.journal.state()["gpu_allocation_close"]["snapshot"]["allocation"]
                    ),
                )
                if state["fault"] == "ceiling":
                    result["physical_release_verified"] = True
                if state["fault"] == "allocation":
                    result["allocation"]["container_id"] = "f" * 64
                if state["fault"] == "chain":
                    result["snapshot"]["ledger_sha256"] = "e" * 64
                    result["snapshot_sha256"] = digest(result["snapshot"])
                if state["fault"] == "revoked":
                    result["permission_current"] = False
            else:
                result.update(operation=q["operation"], phase=q["phase"])
            if state["after"]:
                state["after"]()
            return io.BytesIO(json.dumps(result).encode())

    remote = RuntimePermissionRemote(
        AuthorityRemote("allocation", "http://127.0.0.1", "TEST-operator", opener=TESTCentral()),
        clock=node.handler.clock,
    )
    central = CentralRuntimePermissions(
        authority, target, remote, "a" * 64, program=node.handler.native.gpu_spec.program
    )
    central.check_gpu_binding()
    yield native, state, controls, str(uuid4()), central


def kinds(node):
    return [r["body"]["kind"] for r in node.handler.authority.journal.bundle()["records"]]


@pytest.mark.parametrize("stage", ["before", "response"])
@pytest.mark.parametrize(
    "fault", ["bare", "inner", "installed-copy", "authority", "native-copy", "slot", "closed"]
)
def test_claim_release_requires_same_original_native_chain_through_central_IO(ready, stage, fault):
    native, wire, _, settlement, central = ready
    _, node, issuer, owner, *_ = native
    authority = node.handler.authority
    guard = central.original_reader
    installed = guard.original_reader
    assert type(guard) is OriginalNativeCurrentReader
    assert guard is authority.gpu_native_reader
    claims = dict(owner.gpu_claims)
    history = authority.journal.bundle()
    changed = []

    def mutate():
        changed.append(fault)
        if fault == "bare":
            central.original_reader = installed
        elif fault == "inner":
            guard.original_reader = lambda *_: True
        elif fault == "installed-copy":
            guard.original_reader = copy(installed)
        elif fault == "authority":
            guard.authority = None
        elif fault == "native-copy":
            guard.native = copy(guard.native)
        elif fault == "slot":
            authority.gpu_native_reader = None
        else:
            guard.closed = True

    if stage == "before":
        mutate()
    else:
        wire["after"] = mutate
    with pytest.raises(GPUAllocationError):
        issuer.release_claim(settlement)
    assert changed == [fault]
    assert authority.journal.bundle() == history and owner.gpu_claims == claims
    assert issuer.claim_release_thread is None
    assert len(wire["calls"]) == (0 if stage == "before" else 1)


def test_same_original_claim_release_records_once_and_never_regrants_or_accounts(ready):
    native, wire, _, settlement, _ = ready
    _, node, issuer, owner, _, calls, *_ = native
    before, raw = (
        len(calls),
        deepcopy(node.handler.authority.journal.state()["allocation_snapshots"]),
    )
    result = issuer.release_claim(settlement)
    assert result["claim_release_recorded"] and not owner.gpu_claims
    assert all(result[k] is False for k in permission.CEILING)
    assert len(calls) == before
    assert issuer.release_claim(settlement) == result
    assert len({q["nonce"] for q in wire["calls"]}) == len(wire["calls"])
    assert (
        kinds(node).count("GPUClaimReleaseIntent")
        == kinds(node).count("GPUClaimReleaseResult")
        == 1
    )
    assert node.handler.authority.journal.state()["allocation_snapshots"] == raw
    assert issuer.allocate()["retained"] == len(raw) and len(calls) == before
    assert issuer.current() is False


def test_32_competitors_use_same_locks_one_intent_result_and_no_native_effect(ready):
    native, _, _, settlement, _ = ready
    _, node, issuer, owner, _, effects, *_ = native
    before = len(effects)
    with ThreadPoolExecutor(max_workers=8) as pool:
        results = list(pool.map(lambda _: issuer.release_claim(settlement), range(32)))
    assert all(r == results[0] for r in results) and not owner.gpu_claims
    assert len(effects) == before
    assert (
        kinds(node).count("GPUClaimReleaseIntent")
        == kinds(node).count("GPUClaimReleaseResult")
        == 1
    )


@pytest.mark.parametrize("kind", ["GPUClaimReleaseIntent", "GPUClaimReleaseResult"])
@pytest.mark.parametrize("committed", [False, True])
def test_lost_intent_result_reply_repairs_with_fresh_proof_without_retrying_native(
    ready, monkeypatch, kind, committed
):
    native, wire, _, settlement, _ = ready
    _, node, issuer, owner, _, effects, *_ = native
    journal = node.handler.authority.journal
    append = journal.append
    fired = []

    def lost(k, *args):
        if k == kind and not fired:
            fired.append(True)
            if committed:
                append(k, *args)
            raise OSError("TEST sensitive failure")
        return append(k, *args)

    monkeypatch.setattr(journal, "append", lost)
    before = len(effects)
    with pytest.raises(GPUAllocationError, match="^RuntimeGPUAllocationRejected$"):
        issuer.release_claim(settlement)
    assert fired and issuer.claim_release_thread is None
    monkeypatch.setattr(journal, "append", append)
    # Metadata re-entry keeps SAME owner/pidfds/native producer; it is not
    # whole-host replacement recovery from an empty owner/index.
    old_calls = len(wire["calls"])
    assert issuer.release_claim(settlement)["claim_release_recorded"]
    assert len(wire["calls"]) > old_calls and not owner.gpu_claims and len(effects) == before
    assert (
        kinds(node).count("GPUClaimReleaseIntent")
        == kinds(node).count("GPUClaimReleaseResult")
        == 1
    )


@pytest.mark.parametrize(
    "fault",
    [
        "network",
        "ceiling",
        "allocation",
        "revoked",
        "native",
        "foreign",
        "no-physical",
        "no-central",
        "ref",
    ],
)
def test_failure_preserves_original_claim_and_signed_history(ready, fault):
    native, wire, controls, settlement, central = ready
    _, node, issuer, owner, *_ = native
    if fault == "native":
        controls["driver_fault"] = True
    elif fault == "foreign":
        owner.gpu_claims[next(iter(owner.gpu_claims))] = ("TEST foreign owner",)
    elif fault == "no-physical":
        node.handler.authority.gpu_physical_fact_issuer = None
    elif fault == "no-central":
        node.handler.authority.current_reader = central.original_reader
    elif fault == "ref":
        central.ref = central.ref | dict(custody_sha256="f" * 64)
    else:
        wire["fault"] = fault
    before, claims = node.handler.authority.journal.bundle(), dict(owner.gpu_claims)
    with pytest.raises(GPUAllocationError):
        issuer.release_claim(settlement)
    assert node.handler.authority.journal.bundle() == before and owner.gpu_claims == claims


def test_revocation_after_durable_intent_holds_claim_until_new_current_read(ready, monkeypatch):
    native, wire, _, settlement, _ = ready
    _, node, issuer, owner, *_ = native
    append = node.handler.authority.journal.append

    def revoke(kind, *args):
        result = append(kind, *args)
        if kind == "GPUClaimReleaseIntent":
            wire["fault"] = "revoked"
        return result

    monkeypatch.setattr(node.handler.authority.journal, "append", revoke)
    claims = dict(owner.gpu_claims)
    with pytest.raises(GPUAllocationError):
        issuer.release_claim(settlement)
    assert owner.gpu_claims == claims and "GPUClaimReleaseResult" not in kinds(node)
    wire["fault"] = None
    assert issuer.release_claim(settlement)["claim_release_recorded"] and not owner.gpu_claims


def test_completed_replay_cannot_remove_new_claim_or_use_another_settlement(ready):
    native, _, _, settlement, _ = ready
    _, node, issuer, owner, *_ = native
    first = issuer.release_claim(settlement)
    owner.gpu_claims.update({g: ("TEST new owner",) for g in node.handler.native.gpu_spec.devices})
    claims = dict(owner.gpu_claims)
    assert issuer.release_claim(settlement) == first and owner.gpu_claims == claims
    with pytest.raises(GPUAllocationError):
        issuer.release_claim(str(uuid4()))
    assert owner.gpu_claims == claims


def test_signed_replay_rejects_result_without_intent_or_mutated_receipt(ready):
    native, _, _, settlement, _ = ready
    journal = native[1].handler.authority.journal
    with pytest.raises(ValueError):
        journal.append(
            "GPUClaimReleaseResult",
            "a" * 64,
            dict(profile=contract.PROFILE, intent_sha256="b" * 64),
        )
    native[2].release_claim(settlement)
    bundle = journal.bundle()
    rows = bundle["records"]
    key = journal.key
    for row in rows:
        if row["body"]["kind"] == "GPUClaimReleaseIntent":
            body = deepcopy(row["body"])
            body["payload"]["receipt"]["physical_release_verified"] = True
            body["payload_sha256"] = digest(body["payload"])
            row.update(dispatch.signed(key, dispatch.JOURNAL, body))
            break
    with pytest.raises(ValueError):
        dispatch.replay(bundle, journal.binding, bundle["journal_key"])


def test_fork_denies_before_touching_original_locks(ready):
    issuer, settlement = ready[0][2], ready[3]
    pid = os.fork()
    if pid == 0:
        try:
            issuer.release_claim(settlement)
        except GPUAllocationError:
            os._exit(91)
        os._exit(92)
    assert os.waitpid(pid, 0)[1] == 91 * 256
    assert ready[0][3].gpu_claims


def test_authenticated_control_uses_exact_settlement_only_claim_schema(ready, certificates):
    native, _, _, settlement, _ = ready
    node = native[1]
    request = dict(
        operation="claim-release",
        target_sha256=node.target_sha256,
        custody_sha256=node.custody_sha256,
        settlement_id=settlement,
    )
    with endpoint(node, certificates) as (client, *_):
        assert client.dispatch(request)["claim_release_recorded"]
        assert client.dispatch(request)["native_invoked"] is False
    from gpu_platform_agent.runtime_control_transport import request_valid

    for invalid in (
        request | dict(settlement_id="invalid"),
        {k: v for k, v in request.items() if k != "settlement_id"},
        request | dict(extra=True),
        request | dict(operation="state"),
    ):
        with pytest.raises(ValueError):
            request_valid(invalid)


def test_original_sqlite_journal_reopen_after_CAS_loss_keeps_same_native_owner(ready, monkeypatch):
    from gpu_platform_agent.boundary_journal import SignedDispatchJournal

    native, _, _, settlement, _ = ready
    _, node, issuer, owner, *_ = native
    journal = node.handler.authority.journal
    append = journal.append

    def lost(kind, *args):
        if kind == "GPUClaimReleaseResult":
            raise OSError("TEST result IO lost after CAS")
        return append(kind, *args)

    monkeypatch.setattr(journal, "append", lost)
    with pytest.raises(GPUAllocationError):
        issuer.release_claim(settlement)
    assert not owner.gpu_claims and journal.state().get("gpu_claim_release_result") is None
    # Reopen the durable database, not a new owner/creator/claim index or process.
    journal.close()
    reopened = SignedDispatchJournal(
        journal.directory, journal.binding, journal.key, contract=dispatch, threadsafe=True
    )
    journal.db = reopened.db
    journal.lock = reopened.lock
    monkeypatch.setattr(journal, "append", append)
    assert issuer.release_claim(settlement)["claim_release_recorded"]
    assert (
        kinds(node).count("GPUClaimReleaseIntent")
        == kinds(node).count("GPUClaimReleaseResult")
        == 1
    )


@pytest.mark.parametrize(
    "fault",
    ["native-after-response", "lease-after-response", "source-after-response", "slow-final-census"],
)
def test_loss_during_final_native_checks_cannot_use_pre_IO_positive(ready, fault):
    from datetime import timedelta

    native, wire, controls, settlement, _ = ready
    prepared, node, issuer, owner, lease, *_ = native
    claims = dict(owner.gpu_claims)

    def after():
        if fault == "native-after-response":
            controls["driver_fault"] = True
        elif fault == "lease-after-response":
            lease._lost = True
        elif fault == "source-after-response":
            node.handler.authority.gpu_physical_fact_issuer.source.close()
        else:
            prepared[5][0] += timedelta(seconds=11)

    wire["after"] = after
    with pytest.raises(GPUAllocationError):
        issuer.release_claim(settlement)
    assert owner.gpu_claims == claims and "GPUClaimReleaseIntent" not in kinds(node)


def test_completed_history_does_not_require_stopped_driver_or_create_new_fact(ready):
    native, _, _, settlement, _ = ready
    issuer = native[2]
    first = issuer.release_claim(settlement)
    before = native[1].handler.authority.journal.bundle()
    native[3].gpu_driver_inventory.closed = True
    assert issuer.release_claim(settlement) == first
    assert native[1].handler.authority.journal.bundle() == before


@pytest.mark.parametrize(
    "claims,expected", [({"a": "original", "b": "original"}, {}), ({"b": "original"}, {}), ({}, {})]
)
def test_two_device_batch_index_repair_is_not_physical_authority(claims, expected):
    from gpu_platform_agent.runtime_gpu_claim_release import _cas_remove

    _cas_remove(claims, ["a", "b"], "original")
    assert claims == expected


def test_foreign_second_device_denies_before_removing_any_original_entry():
    from gpu_platform_agent.runtime_gpu_claim_release import _cas_remove

    claims = {"a": "original", "b": "foreign", "unrelated": "other"}
    before = dict(claims)
    with pytest.raises(GPUAllocationError):
        _cas_remove(claims, ["a", "b"], "original")
    assert claims == before


def test_slow_final_current_callback_expires_central_receipt_after_transport():
    from datetime import datetime, timedelta

    from gpu_platform_agent.runtime_permission_reader import RuntimePermissionError

    query, response = values()
    t = datetime.fromisoformat(response["observed_at"])
    clocks = iter([t, t, t + timedelta(seconds=11)])

    class TESTCentral:
        def open(self, req, timeout):
            q = json.loads(req.data)
            return io.BytesIO(json.dumps(response | {"request_sha256": digest(q)}).encode())

    remote = RuntimePermissionRemote(
        AuthorityRemote("allocation", "http://127.0.0.1", "TEST", opener=TESTCentral()),
        clock=lambda: next(clocks),
    )
    with pytest.raises(RuntimePermissionError):
        remote.settlement_receipt(query["reference"], query["settlement_id"], current=lambda: None)


@pytest.mark.parametrize("lost_ACK", [False, True])
def test_original_parent_FDs_retired_only_after_existing_durable_claim_result(
    ready, monkeypatch, lost_ACK
):
    from gpu_platform_agent import runtime_native_fd_custody as publication

    native, state, _, settlement, _ = ready
    _, node, issuer, owner, *_ = native
    calls = []

    class TESTPublisher:
        def retire(self, runtime, supplied):
            assert runtime is owner and supplied is node
            journal = node.handler.authority.journal.state()
            assert journal.get("gpu_claim_release_intent") and journal.get(
                "gpu_claim_release_result"
            )
            assert not owner.gpu_claims
            calls.append(journal["gpu_claim_release_result"])
            if lost_ACK:
                raise OSError("TEST metadata retirement ACK lost")

    monkeypatch.setattr(publication, "publisher_for", lambda _: (TESTPublisher(), owner))
    if lost_ACK:
        with pytest.raises(GPUAllocationError):
            issuer.release_claim(settlement)
        assert node.handler.authority.journal.state().get("gpu_claim_release_result")
    else:
        issuer.release_claim(settlement)
        issuer.release_claim(settlement)  # Existing central receipt rechecked, no second CAS.
    assert len(calls) == (1 if lost_ACK else 2)
