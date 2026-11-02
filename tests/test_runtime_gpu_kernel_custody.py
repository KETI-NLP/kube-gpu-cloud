"""Closed FD-export/host-census contracts; synthetic proc is NOT GPU authority."""

import hashlib
import os
import stat
from contextlib import contextmanager
from copy import deepcopy
from types import SimpleNamespace
from uuid import uuid4

import pytest
from gpu_platform_agent import runtime_gpu_kernel_custody as custody_mod
from gpu_platform_agent import runtime_gpu_mappings
from gpu_platform_agent.cgroup_device_boundary import DeviceBoundaryPolicy
from gpu_platform_agent.cgroup_devices import BpfDeviceKernel, DevicePolicyError, ProgramPin
from gpu_platform_agent.runtime_gpu_fd_policy import DENIED, fd_export_policy, inspect
from gpu_platform_evidence.allocation_lifecycle import NodeScope
from runtime_host_census_fixture import synthetic_host_tables


@pytest.mark.parametrize("architecture", ["amd64", "arm64"])
def test_exact_native_profile_without_implicit_spec_rewrite(architecture):
    policy = fd_export_policy(architecture)
    original = {"linux": {"seccomp": policy}, "process": {"noNewPrivileges": True}}
    saved = deepcopy(original)
    assert inspect(original, architecture) and original == saved
    assert policy["syscalls"][0]["names"] == sorted(set(DENIED))


@pytest.mark.parametrize("architecture", [None, True, 1, [], {}, "x86_64", "aarch64", ""])
def test_no_foreign_abi_fallback(architecture):
    with pytest.raises(DevicePolicyError):
        fd_export_policy(architecture)


@pytest.mark.parametrize("architecture", ["amd64", "arm64"])
@pytest.mark.parametrize("syscall", DENIED)
def test_each_missing_fd_escape_deny_rejected(architecture, syscall):
    policy = fd_export_policy(architecture)
    policy["syscalls"][0]["names"].remove(syscall)
    with pytest.raises(DevicePolicyError):
        inspect({"linux": {"seccomp": policy}, "process": {"noNewPrivileges": True}}, architecture)


@pytest.mark.parametrize(
    "field", ["arch", "allow", "action", "errno", "errno-bool", "privileges", "extra"]
)
def test_profile_widening_or_unknown_input_not_accepted(field):
    spec = {"linux": {"seccomp": fd_export_policy("amd64")}, "process": {"noNewPrivileges": True}}
    policy = spec["linux"]["seccomp"]
    if field == "arch":
        policy["architectures"].append("SCMP_ARCH_X86")
    elif field == "allow":
        policy["syscalls"].append({"names": ["sendmsg"], "action": "SCMP_ACT_ALLOW"})
    elif field == "action":
        policy["syscalls"][0]["action"] = "SCMP_ACT_ALLOW"
    elif field == "errno":
        policy["syscalls"][0]["errnoRet"] = 0
    elif field == "errno-bool":
        policy["syscalls"][0]["errnoRet"] = True
    elif field == "privileges":
        spec["process"]["noNewPrivileges"] = False
    else:
        policy["listenerPath"] = "/untrusted"
    with pytest.raises(DevicePolicyError):
        inspect(spec, "amd64")


@pytest.fixture
def census(monkeypatch):
    synthetic_host_tables(monkeypatch)
    custody = object.__new__(custody_mod.OriginalGPUKernelCustody)
    custody.lease = SimpleNamespace(
        owner=SimpleNamespace(
            gpu_infrastructure=None,
            creator_identity=SimpleNamespace(pid=700001),
            daemon_identity=SimpleNamespace(pid=700002),
        )
    )
    from gpu_platform_agent.cgroup_device_boundary import DeviceBoundaryPolicy

    custody.policy = DeviceBoundaryPolicy((195, 235, 500), 2, 222)
    data = {
        "pid": 700003,
        "group": "/foreign",
        "major": 195,
        "mode": stat.S_IFCHR,
        "birth": False,
        "closed": False,
        "error": None,
    }
    listdir, os_stat, read = os.listdir, os.stat, custody_mod.bounded_read
    reads = []

    def ls(path):
        if path == "/proc":
            return [str(data["pid"]), "self", "thread-self"]
        if path == f"/proc/{data['pid']}/task":
            return [str(data["pid"])]
        if path == f"/proc/{data['pid']}/map_files":
            return []  # Explicit synthetic empty VMA table, not host authority.
        if path == f"/proc/{data['pid']}/task/{data['pid']}/fd":
            if data["error"] is not None:
                raise data["error"]
            return [] if data["closed"] else ["4"]
        return listdir(path)

    def info(path, *args, **kwargs):
        if path == f"/proc/{data['pid']}/task/{data['pid']}/fd/4":
            if data["closed"]:
                raise FileNotFoundError()
            return SimpleNamespace(
                st_mode=data["mode"], st_rdev=os.makedev(data["major"], 255), st_dev=1, st_ino=2
            )
        return os_stat(path, *args, **kwargs)

    def raw(path, *args, **kwargs):
        if path == f"/proc/{data['pid']}/task/{data['pid']}/cgroup":
            return ("0::" + data["group"] + "\n").encode()
        if path == f"/proc/{data['pid']}/task/{data['pid']}/stat":
            reads.append(path)
            birth = "2" if data["birth"] and len(reads) > 1 else "1"
            return (f"{data['pid']} (synthetic TEST) " + " ".join(["0"] * 19 + [birth])).encode()
        return read(path, *args, **kwargs)

    monkeypatch.setattr(custody_mod.os, "listdir", ls)
    monkeypatch.setattr(custody_mod.os, "stat", info)
    monkeypatch.setattr(custody_mod, "bounded_read", raw)
    monkeypatch.setattr(runtime_gpu_mappings, "bounded_read", raw)

    @contextmanager
    def descriptors(path):
        yield iter(SimpleNamespace(name=n) for n in ls(path))

    monkeypatch.setattr(runtime_gpu_mappings, "_descriptor_entries", descriptors)
    return custody, data


