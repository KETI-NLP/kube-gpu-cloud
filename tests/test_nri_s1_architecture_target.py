"""Declared architecture does not replace current exact node identity or rights."""

import json
from copy import deepcopy
from uuid import uuid4

import pytest
from gpu_platform_agent.nri_s1_pilot_transport import PilotTLSConfig
from gpu_platform_agent.nri_s1_review import validate_pilot_target
from test_nri_s1_secure_import_lifecycle import API, SUBJECT, create_all, delete_all
from test_probe_nri_s1_pilot_target import Runner, s1_scope_scenario
from test_render_nri_s1_secure_import import options, target

from scripts import nri_s1_secure_import_lifecycle as lifecycle
from scripts import probe_nri_s1_pilot_target as probe
from scripts import render_nri_s1_secure_import as render


def arch_target(arch="arm64"):
    return {**target(), "contract": render.TARGET_ARCH_CONTRACT, "architecture": arch}


@pytest.mark.parametrize("arch", ["amd64", "arm64"])
def test_v3_loaders_and_current_snapshot_require_declared_architecture(tmp_path, arch):
    value = arch_target(arch)
    path = tmp_path / "target.json"
    path.write_text(json.dumps(value))
    path.chmod(0o600)
    assert render.load_target(path) == probe._target(path) == value
    assert validate_pilot_target(value) == (
        value["system_namespace"],
        value["trial_namespace"],
        value["node"],
    )
    config = PilotTLSConfig(
        value, ca_file=str(tmp_path / "ca.pem"), token_file=str(tmp_path / "token")
    )
    assert config.target == value and config["server"] == value["server"]
    api = API(value)
    api.node["status"]["nodeInfo"]["architecture"] = arch
    snapshot, _ = lifecycle._target_snapshot(api, value)
    assert snapshot["architecture"] == arch and snapshot["ready"]
    assert all(method == "GET" for method, _ in api.calls)


@pytest.mark.parametrize("bad", [None, "", "ARM64", "riscv64", True, 1, []])
def test_v3_missing_or_invalid_architecture_is_not_auto_adopted(tmp_path, bad):
    value = arch_target()
    value["architecture"] = bad
    path = tmp_path / "target.json"
    path.write_text(json.dumps(value))
    path.chmod(0o600)
    for loader in (render.load_target, probe._target):
        with pytest.raises(ValueError):
            loader(path)
    with pytest.raises(ValueError):
        validate_pilot_target(value)


def test_v3_omission_and_legacy_extra_field_are_rejected(tmp_path):
    path = tmp_path / "target.json"
    for value in (
        {k: v for k, v in arch_target().items() if k != "architecture"},
        {**target(), "architecture": "amd64"},
    ):
        path.write_text(json.dumps(value))
        path.chmod(0o600)
        for loader in (render.load_target, probe._target):
            with pytest.raises(ValueError):
                loader(path)


@pytest.mark.parametrize("kind", ["arch", "boot", "node", "uid", "runtime", "ready", "pressure"])
def test_current_arm_node_drift_refuses_before_any_mutation(kind):
    value = arch_target()
    api = API(value)
    api.node["status"]["nodeInfo"]["architecture"] = "arm64"
    if kind == "arch":
        api.node["status"]["nodeInfo"]["architecture"] = "amd64"
    elif kind == "boot":
        api.node["status"]["nodeInfo"]["bootID"] = str(uuid4())
    elif kind == "node":
        api.node["metadata"]["name"] = "replacement"
    elif kind == "uid":
        api.node["metadata"]["uid"] = str(uuid4())
    elif kind == "runtime":
        api.node["status"]["nodeInfo"]["containerRuntimeVersion"] = "containerd://other"
    else:
        api.node["status"]["conditions"][0 if kind == "ready" else 1]["status"] = (
            "False" if kind == "ready" else "True"
        )
    with pytest.raises(ValueError, match="SecureImportLifecycleTargetChanged"):
        lifecycle._target_snapshot(api, value)
    assert all(method == "GET" for method, _ in api.calls)


def test_legacy_v2_still_rejects_arm_node_without_v3_declaration():
    value = target()
    api = API(value)
    api.node["status"]["nodeInfo"]["architecture"] = "arm64"
    with pytest.raises(ValueError, match="SecureImportLifecycleTargetChanged"):
        lifecycle._target_snapshot(api, value)
    assert render.target_architecture(value) == "amd64"


@pytest.mark.parametrize("arch", ["amd64", "arm64"])
def test_v3_original_journal_create_restart_original_uid_cleanup(tmp_path, arch):
    value = arch_target(arch)
    plan = tmp_path / "plan"
    render.write_plan(plan, render.render_plan(**options(target=value)), target=value)
    directory = tmp_path / "journal"
    directory.mkdir(mode=0o700)
    attempt = str(uuid4())
    api = API(value)
    api.node["status"]["nodeInfo"]["architecture"] = arch
    journal = lifecycle.SecureImportLifecycleJournal(directory, plan, value, attempt, SUBJECT)
    create_all(api, journal)
    journal.close()
    journal = lifecycle.SecureImportLifecycleJournal(directory, plan, value, attempt, SUBJECT)
    delete_all(api, journal)
    result = journal.snapshot()
    assert (
        result["ephemeral_objects_cleanup_complete"]
        and not result["physical_gpu_release_verified"]
        and not result["node_image_import_verified"]
    )
    journal.close()
    assert api.objects == {}


@pytest.mark.parametrize("drift", [False, True])
def test_v3_probe_checks_architecture_in_both_readonly_rounds(tmp_path, drift):
    kube, path, pins, responses = s1_scope_scenario(tmp_path)
    pins.update(contract=probe.S1_ARCH_SCOPE_CONTRACT, architecture="arm64")
    path.write_text(json.dumps(pins))
    path.chmod(0o600)
    for row in responses:
        if row.get("kind") == "Node":
            row["status"]["nodeInfo"]["architecture"] = "arm64"
    if drift:
        responses[-1] = deepcopy(responses[-1])
        responses[-1]["status"]["nodeInfo"]["architecture"] = "amd64"
    runner = Runner(responses)
    if drift:
        with pytest.raises(ValueError, match="PilotIdentityMismatch"):
            probe.probe(kube, path, runner=runner)
        assert len(runner.calls) == 9
    else:
        assert probe.probe(kube, path, runner=runner)["install_authorized"] is False
