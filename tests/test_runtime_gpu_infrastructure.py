"""Explicit TEST kernel/PID1/Kubernetes positives, NOT actual GPU authority.

Concrete closed codecs, bytecode, HTTPS JSON and existing manager reader run;
only the separate local executable/pidfd test uses original real OS handles.
"""

import json
import os
import stat
import struct
import subprocess
import sys
import threading
from concurrent.futures import ThreadPoolExecutor
from copy import deepcopy
from dataclasses import asdict, replace
from pathlib import Path
from types import SimpleNamespace

import pytest
from gpu_platform_agent import runtime_gpu_allocation_end as end
from gpu_platform_agent import runtime_gpu_infrastructure as module
from gpu_platform_agent import systemd_private_manager as systemd
from gpu_platform_agent.cgroup_device_boundary import DeviceBoundaryPolicy
from gpu_platform_agent.cgroup_device_infrastructure import (
    InfrastructureDeviceBoundaryPolicy,
    boundary_from_record,
    boundary_record,
)
from gpu_platform_agent.kubernetes_http import KubernetesHTTPS
from gpu_platform_agent.runtime_creator_lease import OriginalDaemonCreator
from gpu_platform_agent.runtime_cri_peer import ShimIdentity
from gpu_platform_agent.runtime_sandbox_kernel import CgroupHandle, CgroupIdentity
from gpu_platform_evidence import canonical
from gpu_platform_evidence import runtime_gpu_infrastructure as contract
from gpu_platform_evidence.allocation_lifecycle import NodeScope
from test_runtime_gpu_allocation_end import proc as proc
from test_runtime_gpu_host_execution import declaration as declaration
from test_scoped_runtime_guard import target as target

SCOPE = dict(
    cluster_uid="11111111-1111-4111-8111-111111111111",
    node_uid="22222222-2222-4222-8222-222222222222",
    boot_id="33333333-3333-4333-8333-333333333333",
)


def declared():
    members = []
    for i, role in enumerate(sorted(contract.ROLES)):
        if role == "nvidia-persistenced":
            binding = dict(unit="nvidia-persistenced.service", invocation="a1" * 16)
            group = "/system.slice/nvidia-persistenced.service"
        else:
            pod = "44444444-4444-4444-8444-" + str(i + 1).zfill(12)
            container = str(i + 1) * 64
            binding = dict(
                namespace="gpu-operator",
                namespace_uid="55555555-5555-4555-8555-555555555555",
                pod_name=role + "-original",
                pod_uid=pod,
                container_name=role,
                container_id="containerd://" + container,
                image_id="registry.invalid/" + role + "@sha256:" + str(i + 1) * 64,
                daemonset_name=role,
                daemonset_uid="66666666-6666-4666-8666-" + str(i + 1).zfill(12),
            )
            group = (
                "/kubepods.slice/kubepods-besteffort.slice/kubepods-besteffort-pod"
                + pod.replace("-", "_")
                + ".slice/cri-containerd-"
                + container
                + ".scope"
            )
        members.append(
            dict(
                role=role,
                process=dict(
                    pid=200 + i,
                    parent_pid=1,
                    start_ticks=100 + i,
                    boot_id=SCOPE["boot_id"],
                    uid=110 if role == "nvidia-persistenced" else 0,
                    gid=110 if role == "nvidia-persistenced" else 0,
                    executable_sha256=str(i + 1) * 64,
                    cgroup=group,
                    namespaces=[[1, 2], [3, 4], [5, 6]],
                ),
                cgroup=dict(device=1, inode=2**40 + i + 50, owner=0, group=0, mode=0o40755),
                devices=[[195, 0], [195, 255]],
                binding=binding,
            )
        )
    return dict(profile=contract.PROFILE, scope=deepcopy(SCOPE), participants=members)


def policy(value=None):
    return InfrastructureDeviceBoundaryPolicy(
        (195, 235, 238), 2, 2**40 + 7, canonical(value or declared())
    )


