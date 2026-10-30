"""Original journal/outbox/API flow with explicit TEST GPU/root/kernel ports.

No actual GPU return, kernel BPF installation, pilot or settlement acceptance.
The real operating end reader is exercised; privileged handles and their OS
readbacks are explicit TEST doubles. Global census/NVML must not be invoked.
"""

import hashlib
import json
import os
import subprocess
import sys
import threading
from concurrent.futures import ThreadPoolExecutor
from contextlib import contextmanager
from copy import deepcopy
from dataclasses import replace
from datetime import timedelta
from pathlib import Path
from types import SimpleNamespace

import pytest
import test_runtime_gpu_operating_policy as fixtures
import test_runtime_gpu_slice as managed
from gpu_platform_agent import runtime_bootstrap as bootstrap
from gpu_platform_agent import runtime_device_install as device
from gpu_platform_agent import runtime_gpu_allocation_end as host_end
from gpu_platform_agent import runtime_kernel_end as kernel_end
from gpu_platform_agent.runtime_cri_peer import KernelProcessHandle
from gpu_platform_agent.runtime_deadline_gate import RuntimeDeadlineGate
from gpu_platform_agent.runtime_gpu_allocation import (
    GPUAllocationError,
    OriginalGPUAllocationIssuer,
)
from gpu_platform_agent.runtime_gpu_current import InstalledGPUCurrent
from gpu_platform_agent.runtime_gpu_deadline_kernel import GPUDeadlineKernelCustody
from gpu_platform_agent.runtime_gpu_operational_fact import (
    GPUOperationalFactError,
    OriginalGPUOperationalReleaseFactIssuer,
)
from gpu_platform_agent.runtime_sandbox_kernel import CgroupHandle
from gpu_platform_agent.systemd_private_manager import PrivateSystemdManager
from gpu_platform_evidence import canonical, digest
from gpu_platform_evidence import runtime_gpu_operating_close as close
from gpu_platform_evidence import runtime_gpu_operational_fact as contract
from gpu_platform_evidence.boundary_events import signed
from test_runtime_gpu_deadline_fact import seed_TEST_original_kernel
from test_user_serving_metering import metered_user  # noqa: F401


@pytest.fixture
def target(tmp_path, request):
    value = fixtures.target.__wrapped__(tmp_path)
    if request.node.name == "test_existing_API_accepts_operating_raw_not_settlement_then_revokes":
        group = request.getfixturevalue("metered_user")["group"]
        value = replace(
            value,
            group_id=str(group["id"]),
            binding=value.binding.model_copy(update={"attempt_id": group["attempt_id"]}),
        )
    return value


elf = fixtures.elf
native_setup = fixtures.native_setup
native_os = fixtures.native_os
head = fixtures.head
handler_setup = fixtures.handler_setup
gpu_setup = fixtures.gpu_setup
image_native = fixtures.image_native
inputs = managed.inputs
prepared = managed.prepared
setup = fixtures.setup
selected_source = fixtures.selected_source


