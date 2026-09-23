"""Job child inventory gates the second pilot delete without claiming host cleanup."""

import copy
from urllib.parse import parse_qs, urlsplit
from uuid import uuid4

import pytest
from gpu_platform_agent.kubernetes_http import KubernetesError
from gpu_platform_agent.nri_s1_install_journal import S1InstallJournal
from gpu_platform_agent.nri_s1_pilot_create import (
    _create_next_pilot_object as create_next_pilot_object,
)
from gpu_platform_agent.nri_s1_pilot_delete import (
    delete_first_pilot_object,
    delete_next_pilot_object,
)
from gpu_platform_agent.nri_s1_pilot_delete_journal import S1PilotDeleteJournal
from gpu_platform_agent.nri_s1_pilot_job_cleanup import verify_job_child_cleanup
from test_nri_s1_pilot_create import SUBJECT
from test_nri_s1_pilot_delete import PilotDeleteAPI
from test_nri_s1_preflight import pilot_fixture


class CleanupAPI(PilotDeleteAPI):
    def __init__(self, registered, target):
        super().__init__(registered, target)
        self.target = target
        self.pods = []
        self.page_size = 100
        self.list_resource_version = "101"
        self.resource_version_drift = False
        self.list_calls = []

    def request(self, method, path, body=None):
        trial_prefix = "/api/v1/namespaces/" + self.target["trial_namespace"] + "/pods?"
        if method == "GET" and path.startswith(trial_prefix):
            self.calls.append((method, path))
            self.list_calls.append(path)
            query = parse_qs(urlsplit(path).query)
            offset = int(query.get("continue", ["0"])[0])
            size = min(int(query["limit"][0]), self.page_size)
            rows = copy.deepcopy(self.pods[offset : offset + size])
            following = offset + len(rows)
            continuation = str(following) if following < len(self.pods) else ""
            version = (
                str(int(self.list_resource_version) + len(self.list_calls) - 1)
                if self.resource_version_drift
                else self.list_resource_version
            )
            return {
                "apiVersion": "v1",
                "kind": "PodList",
                "metadata": {"resourceVersion": version, "continue": continuation},
                "items": rows,
            }
        return super().request(method, path, body)


def fixture(tmp_path):
    registered, target, items = pilot_fixture()
    directory = tmp_path / "install"
    directory.mkdir(mode=0o700)
    install = S1InstallJournal(directory, registered, items, str(uuid4()), pilot_target=target)
    api = CleanupAPI(registered, target)
    for row in install.items:
        create_next_pilot_object(api, install, row, expected_subject=SUBJECT)
    first = S1PilotDeleteJournal(install)
    delete_first_pilot_object(api, first, expected_subject=SUBJECT)
    return registered, target, items, install, first, api


def pod(target, *, owner_uid=None, owner_name="cpu-canary1"):
    owners = []
    if owner_uid is not None:
        owners = [
            {
                "apiVersion": "batch/v1",
                "kind": "Job",
                "name": owner_name,
                "uid": owner_uid,
                "controller": True,
            }
        ]
    return {
        "apiVersion": "v1",
        "kind": "Pod",
        "metadata": {
            "name": "pod-" + str(uuid4())[:8],
            "namespace": target["trial_namespace"],
            "uid": str(uuid4()),
            "ownerReferences": owners,
        },
    }


def test_empty_owned_child_snapshot_gates_second_daemonset_uid_delete(tmp_path):
    _, target, _, install, first, api = fixture(tmp_path)
    try:
        api.pods = [pod(install.pilot_target)]
        evidence = verify_job_child_cleanup(api, first)
        assert evidence["child_cleanup_verified"] is True
        assert evidence["inspected_pods"] == 1
        assert evidence["owned_pod_uids"] == []
        assert evidence["host_nri_cleanup_verified"] is False
        assert evidence["gpu_released"] is False
        assert first.snapshot()["child_cleanup_verified"] is True
        second = S1PilotDeleteJournal(install, operation_index=1, predecessor=first)
        try:
            assert second.operation["kind"] == "DaemonSet"
            report = delete_next_pilot_object(api, second, expected_subject=SUBJECT)
            assert report["kind"] == "DaemonSet"
            assert report["cleanup_complete"] is False
            assert report["gpu_released"] is False
            assert len(api.delete_calls) == 2
            assert len(api.conflicts) == 6
            assert api.access_attributes[-1] == {
                "group": "apps",
                "resource": "daemonsets",
                "verb": "delete",
                "name": second.operation["name"],
                "namespace": target["system_namespace"],
            }
        finally:
            second.close()
    finally:
        first.close()
        install.close()


def test_second_delete_journal_requires_durable_child_cleanup(tmp_path):
    _, _, _, install, first, _ = fixture(tmp_path)
    try:
        with pytest.raises(ValueError, match="S1PilotDeletePredecessorIncomplete"):
            S1PilotDeleteJournal(install, operation_index=1, predecessor=first)
        assert not (install.directory / "s1-pilot-delete-2.sqlite").exists()
    finally:
        first.close()
        install.close()


@pytest.mark.parametrize("match", ["uid", "name"])
def test_visible_owned_or_same_name_replacement_pod_blocks_cleanup(tmp_path, match):
    _, target, _, install, first, api = fixture(tmp_path)
    try:
        uid = first.operation["body"]["preconditions"]["uid"]
        api.pods = [
            pod(
                target,
                owner_uid=uid if match == "uid" else str(uuid4()),
                owner_name="different" if match == "uid" else first.operation["name"],
            )
        ]
        with pytest.raises(ValueError, match="S1PilotJobChildrenStillVisible"):
            verify_job_child_cleanup(api, first)
        assert first.snapshot()["child_cleanup_verified"] is False
    finally:
        first.close()
        install.close()


