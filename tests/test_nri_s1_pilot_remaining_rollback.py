"""The five final pilot deletes require durable, current API-only absence evidence."""

import copy
from uuid import uuid4

import pytest
from gpu_platform_agent.kubernetes_http import KubernetesError
from gpu_platform_agent.nri_s1_install_journal import S1InstallJournal
from gpu_platform_agent.nri_s1_pilot_daemonset_cleanup import verify_daemonset_cleanup
from gpu_platform_agent.nri_s1_pilot_delete import delete_next_pilot_object
from gpu_platform_agent.nri_s1_pilot_delete_journal import DELETE_KINDS, S1PilotDeleteJournal
from gpu_platform_agent.nri_s1_pilot_object_cleanup import (
    inspect_object_absence,
    verify_object_absence,
)
from test_nri_s1_pilot_create import SUBJECT
from test_nri_s1_pilot_daemonset_cleanup import cleanup_fixture


def chain_fixture(tmp_path):
    values = cleanup_fixture(tmp_path)
    registered, target, items, install, first, second, api, bound, reader, runtime, journal = values
    verify_daemonset_cleanup(api, reader, second)
    third = S1PilotDeleteJournal(install, operation_index=2, predecessor=second)
    delete_next_pilot_object(api, third, expected_subject=SUBJECT, host=reader)
    return (
        registered,
        target,
        items,
        install,
        [first, second, third],
        api,
        bound,
        reader,
        runtime,
        journal,
    )


def finish_chain(install, journals, api):
    current = journals[-1]
    for index in range(3, len(DELETE_KINDS)):
        evidence = verify_object_absence(api, current)
        assert evidence["remaining_objects"] == len(DELETE_KINDS) - current.operation_index - 1
        following = S1PilotDeleteJournal(install, operation_index=index, predecessor=current)
        delete_next_pilot_object(api, following, expected_subject=SUBJECT)
        journals.append(following)
        current = following
    return verify_object_absence(api, current)


def close_fixture(install, journals, bound):
    bound.close()
    for delete in reversed(journals):
        delete.close()
    install.close()


def test_remaining_uid_chain_deletes_all_eight_objects_but_never_namespace_or_gpu(tmp_path):
    values = chain_fixture(tmp_path)
    _, target, _, install, journals, api, bound, _, _, _ = values
    try:
        final = finish_chain(install, journals, api)
        assert [journal.operation["kind"] for journal in journals] == list(DELETE_KINDS)
        assert final["rollback_chain_complete"] is True
        assert final["cleanup_complete"] is False
        assert final["gpu_released"] is False
        assert final["unknown_reservation_or_credit_released"] is False
        assert journals[-1].snapshot()["rollback_chain_complete"] is True
        assert api.conflicts == {}
        assert all(
            call[0] != "/api/v1/namespaces/" + target["system_namespace"]
            for call in api.delete_calls
        )
        assert [journal.operation["body"] for journal in journals[1:]] == [
            body for _path, body in api.delete_calls
        ]
        assert [attribute["resource"] for attribute in api.access_attributes[-6:]] == [
            "clusterrolebindings",
            "rolebindings",
            "clusterroles",
            "roles",
            "configmaps",
            "serviceaccounts",
        ]
    finally:
        close_fixture(install, journals, bound)


def test_fourth_journal_requires_durable_third_absence(tmp_path):
    values = chain_fixture(tmp_path)
    _, _, _, install, journals, api, bound, _, _, _ = values
    third = journals[-1]
    try:
        with pytest.raises(ValueError, match="S1PilotDeletePredecessorIncomplete"):
            S1PilotDeleteJournal(install, operation_index=3, predecessor=third)
        report = verify_object_absence(api, third)
        assert report["api_snapshot_only"] is True
        fourth = S1PilotDeleteJournal(install, operation_index=3, predecessor=third)
        journals.append(fourth)
        assert fourth.operation["kind"] == "RoleBinding"
    finally:
        close_fixture(install, journals, bound)