@pytest.fixture
def operating(setup, selected_source, monkeypatch, request):
    prepared, node, issuer, owner, lease, calls, programs, boundary, receipt = setup
    authority = node.handler.authority
    original = seed_TEST_original_kernel(authority.journal, node)
    descriptor = {"TEST_ONLY_original_installation": True, "target_sha256": issuer.target.sha256}
    # Fresh TEST provisioning before selection/grant/fact, not retained pilot
    # history repair. A fresh reader must verify the real signature/receipt.
    body = bootstrap.receipt(str(authority.journal.directory), receipt)
    body.update(gpu_managed=True, gpu_native_installation=descriptor)
    envelope = signed(bootstrap.key_at(body["key_file"]), bootstrap.DOMAIN, body)
    Path(authority.journal.directory, bootstrap.NAME).write_bytes(canonical(envelope))
    receipt = digest(envelope)
    source, session, responses, remote_reads, declared, response = selected_source
    issuer.select_operational_release(source, session_id=session)
    loaded = node.device.kernel.loaded

    @contextmanager
    def tagged(policy):
        with loaded(policy) as (fd, pin):
            pin = replace(pin, tag=hashlib.sha1(policy.instructions).hexdigest()[:16])
            programs[pin.program_id] = pin
            yield fd, pin

    monkeypatch.setattr(node.device.kernel, "loaded", tagged)
    issuer.allocate()
    node.device.install(deny=True)
    state = authority.journal.state()
    held = object.__new__(GPUDeadlineKernelCustody)
    held.owner_pid, held.reader, held.original = os.getpid(), node.device.reader, original
    held.policy = held._policy()
    held.anchor = object.__new__(KernelProcessHandle)
    held.anchor.original, held.anchor.owner_pid = original.anchor, os.getpid()
    held.group = object.__new__(CgroupHandle)
    held.group.original, held.group.owner_pid = original.cgroup, os.getpid()
    held.group.group = original.anchor.cgroup
    held.group.policy = held.group.group, held.group.original, held.group.owner_pid
    with device.opened(node.device.path, directory=True) as fd:
        held.group.fd = os.dup(fd)
    scans = []
    mode = [getattr(request, "param", "Retired")]

    def exited(handle):
        assert handle is held.anchor
        scans.append("pidfd")
        return dict(
            profile="original-pidfd-exit/v1",
            original_sha256=original.anchor.sha256,
            device=1,
            inode=2,
            mode=0o600,
            exited=True,
        )

    def member(handle):
        assert handle is held.group
        scans.append("member")
        return {"state": mode[0], "identity": original.cgroup.__dict__.copy()}

    monkeypatch.setattr(kernel_end, "pidfd_exit", exited)
    monkeypatch.setattr(kernel_end, "cgroup_end", member)
    monkeypatch.setattr(
        host_end,
        "census",
        lambda *_a, **_k: pytest.fail("global physical census is not the operating backend"),
    )
    monkeypatch.setattr(node.device.kernel, "current_effective", lambda *_: scans.append("root"))
    issuer.custody.record = lambda: deepcopy(boundary)
    issuer.custody.root = SimpleNamespace(fd=1)
    issuer.custody.program = "TEST original root program"
    issuer.custody.kernel = node.device.kernel
    manager = object.__new__(PrivateSystemdManager)
    manager.policy = SimpleNamespace(
        original=replace(original.anchor, pid=1, parent_pid=0, cgroup="/init.scope")
    )
    manager.owner_pid, manager.lock = os.getpid(), threading.RLock()
    manager._current = lambda: scans.append("manager")
    reader = node.device.reader
    run = reader.run
    monkeypatch.setattr(PrivateSystemdManager, "__call__", lambda _self, *a, **kw: run(*a, **kw))
    reader.run, reader.boot = manager, manager._boot
    authority.gpu_deadline_kernel_custody = held
    held.close = lambda: None
    authority.native_deadline_gate = RuntimeDeadlineGate(
        reader,
        service_invocation=original.service_invocation,
        timer_invocation=original.timer_invocation,
        clock=node.handler.clock,
        kernel_custody=held,
    )
    current = object.__new__(InstalledGPUCurrent)
    current.manager = manager
    current.installation = SimpleNamespace(controller=SimpleNamespace(cgroup="/TEST-creator"))
    current.check_binding = lambda: scans.append("installation")
    current.os_reader = lambda _: reader
    current.descriptor = lambda *_: descriptor
    current.close = lambda: None
    authority.gpu_installation_reader = authority.gpu_installation_reader_pin = current
    prepared[5][0] += timedelta(seconds=4)
    try:
        yield SimpleNamespace(
            setup=setup,
            node=node,
            issuer=issuer,
            source=source,
            session=session,
            responses=responses,
            reads=remote_reads,
            declared=declared,
            response=response,
            scans=scans,
            mode=mode,
            held=held,
            state=state,
            bootstrap_sha256=receipt,
        )
    finally:
        os.close(held.group.fd)


