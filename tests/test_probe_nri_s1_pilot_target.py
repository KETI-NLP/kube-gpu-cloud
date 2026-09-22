"""The pilot target probe only reads exact pinned identities, never authorizes install."""

import base64
import hashlib
import json
import os
import subprocess
from copy import deepcopy
from uuid import uuid4

import pytest

from scripts import probe_nri_s1_pilot_target as pilot


def scenario(tmp_path):
    ca = b"fixture pilot CA"
    pins = {
        "contract": pilot.CONTRACT,
        "context": "pilot-context",
        "server": "https://pilot.invalid/k8s",
        "ca_sha256": hashlib.sha256(ca).hexdigest(),
        "cluster_uid": str(uuid4()),
        "namespace": "isolated-pilot",
        "namespace_uid": str(uuid4()),
        "node": "pilot-node-1",
        "node_uid": str(uuid4()),
        "boot_id": str(uuid4()),
    }
    kubeconfig = tmp_path / "kubeconfig"
    kubeconfig.write_text("synthetic secret never output")
    kubeconfig.chmod(0o600)
    target = tmp_path / "target.json"
    target.write_text(json.dumps(pins))
    target.chmod(0o600)
    config = {
        "current-context": "untrusted-ambient",
        "contexts": [
            {"name": pins["context"], "context": {"cluster": "pilot", "user": "pilot-user"}}
        ],
        "users": [{"name": "pilot-user", "user": {"token": "synthetic secret"}}],
        "clusters": [
            {
                "name": "pilot",
                "cluster": {
                    "server": pins["server"],
                    "certificate-authority-data": base64.b64encode(ca).decode(),
                },
            }
        ],
    }
    cluster = {"kind": "Namespace", "metadata": {"name": "kube-system", "uid": pins["cluster_uid"]}}
    namespace = {
        "kind": "Namespace",
        "metadata": {"name": pins["namespace"], "uid": pins["namespace_uid"]},
    }
    node = {
        "kind": "Node",
        "metadata": {"name": pins["node"], "uid": pins["node_uid"]},
        "status": {
            "nodeInfo": {
                "bootID": pins["boot_id"],
                "containerRuntimeVersion": "containerd://fixture",
            },
            "conditions": [{"type": "Ready", "status": "True"}],
        },
    }
    return kubeconfig, target, pins, [config, cluster, namespace, node, cluster, namespace, node]


def s1_scope_scenario(tmp_path):
    kubeconfig, target, pins, responses = scenario(tmp_path)
    system_name, system_uid = pins.pop("namespace"), pins.pop("namespace_uid")
    pins.update(
        contract=pilot.S1_SCOPE_CONTRACT,
        system_namespace=system_name,
        system_namespace_uid=system_uid,
        trial_namespace="isolated-trial",
        trial_namespace_uid=str(uuid4()),
    )
    target.write_text(json.dumps(pins))
    trial = {
        "kind": "Namespace",
        "metadata": {"name": pins["trial_namespace"], "uid": pins["trial_namespace_uid"]},
    }
    return (
        kubeconfig,
        target,
        pins,
        [
            responses[0],
            responses[1],
            responses[2],
            trial,
            responses[3],
            responses[4],
            responses[5],
            trial,
            responses[6],
        ],
    )


class Runner:
    def __init__(self, responses, *, fail_at=None):
        self.responses = responses
        self.calls = []
        self.fail_at = fail_at

    def __call__(self, args, **kwargs):
        assert kwargs["capture_output"] is True
        assert kwargs["text"] is True
        assert kwargs["timeout"] == 15
        assert kwargs["check"] is False
        assert len(kwargs["pass_fds"]) == 1
        assert args[args.index("--kubeconfig") + 1] == f"/proc/self/fd/{kwargs['pass_fds'][0]}"
        self.calls.append(args)
        if len(self.calls) == self.fail_at:
            return subprocess.CompletedProcess(args, 1, "", "synthetic secret server error")
        return subprocess.CompletedProcess(
            args, 0, json.dumps(self.responses[len(self.calls) - 1]), ""
        )


