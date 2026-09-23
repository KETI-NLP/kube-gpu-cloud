"""Current API absence evidence for non-workload pilot rollback objects."""

from gpu_platform_evidence import digest
from gpu_platform_evidence.observation import check

from gpu_platform_agent.nri_s1_pilot_delete_journal import DELETE_KINDS
from gpu_platform_agent.nri_s1_preflight import inspect_pilot_cluster

IDENTITY_FIELDS = (
    "manifest_digest",
    "cluster_uid",
    "node_uid",
    "boot_id",
    "runtime_version",
    "preexisting_namespace_uids",
)


def _remaining_rows(objects):
    order = {kind: index for index, kind in enumerate(DELETE_KINDS)}
    return [
        {"kind": key[0], "namespace": key[1], "name": key[2], "uid": uid}
        for key, uid in sorted(objects.items(), key=lambda item: (order[item[0][0]], item[0][2]))
    ]


def inspect_object_absence(api, delete_journal):
    """Re-read one deleted API name and every remaining UID without mutation."""
    install = delete_journal.install
    target = install.pilot_target
    check(getattr(api, "scope_verified", False) is True, "S1PilotCleanupTransportUnverified")
    check(
        getattr(api, "scope", None)
        == {key: target[key] for key in ("context", "server", "ca_sha256")},
        "S1PilotCleanupTransportScopeMismatch",
    )
    state = delete_journal.snapshot()
    index = delete_journal.operation_index
    check(
        2 <= index < len(DELETE_KINDS)
        and delete_journal.operation["kind"] == DELETE_KINDS[index]
        and state["reply_durable"] is True
        and state["unknown_delete_outcome"] is False,
        "S1PilotObjectAbsenceDeleteReplyRequired",
    )
    progress = install.create_progress()
    expected = {
        (item["kind"], item["namespace"], item["name"]): item["uid"] for item in progress["created"]
    }
    for prior in delete_journal.prior_operations:
        expected.pop((prior["kind"], prior["namespace"], prior["name"]))
    operation = delete_journal.operation
    key = (operation["kind"], operation["namespace"], operation["name"])
    object_uid = operation["body"]["preconditions"]["uid"]
    check(expected.get(key) == object_uid, "S1PilotObjectAbsenceUIDChanged")
    expected.pop(key)
    before = inspect_pilot_cluster(api, install.registered, install.candidate_items, target)
    visible = {
        (item["kind"], item["namespace"], item["name"]): item["uid"]
        for item in before["name_conflicts"]
    }
    check(visible == expected, "S1PilotObjectAbsenceNameOrUIDChanged")
    after = inspect_pilot_cluster(api, install.registered, install.candidate_items, target)
    after_visible = {
        (item["kind"], item["namespace"], item["name"]): item["uid"]
        for item in after["name_conflicts"]
    }
    check(
        after_visible == expected
        and all(before[field] == after[field] for field in IDENTITY_FIELDS),
        "S1PilotObjectAbsenceSnapshotChanged",
    )
    rows = _remaining_rows(expected)
    evidence = {
        "kind": operation["kind"],
        "namespace": operation["namespace"],
        "name": operation["name"],
        "object_uid": object_uid,
        "name_absent": True,
        "remaining_objects": len(rows),
        "remaining_objects_digest": digest(rows),
        "identity_digest": digest({field: before[field] for field in IDENTITY_FIELDS}),
        "api_snapshot_only": True,
    }
    return {
        **evidence,
        "cleanup_evidence_digest": digest(evidence),
        "predecessor_absence_verified": True,
        "rollback_chain_complete": index == len(DELETE_KINDS) - 1,
        "cleanup_complete": False,
        "gpu_released": False,
        "unknown_reservation_or_credit_released": False,
    }


def verify_object_absence(api, delete_journal):
    """Durably retain one current API-only absence snapshot."""
    report = inspect_object_absence(api, delete_journal)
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
    check(
        delete_journal.record_object_absence(evidence) == "CleanupEvidenceDurable",
        "S1PilotObjectAbsenceEvidenceNotNew",
    )
    return report