def evaluate(rule, kind, major, minor, access, *, ancestor=0, cgroup=0, pid=0, tid=0):
    rows = list(struct.iter_unpack("=BBhi", rule.instructions))
    registers = [None] * 11
    context = {0: (access << 16) | kind, 4: major, 8: minor}
    calls = []
    index = 0
    for _ in range(len(rows) + 1):
        code, packed, offset, imm = rows[index]
        dst, src = packed & 15, packed >> 4
        if code == 0x61:
            registers[dst] = context[offset]
        elif code == 0x54:
            registers[dst] &= imm & 0xFFFFFFFF
        elif code in {0x74, 0x77}:
            registers[dst] >>= imm
        elif code == 0xB4:
            registers[dst] = imm & 0xFFFFFFFF
        elif code == 0xBF:
            registers[dst] = registers[src]
        elif code == 0x18:
            high = rows[index + 1]
            assert high[:3] == (0, 0, 0)
            registers[dst] = (imm & 0xFFFFFFFF) | ((high[3] & 0xFFFFFFFF) << 32)
            index += 1
        elif code == 0x85:
            assert packed == offset == 0
            calls.append(imm)
            registers[0] = {123: ancestor, 80: cgroup, 14: (pid << 32) | tid}[imm]
            registers[1:6] = [None] * 5
        elif code == 0x05:
            index += offset
        elif code in {0x15, 0x55, 0x25, 0x1D, 0x5D}:
            other = registers[src] if code in {0x1D, 0x5D} else imm & 0xFFFFFFFF
            match = (
                registers[dst] > other
                if code == 0x25
                else (registers[dst] == other) == (code in {0x15, 0x1D})
            )
            if match:
                index += offset
        else:
            assert code == 0x95 and registers[0] in {0, 1}
            return registers[0], calls
        index += 1
    pytest.fail("unbounded code")


@pytest.mark.parametrize("kind", [0, 1, 2, 3])
@pytest.mark.parametrize("access", [0, 1, 2, 4, 6, 7, 8, 65535])
def test_kernel_exact_original_cgroup_TGID_explicit_minor_and_no_infrastructure_mknod(kind, access):
    rule = policy()
    for m in rule.infrastructure["participants"]:
        for major, minor in m["devices"] + [[195, 1], [235, 0], [238, 1]]:
            for cg, pid in [
                (m["cgroup"]["inode"], m["process"]["pid"]),
                (m["cgroup"]["inode"] & 0xFFFFFFFF, m["process"]["pid"]),
                (m["cgroup"]["inode"], m["process"]["pid"] + 10),
                (m["cgroup"]["inode"] + 1, m["process"]["pid"]),
            ]:
                got, _ = evaluate(
                    rule, kind, major, minor, access, cgroup=cg, pid=pid, tid=pid + 123
                )
                permitted = (
                    cg == m["cgroup"]["inode"]
                    and pid == m["process"]["pid"]
                    and [major, minor] in m["devices"]
                )
                assert got == int(kind == 1 or kind == 2 and access in {2, 4, 6} and permitted)


def test_original_parent_non_GPU_devices_and_old_policy_bytes_unchanged():
    rule = policy()
    for access in range(1, 8):
        assert evaluate(rule, 2, 195, 50, access, ancestor=rule.ancestor_id) == (1, [123])
    for major in (0, 1, 5, 8, 136, 194, 239):
        assert evaluate(rule, 2, major, 255, 6) == (1, [])
    old = DeviceBoundaryPolicy((195, 235), 2, 2**40 + 7)
    assert boundary_from_record(boundary_record(old)) == old
    assert boundary_from_record(boundary_record(old)).instructions == old.instructions
    assert boundary_from_record(rule.record()) == rule
    assert rule.sha256 != old.sha256
    maximum = declared()
    for m in maximum["participants"]:
        m["devices"] = [[195, i] for i in range(16)]
    assert len(policy(maximum).instructions) <= 4096
    assert "infrastructure_raw" not in rule.record()


def test_helper_UAPI_numbers(tmp_path):
    binary = tmp_path / "helpers"
    subprocess.run(
        ["cc", "-Wall", "-Werror", "-x", "c", "-", "-o", str(binary)],
        input=b'#include <linux/bpf.h>\n#include <stdio.h>\nint main(void){printf("%d %d %d\\n",BPF_FUNC_get_current_pid_tgid,BPF_FUNC_get_current_cgroup_id,BPF_FUNC_get_current_ancestor_cgroup_id);}\n',
        capture_output=True,
        check=True,
    )
    assert subprocess.run([str(binary)], capture_output=True, check=True).stdout == b"14 80 123\n"


