"""Typed, complete current owner graph; readiness is not a model assertion."""

import copy
from uuid import uuid4

import pytest
from gpu_platform.adapters.lws_runtime import LwsRuntime, manifest
from gpu_platform.adapters.user_gateway import UserLeaderWitness
from gpu_platform.domain.models import Problem
from gpu_platform.domain.serving_execution import group_name
from test_user_lws_runtime import sample


def graph():
    g, api, _ = sample()
    lws = manifest(g)
    g["lws_uid"] = str(uuid4())
    lws["metadata"].update(uid=g["lws_uid"], generation=1, resourceVersion="1")
    lws["status"] = {"observedGeneration": 1, "readyReplicas": 1}
    api.objects[LwsRuntime.path(g) + "/" + group_name(g["id"])] = lws
    ns = g["binding"]["namespace"]

    def owner(obj):
        return {
            "apiVersion": obj["apiVersion"],
            "kind": obj["kind"],
            "name": obj["metadata"]["name"],
            "uid": obj["metadata"]["uid"],
            "controller": True,
        }

    sts = {
        "apiVersion": "apps/v1",
        "kind": "StatefulSet",
        "metadata": {
            "name": "rank-set",
            "uid": str(uuid4()),
            "resourceVersion": "1",
            "namespace": ns,
            "ownerReferences": [owner(lws)],
        },
    }
    pods = []
    for i, template in enumerate(("leaderTemplate", "workerTemplate")):
        p = copy.deepcopy(lws["spec"]["leaderWorkerTemplate"][template])
        p.update(apiVersion="v1", kind="Pod")
        p["metadata"].update(
            name=f"rank-{i}",
            uid=str(uuid4()),
            resourceVersion="1",
            namespace=ns,
            ownerReferences=[owner(sts)],
        )
        p["metadata"]["labels"].update(
            {
                "leaderworkerset.sigs.k8s.io/name": group_name(g["id"]),
                "leaderworkerset.sigs.k8s.io/worker-index": str(i),
                "leaderworkerset.sigs.k8s.io/group-index": "0",
                "leaderworkerset.sigs.k8s.io/template-revision-hash": "revision",
            }
        )
        p["spec"]["nodeName"] = g["binding"]["ranks"][i]["node_name"]
        p["spec"]["containers"][0]["env"].append({"name": "LWS_WORKER_INDEX", "value": str(i)})
        p["status"] = {
            "phase": "Running",
            "podIP": f"10.42.0.{i + 10}",
            "conditions": [{"type": "Ready", "status": "True"}],
            "containerStatuses": [
                {
                    "name": "engine",
                    "ready": True,
                    "restartCount": 0,
                    "state": {"running": {"startedAt": "2026-09-21T00:00:00Z"}},
                }
            ],
        }
        pods.append(p)
    for path, api_version, kind, items in (
        ("/apis/apps/v1/namespaces/" + ns + "/statefulsets", "apps/v1", "StatefulSet", [sts]),
        ("/api/v1/namespaces/" + ns + "/pods", "v1", "Pod", pods),
    ):
        api.objects[path + "?limit=128"] = {
            "apiVersion": api_version,
            "kind": kind + "List",
            "metadata": {},
            "items": items,
        }
    return g, api, lws, pods


@pytest.mark.parametrize("changed", [False, True])
def test_both_LWS_and_live_engine_CPU_spellings_match_only_exact_amount(changed):
    from gpu_platform.domain.serving_resource_budget import quantity

    g, api, lws, pods = graph()
    before = copy.deepcopy(g["compiled_manifest"])
    engines = [
        lws["spec"]["leaderWorkerTemplate"][role]["spec"]["containers"][0]
        for role in ("leaderTemplate", "workerTemplate")
    ] + [p["spec"]["containers"][0] for p in pods]
    for engine in engines:
        for field in ("requests", "limits"):
            engine["resources"][field]["cpu"] = str(quantity(engine["resources"][field]["cpu"]))
    if changed:
        engines[-1]["resources"]["requests"]["cpu"] = "2"
        with pytest.raises(ValueError, match="engine manifest changed"):
            UserLeaderWitness(api)(g)
    else:
        assert UserLeaderWitness(api)(g)["lws_uid"] == g["lws_uid"]
    assert g["compiled_manifest"] == before
    assert not any(call[0] != "GET" for call in api.calls)


def test_current_typed_graph_and_two_snapshots():
    g, api, _, pods = graph()
    value = UserLeaderWitness(api)(g)
    assert value["leader_uid"] == pods[0]["metadata"]["uid"]
    assert value["pod_uids"] == [p["metadata"]["uid"] for p in pods]
    assert all(method == "GET" for method, _, _ in api.calls)
    assert len([p for _, p, _ in api.calls if p.endswith("/pods?limit=128")]) == 2


@pytest.mark.parametrize(
    "fault",
    [
        "manifest",
        "owner",
        "duplicate",
        "pagination",
        "sa",
        "token",
        "host",
        "volume",
        "env",
        "duplicate-env",
        "capability",
        "restart",
        "node",
        "image",
        "not-ready",
    ],
)
def test_changed_or_incomplete_graph_cannot_supply_witness(fault):
    g, api, lws, pods = graph()
    p = pods[0]
    c = p["spec"]["containers"][0]
    if fault == "manifest":
        lws["spec"]["leaderWorkerTemplate"]["leaderTemplate"]["spec"]["containers"][0]["image"] = (
            "other"
        )
    elif fault == "owner":
        p["metadata"]["ownerReferences"][0]["uid"] = str(uuid4())
    elif fault == "duplicate":
        pods[1]["metadata"]["uid"] = p["metadata"]["uid"]
    elif fault == "pagination":
        next(v for k, v in api.objects.items() if k.endswith("/statefulsets?limit=128"))[
            "metadata"
        ]["continue"] = "more"
    elif fault == "sa":
        p["spec"]["serviceAccountName"] = "other"
    elif fault == "token":
        p["spec"]["automountServiceAccountToken"] = True
    elif fault == "host":
        p["spec"]["hostNetwork"] = True
    elif fault == "volume":
        p["spec"]["volumes"].append({"name": "host", "hostPath": {"path": "/"}})
    elif fault == "env":
        c["env"].append({"name": "INJECTED", "value": "x"})
    elif fault == "duplicate-env":
        c["env"].append(c["env"][0])
    elif fault == "capability":
        c["securityContext"]["capabilities"]["add"] = ["SYS_ADMIN"]
    elif fault == "restart":
        p["status"]["containerStatuses"][0]["restartCount"] = 1
    elif fault == "node":
        p["spec"]["nodeName"] = "other"
    elif fault == "image":
        c["image"] = "other"
    else:
        p["status"]["containerStatuses"][0]["ready"] = False
    with pytest.raises((ValueError, Problem)):
        UserLeaderWitness(api)(g)
    assert all(method == "GET" for method, _, _ in api.calls)


def test_core_api_omits_false_host_namespace_flags():
    g, api, _, pods = graph()
    for p in pods:
        for key in ("hostNetwork", "hostPID", "hostIPC"):
            assert p["spec"].pop(key) is False
    assert UserLeaderWitness(api)(g)["group_id"] == str(g["id"])


@pytest.mark.parametrize("key", ["hostNetwork", "hostPID", "hostIPC"])
@pytest.mark.parametrize("value", [True, 0, None])
def test_default_false_host_flags_never_accept_enabled_or_malformed(key, value):
    g, api, _, pods = graph()
    pods[0]["spec"][key] = value
    with pytest.raises(ValueError):
        UserLeaderWitness(api)(g)
