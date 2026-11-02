"""Complete TEST cuts and real CPU descriptors; never GPU/return authority."""

import os
import select
import stat
import subprocess
import sys
from contextlib import contextmanager
from types import SimpleNamespace

import pytest
from gpu_platform_agent import runtime_gpu_mappings as module


def test_only_admission_selects_protected_stability_and_end_remains_strict():
    from gpu_platform_agent import runtime_gpu_allocation_end as end
    from gpu_platform_agent import runtime_gpu_kernel_custody as custody

    assert custody.device_descriptors is module.admission_device_descriptors
    assert end.device_descriptors is module.end_device_descriptors


def info(mode, inode, major=0, minor=0):
    return SimpleNamespace(st_dev=7, st_ino=inode, st_mode=mode, st_rdev=os.makedev(major, minor))


@pytest.fixture
def cuts(monkeypatch):
    gpu = info(stat.S_IFCHR | 0o600, 20, 195, 255)
    regular = info(stat.S_IFREG | 0o600, 10)
    state = {"rows": [{"0": regular, "4": gpu}, {"0": regular, "4": gpu}], "cut": -1}
    real_stat = module.os.stat

    @contextmanager
    def entries(path):
        assert path == "/proc/100/task/101/fd"
        state["cut"] += 1
        yield iter(SimpleNamespace(name=n) for n in state["rows"][state["cut"]])

    def read(path, *args, **kwargs):
        if isinstance(path, str) and path.startswith("/proc/100/task/101/fd/"):
            row = state["rows"][state["cut"]][path.rsplit("/", 1)[1]]
            if isinstance(row, Exception):
                raise row
            return row
        return real_stat(path, *args, **kwargs)

    monkeypatch.setattr(module, "_descriptor_entries", entries)
    monkeypatch.setattr(module.os, "stat", read)
    monkeypatch.setattr(module, "_deny_known_export", lambda *a: None)
    return state


@pytest.mark.parametrize("change", ["add", "remove", "replace", "unprotected-character"])
def test_admission_observes_all_entries_and_compares_only_protected_identity(cuts, change):
    before, after = cuts["rows"]
    if change == "add":
        after["8"] = info(stat.S_IFSOCK | 0o600, 30)
    elif change == "remove":
        del after["0"]
    elif change == "replace":
        after["0"] = info(stat.S_IFREG | 0o600, 11)
    else:
        after["0"] = info(stat.S_IFCHR | 0o600, 11, 1, 3)
    rows, count = module.admission_device_descriptors(100, 101, {195}, remaining=3)
    assert rows == [("4", 7, 20, 195, 255)]
    assert count == max(len(before), len(after))


@pytest.mark.parametrize("reader", ["device_descriptors", "end_device_descriptors"])
def test_legacy_and_end_still_reject_observed_unprotected_change(cuts, reader):
    cuts["rows"][1]["0"] = info(stat.S_IFREG | 0o600, 11)
    with pytest.raises(module.GPUDeviceMappingsError):
        getattr(module, reader)(100, 101, {195}, remaining=3)


@pytest.mark.parametrize("change", ["add", "remove", "inode", "device", "minor", "mode", "rename"])
def test_protected_changes_never_become_empty_or_current(cuts, change):
    after = cuts["rows"][1]
    if change == "add":
        after["8"] = info(stat.S_IFCHR | 0o600, 30, 195, 0)
    elif change == "remove":
        del after["4"]
    elif change == "rename":
        after["8"] = after.pop("4")
    else:
        old = after["4"]
        after["4"] = SimpleNamespace(**vars(old))
        setattr(
            after["4"],
            {"inode": "st_ino", "device": "st_dev", "minor": "st_rdev", "mode": "st_mode"}[change],
            {"inode": 21, "device": 8, "minor": os.makedev(195, 0), "mode": stat.S_IFCHR | 0o640}[
                change
            ],
        )
    with pytest.raises(module.GPUDeviceMappingsError, match="^RuntimeGPUDeviceMappingsRejected$"):
        module.admission_device_descriptors(100, 101, {195}, remaining=3)


