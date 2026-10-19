"""Real original OCI/ELF/journal/head/permission wire; host/kernel are TEST ports.

No actual rootful CRI, OS/BPF/GPU, physical return, settlement or whole owner recovery.
"""

import hashlib
import json
import os
from concurrent.futures import ThreadPoolExecutor
from copy import copy
from dataclasses import replace
from pathlib import Path
from threading import RLock

import pytest
import test_runtime_cri as cri
import test_runtime_gpu_deadline_kernel as dk
import test_runtime_gpu_slice as f
from gpu_platform_agent import runtime_bootstrap as bootstrap
from gpu_platform_agent import runtime_gpu_current as current
from gpu_platform_agent import runtime_provision as provision
from gpu_platform_agent.runtime_creator_lease import OriginalGPUCreationLease
from gpu_platform_agent.runtime_cri import CRIInvocation, CRINativeOptions
from gpu_platform_agent.runtime_cri_peer import _CALLER_TOKEN, CRICallerScope
from gpu_platform_agent.runtime_gpu_allocation import OriginalGPUAllocationIssuer
from gpu_platform_agent.runtime_permission_reader import CentralRuntimePermissions
from gpu_platform_agent.runtime_program import ServingProgram
from gpu_platform_evidence import canonical, digest
from gpu_platform_evidence import runtime_dispatch as dispatch
from runtime_private_deadline_fixture import configure as configure_private
from test_runtime_allocation_intent import opened

target = f.target
elf = f.elf
native_setup = f.native_setup
native_os = f.native_os
head = f.head
handler_setup = f.handler_setup
gpu_setup = f.gpu_setup
image_native = f.image_native
prepared = f.prepared


@pytest.fixture
def inputs(image_native, tmp_path, monkeypatch):
    original = f.inputs.__wrapped__(image_native, tmp_path, monkeypatch)
    app = cri.class_target(original[0])
    kwargs = original[1]
    program = kwargs["program"]
    kwargs["program"] = ServingProgram.prepare(
        app,
        program.draft,
        options_sha256=program.options_sha256,
        runtime_environment=json.loads(program.runtime_environment_json),
    )
    with open("/usr/bin/sleep", "rb") as stream:
        kwargs["anchor_sha256"] = hashlib.sha256(stream.read()).hexdigest()
    return app, *original[1:]


