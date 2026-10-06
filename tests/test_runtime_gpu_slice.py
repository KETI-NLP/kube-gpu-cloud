"""Original files/creator/journal; OS/GPU/root/BPF positives are TEST doubles.

No live slice creation, root attachment, physical return or settlement claim.
"""

import hashlib
import json
import os
import threading
from concurrent.futures import ThreadPoolExecutor
from contextlib import contextmanager
from dataclasses import replace
from pathlib import Path

import pytest
import test_runtime_allocation_intent as intent_fixture
import test_runtime_control_transport as control_fixture
import test_runtime_cri as cri_fixture
import test_runtime_gpu_allocation as allocator_fixture
from gpu_platform_agent import runtime_bootstrap as bootstrap
from gpu_platform_agent import runtime_cri_bundle as handoff
from gpu_platform_agent import runtime_device_install as device
from gpu_platform_agent import runtime_gpu_node as gpu_node
from gpu_platform_agent import runtime_provision as provision
from gpu_platform_agent.oci_deadline import OCIDeadline, OCIError
from gpu_platform_agent.runtime_gpu_allocation import OriginalGPUAllocationIssuer
from gpu_platform_agent.runtime_gpu_fd_policy import fd_export_policy
from gpu_platform_agent.runtime_gpu_slice import managed_parent
from gpu_platform_agent.runtime_program import ServingProgram
from gpu_platform_agent.systemd_deadline import DeadlineError
from gpu_platform_evidence import canonical, digest
from gpu_platform_evidence.boundary_events import signed
from gpu_platform_evidence.runtime_allocation import INTENT, intent_sha256, snapshot_intent

target = allocator_fixture.target
elf = allocator_fixture.elf
native_setup = allocator_fixture.native_setup
native_os = allocator_fixture.native_os
head = allocator_fixture.head
handler_setup = allocator_fixture.handler_setup
gpu_setup = allocator_fixture.gpu_setup
image_native = allocator_fixture.image_native
setup = allocator_fixture.setup
certificates = control_fixture.certificates


@pytest.fixture
def inputs(image_native, tmp_path, monkeypatch):
    original = intent_fixture.inputs.__wrapped__(image_native, tmp_path, monkeypatch)
    original[1]["gpu_managed"] = True
    return original


@pytest.fixture
def prepared(inputs, tmp_path, native_os, monkeypatch):
    original = intent_fixture.prepared.__wrapped__(inputs, tmp_path, native_os, monkeypatch)
    value = next(original)
    plan = value[0].plan
    _, reader, values, _, root, *_ = native_os
    values[(root, "Service", "ControlGroup")]["data"] = plan.anchor_group
    values[(root, "Service", "Slice")] = {"type": "s", "data": plan.anchor_group.split("/")[-2]}
    parent_path = "/org/freedesktop/systemd1/unit/GPUparentTEST"
    original_path = reader._path
    reader._path = lambda name: parent_path if name == plan.parent_unit else original_path(name)
    for iface, prop, signature, item in [
        ("Unit", "Id", "s", plan.parent_unit),
        ("Unit", "InvocationID", "ay", [4] * 16),
        ("Unit", "ActiveState", "s", "active"),
        ("Unit", "SubState", "s", "active"),
        ("Slice", "ControlGroup", "s", plan.anchor_group.rsplit("/", 1)[0]),
    ]:
        values[(parent_path, iface, prop)] = {"type": signature, "data": item}
    group = tmp_path / "managed-GPU-cgroup-TEST"
    group.mkdir(mode=0o700)

    @contextmanager
    def opened(path, *, directory):
        assert path == "/sys/fs/cgroup" + plan.anchor_group and directory
        fd = os.open(group, os.O_RDONLY | os.O_DIRECTORY)
        try:
            yield fd
        finally:
            os.close(fd)

    monkeypatch.setattr(device, "opened", opened)
    try:
        yield value
    finally:
        with pytest.raises(StopIteration):
            next(original)


def request(node, operation="device-allow", **extra):
    return {
        "operation": operation,
        "target_sha256": node.target_sha256,
        "custody_sha256": node.custody_sha256,
    } | extra


def test_compile_plan_OCI_native_policy_and_systemd_slice_agree(prepared):
    bundle = prepared[0]
    plan, target = bundle.plan, bundle.target
    parent = managed_parent(target.scope)
    unit = parent.rsplit("/", 1)[1]
    assert unit.startswith("system-gpugpu") and unit.count("-") == 1
    assert parent == "/system.slice/" + unit
    assert plan.anchor_group == parent + "/" + plan.service
    body = json.loads(Path(bundle.directory, "config.json").read_bytes())
    assert body["linux"]["cgroupsPath"] == plan.anchor_group + "/container-" + target.container_id
    assert body["linux"]["seccomp"] == fd_export_policy(
        target.binding.nodes[target.rank].architecture
    )
    root, timer = plan.commands(prepared[5][0])
    assert root.count("--property=Slice=" + unit) == 1
    assert not any("Slice=" in arg for arg in timer)
    assert "--property=KillMode=control-group" in root
    assert bundle.current() is bundle