def test_paginated_snapshot_is_bounded_and_resource_version_stable(tmp_path):
    _, target, _, install, first, api = fixture(tmp_path)
    try:
        api.page_size = 1
        api.pods = [pod(target), pod(target), pod(target)]
        evidence = verify_job_child_cleanup(api, first)
        assert evidence["pod_list_pages"] == 3
        assert evidence["inspected_pods"] == 3
        assert [parse_qs(urlsplit(path).query)["continue"] for path in api.list_calls[1:]] == [
            ["1"],
            ["2"],
        ]
    finally:
        first.close()
        install.close()


def test_resource_version_drift_blocks_durable_evidence(tmp_path):
    _, target, _, install, first, api = fixture(tmp_path)
    try:
        api.page_size = 1
        api.pods = [pod(target), pod(target)]
        api.resource_version_drift = True
        with pytest.raises(ValueError, match="S1PilotPodListSnapshotChanged"):
            verify_job_child_cleanup(api, first)
        assert first.snapshot()["child_cleanup_verified"] is False
    finally:
        first.close()
        install.close()


@pytest.mark.parametrize("fault", ["scope", "transport", "duplicate"])
def test_unverified_scope_or_duplicate_pod_blocks_cleanup_evidence(tmp_path, fault):
    _, target, _, install, first, api = fixture(tmp_path)
    try:
        if fault == "scope":
            api.scope["server"] = "https://different.invalid"
        elif fault == "transport":
            api.scope_verified = False
        else:
            one = pod(target)
            api.pods = [one, copy.deepcopy(one)]
        with pytest.raises(ValueError):
            verify_job_child_cleanup(api, first)
        assert first.snapshot()["child_cleanup_verified"] is False
    finally:
        first.close()
        install.close()


@pytest.mark.parametrize("fault", ["lost", "conflict"])
def test_second_delete_ambiguous_outcome_survives_without_retry(tmp_path, fault):
    _, _, _, install, first, api = fixture(tmp_path)
    try:
        verify_job_child_cleanup(api, first)
        second = S1PilotDeleteJournal(install, operation_index=1, predecessor=first)
        try:
            api.delete_lost_response = fault == "lost"
            api.delete_conflict = fault == "conflict"
            with pytest.raises((TimeoutError, KubernetesError)):
                delete_next_pilot_object(api, second, expected_subject=SUBJECT)
            assert second.snapshot()["unknown_delete_outcome"] is True
            calls = len(api.delete_calls)
            with pytest.raises(ValueError, match="S1PilotDeleteAlreadyAttempted"):
                delete_next_pilot_object(api, second, expected_subject=SUBJECT)
            assert len(api.delete_calls) == calls
        finally:
            second.close()
    finally:
        first.close()
        install.close()


def test_late_owned_pod_after_durable_evidence_blocks_second_delete(tmp_path):
    _, target, _, install, first, api = fixture(tmp_path)
    try:
        verify_job_child_cleanup(api, first)
        second = S1PilotDeleteJournal(install, operation_index=1, predecessor=first)
        try:
            api.pods = [
                pod(
                    target,
                    owner_uid=first.operation["body"]["preconditions"]["uid"],
                )
            ]
            with pytest.raises(ValueError, match="S1PilotJobChildrenStillVisible"):
                delete_next_pilot_object(api, second, expected_subject=SUBJECT)
            assert second.snapshot()["intent_durable"] is False
            assert len(api.delete_calls) == 1
        finally:
            second.close()
    finally:
        first.close()
        install.close()


def test_job_name_replacement_or_node_drift_blocks_cleanup(tmp_path):
    _, _, _, install, first, api = fixture(tmp_path)
    try:
        api.conflicts[first.operation["path"]] = {
            "apiVersion": "batch/v1",
            "kind": "Job",
            "metadata": {
                "name": first.operation["name"],
                "namespace": first.operation["namespace"],
                "uid": str(uuid4()),
            },
        }
        with pytest.raises(ValueError, match="S1PilotJobCleanupNameOrUIDChanged"):
            verify_job_child_cleanup(api, first)
        api.conflicts.pop(first.operation["path"])
        api.node["metadata"]["uid"] = str(uuid4())
        with pytest.raises(ValueError, match="S1PilotNodeIdentityChanged"):
            verify_job_child_cleanup(api, first)
    finally:
        first.close()
        install.close()


def test_cleanup_evidence_and_second_journal_survive_restart(tmp_path):
    registered, target, items, install, first, api = fixture(tmp_path)
    directory = install.directory
    attempt = install.header["attempt_id"]
    verify_job_child_cleanup(api, first)
    first.close()
    install.close()
    reopened_install = S1InstallJournal(directory, registered, items, attempt, pilot_target=target)
    reopened_first = S1PilotDeleteJournal(reopened_install)
    second = S1PilotDeleteJournal(reopened_install, operation_index=1, predecessor=reopened_first)
    try:
        assert reopened_first.snapshot()["child_cleanup_verified"] is True
        assert second.operation["kind"] == "DaemonSet"
        assert second.snapshot()["intent_durable"] is False
    finally:
        second.close()
        reopened_first.close()
        reopened_install.close()
