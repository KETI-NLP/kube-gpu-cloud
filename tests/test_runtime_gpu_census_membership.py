"""Synthetic host churn is incomplete metadata, never GPU end/fence authority."""

import os
import select
import subprocess
import sys
from types import SimpleNamespace

import pytest
from gpu_platform_agent import runtime_gpu_allocation_end as end
from gpu_platform_agent import runtime_gpu_kernel_custody as custody
from gpu_platform_agent import runtime_gpu_mappings as mappings
from gpu_platform_agent.cgroup_device_boundary import DeviceBoundaryPolicy
from test_runtime_gpu_allocation_end import proc as proc


@pytest.fixture
def host(proc, monkeypatch):
    tasks, controls = proc
    monkeypatch.setattr(mappings, "bounded_read", end.bounded_read)
    monkeypatch.setattr(custody, "bounded_read", end.bounded_read)
    owner = SimpleNamespace(
        gpu_infrastructure=None,
        creator_identity=SimpleNamespace(pid=700001),
        daemon_identity=SimpleNamespace(pid=700002),
    )
    value = object.__new__(custody.OriginalGPUKernelCustody)
    value.lease = SimpleNamespace(owner=owner)
    value.policy = DeviceBoundaryPolicy((195,), 2, 222)
    return tasks, controls, value


def sweep(host, route):
    if route == "end":
        return end.census({195}, "/managed/member", 100)
    return host[2]._foreign_fds({195}, "/managed/member")


@pytest.mark.parametrize("route", ["end", "before-grant"])
@pytest.mark.parametrize("kind", ["process", "thread"])
def test_late_inherited_reference_holder_cannot_escape_original_task_inventory(
    host, monkeypatch, route, kind
):
    tasks, _, _ = host
    module = end if route == "end" else custody
    original = module.device_mappings

    def after_last_task(pid, tid, *args, **kwargs):
        result = original(pid, tid, *args, **kwargs)
        if (pid, tid) == (200, 200):
            key = (300, 300) if kind == "process" else (200, 201)
            tasks[key] = {"group": "/foreign", "fds": {"9": 195}}
        return result

    monkeypatch.setattr(module, "device_mappings", after_last_task)
    with pytest.raises(ValueError):
        sweep(host, route)


@pytest.mark.parametrize("route", ["end", "before-grant"])
def test_stable_original_tasks_preserve_existing_output_and_never_grant_authority(host, route):
    before = {key: dict(value) for key, value in host[0].items()}
    result = sweep(host, route)
    assert host[0] == before
    if route == "end":
        assert set(result) == {"census_sha256", "tasks_examined", "fds_examined"}
        assert result["tasks_examined"] == 2 and result["fds_examined"] == 1
    else:
        assert result is None


@pytest.mark.parametrize("route", ["end", "before-grant"])
@pytest.mark.parametrize("fault", ["birth", "cgroup", "process-exit", "thread-exit"])
def test_prior_task_drift_after_its_own_read_is_not_a_complete_sweep(
    host, monkeypatch, route, fault
):
    tasks, _, _ = host
    module = end if route == "end" else custody
    original_map, original_read = module.device_mappings, end.bounded_read
    finished = []
    if fault == "thread-exit":
        tasks[100, 101] = {"group": "/foreign", "fds": {}}

    def read(path):
        value = original_read(path)
        if finished and fault == "birth" and path == "/proc/100/task/100/stat":
            return value.rsplit(b" ", 1)[0] + b" 2"
        return value

    def last(pid, tid, *args, **kwargs):
        value = original_map(pid, tid, *args, **kwargs)
        if (pid, tid) == (200, 200):
            finished.append((pid, tid))
        if finished:
            if fault == "cgroup":
                tasks[100, 100]["group"] = "/foreign"
            elif fault == "process-exit":
                del tasks[100, 100]
            elif fault == "thread-exit":
                del tasks[100, 101]
        return value

    for port in (mappings, end, custody):
        monkeypatch.setattr(port, "bounded_read", read)
    monkeypatch.setattr(module, "device_mappings", last)
    if route == "before-grant" and fault == "cgroup":
        # The moving task holds no protected FD/VMA. Global coverage/birth
        # stays equal; admission has no reason to freeze this unrelated group.
        assert sweep(host, route) is None
        assert finished == [(200, 200)]
        return
    with pytest.raises(ValueError):
        sweep(host, route)
    assert finished == [(200, 200)]  # Never rerun effects or internally retry the census.


