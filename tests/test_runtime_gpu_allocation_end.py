"""Concrete OS-reading functions with explicit synthetic proc/root/BPF fixtures.

No actual GPU/driver return or kernel custody acceptance is asserted.
"""

import hashlib
import os
import stat
from contextlib import contextmanager
from copy import deepcopy
from dataclasses import replace
from types import SimpleNamespace

import pytest
from gpu_platform_agent import runtime_gpu_allocation_end as end
from gpu_platform_agent import runtime_gpu_kernel_custody as custody_mod
from gpu_platform_agent import runtime_gpu_mappings
from gpu_platform_agent.cgroup_devices import BpfDeviceKernel, DevicePolicy, ProgramPin
from gpu_platform_agent.runtime_cri_peer import KernelProcessHandle, ShimIdentity
from gpu_platform_agent.runtime_gpu_deadline_kernel import (
    GPUAnchorSnapshot,
    GPUDeadlineAnchorCustody,
)
from gpu_platform_agent.runtime_sandbox_kernel import CgroupHandle, CgroupIdentity
from gpu_platform_evidence import digest
from runtime_host_census_fixture import synthetic_host_tables


@pytest.fixture
def proc(monkeypatch):
    synthetic_host_tables(monkeypatch)
    tasks = {
        (100, 100): {"group": "/managed/member", "fds": {}},
        (200, 200): {"group": "/foreign", "fds": {"4": None}},
    }
    controls = {"error": None, "reuse": False, "moving": False, "anchor_missing": False}
    stats = {}

    def ls(path):
        if controls["error"]:
            raise controls["error"]
        if path == "/proc":
            return sorted({str(pid) for pid, tid in tasks}) + ["self"]
        parts = path.split("/")
        pid = int(parts[2])
        if path.endswith("/map_files"):
            return list(next(t for (p, tid), t in tasks.items() if tid == pid).get("maps", {}))
        if path.endswith("/task"):
            return [str(tid) for p, tid in tasks if p == pid]
        key = "maps" if "/map_files" in path else "fds"
        return list(tasks[(pid, int(parts[4]))].get(key, {}))

    def read(path):
        parts = path.split("/")
        pid, tid = int(parts[2]), int(parts[4])
        key = pid, tid
        if "/fdinfo/" in path:
            return b"pos:\t0\nflags:\t02000002\nmnt_id:\t1\nino:\t2\n"
        if path.endswith("/cgroup"):
            group = tasks[key]["group"]
            if controls["moving"] and stats.get(key, 0) > 1:
                group += "/moved"
            return ("0::" + group + "\n").encode()
        stats[key] = stats.get(key, 0) + 1
        if controls["anchor_missing"] and pid == 100:
            raise FileNotFoundError()
        birth = 2 if controls["reuse"] and stats[key] > 1 else 1
        return (f"{tid} (TEST) " + " ".join(["0"] * 19 + [str(birth)])).encode()

    original_stat = os.stat

    def info(path, *args, **kwargs):
        if not str(path).startswith("/proc/"):
            return original_stat(path, *args, **kwargs)
        parts = path.split("/")
        if "/map_files/" in path:
            task = next(t for (p, tid), t in tasks.items() if tid == int(parts[2]))
            value = task["maps"][parts[-1]]
            return SimpleNamespace(
                st_mode=stat.S_IFREG if value is None else stat.S_IFCHR,
                st_rdev=os.makedev(value or 0, 0),
                st_dev=1,
                st_ino=2,
            )
        key = "maps" if "/map_files/" in path else "fds"
        value = tasks[(int(parts[2]), int(parts[4]))][key][parts[-1]]
        if value == "closed":
            raise FileNotFoundError()
        return SimpleNamespace(
            st_mode=stat.S_IFREG if value is None else stat.S_IFCHR,
            st_rdev=os.makedev(value or 0, 0),
            st_dev=1,
            st_ino=2,
        )

    monkeypatch.setattr(end.os, "listdir", ls)
    monkeypatch.setattr(end.os, "stat", info)
    monkeypatch.setattr(end, "bounded_read", read)
    monkeypatch.setattr(runtime_gpu_mappings, "bounded_read", read)

    @contextmanager
    def descriptors(path):
        yield iter(SimpleNamespace(name=n) for n in ls(path))

    monkeypatch.setattr(runtime_gpu_mappings, "_descriptor_entries", descriptors)
    return tasks, controls


def test_only_original_anchor_without_device_FDs_can_remain(proc):
    value = end.census({195}, "/managed/member", 100)
    assert value["tasks_examined"] == 2 and value["fds_examined"] == 1
    assert len(value["census_sha256"]) == 64
    assert "physical_release_verified" not in value