@pytest.mark.parametrize(
    "field,value",
    [
        ("role", "root-monitor"),
        ("process.pid", True),
        ("process.parent_pid", 0),
        ("process.start_ticks", 0),
        ("process.boot_id", SCOPE["node_uid"]),
        ("process.uid", True),
        ("process.executable_sha256", ""),
        ("process.cgroup", "/foreign"),
        ("process.namespaces", [[1, 2]]),
        ("cgroup.owner", 1000),
        ("cgroup.mode", 0o40777),
        ("cgroup.inode", 1),
        ("devices", [[195, 0], [195, 0]]),
        ("devices", [[5, 0]]),
        ("devices", [[195, True]]),
        ("devices", []),
        ("binding.container_id", "containerd://" + "f" * 64),
        ("binding.image_id", "tag:latest"),
        ("binding.pod_uid", SCOPE["node_uid"]),
        ("binding.daemonset_uid", "bad"),
        ("binding.callback", "module.provider"),
    ],
)
def test_declaration_no_names_PID_root_or_callback_trust(field, value):
    raw = declared()
    selected = raw["participants"][0]
    pieces = field.split(".")
    for piece in pieces[:-1]:
        selected = selected[piece]
    selected[pieces[-1]] = value
    with pytest.raises(ValueError):
        contract.declaration(raw)


@pytest.mark.parametrize(
    "fault",
    [
        "empty",
        "reversed",
        "duplicated",
        "scope",
        "parent",
        "unprotected",
        "bytes",
        "extra",
        "invocation",
    ],
)
def test_closed_canonical_policy_no_implicit_future_minors_or_scope(fault):
    raw = declared()
    if fault == "empty":
        raw["participants"] = []
    elif fault == "reversed":
        raw["participants"].reverse()
    elif fault == "duplicated":
        raw["participants"].append(deepcopy(raw["participants"][0]))
    elif fault == "scope":
        raw["scope"]["boot_id"] = SCOPE["node_uid"]
    elif fault == "parent":
        raw["participants"][0]["cgroup"]["inode"] = 2**40 + 7
    elif fault == "unprotected":
        raw["participants"][0]["devices"] = [[500, 0]]
    elif fault == "extra":
        raw["authority"] = True
    elif fault == "invocation":
        raw["participants"][-1]["binding"]["invocation"] = ""
    with pytest.raises(ValueError):
        InfrastructureDeviceBoundaryPolicy(
            (195, 235, 238),
            2,
            2**40 + 7,
            json.dumps(raw).encode() if fault == "bytes" else canonical(raw),
        )


