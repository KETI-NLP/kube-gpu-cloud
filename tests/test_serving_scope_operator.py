"""Exact-command owner operator over the existing durable scope lifecycle."""

from uuid import UUID, uuid4

import pytest
from gpu_platform.adapters.postgres.bootstrap import PROJECT
from gpu_platform.application.serving_scope_operator import ServingScopeOneShotOperator
from gpu_platform.application.serving_scopes import ServingScopeService, ServingScopeWorker
from gpu_platform.domain.models import Problem
from test_quota_accounting import query
from test_serving_scope_provisioning import (
    FakeKubernetes,
    apply,
    change,
    drain,
    expired_scope,
    plan,
    request,
)


def operator(h, runtime):
    return ServingScopeOneShotOperator(h.db.uow, runtime)


def prepare(h, runtime, scope_id, value):
    return operator(h, runtime).prepare(scope_id, value["cluster_uid"], value["plan_sha256"])


def insert_extra_object(h, scope_id):
    query(
        h,
        """INSERT INTO control.user_serving_scope_objects
        (scope_id,logical_key,ordinal,api_version,kind,name,collection_path,object_path,
         desired_body,desired_sha256,state)
        SELECT scope_id,'tampered-extra',63,api_version,kind,'tampered-extra',collection_path,
               object_path||'-tampered',desired_body,desired_sha256,'Planned'
        FROM control.user_serving_scope_objects
        WHERE scope_id=%s AND logical_key='namespace'""",
        (scope_id,),
    )


def test_exact_operator_drives_only_reviewed_scope_and_preserves_accounting(h):
    cluster = uuid4()
    scope_id, value = plan(h, values=request(cluster_uid=str(cluster)))
    other_id, other = plan(h, values=request(cluster_uid=str(cluster)), key="other-plan")
    runtime = FakeKubernetes(cluster)
    apply(h, scope_id, value["revision"])
    apply(h, other_id, other["revision"], key="other-apply")

    descriptor = prepare(h, runtime, scope_id, value)
    result = operator(h, runtime).execute(descriptor)

    assert result["accepted"] is True
    assert result["command_goal"] == "Apply"
    assert result["command_state"] == "Done"
    assert result["scope_state"] == "Ready"
    assert len(descriptor["objects"]) == 11
    owned = [
        body
        for body in runtime.objects.values()
        if body.get("metadata", {}).get("annotations", {}).get("gpu-platform.dev/serving-scope")
    ]
    assert len(owned) == 11
    assert {
        body["metadata"]["annotations"]["gpu-platform.dev/serving-scope"] for body in owned
    } == {str(scope_id)}
    untouched = ServingScopeService(h.db.uow).get(h.operator, PROJECT, other_id)
    assert untouched["state"] == "Applying"
    assert all(item["state"] == "Planned" for item in untouched["objects"])
    assert not query(h, "SELECT * FROM control.ledger")


def test_response_loss_restarts_same_descriptor_without_duplicate_post(h):
    scope_id, value = plan(h)
    runtime = FakeKubernetes(value["cluster_uid"])
    runtime.lose_create = {1}
    apply(h, scope_id, value["revision"])
    descriptor = prepare(h, runtime, scope_id, value)

    with pytest.raises(Problem, match="ServingScopeOperatorTurnLimit"):
        operator(h, runtime).execute(descriptor, max_turns=1)
    interim = ServingScopeService(h.db.uow).get(h.operator, PROJECT, scope_id)
    assert interim["state"] == "Unknown"

    result = operator(h, runtime).execute(descriptor)
    assert result["accepted"] is True
    assert len([call for call in runtime.calls if call[0] == "POST"]) == 11
    assert runtime.calls[1][0] == "GET"


def test_live_competing_lease_is_busy_then_expired_lease_reconciles(h):
    scope_id, value = plan(h)
    runtime = FakeKubernetes(value["cluster_uid"])
    apply(h, scope_id, value["revision"])
    descriptor = prepare(h, runtime, scope_id, value)
    with h.db.uow() as u:
        command = u.serving_scopes.claim(scope_id, UUID(descriptor["command_id"]))
        u.commit()

    with pytest.raises(Problem, match="ServingScopeOperatorBusy"):
        operator(h, runtime).execute(descriptor)
    assert runtime.calls == []

    query(
        h,
        "UPDATE control.user_serving_scope_commands SET lease_until=clock_timestamp()-interval '1 second' WHERE id=%s",
        (command["id"],),
    )
    result = operator(h, runtime).execute(descriptor)
    assert result["accepted"] is True
    assert runtime.calls[0][0] == "GET"
    assert len([call for call in runtime.calls if call[0] == "POST"]) == 11


