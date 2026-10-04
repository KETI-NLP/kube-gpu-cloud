"""Semantic/mapping/real ELF transport tests; OS/BPF/provider are TEST fixtures."""

import hashlib
import os
import stat
import subprocess
from concurrent.futures import ThreadPoolExecutor
from contextlib import contextmanager
from copy import deepcopy
from dataclasses import FrozenInstanceError, replace
from pathlib import Path

import pytest
import test_runtime_handler as fixtures
from gpu_platform_agent import gpu_device_spec as gpu
from gpu_platform_agent import runtime_bootstrap as bootstrap
from gpu_platform_agent import runtime_device_install as install
from gpu_platform_agent.cgroup_devices import BpfDeviceKernel, CharacterRule, ProgramPin
from gpu_platform_agent.gpu_inventory import NvidiaInventory
from gpu_platform_agent.runtime_allocation_head import RuntimeAllocationHeadReader
from gpu_platform_agent.runtime_dispatch_journal import RuntimeDispatchAuthority
from gpu_platform_agent.runtime_handler import RuntimeHandler, RuntimeHandlerError
from gpu_platform_agent.scoped_runc import ScopedRunc
from gpu_platform_agent.systemd_deadline_install import SystemdDeadlineInstaller
from gpu_platform_evidence import canonical, generate
from test_cgroup_devices import evaluate

target = fixtures.target
elf = fixtures.elf
native_setup = fixtures.native_setup
native_os = fixtures.native_os
head = fixtures.head
handler_setup = fixtures.setup
GPU = "GPU-00000000-0000-0000-0000-000000000001"
capture_mapping_native = gpu.capture_mapping


def mapping(scope, devices=((GPU, 0),), binary="/usr/bin/nvidia-smi", binary_sha256="a" * 64):
    values = (
        dict(gpu.BASE)
        | {"nvidiactl": (195, 255), "nvidia-uvm": (235, 0)}
        | {"nvidia" + str(n): (195, n) for _, n in devices}
    )
    nodes = tuple(
        sorted(
            gpu.DeviceNode("/dev/" + name, major, minor, 5, i + 1, 0, stat.S_IFCHR | 0o666)
            for i, (name, (major, minor)) in enumerate(values.items())
        )
    )
    return gpu.GPUMap(scope, binary, binary_sha256, tuple(sorted(devices)), nodes)


def body(target, mapped):
    return {
        "ociVersion": "1.0.2",
        "root": {"path": "rootfs", "readonly": True},
        "mounts": [],
        "process": {
            "user": {"uid": target.binding.run_as_user, "gid": target.binding.run_as_group},
            "capabilities": {},
            "noNewPrivileges": True,
            "args": ["/bin/program"],
            "cwd": "/",
        },
        "linux": {
            "namespaces": [{"type": n} for n in sorted(gpu.NAMESPACES)],
            "devices": [
                {"path": n.path, "type": "c", "major": n.major, "minor": n.minor}
                for n in mapped.nodes
                if n.path.startswith("/dev/nvidia")
            ],
        },
    }


