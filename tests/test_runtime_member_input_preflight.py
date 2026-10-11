"""Pure declaration rejection before TEST central lookup; no native grant."""

import json
import subprocess
import sys
import types
from concurrent.futures import ThreadPoolExecutor
from copy import deepcopy
from pathlib import Path

import pytest
from gpu_platform_agent import runtime_member_resolution as module
from gpu_platform_agent.runtime_gpu_host_execution import GPUHostExecutionError
from gpu_platform_evidence import canonical
from test_runtime_gpu_host_execution import declaration as declaration
from test_runtime_gpu_host_execution import target as target
from test_runtime_member_resolution_startup import pending, reader

BAD_INPUTS = [
    "cpu-bool",
    "cpu-zero",
    "memory-bool",
    "memory-negative",
    "gpu-bool",
    "gpu-mismatch",
    "devices-empty",
    "devices-duplicate",
    "devices-string",
    "device-uuid",
    "rpc-path",
    "rpc-length",
    "rpc-pin",
    "rpc-timeout",
    "rpc-timeout-bool",
    "rpc-pod-name",
    "rpc-extra",
    "sandbox-base64",
    "create-base64",
    "sandbox-opaque",
    "create-opaque",
    "termination-policy",
]


def invalid(declaration, bad):
    value, member = pending(declaration)
    plan, rpc = value["allocation_plan"], value["rpc"]
    if bad in {"cpu-bool", "cpu-zero", "memory-bool", "memory-negative", "gpu-bool"}:
        name, kind = bad.split("-")
        plan[name] = {"bool": True, "zero": 0, "negative": -1}[kind]
    elif bad == "gpu-mismatch":
        plan["gpu"] += 1
    elif bad.startswith("devices-"):
        kind = bad.split("-")[1]
        plan["device_uuids"] = {
            "empty": [],
            "duplicate": plan["device_uuids"] * 2,
            "string": plan["device_uuids"][0],
        }[kind]
    elif bad == "device-uuid":
        plan["device_uuids"] = ["GPU-invalid"]
    elif bad == "rpc-path":
        rpc["path"] = "relative.sock"
    elif bad == "rpc-length":
        rpc["path"] = "/" + "x" * 107
    elif bad == "rpc-pin":
        rpc["parent_pin"]["inode"] = 0
    elif bad == "rpc-timeout":
        rpc["timeout"] = 61
    elif bad == "rpc-timeout-bool":
        rpc["timeout"] = True
    elif bad == "rpc-pod-name":
        rpc["pod_name"] = "BAD_name"
    elif bad == "rpc-extra":
        rpc["native_authority"] = True
    elif bad.endswith("-base64"):
        rpc[bad.split("-")[0] + "_opaque_base64"] = "not base64!"
    elif bad.endswith("-opaque"):
        # Valid base64 but a malformed CRI/protobuf policy, not a full request.
        rpc[bad.split("-")[0] + "_opaque_base64"] = "////"
    else:
        rpc["termination_mount"] = {"profile": "foreign"}
    return value, member


@pytest.mark.parametrize("bad", BAD_INPUTS)
def test_invalid_independent_inputs_reject_before_central_lookup(declaration, bad):
    value, member = invalid(declaration, bad)
    before = canonical(value)
    remote, queries = reader(member)
    callbacks = []
    with pytest.raises(ValueError):
        module.bind_execution(value, remote, current=lambda: callbacks.append(True))
    assert queries == callbacks == []
    assert canonical(value) == before


@pytest.mark.parametrize("bad", BAD_INPUTS)
def test_new_reader_still_rejects_without_caching_a_valid_declaration(declaration, bad):
    good, _ = pending(declaration)
    module.declaration(good)
    changed, _ = invalid(declaration, bad)
    with pytest.raises(ValueError):
        module.declaration(changed)
    assert canonical(module.declaration(good)) == canonical(good)
    assert good is not module.declaration(good)


def test_competing_invalid_declarations_never_query_or_create_authority(declaration):
    value, member = invalid(declaration, "create-opaque")
    remote, queries = reader(member)
    original = deepcopy(value)

    def reject(_):
        try:
            module.bind_execution(value, remote, current=lambda: None)
        except GPUHostExecutionError:
            return True
        return False

    with ThreadPoolExecutor(max_workers=8) as pool:
        assert all(pool.map(reject, range(32)))
    assert queries == [] and value == original