@pytest.fixture
def original(monkeypatch):
    """TEST privileged handles only; actual concrete KHTTPS and PID1 read codecs."""
    raw = declared()
    owner = object.__new__(OriginalDaemonCreator)
    owner.scope = NodeScope(**SCOPE)
    owner.creator_identity = SimpleNamespace(pid=700001, namespaces=((1, 2), (3, 4), (5, 6)))
    owner.daemon_identity = SimpleNamespace(pid=700002)
    owner.gpu_infrastructure = owner.gpu_boundary_installer = None
    owner.metadata = threading.RLock()
    state = dict(
        live=True,
        peer=True,
        owner=True,
        processes={},
        groups={},
        calls=[],
        hook=lambda: None,
        closed=[],
    )

    def check_owner():
        module.check(state["owner"])

    owner.current = check_owner

    def process_init(self, identity):
        self.original = identity
        state["processes"][identity.pid] = identity

    def inspect(self):
        module.check(state["live"])
        return state["processes"][self.original.pid]

    monkeypatch.setattr(module.InfrastructureKernelProcessHandle, "__init__", process_init)
    monkeypatch.setattr(module.InfrastructureKernelProcessHandle, "inspect", inspect)
    monkeypatch.setattr(
        module.InfrastructureKernelProcessHandle,
        "close",
        lambda s: state["closed"].append(("process", s.original.pid)),
    )

    def group_init(self, path, identity):
        self.group, self.original = path, identity
        state["groups"][path] = identity

    monkeypatch.setattr(CgroupHandle, "__init__", group_init)
    monkeypatch.setattr(CgroupHandle, "inspect", lambda s: state["groups"][s.group])
    monkeypatch.setattr(CgroupHandle, "close", lambda s: state["closed"].append(("group", s.group)))
    monkeypatch.setattr(module, "thread_namespaces", lambda: owner.creator_identity.namespaces)
    monkeypatch.setattr(systemd, "thread_namespaces", lambda: owner.creator_identity.namespaces)
    manager = object.__new__(systemd.PrivateSystemdManager)
    manager.policy = SimpleNamespace(
        original=SimpleNamespace(
            pid=1, boot_id=SCOPE["boot_id"], namespaces=owner.creator_identity.namespaces
        )
    )
    manager.owner_pid = os.getpid()
    manager.host, manager.recovery = True, False
    manager.lock = threading.Lock()
    manager.paths = {}
    manager._current = lambda: module.check(state["peer"])
    manager.close = lambda: state["closed"].append(("manager", 1))
    persist = raw["participants"][-1]
    state["unit"] = dict(
        Id=persist["binding"]["unit"],
        InvocationID=list(bytes.fromhex(persist["binding"]["invocation"])),
        ActiveState="active",
        SubState="running",
        MainPID=persist["process"]["pid"],
        ControlGroup=persist["process"]["cgroup"],
    )

    class Bus:
        def call(self, path, iface, method, args, signature, *, variant):
            state["calls"].append(("systemd", method, deepcopy(args)))
            state["hook"]()
            value = (
                ["/org/freedesktop/systemd1/unit/nvidia_2dpersistenced_2eservice"]
                if method == "GetUnit"
                else deepcopy(state["unit"][args[1]])
            )
            return canonical(dict(type=signature, data=value))

    manager.bus = Bus()
    responses = {
        "/api/v1/namespaces/kube-system": dict(metadata=dict(uid=SCOPE["cluster_uid"])),
        "/api/v1/nodes/original": dict(
            metadata=dict(name="original", uid=SCOPE["node_uid"]),
            status=dict(nodeInfo=dict(bootID=SCOPE["boot_id"])),
        ),
    }
    for member in raw["participants"][:-1]:
        b = member["binding"]
        responses["/api/v1/namespaces/" + b["namespace"]] = dict(
            metadata=dict(uid=b["namespace_uid"])
        )
        responses["/api/v1/namespaces/" + b["namespace"] + "/pods/" + b["pod_name"]] = dict(
            metadata=dict(
                uid=b["pod_uid"],
                ownerReferences=[
                    dict(
                        controller=True,
                        kind="DaemonSet",
                        name=b["daemonset_name"],
                        uid=b["daemonset_uid"],
                    )
                ],
            ),
            spec=dict(nodeName="original"),
            status=dict(
                containerStatuses=[
                    dict(
                        name=b["container_name"],
                        ready=True,
                        containerID=b["container_id"],
                        imageID=b["image_id"],
                        state=dict(running={}),
                    )
                ]
            ),
        )
        responses[
            "/apis/apps/v1/namespaces/" + b["namespace"] + "/daemonsets/" + b["daemonset_name"]
        ] = dict(metadata=dict(uid=b["daemonset_uid"]))

    class Response:
        status = 200

        def __init__(self, value):
            self.value = value

        def __enter__(self):
            return self

        def __exit__(self, *_):
            pass

        def read(self, maximum):
            return canonical(self.value)[:maximum]

    class HTTP:
        def open(self, request, *, timeout):
            module.check(timeout == 5 and request.method == "GET")
            path = request.full_url.removeprefix("https://original.invalid")
            state["calls"].append(("kubernetes", "GET", path))
            value = deepcopy(responses[path])
            state["hook"]()
            return Response(value)

    kube = object.__new__(KubernetesHTTPS)
    kube.config = dict(
        server="https://original.invalid",
        token_file="/TEST/token",
        ca_sha256="a" * 64,
        ca_file="/TEST/ca",
    )
    kube.http = HTTP()
    monkeypatch.setattr(
        "gpu_platform_agent.kubernetes_http.read_private_token", lambda _: "TEST-token"
    )
    held = module.OriginalGPUInfrastructure(
        owner, raw, kubernetes=kube, manager=manager, node_name="original"
    )
    yield SimpleNamespace(
        held=held,
        owner=owner,
        raw=raw,
        state=state,
        responses=responses,
        kube=kube,
        manager=manager,
    )
    held.close()


def test_same_original_service_nonroot_persistence_process_and_32_readers(original):
    s = original
    with ThreadPoolExecutor(max_workers=8) as pool:
        assert list(pool.map(lambda _: s.held.current(), range(32))) == [s.raw] * 32
    rule = s.held.policy((195, 235, 238), 2**40 + 7)
    assert module.original_infrastructure(s.owner, rule) is s.held
    assert s.held.current()["participants"][-1]["process"]["uid"] == 110
    assert all(method in {"GetUnit", "Get", "GET"} for _, method, _ in s.state["calls"])
    assert "physical_release_verified" not in s.held.current()
    detached = s.held.declaration()
    detached["participants"].clear()
    assert s.held.current() == s.raw
    with pytest.raises(module.GPUInfrastructureError):
        module.original_infrastructure(s.owner, DeviceBoundaryPolicy((195,), 2, 7))


