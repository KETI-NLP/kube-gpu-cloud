"""Same signed root/deadline/grant journals; host/PID1/BPF ports are TEST only.

Real S1 worker reads are covered separately. These tests do NOT claim actual
root attachment, driver/FD authority, physical release or central settlement.
"""

import os
from contextlib import contextmanager
from types import SimpleNamespace

import pytest
import test_runtime_gpu_kernel_install as fixture
from gpu_platform_agent import runtime_device_install as device_mod
from gpu_platform_agent import runtime_gpu_allocation as issuer_mod
from gpu_platform_agent import runtime_gpu_kernel_custody as custody_mod
from gpu_platform_agent.runtime_cri import CRIInvocation
from gpu_platform_agent.runtime_cri_peer import (
    _CALLER_TOKEN,
    CRICallerScope,
    CRIFirstCreateAuthorizer,
)
from gpu_platform_agent.runtime_gpu_host_admission import OriginalGPUHostAdmission
from gpu_platform_agent.runtime_gpu_host_install import OriginalGPUHostInstaller
from gpu_platform_agent.runtime_gpu_host_runtime import OriginalGPUHostRuntime
from runtime_gpu_reference_fixture import retained

target = fixture.target
elf = fixture.elf
native_setup = fixture.native_setup
native_os = fixture.native_os
head = fixture.head
handler_setup = fixture.handler_setup
gpu_setup = fixture.gpu_setup
image_native = fixture.image_native
inputs = fixture.inputs
prepared = fixture.prepared
setup = fixture.setup


@pytest.fixture
def native(setup, monkeypatch, tmp_path):
    s = setup
    host = object.__new__(OriginalGPUHostInstaller)
    host.bootstrap = host.bootstrap_pin = None  # Explicit legacy TEST host.
    host.journal, host.plan = retained(tmp_path, s.owner.scope, s.owner.creator_identity)
    host.manager = SimpleNamespace(peer=s.installer.host_init)
    host.root, host.groups = s.root, {"parent": s.parent}
    host._current = lambda: None  # TEST PID1/S1 port, not a production provider.
    runtime = OriginalGPUHostRuntime(host)
    runtime.owner = runtime.owner_pin = s.owner
    runtime.boundary = s.installer
    controls = {"live": True, "caller": True}

    def admission():
        runtime._local()
        assert controls["live"]  # TEST S1 stop/current port.

    runtime._admission = admission
    runtime.admission = OriginalGPUHostAdmission(runtime)
    s.owner.bind_host_admission(runtime.admission)
    s.node.handler.installer.run = s.prepared[7][2].installer.run
    monkeypatch.setattr(s.node.handler.installer, "require_gpu_kernel", lambda *_: None)
    # Existing root/deadline/grant ordering fixture has TEST OS ports only.
    # Real mandatory GPU kernel linkage is covered in its dedicated tests.
    s.node.device.kernel = s.kernel
    monkeypatch.setattr(
        s.kernel,
        "group",
        lambda fd: (os.fstat(fd).st_dev, os.fstat(fd).st_ino, 0, os.fstat(fd).st_mode),
    )
    original_opened = custody_mod.opened

    @contextmanager
    def opened(path, *, directory):
        reader = device_mod.opened if path == s.node.device.path else original_opened
        with reader(path, directory=directory) as fd:
            yield fd

    monkeypatch.setattr(custody_mod, "opened", opened)
    monkeypatch.setattr(issuer_mod, "opened", opened)
    call = CRIInvocation("create", s.node.handler.native.target.container_id, (), ())

    def caller():
        assert controls["caller"]

    scope = CRICallerScope(s.owner.daemon_identity, call, caller, _seal=_CALLER_TOKEN)
    yield SimpleNamespace(s=s, runtime=runtime, controls=controls, scope=scope)
    scope.close()
    host.journal.close()


def invoke(n):
    n.runtime.prepare_native(
        n.s.node,
        n.s.lease,
        n.s.installer.policy,
        caller_scope=n.scope,
        bootstrap_sha256=n.s.receipt,
    )


