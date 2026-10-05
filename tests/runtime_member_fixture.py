"""Explicit TEST central/Pod/TLS transport fixture; never native authority."""

from copy import deepcopy
from uuid import UUID

from gpu_platform_agent.kubernetes_http import KubernetesHTTPS
from gpu_platform_agent.runtime_member_graph import OriginalMemberGraph
from gpu_platform_agent.runtime_member_preparation import PreparedRuntimeMember
from gpu_platform_agent.runtime_sandbox_member import SandboxMemberTarget
from gpu_platform_evidence import canonical, digest


def member_fixture(target, prepared=None):
    ns, node = target.binding.namespace, target.binding.nodes[target.rank]
    runtime = target.binding.runtime_class
    template = {
        "metadata": {
            "labels": {"gpu-platform.dev/role": "leader" if target.rank == 0 else "worker"}
        },
        "spec": {
            "runtimeClassName": runtime.object.name,
            "containers": [{"name": "engine", "image": "fixture@sha256:" + "a" * 64}],
        },
    }
    lws_name = "gp-group-" + UUID(target.group_id).hex
    lws_uid = "11111111-1111-4111-8111-111111111111"
    member = {
        "group_id": target.group_id,
        "lws_uid": lws_uid,
        "namespace": ns.model_dump(mode="json"),
        "node": node.model_dump(mode="json"),
        "runtime_class": runtime.model_dump(mode="json"),
        "template": template,
        "template_sha256": digest(template),
    }
    if prepared is None:
        prepared = PreparedRuntimeMember(target.sha256, canonical(member).decode())
    else:
        member = prepared.record()
        template, lws_uid = member["template"], member["lws_uid"]

    def obj(api, kind, name, uid, namespace=None, **fields):
        metadata = {"name": name, "uid": uid, "resourceVersion": "1"}
        if namespace:
            metadata["namespace"] = namespace
        return {"apiVersion": api, "kind": kind, "metadata": metadata, **fields}

    lws = obj(
        "leaderworkerset.x-k8s.io/v1",
        "LeaderWorkerSet",
        lws_name,
        lws_uid,
        ns.name,
        spec={
            "replicas": 1,
            "leaderWorkerTemplate": {
                "size": 2,
                "leaderTemplate": deepcopy(template),
                "workerTemplate": deepcopy(template),
            },
        },
    )
    lws["metadata"]["annotations"] = {"gpu-platform.dev/group-attempt": target.group_id}
    pod = obj(
        "v1",
        "Pod",
        "original-pod",
        target.pod_uid,
        ns.name,
        spec=deepcopy(template["spec"]),
        status={"phase": "Pending"},
    )
    pod["spec"]["nodeName"] = node.name
    pod["metadata"]["labels"] = template["metadata"]["labels"] | {
        "leaderworkerset.sigs.k8s.io/name": lws_name,
        "leaderworkerset.sigs.k8s.io/group-index": "0",
        "leaderworkerset.sigs.k8s.io/worker-index": str(target.rank),
    }
    pod["metadata"]["ownerReferences"] = [
        {
            "apiVersion": "leaderworkerset.x-k8s.io/v1",
            "kind": "LeaderWorkerSet",
            "name": lws_name,
            "uid": lws_uid,
            "controller": True,
        }
    ]
    namespace = obj("v1", "Namespace", ns.name, str(ns.uid))
    namespace["metadata"]["annotations"] = {
        "gpu-platform.dev/serving-scope": str(target.binding.scope_id)
    }
    node_obj = obj("v1", "Node", node.name, str(node.uid))
    node_obj["metadata"]["labels"] = {"kubernetes.io/arch": node.architecture}
    objects = {
        "/api/v1/namespaces/kube-system": obj(
            "v1", "Namespace", "kube-system", target.scope.cluster_uid
        ),
        "/api/v1/namespaces/" + ns.name: namespace,
        "/api/v1/nodes/" + node.name: node_obj,
        "/apis/leaderworkerset.x-k8s.io/v1/namespaces/"
        + ns.name
        + "/leaderworkersets/"
        + lws_name: lws,
        "/api/v1/namespaces/" + ns.name + "/pods/original-pod": pod,
    }
    calls = []
    objects["/apis/node.k8s.io/v1/runtimeclasses/" + runtime.object.name] = obj(
        "node.k8s.io/v1",
        "RuntimeClass",
        runtime.object.name,
        str(runtime.object.uid),
        handler=runtime.handler,
    )
    upstream = object.__new__(KubernetesHTTPS)  # TEST transport, NO actual TLS/network claim.
    upstream.config = {
        "server": "https://fixture.invalid",
        "ca_sha256": "a" * 64,
        "token_file": "/tmp/fixture-never-read",
        "cluster_uid": target.scope.cluster_uid,
        "namespace": ns.name,
        "namespace_uid": str(ns.uid),
    }

    def request(method, path, body=None):
        assert method == "GET" and body is None
        calls.append(path)
        return deepcopy(objects[path])

    upstream.request = request
    graph = OriginalMemberGraph(target, prepared, upstream)
    receipt = {
        "namespace": "k8s.io",
        "container_id": "e" * 64 if type(target) is SandboxMemberTarget else target.container_id,
        "sandbox_id": "b" * 64,
        "kind": "container",
        "runtime": "io.containerd.gpu-platform.v1",
        "pod_namespace": ns.name,
        "pod_name": "original-pod",
        "pod_uid": target.pod_uid,
        "container_name": "engine",
        "container_record_sha256": "c" * 64,
        "sandbox_record_sha256": "d" * 64,
    }
    if type(target) is SandboxMemberTarget:
        receipt["kind"] = "sandbox"
        del receipt["sandbox_id"], receipt["container_name"]
    return graph, receipt, objects, calls