@pytest.fixture
def setup(handler_setup, tmp_path, monkeypatch):
    s = handler_setup
    mapped = mapping(
        s[2].target.scope,
        tuple(
            (g, i) for i, g in enumerate(s[4]._local(s[2].target)[1]["allocation"]["device_uuids"])
        ),
    )
    spec = body(s[2].target, mapped)
    spec["linux"]["cgroupsPath"] = s[2].oci_deadline.group
    raw = canonical(spec)
    target = replace(s[2].target, spec_sha256=hashlib.sha256(raw).hexdigest())
    approval = gpu.GPUSpec.prepare(
        target, s[4]._local(s[2].target)[1]["allocation"], mapped, root="rootfs", mounts=[]
    )
    Path(s[2].bundle, "config.json").write_bytes(raw)
    plan = replace(s[3].plan, target=target)
    s[3].reader.plan = plan
    s[1].close()
    reader = RuntimeAllocationHeadReader(
        s[4].box,
        s[4].remote,
        target,
        registration_sha256=s[4].registration_sha256,
        session_id=s[4].session_id,
        max_age=s[4].max_age,
        clock=lambda: s[6][0],
    )
    current = [replace(s[5][0], target_sha256=target.sha256)]
    native = ScopedRunc(
        target,
        authority=object(),
        binary=s[2].binary,
        binary_sha256=s[2].binary_sha256,
        root=s[2].root,
        root_pin=s[2].root_pin,
        bundle=s[2].bundle,
        bundle_pin=s[2].bundle_pin,
        oci_deadline=replace(s[2].oci_deadline, plan=plan),
        gpu_spec=approval,
    )
    a = RuntimeDispatchAuthority(
        tmp_path / "gpu-journal",
        target,
        native.custody_sha256,
        generate()[0],
        current_reader=lambda *_: current[0],
        allocation_head_reader=reader,
        create=True,
    )
    native.authority = a
    os_installer = SystemdDeadlineInstaller(a, s[3].reader, run=s[3].run, clock=lambda: s[6][0])
    h = RuntimeHandler(a, native, os_installer, clock=lambda: s[6][0])
    h.install_deadline("anchor")
    h.install_deadline("timer")
    group = tmp_path / "cgroup-fixture"
    group.mkdir(mode=0o700)

    @contextmanager
    def opened(path, *, directory):
        assert path == "/sys/fs/cgroup/system.slice/" + plan.service and directory
        fd = os.open(group, os.O_RDONLY | os.O_DIRECTORY)
        try:
            yield fd
        finally:
            os.close(fd)

    kernel = BpfDeviceKernel()
    calls = []

    @contextmanager
    def loaded(policy):
        calls.append(policy.sha256)
        yield 123, ProgramPin(123, "a" * 16, 42, os.getuid(), 80)

    def identity(fd):
        info = os.fstat(fd)
        return info.st_dev, info.st_ino, info.st_uid, info.st_mode

    monkeypatch.setattr(install, "opened", opened)
    monkeypatch.setattr(kernel, "group", identity)
    monkeypatch.setattr(kernel, "loaded", loaded)
    monkeypatch.setattr(
        kernel,
        "attach",
        lambda _fd, p, *, before_effect: (
            before_effect(),
            ProgramPin(p, "a" * 16, 42, os.getuid(), 80),
        )[1],
    )
    monkeypatch.setattr(kernel, "current", lambda _fd, p: p)
    mapper_reads = []

    def capture(*args):
        assert args == (mapped.scope, mapped.binary, mapped.binary_sha256)
        mapper_reads.append(args)
        return mapped

    monkeypatch.setattr(gpu, "capture_mapping", capture)
    gate = install.RuntimeDeviceInstaller(
        a, os_installer.reader, approval.policy, kernel=kernel, clock=lambda: s[6][0]
    )
    a.device_gate = gate
    gate.install()
    try:
        yield h, a, native, gate, current, mapped, s, mapper_reads, spec
    finally:
        a.close()


@pytest.mark.parametrize("access", range(10))
@pytest.mark.parametrize("minor", [0, 1])
def test_exact_mknod_for_runtime_preparation_never_wildcard_or_other_gpu(access, minor):
    policy = gpu.DevicePolicy((CharacterRule(195, 0, "rwm"),))
    assert evaluate(policy, 2, 195, minor, access) == int(minor == 0 and 0 < access <= 7)
    assert evaluate(policy, 1, 195, minor, access) == 0


def test_same_installed_policy_semantics_and_custody_native_launch(setup):
    h, a, native, gate, current, mapped, s, reads, _ = setup
    assert h.invoke("create")["native_invoked"] and h.invoke("start")["native_invoked"]
    assert len(reads) == 4 and fixtures.native_fixture.calls(s[-1]) == ["create", "start"]
    assert (
        a.journal.state()["sequence"] == 13 and gate.policy_sha256 == native.gpu_spec.policy.sha256
    )
    projection = native.gpu_spec.spec(
        Path(native.bundle, "config.json").read_bytes(), native.target
    )
    assert (
        not projection["allocation_authority_verified"]
        and not projection["physical_release_verified"]
    )
    assert not a.journal.state()["accounting_eligible"]


