"""Current NRI canary scope from pinned TLS Kubernetes identity, never authority."""

import re
from urllib.parse import urlsplit

from gpu_platform_evidence.observation import check, registration

from gpu_platform_agent.kubernetes_http import KubernetesHTTPS
from gpu_platform_agent.nri_canary import current_boot_id

S1_NODE = "workstation1"
S1_PRINCIPAL = "system:serviceaccount:gpu-platform-source-system1:boundary-observer1"


class SourceIdentity:
    """Three bounded identity requests; no workload reads, writes, or socket access."""

    def __init__(self, api, node_name, principal, *, boot_reader=current_boot_id):
        check(
            node_name == S1_NODE and principal == S1_PRINCIPAL,
            "InvalidSourceIdentityConfig",
        )
        self.api, self.node_name, self.principal = api, node_name, principal
        self.boot_reader = boot_reader

    @classmethod
    def connect(cls, config):
        check(
            type(config) is dict
            and set(config)
            == {"server", "ca_file", "ca_sha256", "token_file", "node_name", "principal"},
            "InvalidSourceIdentityConfig",
        )
        endpoint = urlsplit(config["server"])
        check(
            endpoint.scheme == "https"
            and bool(endpoint.hostname)
            and endpoint.path in ("", "/")
            and not any((endpoint.username, endpoint.password, endpoint.query, endpoint.fragment)),
            "InvalidSourceIdentityConfig",
        )
        check(
            isinstance(config["ca_sha256"], str)
            and re.fullmatch(r"[a-f0-9]{64}", config["ca_sha256"]) is not None,
            "InvalidSourceIdentityConfig",
        )
        return cls(KubernetesHTTPS(config), config["node_name"], config["principal"])

    def verify(self, registered):
        registration(registered)
        scope = registered["registration"]["scope"]
        boot_before = self.boot_reader()
        who = self.api.request(
            "POST",
            "/apis/authentication.k8s.io/v1/selfsubjectreviews",
            {"apiVersion": "authentication.k8s.io/v1", "kind": "SelfSubjectReview"},
        )
        cluster = self.api.request("GET", "/api/v1/namespaces/kube-system")
        node = self.api.request("GET", "/api/v1/nodes/" + self.node_name)
        boot_after = self.boot_reader()
        try:
            check(
                who["status"]["userInfo"]["username"] == self.principal,
                "SourcePrincipalChanged",
            )
            check(
                cluster["metadata"]["uid"] == scope["cluster_uid"]
                and cluster["metadata"].get("deletionTimestamp") is None,
                "SourceClusterChanged",
            )
            check(
                node["metadata"]["name"] == self.node_name
                and node["metadata"]["uid"] == scope["node_uid"]
                and node["metadata"].get("deletionTimestamp") is None,
                "SourceNodeChanged",
            )
            check(
                boot_before
                == boot_after
                == scope["boot_id"]
                == node["status"]["nodeInfo"]["bootID"],
                "SourceBootChanged",
            )
            check(
                node["spec"].get("unschedulable") is not True
                and any(
                    value["type"] == "Ready" and value["status"] == "True"
                    for value in node["status"]["conditions"]
                ),
                "SourceNodeNotReady",
            )
            check(
                node["status"]["nodeInfo"]["containerRuntimeVersion"].startswith(
                    registered["runtime_name"] + "://"
                ),
                "SourceRuntimeChanged",
            )
        except (KeyError, TypeError, AttributeError) as error:
            raise ValueError("InvalidSourceIdentityResponse") from error
        return {
            "principal": self.principal,
            "cluster_uid": scope["cluster_uid"],
            "node_uid": scope["node_uid"],
            "boot_id": scope["boot_id"],
            "node_name": self.node_name,
        }
