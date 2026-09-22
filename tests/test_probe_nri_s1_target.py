"""The S1 target probe is narrow, credential-safe and never installation authority."""

import base64
import hashlib
import json
import subprocess

import pytest

from scripts import probe_nri_s1_target as probe


def fixture(tmp_path, monkeypatch):
    ca = b"synthetic test CA"
    monkeypatch.setattr(probe, "CA_SHA256", hashlib.sha256(ca).hexdigest())
    path = tmp_path / "kubeconfig"
    path.write_text("secret; never include in output")
    path.chmod(0o600)
    config = {
        "current-context": "rancher",
        "contexts": [{"name": "local", "context": {"cluster": "target", "user": "private"}}],
        "clusters": [
            {
                "name": "target",
                "cluster": {
                    "server": probe.SERVER,
                    "certificate-authority-data": base64.b64encode(ca).decode(),
                },
            }
        ],
    }
    namespace = {"metadata": {"uid": probe.CLUSTER_UID}}
    node = {
        "metadata": {"name": probe.NODE_NAME, "uid": probe.NODE_UID},
        "status": {
            "nodeInfo": {
                "bootID": "boot-1",
                "architecture": "amd64",
                "containerRuntimeVersion": "containerd://fixture",
            },
            "conditions": [{"type": "Ready", "status": "True"}],
        },
    }
    return path, config, namespace, node


class FakeRunner:
    def __init__(self, config, namespace, node):
        self.responses = [config, namespace, node]
        self.calls = []
        self.fail_at = None

    def __call__(self, args, **kwargs):
        self.calls.append(args)
        assert kwargs == {"capture_output": True, "text": True, "timeout": 15, "check": False}
        if len(self.calls) == self.fail_at:
            return subprocess.CompletedProcess(args, 1, "", "secret server error")
        return subprocess.CompletedProcess(
            args, 0, json.dumps(self.responses[len(self.calls) - 1]), ""
        )


class NamespaceRunner(FakeRunner):
    def __init__(self, config, namespace, node, results):
        super().__init__(config, namespace, node)
        self.results = results
        self.after_namespace = namespace
        self.after_node = node

    def __call__(self, args, **kwargs):
        if len(self.calls) < 3:
            return super().__call__(args, **kwargs)
        if len(self.calls) >= 5:
            self.calls.append(args)
            value = self.after_namespace if args[-1].endswith("kube-system") else self.after_node
            return subprocess.CompletedProcess(args, 0, json.dumps(value), "")
        self.calls.append(args)
        name = args[-1].rsplit("/", 1)[-1]
        value = self.results[name]
        if value is None:
            return subprocess.CompletedProcess(
                args, 1, "", f'Error from server (NotFound): namespaces "{name}" not found'
            )
        if value == "forbidden":
            return subprocess.CompletedProcess(args, 1, "", "secret forbidden detail")
        return subprocess.CompletedProcess(args, 0, json.dumps(value), "")


class CandidateRunner(FakeRunner):
    def __init__(self, config, namespace, node, *, rbac=None):
        super().__init__(config, namespace, node)
        self.rbac = rbac or {}
        self.after_namespace = namespace
        self.after_node = node

    def __call__(self, args, **kwargs):
        if len(self.calls) < 3:
            return super().__call__(args, **kwargs)
        self.calls.append(args)
        assert kwargs == {"capture_output": True, "text": True, "timeout": 15, "check": False}
        path = args[-1]
        for kind, plural, error_resource in probe.CLUSTER_SCOPE_NAMES:
            if path == f"/apis/rbac.authorization.k8s.io/v1/{plural}/{probe.CLUSTER_SCOPE_NAME}":
                value = self.rbac.get(kind)
                if value is None:
                    return subprocess.CompletedProcess(
                        args,
                        1,
                        "",
                        f'Error from server (NotFound): {error_resource} "{probe.CLUSTER_SCOPE_NAME}" not found',
                    )
                if value == "forbidden":
                    return subprocess.CompletedProcess(args, 1, "", "secret RBAC denial detail")
                return subprocess.CompletedProcess(args, 0, json.dumps(value), "")
        if path.startswith("/api/v1/namespaces/gpu-platform-source-"):
            name = path.rsplit("/", 1)[-1]
            return subprocess.CompletedProcess(
                args, 1, "", f'Error from server (NotFound): namespaces "{name}" not found'
            )
        value = self.after_namespace if path.endswith("kube-system") else self.after_node
        return subprocess.CompletedProcess(args, 0, json.dumps(value), "")


