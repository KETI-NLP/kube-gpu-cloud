"""Real original OCI/ELF/journal/central wire, explicit TEST host/kernel ports.

No actual rootful CRI, PID1/BPF/GPU effect, physical return or settlement.
"""

from concurrent.futures import ThreadPoolExecutor
from dataclasses import replace
from pathlib import Path

import pytest
import test_runtime_gpu_current as f
from gpu_platform_agent import runtime_bootstrap as bootstrap
from gpu_platform_agent import runtime_cri_bundle as handoff
from gpu_platform_agent import runtime_provision as provision
from gpu_platform_agent.cgroup_device_boundary import DeviceBoundaryPolicy
from gpu_platform_agent.runtime_cri_origin import _ORIGIN_TOKEN, ManagedShimEndpoint, ShimOrigin
from gpu_platform_agent.runtime_gpu_current import InstalledGPUCurrent
from gpu_platform_agent.runtime_gpu_host_inputs import (
    GPUHostInputsError,
    OriginalGPUHostNativeInputs,
)
from gpu_platform_agent.runtime_permission_reader import CentralRuntimePermissions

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
def ready(setup, monkeypatch):
    s = setup
    s["reader"].close()  # Fixture's independent unused reader, not a native actor.
    bundle, factory = s["bundle"], dict(s["factory"])
    for key in ("original_shim", "peer_sha256", "caller_scope"):
        factory.pop(key)
    installation = s["installation"]
    config = OriginalGPUHostNativeInputs(
        s["runtime"],
        s["lease"],
        binary=installation.binary,
        binary_sha256=installation.binary_sha256,
        root=installation.root,
        root_pin=installation.root_pin,
        manager=installation.manager,
    )
    factory.update(
        gpu_host_runtime=s["runtime"],
        gpu_kernel_policy=DeviceBoundaryPolicy((195,), 2, 123),
        gpu_native_inputs=config,
    )
    meta = replace(bundle.target, spec_sha256="0" * 64)
    # Explicit TEST endpoint projection only. Original product handoff still
    # validates the same pinned raw OCI/rootfs and full central wire.
    endpoint = object.__new__(ManagedShimEndpoint)
    for name, value in dict(
        container_id=meta.container_id,
        boot_id=meta.boot_id,
        bundle=bundle.directory,
        bundle_pin=bundle.directory_pin,
    ).items():
        object.__setattr__(endpoint, name, value)
    shim = s["deadline"]["shim"]
    origin = ShimOrigin(
        endpoint, shim, lambda: shim, kernel_current=lambda: shim, _seal=_ORIGIN_TOKEN
    )
    options = dict(s["prepared"][7][1])
    options.update(
        allocation=s["prepared"][6],
        creation_lease=s["lease"],
        directory_pin=bundle.directory_pin,
        expected_spec_sha256=bundle.target.spec_sha256,
    )
    monkeypatch.setattr(handoff, "network_pin", provision.network_pin)
    value = dict(s=s, config=config, target=meta, factory=factory, options=options, origin=origin)
    try:
        yield value
    finally:
        if config.reader is not None:
            config.reader.close()
        origin.closed = True


def create(r):
    node, receipt, shim = handoff.create_cri_node(
        r["target"],
        origin=r["origin"],
        handoff=r["options"],
        factory=r["factory"],
        caller_scope=r["s"]["scope"],
    )
    r["s"]["nodes"].append(node)
    return node, receipt, shim


def test_final_spec_concrete_reader_before_first_node_preserves_original_member_factory(ready):
    r = ready
    original = dict(r["factory"])
    raw = Path(r["options"]["directory"], "config.json").read_bytes()
    node, receipt, shim = create(r)
    config, h = r["config"], node.handler
    assert type(config.reader) is InstalledGPUCurrent and config.attempted
    assert type(h.authority.current_reader) is CentralRuntimePermissions
    assert h.authority.current_reader.original_reader is h.authority.gpu_native_reader
    assert h.authority.gpu_native_reader.original_reader is config.reader
    assert config.installation.target == r["s"]["bundle"].target
    assert config.reader.original_shim == shim
    body = bootstrap.load(str(h.authority.journal.directory), receipt)[0]
    assert body["gpu_native_installation"] == config.reader.descriptor(h.native, h.installer.plan)
    assert r["factory"] == original and r["factory"]["current_reader"] is r["s"]["reader"]
    assert Path(r["options"]["directory"], "config.json").read_bytes() == raw
    assert h.authority.journal.state()["sequence"] == 0
    assert not h.authority.journal.state().get("release_verified")
    assert not h.authority.journal.state().get("gpu_allocation_open")
    with pytest.raises(provision.ProvisionError):
        create(r)  # No handoff adoption/retry, even after a successful bootstrap.


@pytest.mark.parametrize(
    "field",
    [
        "binary",
        "binary_sha256",
        "runtime_root",
        "root_pin",
        "creation_lease",
        "gpu_native_inputs",
        "gpu_host_runtime",
        "os_reader",
    ],
)
def test_missing_or_replaced_factory_input_rejected_before_materialization(ready, field):
    r = ready
    r["factory"][field] = object()
    with pytest.raises(provision.ProvisionError):
        create(r)
    assert not r["config"].attempted
    assert not Path(r["options"]["directory"], "initial-custody.json").exists()


