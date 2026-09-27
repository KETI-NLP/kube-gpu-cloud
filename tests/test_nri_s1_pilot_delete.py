"""One-object pilot DELETE uses only a fake API and never proves GPU return."""

import copy
import sqlite3
from concurrent.futures import ThreadPoolExecutor
from threading import Barrier
from uuid import uuid4

import pytest
from gpu_platform_agent.kubernetes_http import KubernetesError
from gpu_platform_agent.nri_s1_install_journal import S1InstallJournal
from gpu_platform_agent.nri_s1_pilot_create import (
    _create_next_pilot_object as create_next_pilot_object,
)
from gpu_platform_agent.nri_s1_pilot_delete import delete_first_pilot_object
from gpu_platform_agent.nri_s1_pilot_delete_journal import S1PilotDeleteJournal
from test_nri_s1_pilot_create import SUBJECT, PilotCreateAPI
from test_nri_s1_preflight import pilot_fixture


class PilotDeleteAPI(PilotCreateAPI):
    def __init__(self, registered, target):
        super().__init__(registered, target)
        self.delete_calls = []
        self.delete_status = 200
        self.delete_body = {"apiVersion": "v1", "kind": "Status", "status": "Success"}
        self.delete_lost_response = False
        self.delete_conflict = False
        self.leave_present = False
        self.replace_after_delete = False
        self.node_drift_after_delete = False

    def delete_with_status(self, path, body):
        self.delete_calls.append((path, copy.deepcopy(body)))
        if self.delete_conflict:
            raise KubernetesError(409)
        if not self.leave_present:
            self.conflicts.pop(path)
        if self.replace_after_delete:
            replacement = copy.deepcopy(self.create_posts[-1][1])
            replacement["metadata"]["uid"] = str(uuid4())
            self.conflicts[path] = replacement
        if self.node_drift_after_delete:
            self.node["metadata"]["uid"] = str(uuid4())
        if self.delete_lost_response:
            raise TimeoutError("DELETE outcome unknown")
        return self.delete_status, copy.deepcopy(self.delete_body)


def fixture(tmp_path):
    registered, target, items = pilot_fixture()
    directory = tmp_path / "install"
    directory.mkdir(mode=0o700)
    attempt = str(uuid4())
    install = S1InstallJournal(directory, registered, items, attempt, pilot_target=target)
    api = PilotDeleteAPI(registered, target)
    for row in install.items:
        create_next_pilot_object(api, install, row, expected_subject=SUBJECT)
    journal = S1PilotDeleteJournal(install)
    return registered, target, items, attempt, install, journal, api


def test_uid_guarded_first_delete_is_durable_but_never_cleanup_authority(tmp_path):
    registered, target, items, attempt, install, journal, api = fixture(tmp_path)
    try:
        operation = journal.operation
        report = delete_first_pilot_object(api, journal, expected_subject=SUBJECT)
        assert operation["kind"] == "Job"
        assert len(api.delete_calls) == 1
        assert api.delete_calls == [(operation["path"], operation["body"])]
        assert operation["body"]["preconditions"]["uid"] == report["uid_precondition"]
        assert report["object_observation"] == "NameAbsentAtInstant"
        assert report["cleanup_complete"] is False
        assert report["gpu_released"] is False
        assert report["unknown_reservation_or_credit_released"] is False
        assert journal.snapshot()["reply_durable"] is True
        assert journal.snapshot()["cleanup_complete"] is False
        assert len(api.conflicts) == 7
    finally:
        journal.close()
        install.close()
    reopened_install = S1InstallJournal(
        install.directory, registered, items, attempt, pilot_target=target
    )
    reopened = S1PilotDeleteJournal(reopened_install)
    try:
        assert reopened.snapshot()["reply_durable"] is True
        with pytest.raises(ValueError, match="S1PilotDeleteAlreadyAttempted"):
            delete_first_pilot_object(api, reopened, expected_subject=SUBJECT)
        assert len(api.delete_calls) == 1
    finally:
        reopened.close()
        reopened_install.close()


