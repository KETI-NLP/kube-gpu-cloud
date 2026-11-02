"""Original pidfds/signed journal; root/init/placement/BPF are explicit TEST doubles."""

import hashlib
import os
from concurrent.futures import ThreadPoolExecutor
from contextlib import contextmanager
from copy import deepcopy
from dataclasses import asdict, replace
from datetime import timedelta
from types import SimpleNamespace
from uuid import uuid4

import pytest
import test_runtime_gpu_slice as slice_fixture
from gpu_platform_agent import runtime_device_install as device_mod
from gpu_platform_agent import runtime_gpu_allocation as issuer_mod
from gpu_platform_agent import runtime_gpu_kernel_custody as custody_mod
from gpu_platform_agent import runtime_gpu_kernel_install as install
from gpu_platform_agent import runtime_gpu_node as gpu_node
from gpu_platform_agent import runtime_provision as provision
from gpu_platform_agent.cgroup_device_boundary import DeviceBoundaryPolicy
from gpu_platform_agent.cgroup_devices import BpfDeviceKernel, ProgramPin
from gpu_platform_agent.runtime_cri_peer import KernelProcessHandle
from gpu_platform_agent.runtime_gpu_allocation import OriginalGPUAllocationIssuer
from gpu_platform_agent.runtime_sandbox_kernel import CgroupHandle, CgroupIdentity
from gpu_platform_evidence import canonical, digest
from gpu_platform_evidence import runtime_gpu_boundary as contract
from test_runtime_creator_lease import member_for, original

target = slice_fixture.target
elf = slice_fixture.elf
native_setup = slice_fixture.native_setup
native_os = slice_fixture.native_os
head = slice_fixture.head
handler_setup = slice_fixture.handler_setup
gpu_setup = slice_fixture.gpu_setup
image_native = slice_fixture.image_native
inputs = slice_fixture.inputs
prepared = slice_fixture.prepared


@pytest.fixture
def setup(prepared, tmp_path, monkeypatch, request):
    bundle, factory, *_ = prepared
    with original(member_for(bundle.target)) as (owner, _, _):
        lease = owner.application(bundle.target)
        factory["creation_lease"] = lease
        node, receipt = provision.create_node(bundle, **factory)
        kernel, calls, programs, attached = BpfDeviceKernel(), [], {}, set()
        controls = {"live": True, "slow": None, "attach_loss": False}
        majors = tuple(
            sorted(
                {
                    n.major
                    for n in node.handler.native.gpu_spec.mapping.nodes
                    if n.path.startswith("/dev/nvidia")
                }
            )
        )
        policy = DeviceBoundaryPolicy(majors, 2, 222)
        profile = getattr(request, "param", "legacy")
        infrastructure = "infrastructure" in profile
        if infrastructure:
            from gpu_platform_agent.cgroup_device_infrastructure import (
                InfrastructureDeviceBoundaryPolicy,
            )
            from test_runtime_gpu_infrastructure import declared

            declared_policy = declared()
            declared_policy["scope"] = asdict(owner.scope)
            for participant in declared_policy["participants"]:
                participant["process"]["boot_id"] = owner.scope.boot_id
            policy = InfrastructureDeviceBoundaryPolicy(majors, 2, 222, canonical(declared_policy))
        root, parent = object.__new__(CgroupHandle), object.__new__(CgroupHandle)
        for handle, group, inode in (
            (root, "/", 1),
            (parent, custody_mod.managed_parent(owner.scope), 222),
        ):
            path = tmp_path / ("TEST-root" if inode == 1 else "TEST-parent")
            path.mkdir()
            handle.fd = os.open(path, os.O_RDONLY | os.O_DIRECTORY)
            handle.group = group
            handle.original = CgroupIdentity(17, inode, 0, 0, 0o40755)
            handle.inspect = lambda h=handle: h.original
        init_identity = SimpleNamespace(sha256="f" * 64)
        host_init = object.__new__(KernelProcessHandle)
        host_init.inspect = lambda: init_identity

        def identities(
            supplied_lease, host, original_init, r, p, rule, namespace, *, owner_only=False
        ):
            # TEST privileged proof only. Actual developer process is neither
            # host init/root nor placed in this dedicated systemd slice.
            assert controls["live"]
            assert host is host_init and original_init is init_identity
            assert r is root and p is parent and rule == policy
            assert root.original.inode == 1 and parent.original.inode == policy.ancestor_id
            assert parent.group == custody_mod.managed_parent(owner.scope)
            owner.current() if owner_only else supplied_lease.current()

        @contextmanager
        def loaded(rule):
            pin = ProgramPin(
                101 + len(programs),
                (hashlib.sha256 if "sha256" in profile else hashlib.sha1)(
                    rule.instructions
                ).hexdigest()[:16],
                11 + len(programs),
                0,
                len(rule.instructions),
            )
            programs[pin.program_id] = pin
            calls.append(("load", rule.sha256))
            if controls["slow"] is not None:
                controls["slow"]()
            yield pin.program_id, pin

        def attach(fd, program_fd, *, before_effect):
            before_effect()
            calls.append(("attach", fd, program_fd))
            attached.add(program_fd)
            if controls["attach_loss"]:
                raise OSError("TEST secret response loss")
            return programs[program_fd]

        def current(fd, pin):
            assert programs.get(pin.program_id) == pin and pin.program_id in attached
            return pin

        monkeypatch.setattr(kernel, "loaded", loaded)
        monkeypatch.setattr(kernel, "attach", attach)
        monkeypatch.setattr(kernel, "current", current)
        monkeypatch.setattr(kernel, "current_effective", lambda a, b, pin: current(a, pin))
        monkeypatch.setattr(install, "original_handles", identities)

        def original_custody(value):
            identities(
                value.lease,
                value.host_init,
                value.init_identity,
                value.root,
                value.parent,
                value.policy,
                value.namespace,
            )
            kernel.current(value.root.fd, value.program)

        monkeypatch.setattr(custody_mod.OriginalGPUKernelCustody, "_original", original_custody)
        monkeypatch.setattr(custody_mod.OriginalGPUKernelCustody, "_foreign_fds", lambda *a: None)
        try:
            value = install.OriginalGPUKernelInstaller(
                node, lease, host_init, root, parent, policy, kernel=kernel
            )
            yield SimpleNamespace(
                prepared=prepared,
                node=node,
                installer=value,
                lease=lease,
                owner=owner,
                calls=calls,
                programs=programs,
                controls=controls,
                root=root,
                parent=parent,
                kernel=kernel,
                receipt=receipt,
            )
        finally:
            node.handler.authority.close()
            root.close()
            parent.close()


