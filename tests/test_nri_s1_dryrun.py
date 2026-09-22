"""S1 dry-run has no apply path and never promotes synthetic admission to authority."""

import copy
from uuid import uuid4

import pytest
from gpu_platform_agent.kubernetes_http import KubernetesError
from gpu_platform_agent.nri_s1_dryrun import DRY_RUN_QUERY, dry_run_cluster_scope
from test_nri_s1_preflight import API
from test_nri_s1_review import candidate
from test_observation_ingest import registration


class DryRunAPI(API):
    def __init__(self, registered):
        super().__init__(registered)
        self.responses = []
        self.persist = False
        self.forbidden = False
        self.mismatch = False
        self.lost_response = False
        self.change_node_after_posts = False

    def request(self, method, path, body=None):
        if method == "POST":
            self.calls.append((method, path))
            assert path.endswith(DRY_RUN_QUERY)
            assert body["kind"] in {"Namespace", "ClusterRole", "ClusterRoleBinding"}
            if self.forbidden:
                raise KubernetesError(403)
            if self.lost_response:
                raise TimeoutError("dry-run response lost")
            answer = copy.deepcopy(body)
            answer["metadata"]["uid"] = str(uuid4())
            if self.mismatch:
                answer["kind"] = "Pod"
            if self.persist:
                self.conflicts[path.split("?", 1)[0] + "/" + body["metadata"]["name"]] = answer
            self.responses.append(answer)
            if self.change_node_after_posts and len(self.responses) == 4:
                self.node["metadata"]["uid"] = str(uuid4())
            return answer
        return super().request(method, path)


def fixture():
    _, registered = registration()
    return registered, candidate(registered)


def test_exact_four_cluster_scope_dry_runs_and_six_blocked():
    registered, items = fixture()
    api = DryRunAPI(registered)
    report = dry_run_cluster_scope(api, registered, items)
    posts = [path for method, path in api.calls if method == "POST"]
    assert len(posts) == 4
    assert all(path.endswith("?dryRun=All&fieldValidation=Strict") for path in posts)
    assert all(method in {"GET", "POST"} for method, _ in api.calls)
    assert len(report["cluster_scope_dry_run_passed"]) == 4
    assert len(report["namespaced_objects_blocked_until_real_namespaces_exist"]) == 6
    assert report["generated_uids_recorded"] is False
    assert report["all_ten_admission_verified"] is False
    assert report["credential_subject_verified"] is False
    assert report["install_authorized"] is False
    assert all(answer["metadata"].get("uid") not in str(report) for answer in api.responses)
    assert not api.conflicts


def test_manifest_order_cannot_change_dry_run_phase_order():
    registered, items = fixture()
    items.reverse()
    api = DryRunAPI(registered)
    report = dry_run_cluster_scope(api, registered, items)
    assert [row["kind"] for row in report["cluster_scope_dry_run_passed"]] == [
        "Namespace",
        "Namespace",
        "ClusterRole",
        "ClusterRoleBinding",
    ]


def test_name_collision_blocks_before_first_post():
    registered, items = fixture()
    api = DryRunAPI(registered)
    api.conflicts["/api/v1/namespaces/gpu-platform-source-system1"] = {
        "metadata": {"uid": str(uuid4())}
    }
    with pytest.raises(ValueError, match="S1DryRunNameConflict"):
        dry_run_cluster_scope(api, registered, items)
    assert not any(method == "POST" for method, _ in api.calls)


@pytest.mark.parametrize(
    "fault, reason",
    [
        ("forbidden", KubernetesError),
        ("mismatch", ValueError),
        ("persist", ValueError),
        ("lost_response", TimeoutError),
        ("change_node_after_posts", ValueError),
    ],
)
def test_dry_run_faults_fail_closed_without_retry(fault, reason):
    registered, items = fixture()
    api = DryRunAPI(registered)
    setattr(api, fault, True)
    with pytest.raises(reason):
        dry_run_cluster_scope(api, registered, items)
    posts = [path for method, path in api.calls if method == "POST"]
    assert len(posts) <= 4
    assert all(path.endswith(DRY_RUN_QUERY) for path in posts)


def test_invalid_manifest_is_rejected_before_api_contact():
    registered, items = fixture()
    items[4]["spec"]["template"]["spec"]["hostPID"] = True
    api = DryRunAPI(registered)
    with pytest.raises(ValueError, match="S1PodBoundary"):
        dry_run_cluster_scope(api, registered, items)
    assert api.calls == []
