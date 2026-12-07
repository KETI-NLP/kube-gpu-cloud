"""DRA scope, admission, driver signatures and the real PostgreSQL intake."""

import copy
import hashlib
import json
from datetime import UTC, datetime
from pathlib import Path
from uuid import uuid4

import pytest
from gpu_platform.adapters.postgres.allocation_authority import PostgresAllocationAuthorityRemote
from gpu_platform.adapters.serving_scope_resources import MARKER
from gpu_platform.adapters.user_lws import compile_user_group
from gpu_platform.domain.models import Problem
from gpu_platform.domain.serving_metering import requires_nvidia_metering, resources
from gpu_platform.domain.serving_scopes import DIGEST, OWNER, desired_digest, render
from gpu_platform_agent.allocation_outbox import AllocationOutbox
from gpu_platform_agent.dra_checkpoint_capture import capture
from gpu_platform_contracts.serving_scopes import DRA_QUOTA, DRA_SCOPE, DRA_TEMPLATE
from gpu_platform_contracts.user_serving import serving_plan
from gpu_platform_evidence import digest
from test_allocation_authority_provider import append, register, snapshot, source_registration
from test_serving_scope_resource_contract import case, resolve, v2
from test_user_serving_metering import metered_user as metered_user_fixture  # noqa: F401
from test_workload_compiler import NOW, ref


def dra_case():
    group, draft, api, _, profile, dep, _, _ = case(cpu=False, gpu_per_node=1)
    b = profile["runtime"]
    budget = b["scope_resource_budget"]
    budget["claim_template"] = ref(DRA_TEMPLATE)
    ns_path = "/api/v1/namespaces/" + b["namespace"]["name"]
    ns = api.objects[ns_path]["metadata"]
    ns["annotations"][MARKER] = "dra-v1"
    values = v2()
    values.update(contract=DRA_SCOPE, resources=budget["resources"])
    plan, objs = render(b["scope_id"], group["project_id"], ns["annotations"][OWNER], values)
    for item in objs:
        kind = item["kind"]
        pin = {
            "ResourceQuota": "quota",
            "LimitRange": "limit_range",
            "ResourceClaimTemplate": "claim_template",
        }.get(kind)
        if not pin:
            continue
        body = item["desired_body"]
        body["metadata"]["namespace"] = b["namespace"]["name"]
        body["metadata"]["annotations"][DIGEST] = desired_digest(body)
        body["metadata"]["uid"] = budget[pin]["uid"]
        api.objects[item["object_path"].replace(plan["namespace"], b["namespace"]["name"])] = body
        if kind == "ResourceQuota":
            quota = body
            quota["status"] = {
                "used": dict.fromkeys(body["spec"]["hard"], "0"),
                "hard": copy.deepcopy(body["spec"]["hard"]),
            }
    return group, draft, api, profile, dep, quota


def test_placement_accepts_only_current_metered_template_and_quota():
    group, draft, api, profile, dep, quota = dra_case()
    values = (group, draft, api, None, profile, dep, quota, None)
    assert resolve(values)[1]["scope_resource_budget"]["claim_template"]
    quota["status"]["used"][DRA_QUOTA] = quota["spec"]["hard"][DRA_QUOTA]
    with pytest.raises(Problem, match="BudgetExceeded"):
        resolve(values)
    quota["status"]["used"][DRA_QUOTA] = "0"
    obj = next(v for v in api.objects.values() if v.get("kind") == "ResourceClaimTemplate")
    obj["metadata"]["uid"] = str(uuid4())
    with pytest.raises(Problem, match="ResourcesChanged"):
        resolve(values)


