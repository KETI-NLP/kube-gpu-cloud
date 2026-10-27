"""User draft validation is independent of runtime execution and live authorization."""

import copy
import dataclasses
import json
import os
import subprocess
import sys
from datetime import UTC, datetime
from pathlib import Path
from uuid import uuid4

import pytest
from gpu_platform_cli.main import app
from gpu_platform_client.workload_plans import read_document, schema
from gpu_platform_contracts.planning import (
    ADAPTERS,
    DraftError,
    adapters,
    plan_workload,
    revision_document,
)
from gpu_platform_contracts.workloads import PolicySnapshot, WorkloadSpec
from pydantic import ValidationError
from typer.testing import CliRunner

ROOT = Path(__file__).resolve().parents[1]
EXAMPLES = ROOT / "examples/user-workloads"
NOW = datetime(2026, 9, 20, tzinfo=UTC)


def example(name="training"):
    return json.loads((EXAMPLES / f"{name}.json").read_text())


def preview(spec=None, policy=None):
    return plan_workload(spec or example(), policy or example("policy"), now=NOW)


def test_two_user_programs_need_no_new_platform_code():
    batch, training = example("batch"), example()
    a, b = preview(batch), preview(training)
    assert a["revision_sha256"] != b["revision_sha256"]
    assert a["resources"]["gpu"] == 0
    assert b["resources"] == {
        "nodes": 2,
        "gpu": 4,
        "cpu_millicores": 16000,
        "memory_bytes": 34359738368,
    }
    assert b["declared_processes"] == 4
    assert b["resource_upper_bound"] == {"gpu_seconds": 2400, "cpu_millicore_seconds": 9600000}
    for p in (a, b):
        assert p["state"] == "DraftValidatedNotAdmitted"
        assert p["credit_quote"] is None and p["admission_required"] is True
        assert p["execution_enabled"] is p["reservation_created"] is False
        assert p["image_resolution_verified"] is False
        assert p["eta"] == {"state": "unknown", "reason": "NoRuntimeReports"}


def test_arbitrary_model_and_arguments_preserved_without_interpretation(tmp_path):
    spec = example()
    marker = tmp_path / "should-not-exist"
    spec["argv"] = [
        "custom.py",
        "--model",
        "my/third-model",
        "",
        "a b",
        "$(touch " + str(marker) + ")",
        "${HOME}",
        "`id`",
        "한글",
    ]
    before = copy.deepcopy(spec)
    typed = WorkloadSpec.model_validate(spec)
    assert revision_document(typed)["argv"] == spec["argv"]
    result = preview(spec)
    assert spec == before and not marker.exists()
    assert "third-model" not in json.dumps(result)
    assert str(marker) not in json.dumps(result)


def test_digest_stable_for_object_binding_order_and_defaults_only():
    spec = example()
    spec["environment"].append({"name": "ANOTHER", "value": "x"})
    before = preview(spec)["revision_sha256"]
    changed = copy.deepcopy(spec)
    for key in ("images", "environment", "storage_refs"):
        changed[key].reverse()
    changed["checkpoint"] = {"mode": "none", "storage_id": None}
    changed["resources"]["sharing"] = "exclusive"
    assert preview(changed)["revision_sha256"] == before
    changed["argv"].reverse()
    assert preview(changed)["revision_sha256"] != before


def test_schema_defaults_and_nested_revision_are_immutable():
    assert schema()["additionalProperties"] is False
    assert schema(policy=True)["properties"]["ceiling"]
    spec = WorkloadSpec.model_validate(example())
    with pytest.raises(ValidationError):
        spec.resources.nodes = 99
    with pytest.raises(TypeError):
        spec.argv[0] = "changed"
    assert isinstance(spec.environment, tuple)
    # model_copy/construct cannot bypass the next plan's revalidation.
    bad = spec.model_copy(update={"max_allocated_seconds": True})
    with pytest.raises(ValidationError):
        plan_workload(bad)


@pytest.mark.parametrize("value", [True, 1.5, "2", 0, -1, 1025])
def test_nodes_strict_and_bounded(value):
    spec = example()
    spec["resources"]["nodes"] = value
    with pytest.raises(ValidationError):
        preview(spec)


@pytest.mark.parametrize(
    "field,value",
    [
        ("gpu_per_node", -1),
        ("cpu_millicores_per_node", 0),
        ("memory_bytes_per_node", "1024"),
        ("processes_per_node", False),
        ("sharing", "shared"),
    ],
)
def test_resource_contract_boundaries(field, value):
    spec = example()
    spec["resources"][field] = value
    with pytest.raises(ValidationError):
        preview(spec)


