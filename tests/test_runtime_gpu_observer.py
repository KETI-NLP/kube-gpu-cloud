"""Original pidfd/S1/child custody; root, placement, proc/device ports are TEST.

No actual root attach/device access/physical return/central settlement claim.
"""

import os
import stat
from contextlib import contextmanager
from dataclasses import replace
from types import SimpleNamespace

import pytest
from gpu_platform_agent import runtime_gpu_mappings as module
from gpu_platform_agent.runtime_gpu_host_plan import identity
from test_runtime_gpu_host_runtime import case as case
from test_runtime_gpu_host_runtime import codec as codec
from test_runtime_gpu_host_runtime import daemon_elf as daemon_elf
from test_runtime_gpu_host_runtime import host as host
from test_runtime_gpu_host_runtime import installed as installed
from test_runtime_gpu_host_runtime import startup as startup
from test_runtime_gpu_host_runtime import target as target
from test_runtime_gpu_infrastructure import declared


def test_existing_pre_pin_placement_same_observer_after_worker_restart_no_new_effect(startup):
    s = startup
    owner = s.session.start(**s.inputs)
    admission = owner.gpu_host_admission
    original_head = s.host.journal.host_status()["event_head"]
    starts = list(s.host.controls["starts"])
    for _ in range(3):
        admission.observer_current()
    assert owner.creator_identity.cgroup == s.host.plan.group("creator")
    assert owner.daemon_identity.cgroup == owner.creator_identity.cgroup
    assert [row[0] for row in starts] == ["parent", "creator"]
    assert s.host.controls["starts"] == starts
    assert s.host.journal.host_status()["event_head"] == original_head
    assert not owner.gpu_claims and owner.gpu_boundary_installer is None


@pytest.mark.parametrize("change", ["creator", "daemon", "admission", "closed", "invocation"])
def test_observer_current_cannot_adopt_move_restart_or_reopen_original(startup, change):
    s = startup
    owner = s.session.start(**s.inputs)
    admission = owner.gpu_host_admission
    if change in {"creator", "daemon"}:
        name = change + "_identity"
        setattr(owner, name, replace(getattr(owner, name), cgroup="/foreign"))
    elif change == "admission":
        owner.gpu_host_admission = object()
    elif change == "closed":
        owner.close()
    else:
        s.host.controls["controller"] = replace(
            s.host.controls["controller"], start_ticks=owner.creator_identity.start_ticks + 1
        )
    starts = list(s.host.controls["starts"])
    with pytest.raises(ValueError):
        admission.observer_current()
    assert s.host.controls["starts"] == starts
    assert not owner.gpu_claims


@pytest.fixture
def idle(monkeypatch):
    # TEST proc identity, not capture of a foreign or sandbox PID namespace.
    original = replace(identity(declared()["participants"][0]["process"]), pid=os.getpid())
    pid = original.pid
    state = {"tasks": [str(pid), str(pid + 1)], "calls": 0, "fault": None, "maps": []}
    base = f"/proc/{pid}/task"

    def listing(path):
        if path == base:
            state["calls"] += 1
            if state["fault"] == "task-race" and state["calls"] > 1:
                return [str(pid)]
            return state["tasks"][:]
        assert path.startswith(base + "/") and path.endswith("/fd")
        if state["fault"] == "unreadable":
            raise PermissionError("TEST no sensitive contents")
        return ["4"]

    def info(path):
        if state["fault"] == "FD-exit":
            raise FileNotFoundError()
        protected = state["fault"] in {"FD", "private-FD"} and (
            state["fault"] == "FD" or str(pid + 1) in path
        )
        return SimpleNamespace(
            st_mode=stat.S_IFCHR if protected else stat.S_IFREG,
            st_rdev=os.makedev(195, 255) if protected else 0,
            st_dev=1,
            st_ino=2,
        )

    def read(path):
        if "/fdinfo/" in path:
            return b"pos:\t0\nflags:\t02000002\nmnt_id:\t1\nino:\t2\n"
        if path.endswith("/cgroup"):
            group = "/foreign" if state["fault"] == "cgroup" else original.cgroup
            return ("0::" + group + "\n").encode()
        assert path.endswith("/stat")
        tid = int(path.split("/")[-2])
        birth = original.start_ticks + (state["fault"] == "birth")
        return (f"{tid} (TEST name) " + " ".join(["0"] * 19 + [str(birth)])).encode()

    def maps(_pid, tid, protected, *, remaining):
        state["maps"].append(tid)
        if state["fault"] == "VMA" and tid == pid + 1:
            return [("1000-2000", 1, 2, 195, 0)], 1
        if state["fault"] == "VMA-exit":
            raise module.GPUDeviceMappingsError()
        return [], 1

    monkeypatch.setattr(module.os, "listdir", listing)

    @contextmanager
    def scan(path):
        yield iter(SimpleNamespace(name=n) for n in listing(path))

    monkeypatch.setattr(module.os, "scandir", scan)
    monkeypatch.setattr(module.os, "stat", info)
    monkeypatch.setattr(module, "bounded_read", read)
    monkeypatch.setattr(module, "device_mappings", maps)
    return original, state


def test_complete_self_thread_census_is_deny_check_not_GPU_return(idle):
    original, state = idle
    assert module.observer_idle(original, {195, 235, 238}) is None
    assert sorted(state["maps"]) == [original.pid, original.pid + 1]


@pytest.mark.parametrize(
    "fault",
    [
        "FD",
        "private-FD",
        "VMA",
        "unreadable",
        "FD-exit",
        "VMA-exit",
        "birth",
        "cgroup",
        "task-race",
    ],
)
def test_observer_retained_private_FD_VMA_incomplete_and_identity_races_deny(idle, fault):
    original, state = idle
    state["fault"] = fault
    with pytest.raises(module.GPUDeviceMappingsError):
        module.observer_idle(original, {195, 235, 238})


@pytest.mark.parametrize("tasks", [[], ["../other"], ["0"], ["True"], ["2"]])
def test_observer_task_bounds_and_missing_original_self_never_empty_success(idle, tasks):
    original, state = idle
    state["tasks"] = tasks
    with pytest.raises(module.GPUDeviceMappingsError):
        module.observer_idle(original, {195})


def test_foreign_PID_cannot_become_original_observer(idle):
    original, _ = idle
    with pytest.raises(module.GPUDeviceMappingsError):
        module.observer_idle(replace(original, pid=original.pid + 1), {195})


def test_real_SELF_directory_FD_remains_held_until_inspection_completes(monkeypatch):
    from gpu_platform_agent.runtime_cri_peer import ShimIdentity

    original = ShimIdentity.inspect_kernel(os.getpid())
    # Actual local task/FD/stat/cgroup lifetime. VMA support tested separately;
    # this explicit empty TEST mapping port is NOT physical GPU evidence.
    monkeypatch.setattr(module, "device_mappings", lambda *_args, **_kw: ([], 0))
    assert module.observer_idle(original, {195, 235, 238}) is None