def test_exact_read_only_snapshot_is_non_authoritative(tmp_path, monkeypatch):
    path, config, namespace, node = fixture(tmp_path, monkeypatch)
    runner = FakeRunner(config, namespace, node)
    result = probe.probe(path, runner=runner)
    assert result["historical_cluster_and_node_uid_match"] is True
    assert result["node_ready"] is True
    assert result["credential_file_owner_only"] is True
    assert result["host_socket_or_journal_verified"] is False
    assert result["credential_subject_or_create_rights_verified"] is False
    assert result["install_authorized"] is False
    assert len(runner.calls) == 3
    assert runner.calls[1][-2:] == ["--raw", "/api/v1/namespaces/kube-system"]
    assert runner.calls[2][-2:] == ["--raw", "/api/v1/nodes/workstation1"]
    assert all(call[call.index("--context") + 1] == "local" for call in runner.calls[1:])
    assert all("post" not in call and "delete" not in call for call in runner.calls)
    assert "secret" not in json.dumps(result)


@pytest.mark.parametrize(
    "change,reason",
    [
        ("server", "S1TargetEndpointChanged"),
        ("ca", "S1TargetCAChanged"),
        ("context", "S1TargetContextMissing"),
        ("insecure", "S1TargetEndpointChanged"),
    ],
)
def test_pin_failure_prevents_api_get(tmp_path, monkeypatch, change, reason):
    path, config, namespace, node = fixture(tmp_path, monkeypatch)
    cluster = config["clusters"][0]["cluster"]
    if change == "server":
        cluster["server"] = "https://changed.invalid"
    elif change == "ca":
        cluster["certificate-authority-data"] = base64.b64encode(b"other CA").decode()
    elif change == "context":
        config["contexts"][0]["name"] = "changed"
    else:
        cluster["insecure-skip-tls-verify"] = True
    runner = FakeRunner(config, namespace, node)
    with pytest.raises(ValueError, match=reason):
        probe.probe(path, runner=runner)
    assert len(runner.calls) == 1


def test_uid_drift_and_unready_are_reported_not_upgraded(tmp_path, monkeypatch):
    path, config, namespace, node = fixture(tmp_path, monkeypatch)
    node["metadata"]["uid"] = "replacement"
    node["status"]["conditions"][0]["status"] = "False"
    result = probe.probe(path, runner=FakeRunner(config, namespace, node))
    assert result["historical_cluster_and_node_uid_match"] is False
    assert result["node_ready"] is False
    assert result["install_authorized"] is False


def test_deleting_namespace_invalidates_historical_identity(tmp_path, monkeypatch):
    path, config, namespace, node = fixture(tmp_path, monkeypatch)
    namespace["metadata"]["deletionTimestamp"] = "2026-09-22T00:00:00Z"
    result = probe.probe(path, runner=FakeRunner(config, namespace, node))
    assert result["historical_cluster_and_node_uid_match"] is False
    assert result["install_authorized"] is False


def test_missing_ca_stops_before_api_get(tmp_path, monkeypatch):
    path, config, namespace, node = fixture(tmp_path, monkeypatch)
    del config["clusters"][0]["cluster"]["certificate-authority-data"]
    runner = FakeRunner(config, namespace, node)
    with pytest.raises(ValueError, match="S1TargetCARequired"):
        probe.probe(path, runner=runner)
    assert len(runner.calls) == 1


def test_invalid_ca_encoding_stops_before_api_get(tmp_path, monkeypatch):
    path, config, namespace, node = fixture(tmp_path, monkeypatch)
    config["clusters"][0]["cluster"]["certificate-authority-data"] = "!invalid!"
    runner = FakeRunner(config, namespace, node)
    with pytest.raises(ValueError, match="S1TargetCAInvalid"):
        probe.probe(path, runner=runner)
    assert len(runner.calls) == 1