def test_exact_gets_twice_are_read_only_and_non_authoritative(tmp_path):
    kubeconfig, target, pins, responses = scenario(tmp_path)
    runner = Runner(responses)
    report = pilot.probe(kubeconfig, target, runner=runner)
    assert len(runner.calls) == 7
    assert [call[-1] for call in runner.calls[1:]] == [
        "/api/v1/namespaces/kube-system",
        "/api/v1/namespaces/isolated-pilot",
        "/api/v1/nodes/pilot-node-1",
    ] * 2
    assert all(call[call.index("--context") + 1] == pins["context"] for call in runner.calls[1:])
    assert all("get" in call and "post" not in call for call in runner.calls[1:])
    assert report["exact_identity_snapshot"] is True
    assert report["namespace"] == pins["namespace"]
    assert report["namespace_uid"] == pins["namespace_uid"]
    assert report["install_authorized"] is False
    assert report["namespace_isolation_verified"] is False
    assert report["gpu_capacity_or_occupancy_verified"] is False
    assert "synthetic secret" not in json.dumps(report)


def test_s1_scope_gets_both_pinned_namespaces_before_node_twice(tmp_path):
    kubeconfig, target, pins, responses = s1_scope_scenario(tmp_path)
    runner = Runner(responses)
    report = pilot.probe(kubeconfig, target, runner=runner)
    assert [call[-1] for call in runner.calls[1:]] == [
        "/api/v1/namespaces/kube-system",
        "/api/v1/namespaces/isolated-pilot",
        "/api/v1/namespaces/isolated-trial",
        "/api/v1/nodes/pilot-node-1",
    ] * 2
    assert report["contract"] == pilot.S1_SCOPE_CONTRACT
    assert report["namespaces"] == [
        {"name": pins["system_namespace"], "uid": pins["system_namespace_uid"]},
        {"name": pins["trial_namespace"], "uid": pins["trial_namespace_uid"]},
    ]
    assert report["install_authorized"] is False
    assert report["namespace_isolation_verified"] is False


@pytest.mark.parametrize("field", ["trial_namespace", "trial_namespace_uid"])
def test_s1_scope_rejects_duplicate_namespace_pins_before_get(tmp_path, field):
    kubeconfig, target, pins, responses = s1_scope_scenario(tmp_path)
    pins[field] = pins[field.replace("trial_", "system_", 1)]
    target.write_text(json.dumps(pins))
    runner = Runner(responses)
    with pytest.raises(ValueError, match="PilotTargetInvalid"):
        pilot.probe(kubeconfig, target, runner=runner)
    assert not runner.calls


@pytest.mark.parametrize("name", ["default", "kube-system", "kube-public", "kube-node-lease"])
def test_s1_scope_rejects_system_namespace_names_before_get(tmp_path, name):
    kubeconfig, target, pins, responses = s1_scope_scenario(tmp_path)
    pins["trial_namespace"] = name
    target.write_text(json.dumps(pins))
    runner = Runner(responses)
    with pytest.raises(ValueError, match="PilotTargetInvalid"):
        pilot.probe(kubeconfig, target, runner=runner)
    assert not runner.calls


def test_s1_scope_trial_uid_drift_stops_before_node_get(tmp_path):
    kubeconfig, target, _, responses = s1_scope_scenario(tmp_path)
    responses[3] = deepcopy(responses[3])
    responses[3]["metadata"]["uid"] = str(uuid4())
    runner = Runner(responses)
    with pytest.raises(ValueError, match="PilotIdentityMismatch"):
        pilot.probe(kubeconfig, target, runner=runner)
    assert len(runner.calls) == 5