def history(s):
    return s.node.handler.authority.journal.bundle()


@pytest.mark.parametrize("failure_at", [None, "before", "census", "after"])
@pytest.mark.parametrize("failure_type", [OSError, PermissionError, ValueError])
def test_readonly_host_preflight_brackets_exact_census_without_kernel_or_history(
    setup, monkeypatch, failure_at, failure_type
):
    s, calls = setup, []
    before, original_slot = history(setup), setup.owner.gpu_boundary_installer
    original_handles = install.original_handles

    def identities(*args, **kwargs):
        stage = "before" if not calls else "after"
        calls.append(stage)
        assert args[:1] == (s.lease,) and args[1] is s.installer.host_init
        assert args[3:6] == (s.root, s.parent, s.installer.policy)
        original_handles(*args, **kwargs)
        if failure_at == stage:
            raise failure_type("TEST current original host unavailable")

    def census(owner, policy, protected, owned):
        calls.append("census")
        assert owner is s.owner and policy is s.installer.policy
        assert protected == set(policy.protected_majors) and owned is None
        if failure_at == "census":
            raise failure_type("TEST incomplete original FD/VMA census")

    monkeypatch.setattr(custody_mod, "original_handles", identities)
    monkeypatch.setattr(custody_mod, "_foreign_fds", census)
    args = (s.lease, s.installer.host_init, s.root, s.parent, s.installer.policy)
    if failure_at is None:
        assert custody_mod.preflight_host_fds(*args) is None
        assert calls == ["before", "census", "after"]
    else:
        with pytest.raises(custody_mod.GPUKernelCustodyError):
            custody_mod.preflight_host_fds(*args)
        assert calls[-1] == failure_at
    assert not s.calls and history(s) == before
    assert s.owner.gpu_boundary_installer is original_slot and not s.owner.gpu_claims


@pytest.mark.parametrize("index", range(5))
def test_preflight_rejects_foreign_ports_before_host_or_census_reads(setup, monkeypatch, index):
    s = setup
    args = [s.lease, s.installer.host_init, s.root, s.parent, s.installer.policy]
    args[index] = object()
    monkeypatch.setattr(custody_mod, "original_handles", lambda *a: pytest.fail("foreign read"))
    monkeypatch.setattr(custody_mod, "_foreign_fds", lambda *a: pytest.fail("foreign census"))
    with pytest.raises(custody_mod.GPUKernelCustodyError):
        custody_mod.preflight_host_fds(*args)
    assert not s.calls