INDEPENDENT_BAD = [
    ("source.registration_sha256", "bad"),
    ("source.directory_pin.inode", 0),
    ("source.directory_pin.owner", -1),
    ("source.max_age_us", True),
    ("source.transport.token_file", "relative"),
    ("permission.token_file", "relative"),
    ("permission.connect_address", "not-an-address"),
    ("kubernetes.server", "http://kubernetes.invalid"),
    ("kubernetes.server", "https://secret@kubernetes.invalid"),
    ("kubernetes.server", "https://kubernetes.invalid/foreign"),
    ("kubernetes.ca_sha256", "bad"),
    ("kubernetes.token_file", "/tmp/../token"),
    ("kubernetes.cluster_uid", "11111111-1111-4111-8111-111111111111"),
    ("kubernetes.namespace_uid", "bad"),
    ("native.binary", "relative"),
    ("native.binary_sha256", "bad"),
    ("native.anchor_sha256", "bad"),
    ("native.root_pin.mode", 0o40755),
    ("native.root_pin.owner", -1),
    ("native.cri.no_pivot", 1),
    ("sandbox.archive", "relative"),
    ("sandbox.reference", "latest"),
    ("sandbox.cpu_milli", True),
    ("sandbox.memory_bytes", 1),
    ("sandbox.user.image_user", "nul\x00"),
    ("sandbox.user.run_as_user", -1),
    ("sandbox.user.supplemental_groups", [True]),
    ("sandbox.options_base64", "%%%"),
    ("sandbox.layout.directory_pin.inode", 0),
    ("gpu.archive", "relative"),
    ("gpu.runtime_environment", {"KEY": False}),
    ("gpu.mapping.profile", "foreign"),
    ("gpu.mapping.nodes", []),
    ("gpu.mapping.scope.boot_id", "11111111-1111-4111-8111-111111111111"),
    ("gpu.options_base64", ""),
    ("gpu.mounts", [{"destination": "/run", "provider": "foreign"}]),
    ("network.directory", "relative"),
    ("network.directory_pin.inode", 0),
    ("caller.shim_executable_sha256", "bad"),
    ("caller.shim_namespaces", [[True, 1]] * 3),
    ("caller.caller_executable_sha256", "bad"),
    ("caller.argv_prefix", []),
    ("protected_majors", [235, 195]),
    ("protected_majors", [195, 195]),
    ("protected_majors", [True]),
]


def change(value, path, replacement):
    keys = path.split(".")
    field = value
    for key in keys[:-1]:
        field = field[key]
    field[keys[-1]] = deepcopy(replacement)


@pytest.mark.parametrize("path,replacement", INDEPENDENT_BAD, ids=[p for p, _ in INDEPENDENT_BAD])
def test_all_independent_inputs_reject_before_any_member_query(declaration, path, replacement):
    value, member = pending(declaration)
    change(value, path, replacement)
    before = canonical(value)
    remote, queries = reader(member)
    callbacks = []
    with pytest.raises(ValueError):
        module.bind_execution(value, remote, current=lambda: callbacks.append(True))
    assert queries == callbacks == [] and canonical(value) == before


@pytest.mark.parametrize("path,replacement", INDEPENDENT_BAD, ids=[p for p, _ in INDEPENDENT_BAD])
def test_restart_has_no_cached_validity_for_bad_static_input(declaration, path, replacement):
    good, _ = pending(declaration)
    assert canonical(module.declaration(good)) == canonical(good)
    change(good, path, replacement)
    before = canonical(good)
    with pytest.raises(ValueError):
        module.declaration(json.loads(before))
    assert canonical(good) == before


def test_valid_static_declaration_uses_no_IO_or_fabricated_member(declaration, monkeypatch):
    value, _ = pending(declaration)
    before = canonical(value)

    def denied(*_a, **_k):
        raise AssertionError("unexpected IO/member construction")

    monkeypatch.setattr("os.open", denied)
    monkeypatch.setattr("socket.socket", denied)
    monkeypatch.setattr("gpu_platform_agent.runtime_gpu_host_execution._target", denied)
    assert canonical(module.declaration(value)) == before
    assert canonical(value) == before


