"""Synthetic proc exporter metadata; never real GPU/end/fence acceptance."""

import os
from types import SimpleNamespace

import pytest
from gpu_platform_agent import runtime_gpu_allocation_end as end
from gpu_platform_agent import runtime_gpu_mappings as module
from test_runtime_gpu_allocation_end import proc as proc
from test_runtime_gpu_infrastructure import original as original


@pytest.fixture
def exported(proc, monkeypatch):
    tasks, controls = proc
    tasks[(200, 200)]["fds"] = {"6": None}
    state = SimpleNamespace(
        raw=b"pos:\t0\nflags:\t02000002\nmnt_id:\t1\nino:\t2\nsize:\t16384\nexp_name:\tnv_dmabuf\n",
        calls=[],
        fault=None,
    )
    previous = module.bounded_read

    def read(path):
        if "/fdinfo/" in path:
            state.calls.append(path)
            if state.fault is not None:
                raise state.fault
            return state.raw
        return previous(path)

    monkeypatch.setattr(module, "bounded_read", read)
    return tasks, controls, state


def test_remaining_exported_NVIDIA_reference_is_not_an_ended_allocation(exported):
    with pytest.raises(module.GPUDeviceMappingsError):
        end.census({195}, "/managed/member", 100)


@pytest.mark.parametrize("pid,tid", [(100, 100), (200, 200), (200, 201)])
@pytest.mark.parametrize("fd", ["0", "6", "17"])
def test_original_anchor_foreign_and_thread_private_export_aliases_deny_end(exported, pid, tid, fd):
    tasks, _, _ = exported
    tasks[(200, 200)]["fds"] = {}
    tasks.setdefault((pid, tid), {"group": "/foreign", "fds": {}})["fds"][fd] = None
    with pytest.raises(module.GPUDeviceMappingsError):
        end.census({195}, "/managed/member", 100)


def test_registered_infrastructure_rdev_allowance_does_not_grant_opaque_export_ownership(
    original, exported
):
    tasks, _, _ = exported
    tasks[(200, 200)]["group"] = original.raw["participants"][0]["process"]["cgroup"]
    with pytest.raises(module.GPUDeviceMappingsError):
        end.census({195, 235, 238}, "/managed/member", 100, infrastructure=original.held)


@pytest.mark.parametrize(
    "raw",
    [
        b"ino:\t2\npos:\t17\n",
        b"ino:\t2\nexp_name:\tsystem\nname:\tnv_dmabuf\n",
        b"ino:\t2\nname:\tnv_dmabuf\n",
    ],
)
def test_unrelated_regular_or_other_exporter_is_not_a_GPU_reference(exported, raw):
    _, _, state = exported
    state.raw = raw
    value = end.census({195}, "/managed/member", 100)
    assert state.calls and set(value) == {"census_sha256", "tasks_examined", "fds_examined"}
    assert "physical_release_verified" not in value


@pytest.mark.parametrize(
    "raw",
    [
        b"",
        b"ino:\t3\n",
        b"ino:\t2\nino:\t2\n",
        b"ino:\t2\nexp_name:\t\n",
        b"ino:\t2\nexp_name:\tsystem\nexp_name:\tnv_dmabuf\n",
        b"ino:\t2\nexp_name:\tnv_dmabuf\x00\n",
        b"ino:\t2\n" + b"x" * 65536,
    ],
)
def test_malformed_or_ambiguous_fdinfo_never_becomes_export_absence(exported, raw):
    _, _, state = exported
    state.raw = raw
    with pytest.raises(module.GPUDeviceMappingsError, match="^RuntimeGPUDeviceMappingsRejected$"):
        end.census({195}, "/managed/member", 100)


@pytest.mark.parametrize("fault", [PermissionError(), FileNotFoundError(), OSError("TEST private")])
def test_export_metadata_error_is_not_the_task_exit_branch(exported, fault):
    _, _, state = exported
    state.fault = fault
    with pytest.raises(module.GPUDeviceMappingsError, match="^RuntimeGPUDeviceMappingsRejected$"):
        end.census({195}, "/managed/member", 100)


def test_live_character_descriptor_selector_keeps_original_admission_semantics(exported):
    _, _, state = exported
    assert module.device_descriptors(200, 200, {195}, remaining=1) == ([], 1)
    assert state.calls == []  # Active owned exports are not a new global admission prohibition.


def test_export_created_between_same_task_FD_cuts_denies_end(exported, monkeypatch):
    _, _, state = exported
    original = module.bounded_read
    reads = 0

    def appears(path):
        nonlocal reads
        if "/fdinfo/" in path:
            reads += 1
            if reads == 1:
                return b"ino:\t2\n"
        return original(path)

    monkeypatch.setattr(module, "bounded_read", appears)
    with pytest.raises(module.GPUDeviceMappingsError):
        end.census({195}, "/managed/member", 100)
    assert reads == 2


def test_reference_identity_replaced_during_fdinfo_read_is_not_absence(exported, monkeypatch):
    _, _, state = exported
    state.raw = b"ino:\t2\n"
    original = module.os.stat

    def replaced(path, *args, **kwargs):
        info = original(path, *args, **kwargs)
        if str(path) == "/proc/200/task/200/fd/6" and state.calls:
            return SimpleNamespace(
                st_mode=info.st_mode, st_rdev=info.st_rdev, st_dev=info.st_dev, st_ino=3
            )
        return info

    monkeypatch.setattr(module.os, "stat", replaced)
    with pytest.raises(module.GPUDeviceMappingsError):
        end.census({195}, "/managed/member", 100)


def test_repeated_new_observation_never_clears_an_existing_export_reference(exported):
    for _ in range(2):
        with pytest.raises(module.GPUDeviceMappingsError):
            end.census({195}, "/managed/member", 100)


def test_unrelated_file_position_changes_are_not_new_GPU_conditions(exported, monkeypatch):
    _, _, state = exported
    original = module.bounded_read

    def moved_position(path):
        if "/fdinfo/" in path:
            state.calls.append(path)
            return f"ino:\t2\npos:\t{len(state.calls)}\n".encode()
        return original(path)

    monkeypatch.setattr(module, "bounded_read", moved_position)
    value = end.census({195}, "/managed/member", 100)
    assert state.calls and value["fds_examined"] == 1


def test_real_own_regular_descriptor_fdinfo_is_metadata_not_GPU_authority(tmp_path):
    fd = os.open(tmp_path / "own-regular", os.O_RDWR | os.O_CREAT | os.O_EXCL, 0o600)
    try:
        rows, count = module.end_device_descriptors(
            os.getpid(), os.getpid(), {195}, remaining=1048576
        )
        assert rows == [] and count > 0
    finally:
        os.close(fd)
