"""Declared architecture does not replace current exact node identity or rights."""

import json
from copy import deepcopy
from uuid import uuid4

import pytest
from gpu_platform_agent.nri_s1_pilot_transport import PilotTLSConfig
from gpu_platform_agent.nri_s1_review import validate_pilot_target
from gpu_platform_evidence import canonical, digest
from test_nri_s1_live_session_lifecycle import API as LiveAPI
from test_nri_s1_live_session_lifecycle import SUBJECT as LIVE_SUBJECT
from test_nri_s1_live_session_lifecycle import delete_all as delete_live
from test_nri_s1_live_session_lifecycle import reopen as reopen_live
from test_nri_s1_secure_import_lifecycle import API, SUBJECT, create_all, delete_all
from test_probe_nri_s1_pilot_target import Runner, s1_scope_scenario
from test_render_nri_s1_live_session import fixture as live_fixture
from test_render_nri_s1_secure_import import options, target

from scripts import nri_s1_live_session_lifecycle as live_lifecycle
from scripts import nri_s1_secure_import_lifecycle as lifecycle
from scripts import probe_nri_s1_pilot_target as probe
from scripts import render_nri_s1_live_session as live_render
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


@pytest.mark.parametrize("arch", ["amd64", "arm64"])
def test_live_session_v3_requires_two_equal_declared_architecture_snapshots(arch):
    value = arch_target(arch)
    api = LiveAPI(value)
    api.scope_verified = False
    api.node["status"]["nodeInfo"]["architecture"] = arch
    receipt = live_lifecycle.verify_transport_target(api, value, "containerd://2.2.3-k3s1")
    assert api.scope_verified and receipt["two_equal_target_snapshots"]
    assert receipt["mutation_authorized"] is False
    snapshot, head = live_lifecycle._target_snapshot(api, value, "containerd://2.2.3-k3s1")
    assert snapshot["architecture"] == arch and digest(snapshot) == head
    assert all(method == "GET" for method, _ in api.calls)


@pytest.mark.parametrize("kind", ["arch", "boot", "uid", "runtime", "ready", "pressure"])
def test_live_arm_identity_drift_refuses_without_transport_adoption(kind):
    value = arch_target()
    api = LiveAPI(value)
    api.scope_verified = False
    api.node["status"]["nodeInfo"]["architecture"] = "arm64"
    if kind == "arch":
        api.node["status"]["nodeInfo"]["architecture"] = "amd64"
    elif kind == "boot":
        api.node["status"]["nodeInfo"]["bootID"] = str(uuid4())
    elif kind == "uid":
        api.node["metadata"]["uid"] = str(uuid4())
    elif kind == "runtime":
        api.node["status"]["nodeInfo"]["containerRuntimeVersion"] = "containerd://other"
    else:
        api.node["status"]["conditions"][0 if kind == "ready" else 1]["status"] = (
            "False" if kind == "ready" else "True"
        )
    with pytest.raises(ValueError, match="LiveSessionLifecycleTargetChanged"):
        live_lifecycle.verify_transport_target(api, value, "containerd://2.2.3-k3s1")
    assert not api.scope_verified and all(method == "GET" for method, _ in api.calls)


def test_live_arm_architecture_drift_between_get_rounds_refuses():
    value = arch_target()

    class Drifting(LiveAPI):
        def request(self, method, path, body=None, *, patch=False):
            result = super().request(method, path, body, patch=patch)
            if result.get("kind") == "Node":
                self.node["status"]["nodeInfo"]["architecture"] = "amd64"
            return result

    api = Drifting(value)
    api.scope_verified = False
    api.node["status"]["nodeInfo"]["architecture"] = "arm64"
    with pytest.raises(ValueError, match="LiveSessionLifecycleTargetChanged"):
        live_lifecycle.verify_transport_target(api, value, "containerd://2.2.3-k3s1")
    assert not api.scope_verified and len(api.calls) == 8


def test_live_legacy_snapshot_digest_and_arm_rejection_are_preserved():
    value = target()
    api = LiveAPI(value)
    before, head = live_lifecycle._target_snapshot(api, value, "containerd://2.2.3-k3s1")
    assert before == {
        **{
            key: value[key]
            for key in (
                "cluster_uid",
                "system_namespace_uid",
                "trial_namespace_uid",
                "node_uid",
                "boot_id",
            )
        },
        "runtime": "containerd://2.2.3-k3s1",
        "ready": True,
        "pressure": False,
    }
    assert head == digest(before)
    api.node["status"]["nodeInfo"]["architecture"] = "arm64"
    with pytest.raises(ValueError, match="LiveSessionLifecycleTargetChanged"):
        live_lifecycle._target_snapshot(api, value, "containerd://2.2.3-k3s1", cleanup_only=True)


@pytest.mark.parametrize("arch", ["amd64", "arm64"])
def test_live_v3_current_get_loss_restart_and_original_uid_cleanup(tmp_path, arch):
    value, _, opts = live_fixture(tmp_path)
    value.update(contract=render.TARGET_ARCH_CONTRACT, architecture=arch)
    opts["target_file"].write_bytes(canonical(value))
    impact = json.loads(opts["host_impact_file"].read_bytes())
    impact["target_digest"] = digest(value)
    opts["host_impact_file"].write_bytes(canonical(impact))
    plan = tmp_path / "live-plan"
    live_render.render_plan(plan, **opts)
    directory = tmp_path / "live-journal"
    directory.mkdir(mode=0o700)
    journal = live_lifecycle.LiveSessionLifecycleJournal(directory, plan, opts, LIVE_SUBJECT)
    api = LiveAPI(value)
    api.node["status"]["nodeInfo"]["architecture"] = arch
    api.get_response_loss = "ServiceAccount"
    with pytest.raises(OSError, match="current GET response loss"):
        live_lifecycle.create_next_object(api, journal, expected_subject=LIVE_SUBJECT)
    original_uid = next(iter(api.objects.values()))["metadata"]["uid"]
    journal.close()
    journal = reopen_live(opts, plan, directory)
    reconciled = live_lifecycle.reconcile_create_response(
        api, journal, expected_subject=LIVE_SUBJECT
    )
    assert reconciled["uid"] == original_uid
    assert (
        len(
            [
                m
                for m, _ in api.calls
                if m == "POST"
                and _ == "/api/v1/namespaces/" + value["system_namespace"] + "/serviceaccounts"
            ]
        )
        == 1
    )
    delete_live(api, journal)
    assert api.objects == {} and journal.snapshot()["api_objects_cleanup_complete"]
    assert journal.snapshot()["accounting_or_credit_authority"] is False
    journal.close()
