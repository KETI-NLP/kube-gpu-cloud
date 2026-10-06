"""Original CNI binding: TEST stores/kernel-pin doubles are NOT pilot authority."""

import fcntl
import hashlib
import json
import os
import threading
from concurrent.futures import ThreadPoolExecutor

import pytest
import test_runtime_sandbox_oci_transport as transport_f
import test_runtime_sandbox_original_oci as original_f
from gpu_platform_agent import runtime_sandbox_cni as module
from gpu_platform_agent.runtime_sandbox_service import BundleParentPin

target = transport_f.target
elf = original_f.elf
setup = original_f.setup
producer_binary = transport_f.producer_binary


def receipt(s, path):
    t = s["original"].target
    return dict(
        profile=module.PROFILE,
        namespace="k8s.io",
        container_id=s["target"].container_id,
        runtime="io.containerd.gpu-platform.v1",
        pod_namespace=t.binding.namespace.name,
        pod_name="original-pod",
        pod_uid=t.pod_uid,
        network_namespace=str(path),
        sandbox_record_sha256="c" * 64,
    )


@pytest.fixture
def binding(setup, tmp_path, monkeypatch):
    parent = tmp_path / "netns"
    parent.mkdir(mode=0o700)
    path = parent / "original"
    path.write_bytes(b"TEST namespace inode only; no real CNI mount or authority")
    p = module.OriginalSandboxCNI(
        member_sha256=setup["original"].target.sha256,
        directory=str(parent),
        directory_pin=BundleParentPin.capture(str(parent)),
    )
    ioctl = fcntl.ioctl

    def fixture_ioctl(fd, request, *args):
        if request == 0xB703 and os.fstat(fd).st_dev == path.stat().st_dev:
            return 0x40000000  # Explicit TEST-only kernel type double.
        return ioctl(fd, request, *args)

    def fixture_pin(path):
        info = os.stat(path, follow_symlinks=False)
        return info.st_dev, info.st_ino, info.st_uid, info.st_gid, info.st_mode

    monkeypatch.setattr(module.fcntl, "ioctl", fixture_ioctl)
    monkeypatch.setattr(module, "network_pin", fixture_pin)
    try:
        yield p, path, original_f.original(setup), receipt(setup, path)
    finally:
        p.close()


def test_original_CNI_is_unbound_until_same_authenticated_metadata_and_replays(binding):
    p, path, fresh, r = binding
    with pytest.raises(module.SandboxCNIError):
        p.bound_path(r["container_id"])
    with ThreadPoolExecutor(max_workers=8) as pool:
        results = list(pool.map(lambda _: p.bind(fresh, r["container_id"], r), range(32)))
    assert results == [str(path)] * 32
    assert p.bound_path(r["container_id"]) == str(path)
    assert fresh.graph.receipt is None and not fresh.graph.attempted


@pytest.mark.parametrize(
    "bad", ["field", "UID", "namespace", "runtime", "record", "path", "CID", "type"]
)
def test_original_CNI_closed_origin_rejects_foreign_metadata(binding, bad):
    p, path, fresh, r = binding
    changes = {
        "field": {"foreign": True},
        "UID": {"pod_uid": "foreign"},
        "namespace": {"namespace": "foreign"},
        "runtime": {"runtime": "foreign"},
        "record": {"sandbox_record_sha256": "foreign"},
        "path": {"network_namespace": str(path.parent.parent / "foreign")},
        "CID": {"container_id": "b" * 64},
        "type": {"pod_name": None},
    }
    with pytest.raises(module.SandboxCNIError):
        p.bind(fresh, r["container_id"], r | changes[bad])
    assert fresh.graph.receipt is None


@pytest.mark.parametrize(
    "bad", ["inode", "parent", "receipt", "CID", "closed", "owner", "recovery", "rebase"]
)
def test_original_CNI_retained_pin_cannot_rebase_or_recover_new_admission(binding, bad):
    p, path, fresh, r = binding
    p.bind(fresh, r["container_id"], r)
    if bad == "inode":
        path.rename(path.with_name("retained"))
        path.write_bytes(b"replacement TEST inode")
    elif bad == "parent":
        path.parent.chmod(0o755)
    elif bad == "receipt":
        r["sandbox_record_sha256"] = "b" * 64
    elif bad == "CID":
        r["container_id"] = "b" * 64
    elif bad == "closed":
        p.close()
    elif bad == "owner":
        p.pid += 1
    elif bad == "recovery":
        fresh.recovery_only = True
    elif bad == "rebase":
        p.receipt = b"foreign"
    try:
        with pytest.raises(module.SandboxCNIError):
            p.bind(fresh, r["container_id"], r)
    finally:
        if bad == "owner":
            p.pid = os.getpid()


