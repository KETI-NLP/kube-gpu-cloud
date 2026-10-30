"""Original local S1/CAS with explicit TEST native and central receipt ports.

No real GPU, central acceptance, ledger or Unknown modification is claimed.
"""

import io
import json
from concurrent.futures import ThreadPoolExecutor
from copy import deepcopy
from uuid import uuid4

import pytest
import test_runtime_gpu_operational_fact as fixtures
from gpu_platform_agent.authority_relay import AuthorityRemote
from gpu_platform_agent.runtime_gpu_allocation import GPUAllocationError
from gpu_platform_agent.runtime_gpu_current import InstalledGPUCurrent
from gpu_platform_agent.runtime_permission_reader import (
    CentralRuntimePermissions,
    RuntimePermissionRemote,
)
from gpu_platform_agent.runtime_sandbox_process import OriginalNativeCurrentReader
from gpu_platform_evidence import digest
from gpu_platform_evidence import runtime_gpu_claim_release as contract
from gpu_platform_evidence import runtime_permissions as permission
from gpu_platform_evidence import runtime_settlement_receipt as receipt
from gpu_platform_evidence.operational_release import BASIS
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
target = fixtures.target
selected_source = fixtures.selected_source
operating = fixtures.operating


@pytest.fixture
def ready(operating, monkeypatch):
    o = operating
    producer = fixtures.producer(o)
    producer.observe()
    authority = o.node.handler.authority
    original = authority.current_reader
    installed = authority.gpu_installation_reader
    monkeypatch.setattr(InstalledGPUCurrent, "__call__", lambda self, t, op: original(t, op))
    authority.current_reader = installed
    OriginalNativeCurrentReader(authority, o.node.handler.native, clock=o.node.handler.clock)
    snapshot = values()[1]["snapshot"]
    snapshot.update(
        group_id=o.issuer.target.group_id,
        attempt_id=str(o.issuer.target.binding.attempt_id),
        basis=BASIS,
        physical_backing_verified=False,
        operating_history_sha256="d" * 64,
    )
    wire = dict(calls=[], fault=None, reads=0)

    class TESTCentral:
        def open(self, req, timeout):
            q = json.loads(req.data)
            wire["calls"].append(q)
            if wire["fault"] == "network":
                raise OSError("TEST private transport failure")
            stamp = o.node.handler.clock().isoformat()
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
            if q["profile"] == receipt.OPERATING_PROFILE:
                wire["reads"] += 1
                s = snapshot | dict(database_snapshot_at=stamp, settlement_id=q["settlement_id"])
                result.update(
                    central_settlement_approved=True,
                    snapshot=s,
                    snapshot_sha256=digest(s),
                    allocation=deepcopy(
                        authority.journal.state()["gpu_allocation_close"]["snapshot"]["allocation"]
                    ),
                )
                if wire["fault"] == "profile":
                    result["profile"] = receipt.PROFILE
                elif wire["fault"] == "physical":
                    s["physical_backing_verified"] = True
                    result["snapshot_sha256"] = digest(s)
                elif wire["fault"] == "allocation":
                    result["allocation"]["container_id"] = "f" * 64
                elif wire["fault"] == "chain" and wire["reads"] > 1:
                    s["operating_history_sha256"] = "f" * 64
                    result["snapshot_sha256"] = digest(s)
                elif wire["fault"] == "revoked":
                    result["permission_current"] = False
            else:
                assert q["profile"] == permission.PROFILE
            return io.BytesIO(json.dumps(result).encode())

    remote = RuntimePermissionRemote(
        AuthorityRemote("allocation", "http://127.0.0.1", "TEST-operator", opener=TESTCentral()),
        clock=o.node.handler.clock,
    )
    central = CentralRuntimePermissions(
        authority, o.issuer.target, remote, "a" * 64, program=o.node.handler.native.gpu_spec.program
    )
    central.check_gpu_binding()
    return o, wire, str(uuid4()), producer


def test_operating_original_claim_CAS_only_after_two_fresh_explicit_receipts(ready):
    o, wire, settlement, _ = ready
    effects = len(o.setup[5])
    result = o.issuer.release_claim(settlement)
    assert result["profile"] == contract.OPERATING_PROFILE and result["claim_release_recorded"]
    assert wire["reads"] == 2 and not o.setup[3].gpu_claims and len(o.setup[5]) == effects
    state = o.node.handler.authority.journal.state()
    assert state["gpu_claim_release_intent"]["profile"] == contract.OPERATING_PROFILE
    assert state["gpu_claim_release_result"]["profile"] == contract.OPERATING_PROFILE
    assert (
        state["gpu_operational_facts"][-1]["fact"]["evidence"]["physical_backing_verified"] is False
    )
    assert o.issuer.release_claim(settlement) == result and wire["reads"] == 3


@pytest.mark.parametrize(
    "fault", ["network", "profile", "physical", "allocation", "chain", "revoked"]
)
def test_operating_missing_or_changed_central_review_preserves_original_claim(ready, fault):
    o, wire, settlement, _ = ready
    wire["fault"] = fault
    claims, effects = dict(o.setup[3].gpu_claims), len(o.setup[5])
    with pytest.raises(GPUAllocationError):
        o.issuer.release_claim(settlement)
    assert o.setup[3].gpu_claims == claims and len(o.setup[5]) == effects
    assert "gpu_claim_release_result" not in o.node.handler.authority.journal.state()


@pytest.mark.parametrize("stage", ["GPUClaimReleaseIntent", "GPUClaimReleaseResult"])
@pytest.mark.parametrize("committed", [False, True])
def test_operating_lost_reply_reuses_original_journal_no_native_replay(
    ready, monkeypatch, stage, committed
):
    o, wire, settlement, _ = ready
    journal = o.node.handler.authority.journal
    append, fired = journal.append, []

    def lost(kind, *args):
        if kind == stage and not fired:
            fired.append(True)
            if committed:
                append(kind, *args)
            raise OSError("TEST response lost")
        return append(kind, *args)

    monkeypatch.setattr(journal, "append", lost)
    effects = len(o.setup[5])
    with pytest.raises(GPUAllocationError):
        o.issuer.release_claim(settlement)
    monkeypatch.setattr(journal, "append", append)
    prior = wire["reads"]
    assert o.issuer.release_claim(settlement)["claim_release_recorded"]
    assert (
        fired and wire["reads"] > prior and not o.setup[3].gpu_claims and len(o.setup[5]) == effects
    )
    kinds = [r["body"]["kind"] for r in journal.bundle()["records"]]
    assert kinds.count("GPUClaimReleaseIntent") == kinds.count("GPUClaimReleaseResult") == 1


def test_eight_operating_claim_competitors_keep_one_original_intent_result(ready):
    o, _, settlement, _ = ready
    with ThreadPoolExecutor(max_workers=4) as pool:
        results = list(pool.map(lambda _: o.issuer.release_claim(settlement), range(8)))
    assert all(r == results[0] for r in results) and not o.setup[3].gpu_claims
    kinds = [r["body"]["kind"] for r in o.node.handler.authority.journal.bundle()["records"]]
    assert kinds.count("GPUClaimReleaseIntent") == kinds.count("GPUClaimReleaseResult") == 1


def test_operating_CAS_rejects_foreign_claim_before_any_index_delete(ready):
    o, _, settlement, _ = ready
    owner = o.setup[3]
    owner.gpu_claims[next(iter(owner.gpu_claims))] = ("TEST foreign generation",)
    before = dict(owner.gpu_claims)
    with pytest.raises(GPUAllocationError):
        o.issuer.release_claim(settlement)
    assert owner.gpu_claims == before