@pytest.mark.parametrize("operating", ["Retired", "Empty"], indirect=True)
def test_operating_close_and_receipts_reuse_original_stream_no_reservation_release(operating):
    o = operating
    owner = o.setup[3]
    claims = dict(owner.gpu_claims)
    assert o.issuer.close_operational_allocation()["retained"] == 2
    state = o.node.handler.authority.journal.state()
    assert state["gpu_allocation_close"]["profile"] == close.PROFILE
    assert owner.gpu_claims == claims and "gpu_claim_release_intent" not in state
    producer = OriginalGPUOperationalReleaseFactIssuer(
        o.node, o.source, session_id=o.session, bootstrap_sha256=o.bootstrap_sha256
    )
    result = producer.observe()
    row = producer._rows()[0]
    assert row["profile"] == contract.PROFILE and result["retained"] == 1
    assert row["fact"]["evidence"] == contract.evidence(
        state["gpu_allocation_close"], row["receipts"], row["fact"]["observed_at"]
    )
    assert all(
        row["fact"]["evidence"][k] is True
        for k in ("execution_ended", "future_launch_fenced", "device_ownership_released")
    )
    assert row["fact"]["evidence"]["physical_backing_verified"] is False
    assert owner.gpu_claims == claims and not result["settlement_authorized"]
    assert len(producer._rows()) == 1 and producer.observe()["retained"] == 1
    assert producer._rows()[0] == row and owner.gpu_claims == claims
    assert o.scans.count("pidfd") == o.scans.count("member") >= 10
    assert "census_sha256" not in row["end"]


def producer(o):
    o.issuer.close_operational_allocation()
    return OriginalGPUOperationalReleaseFactIssuer(
        o.node, o.source, session_id=o.session, bootstrap_sha256=o.bootstrap_sha256
    )


def test_eight_competitors_one_close_and_fact_original_claim_held(operating):
    o = operating
    with ThreadPoolExecutor(max_workers=4) as pool:
        results = list(pool.map(lambda _: o.issuer.close_operational_allocation(), range(8)))
    assert all(r["retained"] == 2 for r in results)
    p = producer(o)
    with ThreadPoolExecutor(max_workers=4) as pool:
        results = list(pool.map(lambda _: p.observe(), range(8)))
    assert all(r["retained"] == 1 for r in results)
    assert len(p._rows()) == 1 and o.setup[3].gpu_claims


@pytest.mark.parametrize("phase", ["GPUAllocationClose", "AllocationSnapshot", "outbox"])
@pytest.mark.parametrize("committed", [False, True])
def test_close_loss_replays_original_time_without_fresh_native_end(
    operating, monkeypatch, phase, committed
):
    o = operating
    obj = o.setup[0][2] if phase == "outbox" else o.node.handler.authority.journal
    append = obj.append
    fired = []

    def lost(*args, **kwargs):
        if not fired and (phase == "outbox" or args[0] == phase):
            fired.append(True)
            if committed:
                append(*args, **kwargs)
            raise OSError("TEST private response lost")
        return append(*args, **kwargs)

    monkeypatch.setattr(obj, "append", lost)
    with pytest.raises(GPUAllocationError):
        o.issuer.close_operational_allocation()
    monkeypatch.setattr(obj, "append", append)
    assert fired and o.setup[3].gpu_claims
    closed = o.node.handler.authority.journal.state().get("gpu_allocation_close")
    if closed is not None:
        scans = sum(s in {"pidfd", "member", "root"} for s in o.scans)
        o.setup[0][5][0] += timedelta(seconds=1000)
        o.setup[0][7][3][0] = replace(o.setup[0][7][3][0], permission_current=False)
        o.node.handler.authority.gpu_allocation_issuer = None
        resumed = OriginalGPUAllocationIssuer(o.node, o.issuer.custody)
        assert resumed.close_operational_allocation()["retained"] == 2
        assert sum(s in {"pidfd", "member", "root"} for s in o.scans) == scans
        assert o.node.handler.authority.journal.state()["gpu_allocation_close"] == closed
    else:
        assert o.issuer.close_operational_allocation()["retained"] == 2