def test_failed_original_CNI_consumption_is_sticky_not_rebind(binding):
    p, path, fresh, r = binding
    path.rename(path.with_name("retained"))
    with pytest.raises(module.SandboxCNIError):
        p.bind(fresh, r["container_id"], r)
    path.write_bytes(b"replacement TEST inode")
    with pytest.raises(module.SandboxCNIError):
        p.bind(fresh, r["container_id"], r)


@pytest.mark.parametrize("bad", ["image", "owner", "absent"])
def test_actual_Pod_graph_denied_before_network_FD_binding_and_not_repaired_retry(
    binding, setup, bad
):
    p, path, fresh, r = binding
    objects = setup["objects"]
    pod_key = "/api/v1/namespaces/" + fresh.target.binding.namespace.name + "/pods/original-pod"
    pod = objects[pod_key]
    before = path.read_bytes(), path.stat().st_ino
    original_spec = dict(pod["spec"])
    owners = pod["metadata"]["ownerReferences"]
    if bad == "image":
        pod["spec"] = original_spec | {"containers": [{"name": "engine", "image": "foreign"}]}
    elif bad == "owner":
        pod["metadata"]["ownerReferences"] = []
    else:
        del objects[pod_key]
    with pytest.raises(module.SandboxCNIError):
        p.bind(fresh, r["container_id"], r)
    assert fresh.lost and not fresh.graph.attempted and fresh.graph.receipt is None
    assert p.fd is p.path is p.container_id is None
    assert (path.read_bytes(), path.stat().st_ino) == before
    objects[pod_key] = pod
    pod["spec"], pod["metadata"]["ownerReferences"] = original_spec, owners
    with pytest.raises(module.SandboxCNIError):
        p.bind(fresh, r["container_id"], r)


def test_actual_Go_original_store_transport_binds_once_without_accepting_native(
    setup, binding, producer_binary
):
    p, path, _, r = binding
    policy = original_f.policy(setup, network_namespace=p)
    metadata = {
        "Version": "v1",
        "Metadata": {
            "ID": r["container_id"],
            "NetNSPath": str(path),
            "Config": {
                "metadata": {
                    "name": r["pod_name"],
                    "namespace": r["pod_namespace"],
                    "uid": r["pod_uid"],
                }
            },
        },
    }
    image = json.loads(setup["inputs"]["image_config"])
    with transport_f.transport(setup, producer_binary, producer=policy) as (
        plan,
        owner,
        proc,
        q,
        stop,
        thread,
    ):
        q |= dict(
            installed="true",
            original_store="true",
            image=json.dumps(image),
            network=str(path),
            metadata=json.dumps(metadata),
        )
        first = transport_f.command(proc, **q)
        assert first == {
            "rejected": False,
            "spec_sha256": hashlib.sha256(plan.original_bytes).hexdigest(),
        }
        assert p.path == str(path) and plan.preparation.graph.receipt is None
        assert transport_f.command(proc, **q) == first
        stop.set()
        thread.join()
        stop.clear()
        thread = threading.Thread(target=owner.run, args=(stop,))
        thread.start()
        try:
            assert transport_f.command(proc, **q) == first
            changed = json.loads(q["metadata"])
            changed["Metadata"]["ProcessLabel"] = "different original incarnation"
            assert transport_f.command(proc, **(q | {"metadata": json.dumps(changed)})) == {
                "rejected": True
            }
        finally:
            stop.set()
            thread.join()


def test_real_kernel_NS_type_does_not_accept_regular_file_or_alias(setup, tmp_path):
    parent = tmp_path / "netns"
    parent.mkdir(mode=0o700)
    path = parent / "not-a-namespace"
    path.write_bytes(b"regular file is not network namespace")
    p = module.OriginalSandboxCNI(
        member_sha256=setup["original"].target.sha256,
        directory=str(parent),
        directory_pin=BundleParentPin.capture(str(parent)),
    )
    try:
        with pytest.raises(module.SandboxCNIError):
            p.bind(original_f.original(setup), setup["target"].container_id, receipt(setup, path))
        with pytest.raises(module.SandboxCNIError):
            p.current()
        alias = tmp_path / "alias"
        alias.symlink_to(parent, target_is_directory=True)
        with pytest.raises(module.SandboxCNIError):
            module.OriginalSandboxCNI(
                member_sha256=setup["original"].target.sha256,
                directory=str(alias),
                directory_pin=p.directory_pin,
            )
    finally:
        p.close()
    # A read-only host namespace type observation, NOT entry or native grant.
    fd = os.open("/proc/self/ns/net", os.O_RDONLY | os.O_CLOEXEC)
    try:
        assert fcntl.ioctl(fd, 0xB703) == 0x40000000
    finally:
        os.close(fd)
