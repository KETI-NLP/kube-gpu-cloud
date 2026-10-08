"""Real journal/outbox/pidfd/mTLS; native end/root/GPU proof is explicitly TEST.

No actual GPU/driver return/fence/settlement authority is accepted here.
"""

import os
from concurrent.futures import ThreadPoolExecutor
from copy import deepcopy
from dataclasses import replace
from datetime import timedelta

import pytest
import test_runtime_control_transport as tls
import test_runtime_gpu_allocation as fixtures
from gpu_platform_agent.runtime_allocation_head import AllocationHeadError
from gpu_platform_agent.runtime_allocation_publish import (
    AllocationPublishError,
    RuntimeAllocationPublisher,
)
from gpu_platform_agent.runtime_gpu_allocation import (
    GPUAllocationError,
    OriginalGPUAllocationIssuer,
)
from gpu_platform_agent.runtime_gpu_node import GPUNodeError
from gpu_platform_evidence import digest
from gpu_platform_evidence import runtime_gpu_allocation as contract

target = fixtures.target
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
certificates = tls.certificates


def rows(node):
    return node.handler.authority.journal.state().get("allocation_snapshots", [])


@pytest.fixture
def ended(setup, monkeypatch):
    prepared, node, issuer, *rest = setup
    issuer.allocate()
    node.device.install(deny=True)  # Necessary only; never an end observation by itself.
    scans = []

    def inspect_end(_node):
        state = node.handler.authority.journal.state()
        scans.append(True)
        return {
            "boundary": deepcopy(state["gpu_allocation_open"]["boundary"]),
            "deny_program": deepcopy(state["operations"]["device-deny"]["program"]),
            "anchor_invocation": state["operations"]["deadline-anchor"]["invocations"]["anchor"],
            "anchor_sha256": digest("TEST original live anchor"),
            "census_sha256": digest("TEST empty original allocation tasks and protected FDs"),
            "tasks_examined": 2,
            "fds_examined": 4,
        }

    monkeypatch.setattr(issuer.custody, "inspect_end", inspect_end)
    prepared[5][0] += timedelta(seconds=4)
    return setup, scans


def test_original_close_is_one_immutable_end_not_return_or_claim_release(ended, h):
    setup, scans = ended
    prepared, node, issuer, owner, *_ = setup
    opened = deepcopy(rows(node)[0]["snapshot"])
    claims = dict(owner.gpu_claims)
    result = issuer.close_allocation()
    state = node.handler.authority.journal.state()
    closed = state["gpu_allocation_close"]["snapshot"]
    assert rows(node)[1]["snapshot"] == closed and len(scans) == 2
    assert closed["allocation"] == opened["allocation"] | {"ended_at": prepared[5][0].isoformat()}
    assert closed["sequence"] == 2 and closed["previous_hash"] == digest(opened)
    assert result["retained"] == 2 and result["acknowledged"] == 0
    assert not issuer.current() and owner.gpu_claims == claims
    prepared[5][0] += timedelta(seconds=1000)
    assert issuer.close_allocation()["retained"] == 2 and len(scans) == 2
    assert issuer.allocate()["retained"] == 2
    assert state["gpu_allocation_open"]["snapshot"] == opened
    assert node.flush_allocation()["acknowledged"] == 2
    with pytest.raises(AllocationHeadError):
        issuer.reader.inspect(issuer.target)  # Closed source cannot grant a NEW start.
    with pytest.raises(GPUAllocationError):
        issuer.observe()  # No reopening after end.
    assert all(
        result[k] is False
        for k in (
            "physical_release_verified",
            "settlement_authorized",
            "allocation_authority_verified",
            "execution_enabled",
            "accounting_eligible",
            "release_verified",
        )
    )
    from conftest import query

    assert query(h, "SELECT count(*) AS n FROM control.ledger")[0]["n"] == 0
    assert query(h, "SELECT count(*) AS n FROM control.usage_intervals")[0]["n"] == 0


def test_32_concurrent_close_calls_only_one_end_and_no_effect_retry(ended):
    setup, scans = ended
    _, node, issuer, owner, _, calls, *_ = setup
    before = len(calls)
    with ThreadPoolExecutor(max_workers=16) as pool:
        results = list(pool.map(lambda _: issuer.close_allocation(), range(32)))
    assert all(r["retained"] == 2 for r in results)
    assert len(rows(node)) == len(scans) == 2
    assert len(calls) == before and owner.gpu_claims