@pytest.mark.parametrize("phase", ["GPUOperationalReleaseFact", "outbox"])
@pytest.mark.parametrize("committed", [False, True])
def test_fact_loss_recovers_committed_bytes_without_new_native_fact(
    operating, monkeypatch, phase, committed
):
    o = operating
    p = producer(o)
    obj = o.source.box if phase == "outbox" else p.authority.journal
    append = obj.append
    fired = []

    def lost(*args, **kwargs):
        if not fired and (phase == "outbox" or args[0] == phase):
            fired.append(True)
            if committed:
                append(*args, **kwargs)
            raise OSError("TEST private response lost")
        return append(*args, **kwargs)

    monkeypatch.setattr(obj, "append", lost)
    with pytest.raises(GPUOperationalFactError):
        p.observe()
    monkeypatch.setattr(obj, "append", append)
    assert fired
    if p._rows():
        before = deepcopy(p._rows())
        scans = sum(s in {"pidfd", "member", "root"} for s in o.scans)
        o.responses[0]["current_registration"] = False
        monkeypatch.setattr(
            kernel_end,
            "pidfd_exit",
            lambda *_: pytest.fail("committed raw recovery must not re-observe"),
        )
        assert p.recover()["retained"] == 1
        assert p._rows() == before
        assert sum(s in {"pidfd", "member", "root"} for s in o.scans) == scans
    else:
        assert p.recover()["retained"] == 0
        assert p.observe()["retained"] == 1
    assert o.setup[3].gpu_claims and "gpu_claim_release_intent" not in p.authority.journal.state()


@pytest.mark.parametrize("mode", ["close", "fact"])
@pytest.mark.parametrize("failure", ["live-anchor", "populated-member", "replaced-handle"])
def test_positive_original_end_required_not_absence_or_cleanup_receipt(
    operating, monkeypatch, mode, failure
):
    o = operating
    p = producer(o) if mode == "fact" else None
    if failure == "live-anchor":
        monkeypatch.setattr(
            kernel_end,
            "pidfd_exit",
            lambda *_: (_ for _ in ()).throw(ValueError("TEST not exited")),
        )
    elif failure == "populated-member":
        monkeypatch.setattr(
            kernel_end, "cgroup_end", lambda *_: (_ for _ in ()).throw(ValueError("TEST populated"))
        )
    else:
        o.held.anchor.original = replace(
            o.held.original.anchor, start_ticks=o.held.original.anchor.start_ticks + 1
        )
    with pytest.raises(GPUOperationalFactError if p is not None else GPUAllocationError):
        p.observe() if p is not None else o.issuer.close_operational_allocation()
    state = o.node.handler.authority.journal.state()
    assert not state.get("gpu_operational_facts") and o.source.box.status()["retained"] == 0
    assert o.setup[3].gpu_claims
    if p is None:
        assert "gpu_allocation_close" not in state


@pytest.mark.parametrize("stage", ["close", "fact"])
def test_permission_revocation_after_kernel_read_cannot_commit(operating, monkeypatch, stage):
    o = operating
    p = producer(o) if stage == "fact" else None
    original = kernel_end.pidfd_exit

    def revoke(*args):
        value = original(*args)
        o.setup[0][7][3][0] = replace(o.setup[0][7][3][0], permission_current=False)
        return value

    monkeypatch.setattr(kernel_end, "pidfd_exit", revoke)
    with pytest.raises(GPUOperationalFactError if p is not None else GPUAllocationError):
        p.observe() if p is not None else o.issuer.close_operational_allocation()
    assert not o.node.handler.authority.journal.state().get("gpu_operational_facts")
    assert o.source.box.status()["retained"] == 0 and o.setup[3].gpu_claims


