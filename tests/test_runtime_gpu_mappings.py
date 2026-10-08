"""TEST proc/rdev positives; real local closed-FD mapping is NOT GPU return."""

import mmap
import os
import stat
import threading
from types import SimpleNamespace

import pytest
from gpu_platform_agent import runtime_gpu_allocation_end as end
from gpu_platform_agent import runtime_gpu_kernel_custody as custody
from gpu_platform_agent import runtime_gpu_mappings as module
from test_runtime_gpu_allocation_end import proc as proc
from test_runtime_gpu_infrastructure import original as original
from test_runtime_gpu_kernel_custody import census as census


@pytest.fixture
def mapped(monkeypatch):
    state = {
        "names": ["1000-2000", "3000-4000"],
        "info": {
            "1000-2000": SimpleNamespace(st_mode=stat.S_IFREG, st_dev=195, st_ino=1, st_rdev=0),
            "3000-4000": SimpleNamespace(
                st_mode=stat.S_IFCHR, st_dev=1, st_ino=2, st_rdev=os.makedev(195, 0)
            ),
        },
        "reads": 0,
        "changed": False,
        "error": None,
        "calls": [],
    }

    def ls(path):
        assert path == "/proc/101/map_files"
        state["reads"] += 1
        state["calls"].append(path)
        if state["error"] is not None:
            raise state["error"]
        if state["changed"] and state["reads"] > 1:
            return state["names"] + ["5000-6000"]
        return state["names"][:]

    def info(path):
        assert path.startswith("/proc/101/map_files/")
        state["calls"].append(path)
        value = state["info"][path.rsplit("/", 1)[1]]
        if isinstance(value, Exception):
            raise value
        return value

    monkeypatch.setattr(module.os, "listdir", ls)
    monkeypatch.setattr(module.os, "stat", info)
    return state


def test_actual_rdev_not_name_filesystem_dev_or_open_FD(mapped):
    rows, count = module.device_mappings(100, 101, {195}, remaining=2)
    assert rows == [("3000-4000", 1, 2, 195, 0)] and count == 2
    assert all("/map_files" in path for path in mapped["calls"])
    assert module.device_mappings(100, 101, {235}, remaining=2) == ([], 2)


@pytest.mark.parametrize("major,minor", [(195, 0), (195, 255), (235, 0), (238, 2), (500, 77)])
def test_all_protected_device_majors_and_minors(mapped, major, minor):
    mapped["info"]["3000-4000"].st_rdev = os.makedev(major, minor)
    assert module.device_mappings(100, 101, {major}, remaining=2)[0][0][-2:] == (major, minor)


@pytest.mark.parametrize(
    "name",
    ["../fd/4", "1000-2000/extra", "G000-FFFF", "2000-1000", "1000-1000", "-2000", "f" * 17 + "-1"],
)
def test_malformed_kernel_entry_rejected_before_resolution(mapped, name):
    mapped["names"] = [name]
    with pytest.raises(module.GPUDeviceMappingsError, match="^RuntimeGPUDeviceMappingsRejected$"):
        module.device_mappings(100, 101, {195}, remaining=2)
    assert len(mapped["calls"]) == 1


@pytest.mark.parametrize("remaining", [True, -1, 1048577, None, "2", 0, 1])
def test_global_mapping_budget_is_bounded_not_silent_truncation(mapped, remaining):
    with pytest.raises(module.GPUDeviceMappingsError):
        module.device_mappings(100, 101, {195}, remaining=remaining)


@pytest.mark.parametrize("pid,tid", [(True, 1), (1, False), (0, 1), (1, -1), (2**31, 1), (1, "1")])
def test_task_identifiers_are_exact_integers_not_request_paths(mapped, pid, tid):
    with pytest.raises(module.GPUDeviceMappingsError):
        module.device_mappings(pid, tid, {195}, remaining=2)


@pytest.mark.parametrize("protected", [set(), {True}, {0}, {-1}, {2**32}, [195], {"195"}])
def test_protected_set_rejected_without_fallback(mapped, protected):
    with pytest.raises(module.GPUDeviceMappingsError):
        module.device_mappings(100, 101, protected, remaining=2)


