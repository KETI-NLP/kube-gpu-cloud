"""One-object pilot CREATE port; no credential discovery or live CLI wiring."""

from gpu_platform_evidence import digest
from gpu_platform_evidence.observation import check

from gpu_platform_agent.nri_s1_preflight import _object_path, inspect_pilot_cluster
from gpu_platform_agent.nri_s1_rollback import _identity

SELF_SUBJECT_REVIEW = "/apis/authentication.k8s.io/v1/selfsubjectreviews"
SELF_SUBJECT_ACCESS_REVIEW = "/apis/authorization.k8s.io/v1/selfsubjectaccessreviews"


def _current_authority(api, row, expected_subject, *, verb="create"):
    check(verb in {"create", "delete"}, "S1PilotWriteVerbInvalid")
    check(
        type(expected_subject) is str
        and 0 < len(expected_subject) <= 256
        and expected_subject.strip() == expected_subject,
        "S1PilotCreateSubjectInvalid",
    )
    who = api.request(
        "POST",
        SELF_SUBJECT_REVIEW,
        {"apiVersion": "authentication.k8s.io/v1", "kind": "SelfSubjectReview"},
    )
    check(
        type(who) is dict
        and who.get("apiVersion") == "authentication.k8s.io/v1"
        and who.get("kind") == "SelfSubjectReview"
        and type(who.get("status")) is dict
        and type(who["status"].get("userInfo")) is dict
        and who["status"]["userInfo"].get("username") == expected_subject,
        "S1PilotCreateSubjectChanged",
    )
    version = row["apiVersion"]
    attributes = {
        "group": version.rsplit("/", 1)[0] if "/" in version else "",
        "resource": _object_path(row).rsplit("/", 2)[-2],
        "verb": verb,
    }
    if verb == "delete":
        attributes["name"] = row["metadata"]["name"]
    namespace = row["metadata"].get("namespace")
    if namespace is not None:
        attributes["namespace"] = namespace
    access = api.request(
        "POST",
        SELF_SUBJECT_ACCESS_REVIEW,
        {
            "apiVersion": "authorization.k8s.io/v1",
            "kind": "SelfSubjectAccessReview",
            "spec": {"resourceAttributes": attributes},
        },
    )
    returned_attributes = (
        access.get("spec", {}).get("resourceAttributes") if type(access) is dict else None
    )
    if type(returned_attributes) is dict:
        returned_attributes = dict(returned_attributes)
        # The Kubernetes API uses `omitempty` for the core API group and may
        # therefore omit the empty group that was explicit in our request.
        returned_attributes.setdefault("group", "")
    check(
        type(access) is dict
        and access.get("apiVersion") == "authorization.k8s.io/v1"
        and access.get("kind") == "SelfSubjectAccessReview"
        and type(access.get("spec")) is dict
        and returned_attributes == attributes
        and type(access.get("status")) is dict
        and access["status"].get("allowed") is True
        and access["status"].get("denied") is not True
        and not access["status"].get("evaluationError"),
        "S1PilotCreateAccessDenied",
    )


