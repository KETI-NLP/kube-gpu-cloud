"""Original journal/outbox/current/mTLS; retired GPU/kernel positives are TEST.

No physical return, driver context, whole-owner adoption or Credit release.
"""

import os
from concurrent.futures import ThreadPoolExecutor
from copy import deepcopy
from dataclasses import replace
from datetime import timedelta

import pytest
import test_runtime_control_transport as tls
import test_runtime_gpu_allocation_close as live
import test_runtime_gpu_allocation_end as native
from gpu_platform_agent import runtime_kernel_end as kernel
from gpu_platform_agent.runtime_cri_peer import ShimIdentity
from gpu_platform_agent.runtime_gpu_allocation import (
    GPUAllocationError,
    OriginalGPUAllocationIssuer,
)
from gpu_platform_agent.runtime_gpu_deadline_kernel import GPUAnchorSnapshot
from gpu_platform_agent.runtime_gpu_kernel_custody import GPUKernelCustodyError
from gpu_platform_agent.runtime_gpu_node import GPUNodeError
from gpu_platform_agent.runtime_sandbox_kernel import CgroupIdentity
from gpu_platform_evidence import digest
from gpu_platform_evidence import runtime_gpu_allocation as contract

target = live.target
elf = live.elf
native_setup = live.native_setup
native_os = live.native_os
head = live.head
handler_setup = live.handler_setup
gpu_setup = live.gpu_setup
image_native = live.image_native
inputs = live.inputs
prepared = live.prepared
setup = live.setup
certificates = live.certificates
kernel_end = native.kernel_end
proc = native.proc


@pytest.fixture
def retired(setup, monkeypatch):
    prepared, node, issuer, *_ = setup
    issuer.allocate()
    state = node.handler.authority.journal.state()
    group = state["gpu_allocation_open"]["cgroup"]
    identity = CgroupIdentity(**group, group=0)
    anchor = replace(
        ShimIdentity.inspect_kernel(os.getpid()),
        uid=0,
        gid=0,
        parent_pid=1,
        cgroup="/system.slice/system-gpugpu" + "a" * 64 + ".slice/member.service",
    )
    original = GPUAnchorSnapshot(
        node.device.plan_sha256,
        issuer.target.sha256,
        state["operations"]["deadline-anchor"]["invocations"]["anchor"],
        anchor,
        identity,
    )
    proof = dict(
        boundary=deepcopy(state["gpu_allocation_open"]["boundary"]),
        deny_program=None,
        anchor_invocation=original.service_invocation,
        anchor_sha256=digest(original.record()),
        original_anchor=original.record(),
        anchor_exit=dict(
            profile="original-pidfd-exit/v1",
            original_sha256=anchor.sha256,
            device=1,
            inode=2,
            mode=0o600,
            exited=True,
        ),
        member_end=dict(state="Retired", identity=identity.__dict__),
        census_sha256=digest("TEST whole original host end census"),
        tasks_examined=2,
        fds_examined=0,
    )
    scans = []

    def inspect(_):
        scans.append(True)
        return deepcopy(proof)

    monkeypatch.setattr(issuer.custody, "inspect_retired_end", inspect)
    prepared[5][0] += timedelta(seconds=1000)  # Not a launch/deadline extension.
    return setup, proof, scans


def test_original_retired_close_after_deadline_keeps_claim_and_original_time(retired, h):
    setup, _, scans = retired
    prepared, node, issuer, owner, *_ = setup
    opened = deepcopy(live.rows(node)[0]["snapshot"])
    claim = dict(owner.gpu_claims)
    result = issuer.close_retired_allocation()
    state = node.handler.authority.journal.state()
    assert state["gpu_allocation_close"]["profile"] == contract.RETIRED_PROFILE
    closed = state["gpu_allocation_close"]["snapshot"]
    assert closed["allocation"] == opened["allocation"] | {"ended_at": prepared[5][0].isoformat()}
    assert closed["observed_at"] == prepared[5][0].isoformat() and len(scans) == 2
    assert owner.gpu_claims == claim and not issuer.current()
    assert "device-deny" not in state["operations"]
    assert issuer.allocate()["retained"] == 2 and node.flush_allocation()["acknowledged"] == 2
    assert not result["release_verified"] and not result["settlement_authorized"]
    with pytest.raises(GPUAllocationError):
        issuer.observe()
    from conftest import query

    assert query(h, "SELECT count(*) AS n FROM control.ledger")[0]["n"] == 0


def test_32_competitors_only_one_retired_end_no_new_kernel_effect(retired):
    setup, _, scans = retired
    _, node, issuer, owner, _, calls, *_ = setup
    before = len(calls)
    with ThreadPoolExecutor(max_workers=16) as pool:
        results = list(pool.map(lambda _: issuer.close_retired_allocation(), range(32)))
    assert all(v["retained"] == 2 for v in results) and len(scans) == 2
    assert len(live.rows(node)) == 2 and len(calls) == before and owner.gpu_claims


