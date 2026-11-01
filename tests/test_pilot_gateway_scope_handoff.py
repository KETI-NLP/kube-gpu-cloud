"""Declared scope handoff and TEST CREATE/CAS graph, never live/GPU authority."""

import base64
import copy
from datetime import UTC, datetime, timedelta
from types import SimpleNamespace
from uuid import uuid4

import pytest
from gpu_platform.domain.serving_scopes import plan_digest, render, verify_stored_plan
from test_pilot_gateway_bundle import install_fixture
from test_pilot_gateway_bundle import prepared as prepared
from test_pilot_gateway_bundle import value as parent_value
from test_pilot_gateway_recovery import API
from test_serving_scope_provisioning import request

from scripts import pilot_gateway_recovery as recovery
from scripts import pilot_gateway_scope_handoff as handoff
from scripts import release_pilot_serving_gateway as gateway
from scripts.install_release_pilot_bundle import Installer


def scope(project, tenant, values, state):
    sid, owner = str(uuid4()), str(uuid4())
    plan, objects = render(sid, project, owner, values)
    row = dict(
        id=sid,
        project_id=project,
        ownership_token=owner,
        cluster_uid=plan["cluster_uid"],
        namespace=plan["namespace"],
        queue=plan["queue"],
        plan=plan,
        plan_sha256=plan_digest(plan, objects),
    )
    integrity = verify_stored_plan(row, objects)
    approver = "11111111-1111-4111-8111-111111111111"
    core = dict(
        contract="gpu-platform-serving-scope-owner-plan/v1",
        scope_id=sid,
        tenant_id=tenant,
        project_id=project,
        plan_sha256=integrity["plan_sha256"],
        objects_sha256=integrity["objects_sha256"],
        objects=integrity["objects"],
        cluster_uid=plan["cluster_uid"],
        namespace=plan["namespace"],
        queue=plan["queue"],
        ownership_token=owner,
        approved_by=approver,
        approver_revision=1,
        expires_at=values["expires_at"],
        prepared_revision=15,
        prepared_state="Ready",
        prepared_event_head=50,
        command_id=str(uuid4()),
        command_goal="Apply",
        command_requested_by=approver,
        command_automatic=False,
        command_reason_sha256="a" * 64,
        command_created_at=datetime.now(UTC).isoformat(),
    )
    view = dict(
        plan,
        tenant_id=tenant,
        revision=16 if state == "Absent" else 15,
        state=state,
        plan_sha256=integrity["plan_sha256"],
        approved_by=approver,
        approver_revision=1,
        expires_at=values["expires_at"],
        objects=[
            {
                k: o[k]
                for k in ("logical_key", "ordinal", "api_version", "kind", "name", "desired_sha256")
            }
            | dict(
                state=state,
                observed_uid=str(uuid4()),
                create_attempts=1,
                uncertain_reason=None,
                error_code=None,
            )
            for o in objects
        ],
    )
    pins = [
        dict(path=o["object_path"], uid=v["observed_uid"], body=o["desired_body"])
        for o, v in zip(objects, view["objects"], strict=True)
    ]
    return view, core, pins


@pytest.fixture
def case(prepared):
    project, tenant = str(uuid4()), str(uuid4())
    at = datetime.now(UTC)
    values = request(
        cluster_uid=prepared.plan["cluster_uid"],
        gateway_namespace=prepared.plan["namespace"],
        node_names=[prepared.plan["node"]["name"], "second-worker"],
        expires_at=(at - timedelta(minutes=1)).isoformat(),
    )
    old, old_core, _ = scope(project, tenant, values, "Absent")
    values["expires_at"] = (at + timedelta(hours=2)).isoformat()
    new, new_core, pins = scope(project, tenant, values, "Ready")
    old_namespace = next(o for o in old["objects"] if o["logical_key"] == "namespace")[
        "observed_uid"
    ]
    prepared.plan["execution_namespace"] = dict(name=old["namespace"], uid=old_namespace)
    prepared.objects = gateway.initial(
        prepared.plan, prepared.inputs, prepared.api_tls, prepared.engine_tls, prepared.source
    )
    original, graph = install_fixture(prepared)
    try:
        parent = parent_value(prepared)
        parent.update(
            api_tls={k: base64.b64encode(v).decode() for k, v in prepared.api_tls.items()},
            engine_tls={k: base64.b64encode(v).decode() for k, v in prepared.engine_tls.items()},
            startup_source=prepared.source,
        )
        value = handoff.build(parent, old_core, old, new, [new_core, pins], at.isoformat())
        yield SimpleNamespace(
            parent=parent,
            old=old,
            new=new,
            core=old_core,
            next_owner=[new_core, pins],
            value=value,
            graph=graph,
            prepared=prepared,
        )
    finally:
        original.close()