def test_s1_scope_trial_uid_change_between_rounds_is_rejected(tmp_path):
    kubeconfig, target, _, responses = s1_scope_scenario(tmp_path)
    responses[7] = deepcopy(responses[7])
    responses[7]["metadata"]["uid"] = str(uuid4())
    runner = Runner(responses)
    with pytest.raises(ValueError, match="PilotIdentityMismatch"):
        pilot.probe(kubeconfig, target, runner=runner)
    assert len(runner.calls) == 9


def test_s1_scope_trial_get_forbidden_is_not_absence(tmp_path):
    kubeconfig, target, _, responses = s1_scope_scenario(tmp_path)
    runner = Runner(responses, fail_at=4)
    with pytest.raises(ValueError, match="PilotReadOnlyRequestFailed"):
        pilot.probe(kubeconfig, target, runner=runner)
    assert len(runner.calls) == 4


def test_replacing_kubeconfig_path_does_not_replace_inherited_descriptor(tmp_path):
    kubeconfig, target, _, responses = scenario(tmp_path)

    class SwapRunner(Runner):
        def __call__(self, args, **kwargs):
            descriptor = kwargs["pass_fds"][0]
            assert os.pread(descriptor, 100, 0) == b"synthetic secret never output"
            result = super().__call__(args, **kwargs)
            if len(self.calls) == 1:
                kubeconfig.unlink()
                kubeconfig.write_text("replacement credential")
                kubeconfig.chmod(0o600)
            return result

    runner = SwapRunner(responses)
    assert pilot.probe(kubeconfig, target, runner=runner)["install_authorized"] is False
    assert len(runner.calls) == 7


@pytest.mark.parametrize("changed", ["server", "ca", "context", "insecure"])
def test_config_drift_prevents_api_get(tmp_path, changed):
    kubeconfig, target, _, responses = scenario(tmp_path)
    config = responses[0]
    cluster = config["clusters"][0]["cluster"]
    if changed == "server":
        cluster["server"] = "https://other.invalid"
    elif changed == "ca":
        cluster["certificate-authority-data"] = base64.b64encode(b"wrong CA").decode()
    elif changed == "context":
        config["contexts"][0]["name"] = "wrong"
    else:
        cluster["insecure-skip-tls-verify"] = True
    runner = Runner(responses)
    with pytest.raises(ValueError, match="Pilot.*Mismatch"):
        pilot.probe(kubeconfig, target, runner=runner)
    assert len(runner.calls) == 1


def test_exec_credential_plugin_is_rejected_before_api_get(tmp_path):
    kubeconfig, target, _, responses = scenario(tmp_path)
    responses[0]["users"][0]["user"] = {"exec": {"command": "synthetic"}}
    runner = Runner(responses)
    with pytest.raises(ValueError, match="PilotCredentialMethodDenied"):
        pilot.probe(kubeconfig, target, runner=runner)
    assert len(runner.calls) == 1


@pytest.mark.parametrize("index,field", [(1, "uid"), (2, "uid"), (3, "uid")])
def test_uid_drift_stops_before_second_round(tmp_path, index, field):
    kubeconfig, target, _, responses = scenario(tmp_path)
    responses[index]["metadata"][field] = str(uuid4())
    runner = Runner(responses)
    with pytest.raises(ValueError, match="PilotIdentityMismatch"):
        pilot.probe(kubeconfig, target, runner=runner)
    assert len(runner.calls) == 4


@pytest.mark.parametrize("change", ["boot", "unready", "cordoned", "deleting", "runtime"])
def test_node_drift_stops_before_second_round(tmp_path, change):
    kubeconfig, target, _, responses = scenario(tmp_path)
    node = responses[3]
    if change == "boot":
        node["status"]["nodeInfo"]["bootID"] = str(uuid4())
    elif change == "unready":
        node["status"]["conditions"][0]["status"] = "False"
    elif change == "cordoned":
        node["spec"] = {"unschedulable": True}
    elif change == "deleting":
        node["metadata"]["deletionTimestamp"] = "2026-09-23T00:00:00Z"
    else:
        node["status"]["nodeInfo"]["containerRuntimeVersion"] = ""
    with pytest.raises(ValueError, match="PilotIdentityMismatch"):
        pilot.probe(kubeconfig, target, runner=Runner(responses))