@pytest.mark.parametrize("phase", ["GPUAllocationClose", "AllocationSnapshot", "outbox"])
@pytest.mark.parametrize("committed", [False, True])
def test_retired_raw_response_loss_restarts_without_reobserving_committed_fact(
    retired, phase, committed
):
    setup, _, scans = retired
    prepared, node, issuer, *_ = setup
    obj = prepared[2] if phase == "outbox" else node.handler.authority.journal
    append = obj.append
    fired = []

    def fail(*args, **kwargs):
        if not fired and (phase == "outbox" or args[0] == phase):
            fired.append(True)
            if committed:
                append(*args, **kwargs)
            raise OSError("TEST response lost")
        return append(*args, **kwargs)

    obj.append = fail
    try:
        with pytest.raises(GPUAllocationError):
            issuer.close_retired_allocation()
    finally:
        obj.append = append
    assert fired
    has_close = node.handler.authority.journal.state().get("gpu_allocation_close") is not None
    if has_close:
        count = len(scans)
        prepared[7][3][0] = replace(
            prepared[7][3][0], permission_current=False, ownership_current=False
        )
        node.handler.authority.gpu_allocation_issuer = None
        issuer = OriginalGPUAllocationIssuer(node, issuer.custody)
    assert issuer.close_retired_allocation()["retained"] == 2
    if has_close:
        assert len(scans) == count


@pytest.mark.parametrize("fault", ["permission_current", "ownership_current"])
@pytest.mark.parametrize("scan", [1, 2])
def test_retired_end_cannot_carry_cached_permissions_after_native_reads(
    retired, monkeypatch, fault, scan
):
    setup, _, scans = retired
    prepared, node, issuer, *_ = setup
    inspect = issuer.custody.inspect_retired_end

    def revoke(*args):
        proof = inspect(*args)
        if len(scans) == scan:
            prepared[7][3][0] = replace(prepared[7][3][0], **{fault: False})
        return proof

    monkeypatch.setattr(issuer.custody, "inspect_retired_end", revoke)
    with pytest.raises(GPUAllocationError):
        issuer.close_retired_allocation()
    assert len(live.rows(node)) == 1


@pytest.mark.parametrize(
    "fault",
    [
        "exit",
        "anchor-hash",
        "anchor-boot",
        "anchor-target",
        "anchor-invocation",
        "member-inode",
        "member-state",
        "member-identity",
        "deny",
        "pidfd-inode-bool",
        "pidfd-type",
        "extra",
    ],
)
def test_retired_codec_requires_complete_original_kernel_end_not_caller_bits(retired, fault):
    setup, proof, _ = retired
    _, node, issuer, *_ = setup
    if fault == "exit":
        proof["anchor_exit"]["exited"] = False
    elif fault == "anchor-hash":
        proof["anchor_sha256"] = "f" * 64
    elif fault == "anchor-boot":
        proof["original_anchor"]["anchor"]["boot_id"] = "ffffffff-ffff-4fff-8fff-ffffffffffff"
    elif fault == "anchor-target":
        proof["original_anchor"]["target_sha256"] = "f" * 64
    elif fault == "anchor-invocation":
        proof["original_anchor"]["service_invocation"] = "f" * 32
    elif fault == "member-inode":
        proof["member_end"]["identity"]["inode"] += 1
    elif fault == "member-state":
        proof["member_end"]["state"] = "Missing"
    elif fault == "member-identity":
        proof["member_end"]["identity"]["group"] = 1
    elif fault == "deny":
        proof["deny_program"] = {}
    elif fault == "pidfd-inode-bool":
        proof["anchor_exit"]["inode"] = True
    elif fault == "pidfd-type":
        proof["anchor_exit"]["profile"] = "discovered-pid"
    else:
        proof["physical_release_verified"] = True
    before = node.handler.authority.journal.bundle()
    with pytest.raises(GPUAllocationError):
        issuer.close_retired_allocation()
    assert before == node.handler.authority.journal.bundle()


def test_retired_mtls_needs_explicit_peer_operation_and_rejects_extra_fields(retired, certificates):
    setup, *_ = retired
    _, node, *_ = setup
    request = dict(
        operation="allocation-close-retired",
        target_sha256=node.target_sha256,
        custody_sha256=node.custody_sha256,
    )
    with tls.endpoint(
        node, certificates, authorize=lambda *_: (_ for _ in ()).throw(ValueError("denied"))
    ) as (client, _, _, _):
        with pytest.raises(tls.control.RuntimeControlError):
            client.dispatch(request)
    with pytest.raises(GPUNodeError):
        node.dispatch(request | {"process_absent": True})
    with tls.endpoint(node, certificates) as (client, _, calls, _):
        result = client.dispatch(request)
    assert calls[-1][-1] == "allocation-close-retired" and result["retained"] == 2
    assert not result["native_invoked"] and not result["physical_release_verified"]