def test_selected_operating_basis_cannot_use_legacy_close_or_claim_release(operating):
    from uuid import uuid4

    o = operating
    with pytest.raises(GPUAllocationError):
        o.issuer.close_retired_allocation()
    p = producer(o)
    p.observe()
    with pytest.raises(GPUAllocationError):
        o.issuer.release_claim(str(uuid4()))
    assert o.setup[3].gpu_claims and "gpu_claim_release_intent" not in p.authority.journal.state()


def test_new_operations_dispatch_without_user_supplied_receipts(operating):
    o = operating
    request = {"target_sha256": o.node.target_sha256, "custody_sha256": o.node.custody_sha256}
    assert o.node.dispatch(request | {"operation": "allocation-close-operational"})["retained"] == 2
    p = producer(o)
    assert o.node.dispatch(request | {"operation": "release-operational"})["retained"] == 1
    assert o.node.dispatch(request | {"operation": "release-operational-recover"})["retained"] == 1
    assert len(p._rows()) == 1
    from gpu_platform_agent.runtime_gpu_node import GPUNodeError

    with pytest.raises(GPUNodeError):
        o.node.dispatch(request | {"operation": "release-operational", "raw": {}})


def test_existing_API_accepts_operating_raw_not_settlement_then_revokes(operating, h):
    from conftest import query
    from gpu_platform_agent.authority_relay import AuthorityRemote
    from test_release_authority import register
    from test_runtime_allocation_head_api import APITransport

    o = operating
    p = producer(o)
    before = {
        name: query(h, f"SELECT count(*) AS n FROM control.{name}")[0]["n"]
        for name in ("ledger", "usage_intervals")
    }
    register(h, o.source.box.registered, token=o.source.remote.token)
    for name in ("get_registration", "list_sessions", "get_session", "get_receipt", "append_fact"):
        setattr(o.source.remote, name, getattr(AuthorityRemote, name).__get__(o.source.remote))
    o.source.remote.http = APITransport(h.client)
    assert p.observe()["retained"] == 1 and p.flush()["acknowledged"] == 1
    raw = deepcopy(p._rows()[0]["fact"])
    assert o.source.remote.get_receipt(raw["session_id"], 1)["decision"] == "Accepted"
    assert {
        name: query(h, f"SELECT count(*) AS n FROM control.{name}")[0]["n"] for name in before
    } == before
    assert o.setup[3].gpu_claims
    with h.db.uow() as u:
        u.release_authority.revoke(o.source.box.registered["registration"]["source_id"], 1)
        u.commit()
    o.setup[0][5][0] += timedelta(seconds=1)
    with pytest.raises(GPUOperationalFactError):
        p.observe()
    assert p._rows()[0]["fact"] == raw and len(p._rows()) == 1


