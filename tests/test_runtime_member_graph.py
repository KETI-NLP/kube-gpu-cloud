"""Real graph code with explicit synthetic TLS/Pod/current, no GPU authority."""

from copy import deepcopy
from dataclasses import replace

import pytest
import test_runtime_cri as cri
import test_scoped_runtime_guard as f
from gpu_platform_agent.kubernetes_http import KubernetesError
from gpu_platform_agent.runtime_member_graph import RuntimeMemberError
from runtime_member_fixture import member_fixture

target = f.target


@pytest.fixture
def setup(target):
    target = cri.class_target(target)
    target = replace(target, allocation_binding_profile="intent-v2", spec_sha256="0" * 64)
    return member_fixture(target)


def objects_by_kind(objects, kind):
    return next(value for value in objects.values() if value["kind"] == kind)


def test_pending_Pod_without_Ready_or_containerID_binds_original_CID_without_effect(setup):
    graph, receipt, objects, calls = setup
    assert not calls and graph.receipt is None
    graph.accept(receipt)
    assert graph.attempted and calls and graph.receipt
    assert all("status" not in path and "log" not in path for path in calls)
    assert objects_by_kind(objects, "Pod")["status"] == {"phase": "Pending"}
    graph.current()
    with pytest.raises(RuntimeMemberError):
        graph.accept(receipt)


@pytest.mark.parametrize(
    "bad",
    [
        "cid",
        "namespace",
        "pod-namespace",
        "pod-uid",
        "pod-name",
        "kind",
        "runtime",
        "container",
        "sandbox",
        "record",
        "extra",
        "missing",
    ],
)
def test_original_daemon_identity_is_closed_and_consumes_failed_attempt(setup, bad):
    graph, receipt, _, calls = setup
    if bad == "extra":
        receipt["execution_enabled"] = True
    elif bad == "missing":
        receipt.pop("sandbox_record_sha256")
    else:
        key = {
            "cid": "container_id",
            "namespace": "namespace",
            "pod-namespace": "pod_namespace",
            "pod-uid": "pod_uid",
            "pod-name": "pod_name",
            "kind": "kind",
            "runtime": "runtime",
            "container": "container_name",
            "sandbox": "sandbox_id",
            "record": "container_record_sha256",
        }[bad]
        receipt[key] = "../untrusted" if bad == "pod-name" else "untrusted"
    with pytest.raises(RuntimeMemberError, match="^RuntimeOriginalMemberUnavailable$"):
        graph.accept(receipt)
    assert graph.attempted and not calls
    with pytest.raises(RuntimeMemberError):
        graph.current()


@pytest.mark.parametrize(
    "bad",
    [
        "cluster",
        "namespace",
        "namespace-scope",
        "node",
        "architecture",
        "runtime-object",
        "runtime-handler",
        "lws-uid",
        "lws-owner",
        "lws-template",
        "pod-uid",
        "pod-node",
        "rank",
        "group-index",
        "lws-label",
        "role",
        "image",
        "sidecar",
        "init",
        "ephemeral",
        "host-network",
        "owner-missing",
        "owner-multiple",
        "owner-kind",
        "owner-name",
        "owner-uid",
        "deleting",
        "env",
        "duplicate-env",
        "runtime",
        "oversized",
    ],
)
def test_current_graph_rejects_foreign_ownership_or_changed_compiled_template(setup, bad):
    graph, receipt, objects, _ = setup
    pod, lws = objects_by_kind(objects, "Pod"), objects_by_kind(objects, "LeaderWorkerSet")
    if bad == "cluster":
        objects["/api/v1/namespaces/kube-system"]["metadata"]["uid"] = (
            "22222222-2222-4222-8222-222222222222"
        )
    elif bad == "namespace":
        objects["/api/v1/namespaces/" + receipt["pod_namespace"]]["metadata"]["uid"] = (
            "22222222-2222-4222-8222-222222222222"
        )
    elif bad == "namespace-scope":
        objects["/api/v1/namespaces/" + receipt["pod_namespace"]]["metadata"]["annotations"].clear()
    elif bad == "node":
        objects_by_kind(objects, "Node")["metadata"]["uid"] = "22222222-2222-4222-8222-222222222222"
    elif bad == "architecture":
        objects_by_kind(objects, "Node")["metadata"]["labels"]["kubernetes.io/arch"] = "foreign"
    elif bad == "runtime-object":
        objects_by_kind(objects, "RuntimeClass")["metadata"]["uid"] = (
            "22222222-2222-4222-8222-222222222222"
        )
    elif bad == "runtime-handler":
        objects_by_kind(objects, "RuntimeClass")["handler"] = "foreign"
    elif bad == "lws-uid":
        lws["metadata"]["uid"] = "22222222-2222-4222-8222-222222222222"
    elif bad == "lws-owner":
        lws["metadata"]["annotations"].clear()
    elif bad == "lws-template":
        lws["spec"]["leaderWorkerTemplate"]["leaderTemplate"]["spec"]["containers"][0]["image"] = (
            "foreign"
        )
    elif bad == "pod-uid":
        pod["metadata"]["uid"] = "22222222-2222-4222-8222-222222222222"
    elif bad == "pod-node":
        pod["spec"]["nodeName"] = "foreign"
    elif bad in {"rank", "group-index", "lws-label", "role"}:
        key = {
            "rank": "leaderworkerset.sigs.k8s.io/worker-index",
            "group-index": "leaderworkerset.sigs.k8s.io/group-index",
            "lws-label": "leaderworkerset.sigs.k8s.io/name",
            "role": "gpu-platform.dev/role",
        }[bad]
        pod["metadata"]["labels"][key] = "foreign"
    elif bad == "image":
        pod["spec"]["containers"][0]["image"] = "foreign"
    elif bad == "sidecar":
        pod["spec"]["containers"].append({"name": "untrusted"})
    elif bad == "init":
        pod["spec"]["initContainers"] = [{"name": "untrusted"}]
    elif bad == "ephemeral":
        pod["spec"]["ephemeralContainers"] = [{"name": "untrusted"}]
    elif bad == "host-network":
        pod["spec"]["hostNetwork"] = True
    elif bad == "owner-missing":
        pod["metadata"]["ownerReferences"].clear()
    elif bad == "owner-multiple":
        pod["metadata"]["ownerReferences"] *= 2
    elif bad in {"owner-kind", "owner-name", "owner-uid"}:
        pod["metadata"]["ownerReferences"][0][bad.split("-")[1]] = "foreign"
    elif bad == "deleting":
        pod["metadata"]["deletionTimestamp"] = "now"
    elif bad == "env":
        pod["spec"]["containers"][0]["env"] = [{"name": "UNTRUSTED", "value": "true"}]
    elif bad == "duplicate-env":
        pod["spec"]["containers"][0]["env"] = [{"name": "LWS_WORKER_INDEX", "value": "0"}] * 2
    elif bad == "runtime":
        pod["spec"]["runtimeClassName"] = "foreign"
    else:
        pod["payload"] = "x" * 1048576
    with pytest.raises(RuntimeMemberError):
        graph.accept(receipt)
    assert graph.attempted