def test_proc_sweep_rejects_incomplete_member_inventory_after_fork_exit(proc, monkeypatch):
    """TEST: no disappearance may complete coverage of the late child."""
    tasks, _ = proc
    tasks[(200, 200)]["group"] = "/managed/member"
    original = end.os.listdir

    def fork_exit(path):
        if path == "/proc":
            names = original(path)
            del tasks[(200, 200)]
            tasks[(300, 300)] = {"group": "/managed/member/child", "fds": {"8": 195}}
            return names
        if path == "/proc/200/task":
            raise FileNotFoundError()
        return original(path)

    monkeypatch.setattr(end.os, "listdir", fork_exit)
    with pytest.raises(ValueError):
        end.census({195}, "/managed/member", 100)
    assert (300, 300) in tasks


@pytest.mark.parametrize(
    "group", ["/managed/member", "/managed/member/child", "/managed/member/container"]
)
def test_remaining_member_task_not_an_ended_allocation(proc, group):
    tasks, _ = proc
    tasks[(200, 200)]["group"] = group
    with pytest.raises(ValueError):
        end.census({195}, "/managed/member", 100)


@pytest.mark.parametrize("pid,tid", [(100, 100), (200, 200), (200, 201)])
@pytest.mark.parametrize("major", [195, 235, 500])
def test_even_original_anchor_or_thread_private_device_FD_denies_end(proc, pid, tid, major):
    tasks, _ = proc
    tasks.setdefault((pid, tid), {"group": "/foreign", "fds": {}})["fds"]["6"] = major
    with pytest.raises(ValueError):
        end.census({195, 235, 500}, "/managed/member", 100)


@pytest.mark.parametrize("fault", ["reuse", "moving", "anchor_missing"])
def test_missing_anchor_moving_task_or_PID_reuse_not_absence(proc, fault):
    _, controls = proc
    controls[fault] = True
    with pytest.raises(ValueError):
        end.census({195}, "/managed/member", 100)


@pytest.mark.parametrize("error", [PermissionError(), OSError("TEST secret")])
def test_unreadable_proc_is_not_empty(proc, error):
    _, controls = proc
    controls["error"] = error
    with pytest.raises(runtime_gpu_mappings.GPUDeviceMappingsError):
        end.census({195}, "/managed/member", 100)


def test_thread_in_member_rejected_even_if_process_leader_is_foreign(proc):
    tasks, _ = proc
    tasks[(200, 201)] = {"group": "/managed/member", "fds": {}}
    with pytest.raises(ValueError):
        end.census({195}, "/managed/member", 100)


@pytest.fixture
def kernel_end(tmp_path, monkeypatch):
    """Actual inspect_end method; all privileged handles/readbacks are TEST doubles."""
    group = "/system.slice/system-gpugpu" + "a" * 64 + ".slice/member.service"
    anchor = replace(
        ShimIdentity.inspect_kernel(os.getpid()), uid=0, gid=0, parent_pid=1, cgroup=group
    )
    identity = CgroupIdentity(1, 2, 0, 0, 0o40755)
    original = GPUAnchorSnapshot("a" * 64, "b" * 64, "1" * 32, anchor, identity)
    reader = SimpleNamespace(
        anchor_process=lambda _: {"pid": anchor.pid, "cgroup": group, "boot_id": anchor.boot_id}
    )
    held = object.__new__(GPUDeadlineAnchorCustody)
    held.original, held.reader, held.owner_pid = original, reader, os.getpid()
    held.policy = held._policy()
    held.anchor = object.__new__(KernelProcessHandle)
    held.anchor.inspect = lambda: anchor
    held.group = object.__new__(CgroupHandle)
    held.group.inspect = lambda: identity
    pin = ProgramPin(10, hashlib.sha1(DevicePolicy(()).instructions).hexdigest()[:16], 1, 0, 136)
    denied = {
        "exit_code": 0,
        "policy_sha256": DevicePolicy(()).sha256,
        "plan_sha256": "a" * 64,
        "program": pin.__dict__,
        "cgroup": {"device": 1, "inode": 2, "owner": 0, "mode": 0o40755},
    }
    boundary = {"TEST": "root boundary"}
    state = {
        "operations": {"device-deny": denied},
        "gpu_allocation_open": {"cgroup": denied["cgroup"]},
        "deadline_anchor": original.record(),
    }
    authority = SimpleNamespace(
        journal=SimpleNamespace(state=lambda: deepcopy(state)),
        gpu_deadline_kernel_custody=None,
        gpu_deadline_anchor_custody=held,
    )
    calls = []
    kernel = BpfDeviceKernel()
    monkeypatch.setattr(kernel, "current", lambda *args: calls.append("deny"))
    monkeypatch.setattr(kernel, "current_effective", lambda *args: calls.append("root"))
    device = SimpleNamespace(
        reader=reader,
        plan_sha256="a" * 64,
        path=str(tmp_path),
        _owned=lambda: calls.append("owned"),
        _group=lambda _: denied["cgroup"],
        kernel=kernel,
    )
    node = SimpleNamespace(
        device=device,
        handler=SimpleNamespace(
            authority=authority,
            native=SimpleNamespace(target=SimpleNamespace(sha256="b" * 64)),
            installer=SimpleNamespace(plan=SimpleNamespace(anchor_group=group)),
        ),
    )
    custody = object.__new__(custody_mod.OriginalGPUKernelCustody)
    custody._original = lambda: calls.append("original")
    custody.record = lambda: deepcopy(boundary)
    custody.lease = SimpleNamespace(_target=lambda _: None, owner=SimpleNamespace())
    monkeypatch.setattr(custody_mod, "original_infrastructure", lambda *_: None)  # TEST root
    from gpu_platform_agent import runtime_kernel_end

    monkeypatch.setattr(
        runtime_kernel_end, "anchor_only", lambda *_: calls.append("member")
    )  # TEST cgroup2 member port, not real host/authority.
    custody.root = SimpleNamespace(fd=0)
    custody.program = pin
    custody.kernel = kernel
    custody.policy = SimpleNamespace(protected_majors=(195,))
    monkeypatch.setattr(
        end,
        "census",
        lambda *_, **_kw: {
            "census_sha256": digest("TEST census"),
            "tasks_examined": 1,
            "fds_examined": 0,
        },
    )
    return custody, node, state, held, calls