@pytest.mark.parametrize("major", [195, 235, 500])
def test_foreign_gpu_fd_no_monitor_or_control_device_whitelist(census, major):
    custody, data = census
    data["major"] = major
    with pytest.raises(custody_mod.GPUKernelCustodyError):
        custody._foreign_fds({195, 235, 500}, None)


@pytest.mark.parametrize("pid", [700001, 700002])
def test_only_original_creator_daemon_fd_allowed_before_grant(census, pid):
    custody, data = census
    data["pid"] = pid
    custody._foreign_fds({195}, None)


@pytest.mark.parametrize("group", ["/managed/member", "/managed/member/child"])
def test_retained_member_fd_current_not_a_release_witness(census, group):
    custody, data = census
    data["group"] = group
    custody._foreign_fds({195}, "/managed/member")
    with pytest.raises(custody_mod.GPUKernelCustodyError):
        custody._foreign_fds({195}, None)


def test_sibling_prefix_is_not_member(census):
    custody, data = census
    data["group"] = "/managed/member-other"
    with pytest.raises(custody_mod.GPUKernelCustodyError):
        custody._foreign_fds({195}, "/managed/member")


def test_gpu_pid_reuse_not_a_current_positive(census):
    custody, data = census
    data.update(pid=700001, birth=True)
    with pytest.raises(runtime_gpu_mappings.GPUDeviceMappingsError):
        custody._foreign_fds({195}, None)


@pytest.mark.parametrize("error", [PermissionError(), OSError("TEST private credential")])
def test_unreadable_process_not_absence_or_current(census, error):
    custody, data = census
    data["error"] = error
    with pytest.raises(runtime_gpu_mappings.GPUDeviceMappingsError):
        custody._foreign_fds({195}, None)


def test_fd_closed_before_listing_is_no_return_or_settlement_result(census):
    custody, data = census
    data["closed"] = True
    assert custody._foreign_fds({195}, None) is None


@pytest.mark.parametrize("pid,allowed", [(700001, True), (700002, True), (700003, False)])
def test_metadata_reader_does_not_add_any_foreign_GPU_allowance(census, monkeypatch, pid, allowed):
    from gpu_platform_agent import runtime_host_metadata as metadata

    held, data = census
    data.update(pid=pid, closed=True)
    calls = []

    def observed(self):
        assert (pid, pid) in self.inventory and self.protected == {195}
        calls.append(pid)
        # Synthetic kernel row differs from fake proc's closed FD table.
        return {(pid, pid): metadata.Metadata((("8", 1, 2, 195, 255),), (), 1, 0)}

    monkeypatch.setattr(metadata.HostMetadataObservation, "collect", observed)
    if allowed:
        assert held._foreign_fds({195}, None) is None
    else:
        with pytest.raises(custody_mod.GPUKernelCustodyError):
            held._foreign_fds({195}, None)
    assert calls == [pid]


def test_one_original_process_table_cut_reused_for_all_its_TIDs(monkeypatch):
    from gpu_platform_agent import runtime_host_metadata as metadata

    synthetic_host_tables(monkeypatch)

    inventory = {(100, 100): (1, b"0::/TEST\n"), (100, 101): (1, b"0::/TEST\n")}
    monkeypatch.setattr(custody_mod, "host_task_inventory", lambda: inventory)
    monkeypatch.setattr(custody_mod, "original_infrastructure", lambda *_: None)
    monkeypatch.setattr(custody_mod, "device_mappings", lambda *_, **__: ([], 0))

    def read(path):
        if path.endswith("cgroup"):
            return b"0::/TEST\n"
        tid = int(path.split("/")[4])
        return str(tid).encode() + b" (TEST) " + b" ".join([b"0"] * 19 + [b"1"])

    monkeypatch.setattr(custody_mod, "bounded_read", read)
    calls = []

    def observed(self):
        assert self.inventory is inventory and self.protected == {195}
        calls.append(100)
        return {key: metadata.Metadata((), (), 2, 0) for key in inventory}

    monkeypatch.setattr(metadata.HostMetadataObservation, "collect", observed)
    owner = SimpleNamespace(
        creator_identity=SimpleNamespace(pid=200), daemon_identity=SimpleNamespace(pid=201)
    )
    assert custody_mod._foreign_fds(owner, object(), {195}, None) is None
    assert calls == [100]


