"""Real journal/outbox/pidfd/mTLS; root/BPF/GPU authority are TEST doubles.

No actual GPU, closed allocation, physical return, fence or settlement acceptance.
"""

import os
from concurrent.futures import ThreadPoolExecutor
from copy import deepcopy
from dataclasses import replace
from datetime import timedelta

import pytest
import test_runtime_control_transport as tls
import test_runtime_gpu_allocation as fixtures
from gpu_platform_agent import runtime_gpu_node
from gpu_platform_agent.runtime_allocation_head import AllocationHeadError
from gpu_platform_agent.runtime_allocation_publish import RuntimeAllocationPublisher
from gpu_platform_agent.runtime_gpu_allocation import (
    GPUAllocationError,
    OriginalGPUAllocationIssuer,
)
from gpu_platform_evidence import digest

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


def advance(setup, seconds=1):
    prepared, _, issuer, *_ = setup
    prepared[5][0] += timedelta(seconds=seconds)
    return issuer


def rows(node):
    return node.handler.authority.journal.state()["allocation_snapshots"]


def request(node):
    return {
        "operation": "allocation-observe",
        "target_sha256": node.target_sha256,
        "custody_sha256": node.custody_sha256,
    }


def test_genuine_continuation_restores_head_freshness_not_launch_or_return(setup, h):
    prepared, node, issuer, owner, _, calls, *_ = setup
    issuer.allocate()
    node.flush_allocation()
    opened = deepcopy(rows(node)[0]["snapshot"])
    claims = dict(owner.gpu_claims)
    advance(setup, 31)
    with pytest.raises(AllocationHeadError):
        issuer.reader.inspect(issuer.target)
    result = issuer.observe()
    continuation = rows(node)[1]["snapshot"]
    assert continuation["allocation"] == opened["allocation"]
    assert continuation["sequence"] == 2 and continuation["previous_hash"] == digest(opened)
    assert continuation["observed_at"] == prepared[5][0].isoformat()
    assert result["retained"] == 2 and result["acknowledged"] == 1
    with pytest.raises(AllocationHeadError):
        issuer.reader.inspect(issuer.target)  # Original ACK is still stale.
    assert node.flush_allocation()["acknowledged"] == 2
    assert issuer.reader.inspect(issuer.target).sequence == 2
    assert issuer.observe()["retained"] == 2  # Same timestamp is an exact replay.
    assert len(calls) == 2 and owner.gpu_claims == claims
    assert all(
        result[k] is False
        for k in (
            "allocation_authority_verified",
            "physical_release_verified",
            "settlement_authorized",
            "accounting_eligible",
            "release_verified",
            "execution_enabled",
        )
    )
    from gpu_platform_agent.runtime_device_install import DeviceInstallError

    with node.handler.authority.lease(issuer.target, "create") as lease:
        with pytest.raises(DeviceInstallError):
            lease.current_launch()  # Fresh source cannot revive expired native admission.
        current = lease.current()
        assert current.allocation_current
        assert not current.independent_deadline_current and current.launch_fenced
    assert "create" not in node.handler.authority.journal.state()["operations"]
    from conftest import query

    assert query(h, "SELECT count(*) AS n FROM control.usage_intervals")[0]["n"] == 0
    assert query(h, "SELECT count(*) AS n FROM control.ledger")[0]["n"] == 0


def test_observe_never_grants_or_constructs_missing_open(setup):
    prepared, node, issuer, owner, _, calls, *_ = setup
    before = node.handler.authority.journal.bundle()
    with pytest.raises(GPUAllocationError):
        issuer.observe()
    assert before == node.handler.authority.journal.bundle()
    assert not calls and not owner.gpu_claims and prepared[2].status()["retained"] == 0


@pytest.mark.parametrize("phase", ["journal", "outbox"])
@pytest.mark.parametrize("committed", [False, True])
def test_response_loss_retains_original_raw_and_no_native_retry(setup, phase, committed):
    prepared, node, issuer, owner, lease, calls, *_ = setup
    issuer.allocate()
    first = deepcopy(rows(node)[0]["snapshot"])
    advance(setup)
    obj = node.handler.authority.journal if phase == "journal" else prepared[2]
    original = obj.append

    def fail(*args, **kwargs):
        if committed:
            original(*args, **kwargs)
        raise OSError("private credential must not escape")

    obj.append = fail
    try:
        with pytest.raises(GPUAllocationError, match="^RuntimeGPUAllocationRejected$") as error:
            issuer.observe()
        assert error.value.__cause__ is None
    finally:
        obj.append = original
    assert not lease._lost and owner.gpu_claims and len(calls) == 2
    assert rows(node)[0]["snapshot"] == first
    if phase == "outbox" or committed:
        original_raw = deepcopy(rows(node)[1]["snapshot"])
        prepared[7][3][0] = replace(prepared[7][3][0], permission_current=False)
        recovered = RuntimeAllocationPublisher(node.handler.authority, issuer.target).recover()
        assert recovered["retained"] == 2 and rows(node)[1]["snapshot"] == original_raw
        assert issuer.allocate()["retained"] == 2  # Original recovery only, never regrant.
    else:
        assert issuer.observe()["retained"] == 2
    assert len(calls) == 2