def test_32_competitors_one_effect_under_existing_custody(setup):
    h, *_ = setup
    with ThreadPoolExecutor(max_workers=16) as p:
        results = list(p.map(lambda _: h.invoke("create"), range(32)))
    assert sum(r["native_invoked"] for r in results) == 1


@pytest.mark.parametrize("loss", ["absent", "wrong-policy"])
def test_original_installer_policy_required_before_launch_intent(setup, loss):
    h, a, _, gate, *_ = setup
    if loss == "absent":
        a.device_gate = None
    else:
        gate.policy_sha256 = "f" * 64
    with pytest.raises(RuntimeHandlerError):
        h.invoke("create")
    assert "create" not in a.journal.state()["operations"]


@pytest.mark.parametrize("stage", [1, 2])
@pytest.mark.parametrize("loss", ["mapping", "permission"])
def test_last_mapping_read_before_or_after_native_detects_loss_and_retains_unresolved(
    setup, monkeypatch, stage, loss
):
    h, a, _, _, current, mapped, s, *_ = setup
    n = []

    def capture(*_):
        n.append(1)
        if len(n) == stage:
            if loss == "permission":
                current[0] = replace(current[0], permission_current=False)
            else:
                return replace(mapped, binary_sha256="b" * 64)
        return mapped

    monkeypatch.setattr(gpu, "capture_mapping", capture)
    with pytest.raises(RuntimeHandlerError):
        h.invoke("create")
    assert a.journal.state()["operations"]["create"]["exit_code"] is None
    before = fixtures.native_fixture.calls(s[-1])
    assert before == ([] if stage == 1 else ["create"])
    current[0] = replace(current[0], permission_current=True)
    with pytest.raises(RuntimeHandlerError):
        h.invoke("create")
    assert fixtures.native_fixture.calls(s[-1]) == before


def test_original_gpu_spec_retained_and_restored_without_recapture_or_auto_device_gate(
    setup, tmp_path, monkeypatch
):
    h, a, native, gate, current, mapped, s, *_ = setup
    key = tmp_path / "original-key"
    key.write_bytes(bytes.fromhex(a.journal.key))
    key.chmod(0o600)
    original = bootstrap.retain(h, key_file=str(key))
    h.invoke("create")
    a.close()
    monkeypatch.setattr(
        gpu, "capture_mapping", lambda *_: pytest.fail("Known/restore must not recapture")
    )
    with bootstrap.restore(
        str(a.journal.directory),
        original,
        current_reader=lambda *_: current[0],
        head_reader=h.head_reader,
        os_reader=h.installer.reader,
        clock=h.clock,
    ) as restored:
        assert restored.native.gpu_spec.sha256 == native.gpu_spec.sha256
        assert not restored.invoke("create")["native_invoked"]
        with pytest.raises(RuntimeHandlerError):
            restored.invoke("start")
        assert (
            restored.invoke("kill")["native_invoked"]
            and restored.invoke("delete")["native_invoked"]
        )
    assert not bootstrap.inspect(str(a.journal.directory), original)["physical_release_verified"]