@pytest.mark.parametrize("route", ["end", "before-grant"])
@pytest.mark.parametrize("point", ["before-FDs", "after-VMAs"])
def test_mid_sweep_disappearance_is_incomplete_not_an_observed_exit(
    host, monkeypatch, route, point
):
    module = end if route == "end" else custody
    original_read = module.bounded_read
    finished = []

    def read(path):
        if finished:
            raise FileNotFoundError("TEST private task path")
        return original_read(path)

    operation = "device_descriptors" if point == "before-FDs" else "device_mappings"
    original = getattr(module, operation)

    def missing(*args, **kwargs):
        if point == "before-FDs":
            raise FileNotFoundError("TEST private FD path")
        result = original(*args, **kwargs)
        finished.append(True)
        return result

    monkeypatch.setattr(module, operation, missing)
    monkeypatch.setattr(module, "bounded_read", read)
    if route == "before-grant":
        # Synthetic equivalent of a missing final kernel task bookend, not
        # reliance on reading an unrelated non-GPU task's cgroup in production.
        monkeypatch.setattr(mappings, "bounded_read", read)
    with pytest.raises(ValueError):
        sweep(host, route)


@pytest.mark.parametrize(
    "fault",
    [
        "PID-reuse",
        "moving",
        "permission",
        "OS-error",
        "missing",
        "duplicate",
        "unicode",
        "zero",
        "overflow",
        "empty-tasks",
    ],
)
def test_original_inventory_is_bounded_strict_and_sanitizes_unreadable_metadata(
    host, monkeypatch, fault
):
    _, controls, _ = host
    original = mappings.os.listdir

    def names(path):
        if fault == "permission":
            raise PermissionError("TEST private path")
        if fault == "OS-error":
            raise OSError("TEST credential must not leak")
        if fault == "missing":
            raise FileNotFoundError("TEST disappeared")
        if path == "/proc":
            values = {
                "duplicate": ["100", "100"],
                "unicode": ["١٠٠"],
                "zero": ["0"],
                "overflow": [str(2**31)],
            }
            if fault in values:
                return values[fault]
        if fault == "empty-tasks" and path.endswith("/task"):
            return []
        return original(path)

    if fault in {"PID-reuse", "moving"}:
        controls["reuse" if fault == "PID-reuse" else "moving"] = True
    monkeypatch.setattr(mappings.os, "listdir", names)
    with pytest.raises(mappings.GPUDeviceMappingsError, match="^RuntimeGPUDeviceMappingsRejected$"):
        mappings.host_task_inventory()


def test_new_metadata_observation_can_succeed_after_a_failed_cut_without_adopting_it(
    host,
):
    tasks, _, _ = host
    before = mappings.host_task_inventory()
    tasks[300, 300] = {"group": "/foreign", "fds": {"9": 195}}
    assert mappings.host_task_inventory() != before
    with pytest.raises(ValueError):
        sweep(host, "end")
    # This explicit new read is neither automatic retry nor physical return.
    del tasks[300, 300]
    assert mappings.host_task_inventory() == before
    assert sweep(host, "end")["tasks_examined"] == 2


@pytest.mark.parametrize("where", ["processes", "threads"])
def test_original_inventory_rejects_excessive_enumeration_before_task_reads(monkeypatch, where):
    calls = []

    def names(path):
        calls.append(path)
        return (
            [str(v) for v in range(1, 65538)]
            if path != "/proc" or where == "processes"
            else ["100"]
        )

    def no_reads(_):
        pytest.fail("oversized original task inventory read metadata")

    monkeypatch.setattr(mappings.os, "listdir", names)
    monkeypatch.setattr(mappings, "bounded_read", no_reads)
    with pytest.raises(mappings.GPUDeviceMappingsError):
        mappings.host_task_inventory()
    assert calls == (["/proc"] if where == "processes" else ["/proc", "/proc/100/task"])


def test_real_original_child_metadata_and_pidfd_exit_in_explicit_narrow_proc_fixture(monkeypatch):
    """Real Linux child/stat/cgroup/pidfd, NOT a full host or GPU census."""
    child = subprocess.Popen(
        [
            sys.executable,
            "-B",
            "-c",
            "import sys; print('ready', flush=True); sys.stdin.buffer.read(1)",
        ],
        stdin=subprocess.PIPE,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
    )
    held = None
    try:
        assert select.select([child.stdout], [], [], 10)[0]
        assert child.stdout.readline() == b"ready\n"
        held = os.pidfd_open(child.pid)
        original = os.listdir

        def names(path):
            if path == "/proc":
                return [str(child.pid)] if child.poll() is None else []
            return original(path)

        monkeypatch.setattr(mappings.os, "listdir", names)
        before = mappings.host_task_inventory()
        assert (child.pid, child.pid) in before
        assert before[child.pid, child.pid][0] > 0
        assert mappings.host_task_inventory() == before
        assert not select.select([held], [], [], 0)[0]
        _, stderr = child.communicate(b"x", timeout=10)
        assert child.returncode == 0 and stderr == b""
        assert select.select([held], [], [], 0)[0] == [held]
        assert (
            mappings.host_task_inventory() == {}
        )  # Fixture's positive exited original child only.
    finally:
        if child.poll() is None:
            child.kill()  # Only this test's original child, never host process discovery.
        child.communicate(timeout=10)
        if held is not None:
            os.close(held)
