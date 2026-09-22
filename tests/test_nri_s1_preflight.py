"""S1 preflight reads bounded host/API state without granting installation."""

import copy
import json
import os
import socket
from uuid import uuid4

import pytest
from gpu_platform_agent import nri_s1_preflight
from gpu_platform_agent.kubernetes_http import KubernetesError
from gpu_platform_agent.nri_s1_preflight import inspect_cluster, inspect_host
from test_nri_s1_review import candidate
from test_observation_ingest import registration


def host_fixture(tmp_path, registered):
    root = tmp_path / "boundary-observer"
    root.mkdir()
    journal = root / registered["registration"]["source_id"]
    journal.mkdir(mode=0o700)
    journal.chmod(0o700)
    source = journal / "registration.json"
    key = journal / "private.key"
    source.write_text("private registration placeholder")
    key.write_text("private key placeholder")
    source.chmod(0o600)
    key.chmod(0o600)
    path = tmp_path / "nri.sock"
    bound = socket.socket(socket.AF_UNIX)
    bound.bind(str(path))
    path.chmod(0o600)
    return bound, path, root, journal


def test_host_snapshot_is_read_only_and_never_socket_connects(tmp_path):
    _, registered = registration()
    bound, path, root, journal = host_fixture(tmp_path, registered)
    try:
        before = sorted(p.name for p in journal.iterdir())
        report = inspect_host(
            registered,
            socket_path=path,
            journal_root=root,
            expected_uid=os.geteuid(),
            boot_reader=lambda: registered["registration"]["scope"]["boot_id"],
        )
        assert report["posix_snapshot_passed"] is True
        assert all(report["checks"].values())
        assert report["install_authorized"] is False
        assert report["host_node_identity_verified"] is False
        assert report["socket_connect_or_lsm_verified"] is False
        assert report["projected_token_verified"] is False
        assert sorted(p.name for p in journal.iterdir()) == before
        assert "private key placeholder" not in str(report)
        changed_boot = inspect_host(
            registered,
            socket_path=path,
            journal_root=root,
            expected_uid=os.geteuid(),
            boot_reader=lambda: str(uuid4()),
        )
        assert changed_boot["checks"]["local_boot_matches_registration"] is False
        assert changed_boot["posix_snapshot_passed"] is False
    finally:
        bound.close()


def test_host_cli_reports_metadata_only_with_fixed_target(tmp_path, monkeypatch, capsys):
    _, registered = registration()
    bound, path, root, _ = host_fixture(tmp_path, registered)
    source = tmp_path / "source.json"
    source.write_text(json.dumps(registered))
    source.chmod(0o600)
    monkeypatch.setattr(nri_s1_preflight, "S1_SOCKET", path)
    monkeypatch.setattr(nri_s1_preflight, "S1_JOURNAL_ROOT", root)
    monkeypatch.setattr(nri_s1_preflight, "S1_UID", os.geteuid())
    monkeypatch.setattr(
        nri_s1_preflight,
        "current_boot_id",
        lambda: registered["registration"]["scope"]["boot_id"],
    )
    try:
        nri_s1_preflight.main(["--registration-file", str(source)])
        report = json.loads(capsys.readouterr().out)
        assert report["posix_snapshot_passed"] is True
        assert report["install_authorized"] is False
        assert "private key placeholder" not in str(report)
        source.chmod(0o644)
        with pytest.raises(ValueError, match="PrivateSourceFileRequired"):
            nri_s1_preflight.main(["--registration-file", str(source)])
    finally:
        bound.close()


@pytest.mark.parametrize(
    "change",
    [
        "socket_symlink",
        "socket_mode",
        "journal_mode",
        "key_mode",
        "key_unreadable",
        "key_symlink",
        "attempt",
        "outbox",
        "root_symlink",
    ],
)
def test_host_snapshot_rejects_scope_and_restart_changes(tmp_path, change):
    _, registered = registration()
    bound, path, root, journal = host_fixture(tmp_path, registered)
    try:
        if change == "socket_symlink":
            alias = tmp_path / "alias.sock"
            alias.symlink_to(path)
            path = alias
        elif change == "socket_mode":
            path.chmod(0o400)
        elif change == "journal_mode":
            journal.chmod(0o755)
        elif change == "key_mode":
            (journal / "private.key").chmod(0o644)
        elif change == "key_unreadable":
            (journal / "private.key").chmod(0o200)
        elif change == "key_symlink":
            (journal / "private.key").unlink()
            (journal / "private.key").symlink_to(journal / "registration.json")
        elif change == "attempt":
            (journal / "canary-attempt").write_text("used")
        elif change == "outbox":
            (journal / "outbox").mkdir()
        else:
            alias = tmp_path / "alias-root"
            alias.symlink_to(root)
            root = alias
        report = inspect_host(
            registered,
            socket_path=path,
            journal_root=root,
            expected_uid=os.geteuid(),
            boot_reader=lambda: registered["registration"]["scope"]["boot_id"],
        )
        assert report["posix_snapshot_passed"] is False
        assert report["install_authorized"] is False
    finally:
        bound.close()