def test_32_competing_invalid_native_inputs_never_contact_central(declaration):
    value, member = pending(declaration)
    value["native"]["root_pin"]["inode"] = 0
    remote, queries = reader(member)
    callbacks = []

    def rejected(_):
        try:
            module.bind_execution(value, remote, current=lambda: callbacks.append(True))
        except ValueError:
            return True
        return False

    with ThreadPoolExecutor(max_workers=8) as pool:
        assert all(pool.map(rejected, range(32)))
    assert queries == callbacks == []


def test_baseline_native_error_occurs_after_query_but_current_rejects_before(declaration):
    repo = Path(__file__).resolve().parents[1]
    original = subprocess.check_output(
        [
            "git",
            "show",
            "f26321c:packages/agent/src/gpu_platform_agent/runtime_member_resolution.py",
        ],
        cwd=repo,
    )
    baseline = types.ModuleType("baseline_member_resolution")
    exec(compile(original, "<baseline-original-member-resolution>", "exec"), vars(baseline))
    value, member = pending(declaration)
    value["native"]["binary"] = "relative"
    remote, calls = reader(member)
    with pytest.raises(ValueError):
        baseline.bind_execution(value, remote, current=lambda: None)
    assert calls == [value["member_selector"]]
    remote, calls = reader(member)
    with pytest.raises(ValueError):
        module.bind_execution(value, remote, current=lambda: None)
    assert calls == []


def test_new_isolated_process_rejects_native_error_without_retry_or_member(declaration, tmp_path):
    value, _ = pending(declaration)
    value["native"]["binary"] = "relative"
    path = tmp_path / "private-input.json"
    path.write_bytes(canonical(value))
    code = """import json,sys
from gpu_platform_agent.runtime_member_resolution import declaration
try:declaration(json.load(open(sys.argv[1])))
except ValueError:print('StaticInputRejectedNoEffects')
else:raise AssertionError('bad static input accepted')
"""
    result = subprocess.run(
        [sys.executable, "-I", "-B", "-c", code, str(path)], capture_output=True
    )
    assert result.returncode == 0 and result.stdout == b"StaticInputRejectedNoEffects\n"


@pytest.mark.parametrize(
    "path,replacement",
    [
        ("driver.library", "/tmp/not-driver.so"),
        ("driver.library_sha256", "bad"),
        ("driver.driver_version", "bad"),
        ("driver.scope.boot_id", "11111111-1111-4111-8111-111111111111"),
        ("infrastructure.participants", []),
        ("infrastructure.scope.node_uid", "11111111-1111-4111-8111-111111111111"),
        ("protected_majors", [235]),
        ("release_sources.physical_release.session_id", "bad"),
        ("release_sources.physical_release.source.key_file", "relative"),
        ("release_sources.physical_release.source.transport.token_file", "relative"),
    ],
)
def test_release_and_infrastructure_preflight_rejects_before_central(
    declaration, path, replacement
):
    from test_runtime_gpu_release_sources import v3

    value, member = pending(v3(declaration))
    assert canonical(module.declaration(value)) == canonical(value)
    change(value, path, replacement)
    remote, queries = reader(member)
    callbacks = []
    with pytest.raises(ValueError):
        module.bind_execution(value, remote, current=lambda: callbacks.append(True))
    assert queries == callbacks == []


@pytest.mark.parametrize(
    "alias", ["layout", "journal", "devices", "release-key", "release-session"]
)
def test_cross_input_aliases_and_device_mismatch_fail_without_query(declaration, alias):
    from test_runtime_gpu_release_sources import v3

    value, member = pending(v3(declaration))
    if alias == "layout":
        value["gpu"]["layout"]["directory"] = value["sandbox"]["layout"]["directory"]
    elif alias == "journal":
        value["gpu"]["journal_directory"] = value["sandbox"]["journal_directory"]
    elif alias == "devices":
        value["allocation_plan"]["device_uuids"] = ["GPU-11111111-1111-4111-8111-111111111111"]
    else:
        fields = value["release_sources"]
        if alias == "release-key":
            fields["physical_release"]["source"]["key_file"] = fields["launch_fence"]["source"][
                "key_file"
            ]
        else:
            fields["physical_release"]["session_id"] = fields["launch_fence"]["session_id"]
    remote, queries = reader(member)
    with pytest.raises(ValueError):
        module.bind_execution(value, remote, current=lambda: None)
    assert queries == []
