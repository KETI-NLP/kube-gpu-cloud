"""Same original sandbox CNI -> GPU handoff; central/kernel/host TEST ports.

No CNI mount/entry, actual GPU, fence, return or settlement acceptance.
"""

import json
import os
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from threading import RLock

import pytest
import test_runtime_gpu_host_oci as f
from gpu_platform_agent import runtime_cri_bundle as handoff
from gpu_platform_agent import runtime_provision as provision
from gpu_platform_agent import runtime_sandbox_cni as cni
from gpu_platform_agent.runtime_permission_reader import RuntimePermissionRemote
from gpu_platform_agent.runtime_sandbox_member import (
    OriginalSandboxMemberPreparation,
    SandboxMemberTarget,
)
from gpu_platform_agent.runtime_sandbox_service import BundleParentPin
from gpu_platform_evidence import canonical
from runtime_member_fixture import member_fixture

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
ready = f.ready
declared = f.declared


def network_inputs(target, path, monkeypatch):
    member = SandboxMemberTarget(
        target.binding,
        target.group_id,
        target.generation,
        target.rank,
        target.boot_id,
        target.pod_uid,
        target.start_before,
    )
    graph, sandbox, _, _ = member_fixture(member)
    remote = object.__new__(RuntimePermissionRemote)  # TEST central, not grant.
    remote.prepare_member = lambda *_a, **_k: graph.prepared
    lock = RLock()  # Explicit TEST creator port, not native exclusive custody.
    fresh = OriginalSandboxMemberPreparation(
        member,
        remote,
        graph.upstream,
        creation_lease=lambda _t: lock,
        current=lambda: None,
    )
    network = cni.OriginalSandboxCNI(
        member_sha256=member.sha256,
        directory=str(path.parent),
        directory_pin=BundleParentPin.capture(str(path.parent)),
    )
    ioctl = cni.fcntl.ioctl

    def fixture_ioctl(fd, request, *args):
        if request == 0xB703 and os.fstat(fd).st_ino == path.stat().st_ino:
            return 0x40000000  # TEST namespace type; this file is NOT actual netns.
        return ioctl(fd, request, *args)

    monkeypatch.setattr(cni.fcntl, "ioctl", fixture_ioctl)
    monkeypatch.setattr(cni, "network_pin", provision.network_pin)
    receipt = dict(
        profile=cni.PROFILE,
        namespace="k8s.io",
        container_id=sandbox["container_id"],
        runtime=sandbox["runtime"],
        pod_namespace=sandbox["pod_namespace"],
        pod_name=sandbox["pod_name"],
        pod_uid=sandbox["pod_uid"],
        network_namespace=str(path),
        sandbox_record_sha256=sandbox["sandbox_record_sha256"],
    )
    return network, fresh, sandbox, receipt


@pytest.fixture
def connected(declared, monkeypatch):
    r = declared
    path = Path(r["options"]["network_namespace"])
    network, fresh, sandbox, receipt = network_inputs(r["target"], path, monkeypatch)
    network.bind(fresh, sandbox["container_id"], receipt)
    fresh.accept(sandbox)
    graph, app, objects, _ = member_fixture(r["target"])
    app["sandbox_id"] = sandbox["container_id"]
    graph.accept(app)
    r["options"].update(network_namespace=network, network_membership=graph)
    f.first(r)
    try:
        yield r, network, fresh, graph, app, objects, path
    finally:
        network.close()


def test_same_original_CNI_path_supplied_after_CID_not_selected_from_OCI(connected):
    r, network, _, graph, _, _, path = connected
    raw = f.path(r).read_bytes()
    node, _, _ = f.create(r)
    final = node.handler.native.target
    assert network.application_path(final, graph) == str(path)
    assert node.handler.native.gpu_spec.network_namespace == str(path)
    assert r["options"]["network_namespace"] is network
    assert f.path(r).read_bytes() == raw and not r["wire"].calls
    assert node.handler.authority.journal.state()["sequence"] == 0
    with pytest.raises(provision.ProvisionError):
        f.create(r)


@pytest.mark.parametrize("bad", ["sandbox-id", "store-hash", "missing", "other-target", "callback"])
def test_network_requires_same_accepted_application_store_graph(connected, bad):
    r, network, _, graph, app, _, _ = connected
    raw = f.path(r).read_bytes()
    if bad in {"sandbox-id", "store-hash"}:
        app["sandbox_id" if bad == "sandbox-id" else "sandbox_record_sha256"] = "a" * 64
        replacement, _, _, _ = member_fixture(r["target"])
        replacement.accept(app)
        r["options"]["network_membership"] = replacement
    elif bad == "missing":
        r["options"].pop("network_membership")
    elif bad == "other-target":
        r["options"]["network_membership"] = network.preparation.graph
    else:
        r["options"]["network_membership"] = lambda *_: str(network.path)
    with pytest.raises(provision.ProvisionError):
        f.create(r)
    assert f.path(r).read_bytes() == raw and not r["config"].attempted
    assert not Path(r["options"]["directory"], "initial-custody.json").exists()
    assert graph.receipt is not None and not network.closed