class API:
    def __init__(self, registered):
        scope = registered["registration"]["scope"]
        self.calls = []
        self.conflicts = {}
        self.cluster = {"metadata": {"uid": scope["cluster_uid"]}}
        self.node = {
            "metadata": {"uid": scope["node_uid"], "name": "workstation1"},
            "spec": {"unschedulable": False},
            "status": {
                "nodeInfo": {
                    "bootID": scope["boot_id"],
                    "containerRuntimeVersion": registered["runtime_name"] + "://test",
                },
                "conditions": [{"type": "Ready", "status": "True"}],
            },
        }

    def request(self, method, path):
        self.calls.append((method, path))
        if path == "/api/v1/namespaces/kube-system":
            return self.cluster
        if path == "/api/v1/nodes/workstation1":
            return self.node
        if path in self.conflicts:
            return self.conflicts[path]
        raise KubernetesError(404)


def test_cluster_snapshot_gets_exact_names_and_never_authorizes_create():
    _, registered = registration()
    api = API(registered)
    report = inspect_cluster(api, registered, candidate(registered))
    assert len(api.calls) == 12 and all(method == "GET" for method, _ in api.calls)
    assert {path for _, path in api.calls} == {
        "/api/v1/namespaces/kube-system",
        "/api/v1/nodes/workstation1",
        "/api/v1/namespaces/gpu-platform-source-system1",
        "/api/v1/namespaces/gpu-platform-source-trial1",
        "/api/v1/namespaces/gpu-platform-source-system1/serviceaccounts/boundary-observer1",
        "/api/v1/namespaces/gpu-platform-source-system1/configmaps/boundary-observer-config1",
        "/apis/apps/v1/namespaces/gpu-platform-source-system1/daemonsets/boundary-observer1",
        "/apis/rbac.authorization.k8s.io/v1/namespaces/gpu-platform-source-trial1/roles/trial-pods1",
        "/apis/rbac.authorization.k8s.io/v1/namespaces/gpu-platform-source-trial1/rolebindings/trial-pods1",
        "/apis/rbac.authorization.k8s.io/v1/clusterroles/boundary-observer-scope1",
        "/apis/rbac.authorization.k8s.io/v1/clusterrolebindings/boundary-observer-scope1",
        "/apis/batch/v1/namespaces/gpu-platform-source-trial1/jobs/cpu-canary1",
    }
    assert report["inspected_object_names"] == 10
    assert report["name_snapshot_clear"] is True
    assert report["credential_subject_verified"] is False
    assert report["rbac_psa_egress_or_server_dry_run_verified"] is False
    assert report["install_authorized"] is False


def test_cluster_snapshot_conflict_and_uid_or_boot_change_fail_closed():
    _, registered = registration()
    rows = candidate(registered)
    api = API(registered)
    path = "/apis/apps/v1/namespaces/gpu-platform-source-system1/daemonsets/boundary-observer1"
    uid = str(uuid4())
    api.conflicts[path] = {"metadata": {"uid": uid}}
    report = inspect_cluster(api, registered, rows)
    assert report["name_snapshot_clear"] is False
    assert report["name_conflicts"] == [
        {
            "kind": "DaemonSet",
            "namespace": "gpu-platform-source-system1",
            "name": "boundary-observer1",
            "uid": uid,
        }
    ]
    assert report["install_authorized"] is False
    api.node["status"]["nodeInfo"]["bootID"] = str(uuid4())
    api.calls.clear()
    with pytest.raises(ValueError, match="S1NodeBootChanged"):
        inspect_cluster(api, registered, rows)
    assert api.calls == [
        ("GET", "/api/v1/namespaces/kube-system"),
        ("GET", "/api/v1/nodes/workstation1"),
    ]
    api.node["status"]["nodeInfo"]["bootID"] = registered["registration"]["scope"]["boot_id"]
    api.cluster["metadata"]["uid"] = str(uuid4())
    with pytest.raises(ValueError, match="S1ClusterUIDChanged"):
        inspect_cluster(api, registered, rows)


def test_cluster_snapshot_404_does_not_hide_identity_or_forbidden():
    _, registered = registration()
    rows = candidate(registered)
    api = API(registered)
    altered = copy.deepcopy(rows)
    altered[4]["spec"]["template"]["spec"]["hostPID"] = True
    with pytest.raises(ValueError, match="S1PodBoundary"):
        inspect_cluster(api, registered, altered)
    assert api.calls == []

    class Forbidden(API):
        def request(self, method, path):
            if path == "/api/v1/nodes/workstation1":
                raise KubernetesError(403)
            return super().request(method, path)

    with pytest.raises(KubernetesError) as error:
        inspect_cluster(Forbidden(registered), registered, rows)
    assert error.value.status == 403

    class ObjectForbidden(API):
        def request(self, method, path):
            if path.endswith("/daemonsets/boundary-observer1"):
                raise KubernetesError(403)
            return super().request(method, path)

    with pytest.raises(KubernetesError) as error:
        inspect_cluster(ObjectForbidden(registered), registered, rows)
    assert error.value.status == 403