def test_original_root_deadline_grant_Open_before_native_same_journal_replay(native):
    n, s = native, native.s
    invoke(n)
    state = s.node.handler.authority.journal.state()
    assert state["gpu_kernel_boundary"]["ready"]
    assert state["gpu_allocation_open"] and state["operations"]["device-allow"]["exit_code"] == 0
    assert state["operations"]["deadline-anchor"]["exit_code"] == 0
    assert state["operations"]["deadline-timer"]["exit_code"] == 0
    assert "create" not in state["operations"]
    assert s.owner.gpu_claims and s.owner.gpu_boundary_installer is s.installer
    assert s.node.handler.authority.gpu_host_admission is n.runtime.admission
    assert s.prepared[2].status()["retained"] == 1 and len(s.calls) == 4
    before = s.node.handler.authority.journal.bundle()
    invoke(n)
    assert s.node.handler.authority.journal.bundle() == before and len(s.calls) == 4


@pytest.mark.parametrize("stage", ["root", "anchor", "timer", "grant", "caller", "host"])
def test_failure_retains_original_node_root_slot_and_signed_effects(native, stage, monkeypatch):
    n, s = native, native.s

    def fail(*_args, **_kwargs):
        reached.append(True)
        raise OSError("TEST private credential not an error response")

    reached = []
    if stage == "root":
        s.controls["attach_loss"] = True
    elif stage in {"anchor", "timer"}:
        original = s.node.handler.install_deadline

        def install(role):
            if role == stage:
                fail()
            return original(role)

        monkeypatch.setattr(s.node.handler, "install_deadline", install)
    elif stage == "grant":
        monkeypatch.setattr(issuer_mod.OriginalGPUAllocationIssuer, "allocate", fail)
    else:
        n.controls["caller" if stage == "caller" else "live"] = False
    with pytest.raises((ValueError, OSError, AssertionError)):
        invoke(n)
    if stage in {"anchor", "timer", "grant"}:
        assert reached == [True]
    state = s.node.handler.authority.journal.state()
    assert "create" not in state["operations"]
    assert not state.get("gpu_allocation_open") and s.prepared[2].status()["retained"] == 0
    assert not s.owner.gpu_claims and s.owner.gpu_boundary_installer is s.installer
    assert n.runtime.boundary is s.installer and s.node.handler.authority.closed is False
    if stage == "root":
        assert state["gpu_kernel_boundary"]["program"] is None
        assert not state["gpu_kernel_boundary"]["ready"] and len(s.calls) == 2
    elif stage in {"anchor", "timer", "grant"}:
        assert state["gpu_kernel_boundary"]["ready"] and len(s.calls) == 2
    else:
        assert not s.calls


def test_new_admission_denied_but_owned_lease_remains_signed_not_fresh_grant(native):
    n, s = native, native.s
    invoke(n)
    before = s.node.handler.authority.journal.bundle()
    n.controls["live"] = False
    with pytest.raises(ValueError):
        s.owner.current()
    with s.node.handler.authority.lease(s.installer.target, "create") as lease:
        with pytest.raises(AssertionError):
            lease.current()
    with s.node.handler.authority.lease(s.installer.target, "kill") as lease:
        lease.current()  # Still existing current reader/ledger, not a fresh host grant.
    assert s.node.handler.authority.journal.bundle() == before
    assert s.owner.gpu_claims and s.prepared[2].status()["retained"] == 1


def test_host_admission_reference_drift_during_provider_io_denied(native):
    n, s = native, native.s
    invoke(n)
    authority = s.node.handler.authority
    original = authority.current_reader

    def changed(target, operation):
        value = original(target, operation)
        authority.gpu_host_admission = None
        return value

    authority.current_reader = changed
    with authority.lease(s.installer.target, "create") as lease:
        with pytest.raises(ValueError):
            lease.current()
    assert s.owner.gpu_claims and s.prepared[2].status()["retained"] == 1


def test_retained_Unresolved_read_not_fresh_admission_but_same_new_intent_still_denied(native):
    n, s = native, native.s
    invoke(n)
    authority = s.node.handler.authority
    with authority.lease(s.installer.target, "create") as original:
        original.intent()  # TEST intent only; no actual native effect or positive authority.
        n.controls["live"] = False
        with pytest.raises(AssertionError):
            original.current()
    before = authority.journal.bundle()
    with authority.lease(s.installer.target, "create") as reader:
        assert reader.lookup().state == "Unresolved"
        assert not reader.current().allocation_current
        with pytest.raises(ValueError):
            reader.intent()  # Existing Unknown is never reexecuted.
    assert authority.journal.bundle() == before
    assert s.owner.gpu_claims and s.prepared[2].status()["retained"] == 1


