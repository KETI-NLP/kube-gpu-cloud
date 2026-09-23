"""S1 dry-run has no apply path and never promotes synthetic admission to authority."""

import copy
from uuid import uuid4

import pytest
from gpu_platform_agent.kubernetes_http import KubernetesError
from gpu_platform_agent.nri_s1_dryrun import (
    DRY_RUN_QUERY,
    PILOT_ORDER,
    dry_run_cluster_scope,
    dry_run_pilot_candidate,
    verify_pilot_admission,
)
from gpu_platform_agent.nri_s1_pilot_create import (
    SELF_SUBJECT_ACCESS_REVIEW,
    SELF_SUBJECT_REVIEW,
)
from gpu_platform_agent.nri_s1_preflight import _object_path
from test_nri_s1_preflight import API, PilotAPI, pilot_fixture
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


class PilotDryRunAPI(PilotAPI):
    def __init__(self, registered, target):
        super().__init__(registered, target)
        self.responses = []
        self.fault = None
        self.fault_at = 1

    def request(self, method, path, body=None):
        if method == "POST":
            self.calls.append((method, path))
            assert path.endswith(DRY_RUN_QUERY)
            assert body["kind"] in PILOT_ORDER
            if len(self.responses) + 1 == self.fault_at:
                if self.fault == "forbidden":
                    raise KubernetesError(403)
                if self.fault == "lost_response":
                    raise TimeoutError("dry-run response lost")
            answer = copy.deepcopy(body)
            answer["metadata"]["uid"] = str(uuid4())
            if len(self.responses) + 1 == self.fault_at:
                if self.fault == "mismatch":
                    answer["kind"] = "Pod"
                if self.fault == "persist":
                    self.conflicts[path.split("?", 1)[0] + "/" + body["metadata"]["name"]] = answer
                if self.fault == "drift":
                    self.node["metadata"]["uid"] = str(uuid4())
                if self.fault == "runtime_drift":
                    self.node["status"]["nodeInfo"]["containerRuntimeVersion"] = (
                        self.node["status"]["nodeInfo"]["containerRuntimeVersion"] + ".new"
                    )
            self.responses.append(answer)
            return answer
        return super().request(method, path)


SUBJECT = "system:serviceaccount:pilot-system:installer"


class AuthorizedPilotDryRunAPI(PilotDryRunAPI):
    def __init__(self, registered, target):
        super().__init__(registered, target)
        self.scope_verified = True
        self.scope = {key: target[key] for key in ("context", "server", "ca_sha256")}
        self.subject = SUBJECT
        self.authority_checks = 0
        self.authority_fault = None
        self.authority_fault_at = None
        self.access_attributes = []

    def request(self, method, path, body=None):
        if method == "POST" and path == SELF_SUBJECT_REVIEW:
            self.calls.append((method, path))
            self.authority_checks += 1
            subject = (
                "changed-subject"
                if self.authority_fault == "subject"
                and self.authority_fault_at == self.authority_checks
                else self.subject
            )
            return {
                "apiVersion": "authentication.k8s.io/v1",
                "kind": "SelfSubjectReview",
                "status": {"userInfo": {"username": subject}},
            }
        if method == "POST" and path == SELF_SUBJECT_ACCESS_REVIEW:
            self.calls.append((method, path))
            attributes = copy.deepcopy(body["spec"]["resourceAttributes"])
            self.access_attributes.append(attributes)
            allowed = not (
                self.authority_fault == "access"
                and self.authority_fault_at == self.authority_checks
            )
            return {
                "apiVersion": "authorization.k8s.io/v1",
                "kind": "SelfSubjectAccessReview",
                "spec": copy.deepcopy(body["spec"]),
                "status": {"allowed": allowed, "denied": not allowed},
            }
        return super().request(method, path, body)


def test_pilot_eight_individual_dry_runs_have_exact_order_and_no_persistent_uid():
    registered, target, items = pilot_fixture()
    items.reverse()
    api = PilotDryRunAPI(registered, target)
    report = dry_run_pilot_candidate(api, registered, items, target)
    posts = [path for method, path in api.calls if method == "POST"]
    assert len(posts) == 8
    assert [row["kind"] for row in report["individual_dry_runs_passed"]] == list(PILOT_ORDER)
    assert all(path.endswith(DRY_RUN_QUERY) for path in posts)
    assert all(method in {"GET", "POST"} for method, _ in api.calls)
    assert len([1 for method, _ in api.calls if method == "GET"]) == 40
    assert len({path for path in posts}) == 8
    for row in sorted(items, key=lambda item: PILOT_ORDER[item["kind"]]):
        post = _object_path(row).rsplit("/", 1)[0] + DRY_RUN_QUERY
        index = api.calls.index(("POST", post))
        assert api.calls[index + 1] == ("GET", _object_path(row))
    assert not api.conflicts
    assert report["all_eight_individual_dry_runs_passed"] is True
    assert report["combined_admission_or_dependency_order_verified"] is False
    assert report["generated_uids_recorded"] is False
    assert report["credential_subject_verified"] is False
    assert report["host_socket_or_journal_verified"] is False
    assert report["install_authorized"] is False
    assert all(answer["metadata"]["uid"] not in str(report) for answer in api.responses)