@pytest.mark.parametrize("lose_create_response", [False, True])
def test_exhausted_precreate_command_recovers_same_scope_by_explicit_reconcile(
    h, lose_create_response
):
    """Fresh PG and TEST Kubernetes; not GPU/physical-return authority."""
    scope_id, values = plan(h)

    class UnavailableIdentity(FakeKubernetes):
        def assert_cluster(self, scope):
            raise Problem("ClusterIdentityUnavailable", 503, "TEST identity unavailable")

    unavailable = UnavailableIdentity(values["cluster_uid"])
    apply(h, scope_id, values["revision"])
    assert drain(ServingScopeWorker(h.db.uow, unavailable)) == 9
    service = ServingScopeService(h.db.uow)
    unknown = service.get(h.operator, PROJECT, scope_id)
    assert unknown["state"] == "Unknown"
    assert all(obj["create_attempts"] == 0 for obj in unknown["objects"])
    assert not unavailable.calls
    history = query(
        h,
        "SELECT position,kind,body FROM control.user_serving_scope_events "
        "WHERE scope_id=%s ORDER BY position",
        (scope_id,),
    )
    assert history[-1]["kind"] == "ReconcileExhausted"
    runtime = FakeKubernetes(values["cluster_uid"])
    with pytest.raises(Problem, match="ServingScopeCommandAmbiguous"):
        prepare(h, runtime, scope_id, unknown)
    with pytest.raises(Problem, match="ServingScopeStateInvalid"):
        apply(h, scope_id, unknown["revision"], key="no-create-replay")
    with pytest.raises(Problem, match="RevisionMismatch"):
        change(h, scope_id, unknown["revision"] - 1, "Reconcile", key="stale-recovery")
    with pytest.raises(Problem, match="Forbidden"):
        service.action(h.bob, PROJECT, scope_id, unknown["revision"], "denied", "Reconcile", "TEST")
    assert service.get(h.operator, PROJECT, scope_id) == unknown
    recovering = change(h, scope_id, unknown["revision"], "Reconcile", key="recover-same")
    assert change(h, scope_id, unknown["revision"], "Reconcile", key="recover-same") == recovering
    descriptor = prepare(h, runtime, scope_id, recovering)
    if lose_create_response:
        runtime.lose_create = {1}
    # The successor must first read; restart the same descriptor after that turn.
    with pytest.raises(Problem, match="ServingScopeOperatorTurnLimit"):
        operator(h, runtime).execute(descriptor, max_turns=1)
    assert runtime.calls == [("GET", unknown["objects"][0]["object_path"])]
    result = operator(h, runtime).execute(descriptor)
    assert result["accepted"] and result["scope_state"] == "Ready"
    ready = service.get(h.operator, PROJECT, scope_id)
    assert ready["scope_id"] == str(scope_id) and ready["plan_sha256"] == values["plan_sha256"]
    assert all(obj["create_attempts"] == 1 and obj["observed_uid"] for obj in ready["objects"])
    assert len([call for call in runtime.calls if call[0] == "POST"]) == 11
    assert not [call for call in runtime.calls if call[0] == "DELETE"]
    after = query(
        h,
        "SELECT position,kind,body FROM control.user_serving_scope_events "
        "WHERE scope_id=%s ORDER BY position",
        (scope_id,),
    )
    assert after[: len(history)] == history
    assert query(
        h,
        "SELECT state,uncertain_attempts FROM control.user_serving_scope_commands "
        "WHERE scope_id=%s ORDER BY created_at,id",
        (scope_id,),
    ) == [{"state": "Failed", "uncertain_attempts": 9}, {"state": "Done", "uncertain_attempts": 0}]
    assert not query(h, "SELECT * FROM control.ledger")
    assert not query(h, "SELECT * FROM control.reservations")


def test_plan_row_injection_is_rejected_before_external_or_worker_effect(h):
    scope_id, value = plan(h)
    runtime = FakeKubernetes(value["cluster_uid"])
    apply(h, scope_id, value["revision"])
    descriptor = prepare(h, runtime, scope_id, value)
    insert_extra_object(h, scope_id)

    with pytest.raises(Problem, match="ServingScopeOperatorPlanChanged"):
        operator(h, runtime).execute(descriptor)
    assert runtime.calls == []

    assert ServingScopeWorker(h.db.uow, runtime).once(scope_id=scope_id)
    failed = ServingScopeService(h.db.uow).get(h.operator, PROJECT, scope_id)
    assert failed["state"] == "Failed"
    assert not runtime.calls
    assert (
        query(
            h,
            "SELECT count(*) AS n FROM control.user_serving_scope_events WHERE scope_id=%s AND kind='PlanIntegrityFailed'",
            (scope_id,),
        )[0]["n"]
        == 1
    )


def test_worker_prepared_plan_pin_rejects_same_command_before_external_effect(h):
    scope_id, value = plan(h)
    runtime = FakeKubernetes(value["cluster_uid"])
    apply(h, scope_id, value["revision"])
    descriptor = prepare(h, runtime, scope_id, value)

    assert ServingScopeWorker(h.db.uow, runtime).once(
        scope_id=scope_id,
        command_id=UUID(descriptor["command_id"]),
        expected_plan_sha256="0" * 64,
        expected_objects=descriptor["objects"],
    )
    failed = ServingScopeService(h.db.uow).get(h.operator, PROJECT, scope_id)
    assert failed["state"] == "Failed"
    assert runtime.calls == []
    event = query(
        h,
        """SELECT body FROM control.user_serving_scope_events
        WHERE scope_id=%s AND kind='PlanIntegrityFailed' ORDER BY position DESC LIMIT 1""",
        (scope_id,),
    )[0]
    assert event["body"]["error_code"] == "PreparedPlanChanged"


