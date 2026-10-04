import hashlib
import json
import os
import socket
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor

import pytest

from scripts import inspect_release_pilot_runtime as module

SECRET = "fixture-private-registry-token-never-print"
CONFIG = f'''version = 3
imports = ["/private/{SECRET}/*.toml"]
required_plugins = ["io.containerd.cri.v1.runtime"]
disabled_plugins = []
[plugins.'io.containerd.nri.v1.nri']
disable = false
disable_connections = false
socket_path = "/run/nri/nri.sock"
plugin_path = "/opt/nri/plugins"
plugin_config_path = "/etc/nri/conf.d"
[plugins.'io.containerd.nri.v1.nri'.default_validator]
enable = true
required_plugins = ["01-platform-fence", "{SECRET}"]
tolerate_missing_plugins_annotation = "{SECRET}"
[plugins.'io.containerd.cri.v1.runtime'.containerd]
default_runtime_name = "nvidia"
[plugins.'io.containerd.cri.v1.runtime'.containerd.runtimes.nvidia]
runtime_type = "io.containerd.runc.v2"
[plugins.'io.containerd.cri.v1.runtime'.containerd.runtimes.nvidia.options]
BinaryName = "/usr/local/nvidia/toolkit/nvidia-container-runtime"
SystemdCgroup = true
[plugins.'io.containerd.cri.v1.runtime'.containerd.runtimes.'{SECRET}']
runtime_type = "{SECRET}"
[plugins.'io.containerd.cri.v1.images'.registry.configs.'private.example'.auth]
password = "{SECRET}"
username = "{SECRET}"
identitytoken = "{SECRET}"
'''.encode()


def checksum(raw):
    return hashlib.sha256(raw).hexdigest()


@pytest.fixture
def private_config(tmp_path):
    path = tmp_path / "config.toml"
    path.write_bytes(CONFIG)
    path.chmod(0o600)
    return path


def test_known_selected_fields_do_not_export_imports_unknown_names_or_registry_credentials():
    result = module.project(CONFIG, checksum(CONFIG))
    assert result["nri"]["disable"] is False
    assert result["nri"]["socket_path"] == {
        "declared": True,
        "recognized_value": "/run/nri/nri.sock",
    }
    assert result["nri"]["default_validator"] == {
        "table_declared": True,
        "enable": True,
        "required_nri_plugin_count": 2,
        "missing_plugin_tolerance_annotation_declared": True,
    }
    assert result["root_required_plugin_count"] == 1
    assert result["imports_declared_count"] == 1 and result["imports_resolved"] is False
    assert result["import_scope"] == {
        "recognized_patterns": [],
        "unrecognized_count": 1,
        "paths_normalized": False,
        "glob_expanded": False,
        "imported_files_read": 0,
        "additional_read_authorized": False,
    }
    assert result["other_runtime_handler_count"] == 1
    assert result["recognized_runtime_handlers"] == [
        {
            "name": "nvidia",
            "runtime_type": {"declared": True, "recognized_value": "io.containerd.runc.v2"},
            "runtime_path": {"declared": False, "recognized_value": None},
            "binary_name": {
                "declared": True,
                "recognized_value": "/usr/local/nvidia/toolkit/nvidia-container-runtime",
            },
            "systemd_cgroup": True,
        }
    ]
    assert SECRET not in json.dumps(result)
    assert result["input_sha256"] == checksum(CONFIG) and result["input_bytes"] == len(CONFIG)


def test_omission_does_not_invent_enabled_disabled_or_validator_defaults():
    raw = b"version = 3\n"
    result = module.project(raw, checksum(raw))
    assert result["nri"]["table_declared"] is False
    assert result["nri"]["disable"] is None
    assert result["nri"]["disable_connections"] is None
    assert result["nri"]["default_validator"]["enable"] is None
    assert result["nri"]["default_validator"]["table_declared"] is False
    assert result["default_runtime"] == {"declared": False, "recognized_value": None}
    assert result["omitted_defaults_are_unknown"] is True
    assert result["runtime_binary_or_active_config_verified"] is False


