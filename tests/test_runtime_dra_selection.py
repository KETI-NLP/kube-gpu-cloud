"""Two-rank selection in the Submitted controller before GPU engines are Ready."""

import copy
import json
from types import SimpleNamespace
from uuid import uuid4

import pytest
from gpu_platform.domain.serving_execution import group_name
from gpu_platform_contracts.serving_scopes import DRA_TEMPLATE
from test_dra_serving import dra_case
from test_runtime_submitted_members import submitted as submitted  # noqa: F401

from scripts.runtime_nvidia_serving import KubernetesNvidiaServing


def owner(row):
    meta = row["metadata"]
    return dict(
        apiVersion=row["apiVersion"],
        kind=row["kind"],
        name=meta["name"],
        uid=meta["uid"],
        controller=True,
    )


@pytest.fixture
def running(submitted):
    group, pods, boots = submitted
    b = group["binding"]["user_runtime"]
    approved = dra_case()[3]["runtime"]
    budget = approved["scope_resource_budget"]
    b["scope_baseline_policy"] = approved["scope_baseline_policy"]
    b["namespace"]["name"] = group["binding"]["namespace"] = approved["namespace"]["name"]
    for pod in pods:
        pod["metadata"]["namespace"] = b["namespace"]["name"]
    b.update(
        scope_resource_budget=budget,
        runtime_class={
            "contract": "user-serving-runtime-class-v1",
            "handler": "nvidia",
            "object": {"name": "nvidia", "uid": str(uuid4())},
        },
    )
    deployment = str(uuid4())
    group["deployment_id"] = deployment
    ns = b["namespace"]["name"]
    rows, writes, claims, slots = {}, [], [], []

    def resource(api, kind, name, namespace=ns):
        return dict(
            apiVersion=api,
            kind=kind,
            metadata=dict(name=name, namespace=namespace, uid=str(uuid4()), resourceVersion="10"),
        )

    dra = "resource.k8s.io/v1"
    template = resource(dra, "ResourceClaimTemplate", DRA_TEMPLATE)
    template["metadata"]["uid"] = budget["claim_template"]["uid"]
    from gpu_platform.domain.serving_scopes import dra_template

    template["spec"] = dra_template(b["scope_id"], str(uuid4()), ns)["spec"]
    rows[f"/apis/{dra}/namespaces/{ns}/resourceclaimtemplates/{DRA_TEMPLATE}"] = template
    lws = resource("leaderworkerset.x-k8s.io/v1", "LeaderWorkerSet", group_name(group["id"]))
    lws["metadata"]["uid"] = group["lws_uid"]
    lws["spec"] = dict(
        replicas=1,
        leaderWorkerTemplate=dict(
            size=2,
            **{
                k: {"spec": {"runtimeClassName": "nvidia"}}
                for k in ("leaderTemplate", "workerTemplate")
            },
        ),
    )
    for i, p in enumerate(pods):
        sts = resource("apps/v1", "StatefulSet", "engine-set-" + str(i))
        sts["metadata"]["ownerReferences"] = [owner(pods[0] if i else lws)]
        rows[f"/apis/apps/v1/namespaces/{ns}/statefulsets/" + sts["metadata"]["name"]] = sts
        p["metadata"]["ownerReferences"] = [owner(sts)]
        rows[f"/api/v1/namespaces/{ns}/pods/" + p["metadata"]["name"]] = p
        p["spec"].update(
            runtimeClassName="nvidia",
            resourceClaims=[{"name": "gpu", "resourceClaimTemplateName": DRA_TEMPLATE}],
            containers=[dict(name="engine", resources={"claims": [{"name": "gpu"}]})],
        )
        cn = "generated-claim-" + str(i)
        p["status"]["resourceClaimStatuses"] = [dict(name="gpu", resourceClaimName=cn)]
        c = resource(dra, "ResourceClaim", cn)
        c["metadata"].update(
            ownerReferences=[owner(p)], annotations={"gpu-platform.io/claim-lifecycle": "v1"}
        )
        c["spec"] = copy.deepcopy(template["spec"]["spec"])
        c["status"] = dict(
            reservedFor=[
                dict(resource="pods", name=p["metadata"]["name"], uid=p["metadata"]["uid"])
            ],
            allocation={
                "devices": {
                    "results": [
                        dict(
                            request="gpu",
                            driver="gpu.nvidia.com",
                            pool=p["spec"]["nodeName"],
                            device="gpu-0",
                        )
                    ]
                }
            },
        )
        rows[f"/apis/{dra}/namespaces/{ns}/resourceclaims/{cn}"] = c
        claims.append(c)
        node = b["nodes"][i]
        n = f"gp-dra-{group['attempt_id']}.{node['uid']}"
        slot = resource("v1", "ConfigMap", n, "gpu-operator")
        slot["metadata"]["annotations"] = {
            "gpu-platform.dev/serving-scope": b["scope_id"],
            "gpu-platform.dev/workspace-uid": b["namespace"]["uid"],
        }
        slot["data"] = {"claim-uid": ""}
        rows["/api/v1/namespaces/gpu-operator/configmaps/" + n] = slot
        slots.append(slot)

    def patch(args, *, body):
        slot = rows["/api/v1/namespaces/gpu-operator/configmaps/" + args[2]]
        ops = json.loads(body)
        assert [o["value"] for o in ops[:3]] == [
            slot["metadata"]["uid"],
            slot["metadata"]["resourceVersion"],
            slot["data"],
        ]
        assert not slot.get("immutable")
        slot.update(data={"claim-uid": ops[3]["value"]}, immutable=ops[4]["value"])
        writes.append(args[2])
        raise TimeoutError("lost confirmation")

    kube = SimpleNamespace(get=lambda path: copy.deepcopy(rows[path]), _run=patch)
    driver = KubernetesNvidiaServing(
        dict(runtime=b), boots, None, lambda: None, lambda *_: lws, dra_kube=kube
    )
    driver.target = dict(group_id=group["id"], deployment_id=deployment)
    api = SimpleNamespace(serving_group=lambda dep: group)

    def progress(compact_pair=None):
        driver.compact_pair = compact_pair
        return driver.progress_prepared(api, lambda _: pods, max_rounds=1)

    return progress, claims, slots, writes, pods, group


