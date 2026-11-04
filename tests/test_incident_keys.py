"""Original binary material stays unchanged; CLI text compatibility is explicit."""

import hashlib
import json
import sys
from uuid import uuid4

import pytest
from gpu_platform_agent import incident_driver, incident_maintenance, incident_reboot
from gpu_platform_agent.incident_keys import decode_private_key
from gpu_platform_evidence import canonical
from gpu_platform_evidence.node_observation import public_key
from test_runtime_release_material import declared as declared


@pytest.mark.parametrize(
    "raw",
    [bytes(range(32)), bytes([0xFF]) * 32, bytes(32), b" " + bytes(range(30)) + b"\n"],
)
def test_original_binary_source_key_is_not_decoded_or_stripped(raw):
    before = hashlib.sha256(raw).hexdigest()
    assert decode_private_key(raw) == raw.hex()
    assert public_key(decode_private_key(raw)) == public_key(raw.hex())
    assert hashlib.sha256(raw).hexdigest() == before


def test_existing_release_material_wire_key_is_usable_without_rekey_or_copy(declared):
    from pathlib import Path

    from gpu_platform_agent import runtime_release_material as material

    result = material.prepare(declared)
    path = Path(result["material"]["directory"]) / "private.key"
    raw = path.read_bytes()
    assert len(raw) == 32
    key = incident_driver.read_key(path, persistent=False)
    registration = material.core._load(result["material"], "release")[0]
    assert public_key(key) == registration["registration"]["public_key"]
    assert path.read_bytes() == raw and key.encode() not in canonical(result)


@pytest.mark.parametrize("suffix", [b"", b"\n", b"\r\n", b" " * 64])
@pytest.mark.parametrize("upper", [False, True])
def test_legacy_hex_key_remains_compatible_and_normalizes_only_in_memory(suffix, upper):
    key = bytes(range(32)).hex()
    raw = (key.upper() if upper else key).encode() + suffix
    assert decode_private_key(raw) == key


@pytest.mark.parametrize(
    "raw",
    [
        b"",
        b"x" * 31,
        b"x" * 33,
        b"a" * 63,
        b"a" * 65,
        b"g" * 64,
        b"\xff" * 64,
        b"0" * 129,
        bytearray(32),
        "a" * 64,
        None,
        b"0" * 32 + b" " + b"0" * 31,
        b"-----BEGIN PRIVATE KEY-----",
    ],
)
def test_invalid_key_error_contains_no_input_bytes(raw):
    with pytest.raises(ValueError) as error:
        decode_private_key(raw)
    assert str(error.value) == "IncidentSigningKeyInvalid"
    assert error.value.__suppress_context__


@pytest.mark.parametrize("encoding", ["binary", "hex"])
def test_driver_reads_original_file_without_rewriting_and_keeps_persistent_path_gate(
    tmp_path, encoding
):
    raw = bytes(range(32))
    path = tmp_path / "private.key"
    path.write_bytes(raw if encoding == "binary" else raw.hex().encode())
    path.chmod(0o600)
    before = path.read_bytes()
    assert incident_driver.read_key(path, persistent=False) == raw.hex()
    assert path.read_bytes() == before
    with pytest.raises(ValueError):
        incident_driver.read_key(path, persistent=True)


@pytest.mark.parametrize("fault", ["group", "symlink", "hardlink", "relative", "empty", "large"])
def test_binary_format_does_not_bypass_existing_private_file_checks(tmp_path, fault):
    path = tmp_path / "private.key"
    original = bytes(range(32))
    path.write_bytes(original)
    path.chmod(0o600)
    selected = path
    if fault == "group":
        path.chmod(0o640)
    elif fault == "symlink":
        selected = tmp_path / "alias"
        selected.symlink_to(path)
    elif fault == "hardlink":
        import os

        os.link(path, tmp_path / "alias")
    elif fault == "relative":
        selected = "relative-private.key"
    elif fault == "empty":
        path.write_bytes(b"")
    else:
        path.write_bytes(b"x" * 129)
    before = path.read_bytes()
    with pytest.raises(ValueError):
        incident_driver.read_key(selected, persistent=False)
    assert path.read_bytes() == before