@pytest.mark.parametrize("phase", ["GPUAllocationClose", "AllocationSnapshot", "outbox"])
@pytest.mark.parametrize("committed", [False, True])
def test_close_response_loss_and_metadata_restart_replay_original_raw(ended, phase, committed):
    setup, scans = ended
    prepared, node, issuer, owner, lease, calls, *_ = setup
    obj = prepared[2] if phase == "outbox" else node.handler.authority.journal
    original = obj.append
    fired = [False]

    def fail(*args, **kwargs):
        if not fired[0] and (phase == "outbox" or args[0] == phase):
            fired[0] = True
            if committed:
                original(*args, **kwargs)
            raise OSError("TEST secret must not escape")
        return original(*args, **kwargs)

    obj.append = fail
    try:
        with pytest.raises(GPUAllocationError, match="^RuntimeGPUAllocationRejected$"):
            issuer.close_allocation()
    finally:
        obj.append = original
    assert fired[0] and not lease._lost and owner.gpu_claims
    effect_count, count = len(calls), len(scans)
    state = node.handler.authority.journal.state()
    if state.get("gpu_allocation_close") is None:
        assert phase == "GPUAllocationClose" and not committed
        assert issuer.close_allocation()["retained"] == 2 and len(scans) == count + 2
    else:
        raw = deepcopy(state["gpu_allocation_close"]["snapshot"])
        prepared[7][3][0] = replace(
            prepared[7][3][0], permission_current=False, ownership_current=False
        )
        prepared[5][0] += timedelta(days=1)
        node.handler.authority.gpu_allocation_issuer = None
        resumed = OriginalGPUAllocationIssuer(node, issuer.custody)
        assert resumed.close_allocation()["retained"] == 2 and len(scans) == count
        assert rows(node)[1]["snapshot"] == raw
    assert len(calls) == effect_count


def test_raw_closed_snapshot_cannot_bypass_original_end_source(ended):
    setup, _ = ended
    _, node, issuer, *_ = setup
    value = deepcopy(rows(node)[0]["snapshot"])
    value.update(sequence=2, previous_hash=digest(rows(node)[0]["snapshot"]))
    value["allocation"]["ended_at"] = value["observed_at"]
    with pytest.raises(AllocationPublishError):
        RuntimeAllocationPublisher(node.handler.authority, issuer.target).retain(value)
    assert (
        len(rows(node)) == 1
        and "gpu_allocation_close" not in node.handler.authority.journal.state()
    )


@pytest.mark.parametrize(
    "fault", ["permission", "ownership", "claims", "lease", "clock", "kernel", "member", "boundary"]
)
def test_original_current_loss_leaves_open_and_claim_unchanged(ended, monkeypatch, fault):
    setup, _ = ended
    prepared, node, issuer, owner, lease, *_ = setup
    if fault in {"permission", "ownership"}:
        prepared[7][3][0] = replace(prepared[7][3][0], **{fault + "_current": False})
    elif fault == "claims":
        owner.gpu_claims.clear()
    elif fault == "lease":
        lease._lost = True
    elif fault == "clock":
        prepared[5][0] -= timedelta(seconds=10)
    elif fault in {"kernel", "member"}:
        monkeypatch.setattr(
            issuer.custody,
            "inspect_end",
            lambda *_: (_ for _ in ()).throw(ValueError("TEST end unavailable")),
        )
    else:
        original = issuer.custody.inspect_end

        def changed(*args):
            value = original(*args)
            value["boundary"]["parent"]["inode"] += 1
            return value

        monkeypatch.setattr(issuer.custody, "inspect_end", changed)
    before = node.handler.authority.journal.bundle()
    with pytest.raises(GPUAllocationError):
        issuer.close_allocation()
    assert before == node.handler.authority.journal.bundle() and len(rows(node)) == 1


@pytest.mark.parametrize("permission", ["permission_current", "ownership_current"])
@pytest.mark.parametrize("scan", [1, 2])
def test_permissions_rechecked_after_both_slow_end_scans(ended, monkeypatch, permission, scan):
    setup, scans = ended
    prepared, node, issuer, *_ = setup
    original = issuer.custody.inspect_end

    def revoke(*args):
        value = original(*args)
        if len(scans) == scan:
            prepared[7][3][0] = replace(prepared[7][3][0], **{permission: False})
        return value

    monkeypatch.setattr(issuer.custody, "inspect_end", revoke)
    with pytest.raises(GPUAllocationError):
        issuer.close_allocation()
    assert "gpu_allocation_close" not in node.handler.authority.journal.state()