@pytest.mark.parametrize(
    "fault",
    [
        "owner",
        "process",
        "group",
        "exit",
        "peer",
        "cluster",
        "boot",
        "node",
        "pod",
        "pod-delete",
        "node-placement",
        "namespace",
        "daemonset",
        "ownerref",
        "container",
        "image",
        "ready",
        "state",
        "invocation",
        "mainpid",
        "service-cgroup",
        "inactive",
        "transport",
        "config",
        "callback",
        "unitcallback",
        "owner-slot",
        "raw",
        "fork",
    ],
)
def test_current_loss_or_restart_never_replaces_original_participant(original, monkeypatch, fault):
    s = original
    member = s.raw["participants"][0]
    b, p = member["binding"], member["process"]
    pod = s.responses["/api/v1/namespaces/" + b["namespace"] + "/pods/" + b["pod_name"]]
    container = pod["status"]["containerStatuses"][0]
    if fault == "owner":
        s.state["owner"] = False
    elif fault == "process":
        s.state["processes"][p["pid"]] = replace(
            module.process_identity(p), start_ticks=p["start_ticks"] + 1
        )
    elif fault == "group":
        s.state["groups"][p["cgroup"]] = replace(CgroupIdentity(**member["cgroup"]), inode=1)
    elif fault == "exit":
        s.state["live"] = False
    elif fault == "peer":
        s.state["peer"] = False
    elif fault == "cluster":
        s.responses["/api/v1/namespaces/kube-system"]["metadata"]["uid"] = SCOPE["node_uid"]
    elif fault in {"boot", "node"}:
        n = s.responses["/api/v1/nodes/original"]
        if fault == "boot":
            n["status"]["nodeInfo"]["bootID"] = SCOPE["cluster_uid"]
        else:
            n["metadata"]["uid"] = SCOPE["cluster_uid"]
    elif fault == "pod":
        pod["metadata"]["uid"] = SCOPE["node_uid"]
    elif fault == "pod-delete":
        pod["metadata"]["deletionTimestamp"] = "TEST"
    elif fault == "node-placement":
        pod["spec"]["nodeName"] = "foreign"
    elif fault == "namespace":
        s.responses["/api/v1/namespaces/" + b["namespace"]]["metadata"]["uid"] = SCOPE["node_uid"]
    elif fault == "daemonset":
        s.responses[
            "/apis/apps/v1/namespaces/" + b["namespace"] + "/daemonsets/" + b["daemonset_name"]
        ]["metadata"]["uid"] = SCOPE["node_uid"]
    elif fault == "ownerref":
        pod["metadata"]["ownerReferences"][0]["uid"] = SCOPE["node_uid"]
    elif fault in {"container", "image", "ready", "state"}:
        container[
            {"container": "containerID", "image": "imageID", "ready": "ready", "state": "state"}[
                fault
            ]
        ] = {
            "container": "containerd://" + "f" * 64,
            "image": "tag:latest",
            "ready": False,
            "state": dict(terminated={}),
        }[fault]
    elif fault in {"invocation", "mainpid", "service-cgroup", "inactive"}:
        s.state["unit"][
            {
                "invocation": "InvocationID",
                "mainpid": "MainPID",
                "service-cgroup": "ControlGroup",
                "inactive": "ActiveState",
            }[fault]
        ] = {
            "invocation": [1] * 16,
            "mainpid": 999,
            "service-cgroup": "/foreign",
            "inactive": "inactive",
        }[fault]
    elif fault == "transport":
        s.kube.http = object()
    elif fault == "config":
        s.kube.config["server"] = "https://foreign.invalid"
    elif fault == "callback":
        s.kube.request = lambda *_: dict(authority=True)
    elif fault == "unitcallback":
        s.manager.gpu_infrastructure_unit = lambda: dict(authority=True)
    elif fault == "owner-slot":
        s.owner.gpu_infrastructure = None
    elif fault == "raw":
        s.held.raw = canonical(declared() | dict(authority=True))
    elif fault == "fork":
        monkeypatch.setattr(module.os, "getpid", lambda: s.held.pid + 1)
    with pytest.raises(module.GPUInfrastructureError, match="^OriginalGPUInfrastructureRejected$"):
        s.held.current()
    assert s.held.handles[0][1].original == module.process_identity(p)


