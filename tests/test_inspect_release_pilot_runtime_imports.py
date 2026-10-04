"""Local bounded import reads are not actual host permission or native authority."""

import hashlib
import json
import os
import socket
import subprocess
import sys
import threading
from concurrent.futures import ThreadPoolExecutor

import pytest

from scripts import inspect_release_pilot_runtime as profile
from scripts import inspect_release_pilot_runtime_imports as module

SECRET = "fixture-import-private-token-never-export"
RAW = (
    "version = 3\nimports = ['/private/" + SECRET + "/*.toml']\n"
    "[plugins.'io.containerd.nri.v1.nri']\ndisable = false\n"
    "[plugins.'io.containerd.nri.v1.nri'.default_validator]\nenable = true\n"
    "[registry]\npassword = '" + SECRET + "'\n"
).encode()


@pytest.fixture
def directory(tmp_path):
    path = tmp_path / "config-v3.toml.d"
    path.mkdir(mode=0o700)
    return path


def write(directory, name="10-nri.toml", raw=RAW):
    path = directory / name
    path.write_bytes(raw)
    path.chmod(0o600)
    return path


def test_inventory_redacts_names_raw_credentials_and_does_not_follow_nested_imports(directory):
    write(directory, name=SECRET + ".toml")
    write(directory, name="ignored.txt", raw=b"not TOML")
    result = module.inspect(directory)
    assert result["directory_state"] == "Present"
    assert result["matching_file_count"] == 1 and result["total_bytes"] == len(RAW)
    fragment = result["fragments"][0]
    assert fragment["index"] == 0
    assert fragment["projection"]["input_sha256"] == hashlib.sha256(RAW).hexdigest()
    assert fragment["projection"]["nri"]["default_validator"]["enable"] is True
    assert fragment["projection"]["import_scope"]["unrecognized_count"] == 1
    assert result["nested_imports_followed"] is False
    assert SECRET not in json.dumps(result) and str(directory) not in json.dumps(result)
    for name in (
        "effective_config_merge_verified",
        "runtime_binary_or_active_config_verified",
        "host_or_node_identity_verified",
        "allocation_authority_verified",
        "launch_fence_verified",
        "independent_deadline_verified",
        "physical_release_verified",
        "accounting_eligible",
        "settlement_authorized",
        "execution_enabled",
        "additional_host_read_authorized",
    ):
        assert result[name] is False
    assert result["network_requests"] == result["file_writes"] == 0


@pytest.mark.parametrize("version", [None, 0, 1, 2, 3])
def test_fragment_preserves_declared_version_without_native_conversion(directory, version):
    raw = ("" if version is None else f"version = {version}\n").encode()
    write(directory, raw=raw)
    result = module.inspect(directory)["fragments"][0]["projection"]
    assert result["config_version"] == version
    assert result["input_bytes"] == len(raw)
    assert result["input_sha256"] == hashlib.sha256(raw).hexdigest()
    assert result["native_version_migration_unresolved"] is (version != 3)
    assert result["imports_resolved"] is False
    if version != 3:
        with pytest.raises(ValueError, match="RuntimeProfileInputInvalid"):
            profile.project(raw, hashlib.sha256(raw).hexdigest())


@pytest.mark.parametrize("version", ["true", "-1", "4", "3.0", "'3'"])
def test_invalid_fragment_versions_fail_without_exporting_input(directory, version):
    write(directory, raw=("version = " + version + "\n").encode())
    with pytest.raises(ValueError, match="RuntimeProfileInputInvalid"):
        module.inspect(directory)


@pytest.mark.parametrize("raw", [b"\xff", ("version = 3\nx = " + SECRET).encode(), b"a = 1\na = 2"])
def test_bad_toml_never_exposes_parser_detail(directory, raw):
    write(directory, raw=raw)
    with pytest.raises(ValueError, match="^RuntimeProfileTomlInvalid$") as caught:
        module.inspect(directory)
    assert SECRET not in str(caught.value)


