"""Actual signed custody/ELF; root, PID1, private OS and BPF are explicit TEST.

Old creator/shim are unavailable. No actual host/GPU/fence/return/accounting or
shared parent/root cleanup acceptance is asserted by these tests.
"""

import hashlib
import os
from concurrent.futures import ThreadPoolExecutor
from contextlib import contextmanager
from dataclasses import asdict, replace
from pathlib import Path
from threading import RLock

import pytest
import test_runtime_gpu_current as f
from gpu_platform_agent import runtime_device_install as device_mod
from gpu_platform_agent import runtime_gpu_node as node_mod
from gpu_platform_agent import runtime_gpu_owned as owned
from gpu_platform_agent.cgroup_device_boundary import DeviceBoundaryPolicy
from gpu_platform_agent.cgroup_devices import BpfDeviceKernel, ProgramPin
from gpu_platform_evidence import digest
from gpu_platform_evidence import runtime_gpu_boundary as boundary
from runtime_private_deadline_fixture import configure as configure_private

target = f.target
elf = f.elf
native_setup = f.native_setup
native_os = f.native_os
head = f.head
handler_setup = f.handler_setup
gpu_setup = f.gpu_setup
image_native = f.image_native
inputs = f.inputs
prepared = f.prepared
setup = f.setup