@pytest.mark.parametrize("loss", ["owner", "peer", "process"])
def test_identity_loss_after_remote_IO_is_not_positive(original, loss):
    s = original

    def drift():
        if loss == "process":
            s.state["live"] = False
        else:
            s.state[loss] = False

    s.state["hook"] = drift
    with pytest.raises(module.GPUInfrastructureError):
        s.held.current()


def test_closed_original_handles_latch_owner_and_do_not_stop_services(original):
    s = original
    calls = len(s.state["calls"])
    s.held.close()
    assert s.owner.gpu_infrastructure is s.held and len(s.state["calls"]) == calls
    assert len(s.state["closed"]) == 6
    with pytest.raises(module.GPUInfrastructureError):
        s.held.current()
    with pytest.raises(module.GPUInfrastructureError):
        module.OriginalGPUInfrastructure(
            s.owner, s.raw, kubernetes=s.kube, manager=s.manager, node_name="original"
        )


@pytest.mark.parametrize("failed_handle", range(6))
@pytest.mark.parametrize("failure_type", [OSError, KeyboardInterrupt])
def test_one_close_failure_attempts_all_original_readonly_handles_once(
    original, failed_handle, failure_type
):
    s = original
    handles = [held for _, process, group in s.held.handles for held in (group, process)]
    attempted = []
    failure = failure_type("TEST read-only FD close rejected")
    for index, held in enumerate(handles):

        def close(index=index):
            attempted.append(index)
            if index == failed_handle:
                raise failure

        held.close = close
    calls = len(s.state["calls"])
    with pytest.raises(failure_type) as error:
        s.held.close()
    assert error.value is failure and attempted == list(range(6))
    assert s.held.closed and s.owner.gpu_infrastructure is s.held
    assert len(s.state["calls"]) == calls
    s.held.close()
    assert attempted == list(range(6))
    with pytest.raises(module.GPUInfrastructureError):
        s.held.current()


def test_constructor_failure_with_handle_close_failure_keeps_domain_rejection(original):
    s = original
    s.held.close()
    s.owner.gpu_infrastructure = None  # TEST fresh constructor, not production rebinding.
    process_close = module.InfrastructureKernelProcessHandle.close
    attempted = []

    def close(self):
        attempted.append(self.original.pid)
        process_close(self)
        if len(attempted) == 1:
            raise OSError("TEST partial cleanup failed")

    with pytest.MonkeyPatch.context() as patch:
        patch.setattr(module.InfrastructureKernelProcessHandle, "close", close)
        s.state["hook"] = lambda: s.state.update(owner=False)
        with pytest.raises(
            module.GPUInfrastructureError, match="^OriginalGPUInfrastructureRejected$"
        ):
            module.OriginalGPUInfrastructure(
                s.owner, s.raw, kubernetes=s.kube, manager=s.manager, node_name="original"
            )
    assert len(attempted) == 3


@pytest.mark.parametrize("change", ["pid", "group", "major", "minor", "birth", "inode"])
def test_exact_FD_disposition_not_PID_name_or_root_whitelist(original, change):
    s = original
    m = s.raw["participants"][0]
    pid, group = m["process"]["pid"], m["process"]["cgroup"]
    assert s.held.permits_FD(pid, pid + 1, group, 195, 0)
    major, minor = 195, 0
    if change == "pid":
        pid += 100
    elif change == "group":
        group += "/child"
    elif change == "major":
        major = 235
    elif change == "minor":
        minor = 1
    elif change == "birth":
        s.state["processes"][pid] = replace(module.process_identity(m["process"]), start_ticks=999)
    elif change == "inode":
        s.state["groups"][group] = replace(CgroupIdentity(**m["cgroup"]), inode=777)
    if change in {"group", "birth", "inode"}:
        with pytest.raises(module.GPUInfrastructureError):
            s.held.permits_FD(pid, pid + 1, group, major, minor)
    else:
        assert s.held.permits_FD(pid, pid + 1, group, major, minor) is False


def test_thread_private_FD_census_same_live_contract_not_physical_return(original, proc):
    s = original
    tasks, _ = proc
    m = s.raw["participants"][0]
    tasks[(200, 200)] = {"group": m["process"]["cgroup"], "fds": {"4": 195}}
    tasks[(200, 201)] = {"group": m["process"]["cgroup"], "fds": {"7": 195}}
    proof = end.census({195, 235, 238}, "/managed/member", 100, infrastructure=s.held)
    assert proof["tasks_examined"] == 3 and proof["fds_examined"] == 2
    assert set(proof) == {"census_sha256", "tasks_examined", "fds_examined"}
    tasks[(999, 999)] = {"group": m["process"]["cgroup"], "fds": {"8": 195}}
    with pytest.raises(ValueError):
        end.census({195, 235, 238}, "/managed/member", 100, infrastructure=s.held)