def test_only_three_canonical_destinations_move_without_changing_parent_or_secrets(case):
    before = copy.deepcopy(case.parent)
    objects = handoff.initial_objects(case.parent, case.value)
    changes = [(a, b) for a, b in zip(case.parent["initial"], objects, strict=True) if a != b]
    assert len(changes) == 3 and {b["kind"] for _, b in changes} == {
        "Secret",
        "Role",
        "RoleBinding",
    }
    for old, new in changes:
        normalized = copy.deepcopy(new)
        assert new["metadata"]["namespace"] == case.new["namespace"]
        normalized["metadata"]["namespace"] = case.old["namespace"]
        assert normalized == old
    assert case.parent == before and not case.value["allocation_fence_or_accounting_authority"]


@pytest.mark.parametrize(
    "fault",
    [
        "old-active",
        "old-object",
        "old-uid",
        "old-hash",
        "old-owner",
        "new-unknown",
        "new-object",
        "new-uid",
        "new-owner-body",
        "new-owner-count",
        "new-owner-revision",
        "new-approval",
        "expired",
        "overlong",
        "project",
        "tenant",
        "cluster",
        "resources",
        "network",
        "node",
        "secret",
        "namespace",
    ],
)
def test_saved_views_cannot_expand_policy_skip_closed_state_or_forge_owner_graph(case, fault):
    old, new, core, owner = copy.deepcopy((case.old, case.new, case.core, case.next_owner))
    if fault == "old-active":
        old["state"] = "Unknown"
    elif fault == "old-object":
        old["objects"][0]["state"] = "Deleting"
    elif fault == "old-uid":
        old["objects"][0]["observed_uid"] = str(uuid4())
    elif fault == "old-hash":
        old["plan_sha256"] = "b" * 64
    elif fault == "old-owner":
        core["objects_sha256"] = "b" * 64
    elif fault == "new-unknown":
        new["state"] = "Unknown"
    elif fault == "new-object":
        new["objects"][0]["state"] = "Applying"
    elif fault == "new-uid":
        new["objects"][0]["observed_uid"] = str(uuid4())
    elif fault == "new-owner-body":
        owner[1][0]["body"]["metadata"]["annotations"]["test"] = "drift"
    elif fault == "new-owner-count":
        owner[1].pop()
    elif fault == "new-owner-revision":
        owner[0]["prepared_revision"] -= 1
    elif fault == "new-approval":
        new["approver_revision"] += 1
    elif fault == "expired":
        new["expires_at"] = (datetime.now(UTC) - timedelta(seconds=1)).isoformat()
    elif fault == "overlong":
        new["expires_at"] = (datetime.now(UTC) + timedelta(days=2)).isoformat()
    elif fault in {"project", "tenant", "cluster"}:
        new[fault + "_id" if fault != "cluster" else "cluster_uid"] = str(uuid4())
    elif fault == "resources":
        new["resources"]["gpu"] += 1
    elif fault == "network":
        new["network"]["gateway_namespace"] = "other-gateway"
    elif fault == "node":
        new["nodes"][0] = "other-worker"
    elif fault == "secret":
        new["secret_references"].append("other-secret")
    elif fault == "namespace":
        new["namespace"] = "other-namespace"
    with pytest.raises((ValueError, KeyError)):
        handoff.build(case.parent, core, old, new, owner, case.value["captured_at"])


def test_rehashed_plan_tampering_is_still_reconstructed_not_trusted(case):
    from gpu_platform_evidence import digest

    changed = copy.deepcopy(case.value)
    changed["execution_namespace"]["uid"] = str(uuid4())
    changed["sha256"] = digest({k: v for k, v in changed.items() if k != "sha256"})
    with pytest.raises(ValueError, match="PlanChanged"):
        handoff.validate(case.parent, changed)