@pytest.fixture
def retained(setup, tmp_path, monkeypatch, request):
    s = setup
    # The original harmless ELF accepts the optional non-forced CRI flags.
    s["factory"]["cri"] = replace(s["factory"]["cri"], delete_force=False, kill_all=False)
    node, receipt = f.create(s)
    h = node.handler
    journal = h.authority.journal
    history = getattr(request, "param", "ready")
    algorithm = hashlib.sha256 if history.startswith("sha256-") else hashlib.sha1
    history = history.removeprefix("sha256-")
    policy = DeviceBoundaryPolicy(s.get("root_majors", (195,)), 2, 222)
    pin = ProgramPin(
        701, algorithm(policy.instructions).hexdigest()[:16], 91, 0, len(policy.instructions)
    )
    attempt = dict(
        profile=boundary.PROFILE,
        target_sha256=h.native.target.sha256,
        creator_sha256=s["installation"].controller.sha256,
        daemon_sha256=s.get("original_daemon_sha256", "d" * 64),
        host_init_sha256=s["installation"].manager.original.sha256,
        namespace_inode=os.stat("/proc/thread-self/ns/cgroup").st_ino,
        parent_group=h.installer.plan.anchor_group.rsplit("/", 1)[0],
        policy=dict(
            protected_majors=list(policy.protected_majors), ancestor_level=2, ancestor_id=222
        ),
        policy_sha256=policy.sha256,
        root=dict(device=17, inode=1, owner=0, mode=0o40755),
        parent=dict(device=17, inode=222, owner=0, mode=0o40755),
    )
    pin_fixture = None
    pinned_history = history in {"pin-ready", "pin-known", "pin-program-only", "pin-unknown"}
    if pinned_history:
        from gpu_platform_agent.cgroup_device_link import LinkPin, OriginalCgroupDeviceLink
        from test_cgroup_device_link import emulated
        from test_cgroup_device_link_pin import pin_emulation

        native = emulated(BpfDeviceKernel(), monkeypatch, {pin.program_id: pin})
        fd = os.open("/dev/null", os.O_RDONLY)
        link = LinkPin(123, pin.program_id, 1)
        native.state["links"][fd] = (123, pin.program_id, 1, 6)
        original = OriginalCgroupDeviceLink(native.port, fd, 9, native.kernel.group(9), pin, link)
        port, pin_state, _ = pin_emulation(
            monkeypatch, tmp_path, native, token=digest(journal.binding), root_owner=True
        )
        attempt["profile"] = boundary.PIN_PROFILE
        attempt["pin_destination"] = dict(
            directory=port.directory, directory_pin=asdict(port.directory_pin), leaf=port.leaf
        )
        pin_fixture = dict(native=native, original=original, port=port, state=pin_state)
    if history == "link-ready":
        attempt["profile"] = boundary.LINK_PROFILE
    if history != "missing":
        journal.append(
            "GPUKernelAttempt",
            boundary.record_id(journal.binding, "GPUKernelAttempt", attempt),
            attempt,
        )
    payload = dict(attempt_sha256=digest(attempt), program=asdict(pin))
    if history == "link-ready" or pinned_history:
        linked = {
            **payload,
            "link": dict(link_id=123, program_id=pin.program_id, cgroup_id=1, attach_type=6),
        }
        journal.append(
            "GPUKernelLink", boundary.record_id(journal.binding, "GPUKernelLink", linked), linked
        )
    if pin_fixture is not None:
        intent = dict(attempt_sha256=digest(attempt), link_sha256=digest(linked))
        journal.append(
            "GPUKernelPinIntent",
            boundary.record_id(journal.binding, "GPUKernelPinIntent", intent),
            intent,
        )
        file_pin = port.pin(original, before_effect=lambda: None)
        value = {**intent, "file_pin": asdict(file_pin)}
        if history != "pin-unknown":
            journal.append(
                "GPUKernelPin", boundary.record_id(journal.binding, "GPUKernelPin", value), value
            )
        original.close()  # TEST original owner loss; durable pin receipt retained.
    if history in {
        "program",
        "ready",
        "link-ready",
        "pin-ready",
        "pin-program-only",
        "process-known",
        "process-unknown",
    }:
        journal.append(
            "GPUKernelProgram",
            boundary.record_id(journal.binding, "GPUKernelProgram", payload),
            payload,
        )
    if history in {"ready", "link-ready", "pin-ready", "process-known", "process-unknown"}:
        journal.append(
            "GPUKernelReady",
            boundary.record_id(journal.binding, "GPUKernelReady", payload),
            payload,
        )
    if history not in {"pin-known", "pin-program-only", "pin-unknown"}:
        f.install(s, node)

    flags = s["flags"]
    flags.update(
        init=s["installation"].manager.original,
        root_live=True,
        root_hook=lambda: None,
        groups=[],
        bpf_effects=[],
        programs={pin.program_id: pin},
    )
    # Original allow provenance is an explicit TEST producer, not a grant.
    # The production Owned path cannot create/repair it.
    app_group = tmp_path / "app-cgroup-TEST"
    app_group.mkdir(mode=0o700)

    @contextmanager
    def app_open(path, *, directory):
        assert path == "/sys/fs/cgroup" + h.installer.plan.anchor_group and directory
        fd = os.open(app_group, os.O_RDONLY | os.O_DIRECTORY)
        try:
            yield fd
        finally:
            os.close(fd)

    monkeypatch.setattr(device_mod, "opened", app_open)
    info = app_group.stat()
    group = dict(device=info.st_dev, inode=info.st_ino, owner=0, mode=info.st_mode)
    if history not in {"pin-known", "pin-program-only", "pin-unknown"}:
        op = "device-allow"
        node.device._append(
            "Dispatch",
            op,
            dict(
                operation=op,
                target_sha256=h.native.target.sha256,
                plan_sha256=h.plan_sha256,
                policy_sha256=node.device.policy_sha256,
                cgroup=group,
            ),
        )
        app_pin = ProgramPin(702, "b" * 16, 92, 0, 136)
        node.device._append("DeviceProgram", op, dict(operation=op, program=asdict(app_pin)))
        node.device._append("Receipt", op, dict(operation=op, exit_code=0, program=asdict(app_pin)))
        flags["programs"][702] = app_pin
    if history in {"process-known", "process-unknown"}:
        from gpu_platform_agent.runtime_sandbox_process import (
            CgroupIdentity,
            GPUProcessSnapshot,
            NativeProcessIdentity,
        )
        from gpu_platform_evidence import runtime_dispatch as dispatch
        from gpu_platform_evidence.runtime_gpu_process import PROFILE

        # Explicit signed historical fixture; no user process/OS/GPU effect.
        op_id = dispatch.operation_id(journal.binding, "create")
        journal.append(
            "Dispatch",
            op_id,
            dict(
                operation="create",
                target_sha256=h.native.target.sha256,
                process_identity_profile=PROFILE,
            ),
        )
        if history == "process-known":
            raw = GPUProcessSnapshot(
                h.native.target.sha256,
                h.native.custody_sha256,
                NativeProcessIdentity(
                    200,
                    321,
                    h.native.target.scope.boot_id,
                    h.native.target.binding.run_as_user,
                    h.native.target.binding.run_as_group,
                    h.native.oci_deadline.group,
                    ((1, 2),) * 7,
                ),
                CgroupIdentity(21, 23, 0, 0, 0o40755),
            ).record()
            journal.append("GPUProcess", dispatch.process_record_id(journal.binding, raw), raw)
            journal.append("Receipt", op_id, dict(operation="create", exit_code=0))
    before = journal.bundle()
    directory = str(journal.directory)
    h.authority.close()
    s["reader"].close()
    # Deliberate same numeric PID, different birth/cgroup: no old owner adoption.
    actor = replace(
        s["installation"].controller,
        start_ticks=s["installation"].controller.start_ticks + 1,
        cgroup="/system.slice/TEST-cleanup.scope",
    )
    flags["controller"], flags["view"], flags["live"] = actor, actor.namespaces, False
    flags["shim"] = replace(flags["shim"], start_ticks=flags["shim"].start_ticks + 1)

    class Held:
        def __init__(self, original):
            assert original in {actor, s["installation"].manager.original}
            self.original, self.closed = original, False
            flags["handles"].append(self)

        def inspect(self):
            assert not self.closed
            return flags["controller"] if self.original == actor else flags["init"]

        def close(self):
            self.closed = True

    class Group:
        def __init__(self, name, original):
            assert name in {"/", attempt["parent_group"]}
            self.group, self.original = name, original
            self.fd = os.open(app_group, os.O_RDONLY | os.O_DIRECTORY)
            flags["groups"].append(self)

        def inspect(self):
            assert self.fd is not None and flags["root_live"]
            return self.original

        def close(self):
            if self.fd is not None:
                os.close(self.fd)
                self.fd = None

    def manager_init(self, plan, policy, *, controller, worker):
        assert policy == s["installation"].manager and controller == actor and worker is None
        self.plan, self.policy, self.controller, self.worker = plan, policy, controller, worker
        self.owner_pid, self.lock, self.host, self.closed = os.getpid(), RLock(), False, False
        configure_private(s["deadline"], self, monkeypatch)
        flags["managers"].append(self)

    def kernel_current(self, fd, program):
        assert flags["programs"].get(program.program_id) == program
        flags["root_hook"]()
        return program

    @contextmanager
    def loaded(self, rule):
        flags["bpf_effects"].append("load")
        p = ProgramPin(800 + len(flags["bpf_effects"]), "a" * 16, 100, 0, len(rule.instructions))
        flags["programs"][p.program_id] = p
        yield p.program_id, p

    def attach(self, fd, program_fd, *, before_effect):
        before_effect()
        flags["bpf_effects"].append("attach")
        return flags["programs"][program_fd]

    def group_read(self, fd):
        st = os.fstat(fd)
        return st.st_dev, st.st_ino, 0, st.st_mode

    monkeypatch.setattr(owned, "KernelProcessHandle", Held)
    monkeypatch.setattr(owned, "CgroupHandle", Group)
    monkeypatch.setattr(owned, "thread_namespaces", lambda: flags["view"])
    monkeypatch.setattr(owned, "capabilities", lambda: (flags["caps"],) * 3)
    monkeypatch.setattr(owned.PrivateSystemdManager, "__init__", manager_init)
    monkeypatch.setattr(BpfDeviceKernel, "current", kernel_current)
    monkeypatch.setattr(BpfDeviceKernel, "loaded", loaded)
    monkeypatch.setattr(BpfDeviceKernel, "attach", attach)
    monkeypatch.setattr(BpfDeviceKernel, "group", group_read)
    yield dict(
        s=s,
        actor=actor,
        directory=directory,
        receipt=receipt,
        before=before,
        flags=flags,
        pin=pin,
        remote=s["factory"]["permission_remote"],
        pin_fixture=pin_fixture,
    )
    assert all(g.fd is None for g in flags["groups"])