def test_concrete_end_reader_rechecks_original_anchor_root_and_deny(kernel_end):
    custody, node, _, _, calls = kernel_end
    proof = custody.inspect_end(node)
    assert calls.count("root") == calls.count("deny") == 2
    assert calls.count("member") == 2
    assert proof["anchor_invocation"] == "1" * 32 and proof["boundary"] == {"TEST": "root boundary"}


def test_live_end_cannot_skip_original_member_population_guard(kernel_end, monkeypatch):
    from gpu_platform_agent import runtime_kernel_end

    custody, node, _, _, _ = kernel_end

    def populated(*_):
        raise ValueError("TEST late member descendant, not empty")

    monkeypatch.setattr(runtime_kernel_end, "anchor_only", populated, raising=False)
    with pytest.raises(custody_mod.GPUKernelCustodyError):
        custody.inspect_end(node)


@pytest.mark.parametrize("lost_at", [1, 2])
def test_live_end_member_guard_before_and_after_host_census(kernel_end, monkeypatch, lost_at):
    from gpu_platform_agent import runtime_kernel_end

    custody, node, _, _, calls = kernel_end
    reads = []

    def member(*_):
        reads.append(True)
        if len(reads) == lost_at:
            raise ValueError("TEST member populated before/after host sweep")

    monkeypatch.setattr(runtime_kernel_end, "anchor_only", member)
    with pytest.raises(custody_mod.GPUKernelCustodyError):
        custody.inspect_end(node)
    assert len(reads) == lost_at


@pytest.mark.parametrize(
    "fault",
    [
        "unknown-deny",
        "wide-policy",
        "wide-tag",
        "owner",
        "group",
        "missing-anchor",
        "anchor-pin",
        "foreign-anchor",
        "stopped-anchor",
        "root",
        "deny",
        "census",
    ],
)
def test_concrete_readback_losses_do_not_supply_original_end(kernel_end, monkeypatch, fault):
    custody, node, state, held, _ = kernel_end
    deny = state["operations"]["device-deny"]
    if fault == "unknown-deny":
        deny["exit_code"] = None
    elif fault == "wide-policy":
        deny["policy_sha256"] = "c" * 64
    elif fault == "wide-tag":
        deny["program"]["tag"] = "c" * 16
    elif fault == "owner":
        deny["program"]["owner"] = 1000
    elif fault == "group":
        deny["cgroup"]["inode"] += 1
        state["gpu_allocation_open"]["cgroup"] = {**deny["cgroup"], "inode": 2}
    elif fault == "missing-anchor":
        node.handler.authority.gpu_deadline_anchor_custody = None
    elif fault == "anchor-pin":
        held.policy = ()
    elif fault == "foreign-anchor":
        held.anchor.inspect = lambda: replace(
            held.original.anchor, start_ticks=held.original.anchor.start_ticks + 1
        )
    elif fault == "stopped-anchor":
        state["operations"]["deadline-stop-anchor"] = {}
    else:

        def fail(*_):
            raise OSError("TEST private credential")

        monkeypatch.setattr(
            custody.kernel, "current_effective" if fault == "root" else "current", fail
        ) if fault != "census" else monkeypatch.setattr(end, "census", fail)
    with pytest.raises(
        custody_mod.GPUKernelCustodyError, match="^RuntimeGPUKernelCustodyRejected$"
    ):
        custody.inspect_end(node)