@pytest.fixture
def setup(prepared, tmp_path, monkeypatch):
    bundle, factory, *_ = prepared
    (tmp_path / "deadline-TEST").mkdir(mode=0o700)
    gd = dk.setup.__wrapped__(bundle.target, tmp_path / "deadline-TEST", monkeypatch)
    d = next(gd)
    d["authority"].close()  # Empty independent TEST kernel-port fixture only.
    runtime, owner, controller = d["runtime"], d["runtime"].owner, d["manager"].controller
    runtime.pid, owner.pid = os.getpid(), os.getpid()
    owner.gpu_host_admission = owner.gpu_host_admission_pin = runtime.admission
    flags = dict(
        live=True,
        caps=current.GPU_ADMISSION_CAPS,
        controller=controller,
        shim=d["shim"],
        view=controller.namespaces,
        managers=[],
        handles=[],
        hook=lambda: None,
    )
    kernel_inspect = current.ShimIdentity.inspect_kernel

    def inspect(pid):
        if pid == os.getpid():
            return flags["controller"]
        if pid == d["shim"].pid:
            return flags["shim"]
        return kernel_inspect(pid)

    class Held:
        def __init__(self, original):
            assert original == controller
            self.closed = False
            flags["handles"].append(self)

        def inspect(self):
            assert not self.closed
            return flags["controller"]

        def close(self):
            self.closed = True

    def live():
        if not flags["live"]:
            raise ValueError("TEST original host admission lost")

    lease = object.__new__(OriginalGPUCreationLease)
    lease.owner, lease.target, lease.sha256 = owner, bundle.target, bundle.target.sha256
    lease._lost = False
    lease._current = lease.current = live  # Explicit TEST original S1/creator/lease.
    lease._target = lambda t: installation.target_matches(t, metadata=True)
    runtime.current = live
    port = current.PrivateSystemdManager.__call__

    def manager_init(self, plan, policy, *, controller, worker):
        assert policy == runtime.host.manager.policy and plan.sha256 == bundle.plan.sha256
        assert controller == flags["controller"] and worker == d["shim"]
        self.plan, self.policy, self.controller, self.worker = plan, policy, controller, worker
        self.owner_pid, self.lock, self.host, self.closed = os.getpid(), RLock(), False, False
        configure_private(d, self, monkeypatch)
        flags["managers"].append(self)

    def manager_current(self):
        assert not self.closed and self.policy == runtime.host.manager.policy

    def command(self, args):
        manager_current(self)
        flags["hook"]()
        return port(d["manager"], args)  # Same explicit TEST OS read/write port.

    monkeypatch.setattr(current, "KernelProcessHandle", Held)
    monkeypatch.setattr(current.ShimIdentity, "inspect_kernel", inspect)
    monkeypatch.setattr(current, "thread_namespaces", lambda: flags["view"])
    monkeypatch.setattr(current, "capabilities", lambda: (flags["caps"],) * 3)
    monkeypatch.setattr(current, "root_directory", lambda _fd: None)  # TEST root projection.
    monkeypatch.setattr(current.PrivateSystemdManager, "__init__", manager_init)
    monkeypatch.setattr(current.PrivateSystemdManager, "_current", manager_current)
    monkeypatch.setattr(current.PrivateSystemdManager, "__call__", command)
    monkeypatch.setattr(
        current.PrivateSystemdManager, "close", lambda self: setattr(self, "closed", True)
    )
    installation = current.GPUNativeInstallation(
        controller,
        runtime.host.manager.policy,
        bundle.target,
        factory["binary"],
        factory["binary_sha256"],
        factory["runtime_root"],
        factory["root_pin"],
        bundle.directory,
        bundle.directory_pin,
    )
    reader = current.InstalledGPUCurrent(installation, runtime, lease, original_shim=d["shim"])
    factory = dict(factory)
    factory.update(
        creation_lease=lease,
        current_reader=reader,
        original_shim=d["shim"],
        peer_sha256=d["shim"].sha256,
        cri=CRINativeOptions("/run/containerd/runc/k8s.io"),
    )
    factory.pop("os_reader")
    scope = CRICallerScope(
        d["shim"],
        CRIInvocation("create", bundle.target.container_id, (), ()),
        live,
        _seal=_CALLER_TOKEN,
    )
    factory["caller_scope"] = scope
    value = dict(
        prepared=prepared,
        bundle=bundle,
        factory=factory,
        reader=reader,
        runtime=runtime,
        lease=lease,
        installation=installation,
        flags=flags,
        deadline=d,
        scope=scope,
        nodes=[],
    )
    try:
        yield value
    finally:
        scope.close()
        for node in value["nodes"]:
            node.handler.authority.close()
        reader.close()
        with pytest.raises(StopIteration):
            next(gd)


def create(s, **changes):
    result = provision.create_node(s["bundle"], **(s["factory"] | changes))
    s["nodes"].append(result[0])
    return result


def install(s, node):
    h = node.handler
    h.installer.require_gpu_kernel(s["runtime"], s["deadline"]["shim"])
    h.install_deadline("anchor")
    h.install_deadline("timer")
    h.authority.native_deadline_gate = h.installer.launch_gate()


def test_first_GPU_reader_before_node_signed_origin_and_original_deadline_without_allocation(setup):
    s = setup
    before = s["reader"](replace(s["bundle"].target, spec_sha256="0" * 64), "create")
    assert before.ownership_current and before.permission_current
    assert not before.allocation_current and not before.independent_deadline_current
    node, receipt = create(s)
    h = node.handler
    assert type(h.authority.current_reader) is CentralRuntimePermissions
    assert h.authority.current_reader.original_reader is h.authority.gpu_native_reader
    assert h.authority.gpu_native_reader.original_reader is s["reader"]
    body, _, _, _ = bootstrap.load(str(h.authority.journal.directory), receipt)
    assert body["gpu_native_installation"] == s["reader"].descriptor(h.native, h.installer.plan)
    assert body["gpu_permissions"] == h.authority.current_reader.gpu_binding
    assert s["factory"]["permission_remote"].transport.token.encode() not in canonical(body)
    install(s, node)
    fact = h.authority.current_reader(h.native.target, "create")
    assert fact.independent_deadline_current and fact.ownership_current
    assert not fact.allocation_current and not fact.source_current
    assert not h.authority.journal.state().get("gpu_allocation_open")
    assert not h.authority.journal.state().get("release_verified")