def test_credential_mode_reported_and_symlink_rejected(tmp_path, monkeypatch):
    path, config, namespace, node = fixture(tmp_path, monkeypatch)
    path.chmod(0o644)
    result = probe.probe(path, runner=FakeRunner(config, namespace, node))
    assert result["credential_file_owner_only"] is False
    link = tmp_path / "alias"
    link.symlink_to(path)
    with pytest.raises(ValueError, match="S1TargetCredentialFileInvalid"):
        probe.probe(link, runner=FakeRunner(config, namespace, node))


def test_failed_get_is_generic_and_never_leaks_server_error(tmp_path, monkeypatch):
    path, config, namespace, node = fixture(tmp_path, monkeypatch)
    runner = FakeRunner(config, namespace, node)
    runner.fail_at = 2
    with pytest.raises(ValueError) as exc:
        probe.probe(path, runner=runner)
    assert str(exc.value) == "S1TargetReadOnlyRequestFailed"
    assert "secret" not in str(exc.value)
    assert len(runner.calls) == 2


def test_malformed_api_response_stops_before_node_get(tmp_path, monkeypatch):
    path, config, namespace, node = fixture(tmp_path, monkeypatch)
    runner = FakeRunner(config, namespace, node)
    runner.responses[1] = "not an object"
    with pytest.raises(ValueError, match="S1TargetReadOnlyResponseInvalid"):
        probe.probe(path, runner=runner)
    assert len(runner.calls) == 2


def test_admission_namespace_exact_gets_report_absence_without_approval(tmp_path, monkeypatch):
    path, config, namespace, node = fixture(tmp_path, monkeypatch)
    results = {name: None for name in probe.ADMISSION_NAMESPACES}
    runner = NamespaceRunner(config, namespace, node, results)
    report = probe.probe(path, admission_namespaces=True, runner=runner)
    assert [row["exists"] for row in report["admission_namespace_snapshots"]] == [False, False]
    assert [call[-1] for call in runner.calls[3:]] == [
        "/api/v1/namespaces/" + probe.ADMISSION_NAMESPACES[0],
        "/api/v1/namespaces/" + probe.ADMISSION_NAMESPACES[1],
        "/api/v1/namespaces/kube-system",
        "/api/v1/nodes/workstation1",
    ]
    assert report["namespace_psa_or_workload_admission_verified"] is False
    assert report["install_authorized"] is False


def test_admission_namespace_existing_psa_label_is_only_snapshot(tmp_path, monkeypatch):
    path, config, namespace, node = fixture(tmp_path, monkeypatch)
    system, trial = probe.ADMISSION_NAMESPACES
    results = {
        system: {
            "kind": "Namespace",
            "metadata": {
                "name": system,
                "uid": "ns-uid",
                "labels": {"pod-security.kubernetes.io/enforce": "baseline"},
            },
        },
        trial: None,
    }
    report = probe.probe(
        path, admission_namespaces=True, runner=NamespaceRunner(config, namespace, node, results)
    )
    assert report["admission_namespace_snapshots"][0]["psa_enforce"] == "baseline"
    assert report["namespace_psa_or_workload_admission_verified"] is False
    assert report["install_authorized"] is False


def test_admission_namespace_forbidden_is_not_404(tmp_path, monkeypatch):
    path, config, namespace, node = fixture(tmp_path, monkeypatch)
    results = {name: "forbidden" for name in probe.ADMISSION_NAMESPACES}
    runner = NamespaceRunner(config, namespace, node, results)
    with pytest.raises(ValueError, match="S1NamespaceReadOnlyRequestFailed"):
        probe.probe(path, admission_namespaces=True, runner=runner)
    assert len(runner.calls) == 4


def test_admission_namespace_get_requires_identity_and_ready(tmp_path, monkeypatch):
    path, config, namespace, node = fixture(tmp_path, monkeypatch)
    node["metadata"]["uid"] = "replacement"
    results = {name: None for name in probe.ADMISSION_NAMESPACES}
    runner = NamespaceRunner(config, namespace, node, results)
    with pytest.raises(ValueError, match="S1TargetIdentityNotCurrent"):
        probe.probe(path, admission_namespaces=True, runner=runner)
    assert len(runner.calls) == 3


