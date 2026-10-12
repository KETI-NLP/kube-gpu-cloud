"""Current NRI canary scope from pinned TLS Kubernetes identity, never authority."""

import re
from urllib.parse import urlsplit
from uuid import UUID

from gpu_platform_evidence.observation import check, registration

from gpu_platform_agent.kubernetes_http import KubernetesHTTPS
from gpu_platform_agent.nri_canary import current_boot_id

NODE_NAME = r"[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?"
SOURCE_PRINCIPAL = rf"system:serviceaccount:{NODE_NAME}:boundary-observer1"
NODE_SOURCE_PRINCIPAL = rf"system:serviceaccount:{NODE_NAME}:boundary-observer-[a-f0-9]{{32}}"
LEGACY_IDENTITY = "shared-observer-v1"
NODE_SCOPED_IDENTITY = "node-observer-v2"


class SourceIdentity:
    """Three bounded identity requests; no workload reads, writes, or socket access."""

    def __init__(
        self,
        api,
        node_name,
        principal,
        *,
        boot_reader=current_boot_id,
        identity_profile=LEGACY_IDENTITY,
    ):
        check(
            type(identity_profile) is str
            and identity_profile in {LEGACY_IDENTITY, NODE_SCOPED_IDENTITY},
            "InvalidSourceIdentityConfig",
        )
        pattern = SOURCE_PRINCIPAL if identity_profile == LEGACY_IDENTITY else NODE_SOURCE_PRINCIPAL
        check(
            type(node_name) is str
            and re.fullmatch(NODE_NAME, node_name) is not None
            and type(principal) is str
            and re.fullmatch(pattern, principal) is not None,
            "InvalidSourceIdentityConfig",
        )
        self.api, self.node_name, self.principal = api, node_name, principal
        self.boot_reader = boot_reader
        self.identity_profile = identity_profile

    @classmethod
    def connect(cls, config):
        check(
            type(config) is dict
            and set(config)
            in (
                {"server", "ca_file", "ca_sha256", "token_file", "node_name", "principal"},
                {
                    "server",
                    "ca_file",
                    "ca_sha256",
                    "token_file",
                    "node_name",
                    "principal",
                    "identity_profile",
                },
            ),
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
        # Validate the explicit profile/principal BEFORE constructing TLS transport.
        value = cls(
            None,
            config["node_name"],
            config["principal"],
            identity_profile=config.get("identity_profile", LEGACY_IDENTITY),
        )
        value.api = KubernetesHTTPS(config)
        return value

    def verify(self, registered):
        registration(registered)
        scope = registered["registration"]["scope"]
        if self.identity_profile == NODE_SCOPED_IDENTITY:
            check(
                self.principal.rsplit(":", 1)[1]
                == "boundary-observer-" + UUID(scope["node_uid"]).hex
                and registered["registration"]["principal"] == self.principal,
                "SourcePrincipalNodeChanged",
            )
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
                (
                    not registered["registration"]["principal"].startswith("system:serviceaccount:")
                    or registered["registration"]["principal"] == self.principal
                )
                and who["status"]["userInfo"]["username"] == self.principal,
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