@pytest.mark.parametrize("state", ["Present", "Absent"])
def test_empty_or_absent_directory_is_only_inventory_not_release(directory, state):
    target = directory if state == "Present" else directory / "missing"
    result = module.inspect(target)
    assert result["directory_state"] == state
    assert result["matching_file_count"] == result["total_bytes"] == 0
    assert result["fragments"] == []
    assert result["physical_release_verified"] is result["execution_enabled"] is False


def test_missing_ancestor_is_not_claimed_as_reviewed_directory_absence(directory):
    with pytest.raises(ValueError, match="RuntimeImportDirectoryUnavailable"):
        module.inspect(directory / "missing" / "unreviewed")


@pytest.mark.parametrize("path", ["relative", "/", "/tmp/../etc", "/tmp//foo", "/tmp/./foo"])
def test_path_shape_rejected_before_filesystem_access(path, monkeypatch):
    def forbidden(*args, **kwargs):
        raise AssertionError("Invalid paths must not be opened")

    monkeypatch.setattr(os, "open", forbidden)
    with pytest.raises(ValueError, match="RuntimeImportInputInvalid"):
        module.inspect(path)


@pytest.mark.parametrize(
    "kind",
    [
        "file_symlink",
        "parent_symlink",
        "directory_symlink",
        "hardlink",
        "fifo",
        "matching_directory",
    ],
)
def test_no_follow_regular_single_link_contract(directory, tmp_path, kind):
    target = directory
    if kind == "file_symlink":
        (directory / "10-nri.toml").symlink_to(write(tmp_path, name="secret-target"))
    elif kind == "parent_symlink":
        link = tmp_path / "link"
        link.symlink_to(tmp_path, target_is_directory=True)
        target = link / directory.name
    elif kind == "directory_symlink":
        target = tmp_path / "link"
        target.symlink_to(directory, target_is_directory=True)
    elif kind == "hardlink":
        original = write(directory)
        os.link(original, directory / "20-link.toml")
    elif kind == "fifo":
        os.mkfifo(directory / "10-fifo.toml")
    else:
        (directory / "10-folder.toml").mkdir()
    with pytest.raises(ValueError, match="RuntimeImport(InputInvalid|DirectoryUnavailable)"):
        module.inspect(target)


@pytest.mark.parametrize("count", [0, 1, 32])
def test_file_count_boundary_preserves_sorted_fragment_order(directory, count):
    for index in reversed(range(count)):
        write(directory, name=f"{index:02}.toml", raw=f"version = 3\n# {index}\n".encode())
    result = module.inspect(directory)
    assert result["matching_file_count"] == count
    assert [r["index"] for r in result["fragments"]] == list(range(count))
    for index, row in enumerate(result["fragments"]):
        expected = f"version = 3\n# {index}\n".encode()
        assert row["projection"]["input_sha256"] == hashlib.sha256(expected).hexdigest()


@pytest.mark.parametrize("fault", ["files", "directory_entries", "file_size", "total_size"])
def test_capacity_before_unbounded_scan_or_read(directory, fault, monkeypatch):
    if fault == "files":
        for index in range(33):
            write(directory, name=f"{index}.toml", raw=b"")
    elif fault == "directory_entries":
        for index in range(257):
            write(directory, name=f"{index}.ignored", raw=b"")
    elif fault == "file_size":
        write(directory, raw=b"#" * (module.MAX_BYTES + 1))
    else:
        for index in range(5):
            write(directory, name=f"{index}.toml", raw=b"#" * module.MAX_BYTES)
    with pytest.raises(ValueError, match="RuntimeImportCapacity"):
        module.inspect(directory)


def test_exact_total_size_limit_and_empty_hidden_fragment(directory):
    for index in range(4):
        write(directory, name=f"{index}.toml", raw=b"#" * module.MAX_BYTES)
    write(directory, name=".empty.toml", raw=b"")
    result = module.inspect(directory)
    assert result["matching_file_count"] == 5
    assert result["total_bytes"] == module.MAX_TOTAL_BYTES