@pytest.mark.parametrize(
    "setup", ["legacy", "infrastructure", "sha256", "sha256-infrastructure"], indirect=True
)
def test_attempt_program_ready_same_journal_and_32_competitors(setup):
    s = setup
    before = history(s)
    with ThreadPoolExecutor(max_workers=16) as pool:
        results = list(pool.map(lambda _: s.installer.install(), range(32)))
    assert sum(r["native_invoked"] for r in results) == 1 and len(s.calls) == 2
    assert history(s)["records"][:-3] == before["records"]
    assert [r["body"]["kind"] for r in history(s)["records"][-3:]] == [
        "GPUKernelAttempt",
        "GPUKernelProgram",
        "GPUKernelReady",
    ]
    assert all(
        not r[name]
        for r in results
        for name in (
            "allocation_authority_verified",
            "independent_deadline_verified",
            "physical_release_verified",
            "execution_enabled",
            "settlement_authorized",
            "accounting_eligible",
        )
    )
    state = s.node.handler.authority.journal.state()
    assert state["gpu_kernel_boundary"]["ready"]
    assert "gpu_allocation_open" not in state and "allocation_snapshots" not in state
    assert s.prepared[2].status()["retained"] == 0 and not s.owner.gpu_claims
    custody = s.installer.custody_for(s.lease)
    assert custody.program.program_id == state["gpu_kernel_boundary"]["program"]["program_id"]
    assert custody.root is s.root and custody.parent is s.parent and custody.lease is s.lease


@pytest.mark.parametrize("kind", ["GPUKernelAttempt", "GPUKernelProgram", "GPUKernelReady"])
@pytest.mark.parametrize("committed", [False, True])
@pytest.mark.parametrize("setup", ["legacy", "sha256"], indirect=True)
def test_journal_loss_never_reloads_or_reattaches(setup, kind, committed):
    s = setup
    journal = s.node.handler.authority.journal
    append = journal.append

    def fail(name, *args):
        if name == kind:
            if committed:
                append(name, *args)
            raise OSError("TEST private credential")
        return append(name, *args)

    journal.append = fail
    with pytest.raises(install.GPUKernelInstallError, match="^RuntimeGPUKernelInstallRejected$"):
        s.installer.install()
    journal.append = append
    before, effects = history(s), list(s.calls)
    state = journal.state().get("gpu_kernel_boundary")
    if state is not None and state["program"] is not None:
        assert not s.installer.install()["native_invoked"]
        assert journal.state()["gpu_kernel_boundary"]["ready"]
    else:
        with pytest.raises(install.GPUKernelInstallError):
            s.installer.install()
        assert history(s) == before
    assert s.calls == effects and s.owner.gpu_boundary_installer is s.installer
    with pytest.raises(install.GPUKernelInstallError):
        install.OriginalGPUKernelInstaller(
            s.node,
            s.lease,
            s.installer.host_init,
            s.root,
            s.parent,
            s.installer.policy,
            kernel=s.kernel,
        )


def test_unknown_attach_response_is_not_adopted_by_matching_kernel_program(setup):
    s = setup
    s.controls["attach_loss"] = True
    with pytest.raises(install.GPUKernelInstallError):
        s.installer.install()
    assert len(s.calls) == 2 and len(s.programs) == 1
    before = history(s)
    s.controls["attach_loss"] = False
    with pytest.raises(install.GPUKernelInstallError):
        s.installer.install()
    with pytest.raises(install.GPUKernelInstallError):
        s.installer.custody_for(s.lease)
    assert history(s) == before and len(s.calls) == 2


@pytest.mark.parametrize(
    "loss", ["permission", "deadline", "identity", "namespace", "slot", "program"]
)
def test_pre_effect_recheck_and_known_readback_loss_close_admission(setup, loss):
    s = setup
    if loss in {"permission", "deadline", "identity"}:

        def lost():
            if loss == "permission":
                values = s.prepared[7][3]
                values[0] = replace(values[0], permission_current=False)
            elif loss == "deadline":
                s.prepared[5][0] = s.installer.target.binding.deadline + timedelta(seconds=1)
            else:
                s.controls["live"] = False

        s.controls["slow"] = lost
        with pytest.raises(install.GPUKernelInstallError):
            s.installer.install()
        assert len(s.calls) == 1  # LOAD is not attach; no retry after intent
    else:
        s.installer.install()
        if loss == "namespace":
            s.installer.namespace += 1
        elif loss == "slot":
            s.owner.gpu_boundary_installer = object()
        else:
            s.programs.clear()
        before = history(s)
        with pytest.raises(install.GPUKernelInstallError):
            s.installer.install()
        with pytest.raises(install.GPUKernelInstallError):
            s.installer.custody_for(s.lease)
        assert history(s) == before and len(s.calls) == 2