def test_legacy_plan_hash_and_name_are_not_silently_upgraded(prepared):
    plan = prepared[0].plan
    legacy = replace(plan, gpu_managed=False)
    assert legacy.sha256 == digest(
        {
            "target": legacy.target.sha256,
            "anchor": legacy.anchor,
            "anchor_sha256": legacy.anchor_sha256,
            "diagnostic": False,
        }
    )
    assert legacy.service != plan.service
    assert legacy.anchor_group == "/system.slice/" + legacy.service
    assert not any("Slice=" in v for v in legacy.commands(prepared[5][0])[0])
    with pytest.raises(OCIError):
        OCIDeadline(plan, legacy.anchor_group)


@pytest.mark.parametrize("flag", [1, 0, None, "true"])
def test_route_flag_is_strict_boolean(prepared, flag):
    with pytest.raises(DeadlineError):
        replace(prepared[0].plan, gpu_managed=flag)


def test_diagnostic_or_snapshot_cannot_claim_managed_gpu_route(prepared):
    plan = prepared[0].plan
    with pytest.raises(DeadlineError):
        replace(plan, diagnostic=True)
    with pytest.raises(DeadlineError):
        replace(plan, target=prepared[7][0])


@pytest.mark.parametrize("foreign", ["/system.slice", "/user.slice", "/system.slice/foreign.slice"])
def test_OCI_rejects_foreign_or_broad_parent(prepared, foreign):
    plan = prepared[0].plan
    with pytest.raises(OCIError):
        OCIDeadline(plan, foreign + "/" + plan.service)


@pytest.mark.parametrize("property", ["ControlGroup", "Slice"])
def test_OS_metadata_rejects_broad_or_changed_slice(prepared, native_os, property):
    plan = prepared[0].plan
    _, reader, values, _, root, *_ = native_os
    assert reader.inspect("01" * 16, "02" * 16, now=prepared[5][0])["native_metadata_matches"]
    values[(root, "Service", property)]["data"] = (
        "/system.slice/" + plan.service if property == "ControlGroup" else "system.slice"
    )
    with pytest.raises(DeadlineError):
        reader.inspect("01" * 16, "02" * 16, now=prepared[5][0])


def test_managed_device_allow_without_original_issuer_has_no_effect(prepared):
    node, _ = provision.create_node(prepared[0], **prepared[1])
    try:
        before = node.handler.authority.journal.bundle()
        assert node.device.path == "/sys/fs/cgroup" + prepared[0].plan.anchor_group
        with pytest.raises(gpu_node.GPUNodeError):
            node.dispatch(request(node))
        assert node.handler.authority.journal.bundle() == before
        assert prepared[2].status()["retained"] == 0
    finally:
        node.handler.authority.close()


def test_controller_allow_routes_original_grant_and_same_Open(setup):
    _, node, issuer, owner, _, calls, *_ = setup
    result = node.dispatch(request(node))
    assert result["retained"] == 1 and len(calls) == 2 and owner.gpu_claims
    state = node.handler.authority.journal.state()
    assert state["gpu_allocation_open"]["snapshot"] == state["allocation_snapshots"][0]["snapshot"]
    before = node.handler.authority.journal.bundle()
    assert node.dispatch(request(node))["retained"] == 1
    assert node.handler.authority.journal.bundle() == before and len(calls) == 2
    assert not result["physical_release_verified"]
    assert issuer.current()


def test_32_controller_competitors_share_original_grant_lock(setup):
    _, node, _, _, _, calls, *_ = setup
    with ThreadPoolExecutor(max_workers=16) as pool:
        results = list(pool.map(lambda _: node.dispatch(request(node)), range(32)))
    assert all(r["retained"] == 1 for r in results) and len(calls) == 2
    kinds = [r["body"]["kind"] for r in node.handler.authority.journal.bundle()["records"]]
    assert kinds.count("GPUAllocationAttempt") == kinds.count("GPUAllocationOpen") == 1


def test_controller_rejects_request_supplied_issuer_or_parent(setup):
    _, node, issuer, _, _, calls, *_ = setup
    for extra in ({"issuer": issuer}, {"gpu_managed": True}, {"parent": "/system.slice"}):
        with pytest.raises(gpu_node.GPUNodeError):
            node.dispatch(request(node, **extra))
    assert not calls and node.handler.authority.journal.state()["sequence"] == 6


def test_controller_owned_deny_preserves_claim_and_Open(setup):
    _, node, _, owner, lease, calls, *_ = setup
    node.dispatch(request(node))
    opened = node.handler.authority.journal.state()["gpu_allocation_open"]
    lease._lost = True
    assert node.dispatch(request(node, "device-deny"))["native_invoked"]
    assert len(calls) == 4 and owner.gpu_claims
    assert node.handler.authority.journal.state()["gpu_allocation_open"] == opened
    assert not opened["snapshot"]["release_verified"]