def test_status_and_resourceVersion_change_do_not_claim_identity_loss_or_return(setup):
    graph, receipt, objects, _ = setup
    original = graph.upstream.request
    reads = []

    def request(method, path, body=None):
        obj = original(method, path, body)
        if obj["kind"] == "Pod":
            reads.append(True)
            if len(reads) % 2 == 0:
                obj["metadata"]["resourceVersion"] = "2"
                obj["metadata"]["annotations"] = {"monitor.example/heartbeat": "2"}
                obj["status"] = {
                    "phase": "Running",
                    "conditions": [{"type": "Ready", "status": "False"}],
                }
        return obj

    graph.upstream.request = request
    graph.accept(receipt)
    graph.current()
    assert len(reads) == 4


def test_LWS_runtime_env_is_separate_from_user_template_and_cannot_add_user_env(setup):
    graph, receipt, objects, _ = setup
    pod = objects_by_kind(objects, "Pod")
    pod["spec"]["containers"][0]["env"] = [
        {"name": "LWS_WORKER_INDEX", "value": "0"},
        {"name": "LWS_GROUP_SIZE", "value": "2"},
        {"name": "LWS_LEADER_ADDRESS", "value": "original-pod"},
    ]
    graph.accept(receipt)
    pod["spec"]["containers"][0]["env"][0]["value"] = "1"
    with pytest.raises(RuntimeMemberError):
        graph.current()


@pytest.mark.parametrize("loss", ["UID", "spec", "owner", "404", "TLS-origin", "receipt"])
def test_current_IO_change_and_404_never_rebase_original_member(setup, loss):
    graph, receipt, objects, _ = setup
    graph.accept(receipt)
    if loss == "TLS-origin":
        graph.upstream.config["server"] = "https://untrusted.invalid"
    elif loss == "receipt":
        graph.receipt = b"{}"
    else:
        original = graph.upstream.request
        reads = []

        def request(method, path, body=None):
            obj = original(method, path, body)
            if obj["kind"] == "Pod":
                reads.append(True)
                if len(reads) == 2:
                    if loss == "UID":
                        obj["metadata"]["uid"] = "22222222-2222-4222-8222-222222222222"
                    elif loss == "spec":
                        obj["spec"]["nodeName"] = "foreign"
                    elif loss == "owner":
                        obj["metadata"]["ownerReferences"].clear()
                    else:
                        raise KubernetesError(404)
            return obj

        graph.upstream.request = request
    with pytest.raises(RuntimeMemberError):
        graph.current()
    assert graph.attempted
    with pytest.raises(RuntimeMemberError):
        graph.accept(receipt)


def test_worker_statefulset_leader_Pod_owner_chain_reaches_same_original_LWS(setup):
    graph, receipt, objects, _ = setup
    pod, lws = objects_by_kind(objects, "Pod"), objects_by_kind(objects, "LeaderWorkerSet")

    def owner(obj):
        return {
            "apiVersion": obj["apiVersion"],
            "kind": obj["kind"],
            "name": obj["metadata"]["name"],
            "uid": obj["metadata"]["uid"],
            "controller": True,
        }

    leader = deepcopy(pod)
    leader["metadata"] |= {
        "name": "leader",
        "uid": "22222222-2222-4222-8222-222222222222",
        "ownerReferences": [owner(lws)],
    }
    worker = {
        "apiVersion": "apps/v1",
        "kind": "StatefulSet",
        "metadata": {
            "name": "workers",
            "uid": "33333333-3333-4333-8333-333333333333",
            "namespace": receipt["pod_namespace"],
            "resourceVersion": "1",
            "ownerReferences": [owner(leader)],
        },
    }
    pod["metadata"]["ownerReferences"] = [owner(worker)]
    objects["/api/v1/namespaces/" + receipt["pod_namespace"] + "/pods/leader"] = leader
    objects["/apis/apps/v1/namespaces/" + receipt["pod_namespace"] + "/statefulsets/workers"] = (
        worker
    )
    graph.accept(receipt)
    leader["metadata"]["ownerReferences"] = [owner(worker)]
    with pytest.raises(RuntimeMemberError):
        graph.current()