@pytest.mark.parametrize("error", [FileNotFoundError(), PermissionError(), OSError("TEST secret")])
@pytest.mark.parametrize("where", ["listing", "resolution"])
def test_unreadable_or_disappearing_mapping_never_uses_task_exit_branch(mapped, where, error):
    if where == "listing":
        mapped["error"] = error
    else:
        mapped["info"]["3000-4000"] = error
    with pytest.raises(module.GPUDeviceMappingsError, match="^RuntimeGPUDeviceMappingsRejected$"):
        module.device_mappings(100, 101, {195}, remaining=2)


def test_mapping_set_changes_are_retryable_failure_not_absence(mapped):
    mapped["changed"] = True
    with pytest.raises(module.GPUDeviceMappingsError):
        module.device_mappings(100, 101, {195}, remaining=2)


def test_duplicate_entry_never_bypasses_bounds(mapped):
    mapped["names"] = ["1000-2000", "1000-2000"]
    with pytest.raises(module.GPUDeviceMappingsError):
        module.device_mappings(100, 101, {195}, remaining=2)


@pytest.mark.parametrize("pid,tid", [(100, 100), (200, 200), (200, 201)])
@pytest.mark.parametrize("major", [195, 235, 500])
def test_closed_device_FD_with_retained_mapping_denies_end(proc, pid, tid, major):
    tasks, _ = proc
    task = tasks.setdefault((pid, tid), {"group": "/foreign", "fds": {}})
    task["fds"] = {}
    task["maps"] = {"1000-2000": major}
    with pytest.raises(ValueError):
        end.census({195, 235, 500}, "/managed/member", 100)


def test_no_GPU_mapping_changes_existing_census_fields_but_not_return_authority(proc):
    tasks, _ = proc
    before = end.census({195}, "/managed/member", 100)
    tasks[(200, 200)]["maps"] = {"1000-2000": None}
    after = end.census({195}, "/managed/member", 100)
    assert before == after
    assert set(after) == {"census_sha256", "tasks_examined", "fds_examined"}


def test_mapping_failure_propagates_through_End_not_empty_task(proc, monkeypatch):
    original_ls = module.os.listdir

    def unreadable(path):
        if "/map_files" in path:
            raise FileNotFoundError("TEST mapping disappeared")
        return original_ls(path)

    monkeypatch.setattr(module.os, "listdir", unreadable)
    with pytest.raises(module.GPUDeviceMappingsError):
        end.census({195}, "/managed/member", 100)


def test_original_infrastructure_mapping_allowed_only_under_same_live_contract(original, proc):
    s = original
    tasks, _ = proc
    m = s.raw["participants"][0]
    tasks[(200, 200)] = {"group": m["process"]["cgroup"], "fds": {}, "maps": {"1000-2000": 195}}
    value = end.census({195, 235, 238}, "/managed/member", 100, infrastructure=s.held)
    tasks[(200, 200)]["maps"] = {}
    without = end.census({195, 235, 238}, "/managed/member", 100, infrastructure=s.held)
    assert value["census_sha256"] != without["census_sha256"]
    tasks[(999, 999)] = {"group": m["process"]["cgroup"], "fds": {}, "maps": {"1000-2000": 195}}
    with pytest.raises(ValueError):
        end.census({195, 235, 238}, "/managed/member", 100, infrastructure=s.held)


def test_mapping_remote_revocation_preserves_current_recheck(original, proc, monkeypatch):
    s = original
    calls = 0
    real = end.device_mappings

    def revoked(*args, **kwargs):
        nonlocal calls
        calls += 1
        result = real(*args, **kwargs)
        if calls == 2:
            s.state["live"] = False
        return result

    monkeypatch.setattr(end, "device_mappings", revoked)
    with pytest.raises(ValueError):
        end.census({195, 235, 238}, "/managed/member", 100, infrastructure=s.held)


