"""Offline S1 rollback claims never become deletion or release authority."""

import copy
from uuid import uuid4

import pytest
from gpu_platform_agent.nri_s1_review import review_candidate
from gpu_platform_agent.nri_s1_rollback import classify_delete_response, review_rollback
from gpu_platform_evidence import digest
from test_nri_s1_preflight import pilot_fixture
from test_nri_s1_review import candidate
from test_observation_ingest import registration


def fixture():
    _, registered = registration()
    items = candidate(registered)
    scope = registered["registration"]["scope"]
    claim = {
        "attempt_id": str(uuid4()),
        "manifest_digest": review_candidate(items, registered, node_name="workstation1")[
            "manifest_digest"
        ],
        "cluster_uid": scope["cluster_uid"],
        "node_uid": scope["node_uid"],
        "boot_id": scope["boot_id"],
        "create_responses": [
            {
                "kind": row["kind"],
                "namespace": row["metadata"].get("namespace"),
                "name": row["metadata"]["name"],
                "uid": str(uuid4()),
                "request_digest": digest(row),
            }
            for row in items
        ],
    }
    return registered, items, claim


def test_complete_claim_yields_reverse_uid_guarded_shapes_but_no_authority():
    registered, items, claim = fixture()
    original = copy.deepcopy(claim)
    report = review_rollback(items, registered, claim)
    assert claim == original
    assert report == review_rollback(items, registered, claim)  # replay/restart stable
    assert report["missing_create_responses"] == []
    assert report["claim_is_durable_install_proof"] is False
    assert report["current_uid_and_child_state_verified"] is False
    assert report["delete_authorized"] is False
    assert report["cleanup_complete"] is False
    proposed = report["proposed_uid_precondition_deletes"]
    assert len(proposed) == 10
    assert [row["kind"] for row in proposed[-2:]] == ["Namespace", "Namespace"]
    assert proposed[0]["requires_previous_absence_verification"] is False
    assert all(row["requires_previous_absence_verification"] for row in proposed[1:])
    assert [row["requires_child_inventory_before_namespace_cleanup"] for row in proposed] == [
        False
    ] * 8 + [True, True]
    responses = {
        (row["kind"], row["namespace"], row["name"]): row for row in claim["create_responses"]
    }
    for operation in proposed:
        response = responses[(operation["kind"], operation["namespace"], operation["name"])]
        assert operation["method"] == "DELETE"
        assert operation["body"] == {
            "apiVersion": "v1",
            "kind": "DeleteOptions",
            "propagationPolicy": "Foreground",
            "preconditions": {"uid": response["uid"]},
        }


def test_shuffled_manifest_cannot_put_namespace_cleanup_first():
    registered, items, claim = fixture()
    items.reverse()
    claim["manifest_digest"] = review_candidate(items, registered, node_name="workstation1")[
        "manifest_digest"
    ]
    report = review_rollback(items, registered, claim)
    kinds = [row["kind"] for row in report["proposed_uid_precondition_deletes"]]
    assert kinds[0] == "Job"
    assert kinds[-2:] == ["Namespace", "Namespace"]


def test_lost_create_response_blocks_all_deletes_after_replay():
    registered, items, claim = fixture()
    lost = claim["create_responses"].pop(4)
    report = review_rollback(items, registered, claim)
    assert report["proposed_uid_precondition_deletes"] == []
    assert report["missing_create_responses"] == [
        {key: lost[key] for key in ("kind", "namespace", "name")}
    ]
    assert report == review_rollback(items, registered, copy.deepcopy(claim))