def restore(s, **changes):
    return node_mod.restore_owned(
        s["directory"],
        s["receipt"],
        actor=s["actor"],
        permission_remote=s["remote"],
        clock=s["s"]["factory"]["clock"],
        **changes,
    )


def request(node, op):
    return dict(operation=op, target_sha256=node.target_sha256, custody_sha256=node.custody_sha256)


@pytest.mark.parametrize("retained", ["process-known", "process-unknown"], indirect=True)
def test_original_gpu_process_marker_does_not_require_dead_user_or_new_source_for_owned_cleanup(
    retained,
):
    s = retained
    with restore(s) as node:
        h = node.handler
        assert h.authority.gpu_native_reader is None
        assert h.authority.journal.bundle() == s["before"]
        assert node.dispatch(request(node, "kill"))["native_invoked"]
        with pytest.raises(node_mod.GPUNodeError):
            node.dispatch(request(node, "start"))
        assert h.authority.journal.state()["operations"]["create"]["process_identity_required"]
        assert not h.authority.journal.state()["release_verified"]


@pytest.mark.parametrize("retained", ["link-ready"], indirect=True)
def test_link_created_root_not_downgraded_to_legacy_program_only_restore(retained):
    s = retained
    with pytest.raises(node_mod.GPUNodeError):
        with restore(s):
            pytest.fail("Original link FD is not available to this restore API")
    assert s["flags"]["bpf_effects"] == []


