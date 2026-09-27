"""Pilot CREATE port uses a fake API only; no live installation authority."""

import copy
from uuid import uuid4

import pytest
from gpu_platform_agent.kubernetes_http import KubernetesError
from gpu_platform_agent.nri_s1_install_journal import S1InstallJournal
from gpu_platform_agent.nri_s1_pilot_create import (
    SELF_SUBJECT_ACCESS_REVIEW,
    SELF_SUBJECT_REVIEW,
    _current_authority,
)
from gpu_platform_agent.nri_s1_pilot_create import (
    _create_next_pilot_object as create_next_pilot_object,
)
from gpu_platform_agent.nri_s1_preflight import _object_path
from test_nri_s1_preflight import PilotAPI, pilot_fixture

SUBJECT = "system:serviceaccount:pilot-system:installer"


class PilotCreateAPI(PilotAPI):
    def __init__(self, registered, target):
        super().__init__(registered, target)
        self.scope_verified = True
        self.scope = {key: target[key] for key in ("context", "server", "ca_sha256")}
        self.subject = SUBJECT
        self.allow = True
        self.lost_response = False
        self.invalid_response = False
        self.current_uid_drift = False
        self.conflict = False
        self.disappear = False
        self.node_drift_after_result_get = False
        self.create_posts = []
        self.access_attributes = []
        self.omit_empty_group = False
        self.returned_group = None

    def request(self, method, path, body=None):
        if method == "POST" and path == SELF_SUBJECT_REVIEW:
            self.calls.append((method, path))
            return {
                "apiVersion": "authentication.k8s.io/v1",
                "kind": "SelfSubjectReview",
                "status": {"userInfo": {"username": self.subject}},
            }
        if method == "POST" and path == SELF_SUBJECT_ACCESS_REVIEW:
            self.calls.append((method, path))
            self.access_attributes.append(copy.deepcopy(body["spec"]["resourceAttributes"]))
            response_spec = copy.deepcopy(body["spec"])
            attributes = response_spec["resourceAttributes"]
            if self.omit_empty_group and attributes.get("group") == "":
                attributes.pop("group")
            if self.returned_group is not None:
                attributes["group"] = self.returned_group
            return {
                "apiVersion": "authorization.k8s.io/v1",
                "kind": "SelfSubjectAccessReview",
                "spec": response_spec,
                "status": {"allowed": self.allow, "denied": not self.allow},
            }
        if method == "POST":
            self.calls.append((method, path))
            self.create_posts.append((path, copy.deepcopy(body)))
            assert "?" not in path
            if self.conflict:
                raise KubernetesError(409)
            answer = copy.deepcopy(body)
            answer["metadata"]["uid"] = str(uuid4())
            self.conflicts[_object_path(body)] = copy.deepcopy(answer)
            if self.lost_response:
                raise TimeoutError("CREATE outcome unknown")
            if self.invalid_response:
                answer["metadata"]["name"] = "wrong"
            return answer
        if method == "GET" and self.current_uid_drift and self.create_posts:
            row = self.create_posts[-1][1]
            if path == _object_path(row):
                self.conflicts[path]["metadata"]["uid"] = str(uuid4())
        if method == "GET" and self.disappear and self.create_posts:
            row = self.create_posts[-1][1]
            if path == _object_path(row):
                raise KubernetesError(404)
        answer = super().request(method, path)
        if method == "GET" and self.node_drift_after_result_get and self.create_posts:
            row = self.create_posts[-1][1]
            if path == _object_path(row):
                self.node["metadata"]["uid"] = str(uuid4())
        return answer


def fixture(tmp_path):
    registered, target, items = pilot_fixture()
    directory = tmp_path / "install"
    directory.mkdir(mode=0o700)
    journal = S1InstallJournal(directory, registered, items, str(uuid4()), pilot_target=target)
    return registered, target, items, journal, PilotCreateAPI(registered, target)