@pytest.mark.parametrize("pattern", sorted(module.KNOWN_IMPORT_PATTERNS))
def test_import_scope_reports_only_exact_known_patterns_without_following(pattern, monkeypatch):
    raw = ("version = 3\nimports = " + json.dumps([pattern]) + "\n").encode()

    def forbidden(*args, **kwargs):
        raise AssertionError("Imports must not cause filesystem or process access")

    monkeypatch.setattr(os, "open", forbidden)
    monkeypatch.setattr(subprocess, "run", forbidden)
    monkeypatch.setattr(socket, "socket", forbidden)
    result = module.project(raw, checksum(raw))
    assert result["import_scope"]["recognized_patterns"] == [{"index": 0, "pattern": pattern}]
    assert result["import_scope"]["unrecognized_count"] == 0
    assert result["import_scope"]["additional_read_authorized"] is False
    assert result["import_scope"]["imported_files_read"] == 0
    assert result["imports_resolved"] is False
    assert result["allocation_authority_verified"] is result["launch_fence_verified"] is False


@pytest.mark.parametrize(
    "pattern",
    [
        "../config.d/*.toml",
        "config.d/../config.d/*.toml",
        "config.d//*.toml",
        "config.d/*.toml/",
        "config.d/?.toml",
        "config.d/[a-z]*.toml",
        "config.d/{a,b}.toml",
        "config.d/*.TOML",
        "config.d/*.toml\x00",
        "config.d/*.toml\n" + SECRET,
        "/var/lib/rancher/rke2/agent/etc/containerd/config.d/" + SECRET + ".toml",
        "https://private.example/" + SECRET,
        "file:///etc/containerd/conf.d/*.toml",
    ],
)
def test_import_scope_does_not_normalize_lookalikes_or_echo_arbitrary_strings(pattern):
    raw = ("version = 3\nimports = " + json.dumps([pattern]) + "\n").encode()
    result = module.project(raw, checksum(raw))
    assert result["import_scope"]["recognized_patterns"] == []
    assert result["import_scope"]["unrecognized_count"] == 1
    assert result["import_scope"]["paths_normalized"] is False
    assert SECRET not in json.dumps(result)


def test_import_scope_preserves_occurrence_order_and_never_deduplicates():
    pattern = "config.d/*.toml"
    imports = ["/private/" + SECRET, pattern, "./config.d/*.toml", pattern]
    raw = ("version = 3\nimports = " + json.dumps(imports) + "\n").encode()
    result = module.project(raw, checksum(raw))
    assert result["imports_declared_count"] == 4
    assert result["import_scope"]["recognized_patterns"] == [
        {"index": 1, "pattern": pattern},
        {"index": 2, "pattern": "./config.d/*.toml"},
        {"index": 3, "pattern": pattern},
    ]
    assert result["import_scope"]["unrecognized_count"] == 1
    assert SECRET not in json.dumps(result)


def test_maximum_import_scope_is_bounded_and_not_an_import_merge():
    imports = ["config.d/*.toml"] * 256
    raw = ("version = 3\nimports = " + json.dumps(imports) + "\n").encode()
    result = module.project(raw, checksum(raw))
    assert len(result["import_scope"]["recognized_patterns"]) == 256
    assert result["imports_resolved"] is False
    assert result["runtime_binary_or_active_config_verified"] is False


@pytest.mark.parametrize(
    "text",
    [
        'imports = ["/tmp/host-secret"]',
        'required_plugins = ["platform-fence"]',
        'disabled_plugins = ["io.containerd.nri.v1.nri"]',
        "execution_enabled = true\nsettlement_authorized = true\nphysical_release_verified = true",
        "[plugins.'io.containerd.nri.v1.nri'.default_validator]\nenable = true\nrequired_plugins = ['fence']",
    ],
)
def test_even_enforcing_looking_declarations_never_prove_any_authority(text):
    raw = ("version = 3\n" + text).encode()
    result = module.project(raw, checksum(raw))
    flags = (
        "runtime_binary_or_active_config_verified",
        "host_or_node_identity_verified",
        "allocation_authority_verified",
        "launch_fence_verified",
        "independent_deadline_verified",
        "physical_release_verified",
        "accounting_eligible",
        "settlement_authorized",
        "execution_enabled",
    )
    assert all(result[key] is False for key in flags)
    assert result["network_requests"] == result["file_writes"] == 0