@pytest.mark.parametrize("retained", ["ready", "sha256-ready"], indirect=True)
def test_dead_original_owner_executes_existing_owned_native_and_deny_not_new_creator(retained):
    s = retained
    with restore(s) as node:
        h = node.handler
        assert h.authority.gpu_recovery_only and h.original_shim == s["s"]["deadline"]["shim"]
        assert h.authority.journal.bundle() == s["before"]
        reader = h.authority.current_reader
        assert digest(reader.gpu_binding) == reader.gpu_binding_pin
        assert reader.peer_sha256 == h.original_shim.sha256 != s["actor"].sha256
        current = reader(h.native.target, "kill")
        assert current.permission_current and current.ownership_current and current.launch_fenced
        assert not current.allocation_current and not current.source_current
        assert not current.independent_deadline_current
        assert node.dispatch(request(node, "device-deny"))["native_invoked"]
        for op in ("terminate", "kill", "delete"):
            result = node.dispatch(request(node, op))
            assert result["native_invoked"] and result["native_exit_code"] == 0
            assert not result["physical_release_verified"] and not result["settlement_authorized"]
        assert s["flags"]["bpf_effects"] == ["load", "attach"]
        assert Path(h.native.root, "calls").read_text().splitlines() == ["kill", "kill", "delete"]
        assert (
            h.authority.journal.bundle()["records"][: len(s["before"]["records"])]
            == s["before"]["records"]
        )
        assert h.authority.gpu_allocation_issuer is h.authority.gpu_host_admission is None
        # Central wire requests are all Owned; actor never replaces signed peer.
        calls = s["remote"].transport.http.calls
        assert calls[-1]["phase"] == "Owned"


@pytest.mark.parametrize(
    "op",
    [
        "create",
        "start",
        "deadline-anchor",
        "deadline-timer",
        "device-allow",
        "deadline-helper",
    ],
)
def test_owned_mode_hard_rejects_outside_closed_operations_with_positive_central_snapshot(
    retained, op
):
    with restore(retained) as node:
        before = node.handler.authority.journal.bundle()
        with pytest.raises(node_mod.GPUNodeError):
            node.dispatch(request(node, op))
        assert node.handler.authority.journal.bundle() == before
        assert not retained["flags"]["bpf_effects"]
        assert not Path(node.handler.native.root, "calls").exists()


@pytest.mark.parametrize("retained", ["ready", "sha256-ready"], indirect=True)
def test_multiple_cleanup_contenders_and_restart_keep_same_native_outcome(retained):
    s = retained
    with restore(s) as node:
        with ThreadPoolExecutor(max_workers=8) as pool:
            results = list(pool.map(lambda _: node.dispatch(request(node, "kill")), range(16)))
        assert sum(r["native_invoked"] for r in results) == 1
        original = node.handler.authority.journal.bundle()
        root = node.handler.native.root
    with restore(s) as node:
        assert not node.dispatch(request(node, "kill"))["native_invoked"]
        assert node.handler.authority.journal.bundle() == original
    assert Path(root, "calls").read_text().splitlines() == ["kill"]
    assert not s["flags"]["bpf_effects"]