@pytest.mark.parametrize(
    "field",
    [
        "controller",
        "manager",
        "binary",
        "binary_sha256",
        "root",
        "root_pin",
        "pid",
        "reader",
        "attempted",
    ],
)
def test_declared_original_inputs_replacement_never_becomes_new_pin(ready, field):
    config = ready["config"]
    setattr(config, field, object())
    with pytest.raises(GPUHostInputsError):
        config.current()
    # Restore only TEST-owned values so teardown does not act on a fake reader.
    if field == "reader":
        config.reader = None


def test_same_origin_credential_rotation_allowed_but_origin_replacement_rejected(ready):
    r, config = ready, ready["config"]
    config.check_factory(r["target"], r["factory"])
    remote = r["factory"]["permission_remote"]
    remote.transport.token = "rotated-TEST-only-token"
    config.current()
    remote.transport.server = "http://localhost"
    with pytest.raises(GPUHostInputsError):
        config.current()
    assert not config.attempted


@pytest.mark.parametrize("change", ["caps", "view", "controller", "shim", "binary"])
def test_concrete_first_current_failure_consumes_original_attempt_without_journal(ready, change):
    r, s = ready, ready["s"]
    if change == "caps":
        s["flags"]["caps"] = 0
    elif change == "view":
        s["flags"]["view"] = ((0, 0),) * 3
    elif change in {"controller", "shim"}:
        s["flags"][change] = replace(s["flags"][change], start_ticks=777)
    elif change == "binary":
        Path(r["config"].binary).chmod(0o600)
    with pytest.raises(provision.ProvisionError):
        create(r)
    assert r["config"].attempted
    # Shim birth is read by the first concrete current check after construction;
    # retain that exact reader on failure, never replace it with another actor.
    assert (r["config"].reader is not None) == (change == "shim")
    assert not Path(r["options"]["directory"], "initial-custody.json").exists()
    with pytest.raises(provision.ProvisionError):
        create(r)


def test_replaced_original_native_root_consumes_attempt_before_journal(ready):
    r = ready
    Path(r["config"].root).rename(r["config"].root + "-retained-TEST")
    with pytest.raises(provision.ProvisionError):
        create(r)
    assert r["config"].attempted and r["config"].reader is None
    assert not Path(r["options"]["directory"], "initial-custody.json").exists()


def test_competing_first_factories_produce_one_original_bootstrap(ready):
    r = ready

    def attempt():
        try:
            return create(r)
        except provision.ProvisionError:
            return None

    with ThreadPoolExecutor(max_workers=2) as pool:
        results = list(pool.map(lambda _: attempt(), range(2)))
    assert sum(result is not None for result in results) == 1
    assert r["config"].attempted and len(r["s"]["nodes"]) == 1
    assert r["s"]["nodes"][0].handler.authority.journal.state()["sequence"] == 0


@pytest.mark.parametrize("change", ["origin", "kind", "transport", "clock", "reader"])
def test_constructor_IO_cannot_adopt_changed_original_inputs(ready, monkeypatch, change):
    from gpu_platform_agent import runtime_gpu_current as current

    r, config = ready, ready["config"]
    original = current.root_directory
    calls = []

    def changed(fd):
        original(fd)
        if calls:
            return
        calls.append(True)
        remote = r["factory"]["permission_remote"]
        if change == "origin":
            remote.transport.server = "http://localhost"
        elif change == "kind":
            remote.transport.kind = "release"
        elif change == "transport":
            from copy import copy

            remote.transport = copy(remote.transport)
        elif change == "clock":
            remote.clock = lambda: None
        else:
            config.reader = object()

    monkeypatch.setattr(current, "root_directory", changed)
    with pytest.raises(provision.ProvisionError):
        create(r)
    assert calls and config.attempted and config.reader_pin is None
    assert all(handle.closed for handle in r["s"]["flags"]["handles"])
    assert not Path(r["options"]["directory"], "initial-custody.json").exists()
    if change == "reader":
        config.reader = None  # TEST fake, never close as if it were ours.


def test_lost_claim_publication_retains_original_reader_and_bytes_without_retry(ready, monkeypatch):
    r = ready
    original = provision.claim_custody

    def lost(*args, **kwargs):
        original(*args, **kwargs)
        raise OSError("TEST original claim publication reply lost")

    monkeypatch.setattr(provision, "claim_custody", lost)
    with pytest.raises(provision.ProvisionError):
        create(r)
    config = r["config"]
    claim = Path(r["options"]["directory"], "initial-custody.json")
    raw = claim.read_bytes()
    reader = config.reader
    assert config.attempted and type(reader) is InstalledGPUCurrent
    with pytest.raises(provision.ProvisionError):
        create(r)
    assert claim.read_bytes() == raw and config.reader is reader


def test_bound_reader_is_retained_but_pinned_member_metadata_inputs_remain_unchanged(ready):
    r = ready
    node, _, _ = create(r)
    config = r["config"]
    config.check_factory(r["target"], dict(r["factory"]))
    config.current()
    assert config.reader.authority is node.handler.authority
    # Active metadata service restarts reuse this same original composition;
    # reconstructing a first node is not an allowed recovery operation.
    with pytest.raises(GPUHostInputsError):
        config.materialize(r["s"]["bundle"], r["s"]["deadline"]["shim"], r["factory"])
    assert r["factory"]["current_reader"] is r["s"]["reader"]