def test_authorized_pilot_admission_rechecks_subject_and_create_access_for_each_object():
    registered, target, items = pilot_fixture()
    api = AuthorizedPilotDryRunAPI(registered, target)
    report = verify_pilot_admission(api, registered, items, target, expected_subject=SUBJECT)
    dry_run_posts = [
        path for method, path in api.calls if method == "POST" and path.endswith(DRY_RUN_QUERY)
    ]
    assert len(dry_run_posts) == 8
    assert api.authority_checks == 8
    assert len(api.access_attributes) == 8
    assert all(row["verb"] == "create" and "name" not in row for row in api.access_attributes)
    for path in dry_run_posts:
        index = api.calls.index(("POST", path))
        assert api.calls[index - 2 : index] == [
            ("POST", SELF_SUBJECT_REVIEW),
            ("POST", SELF_SUBJECT_ACCESS_REVIEW),
        ]
    assert report["credential_subject_verified"] is True
    assert report["current_create_access_verified"] is True
    assert report["server_dry_run_only"] is True
    assert report["actual_create_issued"] is False
    assert report["central_accounting_touched"] is False
    assert report["install_authorized"] is False


@pytest.mark.parametrize("fault,fault_at", [("subject", 1), ("access", 5), ("subject", 8)])
def test_authority_drift_stops_before_that_dry_run_without_retry(fault, fault_at):
    registered, target, items = pilot_fixture()
    api = AuthorizedPilotDryRunAPI(registered, target)
    api.authority_fault = fault
    api.authority_fault_at = fault_at
    with pytest.raises(ValueError):
        verify_pilot_admission(api, registered, items, target, expected_subject=SUBJECT)
    dry_run_posts = [
        path for method, path in api.calls if method == "POST" and path.endswith(DRY_RUN_QUERY)
    ]
    assert len(dry_run_posts) == fault_at - 1
    assert len(dry_run_posts) == len(set(dry_run_posts))
    assert not api.conflicts


@pytest.mark.parametrize("fault", ["transport", "scope", "subject"])
def test_admission_scope_and_subject_faults_preclude_api_contact(fault):
    registered, target, items = pilot_fixture()
    api = AuthorizedPilotDryRunAPI(registered, target)
    subject = SUBJECT
    if fault == "transport":
        api.scope_verified = False
    elif fault == "scope":
        api.scope["ca_sha256"] = "0" * 64
    else:
        subject = " subject-with-whitespace"
    with pytest.raises(ValueError):
        verify_pilot_admission(api, registered, items, target, expected_subject=subject)
    assert api.calls == []


def test_pilot_collision_and_invalid_manifest_preclude_admission_posts():
    registered, target, items = pilot_fixture()
    api = PilotDryRunAPI(registered, target)
    api.conflicts[
        "/apis/apps/v1/namespaces/" + target["system_namespace"] + "/daemonsets/boundary-observer1"
    ] = {"metadata": {"uid": str(uuid4())}}
    with pytest.raises(ValueError, match="S1PilotDryRunNameConflict"):
        dry_run_pilot_candidate(api, registered, items, target)
    assert not any(method == "POST" for method, _ in api.calls)
    items[2]["spec"]["template"]["spec"]["hostPID"] = True
    api = PilotDryRunAPI(registered, target)
    with pytest.raises(ValueError, match="S1PodBoundary"):
        dry_run_pilot_candidate(api, registered, items, target)
    assert api.calls == []


@pytest.mark.parametrize(
    "fault, reason",
    [
        ("forbidden", KubernetesError),
        ("lost_response", TimeoutError),
        ("mismatch", ValueError),
        ("persist", ValueError),
        ("drift", ValueError),
    ],
)
def test_pilot_dry_run_faults_fail_closed_without_retry(fault, reason):
    registered, target, items = pilot_fixture()
    api = PilotDryRunAPI(registered, target)
    api.fault = fault
    api.fault_at = 5
    with pytest.raises(reason):
        dry_run_pilot_candidate(api, registered, items, target)
    posts = [path for method, path in api.calls if method == "POST"]
    assert len(posts) <= 8
    assert len(posts) == len(set(posts))
    assert all(path.endswith(DRY_RUN_QUERY) for path in posts)


def test_pilot_runtime_drift_across_dry_run_is_detected():
    registered, target, items = pilot_fixture()
    api = PilotDryRunAPI(registered, target)
    api.fault = "runtime_drift"
    api.fault_at = 8
    with pytest.raises(ValueError, match="S1PilotDryRunIdentityChanged"):
        dry_run_pilot_candidate(api, registered, items, target)
    assert len([1 for method, _ in api.calls if method == "POST"]) == 8


def test_pilot_namespace_identity_failure_precludes_post():
    registered, target, items = pilot_fixture()
    api = PilotDryRunAPI(registered, target)
    api.namespaces["/api/v1/namespaces/" + target["trial_namespace"]]["metadata"]["uid"] = str(
        uuid4()
    )
    with pytest.raises(ValueError, match="S1PilotNamespaceIdentityChanged"):
        dry_run_pilot_candidate(api, registered, items, target)
    assert not any(method == "POST" for method, _ in api.calls)


def test_pilot_invalid_target_precludes_api_contact():
    registered, target, items = pilot_fixture()
    api = PilotDryRunAPI(registered, target)
    target.pop("node")
    with pytest.raises(ValueError, match="S1PilotTargetInvalid"):
        dry_run_pilot_candidate(api, registered, items, target)
    assert api.calls == []


def test_pilot_forbidden_exact_get_after_post_is_not_absence():
    registered, target, items = pilot_fixture()

    class Forbidden(PilotDryRunAPI):
        def request(self, method, path, body=None):
            if method == "GET" and any(call[0] == "POST" for call in self.calls):
                self.calls.append((method, path))
                raise KubernetesError(403)
            return super().request(method, path, body)

    api = Forbidden(registered, target)
    with pytest.raises(KubernetesError) as error:
        dry_run_pilot_candidate(api, registered, items, target)
    assert error.value.status == 403
    assert len([1 for method, _ in api.calls if method == "POST"]) == 1