@pytest.mark.parametrize("fault", ["lost", "conflict"])
def test_ambiguous_delete_outcome_survives_restart_without_retry(tmp_path, fault):
    registered, target, items, attempt, install, journal, api = fixture(tmp_path)
    if fault == "lost":
        api.delete_lost_response = True
    else:
        api.delete_conflict = True
    with pytest.raises((TimeoutError, KubernetesError)):
        delete_first_pilot_object(api, journal, expected_subject=SUBJECT)
    assert journal.snapshot()["unknown_delete_outcome"] is True
    assert journal.snapshot()["gpu_released"] is False
    assert len(api.delete_calls) == 1
    journal.close()
    install.close()
    reopened_install = S1InstallJournal(
        install.directory, registered, items, attempt, pilot_target=target
    )
    reopened = S1PilotDeleteJournal(reopened_install)
    try:
        with pytest.raises(ValueError, match="S1PilotDeleteAlreadyAttempted"):
            delete_first_pilot_object(api, reopened, expected_subject=SUBJECT)
        assert len(api.delete_calls) == 1
        assert reopened.snapshot()["unknown_delete_outcome"] is True
    finally:
        reopened.close()
        reopened_install.close()


@pytest.mark.parametrize("fault", ["replacement", "subject", "access", "transport"])
def test_preconditions_block_before_delete_intent(tmp_path, fault):
    _, _, _, _, install, journal, api = fixture(tmp_path)
    try:
        if fault == "replacement":
            api.conflicts[journal.operation["path"]]["metadata"]["uid"] = str(uuid4())
        elif fault == "subject":
            api.subject = "other"
        elif fault == "access":
            api.allow = False
        else:
            api.scope_verified = False
        with pytest.raises(ValueError):
            delete_first_pilot_object(api, journal, expected_subject=SUBJECT)
        assert journal.snapshot()["event_head"] == "0" * 64
        assert api.delete_calls == []
    finally:
        journal.close()
        install.close()


def test_accepted_202_with_same_uid_still_present_is_not_cleanup(tmp_path):
    _, _, _, _, install, journal, api = fixture(tmp_path)
    try:
        api.delete_status = 202
        api.leave_present = True
        report = delete_first_pilot_object(api, journal, expected_subject=SUBJECT)
        assert report["object_observation"] == "SameUIDStillPresentOrTerminating"
        assert report["cleanup_complete"] is False
        assert report["gpu_released"] is False
        assert journal.snapshot()["reply_durable"] is True
    finally:
        journal.close()
        install.close()


def test_invalid_delete_reply_keeps_unknown_outcome(tmp_path):
    _, _, _, _, install, journal, api = fixture(tmp_path)
    try:
        api.delete_status = 404
        with pytest.raises(ValueError, match="S1PilotDeleteReplyInvalid"):
            delete_first_pilot_object(api, journal, expected_subject=SUBJECT)
        assert journal.snapshot()["unknown_delete_outcome"] is True
        assert len(api.delete_calls) == 1
    finally:
        journal.close()
        install.close()


@pytest.mark.parametrize(
    "status, body",
    [
        (200, {"apiVersion": "v1", "kind": "Status", "status": "Failure"}),
        (202, None),
        (204, {"apiVersion": "v1", "kind": "Status", "status": "Success"}),
    ],
)
def test_malformed_success_reply_stays_unknown(tmp_path, status, body):
    _, _, _, _, install, journal, api = fixture(tmp_path)
    try:
        api.delete_status = status
        api.delete_body = body
        with pytest.raises(ValueError, match="S1PilotDeleteReplyInvalid"):
            delete_first_pilot_object(api, journal, expected_subject=SUBJECT)
        assert journal.snapshot()["unknown_delete_outcome"] is True
    finally:
        journal.close()
        install.close()


def test_204_without_body_still_requires_independent_cleanup_evidence(tmp_path):
    _, _, _, _, install, journal, api = fixture(tmp_path)
    try:
        api.delete_status = 204
        api.delete_body = None
        report = delete_first_pilot_object(api, journal, expected_subject=SUBJECT)
        assert report["reply_status"] == 204
        assert report["cleanup_complete"] is False
        assert report["gpu_released"] is False
    finally:
        journal.close()
        install.close()


@pytest.mark.parametrize("status", [200, 202])
def test_exact_deleted_object_reply_is_durable_but_not_cleanup(tmp_path, status):
    _, _, _, _, install, journal, api = fixture(tmp_path)
    try:
        operation = journal.operation
        body = copy.deepcopy(api.conflicts[operation["path"]])
        body["metadata"]["deletionTimestamp"] = "2026-09-27T12:00:00Z"
        api.delete_status = status
        api.delete_body = body
        report = delete_first_pilot_object(api, journal, expected_subject=SUBJECT)
        assert report["reply_status"] == status
        assert report["object_observation"] == "NameAbsentAtInstant"
        assert journal.snapshot()["reply_durable"] is True
        assert report["cleanup_complete"] is False
        assert report["gpu_released"] is False
    finally:
        journal.close()
        install.close()


