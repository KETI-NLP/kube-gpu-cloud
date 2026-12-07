"""Exact gateway/leader policies and live immutable gateway/TLS identity checks."""

import base64
import copy
import hashlib
from ipaddress import ip_address
from types import SimpleNamespace

from gpu_platform_contracts.serving_gateway import (
    GATEWAY_LABEL,
    ServingControlGatewayBinding,
    ServingControlGatewayBindingV2,
    serving_gateway_binding,
)

from gpu_platform.adapters.lws_runtime import OWNER
from gpu_platform.adapters.user_lws_runtime import digest, isolated_network_policy, require


def policies(group, binding, *, gateway_name, client_name, dns_pod_labels):
    b = serving_gateway_binding(binding)
    ns = group["binding"]["namespace"]
    require(ns != b.namespace.name)
    leader = {OWNER: str(group["id"]), "gpu-platform.dev/role": "leader"}
    gateway = {GATEWAY_LABEL: str(b.gateway_id)}
    engine_policy = {
        "apiVersion": "networking.k8s.io/v1",
        "kind": "NetworkPolicy",
        "metadata": {"name": gateway_name, "namespace": ns},
        "spec": {
            "podSelector": {"matchLabels": leader},
            "policyTypes": ["Ingress"],
            "ingress": [
                {
                    "from": [
                        {
                            "namespaceSelector": {
                                "matchLabels": {"kubernetes.io/metadata.name": b.namespace.name}
                            },
                            "podSelector": {"matchLabels": gateway},
                        }
                    ],
                    "ports": [{"protocol": "TCP", "port": b.port}],
                }
            ],
        },
    }
    dns = isolated_network_policy(group, "unused", dns_pod_labels=dns_pod_labels)["spec"]["egress"][
        1
    ]
    client_policy: dict = {
        "apiVersion": "networking.k8s.io/v1",
        "kind": "NetworkPolicy",
        "metadata": {"name": client_name, "namespace": b.namespace.name},
        "spec": {
            "podSelector": {},
            "policyTypes": ["Ingress", "Egress"],
            "egress": [
                {
                    "to": [
                        {
                            "namespaceSelector": {
                                "matchLabels": {"kubernetes.io/metadata.name": ns}
                            },
                            "podSelector": {"matchLabels": leader},
                        }
                    ],
                    "ports": [{"protocol": "TCP", "port": b.port}],
                },
                dns,
            ],
        },
    }
    if isinstance(b, ServingControlGatewayBinding):
        c = b.control_plane

        def host(address):
            ip = ip_address(str(address))
            return {"ipBlock": {"cidr": f"{ip}/{ip.max_prefixlen}"}}

        sources = [host(c.frontend_address)]
        peer = getattr(c, "controller_peer", None)
        if isinstance(b, ServingControlGatewayBindingV2) and peer:
            require(str(peer.deployment_id) == str(group.get("deployment_id")))
            require(str(peer.scope_id) == str(group["binding"].get("scope_id")))
            require(peer.namespace.name not in (ns, b.namespace.name))
            sources.append(peer.network_peer())
        client_policy["spec"]["ingress"] = [
            {
                "from": sources,
                "ports": [{"protocol": "TCP", "port": c.listen_port}],
            }
        ]
        client_policy["spec"]["egress"].extend(
            [
                {"to": [host(p.address)], "ports": [{"protocol": "TCP", "port": p.port}]}
                for p in (c.database, c.kubernetes)
            ]
        )
        if isinstance(b, ServingControlGatewayBindingV2):
            p = b.control_plane.identity
            client_policy["spec"]["egress"].append(
                {"to": [host(p.address)], "ports": [{"protocol": "TCP", "port": p.port}]}
            )
    return engine_policy, client_policy