def test_signed_history_fresh_admission_marker_cannot_be_changed(native):
    n, s = native, native.s
    invoke(n)
    authority = s.node.handler.authority
    before = authority.journal.bundle()
    with authority.lease(s.installer.target, "create") as lease:
        assert lease._new_admission is True
        lease._new_admission = False
        with pytest.raises(ValueError):
            lease.current()
    assert authority.journal.bundle() == before and s.owner.gpu_claims


@pytest.mark.parametrize("stage", ["root", "anchor", "timer", "grant"])
def test_caller_loss_after_effect_retains_receipt_and_never_advances_next_phase(
    native, stage, monkeypatch
):
    n, s = native, native.s
    reached = []
    if stage == "root":
        original = n.runtime._install_boundary

        def boundary(*args, **kwargs):
            result = original(*args, **kwargs)
            reached.append(True)
            n.controls["caller"] = False
            return result

        monkeypatch.setattr(n.runtime, "_install_boundary", boundary)
    elif stage in {"anchor", "timer"}:
        original = s.node.handler.install_deadline

        def deadline(role):
            result = original(role)
            if role == stage:
                reached.append(True)
                n.controls["caller"] = False
            return result

        monkeypatch.setattr(s.node.handler, "install_deadline", deadline)
    else:
        original = issuer_mod.OriginalGPUAllocationIssuer.allocate

        def allocate(issuer):
            result = original(issuer)
            reached.append(True)
            n.controls["caller"] = False
            return result

        monkeypatch.setattr(issuer_mod.OriginalGPUAllocationIssuer, "allocate", allocate)
    with pytest.raises(AssertionError):
        invoke(n)
    assert reached == [True]
    state = s.node.handler.authority.journal.state()
    assert state["gpu_kernel_boundary"]["ready"] and "create" not in state["operations"]
    assert ("deadline-anchor" in state["operations"]) is (stage != "root")
    assert ("deadline-timer" in state["operations"]) is (stage in {"timer", "grant"})
    assert bool(state.get("gpu_allocation_open")) is (stage == "grant")
    assert bool(s.owner.gpu_claims) is (stage == "grant")
    assert s.prepared[2].status()["retained"] == (stage == "grant")
    assert s.owner.gpu_boundary_installer is s.installer


def test_competing_first_resolution_selects_bound_without_new_admission(native):
    from concurrent.futures import ThreadPoolExecutor
    from threading import Event

    n, s = native, native.s
    first = object.__new__(CRIFirstCreateAuthorizer)
    first.creation_lease, first.target, first.bound = s.lease, s.installer.target, None
    waiting = Event()

    def worker():
        waiting.set()
        with first._first_lease():
            return first.bound

    with ThreadPoolExecutor(1) as pool:
        with s.owner.metadata:
            future = pool.submit(worker)
            assert waiting.wait(5)
            first.bound = retained = object()  # TEST already-bound routing port.
            n.controls["live"] = False
        assert future.result(timeout=5) is retained
    with pytest.raises(ValueError):
        s.lease.current()


@pytest.mark.parametrize(
    "managed,extra",
    [
        (True, {}),
        (True, {"gpu_host_runtime": object()}),
        (True, {"gpu_kernel_policy": object()}),
        (True, {"gpu_host_runtime": object(), "gpu_kernel_policy": object()}),
        (False, {"gpu_host_runtime": object(), "gpu_kernel_policy": object()}),
        (1, {}),
    ],
)
def test_managed_factory_missing_or_untyped_host_pair_denied_before_handoff(native, managed, extra):
    from gpu_platform_agent.runtime_cri_bundle import create_cri_node
    from gpu_platform_agent.runtime_cri_origin import ShimOrigin
    from gpu_platform_agent.runtime_provision import ProvisionError

    s = native.s
    origin = object.__new__(ShimOrigin)
    origin.endpoint = SimpleNamespace(
        container_id=s.installer.target.container_id, boot_id=s.installer.target.boot_id
    )
    before = s.node.handler.authority.journal.bundle()
    with pytest.raises(ProvisionError):
        create_cri_node(
            s.installer.target,
            origin=origin,
            handoff={"gpu_managed": managed},
            factory={"creation_lease": s.lease, **extra},
        )
    assert s.node.handler.authority.journal.bundle() == before and not s.calls
    assert not s.owner.gpu_claims and s.prepared[2].status()["retained"] == 0