def test_same_manifest_resources_in_compiler_and_metering():
    from test_user_lws_scope_baseline import scoped

    group, _, _, draft, policy, _ = scoped()
    b = group["binding"]["user_runtime"]
    b["scope_resource_budget"] = dra_case()[3]["runtime"]["scope_resource_budget"]
    from gpu_platform_contracts.planning import plan_workload

    draft["spec"]["resources"]["gpu_per_node"] = 1
    b["revision_sha256"] = plan_workload(draft["spec"], policy, now=NOW)["revision_sha256"]
    body = compile_user_group(group, draft, policy, b, now=NOW)
    group["compiled_manifest"] = body
    dep = {"profile": "user-lws-v1", "plan": serving_plan(draft, now=NOW)}
    assert requires_nvidia_metering(b)
    for role in ("leaderTemplate", "workerTemplate"):
        pod = body["spec"]["leaderWorkerTemplate"][role]["spec"]
        assert pod["resourceClaims"] == [{"name": "gpu", "resourceClaimTemplateName": DRA_TEMPLATE}]
        c = pod["containers"][0]["resources"]
        assert c["claims"] == [{"name": "gpu"}] and "nvidia.com/gpu" not in c["limits"]
    assert resources(group, dep)["gpu"] == 1
    pod["resourceClaims"][0]["resourceClaimTemplateName"] = "other"
    with pytest.raises(Problem, match="ServingResourcePlanMismatch"):
        resources(group, dep)


def test_registered_driver_open_retry_and_return_through_allocation_intake(
    h,
    metered_user_fixture,  # noqa: F811
    tmp_path,
):
    original = json.loads((Path(__file__).parent / "fixtures/dra/driver-v0.5.1.json").read_bytes())
    who = original["identity"]
    key, reg = source_registration(str(uuid4()), who["bootID"], who["deviceUUID"])
    reg["dra_public_key"] = original["publicKey"]
    token = "dra-" + uuid4().hex
    register(h, reg, token)
    group = {
        **metered_user_fixture["group"],
        "binding": {
            "user_runtime": {"scope_resource_budget": {"claim_template": ref(DRA_TEMPLATE)}}
        },
    }
    f = {
        "group": group,
        "now": datetime(2023, 11, 14, 22, 13, 21, tzinfo=UTC),
        "resources": {"gpu": 1, "cpu": 1000, "memory": 1024},
        "pods": [who["podUID"]],
    }
    first = snapshot(f, reg, session=who["claimUID"])
    args = (who, reg["dra_public_key"])
    spool = tmp_path / "driver-events"
    spool.mkdir(mode=0o700)
    first["dra"] = capture(spool, *args, "prepared", original["opened"])
    assert first["dra"] == capture(spool, *args, "prepared")
    second = copy.deepcopy(first)
    second["dra"] = capture(spool, *args, "unprepared", original["checkpoint"])
    assert second["dra"] == capture(spool, *args, "unprepared")
    second.update(sequence=2, previous_hash=digest(first), observed_at="2023-11-14T22:13:24+00:00")
    second["allocation"]["ended_at"] = second["observed_at"]
    with pytest.raises(Problem, match="DRAOriginalOpeningRequired"):
        append(h, reg, token, key, second)
    receipt = append(h, reg, token, key, first)
    assert receipt == append(h, reg, token, key, first)
    wrong = copy.deepcopy(second)
    wrong["allocation"]["container_id"] = "9" * 64
    directory = tmp_path / "allocation-source"
    box = AllocationOutbox(directory, reg, key)
    try:
        box.append(first)
        with pytest.raises(ValueError, match="DRAOriginalOpeningChanged"):
            box.append(wrong)
        assert box.status()["retained"] == 1
        box.append(second)
    finally:
        box.close()
    with pytest.raises(Problem, match="DRAOriginalOpeningChanged"):
        append(h, reg, token, key, wrong)
    wrong = copy.deepcopy(second)
    wrong["dra"]["identity"]["device"] = "gpu-2"
    with pytest.raises(ValueError, match="DRAClaimIdentityChanged"):
        append(h, reg, token, key, wrong)
    box = AllocationOutbox(directory, reg, create=False)
    try:
        remote = PostgresAllocationAuthorityRemote(
            h.db.uow, hashlib.sha256(token.encode()).hexdigest()
        )
        assert box.flush(remote)["acknowledged"] == 2
        assert box.flush(remote)["delivered"] == 0
    finally:
        box.close()
    receipt = append(h, reg, token, key, second)
    assert receipt == append(h, reg, token, key, second) and not receipt["release_verified"]
    with h.db.uow() as u:
        assert len(u.allocation_authority.current(group)) == 1
        assert u.allocation_authority.current({**group, "binding": {}}) == []