@pytest.mark.parametrize(
    "field",
    [
        "privileged",
        "hostNetwork",
        "serviceAccountName",
        "pod_spec",
        "volumes",
        "nodeName",
        "securityContext",
    ],
)
def test_raw_kubernetes_options_not_accepted(field):
    spec = example()
    spec[field] = "untrusted"
    with pytest.raises(ValidationError):
        preview(spec)


@pytest.mark.parametrize(
    "reference",
    [
        "python:latest",
        "ghcr.io/x/y:tag",
        "https://ghcr.io/x/y@sha256:" + "a" * 64,
        "ghcr.io/x/../y@sha256:" + "a" * 64,
        "ghcr.io/x/y@sha256:" + "A" * 64,
        "ghcr.io:99999/x/y@sha256:" + "a" * 64,
    ],
)
def test_unresolved_or_noncanonical_images_rejected(reference):
    spec = example()
    spec["images"][0]["reference"] = reference
    with pytest.raises(ValidationError):
        preview(spec)


@pytest.mark.parametrize(
    "name",
    [
        "RANK",
        "MASTER_ADDR",
        "CUDA_VISIBLE_DEVICES",
        "GPU_PLATFORM_TOKEN",
        "TORCHELASTIC_RUN_ID",
        "LWS_LEADER_ADDRESS",
    ],
)
def test_runtime_environment_cannot_be_overridden(name):
    spec = example()
    spec["environment"].append({"name": name, "value": "spoof"})
    with pytest.raises(ValidationError):
        preview(spec)
    spec["environment"].pop()
    spec["secret_refs"][0]["environment_name"] = name
    with pytest.raises(ValidationError):
        preview(spec)


@pytest.mark.parametrize(
    "path",
    [
        "/",
        "/proc/x",
        "/run",
        "/var/run",
        "/var/run/secrets/x",
        "/data/../outputs",
        "/data/",
        "//data",
        "data",
        "/data\n",
    ],
)
def test_reserved_or_noncanonical_mounts_rejected(path):
    spec = example()
    spec["storage_refs"][0]["mount_path"] = path
    with pytest.raises(ValidationError):
        preview(spec)


def test_ancestor_mount_cannot_hide_behind_lexical_sibling():
    spec = example()
    base = spec["storage_refs"][0]
    spec["storage_refs"] = [
        {**base, "mount_path": p} for p in ("/data", "/data-old", "/data/child")
    ]
    with pytest.raises(ValidationError):
        preview(spec)


@pytest.mark.parametrize(
    "case",
    [
        "duplicate_env",
        "secret_env_collision",
        "duplicate_arch",
        "nul",
        "empty_executable",
        "too_many_args",
        "argv_bytes",
        "environment_bytes",
        "read_only_output",
    ],
)
def test_ambiguous_or_oversized_input_rejected(case):
    spec = example()
    if case == "duplicate_env":
        spec["environment"] *= 2
    elif case == "secret_env_collision":
        spec["secret_refs"][0]["environment_name"] = spec["environment"][0]["name"]
    elif case == "duplicate_arch":
        spec["images"][1]["architecture"] = spec["images"][0]["architecture"]
    elif case == "nul":
        spec["argv"].append("x\x00y")
    elif case == "empty_executable":
        spec["argv"][0] = ""
    elif case == "too_many_args":
        spec["argv"] = ["x"] * 257
    elif case == "argv_bytes":
        spec["argv"] = ["한" * 8192] * 3
    elif case == "environment_bytes":
        spec["environment"] = [{"name": f"V{i}", "value": "한" * 8192} for i in range(3)]
    else:
        spec["storage_refs"][1]["read_only"] = True
    with pytest.raises(ValidationError):
        preview(spec)


@pytest.mark.parametrize(
    "field,code",
    [
        ("nodes", "ResourceCeilingExceeded"),
        ("gpu", "ResourceCeilingExceeded"),
        ("cpu_millicores", "ResourceCeilingExceeded"),
        ("memory_bytes", "ResourceCeilingExceeded"),
        ("max_allocated_seconds", "TimeLimitExceeded"),
    ],
)
def test_limits_compare_totals_inclusive_at_boundary(field, code):
    spec, policy = example(), example("policy")
    exact = {**preview(spec)["resources"], "max_allocated_seconds": 600}
    policy["ceiling"] = exact
    assert preview(spec, policy)["policy_preview"]["revision"] == 1
    policy["ceiling"][field] -= 1
    with pytest.raises(DraftError, match=code):
        preview(spec, policy)