@pytest.mark.parametrize("fault", [None, "busy", "handoff-revoked", "before", "after"])
def test_TEST_create_only_destinations_then_existing_five_CAS_and_new_UID_activation(case, fault):
    graph = case.graph
    desired = handoff.initial_objects(case.parent, case.value)
    old_namespace = case.old["namespace"]
    old_keys = [k for k in graph.objects if k[1] == old_namespace]
    assert len(old_keys) == 3
    old_secret_uid = next(
        o["metadata"]["uid"]
        for k, o in graph.objects.items()
        if k[0] == "Secret" and k[1] == old_namespace
    )
    for key in old_keys:
        del graph.objects[key]  # TEST normal scope cleanup, not physical release
    history = case.prepared.tmp / "new-scope-create"
    history.mkdir(mode=0o700)
    creator = Installer(history, dict(contract="TEST-handoff-create", sha256=case.value["sha256"]))
    try:
        creates = [o for o in desired if o["metadata"].get("namespace") == case.new["namespace"]]
        for obj in creates:
            creator.create(obj, graph)
        before = graph.posts
        for obj in creates:
            creator.create(obj, graph)
        assert before == graph.posts
        plan = copy.deepcopy(case.parent["plan"])
        plan["execution_namespace"] = case.value["execution_namespace"]
        plan["node"]["boot_id"] = str(uuid4())
        value = recovery.build(
            case.parent,
            plan,
            list(graph.objects.values()),
            [p["metadata"]["uid"] for p in graph.pods],
            str(uuid4()),
            scope_handoff=case.value,
        )
        assert recovery.validate(value) == value
        api = API(graph.objects)
        directory = case.prepared.tmp / "cas-handoff"
        directory.mkdir(mode=0o700)
        with pytest.raises(AttributeError):
            recovery.cas_step(api, directory, value, "pause-api")
        assert api.posts == 0
        checks = []
        api.guard_scope_handoff = lambda v: checks.append(v["scope_handoff"]["sha256"])
        if fault == "handoff-revoked":

            def revoked(value):
                raise ValueError("TEST handoff current approval revoked")

            api.guard_scope_handoff = revoked
            with pytest.raises(ValueError, match="approval revoked"):
                recovery.cas_step(api, directory, value, "pause-api")
            assert api.posts == 0 and not (directory / "intent-pause-api.json").exists()
            return
        if fault in {"before", "after"}:
            api.failure = fault
            with pytest.raises(TimeoutError):
                recovery.cas_step(api, directory, value, "pause-api")
            assert api.posts == 1
            api.failure = None
            if fault == "after":
                assert recovery.cas_step(api, directory, value, "pause-api")["CAS"] == 0
            else:
                with pytest.raises(ValueError, match="OutcomeUnknownNoResend"):
                    recovery.cas_step(api, directory, value, "pause-api")
            assert api.posts == 1 and checks
            return
        if fault == "busy":
            for step in recovery.ORDER[:2]:
                recovery.cas_step(api, directory, value, step)
            api.busy = True
            with pytest.raises(ValueError, match="consumers still present"):
                recovery.cas_step(api, directory, value, "policy")
            assert api.posts == 2 and checks
            return
        for step in recovery.ORDER:
            assert recovery.cas_step(api, directory, value, step)["CAS"] == 1
        for step in recovery.ORDER:
            assert recovery.cas_step(api, directory, value, step)["CAS"] == 0
        assert checks and set(checks) == {case.value["sha256"]}
        pods = copy.deepcopy(graph.pods)
        for pod, role in zip(pods, ("api", "worker"), strict=True):
            template = value["changes"]["resume-" + role]["desired"]["template"]
            pod["metadata"]["uid"] = str(uuid4())
            pod["metadata"]["annotations"] = template["metadata"]["annotations"]
            pod["spec"] = template["spec"]
        activation = recovery.fresh_activation(value, pods, graph.sets)
        assert activation["binding"]["tls_secret"]["uid"] != old_secret_uid
        assert activation["binding"]["tls_secret"]["name"] == gateway.names(plan)["engine-tls"]
        assert (
            value["parent"] == case.parent
            and activation["execution_or_release_or_accounting_authority"] is False
        )
    finally:
        creator.close()


@pytest.mark.parametrize(
    "fault", ["resources", "nodes", "secret", "network", "port", "tenant", "project"]
)
def test_individually_valid_new_scope_still_cannot_expand_original_policy_or_project(case, fault):
    values = handoff.scope_input(case.new)
    project, tenant = case.new["project_id"], case.new["tenant_id"]
    if fault == "resources":
        values["resources"] = dict(values["resources"], gpu=3)
    elif fault == "nodes":
        values["node_names"] = ["foreign-worker", "second-worker"]
    elif fault == "secret":
        values["secret_names"] = ["model-access", "foreign-secret"]
    elif fault == "network":
        values["gateway_namespace"] = "foreign-gateway"
    elif fault == "port":
        values["engine_port"] = 8090
    elif fault == "tenant":
        tenant = str(uuid4())
    else:
        project = str(uuid4())
    new, core, pins = scope(project, tenant, values, "Ready")
    with pytest.raises(ValueError, match="ScopePolicyExpansion|ScopeBoundaryChanged"):
        handoff.build(
            case.parent, case.core, case.old, new, [core, pins], case.value["captured_at"]
        )


def test_saved_handoff_cannot_be_rebuilt_as_current_after_expiry(case):
    at = (datetime.fromisoformat(case.new["expires_at"]) + timedelta(seconds=1)).isoformat()
    with pytest.raises(ValueError, match="ScopeExpired"):
        handoff.build(case.parent, case.core, case.old, case.new, case.next_owner, at)


def test_new_namespace_cannot_reuse_the_retired_namespace_UID(case):
    new, owner = copy.deepcopy((case.new, case.next_owner))
    retired = case.parent["plan"]["execution_namespace"]["uid"]
    next(o for o in new["objects"] if o["logical_key"] == "namespace")["observed_uid"] = retired
    next(p for p in owner[1] if p["body"]["kind"] == "Namespace")["uid"] = retired
    with pytest.raises(ValueError, match="ScopeBoundaryChanged"):
        handoff.build(case.parent, case.core, case.old, new, owner, case.value["captured_at"])