def test_select_before_ready_and_replay_same_slots(running):
    progress, claims, slots, writes, _, _ = running
    assert progress()["phase"] == "awaiting-ready"
    assert [s["data"]["claim-uid"] for s in slots] == [c["metadata"]["uid"] for c in claims]
    assert progress()["phase"] == "awaiting-ready" and len(writes) == 2


@pytest.mark.parametrize(
    "change", ["waiting", "owner", "reserved", "occupied", "share", "legacy", "recreated"]
)
def test_checks_both_ranks_before_sealing_either(running, change):
    progress, claims, slots, writes, pods, _ = running
    c = claims[1]
    if change == "waiting":
        del c["status"]["allocation"]
        assert progress()["phase"] == "awaiting-claim-allocation"
    else:
        if change == "owner":
            pods[1]["metadata"]["ownerReferences"][0]["uid"] = str(uuid4())
        if change == "reserved":
            c["status"]["reservedFor"][0]["uid"] = str(uuid4())
        if change == "occupied":
            slots[1].update(immutable=True, data={"claim-uid": str(uuid4())})
        if change == "share":
            c["status"]["allocation"]["devices"]["results"][0]["shareID"] = "shared"
        if change == "legacy":
            pods[1]["spec"]["containers"][0]["resources"]["limits"] = {"nvidia.com/gpu": "1"}
        if change == "recreated":
            slots[1]["metadata"]["annotations"]["gpu-platform.dev/workspace-uid"] = str(uuid4())
        with pytest.raises(ValueError, match="DRASelectionIdentityChanged"):
            progress()
    assert not writes


def test_observers_must_be_synchronized_before_either_claim_write(running):
    progress, _, _, writes, _, _ = running

    def wait(group, pods, boots, current):
        current()
        return False

    gate = SimpleNamespace(advance=wait, ready=lambda: False)
    assert progress(gate)["phase"] == "awaiting-observer-synchronization"
    assert writes == []
    gate.advance = lambda *args: True
    with pytest.raises(ValueError):
        progress(gate)
    assert writes == []
    gate.ready = lambda: True
    assert progress(gate)["phase"] == "awaiting-ready"
    assert len(writes) == 2