def test_metadata_restore_keeps_route_and_does_not_regrant(setup):
    prepared, node, issuer, owner, lease, calls, _, _, receipt = setup
    node.dispatch(request(node))
    claims = dict(owner.gpu_claims)
    before = node.handler.authority.journal.bundle()
    node.handler.authority.close()
    factory = prepared[1]
    with gpu_node.restore(
        str(factory["journal_directory"]),
        receipt,
        current_reader=factory["current_reader"],
        head_reader=factory["head_reader"],
        os_reader=factory["os_reader"],
        clock=factory["clock"],
        kernel=node.device.kernel,
    ) as restored:
        assert restored.handler.installer.plan == prepared[0].plan
        assert restored.device.path == node.device.path
        with pytest.raises(gpu_node.GPUNodeError):
            restored.dispatch(request(restored))
        other = OriginalGPUAllocationIssuer(restored, issuer.custody)
        assert other.creation_lease is lease and owner.gpu_claims == claims
        assert restored.dispatch(request(restored))["retained"] == 1
        assert restored.handler.authority.journal.bundle() == before and len(calls) == 2


def test_compiled_managed_raw_is_handed_off_without_rewriting(inputs, monkeypatch):
    original, kwargs, *_ = inputs
    original = cri_fixture.class_target(original)
    program = kwargs["program"]
    kwargs["program"] = ServingProgram.prepare(
        original,
        program.draft,
        options_sha256=program.options_sha256,
        runtime_environment=json.loads(program.runtime_environment_json),
    )
    value = snapshot_intent(kwargs["allocation"])
    target = replace(
        original, allocation_binding_profile=INTENT, allocation_sha256=intent_sha256(value)
    )
    bundle = provision.prepare_bundle(target, **(kwargs | {"allocation": value}))
    path = Path(bundle.directory, "config.json")
    raw = path.read_bytes()
    path.chmod(0o644)
    monkeypatch.setattr(handoff, "network_pin", provision.network_pin)
    options = kwargs | {
        "allocation": value,
        "directory_pin": bundle.directory_pin,
        "creation_lease": lambda _: threading.RLock(),
        "expected_spec_sha256": hashlib.sha256(raw).hexdigest(),
    }
    result = handoff.handoff_bundle(target, **options)
    assert result.plan == bundle.plan and path.read_bytes() == raw
    assert path.stat().st_mode & 0o777 == 0o600
    with pytest.raises(provision.ProvisionError):
        handoff.handoff_bundle(target, **(options | {"gpu_managed": False}))


@pytest.mark.parametrize("flag", [False, 1, None, "true", "missing"])
def test_retained_bootstrap_cannot_drop_or_loosen_route(setup, flag):
    # Re-sign with a TEST key so route/plan validation, not signature failure,
    # proves rejection. No actual installation credential is loaded here.
    prepared, node, *_ = setup
    journal = Path(prepared[1]["journal_directory"])
    original = json.loads((journal / bootstrap.NAME).read_bytes())
    body = original["body"]
    assert body["gpu_managed"] is True
    if flag == "missing":
        del body["gpu_managed"]
    else:
        body["gpu_managed"] = flag
    raw = canonical(signed(node.handler.authority.journal.key, bootstrap.DOMAIN, body))
    # Private TEST file mutation deliberately violates immutable original bytes.
    path = journal / bootstrap.NAME
    path.write_bytes(raw)
    with pytest.raises((bootstrap.RuntimeBootstrapError, DeadlineError, ValueError)):
        bootstrap.load(str(journal), hashlib.sha256(raw).hexdigest())


def test_controller_lost_open_does_not_retry_grant_or_free_claim(setup):
    prepared, node, _, owner, lease, calls, *_ = setup
    journal = node.handler.authority.journal
    append = journal.append

    def fail(kind, *args):
        if kind == "GPUAllocationOpen":
            raise OSError("TEST response loss")
        return append(kind, *args)

    journal.append = fail
    with pytest.raises(gpu_node.GPUNodeError):
        node.dispatch(request(node))
    journal.append = append
    assert lease._lost and owner.gpu_claims and len(calls) == 2
    before = journal.bundle()
    with pytest.raises(gpu_node.GPUNodeError):
        node.dispatch(request(node))
    assert journal.bundle() == before and len(calls) == 2
    assert prepared[2].status()["retained"] == 0


def test_real_mTLS_routes_managed_grant_and_returns_existing_control_contract(setup, certificates):
    _, node, issuer, _, _, calls, *_ = setup
    with control_fixture.endpoint(node, certificates) as (caller, _, peers, errors):
        first = caller.dispatch(request(node))
        assert first["native_invoked"] and first["operation"] == "device-allow"
        assert first["retained"] == 1 and first["program"]["program_id"] > 0
        again = caller.dispatch(request(node))
        assert not again["native_invoked"] and again["retained"] == 1
        assert not first["allocation_authority_verified"] and not first["physical_release_verified"]
        assert len(calls) == 2 and len(peers) == 2 and not errors and issuer.current()