def test_deny_and_missing_original_kernel_end_reader_are_not_close(setup):
    _, node, issuer, *_ = setup
    with pytest.raises(GPUAllocationError):
        issuer.close_allocation()  # No original allocation.
    issuer.allocate()
    with pytest.raises(GPUAllocationError):
        issuer.close_allocation()  # No deny.
    node.device.install(deny=True)
    with pytest.raises(GPUAllocationError):
        issuer.close_allocation()  # Typed synthetic custody has no genuine kernel end reader.
    assert len(rows(node)) == 1


def test_mutual_TLS_operation_requires_explicit_close_permission(ended, certificates):
    setup, _ = ended
    _, node, *_ = setup
    request = {
        "operation": "allocation-close",
        "target_sha256": node.target_sha256,
        "custody_sha256": node.custody_sha256,
    }
    with tls.endpoint(
        node, certificates, authorize=lambda *_: (_ for _ in ()).throw(ValueError("denied"))
    ) as (client, _, _, _):
        with pytest.raises(tls.control.RuntimeControlError):
            client.dispatch(request)
    assert len(rows(node)) == 1
    with tls.endpoint(node, certificates) as (client, _, calls, _):
        result = client.dispatch(request)
    assert calls[-1][-1] == "allocation-close" and result["retained"] == 2
    assert not result["native_invoked"] and not result["physical_release_verified"]


@pytest.mark.parametrize("extra", ["raw", "ended_at", "allocation_absent", "path", "pid"])
def test_control_cannot_supply_end_facts_or_paths(ended, extra):
    setup, _ = ended
    _, node, *_ = setup
    request = {
        "operation": "allocation-close",
        "target_sha256": node.target_sha256,
        "custody_sha256": node.custody_sha256,
        extra: True,
    }
    with pytest.raises(GPUNodeError):
        node.dispatch(request)
    assert len(rows(node)) == 1


@pytest.mark.parametrize(
    "fault",
    [
        "open",
        "boundary",
        "program",
        "anchor",
        "tasks-bool",
        "fds-bool",
        "sequence",
        "hash",
        "resource",
        "start",
        "end",
        "source",
        "flag",
    ],
)
def test_original_close_record_requires_exact_open_and_existing_chain(ended, fault):
    setup, _ = ended
    _, node, issuer, *_ = setup
    issuer.close_allocation()
    state = node.handler.authority.journal.state()
    value = deepcopy(state["gpu_allocation_close"])
    proof, raw = value["proof"], value["snapshot"]
    if fault == "open":
        value["open_sha256"] = "f" * 64
    elif fault == "boundary":
        proof["boundary"]["root"]["inode"] += 1
    elif fault == "program":
        proof["deny_program"]["program_id"] += 1
    elif fault == "anchor":
        proof["anchor_invocation"] = "f" * 32
    elif fault in {"tasks-bool", "fds-bool"}:
        proof["tasks_examined" if fault == "tasks-bool" else "fds_examined"] = True
    elif fault == "sequence":
        raw["sequence"] += 1
    elif fault == "hash":
        raw["previous_hash"] = "f" * 64
    elif fault == "resource":
        raw["allocation"]["cpu"] += 1
    elif fault == "start":
        raw["allocation"]["started_at"] = raw["observed_at"]
    elif fault == "end":
        raw["allocation"]["ended_at"] = None
    elif fault == "source":
        value["registered"]["registration"]["revision"] += 1
    else:
        raw["release_verified"] = True
    with pytest.raises(ValueError):
        contract.validate_close(
            value,
            node.handler.authority.journal.binding,
            state["operations"],
            state["gpu_allocation_open"],
            rows(node)[0]["snapshot"],
        )


@pytest.mark.parametrize(
    "ops",
    [
        {"device-deny": {"exit_code": None}},
        {"device-deny": {"exit_code": 1}},
        {"device-deny": {"exit_code": 0}, "create": {"exit_code": 0}},
        {"device-deny": {"exit_code": 0}, "kill": {"exit_code": 0}, "delete": {"exit_code": None}},
        {"device-deny": {"exit_code": 0}, "deadline-stop-anchor": {"exit_code": 0}},
    ],
)
def test_unknown_cleanup_or_stopped_anchor_never_an_end_prerequisite(ops):
    with pytest.raises(ValueError):
        contract.close_prerequisites(ops)


def test_fork_cannot_touch_inherited_owner_for_new_close(ended):
    setup, _ = ended
    _, node, issuer, *_ = setup
    pid = os.fork()
    if pid == 0:
        try:
            issuer.close_allocation()
        except GPUAllocationError:
            os._exit(73)
        os._exit(74)
    _, status = os.waitpid(pid, 0)
    assert os.waitstatus_to_exitcode(status) == 73
    assert len(rows(node)) == 1