@pytest.mark.parametrize(
    "fault",
    [
        "file_content",
        "earlier_file",
        "mode",
        "hardlink",
        "unlink",
        "add_name",
        "replace_file",
        "replace_directory",
        "replace_parent",
    ],
)
def test_read_and_path_list_identity_races_are_rejected(directory, tmp_path, fault, monkeypatch):
    first = write(directory, name="10-first.toml")
    second = write(directory, name="20-second.toml")
    original = os.read
    calls = 0

    def racing(file, length):
        nonlocal calls
        chunk = original(file, length)
        if chunk:
            calls += 1
        when = 2 if fault == "earlier_file" else 1
        if chunk and calls == when:
            if fault in {"file_content", "earlier_file"}:
                first.write_bytes(RAW + b"\n# changed")
            elif fault == "mode":
                first.chmod(0o640)
            elif fault == "hardlink":
                os.link(first, tmp_path / "linked")
            elif fault == "unlink":
                first.unlink()
            elif fault == "add_name":
                write(directory, name="30-added.toml")
            elif fault == "replace_file":
                replacement = write(tmp_path, name="replacement", raw=RAW)
                replacement.replace(first)
            elif fault == "replace_directory":
                directory.rename(tmp_path / "previous")
                directory.mkdir()
            else:
                tmp_path.rename(tmp_path.with_name(tmp_path.name + "-moved"))
                tmp_path.mkdir()
        return chunk

    monkeypatch.setattr(os, "read", racing)
    with pytest.raises(ValueError, match="RuntimeImport(InputChanged|DirectoryUnavailable)"):
        module.inspect(directory)
    del second


def test_absent_directory_created_before_final_identity_check_is_rejected(directory, monkeypatch):
    original = os.stat
    target = directory / "missing"
    done = False

    def racing(path, *args, **kwargs):
        nonlocal done
        if path == "missing" and not done:
            done = True
            target.mkdir()
        return original(path, *args, **kwargs)

    monkeypatch.setattr(os, "stat", racing)
    with pytest.raises(ValueError, match="RuntimeImportInputChanged"):
        module.inspect(target)


def test_no_network_process_or_writes_and_32_readers_restart_same_snapshot(directory, monkeypatch):
    write(directory)
    expected = module.inspect(directory)

    def forbidden(*args, **kwargs):
        raise AssertionError("No remote/process/network access")

    monkeypatch.setattr(subprocess, "run", forbidden)
    monkeypatch.setattr(socket, "socket", forbidden)
    barrier = threading.Barrier(32)

    def read(_):
        barrier.wait(timeout=10)
        return module.inspect(directory)

    with ThreadPoolExecutor(max_workers=32) as pool:
        results = list(pool.map(read, range(32)))
    assert all(value == expected for value in results)


def test_native_cli_restarted_success_and_error_are_redacted(directory):
    path = write(directory, name=SECRET + ".toml")
    command = [
        sys.executable,
        "-m",
        "scripts.inspect_release_pilot_runtime_imports",
        "--directory",
        str(directory),
    ]
    first = subprocess.run(command, capture_output=True, text=True, timeout=15)
    second = subprocess.run(command, capture_output=True, text=True, timeout=15)
    assert first.returncode == second.returncode == 0
    assert json.loads(first.stdout) == json.loads(second.stdout)
    assert SECRET not in first.stdout + first.stderr + second.stdout + second.stderr
    path.write_bytes(("unclosed = '" + SECRET).encode())
    failed = subprocess.run(command, capture_output=True, text=True, timeout=15)
    assert failed.returncode == 1 and not failed.stdout
    assert json.loads(failed.stderr) == {"error": "RuntimeProfileTomlInvalid"}
    assert SECRET not in failed.stderr


def test_descriptors_closed_on_success_and_repeated_failures(directory):
    write(directory)
    before = len(os.listdir("/proc/self/fd"))
    for _ in range(20):
        module.inspect(directory)
    path = directory / "20-link.toml"
    path.symlink_to(directory / "10-nri.toml")
    for _ in range(20):
        with pytest.raises(ValueError):
            module.inspect(directory)
    assert len(os.listdir("/proc/self/fd")) == before