def test_runtime_change_between_rounds_is_rejected(tmp_path):
    kubeconfig, target, _, responses = scenario(tmp_path)
    responses[6] = deepcopy(responses[3])
    responses[6]["status"]["nodeInfo"]["containerRuntimeVersion"] = "containerd://other"
    with pytest.raises(ValueError, match="PilotIdentityChanged"):
        pilot.probe(kubeconfig, target, runner=Runner(responses))


def test_namespace_uid_change_between_rounds_is_rejected(tmp_path):
    kubeconfig, target, _, responses = scenario(tmp_path)
    responses[5] = deepcopy(responses[2])
    responses[5]["metadata"]["uid"] = str(uuid4())
    with pytest.raises(ValueError, match="PilotIdentityMismatch"):
        pilot.probe(kubeconfig, target, runner=Runner(responses))


def test_wrong_kubernetes_kind_is_rejected(tmp_path):
    kubeconfig, target, _, responses = scenario(tmp_path)
    responses[3]["kind"] = "Pod"
    with pytest.raises(ValueError, match="PilotIdentityMismatch"):
        pilot.probe(kubeconfig, target, runner=Runner(responses))


def test_forbidden_get_is_generic_and_not_retried(tmp_path):
    kubeconfig, target, _, responses = scenario(tmp_path)
    runner = Runner(responses, fail_at=4)
    with pytest.raises(ValueError) as exc:
        pilot.probe(kubeconfig, target, runner=runner)
    assert str(exc.value) == "PilotReadOnlyRequestFailed"
    assert len(runner.calls) == 4
    assert "secret" not in str(exc.value)


@pytest.mark.parametrize("which", ["kubeconfig", "target"])
def test_unprivate_or_linked_input_is_rejected_before_commands(tmp_path, which):
    kubeconfig, target, _, responses = scenario(tmp_path)
    path = kubeconfig if which == "kubeconfig" else target
    path.chmod(0o644)
    runner = Runner(responses)
    with pytest.raises(ValueError, match="PilotInputNotPrivateRegular"):
        pilot.probe(kubeconfig, target, runner=runner)
    assert not runner.calls
    path.chmod(0o600)
    link = tmp_path / "link"
    link.symlink_to(path)
    with pytest.raises(ValueError, match="PilotInputUnavailable"):
        pilot.probe(
            link if which == "kubeconfig" else kubeconfig,
            link if which == "target" else target,
            runner=runner,
        )
    assert not runner.calls


def test_duplicate_target_key_is_rejected_before_commands(tmp_path):
    kubeconfig, target, pins, responses = scenario(tmp_path)
    target.write_text(json.dumps(pins)[:-1] + ',"node":"other"}')
    with pytest.raises(ValueError, match="PilotTargetInvalid"):
        pilot.probe(kubeconfig, target, runner=Runner(responses))


def test_hardlinked_or_oversized_target_is_rejected_before_commands(tmp_path):
    kubeconfig, target, _, responses = scenario(tmp_path)
    other = tmp_path / "hardlink"
    other.hardlink_to(target)
    runner = Runner(responses)
    with pytest.raises(ValueError, match="PilotInputNotPrivateRegular"):
        pilot.probe(kubeconfig, target, runner=runner)
    other.unlink()
    target.write_bytes(b" " * (pilot.MAX_TARGET_BYTES + 1))
    with pytest.raises(ValueError, match="PilotTargetTooLarge"):
        pilot.probe(kubeconfig, target, runner=runner)
    assert not runner.calls