def _create_next_pilot_object(api, journal, row, *, expected_subject):
    """POST one validated candidate only after durable intent and current checks.

    `api.scope_verified` and `api.scope` are a transport port's claims, not
    proof of approval. There is deliberately no live transport/approval wiring.
    """
    target = journal.pilot_target
    check(type(target) is dict, "S1PilotCreateTargetRequired")
    check(getattr(api, "scope_verified", False) is True, "S1PilotCreateTransportUnverified")
    check(
        getattr(api, "scope", None)
        == {key: target[key] for key in ("context", "server", "ca_sha256")},
        "S1PilotCreateTransportScopeMismatch",
    )
    check(journal.header["pilot_target_digest"] == digest(target), "S1PilotCreateTargetChanged")
    check(
        _identity(row) in journal.rows and journal.rows[_identity(row)] == row,
        "S1PilotCreateObjectMismatch",
    )
    progress = journal.create_progress()
    check(not progress["unknown_request_outcome"], "S1PilotCreateUnknownOutcome")
    created = progress["created"]
    check(len(created) < len(journal.items), "S1PilotCreateAlreadyComplete")
    check(row == journal.items[len(created)], "S1PilotCreateOrder")
    snapshot = inspect_pilot_cluster(api, journal.registered, journal.candidate_items, target)
    expected = {(item["kind"], item["namespace"], item["name"]): item["uid"] for item in created}
    actual = {
        (item["kind"], item["namespace"], item["name"]): item["uid"]
        for item in snapshot["name_conflicts"]
    }
    check(actual == expected, "S1PilotCreateNameOrUIDChanged")
    for prior in journal.items[: len(created)]:
        response = api.request("GET", _object_path(prior))
        metadata = response.get("metadata") if type(response) is dict else None
        check(
            type(response) is dict
            and response.get("apiVersion") == prior["apiVersion"]
            and response.get("kind") == prior["kind"]
            and type(metadata) is dict
            and metadata.get("name") == prior["metadata"]["name"]
            and metadata.get("namespace") == prior["metadata"].get("namespace")
            and metadata.get("uid") == expected[_identity(prior)]
            and metadata.get("deletionTimestamp") is None,
            "S1PilotCreatePriorObjectChanged",
        )
    _current_authority(api, row, expected_subject)
    check(journal.begin_create(row) == "IntentDurable", "S1PilotCreateIntentNotNew")
    path = _object_path(row)
    answer = api.request("POST", path.rsplit("/", 1)[0], row)
    check(journal.record_response(row, answer) == "ResponseDurable", "S1PilotCreateResponseNotNew")
    current = api.request("GET", path)
    metadata = current.get("metadata") if type(current) is dict else None
    check(
        type(current) is dict
        and current.get("apiVersion") == row["apiVersion"]
        and current.get("kind") == row["kind"]
        and type(metadata) is dict
        and metadata.get("uid") == answer["metadata"]["uid"]
        and metadata.get("name") == row["metadata"]["name"]
        and metadata.get("namespace") == row["metadata"].get("namespace")
        and metadata.get("deletionTimestamp") is None,
        "S1PilotCreateResultNotCurrent",
    )
    after = inspect_pilot_cluster(api, journal.registered, journal.candidate_items, target)
    after_objects = {
        (item["kind"], item["namespace"], item["name"]): item["uid"]
        for item in after["name_conflicts"]
    }
    check(
        after_objects == {**expected, _identity(row): answer["metadata"]["uid"]}
        and all(
            snapshot[key] == after[key]
            for key in (
                "manifest_digest",
                "cluster_uid",
                "node_uid",
                "boot_id",
                "runtime_version",
                "preexisting_namespace_uids",
            )
        ),
        "S1PilotCreatePostSnapshotChanged",
    )
    return {
        "kind": row["kind"],
        "namespace": row["metadata"].get("namespace"),
        "name": row["metadata"]["name"],
        "uid": answer["metadata"]["uid"],
        "journal_event_head": journal.snapshot()["event_head"],
        "current_get_matched": True,
        "identity_postchecked": True,
        "pilot_install_complete": False,
        "host_or_gpu_state_verified": False,
    }


def create_next_pilot_object(api, journal, row, *, expected_subject):
    """Require the durable admission handoff before using the raw CREATE port."""
    receipt_sha256 = journal.header.get("admission_receipt_sha256")
    check(
        getattr(journal, "admission_receipt_verified", False) is True
        and type(receipt_sha256) is str
        and len(receipt_sha256) == 64,
        "S1PilotAdmissionReceiptRequired",
    )
    check(
        journal.header.get("admission_expected_subject") == expected_subject,
        "S1PilotAdmissionReceiptRequired",
    )
    return _create_next_pilot_object(api, journal, row, expected_subject=expected_subject)