@pytest.mark.parametrize(
    "change",
    [
        "root-rw",
        "root-as-number",
        "root-path",
        "uid0",
        "gid0",
        "groups",
        "capability",
        "NNP",
        "terminal",
        "hooks",
        "namespace-path",
        "host-namespace",
        "duplicate-namespace",
        "shared-root",
        "unselected-device",
        "wrong-rdev",
        "block-device",
        "wildcard",
        "mknod-only",
        "mount-added",
        "process-extra",
        "linux-extra",
    ],
)
def test_even_exactly_hashed_unapproved_spec_semantics_are_rejected(setup, change):
    _, _, native, _, _, mapped, *rest = setup
    spec = deepcopy(rest[-1])
    p = spec["process"]
    linux = spec["linux"]
    if change == "root-rw":
        spec["root"]["readonly"] = False
    elif change == "root-as-number":
        spec["root"]["readonly"] = 1
    elif change == "root-path":
        spec["root"]["path"] = "../rootfs"
    elif change == "uid0":
        p["user"]["uid"] = 0
    elif change == "gid0":
        p["user"]["gid"] = 0
    elif change == "groups":
        p["user"]["additionalGids"] = [0]
    elif change == "capability":
        p["capabilities"] = {"permitted": ["CAP_SYS_ADMIN"]}
    elif change == "NNP":
        p["noNewPrivileges"] = False
    elif change == "terminal":
        p["terminal"] = True
    elif change == "hooks":
        spec["hooks"] = {"prestart": [{"path": "/privileged-hook"}]}
    elif change == "namespace-path":
        linux["namespaces"][0]["path"] = "/proc/1/ns/cgroup"
    elif change == "host-namespace":
        linux["namespaces"].pop()
    elif change == "duplicate-namespace":
        linux["namespaces"].append(linux["namespaces"][0])
    elif change == "shared-root":
        linux["rootfsPropagation"] = "shared"
    elif change == "unselected-device":
        linux["devices"].append({"path": "/dev/nvidia1", "type": "c", "major": 195, "minor": 1})
    elif change == "wrong-rdev":
        linux["devices"][0]["minor"] += 1
    elif change == "block-device":
        linux["devices"][0]["type"] = "b"
    elif change == "wildcard":
        linux["resources"] = {"devices": [{"allow": True, "type": "a", "access": "rwm"}]}
    elif change == "mknod-only":
        linux["resources"] = {
            "devices": [{"allow": True, "type": "c", "major": 195, "minor": 0, "access": "m"}]
        }
    elif change == "mount-added":
        spec["mounts"].append(
            {"source": "/", "destination": "/host", "type": "bind", "options": ["bind", "nosuid"]}
        )
    elif change == "process-extra":
        p["ioPriority"] = {"priority": 0}
    else:
        linux["sysctl"] = {"kernel.fake": "1"}
    raw = canonical(spec)
    target = replace(native.target, spec_sha256=hashlib.sha256(raw).hexdigest())
    approval = replace(native.gpu_spec, target_sha256=target.sha256)
    with pytest.raises(gpu.GPUSpecError):
        approval.spec(raw, target)


@pytest.mark.parametrize(
    "field,value",
    [
        ("inode", 0),
        ("owner", 1),
        ("device", "5"),
        ("major", True),
        ("minor", -1),
        ("path", "/dev/../etc/passwd"),
        ("mode", stat.S_IFREG | 0o666),
    ],
)
def test_original_device_node_metadata_is_closed(field, value):
    original = gpu.DeviceNode("/dev/nvidia0", 195, 0, 5, 1, 0, stat.S_IFCHR | 0o666)
    with pytest.raises(ValueError):
        replace(original, **{field: value})
    with pytest.raises(FrozenInstanceError):
        original.inode = 2


@pytest.mark.parametrize(
    "xml",
    [
        b"",
        b"<other/>",
        b"<nvidia_smi_log><attached_gpus>0</attached_gpus></nvidia_smi_log>",
        b"<nvidia_smi_log><attached_gpus>1</attached_gpus><gpu><uuid>"
        + GPU.encode()
        + b"</uuid><minor_number>N/A</minor_number></gpu></nvidia_smi_log>",
        b'<!DOCTYPE x [<!ENTITY xx "boom">]><nvidia_smi_log/>',
    ],
)
def test_invalid_or_unsupported_XML_is_not_minor_zero_or_empty(xml):
    with pytest.raises(ValueError):
        NvidiaInventory("/fixed", run=lambda _: xml).device_minors()


def test_mapper_uses_real_sealed_ELF_fixed_query_twice_and_metadata_only(
    tmp_path, monkeypatch, setup
):
    scope = setup[5].scope
    binary = tmp_path / "inventory"
    subprocess.run(
        [
            "cc",
            "-Wall",
            "-Werror",
            "-o",
            str(binary),
            str(Path(__file__).parent / "fixtures/nvidia_device_fixture.c"),
        ],
        check=True,
        capture_output=True,
    )
    binary.chmod(0o755)
    sha = hashlib.sha256(binary.read_bytes()).hexdigest()
    mapped = mapping(scope, binary=str(binary), binary_sha256=sha)
    monkeypatch.setattr(gpu, "local_boot", lambda: scope.boot_id)
    nodes = {n.path: n for n in mapped.nodes}
    stats = []

    def read(path):
        stats.append(path)
        return nodes[path]

    monkeypatch.setattr(gpu.DeviceNode, "capture", read)
    monkeypatch.setenv("GPU_PLATFORM_NATIVE_PRIVATE_TEST", "must-not-inherit")
    assert capture_mapping_native(scope, str(binary), sha) == mapped
    assert len(stats) == 2 * len(mapped.nodes)