def test_pending_outbox_repair_does_not_mint_new_observation(setup):
    prepared, node, issuer, *_ = setup
    issuer.allocate()
    advance(setup)
    box = prepared[2]
    original = box.append
    box.append = lambda *_: (_ for _ in ()).throw(OSError("TEST unavailable"))
    try:
        with pytest.raises(GPUAllocationError):
            issuer.observe()
    finally:
        box.append = original
    old = deepcopy(rows(node)[1]["snapshot"])
    advance(setup, 20)
    prepared[7][3][0] = replace(prepared[7][3][0], permission_current=False)
    assert issuer.observe()["retained"] == 2
    assert rows(node)[1]["snapshot"] == old
    with pytest.raises(GPUAllocationError):
        issuer.observe()  # No more immutable backlog; new fact requires current permission.


@pytest.mark.parametrize(
    "loss",
    [
        "permission",
        "ownership",
        "boot",
        "kernel",
        "boundary",
        "claims",
        "source",
        "member",
        "clock",
        "deny",
    ],
)
def test_no_fresh_raw_after_loss_of_original_current_or_time(setup, loss):
    prepared, node, issuer, owner, lease, _, programs, boundary, _ = setup
    issuer.allocate()
    advance(setup)
    if loss in {"permission", "ownership"}:
        prepared[7][3][0] = replace(prepared[7][3][0], **{loss + "_current": False})
    elif loss == "boot":
        from uuid import uuid4

        current = prepared[7][3][0]
        prepared[7][3][0] = replace(current, scope=replace(current.scope, boot_id=str(uuid4())))
    elif loss == "kernel":
        programs.clear()
    elif loss == "boundary":
        boundary["parent"]["inode"] += 1
    elif loss == "claims":
        owner.gpu_claims.clear()
    elif loss == "source":
        node.handler.authority.allocation_head_reader = None
    elif loss == "member":
        lease._lost = True
    elif loss == "clock":
        advance(setup, -2)
    else:
        node.device.install(deny=True)
    before = node.handler.authority.journal.bundle()
    with pytest.raises(GPUAllocationError):
        issuer.observe()
    assert node.handler.authority.journal.bundle() == before
    assert len(rows(node)) == prepared[2].status()["retained"] == 1
    assert rows(node)[0]["snapshot"]["allocation"]["ended_at"] is None


@pytest.mark.parametrize("permission", ["permission_current", "ownership_current"])
def test_permissions_rechecked_after_slow_original_kernel_read(setup, permission):
    prepared, node, issuer, *_ = setup
    issuer.allocate()
    advance(setup)
    original = issuer.custody.inspect

    def revoke(*args, **kwargs):
        prepared[7][3][0] = replace(prepared[7][3][0], **{permission: False})
        return original(*args, **kwargs)

    issuer.custody.inspect = revoke
    before = node.handler.authority.journal.bundle()
    with pytest.raises(GPUAllocationError):
        issuer.observe()
    assert node.handler.authority.journal.bundle() == before


def test_32_competitors_same_observation_time_one_continuation(setup):
    prepared, node, issuer, _, _, calls, *_ = setup
    issuer.allocate()
    advance(setup)
    with ThreadPoolExecutor(max_workers=16) as pool:
        results = list(pool.map(lambda _: issuer.observe(), range(32)))
    assert all(v["retained"] == 2 for v in results)
    assert len(rows(node)) == 2 and len(calls) == 2
    with ThreadPoolExecutor(max_workers=16) as pool:
        results = list(pool.map(lambda _: node.flush_allocation(), range(32)))
    assert sum(v["delivered"] for v in results) == 2
    assert prepared[2].status()["acknowledged"] == 2