def test_dead_creator_owned_actor_stops_original_timer_anchor_not_parent_root(retained):
    s = retained
    with restore(s) as node:
        assert node.dispatch(request(node, "device-deny"))["native_invoked"]
        assert node.dispatch(request(node, "kill"))["native_invoked"]
        manager = node.handler.installer.reader.run
        for role in ("timer", "anchor"):
            result = node.dispatch(request(node, "deadline-stop-" + role))
            assert result["native_invoked"] and not result["release_verified"]
            assert not result["accounting_eligible"]
        stops = [args for method, args in manager.bus.calls if method == "StopUnit"]
        assert stops == [
            [node.handler.installer.plan.timer, "fail"],
            [node.handler.installer.plan.service, "fail"],
        ]
        assert s["pin"].program_id in s["flags"]["programs"]
        history = node.handler.authority.journal.bundle()
    with restore(s) as node:
        for role in ("timer", "anchor"):
            assert not node.dispatch(request(node, "deadline-stop-" + role))["native_invoked"]
        assert node.handler.authority.journal.bundle() == history
        assert node.handler.installer.reader.run.bus.calls == []


def test_owned_unit_stop_without_original_helper_invocation_does_not_dispatch(retained):
    with restore(retained) as node:
        history = node.handler.authority.journal.bundle()
        with pytest.raises(node_mod.GPUNodeError):
            node.dispatch(request(node, "deadline-stop-helper"))
        assert node.handler.authority.journal.bundle() == history
        assert node.handler.installer.reader.run.bus.calls == []


def test_owned_stop_reply_loss_survives_original_actor_restart_without_retry(retained):
    s = retained
    with restore(s) as node:
        node.handler.installer.reader.run.bus.loss = True
        with pytest.raises(node_mod.GPUNodeError):
            node.dispatch(request(node, "deadline-stop-timer"))
        assert (
            node.handler.authority.journal.state()["operations"]["deadline-stop-timer"]["exit_code"]
            is None
        )
        history = node.handler.authority.journal.bundle()
    with restore(s) as node:
        with pytest.raises(node_mod.GPUNodeError):
            node.dispatch(request(node, "deadline-stop-timer"))
        assert node.handler.authority.journal.bundle() == history
        assert node.handler.installer.reader.run.bus.calls == []


def test_native_receipt_loss_survives_whole_cleanup_actor_restart_without_retry(retained):
    s = retained
    with restore(s) as node:
        h = node.handler
        append = h.authority.journal.append

        def loss(kind, *args):
            if kind == "Receipt":
                raise OSError("TEST receipt publication lost")
            return append(kind, *args)

        h.authority.journal.append = loss
        with pytest.raises(node_mod.GPUNodeError):
            node.dispatch(request(node, "kill"))
        h.authority.journal.append = append
        assert h.authority.journal.state()["operations"]["kill"]["exit_code"] is None
        before, root = h.authority.journal.bundle(), h.native.root
    with restore(s) as node:
        with pytest.raises(node_mod.GPUNodeError):
            node.dispatch(request(node, "kill"))
        assert node.handler.authority.journal.bundle() == before
    assert Path(root, "calls").read_text().splitlines() == ["kill"]


@pytest.mark.parametrize("retained", ["missing", "attempt"], indirect=True)
def test_missing_original_program_never_discovers_or_adopts_root(retained):
    with pytest.raises(node_mod.GPUNodeError):
        with restore(retained):
            pytest.fail("TEST root custody missing")
    assert not retained["flags"]["bpf_effects"]


@pytest.mark.parametrize("retained", ["program"], indirect=True)
def test_owned_readback_does_not_complete_unknown_root_ready(retained):
    with restore(retained) as node:
        assert not node.handler.authority.journal.state()["gpu_kernel_boundary"]["ready"]
        assert node.handler.authority.journal.bundle() == retained["before"]
        assert node.dispatch(request(node, "kill"))["native_invoked"]
        assert not node.handler.authority.journal.state()["gpu_kernel_boundary"]["ready"]