@pytest.mark.parametrize("which", [0, 1])
@pytest.mark.parametrize("name", ["0", "4"])
@pytest.mark.parametrize("error", [FileNotFoundError(), PermissionError(), OSError("TEST secret")])
def test_unresolved_unprotected_or_protected_entry_is_never_skipped(cuts, which, name, error):
    cuts["rows"][which][name] = error
    with pytest.raises(module.GPUDeviceMappingsError, match="^RuntimeGPUDeviceMappingsRejected$"):
        module.admission_device_descriptors(100, 101, {195}, remaining=3)


@pytest.mark.parametrize("remaining", [0, 1, 2, True, -1, 1048577])
def test_each_complete_cut_still_obeys_original_bounds(cuts, remaining):
    cuts["rows"][1]["8"] = info(stat.S_IFSOCK | 0o600, 30)
    with pytest.raises(module.GPUDeviceMappingsError):
        module.admission_device_descriptors(100, 101, {195}, remaining=remaining)


CHILD = """
import os,sys
held={}
def opened(which):
    return os.open(sys.argv[2] if which=='regular' else '/dev/null',os.O_RDONLY)
if sys.argv[1] in {'regular','both'}:held['regular']=opened('regular')
if sys.argv[1] in {'protected','both'}:held['protected']=opened('protected')
print('ready',flush=True)
try:
    for line in sys.stdin:
        action=line.strip()
        if action=='quit':break
        verb,which=action.split('_',1)
        if verb in {'close','swap'}:os.close(held.pop(which))
        if verb in {'open','swap'}:
            held[which]=os.open(sys.argv[3],os.O_RDONLY) if verb=='swap' else opened(which)
        print('changed',flush=True)
finally:
    for fd in held.values():os.close(fd)
"""


@pytest.mark.parametrize(
    "initial,action,reader,reject",
    [
        ("both", "open_regular", "admission_device_descriptors", False),
        ("both", "close_regular", "admission_device_descriptors", False),
        ("both", "swap_regular", "admission_device_descriptors", False),
        ("protected", "open_regular", "device_descriptors", True),
        ("protected", "open_regular", "end_device_descriptors", True),
        ("regular", "open_protected", "admission_device_descriptors", True),
        ("both", "close_protected", "admission_device_descriptors", True),
    ],
)
def test_real_child_complete_FD_cuts_without_GPU(
    tmp_path, monkeypatch, initial, action, reader, reject
):
    first, second = tmp_path / "regular-first", tmp_path / "regular-second"
    first.write_text("TEST first")
    second.write_text("TEST second")
    # Adding a new regular FD starts without one, avoiding a deliberately leaked child FD.
    if action == "open_regular":
        initial = "protected"
    with subprocess.Popen(
        [sys.executable, "-I", "-B", "-u", "-c", CHILD, initial, str(first), str(second)],
        stdin=subprocess.PIPE,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True,
    ) as child:
        assert select.select([child.stdout], [], [], 5)[0] and child.stdout.readline() == "ready\n"
        original = module._descriptor_entries
        calls = 0

        @contextmanager
        def entries(path):
            nonlocal calls
            assert path == f"/proc/{child.pid}/task/{child.pid}/fd"
            with original(path) as values:
                yield values
            calls += 1
            if calls == 1:
                child.stdin.write(action + "\n")
                child.stdin.flush()
                assert select.select([child.stdout], [], [], 5)[0]
                assert child.stdout.readline() == "changed\n"

        monkeypatch.setattr(module, "_descriptor_entries", entries)
        try:
            if reject:
                with pytest.raises(module.GPUDeviceMappingsError):
                    getattr(module, reader)(child.pid, child.pid, {1}, remaining=128)
            else:
                rows, count = getattr(module, reader)(child.pid, child.pid, {1}, remaining=128)
                assert rows and all(row[-2:] == (1, 3) for row in rows) and count >= 4
            assert calls == 2
        finally:
            child.stdin.write("quit\n")
            child.stdin.flush()
            assert child.wait(timeout=5) == 0 and child.stderr.read() == ""