@pytest.mark.parametrize(
    "change",
    ["api_version", "kind", "name", "namespace", "uid", "timestamp", "status"],
)
def test_deleted_object_reply_requires_exact_operation_identity(tmp_path, change):
    _, _, _, _, install, journal, api = fixture(tmp_path)
    try:
        operation = journal.operation
        body = copy.deepcopy(api.conflicts[operation["path"]])
        body["metadata"]["deletionTimestamp"] = "2026-09-27T12:00:00Z"
        if change == "api_version":
            body["apiVersion"] = "v1"
        elif change == "kind":
            body["kind"] = "Pod"
        elif change == "name":
            body["metadata"]["name"] = "replacement"
        elif change == "namespace":
            body["metadata"]["namespace"] = "other"
        elif change == "uid":
            body["metadata"]["uid"] = str(uuid4())
        elif change == "timestamp":
            body["metadata"].pop("deletionTimestamp")
        else:
            api.delete_status = 204
        api.delete_body = body
        with pytest.raises(ValueError, match="S1PilotDeleteReplyInvalid"):
            delete_first_pilot_object(api, journal, expected_subject=SUBJECT)
        assert journal.snapshot()["unknown_delete_outcome"] is True
        assert len(api.delete_calls) == 1
    finally:
        journal.close()
        install.close()


@pytest.mark.parametrize(
    "fault, reason",
    [
        ("replace_after_delete", "S1PilotDeleteReplacementProtected"),
        ("node_drift_after_delete", "S1PilotNodeIdentityChanged"),
    ],
)
def test_post_delete_replacement_or_node_drift_fails_without_retry(tmp_path, fault, reason):
    _, _, _, _, install, journal, api = fixture(tmp_path)
    try:
        setattr(api, fault, True)
        with pytest.raises(ValueError, match=reason):
            delete_first_pilot_object(api, journal, expected_subject=SUBJECT)
        assert journal.snapshot()["reply_durable"] is True
        assert journal.snapshot()["cleanup_complete"] is False
        assert len(api.delete_calls) == 1
    finally:
        journal.close()
        install.close()


def test_missing_create_response_blocks_delete_journal_before_file_creation(tmp_path):
    registered, target, items = pilot_fixture()
    directory = tmp_path / "incomplete"
    directory.mkdir(mode=0o700)
    install = S1InstallJournal(directory, registered, items, str(uuid4()), pilot_target=target)
    try:
        api = PilotDeleteAPI(registered, target)
        for row in install.items[:-1]:
            create_next_pilot_object(api, install, row, expected_subject=SUBJECT)
        with pytest.raises(ValueError, match="S1PilotDeleteCreateResponsesIncomplete"):
            S1PilotDeleteJournal(install)
        assert not (directory / "s1-pilot-delete.sqlite").exists()
    finally:
        install.close()


def test_delete_journal_rejects_tamper_and_cannot_rebind_create_head(tmp_path):
    registered, target, items, attempt, install, journal, _ = fixture(tmp_path)
    path = install.directory / "s1-pilot-delete.sqlite"
    journal.begin_delete()
    with pytest.raises(sqlite3.DatabaseError):
        journal.c.execute("UPDATE events SET body='{}' WHERE seq=1")
    journal.close()
    install.close()
    reopened_install = S1InstallJournal(
        path.parent, registered, items, attempt, pilot_target=target
    )
    reopened = S1PilotDeleteJournal(reopened_install)
    try:
        assert reopened.snapshot()["unknown_delete_outcome"] is True
    finally:
        reopened.close()
        reopened_install.close()


def test_in_memory_operation_tamper_cannot_redirect_delete(tmp_path):
    _, _, _, _, install, journal, api = fixture(tmp_path)
    try:
        journal.operation["path"] = "/api/v1/namespaces/kube-system"
        with pytest.raises(ValueError, match="S1PilotDeleteCreateJournalChanged"):
            delete_first_pilot_object(api, journal, expected_subject=SUBJECT)
        assert api.delete_calls == []
    finally:
        journal.close()
        install.close()


def test_two_delete_writers_commit_only_one_intent(tmp_path):
    registered, target, items, attempt, install, journal, _ = fixture(tmp_path)
    directory = install.directory
    journal.close()
    install.close()
    barrier = Barrier(2)

    def writer():
        own_install = S1InstallJournal(directory, registered, items, attempt, pilot_target=target)
        own_delete = S1PilotDeleteJournal(own_install)
        barrier.wait()
        try:
            return own_delete.begin_delete()
        finally:
            own_delete.close()
            own_install.close()

    with ThreadPoolExecutor(max_workers=2) as pool:
        results = list(pool.map(lambda _: writer(), range(2)))
    assert sorted(results) == ["IntentDurable", "UnknownRequestOutcome"]