def test_member_device_FD_never_exempt_even_with_infrastructure(original, proc):
    s = original
    tasks, _ = proc
    tasks[(100, 100)]["fds"]["4"] = 195
    with pytest.raises(ValueError):
        end.census({195, 235, 238}, "/managed/member", 100, infrastructure=s.held)


def test_new_admission_also_checks_thread_private_foreign_FD(original, proc, monkeypatch):
    from gpu_platform_agent import runtime_gpu_kernel_custody as custody
    from gpu_platform_agent import runtime_task_file_census as metadata
    from gpu_platform_agent.runtime_gpu_kernel_custody import OriginalGPUKernelCustody

    s = original
    monkeypatch.setattr(custody, "bounded_read", end.bounded_read)  # SAME synthetic /proc
    seen = []

    def TEST_process_cut(process, inventory, protected, *, remaining):
        # Explicit synthetic metadata port; never load a real observer for
        # this fixture's fake process/cgroup/manager/Kubernetes declarations.
        pid = process.original.pid
        seen.append(pid)
        return {
            tid: custody.device_descriptors(p, tid, protected, remaining=remaining)
            for p, tid in inventory
            if p == pid
        }

    monkeypatch.setattr(metadata, "process_descriptors", TEST_process_cut)
    tasks, _ = proc
    m = s.raw["participants"][0]
    tasks[(200, 200)] = {"group": m["process"]["cgroup"], "fds": {}}
    tasks[(200, 201)] = {"group": m["process"]["cgroup"], "fds": {"7": 195}}
    held = object.__new__(OriginalGPUKernelCustody)
    held.lease = SimpleNamespace(owner=s.owner)
    held.policy = s.held.policy((195, 235, 238), 2**40 + 7)
    assert held._foreign_fds({195, 235, 238}, None) is None
    assert seen == [200]
    tasks[(999, 999)] = {"group": "/foreign", "fds": {}}
    tasks[(999, 998)] = {"group": "/foreign", "fds": {"8": 195}}
    with pytest.raises(ValueError):
        held._foreign_fds({195, 235, 238}, None)


@pytest.mark.parametrize("failure", [None, "final-current", "count-overflow"])
def test_one_census_alias_dedup_keeps_final_current_and_global_descriptor_bound(
    original, proc, monkeypatch, failure
):
    from gpu_platform_agent import runtime_gpu_kernel_custody as custody
    from gpu_platform_agent import runtime_task_file_census as metadata

    s = original
    tasks, _ = proc
    participant = s.raw["participants"][0]
    for tid in (200, 201, 202):
        tasks[(200, tid)] = {"group": participant["process"]["cgroup"], "fds": {"4": 195, "5": 195}}
    monkeypatch.setattr(custody, "bounded_read", end.bounded_read)
    old = module.OriginalGPUInfrastructure.permits_FD
    checks = []
    currents = []

    def permits(self, *args):
        checks.append(args)
        return old(self, *args)

    monkeypatch.setattr(module.OriginalGPUInfrastructure, "permits_FD", permits)
    current = custody.original_infrastructure

    def original_current(*args):
        currents.append(1)
        if failure == "final-current" and len(currents) == 2:
            raise ValueError("TEST revoked")
        return current(*args)

    monkeypatch.setattr(custody, "original_infrastructure", original_current)

    def cut(process, inventory, protected, *, remaining):
        return {
            tid: (
                custody.device_descriptors(p, tid, protected, remaining=remaining)[0],
                1048576 if failure == "count-overflow" else 2,
            )
            for p, tid in inventory
            if p == process.original.pid
        }

    monkeypatch.setattr(metadata, "process_descriptors", cut)
    policy = s.held.policy((195, 235, 238), 2**40 + 7)
    if failure:
        with pytest.raises(ValueError):
            custody._foreign_fds(s.owner, policy, {195, 235, 238}, None)
    else:
        custody._foreign_fds(s.owner, policy, {195, 235, 238}, None)
        assert len(checks) == 1 and len(currents) == 2