@pytest.mark.parametrize(
    "loss",
    [
        "actor-birth",
        "PID1-birth",
        "namespace",
        "root-path",
        "program",
        "policy",
        "mode",
        "central-reader",
    ],
)
def test_slow_kernel_readback_loss_does_not_dispatch_or_rebase(retained, loss):
    s = retained
    with restore(s) as node:
        h, flags = node.handler, s["flags"]
        r = h.authority.gpu_installation_reader
        before = h.authority.journal.bundle()

        def mutate():
            flags["root_hook"] = lambda: None
            if loss == "actor-birth":
                flags["controller"] = replace(
                    flags["controller"], start_ticks=flags["controller"].start_ticks + 1
                )
            elif loss == "PID1-birth":
                flags["init"] = replace(flags["init"], start_ticks=flags["init"].start_ticks + 1)
            elif loss == "namespace":
                r.namespace += 1
            elif loss == "root-path":
                flags["root_live"] = False
            elif loss == "program":
                r.program = replace(r.program, load_time_ns=r.program.load_time_ns + 1)
            elif loss == "policy":
                r.policy = DeviceBoundaryPolicy((196,), 2, 222)
            elif loss == "mode":
                h.authority.gpu_recovery_only = False
            else:
                h.authority.current_reader = lambda *_: None

        flags["root_hook"] = mutate
        with pytest.raises(node_mod.GPUNodeError):
            node.dispatch(request(node, "kill"))
        assert h.authority.journal.bundle() == before
        assert not Path(h.native.root, "calls").exists()
        assert not flags["bpf_effects"]


def test_revocation_during_device_load_preserves_unknown_no_attach_or_retry(retained):
    s = retained
    with restore(s) as node:
        h = node.handler
        kernel = node.device.kernel
        original = kernel.loaded
        permission = s["remote"].inspect

        @contextmanager
        def revoke(policy):
            with original(policy) as result:
                s["remote"].inspect = lambda *_: (_ for _ in ()).throw(ValueError("TEST revoked"))
                yield result

        kernel.loaded = revoke
        with pytest.raises(node_mod.GPUNodeError):
            node.dispatch(request(node, "device-deny"))
        s["remote"].inspect = permission
        before = h.authority.journal.bundle()
        assert h.authority.journal.state()["operations"]["device-deny"]["exit_code"] is None
        assert s["flags"]["bpf_effects"] == ["load"]
    with restore(s) as node:
        with pytest.raises(node_mod.GPUNodeError):
            node.dispatch(request(node, "device-deny"))
        assert node.handler.authority.journal.bundle() == before
    assert s["flags"]["bpf_effects"] == ["load"]


def test_current_central_denial_precedes_native_intent(retained):
    s = retained
    with restore(s) as node:
        inspect = s["remote"].inspect
        s["remote"].inspect = lambda *args: inspect(*args) | {"permission_current": False}
        before = node.handler.authority.journal.bundle()
        with pytest.raises(node_mod.GPUNodeError):
            node.dispatch(request(node, "kill"))
        assert node.handler.authority.journal.bundle() == before
        assert not Path(node.handler.native.root, "calls").exists()


def test_missing_program_and_reused_program_id_cannot_initialize_new_root_pin(retained):
    s = retained
    s["flags"]["programs"][s["pin"].program_id] = replace(s["pin"], load_time_ns=999)
    with pytest.raises(node_mod.GPUNodeError):
        with restore(s):
            pytest.fail("TEST same program ID is not same original kernel program")
    assert not s["flags"]["bpf_effects"]


def test_origin_change_during_restore_not_pinned_as_new_normal(retained):
    s = retained

    def changed():
        s["flags"]["root_hook"] = lambda: None
        s["remote"].transport.server = "http://127.0.0.2"

    s["flags"]["root_hook"] = changed
    with pytest.raises(node_mod.GPUNodeError):
        with restore(s):
            pytest.fail("TEST signed original origin must remain exact")
    assert not s["flags"]["bpf_effects"]


def test_same_origin_credential_rotation_preserves_owned_reference_not_allocation(retained):
    s = retained
    with restore(s) as node:
        binding = node.handler.authority.current_reader.gpu_binding
        s["remote"].transport.token = "TEST-rotated-not-a-real-credential"
        assert node.dispatch(request(node, "kill"))["native_invoked"]
        assert node.handler.authority.current_reader.gpu_binding == binding
        assert not node.handler.authority.journal.state().get("gpu_allocation_open")
        assert not s["flags"]["bpf_effects"]