@pytest.mark.parametrize(
    "section,key",
    [
        ("", "imports"),
        ("", "required_plugins"),
        ("", "disabled_plugins"),
        ("plugins.'io.containerd.nri.v1.nri'.default_validator", "required_plugins"),
    ],
)
@pytest.mark.parametrize(
    "value", ["true", "'secret'", "[1]", "[" + ",".join("'x'" for _ in range(257)) + "]"]
)
def test_bounded_string_lists_reject_wrong_types_without_echo(section, key, value):
    text = "version = 3\n" + ("[" + section + "]\n" if section else "") + key + " = " + value
    raw = text.encode()
    with pytest.raises(ValueError, match="^RuntimeProfileInputInvalid$"):
        module.project(raw, checksum(raw))


@pytest.mark.parametrize(
    "text",
    [
        "version = true",
        "version = 2",
        "version = '3'",
        "version = 4",
        "",
        "version = 3\nplugins = []",
        "version = 3\n[plugins]\n'io.containerd.nri.v1.nri' = false",
        "version = 3\n[plugins.'io.containerd.nri.v1.nri']\ndisable = 'false'",
        "version = 3\n[plugins.'io.containerd.nri.v1.nri']\ndisable_connections = 0",
        "version = 3\n[plugins.'io.containerd.nri.v1.nri']\nsocket_path = true",
        "version = 3\n[plugins.'io.containerd.nri.v1.nri']\ndefault_validator = 'secret'",
        "version = 3\n[plugins.'io.containerd.nri.v1.nri'.default_validator]\nenable = 1",
        "version = 3\n[plugins.'io.containerd.cri.v1.runtime'.containerd]\nruntimes = []",
        "version = 3\n[plugins.'io.containerd.cri.v1.runtime'.containerd.runtimes]\nrunc = false",
        "version = 3\n[plugins.'io.containerd.cri.v1.runtime'.containerd.runtimes.runc]\noptions = false",
        "version = 3\n[plugins.'io.containerd.cri.v1.runtime'.containerd.runtimes.runc.options]\nSystemdCgroup = 1",
    ],
)
def test_invalid_selected_shapes_are_safe_failures(text):
    raw = text.encode()
    with pytest.raises(ValueError, match="^RuntimeProfileInputInvalid$"):
        module.project(raw, checksum(raw))


@pytest.mark.parametrize(
    "text",
    [
        f"[plugins.'io.containerd.nri.v1.nri']\nsocket_path = '{SECRET}'",
        f"[plugins.'io.containerd.cri.v1.runtime'.containerd]\ndefault_runtime_name = '{SECRET}'",
        f"[plugins.'io.containerd.cri.v1.runtime'.containerd.runtimes.runc]\nruntime_type = '{SECRET}'\nruntime_path = '{SECRET}'",
        f"[plugins.'io.containerd.cri.v1.runtime'.containerd.runtimes.nvidia.options]\nBinaryName = '{SECRET}'",
    ],
)
def test_unknown_values_in_selected_fields_are_not_echoed(text):
    raw = ("version = 3\n" + text).encode()
    assert SECRET not in json.dumps(module.project(raw, checksum(raw)))


@pytest.mark.parametrize(
    "raw", [b"\xff", b"version = 3\nsecret = '" + SECRET.encode(), b"version = 3\nversion = 3"]
)
def test_parser_errors_do_not_include_secret_lines(raw):
    with pytest.raises(ValueError, match="^RuntimeProfileTomlInvalid$") as caught:
        module.project(raw, checksum(raw))
    assert SECRET not in str(caught.value)
    assert caught.value.__suppress_context__ is True


def test_sha_and_size_are_checked_before_toml_parsing():
    with pytest.raises(ValueError, match="^RuntimeProfileDigestMismatch$"):
        module.project(b"private invalid TOML", "0" * 64)
    for raw in (b"", b"x" * (module.MAX_BYTES + 1), "version = 3"):
        with pytest.raises(ValueError, match="^RuntimeProfileInputInvalid$"):
            module.project(raw, "0" * 64)


@pytest.mark.parametrize("digest", [None, True, "", "a" * 63, "A" * 64, "g" * 64, SECRET])
def test_digest_validation_precedes_file_access(monkeypatch, digest):
    def forbidden(*args):
        raise AssertionError("input opened before digest validation")

    monkeypatch.setattr(module, "_private_regular", forbidden)
    with pytest.raises(ValueError, match="^RuntimeProfileInputInvalid$"):
        module.inspect("/not-opened", digest)