@pytest.mark.parametrize(
    "field,value,code",
    [
        pytest.param("project_id", str(uuid4()), "PolicyScopeMismatch", id="project-id"),
        pytest.param("pool_id", str(uuid4()), "PolicyScopeMismatch", id="pool-id"),
        ("expires_at", NOW.isoformat(), "PolicyExpired"),
        ("allowed_adapters", [], "AdapterNotAllowed"),
        ("allowed_registries", ["ghcr.io.evil"], "ImageRegistryNotAllowed"),
        ("allowed_architectures", ["amd64"], "ArchitectureNotAllowed"),
        ("allowed_gpu_classes", [], "GPUClassNotAllowed"),
        ("allowed_network_profiles", [], "NetworkProfileNotAllowed"),
        ("storage_grants", [], "StorageReferenceNotAllowed"),
        ("secret_grants", [], "SecretReferenceNotAllowed"),
    ],
)
def test_current_snapshot_scope_permissions_and_expiry(field, value, code):
    policy = example("policy")
    policy[field] = value
    with pytest.raises(DraftError, match=code):
        preview(policy=policy)


def test_storage_write_and_secret_key_permissions_not_inferred_from_id():
    policy = example("policy")
    policy["storage_grants"][1]["writable"] = False
    with pytest.raises(DraftError, match="StorageReferenceNotAllowed"):
        preview(policy=policy)
    policy = example("policy")
    policy["secret_grants"][0]["keys"] = ["other"]
    with pytest.raises(DraftError, match="SecretReferenceNotAllowed"):
        preview(policy=policy)


def test_duplicate_grants_and_naive_time_rejected():
    policy = example("policy")
    policy["storage_grants"] *= 2
    with pytest.raises(ValidationError):
        PolicySnapshot.model_validate(policy)
    policy = example("policy")
    policy["expires_at"] = "2030-01-01T00:00:00"
    with pytest.raises(ValidationError):
        preview(policy=policy)
    with pytest.raises(ValueError):
        plan_workload(example(), example("policy"), now=datetime(2026, 9, 20))


@pytest.mark.parametrize(
    "case,code",
    [
        ("adapter", "UnsupportedCapability"),
        ("kind", "UnsupportedCapability"),
        ("nodes", "UnsupportedCapability"),
        ("processes", "UnsupportedProcessLayout"),
        ("gpu_process", "GPUProcessMismatch"),
    ],
)
def test_adapter_capability_diagnostics(case, code):
    spec = example("batch") if case in {"nodes", "processes"} else example()
    if case == "adapter":
        spec["adapter"] = "unknown-v7"
    elif case == "kind":
        spec["kind"] = "serving"
    elif case == "nodes":
        spec["resources"]["nodes"] = 2
    elif case == "processes":
        spec["resources"]["processes_per_node"] = 2
    else:
        spec["resources"]["processes_per_node"] = 1
    with pytest.raises(DraftError, match=code):
        preview(spec)


def test_cpu_distributed_training_and_engine_managed_serving():
    spec = example()
    spec["resources"]["gpu_per_node"] = 0
    spec["resources"].pop("gpu_class")
    assert preview(spec)["declared_processes"] == 4
    spec = example()
    spec.update(kind="serving", adapter="lws-v1")
    spec["resources"]["processes_per_node"] = 1
    result = preview(spec)
    assert result["process_layout"] == "engine-managed"
    assert result["declared_processes"] is None
    assert result["execution_enabled"] is False


def test_checkpoint_is_declared_capability_not_automatic_restore():
    spec = example()
    spec["storage_refs"][1]["purpose"] = "checkpoint"
    spec["checkpoint"] = {"mode": "sdk-v1", "storage_id": spec["storage_refs"][1]["storage_id"]}
    assert preview(spec)["checkpoint_mode"] == "sdk-v1"
    spec["reporting"] = {"mode": "none"}
    with pytest.raises(ValidationError):
        preview(spec)
    spec["reporting"] = {"mode": "sdk-v1"}
    spec.update(kind="serving", adapter="lws-v1")
    spec["resources"]["processes_per_node"] = 1
    with pytest.raises(DraftError, match="UnsupportedCapability"):
        preview(spec)


def test_registry_immutable_and_policy_not_required_for_structure():
    assert plan_workload(example())["policy_preview"] is None
    assert all(a["execution_enabled"] is False for a in adapters()["adapters"])
    with pytest.raises(TypeError):
        ADAPTERS["x"] = ADAPTERS["container-v1"]
    with pytest.raises(dataclasses.FrozenInstanceError):
        ADAPTERS["container-v1"].multiple_nodes = True