def test_scoped_dra_source_requires_ready_workspace_and_rejects_other_group(
    h,
    tmp_path,
):
    from gpu_platform.application.serving_groups import ServingGroupService
    from gpu_platform.application.serving_scopes import ServingScopeWorker
    from gpu_platform.application.user_workloads import UserWorkloadService
    from test_serving_groups import bound, group_row
    from test_serving_scope_provisioning import FakeKubernetes, apply, drain, plan
    from test_user_serving import create, draft, reserve
    from test_user_submissions import configure_credit, installed, policy
    from test_workload_compiler import fixture, policy_digest

    installed(h)
    configure_credit(h, kind="user-lws")

    draft_row = create(h, draft(h), key="scoped-source-intent").json()
    values = v2()
    values["contract"] = DRA_SCOPE
    scope_id, scope = plan(h, values=values)
    original = json.loads((Path(__file__).parent / "fixtures/dra/driver-v0.5.1.json").read_bytes())
    who = original["identity"]
    key, reg = source_registration(str(uuid4()), who["bootID"], who["deviceUUID"])
    reg["registration"]["scope"]["cluster_uid"] = str(scope["cluster_uid"])
    reg.update(
        dra_public_key=original["publicKey"],
        serving_scope=dict(deployment_id=draft_row["id"], scope_id=str(scope_id)),
    )
    token = uuid4().hex

    def enroll():
        with h.db.uow() as u:
            actor = UserWorkloadService.actor(u, h.operator)
            receipt = u.allocation_authority.register(
                reg, hashlib.sha256(token.encode()).hexdigest(), 0, actor, draft_row["project_id"]
            )
            u.commit()
            return receipt

    with pytest.raises(Problem, match="DRARegistrationScopeChanged"):
        enroll()
    apply(h, scope_id, scope["revision"])
    drain(ServingScopeWorker(h.db.uow, FakeKubernetes(scope["cluster_uid"])))
    assert enroll()["registration_digest"] == digest(reg)
    placement = bound(h)
    placement.update(
        scope_id=str(scope_id), cluster_uid=str(scope["cluster_uid"]), namespace=scope["namespace"]
    )
    placement["ranks"][0]["node_uid"] = reg["registration"]["scope"]["node_uid"]
    placement["ranks"][1]["architecture"] = "amd64"
    _, _, runtime = fixture(training=True, now=datetime.now(UTC))
    runtime.update(
        revision_sha256=draft_row["plan"]["revision_sha256"],
        policy_sha256=policy_digest(policy(h)["policy"]),
        cluster_uid=placement["cluster_uid"],
        namespace=dict(name=placement["namespace"], uid=placement["namespace_uid"]),
        queue=dict(name=placement["queue"], uid=placement["queue_uid"]),
        scope_id=str(scope_id),
        nodes=[
            dict(rank=i, name=r["node_name"], uid=r["node_uid"], architecture=r["architecture"])
            for i, r in enumerate(placement["ranks"])
        ],
        storage=[],
        secrets=[],
        scope_baseline_policy=ref("default-deny"),
        gpu_resource="nvidia.com/gpu",
        scope_resource_budget=copy.deepcopy(dra_case()[3]["runtime"]["scope_resource_budget"]),
    )
    assert reserve(h, draft_row).status_code == 200
    ServingGroupService(h.db.uow).prepare(
        h.token, draft_row["id"], 2, placement, "prepare", user_runtime=runtime
    )
    group = group_row(h, draft_row)
    other = dict(
        group=group,
        now=datetime(2023, 11, 14, 22, 13, 21, tzinfo=UTC),
        resources=dict(cpu=1000, memory=1024, gpu=1),
        pods=[who["podUID"]],
    )
    first = snapshot(other, reg, session=who["claimUID"])
    spool = tmp_path / "driver-events"
    spool.mkdir(mode=0o700)
    first["dra"] = capture(spool, who, reg["dra_public_key"], "prepared", original["opened"])
    wrong_group = copy.deepcopy(first)
    wrong_group["allocation"]["group_id"] = str(uuid4())
    with pytest.raises(Problem, match="DRARegistrationScopeChanged"):
        append(h, reg, token, key, wrong_group)

    wrong_rank = copy.deepcopy(first)
    wrong_rank["allocation"]["rank"] = 1
    with pytest.raises(Problem, match="DRARegistrationScopeChanged"):
        append(h, reg, token, key, wrong_rank)
    receipt = append(h, reg, token, key, first)
    assert receipt["decision"] == "Accepted"
    assert append(h, reg, token, key, first) == receipt