def check_gateway(get, group):
    b = serving_gateway_binding(group["binding"]["user_gateway"])
    ns = group["binding"]["namespace"]
    require(b.namespace.name != ns)

    def pinned(path, ref, kind, namespace=None):
        obj = get(path)
        meta = obj["metadata"]
        require(
            obj.get("apiVersion", "v1") == "v1"
            and obj.get("kind", kind) == kind
            and meta.get("name") == ref.name
            and meta.get("uid") == str(ref.uid)
            and not meta.get("deletionTimestamp")
            and (namespace is None or meta.get("namespace") == namespace)
        )
        return obj

    base = "/api/v1/namespaces/" + b.namespace.name
    if isinstance(b, ServingControlGatewayBindingV2) and b.control_plane.controller_peer:
        peer = b.control_plane.controller_peer
        require(str(peer.deployment_id) == str(group.get("deployment_id")))
        require(str(peer.scope_id) == str(group["binding"].get("scope_id")))
        require(peer.namespace.name not in (ns, b.namespace.name))
        controller_ns = pinned(
            "/api/v1/namespaces/" + peer.namespace.name, peer.namespace, "Namespace"
        )
        require(controller_ns.get("status", {}).get("phase") == "Active")
    gateway_ns = pinned(base, b.namespace, "Namespace")
    require(
        gateway_ns.get("status", {}).get("phase") == "Active"
        and gateway_ns["metadata"].get("labels", {}).get("kubernetes.io/metadata.name")
        == b.namespace.name
    )
    sa = pinned(
        base + "/serviceaccounts/" + b.service_account.name,
        b.service_account,
        "ServiceAccount",
        b.namespace.name,
    )
    require(sa.get("automountServiceAccountToken") is False and not sa.get("imagePullSecrets"))
    from gpu_platform.adapters.serving_graph import ServingGraphReader

    reader = ServingGraphReader(SimpleNamespace(get=get))
    pods = reader.listing(base + "/pods", "v1", "Pod")
    selected = [
        p for p in pods if p["metadata"].get("labels", {}).get(GATEWAY_LABEL) == str(b.gateway_id)
    ]
    require(len(selected) == 1)
    pod = selected[0]
    meta, spec, status = pod["metadata"], pod["spec"], pod.get("status", {})
    require(
        meta.get("name") == b.pod.name
        and meta.get("uid") == str(b.pod.uid)
        and meta.get("namespace") == b.namespace.name
        and not meta.get("deletionTimestamp")
        and digest(spec) == b.pod_spec_sha256
        and spec.get("serviceAccountName") == b.service_account.name
        and spec.get("automountServiceAccountToken") is False
        and not any(
            spec.get(k)
            for k in ("hostNetwork", "hostPID", "hostIPC", "initContainers", "ephemeralContainers")
        )
        and status.get("phase") == "Running"
        and len(spec.get("containers", [])) == 1
        and len(status.get("containerStatuses", [])) == 1
    )
    container = status["containerStatuses"][0]
    require(
        container.get("ready") is True
        and type(container.get("restartCount")) is int
        and container["restartCount"] == 0
    )
    secret = pinned(
        "/api/v1/namespaces/" + ns + "/secrets/" + b.tls_secret.name, b.tls_secret, "Secret", ns
    )
    require(
        secret["metadata"].get("resourceVersion") == b.tls_resource_version
        and secret.get("immutable") is True
        and secret.get("type") == "kubernetes.io/tls"
        and set(secret.get("data", {})) == {"tls.crt", "tls.key", "ca.crt"}
    )
    ca = base64.b64decode(secret["data"]["ca.crt"], validate=True)
    require(0 < len(ca) <= 65536 and hashlib.sha256(ca).hexdigest() == b.ca_sha256)
    if isinstance(b, ServingControlGatewayBinding):
        c = b.control_plane
        api_secret = pinned(
            base + "/secrets/" + c.tls_secret.name, c.tls_secret, "Secret", b.namespace.name
        )
        require(
            api_secret["metadata"].get("resourceVersion") == c.tls_resource_version
            and api_secret.get("immutable") is True
            and api_secret.get("type") == "kubernetes.io/tls"
            and set(api_secret.get("data", {})) == {"tls.crt", "tls.key", "ca.crt"}
        )
        api_ca = base64.b64decode(api_secret["data"]["ca.crt"], validate=True)
        require(0 < len(api_ca) <= 65536 and hashlib.sha256(api_ca).hexdigest() == c.ca_sha256)
    return b


def check_policy_list(value, expected):
    require(
        value.get("apiVersion") == "networking.k8s.io/v1"
        and value.get("kind") == "NetworkPolicyList"
        and not value.get("metadata", {}).get("continue")
        and value.get("metadata", {}).get("remainingItemCount", 0) == 0
        and isinstance(value.get("items"), list)
        and len(value["items"]) == len(expected),
        "UserServingNetworkChanged",
    )
    actual = {o["metadata"]["name"]: o for o in value["items"]}
    require(len(actual) == len(expected), "UserServingNetworkChanged")
    for ref, body in expected:
        obj = actual.get(ref.name, {})
        meta = obj.get("metadata", {})
        spec = copy.deepcopy(obj.get("spec"))
        if isinstance(spec, dict) and body["spec"].get("policyTypes") == ["Ingress", "Egress"]:
            for field in ("ingress", "egress"):
                if body["spec"].get(field) == [] and field not in spec:
                    spec[field] = []
        require(
            meta.get("uid") == str(ref.uid)
            and not meta.get("deletionTimestamp")
            and all(meta.get(k) == v for k, v in body["metadata"].items())
            and obj.get("apiVersion", body["apiVersion"]) == body["apiVersion"]
            and obj.get("kind", body["kind"]) == body["kind"]
            and spec == body["spec"],
            "UserServingNetworkChanged",
        )