@pytest.mark.parametrize("group", [None, "/managed/member"])
def test_foreign_mapping_denies_admission_even_after_FD_closed(census, monkeypatch, group):
    held, state = census
    state["closed"] = True
    monkeypatch.setattr(
        custody, "device_mappings", lambda *_, **_kw: ([("1000-2000", 1, 2, 195, 0)], 1)
    )
    with pytest.raises(ValueError):
        held._foreign_fds({195}, group)


@pytest.mark.parametrize("group", ["/managed/member", "/managed/member/container"])
def test_original_owned_live_member_mapping_retains_admission_semantics(census, monkeypatch, group):
    held, state = census
    state["closed"], state["group"] = True, group
    monkeypatch.setattr(
        custody, "device_mappings", lambda *_, **_kw: ([("1000-2000", 1, 2, 195, 0)], 1)
    )
    assert held._foreign_fds({195}, "/managed/member") is None
    with pytest.raises(ValueError):
        held._foreign_fds({195}, None)


def test_real_local_regular_mapping_survives_closed_and_unlinked_file(tmp_path):
    """Original local mmap lifetime; NO GPU or privileged positive fixture."""
    path = tmp_path / "original-mapped-file"
    fd = os.open(path, os.O_RDWR | os.O_CREAT | os.O_EXCL, 0o600)
    os.ftruncate(fd, 4096)
    mapped_file = mmap.mmap(fd, 4096, access=mmap.ACCESS_WRITE)
    os.close(fd)
    path.unlink()
    try:
        base = f"/proc/{os.getpid()}/map_files"
        names = os.listdir(base)
        assert names and any(
            os.readlink(base + "/" + n).endswith("original-mapped-file (deleted)") for n in names
        )
        # Most unprivileged original hosts deny following map_files targets.
        # That restriction must not become a fake complete empty inventory.
        try:
            rows, count = module.device_mappings(os.getpid(), os.getpid(), {195}, remaining=1048576)
        except module.GPUDeviceMappingsError as error:
            assert str(error) == "RuntimeGPUDeviceMappingsRejected"
        else:
            assert count > 0 and rows == []  # Regular local file, NOT GPU return.
    finally:
        mapped_file.close()


def test_real_nonleader_map_files_view_is_not_task_directory(tmp_path):
    path = tmp_path / "thread-original-mapped-file"
    fd = os.open(path, os.O_RDWR | os.O_CREAT | os.O_EXCL, 0o600)
    os.ftruncate(fd, 4096)
    mapped_file = mmap.mmap(fd, 4096, access=mmap.ACCESS_WRITE)
    os.close(fd)
    path.unlink()
    ready, done = threading.Event(), threading.Event()
    identity = []

    def worker():
        identity.append(threading.get_native_id())
        ready.set()
        done.wait(10)

    child = threading.Thread(target=worker)
    child.start()
    try:
        assert ready.wait(5)
        tid = identity[0]
        assert tid != os.getpid()
        assert not os.path.exists(f"/proc/{os.getpid()}/task/{tid}/map_files")
        base = f"/proc/{tid}/map_files"
        assert any(
            os.readlink(base + "/" + n).endswith("thread-original-mapped-file (deleted)")
            for n in os.listdir(base)
        )
    finally:
        done.set()
        child.join(5)
        assert not child.is_alive()
        mapped_file.close()


def test_End_mapping_budget_accumulates_across_tasks(proc, monkeypatch):
    calls = []

    def bounded(pid, tid, protected, *, remaining):
        calls.append(remaining)
        if len(calls) == 1:
            return [], 1048576
        raise module.GPUDeviceMappingsError()

    monkeypatch.setattr(end, "device_mappings", bounded)
    with pytest.raises(module.GPUDeviceMappingsError):
        end.census({195}, "/managed/member", 100)
    assert calls == [1048576, 0]


def test_admission_mapping_loss_no_fallback_to_FD_only(census, monkeypatch):
    held, state = census
    state["closed"] = True

    def missing(*args, **kwargs):
        raise module.GPUDeviceMappingsError()

    monkeypatch.setattr(custody, "device_mappings", missing)
    with pytest.raises(module.GPUDeviceMappingsError):
        held._foreign_fds({195}, None)