@pytest.mark.parametrize(
    "change, reason",
    [
        ("manifest", "S1RollbackScopeChanged"),
        ("cluster", "S1RollbackScopeChanged"),
        ("node", "S1RollbackScopeChanged"),
        ("boot", "S1RollbackScopeChanged"),
        ("item", "S1RollbackObjectMismatch"),
        ("request", "S1RollbackResponseMismatch"),
        ("uid", "S1RollbackUIDRequired"),
        ("duplicate", "S1RollbackObjectMismatch"),
        ("reused_uid", "S1RollbackResponseMismatch"),
    ],
)
def test_scope_and_response_tamper_fail_closed(change, reason):
    registered, items, claim = fixture()
    if change == "manifest":
        claim["manifest_digest"] = "0" * 64
    elif change == "cluster":
        claim["cluster_uid"] = str(uuid4())
    elif change == "node":
        claim["node_uid"] = str(uuid4())
    elif change == "boot":
        claim["boot_id"] = str(uuid4())
    elif change == "item":
        claim["create_responses"][0]["name"] = "different"
    elif change == "request":
        claim["create_responses"][0]["request_digest"] = "0" * 64
    elif change == "uid":
        claim["create_responses"][0]["uid"] = "not-a-uid"
    elif change == "duplicate":
        claim["create_responses"][1] = copy.deepcopy(claim["create_responses"][0])
    else:
        claim["create_responses"][1]["uid"] = claim["create_responses"][0]["uid"]
    with pytest.raises(ValueError, match=reason):
        review_rollback(items, registered, claim)


@pytest.mark.parametrize(
    "status, state",
    [
        (200, "DeletionPendingIndependentVerification"),
        (202, "DeletionPendingIndependentVerification"),
        (204, "DeletionPendingIndependentVerification"),
        (404, "MissingOrUnobserved"),
        (409, "PreconditionConflict"),
    ],
)
def test_delete_reply_never_proves_cleanup_or_gpu_release(status, state):
    report = classify_delete_response(status)
    assert report == {"state": state, "cleanup_complete": False, "gpu_released": False}


def test_replacement_uid_is_protected_even_after_success_reply():
    expected, replacement = str(uuid4()), str(uuid4())
    for status in (200, 202, 204, 404, 409):
        assert (
            classify_delete_response(status, current_uid=replacement, expected_uid=expected)[
                "state"
            ]
            == "ReplacementProtected"
        )


def test_matching_uid_still_present_overrides_404_reply():
    uid = str(uuid4())
    assert classify_delete_response(404, current_uid=uid, expected_uid=uid) == {
        "state": "StillPresent",
        "cleanup_complete": False,
        "gpu_released": False,
    }


def test_non_delete_status_is_not_silently_accepted():
    with pytest.raises(ValueError, match="S1RollbackStatus"):
        classify_delete_response(500)
    with pytest.raises(ValueError, match="S1RollbackUIDPair"):
        classify_delete_response(404, current_uid=str(uuid4()))


def test_pilot_rollback_review_is_eight_owned_objects_only():
    registered, target, items = pilot_fixture()
    scope = registered["registration"]["scope"]
    claim = {
        "attempt_id": str(uuid4()),
        "manifest_digest": review_candidate(
            items, registered, node_name=target["node"], pilot_target=target
        )["manifest_digest"],
        "cluster_uid": scope["cluster_uid"],
        "node_uid": scope["node_uid"],
        "boot_id": scope["boot_id"],
        "pilot_target_digest": digest(target),
        "preexisting_namespace_uids": {
            target["system_namespace"]: target["system_namespace_uid"],
            target["trial_namespace"]: target["trial_namespace_uid"],
        },
        "create_responses": [
            {
                "kind": row["kind"],
                "namespace": row["metadata"].get("namespace"),
                "name": row["metadata"]["name"],
                "uid": str(uuid4()),
                "request_digest": digest(row),
            }
            for row in items
        ],
    }
    report = review_rollback(items, registered, claim, pilot_target=target)
    assert len(report["proposed_uid_precondition_deletes"]) == 8
    assert [row["kind"] for row in report["proposed_uid_precondition_deletes"]] == [
        "Job",
        "DaemonSet",
        "ClusterRoleBinding",
        "RoleBinding",
        "ClusterRole",
        "Role",
        "ConfigMap",
        "ServiceAccount",
    ]
    assert all(row["kind"] != "Namespace" for row in report["proposed_uid_precondition_deletes"])
    assert report["delete_authorized"] is False
    assert report["claim_is_durable_install_proof"] is False
    claim["pilot_target_digest"] = "0" * 64
    with pytest.raises(ValueError, match="S1RollbackScopeChanged"):
        review_rollback(items, registered, claim, pilot_target=target)