@pytest.mark.parametrize("loss", ["boot", "inventory", "inode", "elapsed"])
def test_native_mapper_rejects_changed_original_window_without_adopting(setup, monkeypatch, loss):
    mapped = setup[5]
    boots = []

    def boot():
        boots.append(1)
        return (
            "00000000-0000-0000-0000-000000000000"
            if loss == "boot" and len(boots) > 1
            else mapped.scope.boot_id
        )

    monkeypatch.setattr(gpu, "local_boot", boot)
    inventory = []

    def minors(_self):
        inventory.append(1)
        return ((GPU, 1),) if loss == "inventory" and len(inventory) > 1 else mapped.gpus

    monkeypatch.setattr(NvidiaInventory, "device_minors", minors)
    n = []

    def capture(path):
        node = next(v for v in mapped.nodes if v.path == path)
        n.append(path)
        return (
            replace(node, inode=node.inode + 100)
            if loss == "inode" and len(n) > len(mapped.nodes)
            else node
        )

    monkeypatch.setattr(gpu.DeviceNode, "capture", capture)
    times = iter([10, 41] if loss == "elapsed" else [10, 11])
    monkeypatch.setattr(gpu.time, "monotonic", lambda: next(times))
    with pytest.raises(gpu.GPUSpecError):
        capture_mapping_native(mapped.scope, mapped.binary, mapped.binary_sha256)


@pytest.mark.parametrize(
    "change",
    [
        "socket",
        "shared",
        "sys-rw",
        "suid",
        "missing-nosuid",
        "other-device",
        "all-devices",
        "/run",
        "/var/run",
        "/var/lib/rancher",
        "/var/lib/containerd",
    ],
)
def test_even_trusted_manifest_cannot_enable_control_mount_or_host_privilege(setup, change):
    approval = setup[2].gpu_spec
    mount = {
        "source": "/var/lib/kubelet/pods/" + setup[2].target.pod_uid + "/volumes/data",
        "destination": "/workspace",
        "type": "bind",
        "options": ["bind", "nosuid", "nodev", "rw"],
    }
    if change.startswith("/"):
        mount["source"] = change
    elif change == "socket":
        mount["source"] = "/run/containerd/containerd.sock"
    elif change == "shared":
        mount["options"].append("shared")
    elif change == "sys-rw":
        mount.update(type="sysfs", source="sysfs", destination="/sys")
    elif change == "suid":
        mount["options"].append("suid")
    elif change == "missing-nosuid":
        mount["options"].remove("nosuid")
    elif change == "other-device":
        mount["source"] = "/dev/nvidia1"
    else:
        mount["source"] = "/dev"
    with pytest.raises(gpu.GPUSpecError):
        replace(approval, mounts_json=canonical([mount]).decode())


@pytest.mark.parametrize("other_pod", [False, True])
def test_managed_writable_data_mount_must_be_exact_original_pod(setup, other_pod):
    native = setup[2]
    spec = deepcopy(setup[-1])
    pod = "00000000-0000-0000-0000-000000000002" if other_pod else native.target.pod_uid
    spec["mounts"] = [
        {
            "source": "/var/lib/kubelet/pods/" + pod + "/volumes/data",
            "destination": "/workspace",
            "type": "bind",
            "options": ["bind", "nosuid", "nodev", "rw"],
        }
    ]
    raw = canonical(spec)
    target = replace(native.target, spec_sha256=hashlib.sha256(raw).hexdigest())
    approval = replace(
        native.gpu_spec, target_sha256=target.sha256, mounts_json=canonical(spec["mounts"]).decode()
    )
    if other_pod:
        with pytest.raises(gpu.GPUSpecError):
            approval.spec(raw, target)
    else:
        assert not approval.spec(raw, target)["allocation_authority_verified"]