def test_metadata_restart_uses_original_issuer_claim_and_first_timestamp(setup):
    prepared, node, issuer, owner, _, calls, _, _, receipt = setup
    issuer.allocate()
    original = deepcopy(rows(node)[0]["snapshot"])
    node.handler.authority.close()
    factory = prepared[1]
    with runtime_gpu_node.restore(
        str(factory["journal_directory"]),
        receipt,
        current_reader=factory["current_reader"],
        head_reader=factory["head_reader"],
        os_reader=factory["os_reader"],
        clock=factory["clock"],
        kernel=node.device.kernel,
    ) as restored:
        other = OriginalGPUAllocationIssuer(restored, issuer.custody)
        assert other.creation_lease is issuer.creation_lease and owner.gpu_claims
        advance(setup)
        assert other.observe()["retained"] == 2
        assert rows(restored)[1]["snapshot"]["allocation"] == original["allocation"]
        assert len(calls) == 2


def test_real_mtls_current_peer_and_native_issuer_share_original_custody(setup, certificates):
    _, node, issuer, _, _, calls, *_ = setup
    issuer.allocate()
    advance(setup)
    with tls.endpoint(node, certificates) as (caller, _, auth, _):
        result = caller.dispatch(request(node))
        assert result["journaled"] == 2 and not result["native_invoked"]
        assert auth[-1][-1] == "allocation-observe"
        assert caller.dispatch(request(node))["journaled"] == 2
    assert len(calls) == 2


@pytest.mark.parametrize("loss", ["peer", "issuer", "extra", "target", "custody", "permission"])
def test_closed_mtls_request_or_provider_loss_cannot_mint_fact(setup, certificates, loss):
    prepared, node, issuer, *_ = setup
    issuer.allocate()
    advance(setup)
    value = request(node)
    if loss == "issuer":
        node.handler.authority.gpu_allocation_issuer = None
        prepared[7][3][0] = replace(prepared[7][3][0], allocation_current=True)
    elif loss == "extra":
        value["snapshot"] = {"observed_at": "caller supplied"}
    elif loss in {"target", "custody"}:
        value[loss + "_sha256"] = "f" * 64
    elif loss == "permission":
        prepared[7][3][0] = replace(prepared[7][3][0], permission_current=False)
    with tls.endpoint(
        node, certificates, client="stranger" if loss == "peer" else "controller"
    ) as (
        caller,
        _,
        _,
        _,
    ):
        with pytest.raises(tls.control.RuntimeControlError):
            caller.dispatch(value)
    assert len(rows(node)) == 1


def test_central_reply_loss_does_not_duplicate_observation_or_grant(setup):
    _, node, issuer, _, _, calls, *_ = setup
    issuer.allocate()
    advance(setup)
    issuer.observe()
    remote = issuer.reader.remote
    remote.lose = True
    from gpu_platform_agent.runtime_allocation_publish import AllocationPublishError

    with pytest.raises(AllocationPublishError):
        node.flush_allocation()
    assert issuer.observe()["retained"] == 2
    assert node.flush_allocation()["acknowledged"] == 2
    assert len(rows(node)) == 2 and len(calls) == 2


def test_lost_mtls_reply_keeps_original_continuation_for_same_time_retry(
    setup, certificates, monkeypatch
):
    _, node, issuer, _, _, calls, *_ = setup
    issuer.allocate()
    advance(setup)
    original = tls.control.write_frame

    def lost(channel, value, limit, end):
        if "result" in value:
            raise OSError("TEST response lost after observation committed")
        return original(channel, value, limit, end)

    with tls.endpoint(node, certificates) as (caller, _, _, _):
        monkeypatch.setattr(tls.control, "write_frame", lost)
        with pytest.raises(tls.control.RuntimeControlError):
            caller.dispatch(request(node))
        retained = deepcopy(rows(node)[1]["snapshot"])
        monkeypatch.setattr(tls.control, "write_frame", original)
        assert caller.dispatch(request(node))["journaled"] == 2
        assert rows(node)[1]["snapshot"] == retained
    assert len(calls) == 2


def test_another_process_cannot_adopt_inherited_original_live_issuer(setup):
    _, node, issuer, *_ = setup
    issuer.allocate()
    advance(setup)
    before = node.handler.authority.journal.bundle()
    child = os.fork()
    if child == 0:
        try:
            issuer.observe()
        except GPUAllocationError:
            os._exit(73)
        except BaseException:
            os._exit(74)
        os._exit(75)
    assert os.waitpid(child, 0) == (child, 73 << 8)
    assert node.handler.authority.journal.bundle() == before
    assert len(rows(node)) == 1