def test_known_root_is_not_a_new_grant_after_first_member_loss_or_expiry(setup):
    s = setup
    s.installer.install()
    s.lease._lost = True
    s.prepared[5][0] = s.installer.target.binding.deadline + timedelta(seconds=1)
    before = history(s)
    assert not s.installer.install()["native_invoked"]
    with pytest.raises(install.GPUKernelInstallError):
        s.installer.custody_for(s.lease)
    fresh_member = s.owner.application(s.installer.target)
    assert s.installer.custody_for(fresh_member).lease is fresh_member
    assert history(s) == before and len(s.calls) == 2


@pytest.mark.parametrize("retained", ["ready", "program", "attempt"])
@pytest.mark.parametrize("setup", ["legacy", "infrastructure"], indirect=True)
def test_restore_same_retained_installer_and_handles_no_kernel_effect(setup, retained):
    s = setup
    journal = s.node.handler.authority.journal
    append = journal.append
    if retained == "ready":
        s.installer.install()
    else:

        def loss(kind, *args):
            if kind == ("GPUKernelReady" if retained == "program" else "GPUKernelProgram"):
                raise OSError("TEST result loss")
            return append(kind, *args)

        journal.append = loss
        with pytest.raises(install.GPUKernelInstallError):
            s.installer.install()
        journal.append = append
    before = history(s)
    s.node.handler.authority.close()
    factory = s.prepared[1]
    with gpu_node.restore(
        str(factory["journal_directory"]),
        s.receipt,
        current_reader=factory["current_reader"],
        head_reader=factory["head_reader"],
        os_reader=factory["os_reader"],
        clock=factory["clock"],
        kernel=s.kernel,
    ) as restored:
        s.installer.rebind(restored)
        if retained == "attempt":
            with pytest.raises(install.GPUKernelInstallError):
                s.installer.install()
            assert restored.handler.authority.journal.bundle() == before
        else:
            assert not s.installer.install()["native_invoked"]
            assert s.installer.custody_for(s.lease).root is s.root
            assert (
                restored.handler.authority.journal.bundle()["records"][: len(before["records"])]
                == before["records"]
            )
        assert len(s.calls) == 2


@pytest.mark.parametrize("setup", ["infrastructure"], indirect=True)
@pytest.mark.parametrize(
    "field", ["PID", "birth", "boot", "group", "minor", "image", "invocation", "scope", "callback"]
)
def test_existing_signed_journal_rejects_infrastructure_change_before_effect(setup, field):
    s = setup
    payload = deepcopy(s.installer._attempt())
    declaration = payload["policy"]["infrastructure"]
    participant = declaration["participants"][0]
    if field == "PID":
        participant["process"]["pid"] += 1
    elif field == "birth":
        participant["process"]["start_ticks"] += 1
    elif field == "boot":
        participant["process"]["boot_id"] = str(uuid4())
    elif field == "group":
        participant["cgroup"]["inode"] += 1
    elif field == "minor":
        participant["devices"][0][1] += 1
    elif field == "image":
        participant["binding"]["image_id"] = "TEST@sha256:" + "f" * 64
    elif field == "invocation":
        declaration["participants"][-1]["binding"]["invocation"] = "f" * 32
    elif field == "scope":
        declaration["scope"]["node_uid"] = str(uuid4())
    else:
        declaration["callback"] = "module.provider"
    before = history(s)
    with pytest.raises((ValueError, TypeError)):
        s.node.handler.authority.journal.append(
            "GPUKernelAttempt",
            contract.record_id(
                s.node.handler.authority.journal.binding, "GPUKernelAttempt", payload
            ),
            payload,
        )
    assert history(s) == before and not s.calls


def test_no_request_installer_or_broad_parent_fallback(setup):
    s = setup
    with pytest.raises(gpu_node.GPUNodeError):
        s.node.dispatch(slice_fixture.request(s.node, "gpu-kernel-install"))
    s.parent.group = "/system.slice"
    with pytest.raises(install.GPUKernelInstallError):
        s.installer.install()
    assert not s.calls