@pytest.mark.parametrize(
    "change",
    [
        "reader",
        "origin",
        "kind",
        "worker",
        "controller",
        "caps",
        "view",
        "head",
        "binding-clear",
        "binding-edit",
        "owner",
    ],
)
def test_same_original_current_after_IO_loss_never_supplies_new_authority(setup, change):
    s = setup
    node, _ = create(s)
    install(s, node)
    h = node.handler
    history = h.authority.journal.bundle()
    if change == "reader":
        h.authority.current_reader = lambda *_: None
    elif change in {"origin", "kind"}:
        setattr(
            s["factory"]["permission_remote"].transport,
            "server" if change == "origin" else "kind",
            "http://localhost" if change == "origin" else "release",
        )
    elif change == "worker":
        s["flags"]["shim"] = replace(s["flags"]["shim"], start_ticks=777)
    elif change == "controller":
        s["flags"]["controller"] = replace(s["flags"]["controller"], start_ticks=777)
    elif change == "caps":
        s["flags"]["caps"] = current.OWNED_CAPS
    elif change == "view":
        s["flags"]["view"] = ((1, 99), (3, 4), (5, 6))
    elif change == "binding-clear":
        h.authority.current_reader.gpu_binding = None
    elif change == "binding-edit":
        h.authority.current_reader.gpu_binding["origin"] = "http://localhost"
    elif change == "owner":
        s["runtime"].owner = s["lease"].owner = copy(s["runtime"].owner)
    else:
        h.authority.allocation_head_reader = None
    with pytest.raises(ValueError):
        s["reader"](h.native.target, "create")
    assert h.authority.journal.bundle() == history


@pytest.mark.parametrize("change", ["caps", "host", "worker", "origin"])
def test_original_IO_end_rechecks_access_and_remote_binding(setup, change):
    s = setup
    node, _ = create(s)
    install(s, node)
    h = node.handler
    history = h.authority.journal.bundle()

    def revoke():
        s["flags"]["hook"] = lambda: None
        if change == "caps":
            s["flags"]["caps"] = current.OWNED_CAPS
        elif change == "host":
            s["flags"]["live"] = False
        elif change == "worker":
            s["flags"]["shim"] = replace(s["flags"]["shim"], start_ticks=777)
        else:
            s["factory"]["permission_remote"].transport.server = "http://localhost"

    s["flags"]["hook"] = revoke
    with pytest.raises(ValueError):
        h.authority.current_reader(h.native.target, "create")
    assert h.authority.journal.bundle() == history


def test_same_GPU_metadata_restore_pins_bootstrap_and_original_handles_no_recapture(
    setup, monkeypatch
):
    s = setup
    node, receipt = create(s)
    install(s, node)
    h = node.handler
    history = h.authority.journal.bundle()
    directory = str(h.authority.journal.directory)
    h.authority.close()
    assert s["flags"]["handles"][0].closed
    reader = current.InstalledGPUCurrent(
        s["installation"], s["runtime"], s["lease"], original_shim=s["deadline"]["shim"]
    )
    try:
        with bootstrap.restore(
            directory,
            receipt,
            current_reader=reader,
            head_reader=s["factory"]["head_reader"],
            permission_remote=s["factory"]["permission_remote"],
            clock=s["factory"]["clock"],
        ) as restored:
            gate = restored.installer.launch_gate()
            restored.authority.native_deadline_gate = gate
            fact = restored.authority.current_reader(restored.native.target, "create")
            assert fact.independent_deadline_current and not fact.allocation_current
            assert restored.authority.journal.bundle() == history
            assert s["deadline"]["state"]["captures"] == 1
    finally:
        reader.close()


@pytest.mark.parametrize(
    "change", ["callback", "descriptor", "origin", "kind", "worker", "recovery-only"]
)
def test_signed_GPU_restore_cannot_omit_replace_or_upgrade_current(setup, change):
    s = setup
    node, receipt = create(s)
    directory = str(node.handler.authority.journal.directory)
    node.handler.authority.close()
    installation = s["installation"]
    worker = s["deadline"]["shim"]
    if change == "descriptor":
        installation = replace(
            installation, target=replace(installation.target, spec_sha256="f" * 64)
        )
    if change == "worker":
        worker = replace(worker, pid=102)
    if change in {"origin", "kind"}:
        setattr(
            s["factory"]["permission_remote"].transport,
            "server" if change == "origin" else "kind",
            "http://localhost" if change == "origin" else "release",
        )
    reader = (
        (lambda *_: None)
        if change == "callback"
        else current.InstalledGPUCurrent(
            installation, s["runtime"], s["lease"], original_shim=worker
        )
    )
    try:
        with pytest.raises(ValueError):
            bootstrap.restore(
                directory,
                receipt,
                current_reader=reader,
                head_reader=s["factory"]["head_reader"],
                permission_remote=s["factory"]["permission_remote"],
                recovery_only=change == "recovery-only",
                clock=s["factory"]["clock"],
            )
    finally:
        if type(reader) is current.InstalledGPUCurrent:
            reader.close()