def test_two_pilot_creates_keep_real_uid_responses_and_recheck_progress(tmp_path):
    _, _, _, journal, api = fixture(tmp_path)
    try:
        first, second = journal.items[:2]
        one = create_next_pilot_object(api, journal, first, expected_subject=SUBJECT)
        two = create_next_pilot_object(api, journal, second, expected_subject=SUBJECT)
        assert len(api.create_posts) == 2
        assert [path for path, _ in api.create_posts] == [
            _object_path(first).rsplit("/", 1)[0],
            _object_path(second).rsplit("/", 1)[0],
        ]
        assert one["uid"] != two["uid"]
        assert one["current_get_matched"] is True
        assert one["identity_postchecked"] is True
        assert one["pilot_install_complete"] is False
        assert two["host_or_gpu_state_verified"] is False
        assert journal.snapshot()["created_responses"] == 2
        assert journal.create_progress()["created"][0]["uid"] == one["uid"]
        assert (
            len(
                [
                    1
                    for method, path in api.calls
                    if method == "POST" and path == SELF_SUBJECT_REVIEW
                ]
            )
            == 2
        )
        assert (
            len(
                [
                    1
                    for method, path in api.calls
                    if method == "POST" and path == SELF_SUBJECT_ACCESS_REVIEW
                ]
            )
            == 2
        )
        assert len(api.calls) > 32  # exact-name and identity GETs happen on each step
    finally:
        journal.close()


def test_all_eight_create_port_calls_have_scoped_access_checks(tmp_path):
    _, target, _, journal, api = fixture(tmp_path)
    try:
        for row in journal.items:
            create_next_pilot_object(api, journal, row, expected_subject=SUBJECT)
        assert len(api.create_posts) == 8
        assert journal.snapshot()["created_responses"] == 8
        assert len(journal.rollback_review()["proposed_uid_precondition_deletes"]) == 8
        assert api.access_attributes == [
            {
                "group": row["apiVersion"].rsplit("/", 1)[0] if "/" in row["apiVersion"] else "",
                "resource": _object_path(row).rsplit("/", 2)[-2],
                "verb": "create",
                **(
                    {"namespace": row["metadata"]["namespace"]}
                    if "namespace" in row["metadata"]
                    else {}
                ),
            }
            for row in journal.items
        ]
        assert {path for path, _ in api.create_posts} == {
            _object_path(row).rsplit("/", 1)[0] for row in journal.items
        }
        assert target["system_namespace"] != target["trial_namespace"]
    finally:
        journal.close()


def test_current_authority_accepts_only_kubernetes_core_group_omission(tmp_path):
    _, _, _, journal, api = fixture(tmp_path)
    try:
        core = next(row for row in journal.items if row["kind"] == "ServiceAccount")
        api.omit_empty_group = True
        _current_authority(api, core, SUBJECT)

        non_core = next(row for row in journal.items if row["kind"] == "DaemonSet")
        api.returned_group = ""
        with pytest.raises(ValueError, match="S1PilotCreateAccessDenied"):
            _current_authority(api, non_core, SUBJECT)
    finally:
        journal.close()


@pytest.mark.parametrize(
    "fault", ["subject", "access", "scope", "transport", "collision", "prior_uid"]
)
def test_pilot_create_preconditions_fail_before_intent_or_create(tmp_path, fault):
    _, _, _, journal, api = fixture(tmp_path)
    try:
        first = journal.items[0]
        if fault == "subject":
            api.subject = "different"
        elif fault == "access":
            api.allow = False
        elif fault == "scope":
            api.scope["ca_sha256"] = "0" * 64
        elif fault == "transport":
            api.scope_verified = False
        elif fault == "collision":
            api.conflicts[_object_path(first)] = {"metadata": {"uid": str(uuid4())}}
        else:
            create_next_pilot_object(api, journal, first, expected_subject=SUBJECT)
            api.conflicts[_object_path(first)]["metadata"]["uid"] = str(uuid4())
            first = journal.items[1]
        head = journal.snapshot()["event_head"]
        posts = len(api.create_posts)
        with pytest.raises(ValueError):
            create_next_pilot_object(api, journal, first, expected_subject=SUBJECT)
        assert journal.snapshot()["event_head"] == head
        assert len(api.create_posts) == posts
    finally:
        journal.close()