def test_absence_journal_recomputes_remaining_uid_digest(tmp_path):
    values = chain_fixture(tmp_path)
    _, _, _, install, journals, api, bound, _, _, _ = values
    third = journals[-1]
    try:
        report = inspect_object_absence(api, third)
        evidence = {
            key: report[key]
            for key in (
                "kind",
                "namespace",
                "name",
                "object_uid",
                "name_absent",
                "remaining_objects",
                "remaining_objects_digest",
                "identity_digest",
                "api_snapshot_only",
            )
        }
        evidence["remaining_objects_digest"] = "0" * 64
        with pytest.raises(ValueError, match="S1PilotDeleteCleanupEvidenceInvalid"):
            third.record_object_absence(evidence)
        assert third.snapshot()["cleanup_evidence_verified"] is False
    finally:
        close_fixture(install, journals, bound)


@pytest.mark.parametrize("fault", ["predecessor_replacement", "remaining_uid"])
def test_late_replacement_or_remaining_uid_drift_blocks_next_intent(tmp_path, fault):
    values = chain_fixture(tmp_path)
    _, _, _, install, journals, api, bound, _, _, _ = values
    third = journals[-1]
    try:
        verify_object_absence(api, third)
        fourth = S1PilotDeleteJournal(install, operation_index=3, predecessor=third)
        journals.append(fourth)
        if fault == "predecessor_replacement":
            replacement = copy.deepcopy(
                install.rows[("ClusterRoleBinding", None, third.operation["name"])]
            )
            replacement["metadata"]["uid"] = str(uuid4())
            api.conflicts[third.operation["path"]] = replacement
        else:
            api.conflicts[fourth.operation["path"]]["metadata"]["uid"] = str(uuid4())
        with pytest.raises(ValueError, match="S1PilotObjectAbsenceNameOrUIDChanged"):
            delete_next_pilot_object(api, fourth, expected_subject=SUBJECT)
        assert fourth.snapshot()["intent_durable"] is False
    finally:
        close_fixture(install, journals, bound)


@pytest.mark.parametrize("fault", ["lost", "conflict"])
def test_remaining_delete_unknown_outcome_is_not_retried_or_promoted(tmp_path, fault):
    values = chain_fixture(tmp_path)
    _, _, _, install, journals, api, bound, _, _, _ = values
    third = journals[-1]
    try:
        verify_object_absence(api, third)
        fourth = S1PilotDeleteJournal(install, operation_index=3, predecessor=third)
        journals.append(fourth)
        api.delete_lost_response = fault == "lost"
        api.delete_conflict = fault == "conflict"
        with pytest.raises((TimeoutError, KubernetesError)):
            delete_next_pilot_object(api, fourth, expected_subject=SUBJECT)
        assert fourth.snapshot()["unknown_delete_outcome"] is True
        calls = len(api.delete_calls)
        with pytest.raises(ValueError, match="S1PilotDeleteAlreadyAttempted"):
            delete_next_pilot_object(api, fourth, expected_subject=SUBJECT)
        with pytest.raises(ValueError, match="S1PilotObjectAbsenceDeleteReplyRequired"):
            verify_object_absence(api, fourth)
        assert len(api.delete_calls) == calls
    finally:
        close_fixture(install, journals, bound)


def test_full_delete_chain_and_final_absence_survive_restart(tmp_path):
    values = chain_fixture(tmp_path)
    registered, target, items, install, journals, api, bound, _, _, _ = values
    directory = install.directory
    attempt = install.header["attempt_id"]
    finish_chain(install, journals, api)
    close_fixture(install, journals, bound)

    reopened_install = S1InstallJournal(directory, registered, items, attempt, pilot_target=target)
    reopened = []
    predecessor = None
    try:
        for index in range(len(DELETE_KINDS)):
            current = S1PilotDeleteJournal(
                reopened_install, operation_index=index, predecessor=predecessor
            )
            reopened.append(current)
            predecessor = current
        assert reopened[-1].snapshot()["reply_durable"] is True
        assert reopened[-1].snapshot()["predecessor_absence_verified"] is True
        assert reopened[-1].snapshot()["rollback_chain_complete"] is True
        assert all(journal.snapshot()["cleanup_evidence_verified"] for journal in reopened)
    finally:
        for delete in reversed(reopened):
            delete.close()
        reopened_install.close()