def test_admission_namespace_snapshot_rejects_node_reboot_race(tmp_path, monkeypatch):
    path, config, namespace, node = fixture(tmp_path, monkeypatch)
    results = {name: None for name in probe.ADMISSION_NAMESPACES}
    runner = NamespaceRunner(config, namespace, node, results)
    runner.after_node = json.loads(json.dumps(node))
    runner.after_node["status"]["nodeInfo"]["bootID"] = "new-boot"
    with pytest.raises(ValueError, match="S1TargetChangedDuringNamespaceSnapshot"):
        probe.probe(path, admission_namespaces=True, runner=runner)
    assert len(runner.calls) == 7


def test_cluster_scope_exact_gets_are_bracketed_and_non_authoritative(tmp_path, monkeypatch):
    path, config, namespace, node = fixture(tmp_path, monkeypatch)
    runner = CandidateRunner(config, namespace, node)
    report = probe.probe(path, admission_namespaces=True, cluster_scope_names=True, runner=runner)
    assert report["cluster_scope_name_snapshot_clear"] is True
    assert [row["exists"] for row in report["cluster_scope_name_snapshots"]] == [False, False]
    assert report["namespaced_candidate_objects_checked"] is False
    assert report["install_authorized"] is False
    assert [call[-1] for call in runner.calls[3:]] == [
        *(f"/api/v1/namespaces/{name}" for name in probe.ADMISSION_NAMESPACES),
        *(
            f"/apis/rbac.authorization.k8s.io/v1/{plural}/{probe.CLUSTER_SCOPE_NAME}"
            for _, plural, _ in probe.CLUSTER_SCOPE_NAMES
        ),
        "/api/v1/namespaces/kube-system",
        "/api/v1/nodes/workstation1",
    ]
    assert len(runner.calls) == 9
    assert "secret" not in json.dumps(report)


def test_cluster_scope_existing_name_blocks_clear_snapshot(tmp_path, monkeypatch):
    path, config, namespace, node = fixture(tmp_path, monkeypatch)
    runner = CandidateRunner(
        config,
        namespace,
        node,
        rbac={
            "ClusterRole": {
                "kind": "ClusterRole",
                "metadata": {"name": probe.CLUSTER_SCOPE_NAME, "uid": "existing-uid"},
            }
        },
    )
    report = probe.probe(path, cluster_scope_names=True, runner=runner)
    assert report["cluster_scope_name_snapshot_clear"] is False
    assert report["cluster_scope_name_snapshots"][0]["uid"] == "existing-uid"
    assert report["install_authorized"] is False


@pytest.mark.parametrize(
    "value,reason",
    [
        ("forbidden", "S1ClusterScopeNameReadOnlyRequestFailed"),
        (
            {"kind": "Role", "metadata": {"name": probe.CLUSTER_SCOPE_NAME}},
            "S1ClusterScopeNameReadOnlyResponseInvalid",
        ),
        ([], "S1ClusterScopeNameReadOnlyResponseInvalid"),
    ],
)
def test_cluster_scope_read_denial_or_invalid_response_fails_closed(
    tmp_path, monkeypatch, value, reason
):
    path, config, namespace, node = fixture(tmp_path, monkeypatch)
    runner = CandidateRunner(config, namespace, node, rbac={"ClusterRole": value})
    with pytest.raises(ValueError, match=reason) as exc:
        probe.probe(path, cluster_scope_names=True, runner=runner)
    assert "secret" not in str(exc.value)
    assert len(runner.calls) == 4


def test_cluster_scope_snapshot_rejects_identity_race(tmp_path, monkeypatch):
    path, config, namespace, node = fixture(tmp_path, monkeypatch)
    runner = CandidateRunner(config, namespace, node)
    runner.after_node = json.loads(json.dumps(node))
    runner.after_node["status"]["nodeInfo"]["bootID"] = "rebooted"
    with pytest.raises(ValueError, match="S1TargetChangedDuringNamespaceSnapshot"):
        probe.probe(path, cluster_scope_names=True, runner=runner)
    assert len(runner.calls) == 7