@pytest.mark.parametrize("change", ["birth", "cgroup"])
def test_protected_holder_identity_is_rechecked_after_global_bookend(census, monkeypatch, change):
    from gpu_platform_agent import runtime_host_metadata as metadata

    held, data = census
    data.update(group="/managed/member")
    finish = metadata.HostMetadataObservation.finish

    def changed(self):
        finish(self)
        data.update(birth=True) if change == "birth" else data.update(group="/foreign")

    monkeypatch.setattr(metadata.HostMetadataObservation, "finish", changed)
    with pytest.raises(custody_mod.GPUKernelCustodyError):
        held._foreign_fds({195}, "/managed/member")


def test_constructor_does_not_adopt_incoming_paths_or_fixture_handles():
    with pytest.raises(
        custody_mod.GPUKernelCustodyError, match="^RuntimeGPUKernelCustodyRejected$"
    ):
        custody_mod.OriginalGPUKernelCustody(*([object()] * 6))


@pytest.mark.parametrize(
    "group",
    [
        "dedicated",
        "/system.slice",
        "/kubepods.slice",
        "/user.slice",
        "/system.slice/nvidia-persistenced.service",
        "other-boot",
    ],
)
def test_kernel_original_rejects_wide_or_foreign_parent_before_program_read(monkeypatch, group):
    # Explicit fake privileged handles, not actual root/cgroup authority. This
    # exercises the SAME production _original gate before any program read.
    scope = NodeScope(*(str(uuid4()) for _ in range(3)))
    dedicated = custody_mod.managed_parent(scope)
    if group == "dedicated":
        group = dedicated
    elif group == "other-boot":
        group = custody_mod.managed_parent(
            NodeScope(scope.cluster_uid, scope.node_uid, str(uuid4()))
        )
    namespaces = ((1, 1), (2, 2), (3, 3))
    init = SimpleNamespace(
        pid=1, parent_pid=0, uid=0, gid=0, boot_id=scope.boot_id, namespaces=namespaces
    )
    creator = SimpleNamespace(
        uid=0, gid=0, namespaces=namespaces, cgroup=group + "/controller.service"
    )
    owner = SimpleNamespace(
        scope=scope, creator=SimpleNamespace(inspect=lambda: creator), gpu_infrastructure=None
    )
    lease = SimpleNamespace(owner=owner, current=lambda: None)
    root_identity, parent_identity = SimpleNamespace(inode=1), SimpleNamespace(inode=2)
    root = SimpleNamespace(group="/", original=root_identity, inspect=lambda: root_identity, fd=4)
    parent = SimpleNamespace(group=group, original=parent_identity, inspect=lambda: parent_identity)
    policy = DeviceBoundaryPolicy((195, 235), len(group.split("/")) - 1, 2)
    program = ProgramPin(101, hashlib.sha1(policy.instructions).hexdigest()[:16], 1, 0, 168)
    calls = []
    kernel = BpfDeviceKernel()
    monkeypatch.setattr(kernel, "current", lambda *args: calls.append(args))
    monkeypatch.setattr(custody_mod.os, "getuid", lambda: 0)
    monkeypatch.setattr(custody_mod.os, "getgid", lambda: 0)
    value = object.__new__(custody_mod.OriginalGPUKernelCustody)
    value.lease, value.host_init = lease, SimpleNamespace(inspect=lambda: init)
    value.init_identity, value.root, value.parent = init, root, parent
    value.policy, value.program, value.kernel = policy, program, kernel
    value.original_link = value.link_pin = None
    value.pid, value.namespace = os.getpid(), os.stat("/proc/thread-self/ns/cgroup").st_ino
    value.pin = (
        lease,
        value.host_init,
        init,
        root,
        root_identity,
        parent,
        parent_identity,
        policy,
        program,
        kernel,
        value.original_link,
        value.pid,
        value.namespace,
    )
    if group == dedicated:
        value._original()
        assert len(calls) == 1
    else:
        with pytest.raises(custody_mod.GPUKernelCustodyError):
            value._original()
        assert not calls


@pytest.mark.parametrize("field", ["cluster_uid", "node_uid", "boot_id"])
def test_managed_parent_name_is_original_scope_bound(field):
    original = {field: str(uuid4()) for field in ("cluster_uid", "node_uid", "boot_id")}
    changed = original | {field: str(uuid4())}
    assert custody_mod.managed_parent(NodeScope(**original)) != custody_mod.managed_parent(
        NodeScope(**changed)
    )
