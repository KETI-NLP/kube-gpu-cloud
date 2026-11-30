"""Read a fixed set of Kubernetes identities with the Job's projected token."""

import json
import os
import platform
import ssl
from datetime import UTC, datetime
from pathlib import Path
from urllib.request import HTTPRedirectHandler, HTTPSHandler, ProxyHandler, Request, build_opener


class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, *args):
        raise ValueError("unexpected API redirect")


def collect(plan, node, pod_uid, account, local_boot, architecture, request):
    def require(condition, field):
        if not condition:
            raise ValueError(field)

    expected = plan["nodes"][node]
    subject = "system:serviceaccount:" + plan["systemNamespace"] + ":" + account
    review = request(
        "/apis/authentication.k8s.io/v1/selfsubjectreviews",
        {"apiVersion": "authentication.k8s.io/v1", "kind": "SelfSubjectReview"},
    )
    user = review["status"]["userInfo"]
    require(user["username"] == subject, "ServiceAccount identity")
    require(
        user.get("extra", {}).get("authentication.kubernetes.io/pod-uid") == [pod_uid],
        "Pod-bound authentication",
    )
    for namespace, uid in (
        ("kube-system", plan["clusterUID"]),
        (plan["systemNamespace"], plan["systemNamespaceUID"]),
        (plan["workloadNamespace"], plan["workloadNamespaceUID"]),
    ):
        metadata = request("/api/v1/namespaces/" + namespace)["metadata"]
        require(
            metadata["name"] == namespace
            and metadata["uid"] == uid
            and not metadata.get("deletionTimestamp"),
            "namespace identity",
        )
        if namespace == plan["workloadNamespace"]:
            require(
                metadata.get("annotations", {}).get("gpu-platform.dev/serving-scope")
                == plan["scopeID"],
                "scope ownership",
            )

    value = request("/api/v1/nodes/" + node)
    metadata = value["metadata"]
    require(
        metadata["name"] == node
        and metadata["uid"] == expected["uid"]
        and not metadata.get("deletionTimestamp"),
        "node identity",
    )
    info = value["status"]["nodeInfo"]
    require(info["bootID"] == expected["bootID"] == local_boot, "node boot identity")
    require(info["architecture"] == expected["architecture"] == architecture, "architecture")
    ready = [r["status"] for r in value["status"]["conditions"] if r["type"] == "Ready"]
    require(ready == ["True"] and not value["spec"].get("unschedulable"), "node readiness")
    report = {
        "profile": "gpu-platform-node-identity/v1",
        "deployment_id": plan["deploymentID"],
        "scope_id": plan["scopeID"],
        "node": node,
        "node_uid": metadata["uid"],
        "boot_id": local_boot,
        "architecture": architecture,
        "reporter_pod_uid": pod_uid,
        "service_account": subject,
        "service_account_uid": user["uid"],
        "cluster_uid": plan["clusterUID"],
        "workload_namespace_uid": plan["workloadNamespaceUID"],
    }
    if "preparation" in plan:
        spec = plan["preparation"]

        def current():
            require(
                datetime.fromisoformat(spec["issuedAt"])
                <= datetime.now(UTC)
                < datetime.fromisoformat(spec["expiresAt"]),
                "placement expired",
            )

        current()
        runtime = request("/apis/node.k8s.io/v1/runtimeclasses/" + spec["runtimeClass"])
        require(
            runtime["metadata"]["name"] == spec["runtimeClass"]
            and runtime["metadata"]["uid"] == spec["runtimeClassUID"]
            and runtime["handler"] == spec["handler"]
            and not runtime["metadata"].get("deletionTimestamp"),
            "runtime class",
        )
        capacity = int(value["status"]["allocatable"].get("nvidia.com/gpu", "0"))
        require(capacity > 0, "GPU allocatable")
        attrs = {"namespace": plan["systemNamespace"], "resource": "pods", "verb": "create"}
        auth = request(
            "/apis/authorization.k8s.io/v1/selfsubjectaccessreviews",
            {
                "apiVersion": "authorization.k8s.io/v1",
                "kind": "SelfSubjectAccessReview",
                "spec": {"resourceAttributes": attrs},
            },
        )
        require(
            auth["spec"]["resourceAttributes"] == attrs
            and auth["status"].get("allowed") is False
            and not auth["status"].get("evaluationError"),
            "preparer must have restricted access",
        )
        current()
        report["preparation"] = {
            "runtime_class_uid": spec["runtimeClassUID"],
            "handler": spec["handler"],
            "allocatable_gpus": capacity,
            "issued_at": spec["issuedAt"],
            "expires_at": spec["expiresAt"],
            "system_pod_create": False,
        }
    return report


def main():
    auth = Path("/var/run/identity")
    context = ssl.create_default_context(cafile=str(auth / "ca.crt"))
    client = build_opener(ProxyHandler({}), NoRedirect(), HTTPSHandler(context=context))
    # The Kubernetes Service is selected by the kubelet. Literal IP avoids DNS egress.
    host = os.environ["KUBERNETES_SERVICE_HOST"]
    if ":" in host:
        host = "[" + host + "]"
    origin = "https://" + host + ":" + os.environ["KUBERNETES_SERVICE_PORT_HTTPS"]

    def request(path, body=None):
        req = Request(
            origin + path,
            data=None if body is None else json.dumps(body).encode(),
            headers={
                "Authorization": "Bearer " + (auth / "token").read_text().strip(),
                "Content-Type": "application/json",
            },
        )
        with client.open(req, timeout=8) as response:
            return json.load(response)

    result = collect(
        json.loads(Path("/app/plan.json").read_bytes()),
        os.environ["NODE_NAME"],
        os.environ["POD_UID"],
        os.environ["SERVICE_ACCOUNT"],
        Path("/proc/sys/kernel/random/boot_id").read_text().strip(),
        {"aarch64": "arm64", "x86_64": "amd64"}[platform.machine()],
        request,
    )
    Path("/dev/termination-log").write_text(json.dumps(result))


if __name__ == "__main__":
    main()