def test_old_descriptor_cannot_cross_new_command_and_delete_uid_drift_is_retained(h):
    scope_id, value = plan(h)
    runtime = FakeKubernetes(value["cluster_uid"])
    apply(h, scope_id, value["revision"])
    apply_descriptor = prepare(h, runtime, scope_id, value)
    assert operator(h, runtime).execute(apply_descriptor)["accepted"]
    ready = ServingScopeService(h.db.uow).get(h.operator, PROJECT, scope_id)

    deleting = change(h, scope_id, ready["revision"], "Delete")
    delete_descriptor = prepare(h, runtime, scope_id, deleting)
    with pytest.raises(Problem, match="ServingScopeOperatorSuperseded"):
        operator(h, runtime).execute(apply_descriptor)

    last = max(deleting["objects"], key=lambda item: item["ordinal"])
    replacement = runtime.objects[last["object_path"]]
    replacement["metadata"]["uid"] = str(uuid4())
    result = operator(h, runtime).execute(delete_descriptor)
    assert result["accepted"] is False
    assert result["command_state"] == "Failed"
    assert last["object_path"] in runtime.objects


@pytest.mark.parametrize("lose_delete_response", [False, True])
def test_expired_unknown_recovers_by_current_delete_and_same_owner_descriptor(
    h, lose_delete_response
):
    """Synthetic objects/authority, fresh PG; never evidence of physical return."""
    from copy import deepcopy

    scope_id, values = expired_scope(h)

    class Denied(FakeKubernetes):
        def assert_cluster(self, scope):
            raise PermissionError("TEST cluster identity denied; no external request")

    denied = Denied(values["cluster_uid"])
    assert drain(ServingScopeWorker(h.db.uow, denied)) == 9
    service = ServingScopeService(h.db.uow)
    unknown = service.get(h.operator, PROJECT, scope_id)
    assert unknown["state"] == "Unknown"
    history = query(
        h,
        "SELECT position,kind,body FROM control.user_serving_scope_events "
        "WHERE scope_id=%s ORDER BY position",
        (scope_id,),
    )
    assert history[-1]["kind"] == "ReconcileExhausted"
    assert not ServingScopeWorker(h.db.uow, denied).once(scope_id=scope_id)
    with pytest.raises(Problem, match="Forbidden"):
        service.action(h.bob, PROJECT, scope_id, unknown["revision"], "deny", "Delete", "TEST")
    with pytest.raises(Problem, match="RevisionMismatch"):
        change(h, scope_id, unknown["revision"] - 1, "Delete", key="stale-delete")
    assert service.get(h.operator, PROJECT, scope_id) == unknown

    # Explicit TEST pre-existing Kubernetes objects. Normal GET establishes
    # exact ownership/UID before DELETE; no automatic retry of failed TTL work.
    runtime = FakeKubernetes(values["cluster_uid"])
    with h.db.uow() as u:
        test_objects = u.serving_scopes.objects(scope_id)
    for item in test_objects:
        body = deepcopy(item["desired_body"])
        body["metadata"]["uid"] = str(uuid4())
        runtime.objects[item["object_path"]] = body
    if lose_delete_response:
        runtime.lose_delete = {item["object_path"] for item in unknown["objects"][::3]}
    deleting = change(h, scope_id, unknown["revision"], "Delete", key="recover-delete")
    replay = change(h, scope_id, unknown["revision"], "Delete", key="recover-delete")
    assert replay == deleting
    descriptor = prepare(h, runtime, scope_id, deleting)
    with pytest.raises(Problem, match="ServingScopeOperatorTurnLimit"):
        operator(h, runtime).execute(descriptor, max_turns=1)
    result = operator(h, runtime).execute(descriptor)
    assert result["accepted"] and result["scope_state"] == "Absent"
    assert not [call for call in runtime.calls if call[0] == "POST"]
    deletes = [call for call in runtime.calls if call[0] == "DELETE"]
    assert len(deletes) == len({call[1] for call in deletes}) == 11
    assert all(len(call[2]) == 36 for call in deletes)
    after_history = query(
        h,
        "SELECT position,kind,body FROM control.user_serving_scope_events "
        "WHERE scope_id=%s ORDER BY position",
        (scope_id,),
    )
    assert after_history[: len(history)] == history
    assert query(
        h,
        "SELECT state,uncertain_attempts FROM control.user_serving_scope_commands "
        "WHERE scope_id=%s AND automatic",
        (scope_id,),
    ) == [{"state": "Failed", "uncertain_attempts": 9}]
    assert not query(h, "SELECT * FROM control.ledger")
    assert not query(h, "SELECT * FROM control.reservations")
