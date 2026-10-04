"""Private exec transport is never an authority or a public raw transcript."""

import base64
import json
import subprocess
import sys

import pytest

from scripts import inspect_release_pilot_runtime_imports as module

SECRET = "private-fragment-value-do-not-log"
RAW = f"version=3\n[registry]\npassword='{SECRET}'\n".encode()


def envelope(raw_files=(RAW,), state="Present", total=None):
    return {
        "directory_state": state,
        "total_bytes": sum(map(len, raw_files)) if total is None else total,
        "raw_files": [base64.b64encode(raw).decode() for raw in raw_files],
    }


def encode(value):
    return json.dumps(value).encode()


@pytest.mark.parametrize("raw", [b"", RAW, b"# comment only\n"])
def test_safe_projection_matches_local_inventory(tmp_path, raw):
    (tmp_path / (SECRET + ".toml")).write_bytes(raw)
    result = module.project_transport(encode(envelope((raw,))))
    assert result == module.inspect(tmp_path)
    assert SECRET not in json.dumps(result) and str(tmp_path) not in json.dumps(result)
    assert result["host_or_node_identity_verified"] is False
    assert result["allocation_authority_verified"] is False
    assert result["physical_release_verified"] is False
    assert result["settlement_authorized"] is False


@pytest.mark.parametrize("state", ["Present", "Absent"])
def test_empty_transport_preserves_state_without_proving_release(state):
    result = module.project_transport(encode(envelope((), state)))
    assert result["directory_state"] == state
    assert result["matching_file_count"] == 0
    assert result["execution_enabled"] is False


@pytest.mark.parametrize(
    "payload",
    [
        b"",
        b"\xff",
        b"not JSON",
        b"null",
        b"[]",
        b"true",
        b'{"directory_state":"Present","directory_state":"Absent","total_bytes":0,"raw_files":[]}',
        b'{"directory_state":"Present","total_bytes":0,"raw_files":[],"token":"private"}',
        b'{"directory_state":"Present","total_bytes":0}',
        b"[" * 2000 + b"]" * 2000,
    ],
)
def test_invalid_envelope_has_only_fixed_error(payload):
    with pytest.raises(ValueError, match="^RuntimeImportTransportInvalid$"):
        module.project_transport(payload)


@pytest.mark.parametrize(
    "field,value",
    [
        ("directory_state", "private-path"),
        ("directory_state", []),
        ("total_bytes", True),
        ("total_bytes", -1),
        ("total_bytes", 1.0),
        ("total_bytes", float("nan")),
        ("total_bytes", module.MAX_TOTAL_BYTES + 1),
        ("raw_files", "private-value"),
        ("raw_files", [None]),
        ("raw_files", [True]),
        ("raw_files", ["private-\n-token"]),
        ("raw_files", ["AB=="]),  # Noncanonical padding bits.
        ("raw_files", ["é"]),
        ("raw_files", [""] * (module.MAX_FILES + 1)),
        ("raw_files", ["a" * (4 * ((module.MAX_BYTES + 2) // 3) + 1)]),
    ],
)
def test_bad_fields_cannot_escape_private_transport(field, value):
    payload = envelope()
    payload[field] = value
    with pytest.raises(ValueError, match="^RuntimeImportTransportInvalid$"):
        module.project_transport(encode(payload))


def test_wrong_length_absent_with_fragment_and_oversize_transport():
    for value in (envelope(total=0), envelope((b"",), "Absent")):
        with pytest.raises(ValueError, match="^RuntimeImportTransportInvalid$"):
            module.project_transport(encode(value))
    with pytest.raises(ValueError, match="^RuntimeImportTransportInvalid$"):
        module.project_transport(b" " * (module.MAX_TRANSPORT_BYTES + 1))


def test_decoded_file_and_total_limits():
    for values in ((b"x" * (module.MAX_BYTES + 1),), (b"x" * module.MAX_BYTES,) * 5):
        with pytest.raises(ValueError, match="^RuntimeImportTransportInvalid$"):
            module.project_transport(encode(envelope(values)))


def test_malformed_fragment_keeps_parser_detail_private():
    with pytest.raises(ValueError, match="^RuntimeProfileTomlInvalid$"):
        module.project_transport(encode(envelope((f"a = {SECRET}".encode(),))))


def test_native_program_restarts_with_same_shared_reader(tmp_path):
    (tmp_path / (SECRET + ".toml")).write_bytes(RAW)
    program = module.native_capture_program(tmp_path)
    for _ in range(2):
        captured = subprocess.run(
            [sys.executable, "-I", "-S", "-B", "-c", program],
            capture_output=True,
            check=False,
            timeout=10,
        )
        assert captured.returncode == 0 and captured.stderr == b""
        assert SECRET.encode() not in captured.stdout  # STILL private, not encryption.
        assert module.project_transport(captured.stdout) == module.inspect(tmp_path)


def test_native_error_never_prints_private_path(tmp_path):
    path = tmp_path / SECRET
    path.symlink_to(tmp_path, target_is_directory=True)
    captured = subprocess.run(
        [sys.executable, "-I", "-S", "-B", "-c", module.native_capture_program(path)],
        capture_output=True,
        check=False,
        timeout=10,
    )
    assert captured.returncode == 1 and captured.stdout == b""
    assert captured.stderr == b"RuntimeImportNativeReadFailed\n"


def test_program_creation_has_no_target_directory_or_exec_io(monkeypatch):
    def forbidden(*args, **kwargs):
        raise AssertionError("No target directory or exec access during program creation")

    monkeypatch.setattr(module.os, "open", forbidden)
    monkeypatch.setattr(module.os, "scandir", forbidden)
    monkeypatch.setattr(subprocess, "run", forbidden)
    assert module.native_capture_program("/explicit/approved/path")
    with pytest.raises(ValueError, match="^RuntimeImportInputInvalid$"):
        module.native_capture_program("relative")