def test_owned_GPU_reader_not_fresh_source_host_or_deadline_admission(setup):
    s = setup
    node, _ = create(s)
    s["flags"]["live"] = False
    s["flags"]["caps"] = current.OWNED_CAPS
    s["flags"]["shim"] = replace(s["flags"]["shim"], start_ticks=777)
    bundle = Path(s["installation"].bundle)
    bundle.rename(bundle.with_name(bundle.name + "-retained-TEST"))
    for op in ("state", "kill", "delete", "device-deny", "deadline-stop-anchor"):
        fact = node.handler.authority.current_reader(node.handler.native.target, op)
        assert fact.ownership_current and not fact.allocation_current
        assert not fact.source_current and not fact.independent_deadline_current


@pytest.mark.parametrize("loss", ["none", "unacked", "head", "permission-IO", "source-IO"])
def test_original_signed_head_ACK_current_without_allocation_or_release(setup, loss):
    s = setup
    node, _ = create(s)
    install(s, node)
    h = node.handler
    raw = opened(s["prepared"])
    journal = h.authority.journal
    # Explicit TEST issuer raw in the SAME signed journal/outbox. This fixture
    # is not an allocator grant/Open and never becomes allocation authority.
    journal.append(
        "AllocationSnapshot",
        dispatch.allocation_record_id(journal.binding, raw),
        {
            "target_sha256": h.native.target.sha256,
            "registered": s["prepared"][2].registered,
            "snapshot": raw,
        },
    )
    history = journal.bundle()
    box, remote = s["prepared"][2:4]
    if loss == "unacked":
        raw2 = raw | {"sequence": 2, "previous_hash": digest(raw)}
        box.append(raw2)  # No flush/ACK: latest raw is not the signed prefix.
        assert box.status()["retained"] == 2 and box.status()["acknowledged"] == 1
    elif loss == "head":
        h.authority.allocation_head_reader.session_id = "00000000-0000-0000-0000-000000000001"
    elif loss == "permission-IO":

        def revoke(_query):
            s["factory"]["permission_remote"].transport.server = "http://localhost"

        s["factory"]["permission_remote"].transport.http.hook = revoke
    elif loss == "source-IO":

        def revoke(_op, _count):
            s["flags"]["live"] = False

        remote.hook = revoke
    if loss == "none":
        fact = h.authority.current_reader(h.native.target, "create")
        assert fact.source_current and fact.independent_deadline_current
        assert not fact.allocation_current and not journal.state().get("release_verified")
    else:
        with pytest.raises(ValueError):
            h.authority.current_reader(h.native.target, "create")
    assert journal.bundle() == history and not journal.state().get("gpu_allocation_open")


def test_existing_issuer_only_allocation_and_post_driver_refresh_not_GPU_reader(setup):
    s = setup
    node, _ = create(s)
    h = node.handler
    calls = []
    issuer = object.__new__(OriginalGPUAllocationIssuer)
    issuer.authority, issuer.target, issuer.creation_lease = (
        h.authority,
        h.native.target,
        s["lease"],
    )

    # TEST slow driver port, not a synthetic allocation Open or physical proof.
    def driver():
        calls.append("driver")
        s["flags"]["caps"] = current.OWNED_CAPS
        return True

    issuer.current = driver
    h.authority.gpu_allocation_issuer = issuer
    with pytest.raises(ValueError):
        with h.authority.lease(h.native.target, "create") as lease:
            lease.current()
    assert calls == ["driver"]
    assert not h.authority.journal.state().get("gpu_allocation_open")


def test_competing_GPU_control_readers_same_original_owner_and_frames(setup):
    s = setup
    node, _ = create(s)
    install(s, node)
    h = node.handler
    history = h.authority.journal.bundle()
    with ThreadPoolExecutor(8) as pool:
        facts = list(
            pool.map(lambda _: h.authority.current_reader(h.native.target, "create"), range(32))
        )
    assert all(f.independent_deadline_current and not f.allocation_current for f in facts)
    assert h.authority.journal.bundle() == history and s["deadline"]["state"]["captures"] == 1


@pytest.mark.parametrize("field", ["profile", "extra", "target", "CPU"])
def test_closed_GPU_installation_record_and_no_CPU_fallback(setup, field):
    value = setup["installation"].record()
    if field == "profile":
        value["profile"] = "other"
    elif field == "extra":
        value["allocation_current"] = True
    elif field == "target":
        value["target"]["spec_sha256"] = "0" * 64
    else:
        value["profile"] = "gpu-platform-sandbox-native-installation/v1"
    with pytest.raises(ValueError):
        current.GPUNativeInstallation.from_record(value)