def test_codec_rejects_forged_end_receipts_policy_and_physical_escalation(operating):
    o = operating
    p = producer(o)
    p.observe()
    original = deepcopy(p._rows()[0])
    state = p.authority.journal.state()
    for fault in (
        "policy",
        "receipt",
        "hash",
        "live",
        "member",
        "mode",
        "physical",
        "session",
        "flag",
        "census",
    ):
        value = deepcopy(original)
        if fault == "policy":
            value["operating_policy_sha256"] = "f" * 64
        elif fault == "receipt":
            value["receipts"]["ownership_release"]["grant"]["program"]["program_id"] += 1
        elif fault == "hash":
            value["fact"]["evidence"]["runtime_end_sha256"] = "f" * 64
        elif fault == "live":
            value["end"]["anchor_exit"]["exited"] = False
        elif fault == "member":
            value["end"]["member_end"]["identity"]["inode"] += 1
        elif fault == "mode":
            value["profile"] = "runtime-gpu-physical-release-fact/v2"
        elif fault == "physical":
            value["fact"]["evidence"]["physical_backing_verified"] = True
        elif fault == "session":
            value["source"]["session_id"] = "ffffffff-ffff-4fff-8fff-ffffffffffff"
        elif fault == "flag":
            value["fact"]["settlement_authorized"] = True
        else:
            value["end"]["census_sha256"] = "0" * 64
        with pytest.raises(ValueError):
            contract.validate(
                value,
                p.authority.journal.binding,
                state["operations"],
                state["gpu_allocation_open"],
                state["gpu_allocation_close"],
                state["deadline_kernel"],
                None,
                operating_policy=state["gpu_operating_policy"],
            )
    assert p._rows() == [original]


def test_keyless_native_owner_recovery_copies_only_original_operating_fact(
    operating, monkeypatch, tmp_path
):
    from gpu_platform_agent.runtime_release_recovery import (
        ReleaseRecoveryError,
        RuntimeReleaseRawRecovery,
    )
    from test_runtime_release_recovery import declaration

    o = operating
    p = producer(o)
    value = declaration(o.source, p)
    with monkeypatch.context() as patch:
        patch.setattr(
            o.source.box, "append", lambda *_: (_ for _ in ()).throw(OSError("TEST raw copy lost"))
        )
        with pytest.raises(GPUOperationalFactError):
            p.observe()
    original = deepcopy(p._rows()[0]["fact"])
    assert o.source.box.status()["retained"] == 0
    body = bootstrap.receipt(value["directory"], value["bootstrap_sha256"])
    key_path = Path(body["key_file"])
    assert key_path.is_relative_to(tmp_path)
    o.source.close()
    p.authority.close()
    key_path.unlink()  # Exact NEW TEST native key only, never source/raw/PVC/production.
    monkeypatch.setattr(
        kernel_end, "pidfd_exit", lambda *_: pytest.fail("raw recovery cannot observe end")
    )
    config = tmp_path / "operating-recovery.json"
    config.write_bytes(canonical(value))
    config.chmod(0o600)
    native_before = Path(value["directory"], "boundary.sqlite3").read_bytes()
    command = subprocess.run(
        [
            sys.executable,
            "-I",
            "-B",
            "-m",
            "gpu_platform_agent.runtime_release_recovery",
            "--input",
            str(config),
        ],
        env={
            "PATH": "/usr/bin:/bin",
            "PYTHONDONTWRITEBYTECODE": "1",
            "KUBECONFIG": str(tmp_path / "no-cluster"),
            "DOCKER_HOST": "unix://" + str(tmp_path / "no-docker"),
        },
        capture_output=True,
        text=True,
        timeout=30,
    )
    assert command.returncode == 0 and command.stderr == ""
    output = json.loads(command.stdout)
    assert output["retained"] == 1 and output["acknowledged"] == 0
    assert all(
        output[name] is False
        for name in (
            "accounting_eligible",
            "release_verified",
            "settlement_authorized",
            "execution_enabled",
            "physical_release_verified",
        )
    )
    assert Path(value["directory"], "boundary.sqlite3").read_bytes() == native_before
    recovered = RuntimeReleaseRawRecovery(value)
    try:
        assert recovered.recover()["retained"] == 1
        rows = recovered.source.box.c.execute("SELECT raw FROM facts").fetchall()
        assert rows == [(canonical(original).decode(),)]
    finally:
        recovered.close()
    changed = deepcopy(value)
    changed["source"]["transport"]["server"] = "http://localhost:12345"
    changed["source_declaration_sha256"] = digest(changed["source"])
    with pytest.raises(ReleaseRecoveryError):
        RuntimeReleaseRawRecovery(changed)
    assert o.setup[3].gpu_claims