@pytest.mark.parametrize("bad", ["Pod", "inode", "closed", "preparation", "recovery"])
def test_original_CNI_or_current_Pod_loss_never_rebases_network(connected, bad):
    r, network, fresh, _, _, objects, path = connected
    raw = f.path(r).read_bytes()
    fd = network.fd
    if bad == "Pod":
        objects["/api/v1/namespaces/" + r["target"].binding.namespace.name + "/pods/original-pod"][
            "metadata"
        ]["uid"] = "22222222-2222-4222-8222-222222222222"
    elif bad == "inode":
        path.rename(path.with_name("original-TEST-netns-retained"))
        path.write_bytes(b"replacement TEST inode")
    elif bad == "closed":
        network.close()
    elif bad == "preparation":
        network.preparation = object()
    else:
        fresh.recovery_only = True
    with pytest.raises(provision.ProvisionError):
        f.create(r)
    assert f.path(r).read_bytes() == raw and not r["config"].attempted
    assert fd is not None


def test_CNI_graph_rechecked_after_existing_storage_IO_before_hardening(connected, monkeypatch):
    r, network, _, _, _, objects, _ = connected
    original = handoff.storage_current
    raw = f.path(r).read_bytes()

    def changed(api, target):
        original(api, target)
        objects["/api/v1/namespaces/" + target.binding.namespace.name + "/pods/original-pod"][
            "metadata"
        ]["deletionTimestamp"] = "TEST deleted during IO"

    monkeypatch.setattr(handoff, "storage_current", changed)
    with pytest.raises(provision.ProvisionError):
        f.create(r)
    assert f.path(r).read_bytes() == raw and not r["config"].attempted
    assert not network.closed


def test_incoming_OCI_network_path_never_becomes_an_approval(connected):
    r, network, _, _, _, _, _ = connected
    body = json.loads(f.path(r).read_bytes())
    next(n for n in body["linux"]["namespaces"] if n["type"] == "network")["path"] = (
        "/TEST/foreign-netns"
    )
    raw = canonical(body)
    f.path(r).write_bytes(raw)  # TEST input mutation, never product rewrite.
    with pytest.raises(provision.ProvisionError):
        f.create(r)
    assert f.path(r).read_bytes() == raw and not r["config"].attempted
    assert network.path != "/TEST/foreign-netns"


def test_static_network_does_not_silently_ignore_a_second_graph_policy(connected):
    r, _, _, _, _, _, path = connected
    r["options"]["network_namespace"] = str(path)
    with pytest.raises(provision.ProvisionError):
        f.create(r)
    assert not r["config"].attempted


def test_concurrent_CNI_application_checks_keep_original_receipts_and_FD(connected):
    r, network, fresh, graph, _, _, path = connected
    original = network.binding, network.receipt, fresh.graph.receipt, graph.receipt
    with ThreadPoolExecutor(max_workers=4) as pool:
        paths = list(pool.map(lambda _: network.application_path(r["target"], graph), range(8)))
    assert paths == [str(path)] * 8
    assert original == (network.binding, network.receipt, fresh.graph.receipt, graph.receipt)


def test_unaccepted_application_receipt_does_not_bind_by_UID_alone(connected):
    r, network, _, _, _, _, _ = connected
    graph, _, _, _ = member_fixture(r["target"])
    with pytest.raises(cni.SandboxCNIError):
        network.application_path(r["target"], graph)
    assert not graph.attempted and graph.receipt is None


def test_same_metadata_with_replacement_preparation_does_not_rebind(connected):
    _, network, fresh, _, _, _, _ = connected
    replacement = OriginalSandboxMemberPreparation(
        fresh.target,
        fresh.remote,
        fresh.graph.upstream,
        creation_lease=fresh.creation_lease,
        current=fresh.original_current,
    )
    receipt = json.loads(network.receipt)
    before = network.binding
    with pytest.raises(cni.SandboxCNIError):
        network.bind(replacement, network.container_id, receipt)
    assert network.binding == before and network.preparation is fresh


def test_unbound_preCID_CNI_never_selects_incoming_namespace(connected, monkeypatch):
    r, _, _, graph, _, _, path = connected
    network, _, _, _ = network_inputs(r["target"], path, monkeypatch)
    try:
        with pytest.raises(cni.SandboxCNIError):
            network.application_path(r["target"], graph)
        assert network.path is network.fd is network.container_id is None
    finally:
        network.close()