@pytest.mark.parametrize("encoding", ["binary", "hex"])
def test_maintenance_CLI_keeps_original_key_and_signed_journal_across_restart(
    tmp_path, monkeypatch, capsys, encoding
):
    from test_incident_maintenance import snapshot

    raw = bytes(range(32))
    key_path = tmp_path / "private.key"
    key_path.write_bytes(raw if encoding == "binary" else raw.hex().encode())
    key_path.chmod(0o600)
    before = key_path.read_bytes()
    binding = dict(
        profile="incident-kernel-epoch-maintenance/v1",
        incident_id=str(uuid4()),
        request_sha256="a" * 64,
        cluster_uid=str(uuid4()),
        node_uid=str(uuid4()),
        before_boot_id=str(uuid4()),
        devices=["GPU-" + str(uuid4())],
    )
    path = tmp_path / "binding.json"
    path.write_bytes(canonical(binding))
    path.chmod(0o600)
    monkeypatch.setattr(incident_maintenance, "host_snapshot", lambda value: snapshot(value))
    journal = tmp_path / "journal"
    prefix = [
        "incident-maintenance",
        "before",
        "--directory",
        str(journal),
        "--binding",
        str(path),
        "--key-file",
        str(key_path),
        "--create",
        "--output",
        str(tmp_path / "before.json"),
    ]
    monkeypatch.setattr(sys, "argv", prefix)
    incident_maintenance.main()
    first = json.loads(capsys.readouterr().out)
    bundle = (tmp_path / "before.json").read_bytes()
    monkeypatch.setattr(
        sys,
        "argv",
        [
            "incident-maintenance",
            "status",
            "--directory",
            str(journal),
            "--binding",
            str(path),
            "--key-file",
            str(key_path),
            "--output",
            str(tmp_path / "status.json"),
        ],
    )
    incident_maintenance.main()
    assert json.loads(capsys.readouterr().out) == first
    assert (tmp_path / "status.json").read_bytes() == bundle
    assert key_path.read_bytes() == before and raw.hex().encode() not in bundle


@pytest.mark.parametrize("encoding", ["binary", "hex"])
def test_reboot_CLI_decodes_same_original_key_before_fixed_dispatch_only(
    tmp_path, monkeypatch, capsys, encoding
):
    raw = bytes(range(32))
    key_path = tmp_path / "private.key"
    key_path.write_bytes(raw if encoding == "binary" else raw.hex().encode())
    key_path.chmod(0o600)
    before = key_path.read_bytes()
    binding = tmp_path / "binding.json"
    binding.write_bytes(b"{}")
    binding.chmod(0o600)
    token = tmp_path / "operator.token"
    token.write_bytes(b"TEST-operator")
    token.chmod(0o600)
    calls = []

    def dispatch(directory, value, key, remote, binary, reason):
        assert key == raw.hex() and type(remote) is incident_reboot.IncidentRebootRemote
        calls.append((directory, value, binary, reason))
        return dict(hardware_operation_performed=False, TEST=True)

    monkeypatch.setattr(incident_reboot, "dispatch", dispatch)
    monkeypatch.setattr(
        sys,
        "argv",
        [
            "incident-reboot",
            "--directory",
            str(tmp_path / "journal"),
            "--binding",
            str(binding),
            "--key-file",
            str(key_path),
            "--deployment-id",
            str(uuid4()),
            "--revision",
            "1",
            "--key",
            "TEST",
            "--reason",
            "TEST",
            "--systemctl-sha256",
            "a" * 64,
            "--server",
            "http://127.0.0.1",
            "--token-file",
            str(token),
        ],
    )
    incident_reboot.main()
    output = capsys.readouterr().out
    assert len(calls) == 1 and not json.loads(output)["hardware_operation_performed"]
    assert raw.hex() not in output and key_path.read_bytes() == before