@pytest.mark.parametrize(
    "raw",
    [
        b'{"a":1,"a":2}',
        b'{"a":{"b":1,"b":2}}',
        b'{"a":NaN}',
        b"[]",
        pytest.param(b"{}" + b" " * 262144, id="oversized"),
        b"\xff",
        b"{",
    ],
)
def test_bounded_strict_json(raw, tmp_path):
    path = tmp_path / "bad.json"
    path.write_bytes(raw)
    with pytest.raises(ValueError):
        read_document(path)


def test_fifo_is_rejected_without_blocking(tmp_path):
    path = tmp_path / "pipe"
    os.mkfifo(path)
    with pytest.raises(ValueError, match="regular"):
        read_document(path)


def test_offline_cli_never_reads_credentials_or_connects(monkeypatch, tmp_path):
    import gpu_platform_cli.main as main

    def forbidden(*args, **kwargs):
        raise AssertionError("online connection attempted")

    monkeypatch.setattr(main, "connection", forbidden)
    runner = CliRunner()
    prefix = [
        "--token-file",
        str(tmp_path / "absent-token"),
        "--url",
        "https://unreachable.invalid",
        "workload",
    ]
    for args in (
        ["schema"],
        ["schema", "--policy"],
        ["adapters"],
        ["validate", str(EXAMPLES / "batch.json")],
        ["validate", str(EXAMPLES / "training.json"), "--policy", str(EXAMPLES / "policy.json")],
    ):
        result = runner.invoke(app, prefix + args)
        assert result.exit_code == 0, result.output
        assert isinstance(json.loads(result.output), dict)


def test_cli_errors_never_echo_values_keys_or_secret_refs(tmp_path):
    path = tmp_path / "input.json"
    spec = example()
    spec["do-not-print-secret-value"] = "do-not-print-secret-value"
    path.write_text(json.dumps(spec))
    result = CliRunner().invoke(app, ["workload", "validate", str(path)])
    assert result.exit_code == 2
    assert json.loads(result.output)["error"]["code"] == "InvalidWorkloadDocument"
    assert "do-not-print" not in result.output
    spec.pop("do-not-print-secret-value")
    spec["argv"].append("do-not-print-password")
    path.write_text(json.dumps(spec))
    result = CliRunner().invoke(app, ["workload", "validate", str(path)])
    assert result.exit_code == 0 and "do-not-print" not in result.output
    assert spec["secret_refs"][0]["secret_id"] not in result.output


def test_actual_cli_and_client_import_without_server(tmp_path):
    script = """
import sys
class NoServer:
    def find_spec(self, fullname, path=None, target=None):
        if fullname == 'gpu_platform' or fullname.startswith('gpu_platform.'):
            raise AssertionError('server dependency')
sys.meta_path.insert(0, NoServer())
from gpu_platform_cli.main import app
app()
"""
    result = subprocess.run(
        [
            sys.executable,
            "-c",
            script,
            "--token-file",
            str(tmp_path / "missing"),
            "workload",
            "validate",
            str(EXAMPLES / "training.json"),
            "--policy",
            str(EXAMPLES / "policy.json"),
        ],
        capture_output=True,
        text=True,
        timeout=10,
    )
    assert result.returncode == 0, result.stderr
    assert json.loads(result.stdout)["resources"]["gpu"] == 4


def test_cli_schema_diagnostic_paths_are_useful_and_bounded(tmp_path):
    spec = example()
    spec["resources"]["nodes"] = "confidential-value"
    for i in range(20):
        spec["secret-extra-field-" + str(i)] = "confidential-value"
    path = tmp_path / "invalid.json"
    path.write_text(json.dumps(spec))
    result = CliRunner().invoke(app, ["workload", "validate", str(path)])
    assert result.exit_code == 2
    assert "confidential" not in result.output and "secret-extra-field" not in result.output
    error = json.loads(result.output)["error"]
    assert error["issues"][0] == {"path": ["resources", "nodes"], "reason": "int_type"}
    assert len(error["issues"]) == 16 and error["truncated"] is True


def test_cli_policy_diagnostic_and_bad_json(tmp_path):
    spec = example()
    spec["adapter"] = "unsupported-v1"
    path = tmp_path / "spec.json"
    path.write_text(json.dumps(spec))
    result = CliRunner().invoke(app, ["workload", "validate", str(path)])
    assert result.exit_code == 2
    assert json.loads(result.output)["error"]["code"] == "UnsupportedCapability"
    path.write_text('{"x":1,"x":2}')
    result = CliRunner().invoke(app, ["workload", "validate", str(path)])
    assert result.exit_code == 2
    assert json.loads(result.output)["error"]["code"] == "UnreadableOrInvalidJSON"