def test_lost_create_response_leaves_unknown_and_never_reposts_after_restart(tmp_path):
    registered, target, items, journal, api = fixture(tmp_path)
    directory, attempt = journal.directory, journal.header["attempt_id"]
    first = journal.items[0]
    api.lost_response = True
    with pytest.raises(TimeoutError, match="outcome unknown"):
        create_next_pilot_object(api, journal, first, expected_subject=SUBJECT)
    assert journal.snapshot()["unknown_request_outcome"] is True
    assert len(api.create_posts) == 1
    journal.close()
    reopened = S1InstallJournal(directory, registered, items, attempt, pilot_target=target)
    try:
        with pytest.raises(ValueError, match="S1PilotCreateUnknownOutcome"):
            create_next_pilot_object(api, reopened, first, expected_subject=SUBJECT)
        assert len(api.create_posts) == 1
        assert reopened.rollback_review()["proposed_uid_precondition_deletes"] == []
    finally:
        reopened.close()


def test_invalid_create_response_retains_unknown_even_if_api_object_exists(tmp_path):
    _, _, _, journal, api = fixture(tmp_path)
    try:
        api.invalid_response = True
        with pytest.raises(ValueError, match="S1InstallResponseInvalid"):
            create_next_pilot_object(api, journal, journal.items[0], expected_subject=SUBJECT)
        assert journal.snapshot()["unknown_request_outcome"] is True
        assert len(api.create_posts) == 1
    finally:
        journal.close()


def test_post_response_uid_drift_is_not_accepted_as_current(tmp_path):
    _, _, _, journal, api = fixture(tmp_path)
    try:
        api.current_uid_drift = True
        with pytest.raises(ValueError, match="S1PilotCreateResultNotCurrent"):
            create_next_pilot_object(api, journal, journal.items[0], expected_subject=SUBJECT)
        assert journal.snapshot()["created_responses"] == 1
        assert journal.rollback_review()["delete_authorized"] is False
    finally:
        journal.close()


def test_node_drift_after_create_is_detected_by_post_snapshot(tmp_path):
    _, _, _, journal, api = fixture(tmp_path)
    try:
        api.node_drift_after_result_get = True
        with pytest.raises(ValueError, match="S1PilotNodeIdentityChanged"):
            create_next_pilot_object(api, journal, journal.items[0], expected_subject=SUBJECT)
        assert journal.snapshot()["created_responses"] == 1
        assert len(api.create_posts) == 1
    finally:
        journal.close()


@pytest.mark.parametrize(
    "fault, exception", [("conflict", KubernetesError), ("disappear", KubernetesError)]
)
def test_create_conflict_or_disappearing_object_never_retries(tmp_path, fault, exception):
    registered, target, items, journal, api = fixture(tmp_path)
    directory, attempt = journal.directory, journal.header["attempt_id"]
    first = journal.items[0]
    setattr(api, fault, True)
    with pytest.raises(exception):
        create_next_pilot_object(api, journal, first, expected_subject=SUBJECT)
    assert len(api.create_posts) == 1
    assert journal.snapshot()["unknown_request_outcome"] is (fault == "conflict")
    journal.close()
    reopened = S1InstallJournal(directory, registered, items, attempt, pilot_target=target)
    try:
        with pytest.raises(ValueError):
            create_next_pilot_object(api, reopened, first, expected_subject=SUBJECT)
        assert len(api.create_posts) == 1
    finally:
        reopened.close()


def test_forbidden_identity_get_never_creates(tmp_path):
    registered, target, items, journal, _ = fixture(tmp_path)

    class Forbidden(PilotCreateAPI):
        def request(self, method, path, body=None):
            if method == "GET" and path == "/api/v1/nodes/" + target["node"]:
                raise KubernetesError(403)
            return super().request(method, path, body)

    api = Forbidden(registered, target)
    try:
        with pytest.raises(KubernetesError) as error:
            create_next_pilot_object(api, journal, journal.items[0], expected_subject=SUBJECT)
        assert error.value.status == 403
        assert not api.create_posts
        assert journal.snapshot()["event_head"] == "0" * 64
    finally:
        journal.close()
