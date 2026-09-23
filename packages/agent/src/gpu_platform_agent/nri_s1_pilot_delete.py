"""One UID-precondition pilot DELETE port; no live transport or cleanup authority."""

from gpu_platform_evidence import digest
from gpu_platform_evidence.observation import check

from gpu_platform_agent.kubernetes_http import KubernetesError
from gpu_platform_agent.nri_s1_pilot_create import _current_authority
from gpu_platform_agent.nri_s1_pilot_delete_journal import DELETE_KINDS
from gpu_platform_agent.nri_s1_preflight import _object_path, inspect_pilot_cluster


def delete_next_pilot_object(api, delete_journal, *, expected_subject, host=None):
    """Issue one reverse-order DELETE only after durable UID-bound prerequisites.

    An accepted reply and name 404 are neither host cleanup nor GPU return.
    The injected port's scope claim is not independent approval evidence.
    """
    install = delete_journal.install
    target = install.pilot_target
    check(type(target) is dict, "S1PilotDeleteTargetRequired")
    check(getattr(api, "scope_verified", False) is True, "S1PilotDeleteTransportUnverified")
    check(
        getattr(api, "scope", None)
        == {key: target[key] for key in ("context", "server", "ca_sha256")},
        "S1PilotDeleteTransportScopeMismatch",
    )
    check(
        delete_journal.header["pilot_target_digest"] == digest(target),
        "S1PilotDeleteTargetChanged",
    )
    progress = install.create_progress()
    check(
        len(progress["created"]) == 8 and not progress["unknown_request_outcome"],
        "S1PilotDeleteCreateResponsesIncomplete",
    )
    check(not delete_journal.snapshot()["intent_durable"], "S1PilotDeleteAlreadyAttempted")
    if delete_journal.operation_index == 1:
        from gpu_platform_agent.nri_s1_pilot_job_cleanup import inspect_job_child_cleanup

        current_cleanup = inspect_job_child_cleanup(api, delete_journal.predecessor)
        check(
            current_cleanup["child_cleanup_verified"] is True,
            "S1PilotDeletePredecessorNotCurrent",
        )
    elif delete_journal.operation_index == 2:
        from gpu_platform_agent.nri_s1_pilot_daemonset_cleanup import (
            inspect_daemonset_cleanup,
        )

        check(host is not None, "S1PilotHostCleanupReaderRequired")
        current_cleanup = inspect_daemonset_cleanup(api, host, delete_journal.predecessor)
        check(
            current_cleanup["child_cleanup_verified"] is True
            and current_cleanup["host_cleanup_contract_verified"] is True,
            "S1PilotDeletePredecessorNotCurrent",
        )
    elif delete_journal.operation_index >= 3:
        from gpu_platform_agent.nri_s1_pilot_object_cleanup import inspect_object_absence

        current_cleanup = inspect_object_absence(api, delete_journal.predecessor)
        check(
            current_cleanup["predecessor_absence_verified"] is True
            and current_cleanup["cleanup_evidence_digest"]
            == delete_journal.predecessor.snapshot()["cleanup_evidence_digest"],
            "S1PilotDeletePredecessorNotCurrent",
        )
    operation = delete_journal.operation
    expected = {
        (item["kind"], item["namespace"], item["name"]): item["uid"] for item in progress["created"]
    }
    for prior in delete_journal.prior_operations:
        expected.pop((prior["kind"], prior["namespace"], prior["name"]))
    key = (operation["kind"], operation["namespace"], operation["name"])
    check(
        key in expected
        and operation["body"]["preconditions"]["uid"] == expected[key]
        and operation["kind"] == DELETE_KINDS[delete_journal.operation_index],
        "S1PilotDeleteOperationChanged",
    )
    row = install.rows[key]
    check(operation["path"] == _object_path(row), "S1PilotDeleteOperationChanged")
    before = inspect_pilot_cluster(api, install.registered, install.candidate_items, target)
    actual = {
        (item["kind"], item["namespace"], item["name"]): item["uid"]
        for item in before["name_conflicts"]
    }
    check(actual == expected, "S1PilotDeleteNameOrUIDChanged")
    current = api.request("GET", operation["path"])
    metadata = current.get("metadata") if type(current) is dict else None
    check(
        type(current) is dict
        and current.get("apiVersion") == row["apiVersion"]
        and current.get("kind") == row["kind"]
        and type(metadata) is dict
        and metadata.get("name") == key[2]
        and metadata.get("namespace") == key[1]
        and metadata.get("uid") == expected[key]
        and metadata.get("deletionTimestamp") is None,
        "S1PilotDeleteCurrentObjectChanged",
    )
    _current_authority(api, row, expected_subject, verb="delete")
    check(delete_journal.begin_delete() == "IntentDurable", "S1PilotDeleteIntentNotNew")
    status, body = api.delete_with_status(operation["path"], operation["body"])
    check(delete_journal.record_reply(status, body) == "ReplyDurable", "S1PilotDeleteReplyNotNew")
    try:
        observed = api.request("GET", operation["path"])
    except KubernetesError as error:
        if error.status != 404:
            raise
        observation = "NameAbsentAtInstant"
    else:
        metadata = observed.get("metadata") if type(observed) is dict else None
        check(
            type(observed) is dict
            and observed.get("apiVersion") == row["apiVersion"]
            and observed.get("kind") == row["kind"]
            and type(metadata) is dict
            and metadata.get("name") == key[2]
            and metadata.get("namespace") == key[1]
            and metadata.get("uid") == expected[key],
            "S1PilotDeleteReplacementProtected",
        )
        observation = "SameUIDStillPresentOrTerminating"
    after = inspect_pilot_cluster(api, install.registered, install.candidate_items, target)
    after_objects = {
        (item["kind"], item["namespace"], item["name"]): item["uid"]
        for item in after["name_conflicts"]
    }
    expected_after = expected.copy()
    if observation == "NameAbsentAtInstant":
        expected_after.pop(key)
    check(
        after_objects == expected_after
        and all(
            before[field] == after[field]
            for field in (
                "manifest_digest",
                "cluster_uid",
                "node_uid",
                "boot_id",
                "runtime_version",
                "preexisting_namespace_uids",
            )
        ),
        "S1PilotDeletePostSnapshotChanged",
    )
    return {
        "kind": operation["kind"],
        "namespace": operation["namespace"],
        "name": operation["name"],
        "uid_precondition": expected[key],
        "reply_status": status,
        "object_observation": observation,
        "delete_event_head": delete_journal.snapshot()["event_head"],
        "cleanup_complete": False,
        "gpu_released": False,
        "unknown_reservation_or_credit_released": False,
    }


def delete_first_pilot_object(api, delete_journal, *, expected_subject):
    """Compatibility wrapper restricted to the first reverse-order Job DELETE."""
    check(
        delete_journal.operation_index == 0 and delete_journal.operation["kind"] == "Job",
        "S1PilotDeleteSequenceInvalid",
    )
    return delete_next_pilot_object(api, delete_journal, expected_subject=expected_subject)