@pytest.mark.parametrize(
    "kind", ["symlink", "hardlink", "fifo", "directory", "public", "empty", "oversize"]
)
def test_private_nonblocking_regular_single_link_size_contract(private_config, kind):
    path = private_config
    if kind == "symlink":
        path = path.parent / "link"
        path.symlink_to(private_config)
    elif kind == "hardlink":
        os.link(path, path.parent / "extra-link")
    elif kind == "fifo":
        path = path.parent / "fifo"
        os.mkfifo(path, 0o600)
    elif kind == "directory":
        path = path.parent
    elif kind == "public":
        path.chmod(0o644)
    elif kind == "empty":
        path.write_bytes(b"")
    else:
        path.write_bytes(b"x" * (module.MAX_BYTES + 1))
    with pytest.raises(ValueError):
        module.inspect(path, checksum(CONFIG))


@pytest.mark.parametrize("change", ["bytes", "permissions", "link", "mtime"])
def test_same_descriptor_read_races_fail_without_leaking_or_writing(
    private_config, monkeypatch, change
):
    original = os.read
    changed = False

    def racing_read(fd, size):
        nonlocal changed
        result = original(fd, size)
        if not changed:
            changed = True
            if change == "bytes":
                private_config.write_bytes(CONFIG + b"# changed\n")
            elif change == "permissions":
                private_config.chmod(0o644)
            elif change == "link":
                os.link(private_config, private_config.parent / "another-link")
            else:
                info = private_config.stat()
                os.utime(private_config, ns=(info.st_atime_ns, info.st_mtime_ns + 1000000))
        return result

    monkeypatch.setattr(module.os, "read", racing_read)
    with pytest.raises(ValueError, match="^RuntimeProfileInputChanged$"):
        module.inspect(private_config, checksum(CONFIG))


def test_same_bytes_restarted_concurrent_readers_are_deterministic_and_do_not_resolve_imports(
    private_config, monkeypatch
):
    def forbidden(*args, **kwargs):
        raise AssertionError("network or external process used")

    monkeypatch.setattr(subprocess, "run", forbidden)
    monkeypatch.setattr(socket, "socket", forbidden)
    monkeypatch.setattr(socket, "create_connection", forbidden)
    expected = module.inspect(private_config, checksum(CONFIG))
    with ThreadPoolExecutor(max_workers=8) as pool:
        results = list(
            pool.map(lambda _: module.inspect(private_config, checksum(CONFIG)), range(32))
        )
    assert all(result == expected for result in results)
    assert private_config.read_bytes() == CONFIG
    assert list(private_config.parent.iterdir()) == [private_config]


def test_native_cli_restarts_and_failure_outputs_are_secret_free(private_config):
    args = [
        sys.executable,
        "-m",
        "scripts.inspect_release_pilot_runtime",
        "--config-file",
        str(private_config),
        "--expected-sha256",
        checksum(CONFIG),
    ]
    first = subprocess.run(args, capture_output=True, text=True, timeout=10, check=False)
    second = subprocess.run(args, capture_output=True, text=True, timeout=10, check=False)
    assert first.returncode == second.returncode == 0
    assert first.stdout == second.stdout and first.stderr == second.stderr == ""
    assert json.loads(first.stdout) == module.inspect(private_config, checksum(CONFIG))
    assert SECRET not in first.stdout
    private_config.write_bytes(b"version = 3\nprivate='" + SECRET.encode())
    args[-1] = checksum(private_config.read_bytes())
    failed = subprocess.run(args, capture_output=True, text=True, timeout=10, check=False)
    assert failed.returncode == 1 and failed.stdout == ""
    assert json.loads(failed.stderr) == {"error": "RuntimeProfileTomlInvalid"}
    assert SECRET not in failed.stderr


def test_unrecognized_exception_details_are_never_reported(private_config, monkeypatch, capsys):
    def unexpected(*args):
        raise ValueError(SECRET)

    monkeypatch.setattr(module, "inspect", unexpected)
    assert (
        module.main(["--config-file", str(private_config), "--expected-sha256", checksum(CONFIG)])
        == 1
    )
    captured = capsys.readouterr()
    assert captured.out == ""
    assert json.loads(captured.err) == {"error": "RuntimeProfileInspectionFailed"}
    assert SECRET not in captured.err