@pytest.mark.parametrize("point", ["final", "namespace", "unit-path"])
def test_original_fixed_service_reader_closes_on_readback_or_namespace_loss(
    original, monkeypatch, point
):
    s = original
    if point == "namespace":
        s.state["hook"] = lambda: monkeypatch.setattr(
            systemd, "thread_namespaces", lambda: ((7, 8), (3, 4), (5, 6))
        )
    elif point == "unit-path":
        s.manager.paths["nvidia-persistenced.service"] = "/org/freedesktop/systemd1/unit/foreign"
    else:
        s.state["hook"] = lambda: s.state.update(peer=False)
    with pytest.raises(systemd.PrivateManagerError):
        s.manager.gpu_infrastructure_unit()
    assert ("manager", 1) in s.state["closed"]


@pytest.fixture
def root_owned_python_child():
    """Root-owned ELF, not a root process, host participant or GPU authority.

    A --copies venv owns its Python ELF as the test user. Use the real base
    runtime instead; never project st_uid or weaken the product's root check.
    """
    executable = (
        Path(sys.base_prefix) / "bin" / (f"python{sys.version_info.major}.{sys.version_info.minor}")
    )
    info = executable.stat()
    assert stat.S_ISREG(info.st_mode) and info.st_uid == 0
    assert info.st_mode & 0o111 and not info.st_mode & 0o6022
    child = subprocess.Popen(
        [
            str(executable),
            "-I",
            "-B",
            "-c",
            "import sys;print('ready',flush=True);sys.stdin.buffer.read()",
        ],
        stdin=subprocess.PIPE,
        stdout=subprocess.PIPE,
    )
    try:
        assert child.stdout.readline() == b"ready\n"
        assert ShimIdentity.inspect_kernel(child.pid).uid == os.getuid()
        yield child
    finally:
        if not child.stdin.closed:
            child.stdin.close()
        child.wait(timeout=5)
        child.stdout.close()


def test_actual_local_cached_executable_rejects_FD_identity_drift(
    monkeypatch, root_owned_python_child
):
    identity = ShimIdentity.inspect_kernel(root_owned_python_child.pid)
    pinned = module._InfrastructureExecutable(identity)
    try:
        fd = os.open(f"/proc/{root_owned_python_child.pid}/exe", os.O_RDONLY | os.O_CLOEXEC)
        try:
            assert pinned.current(fd, identity.pid) == identity.executable_sha256
            original_fstat = os.fstat

            def changed(number):
                info = original_fstat(number)
                if number != fd:
                    return info
                values = {
                    name: getattr(info, name)
                    for name in (
                        "st_dev",
                        "st_ino",
                        "st_uid",
                        "st_gid",
                        "st_mode",
                        "st_nlink",
                        "st_size",
                        "st_mtime_ns",
                        "st_ctime_ns",
                    )
                }
                values["st_ctime_ns"] += 1
                return SimpleNamespace(**values)

            monkeypatch.setattr(module.os, "fstat", changed)
            with pytest.raises(module.GPUInfrastructureError):
                pinned.current(fd, identity.pid)
        finally:
            os.close(fd)
    finally:
        pinned.close()


def test_explicit_v2_host_inputs_same_scope_and_no_legacy_silent_exception(declaration):
    from gpu_platform_agent.runtime_gpu_host_execution import INFRASTRUCTURE_PROFILE, inputs

    raw = declared()
    scope = asdict(
        module.NodeScope(
            declaration["binding"]["cluster_uid"],
            declaration["allocation_plan"]["node_uid"],
            declaration["allocation_plan"]["boot_id"],
        )
    )
    raw["scope"] = scope
    for m in raw["participants"]:
        m["process"]["boot_id"] = scope["boot_id"]
    v = deepcopy(declaration)
    v["profile"], v["infrastructure"] = INFRASTRUCTURE_PROFILE, raw
    assert inputs(v)["infrastructure"] == raw
    v["profile"] = declaration["profile"]
    with pytest.raises(ValueError):
        inputs(v)


def test_actual_local_original_executable_and_pidfd_not_host_GPU_custody(
    root_owned_python_child,
):
    child = root_owned_python_child
    held = None
    try:
        identity = ShimIdentity.inspect_kernel(child.pid)
        held = module.InfrastructureKernelProcessHandle(identity)
        for _ in range(5):
            assert held.inspect() == identity
        fd = os.open("/dev/null", os.O_RDONLY)
        try:
            with pytest.raises(module.GPUInfrastructureError):
                held.executable.current(fd, child.pid)
        finally:
            os.close(fd)
        child.stdin.close()
        child.wait(timeout=5)
        with pytest.raises(ValueError):
            held.inspect()
    finally:
        if held is not None:
            held.close()