@pytest.mark.parametrize(
    "field",
    ["target", "creator", "major", "level", "ancestor", "root", "parent", "namespace", "extra"],
)
def test_closed_attempt_replay_rejects_tampering_without_widening_history(setup, field):
    s = setup
    journal = s.node.handler.authority.journal
    payload = deepcopy(s.installer._attempt())
    if field in {"target", "creator"}:
        payload[field + "_sha256"] = "0" * 64
        if field == "creator":
            # Hash syntax alone cannot know a live creator; actual installer
            # binds its immutable original attempt before any effect.
            s.installer._append("GPUKernelAttempt", payload)
            with pytest.raises(install.GPUKernelInstallError):
                s.installer.install()
            assert not s.calls
            return
    elif field == "major":
        payload["policy"]["protected_majors"] = [True]
    elif field == "level":
        payload["policy"]["ancestor_level"] = True
    elif field == "ancestor":
        payload["policy"]["ancestor_id"] += 1
    elif field == "root":
        payload["root"]["inode"] = 2
    elif field == "parent":
        payload["parent_group"] = "/system.slice"
    elif field == "namespace":
        payload["namespace_inode"] = True
    else:
        payload["authorized"] = True
    before = canonical(history(s))
    with pytest.raises((ValueError, TypeError)):
        journal.append(
            "GPUKernelAttempt",
            contract.record_id(journal.binding, "GPUKernelAttempt", payload),
            payload,
        )
    assert canonical(history(s)) == before and not s.calls


def test_ready_cannot_precede_program_and_attempt_cannot_repeat(setup):
    s = setup
    attempt = s.installer._attempt()
    s.installer._append("GPUKernelAttempt", attempt)
    payload = {
        "attempt_sha256": digest(attempt),
        "program": {
            "program_id": 99,
            "tag": "a" * 16,
            "load_time_ns": 1,
            "owner": 0,
            "translated_bytes": 16,
        },
    }
    before = history(s)
    for kind, value in (("GPUKernelReady", payload), ("GPUKernelAttempt", attempt)):
        with pytest.raises(ValueError):
            s.installer._append(kind, value)
    assert history(s) == before and not s.calls


def test_root_ready_feeds_same_original_allocator_without_raw_or_launch_grant(setup):
    s = setup
    s.installer.install()
    custody = s.installer.custody_for(s.lease)
    issuer = OriginalGPUAllocationIssuer(s.node, custody)
    assert issuer.custody is custody and s.node.handler.authority.gpu_allocation_issuer is issuer
    assert s.prepared[2].status()["retained"] == 0 and not s.owner.gpu_claims
    state = s.node.handler.authority.journal.state()
    assert "gpu_allocation_attempt" not in state and "device-allow" not in state["operations"]


def test_installed_root_same_member_grant_Open_and_source_without_authority_elevation(
    setup, monkeypatch
):
    s = setup
    s.installer.install()
    s.node.handler.installer.run = s.prepared[7][2].installer.run
    s.node.handler.install_deadline("anchor")
    s.node.handler.install_deadline("timer")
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
    custody = s.installer.custody_for(s.lease)
    issuer = OriginalGPUAllocationIssuer(s.node, custody)
    result = s.node.dispatch(slice_fixture.request(s.node))
    state = s.node.handler.authority.journal.state()
    assert result["retained"] == 1 and len(s.calls) == 4
    assert (
        state["gpu_allocation_open"]["boundary"]["program"]
        == state["gpu_kernel_boundary"]["program"]
    )
    assert state["gpu_allocation_open"]["program"] != state["gpu_kernel_boundary"]["program"]
    assert issuer.current() and not result["allocation_authority_verified"]
    assert not result["physical_release_verified"] and s.owner.gpu_claims
    assert s.node.dispatch(slice_fixture.request(s.node))["retained"] == 1 and len(s.calls) == 4


def test_unresolved_root_history_cannot_admit_allocation_attempt(setup):
    from gpu_platform_evidence import runtime_gpu_allocation as allocation_contract

    s = setup
    s.installer._append("GPUKernelAttempt", s.installer._attempt())
    journal = s.node.handler.authority.journal
    payload = {
        "target_sha256": s.installer.target.sha256,
        "intent_sha256": s.installer.target.allocation_sha256,
        "creator_sha256": s.owner.creator_identity.sha256,
        "device_uuids": list(s.node.handler.native.gpu_spec.devices),
    }
    before = history(s)
    with pytest.raises(ValueError):
        journal.append(
            "GPUAllocationAttempt",
            allocation_contract.attempt_id(journal.binding, payload),
            payload,
        )
    assert history(s) == before and not s.calls


def test_untrusted_constructor_has_no_side_effects():
    with pytest.raises(install.GPUKernelInstallError):
        install.OriginalGPUKernelInstaller(*([object()] * 6))