def test_concrete_retired_reader_never_uses_unit_disappearance_as_exit(kernel_end, monkeypatch):
    custody, node, state, held, calls = kernel_end
    held.anchor.original = held.original.anchor
    held.group.original = held.original.cgroup
    monkeypatch.setattr(kernel, "pidfd_exit", lambda _: dict(TEST="original pidfd exited"))
    monkeypatch.setattr(
        kernel,
        "cgroup_end",
        lambda _: dict(state="Retired", identity=held.original.cgroup.__dict__),
    )
    held.reader.anchor_process = lambda _: (_ for _ in ()).throw(
        FileNotFoundError("TEST unit gone")
    )
    state["gpu_allocation_open"]["cgroup"] = {
        k: v for k, v in held.original.cgroup.__dict__.items() if k != "group"
    }
    proof = custody.inspect_retired_end(node)
    assert proof["member_end"]["state"] == "Retired" and proof["deny_program"] is None
    assert proof["original_anchor"] == held.original.record() and calls.count("original") >= 4


@pytest.mark.parametrize(
    "fault",
    [
        "live-pidfd",
        "lost-group",
        "original-snapshot",
        "foreign-owner",
        "foreign-reader",
        "root-link",
        "census",
    ],
)
def test_concrete_retired_losses_are_not_successful_absence(kernel_end, monkeypatch, fault):
    custody, node, state, held, _ = kernel_end
    held.anchor.original = held.original.anchor
    held.group.original = held.original.cgroup
    monkeypatch.setattr(kernel, "pidfd_exit", lambda _: dict(TEST="original exited"))
    monkeypatch.setattr(
        kernel,
        "cgroup_end",
        lambda _: dict(state="Retired", identity=held.original.cgroup.__dict__),
    )
    state["gpu_allocation_open"]["cgroup"] = {
        k: v for k, v in held.original.cgroup.__dict__.items() if k != "group"
    }
    if fault == "live-pidfd":
        monkeypatch.setattr(
            kernel, "pidfd_exit", lambda _: (_ for _ in ()).throw(ValueError("live"))
        )
    elif fault == "lost-group":
        monkeypatch.setattr(
            kernel, "cgroup_end", lambda _: (_ for _ in ()).throw(ValueError("lost"))
        )
    elif fault == "original-snapshot":
        state["deadline_anchor"]["service_invocation"] = "f" * 32
    elif fault == "foreign-owner":
        held.owner_pid += 1
    elif fault == "foreign-reader":
        held.reader = object()
    elif fault == "root-link":
        custody._original = lambda: (_ for _ in ()).throw(ValueError("lost"))
    else:
        monkeypatch.setattr(
            native.end, "census", lambda *_: (_ for _ in ()).throw(ValueError("unreadable"))
        )
    with pytest.raises(GPUKernelCustodyError):
        custody.inspect_retired_end(node)


def test_retired_census_requires_no_member_tasks_not_even_original_anchor(proc):
    with pytest.raises(ValueError):
        native.end.census({195}, "/managed/member", None)
    proc[0][(100, 100)]["group"] = "/foreign"
    assert native.end.census({195}, "/managed/member", None)["tasks_examined"] == 2


@pytest.mark.parametrize(
    "fault", [None, "deny-failed", "deny-owner", "deny-tag", "deny-group", "member-transition"]
)
def test_exited_anchor_with_still_linked_group_requires_exact_current_deny(
    kernel_end, monkeypatch, fault
):
    custody, node, state, held, calls = kernel_end
    held.anchor.original = held.original.anchor
    held.group.original, held.group.fd = held.original.cgroup, 0
    state["gpu_allocation_open"]["cgroup"] = {
        k: v for k, v in held.original.cgroup.__dict__.items() if k != "group"
    }
    monkeypatch.setattr(kernel, "pidfd_exit", lambda _: {"TEST": "original exited"})
    reads = []

    def empty(_):
        reads.append(True)
        return dict(
            state="Retired" if fault == "member-transition" and len(reads) > 1 else "Empty",
            identity=held.original.cgroup.__dict__,
        )

    monkeypatch.setattr(kernel, "cgroup_end", empty)
    deny = state["operations"]["device-deny"]
    if fault == "deny-failed":
        deny["exit_code"] = 1
    elif fault == "deny-owner":
        deny["program"]["owner"] = 1
    elif fault == "deny-tag":
        deny["program"]["tag"] = "f" * 16
    elif fault == "deny-group":
        deny["cgroup"]["inode"] += 1
    if fault is None:
        proof = custody.inspect_retired_end(node)
        assert proof["member_end"]["state"] == "Empty"
        assert proof["deny_program"] == deny["program"]
        assert calls.count("root") == calls.count("deny") == 2
    else:
        with pytest.raises(GPUKernelCustodyError):
            custody.inspect_retired_end(node)
