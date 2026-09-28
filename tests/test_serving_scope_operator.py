"""Exact-command owner operator over the existing durable scope lifecycle."""

from uuid import UUID, uuid4

import pytest
from gpu_platform.adapters.postgres.bootstrap import PROJECT
from gpu_platform.application.serving_scope_operator import ServingScopeOneShotOperator
from gpu_platform.application.serving_scopes import ServingScopeService, ServingScopeWorker
from gpu_platform.domain.models import Problem
from test_quota_accounting import query
from test_serving_scope_provisioning import FakeKubernetes, apply, change, plan, request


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
