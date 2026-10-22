"""Dedicated central LWS reader using the existing bounded, fixed-TLS transport."""

import hashlib
import json
import re
from dataclasses import asdict, dataclass, field
from uuid import UUID

from gpu_platform.adapters.lws import name
from gpu_platform.adapters.object_provider import KubernetesObjectProvider, fixed_server
from gpu_platform.domain.serving_execution import group_name

CONTRACT = "restricted-serving-reader-v1"
GROUP = "leaderworkerset.x-k8s.io"
ACCOUNT = "access-serving-reader"


@dataclass(frozen=True)
class ServingBinding:
    project_id: str
    serving_group_id: str
    serving_lws_uid: str
    cluster_uid: str
    namespace: str
    namespace_uid: str

    @classmethod
    def load(cls, data):
        fields = set(cls.__dataclass_fields__)
        if not isinstance(data, dict) or set(data) != fields:
            raise ValueError("exact central serving reader binding required")
        for key in fields - {"namespace"}:
            if not isinstance(data[key], str) or str(UUID(data[key])) != data[key]:
                raise ValueError("canonical serving UID required")
        if not isinstance(data["namespace"], str):
            raise ValueError("serving namespace required")
        name(data["namespace"])
        if data["namespace"] in {"default", "kube-system", "kube-public", "kube-node-lease"}:
            raise ValueError("reserved namespace cannot be a serving reader target")
        return cls(**data)


@dataclass(frozen=True)
class ServingProviderConfig:
    id: UUID
    epoch: UUID
    binding: ServingBinding
    server: str
    ca_sha256: str
    service_account_uid: UUID
    ca_file: str = field(repr=False)
    token_file: str = field(repr=False)
    contract: str = CONTRACT


def permissions(binding):
    ns = binding.namespace
    named = dict(
        group=GROUP,
        resource="leaderworkersets",
        namespace=ns,
        name=group_name(UUID(binding.serving_group_id)),
    )
    checks = [
        (dict(group="", resource="namespaces", verb="get", name=n), True)
        for n in ("kube-system", ns)
    ]
    checks += [(named | dict(verb="get"), True)]
    checks += [
        (dict(group=g, resource=r, verb="list", namespace=ns), True)
        for g, r in (("apps", "statefulsets"), ("", "pods"))
    ]
    checks += [
        (named | dict(name="gp-unbound-" + UUID(binding.serving_group_id).hex, verb="get"), False)
    ]
    checks += [(named | dict(namespace="default", verb="get"), False)]
    for g, r, v, sub in (
        ("", "secrets", "get", None),
        ("", "secrets", "list", None),
        ("", "configmaps", "get", None),
        ("", "pods", "get", "log"),
        ("", "pods", "create", "exec"),
        ("", "pods", "patch", "ephemeralcontainers"),
        ("", "serviceaccounts", "create", "token"),
        ("rbac.authorization.k8s.io", "roles", "create", None),
        ("rbac.authorization.k8s.io", "rolebindings", "create", None),
        ("batch", "jobs", "list", None),
        *[
            (g, r, v, None)
            for g, r in (("", "pods"), ("apps", "statefulsets"), (GROUP, "leaderworkersets"))
            for v in ("create", "patch", "delete", "watch")
        ],
        (GROUP, "leaderworkersets", "list", None),
    ):
        attrs = dict(group=g, resource=r, verb=v, namespace=ns)
        if sub:
            attrs["subresource"] = sub
        checks.append((attrs, False))
    checks += [
        (dict(group="", resource=r, verb="list"), False) for r in ("nodes", "namespaces", "pods")
    ]
    checks += [(dict(group="", resource="pods", verb="list", namespace="default"), False)]
    return checks


class ServingObjectProvider(KubernetesObjectProvider):
    @classmethod
    def load(cls, data):
        fields = set(ServingBinding.__dataclass_fields__)
        other = {
            "id",
            "epoch",
            "server",
            "ca_sha256",
            "service_account_uid",
            "ca_file",
            "token_file",
            "contract",
        }
        if set(data) != fields | other or data["contract"] != CONTRACT:
            raise ValueError("exact central serving reader configuration required")
        for k in {"id", "epoch", "service_account_uid"}:
            if str(UUID(data[k])) != data[k]:
                raise ValueError("canonical serving UID required")
        binding = ServingBinding.load({k: data[k] for k in fields})
        if not re.fullmatch(r"[a-f0-9]{64}", data["ca_sha256"]):
            raise ValueError("invalid serving CA fingerprint")
        return cls(
            ServingProviderConfig(
                UUID(data["id"]),
                UUID(data["epoch"]),
                binding,
                fixed_server(data["server"]),
                data["ca_sha256"],
                UUID(data["service_account_uid"]),
                data["ca_file"],
                data["token_file"],
            )
        )

    def __init__(self, config):
        super().__init__(config)
        ns = config.binding.namespace
        self.paths = frozenset(
            (
                "/api/v1/namespaces/kube-system",
                f"/api/v1/namespaces/{ns}",
                f"/apis/{GROUP}/v1/namespaces/{ns}/leaderworkersets/{group_name(UUID(config.binding.serving_group_id))}",
                f"/apis/apps/v1/namespaces/{ns}/statefulsets?limit=128",
                f"/api/v1/namespaces/{ns}/pods?limit=128",
            )
        )

    def descriptor(self):
        c = self.config
        body = asdict(c.binding) | dict(
            id=str(c.id),
            epoch=str(c.epoch),
            agent_id=None,
            source_id=None,
            server=c.server,
            ca_sha256=c.ca_sha256,
            service_account_uid=str(c.service_account_uid),
            service_account_name=ACCOUNT,
            token_sha256=self._token_hash,
            contract=CONTRACT,
        )
        body["config_hash"] = hashlib.sha256(
            json.dumps(body, sort_keys=True, separators=(",", ":")).encode()
        ).hexdigest()
        return body

    @property
    def account_name(self):
        return ACCOUNT

    def permission_checks(self):
        return permissions(self.config.binding)


def rbac(binding):
    """Five uninstalled resources; proposal only, existing grants require current review."""
    binding = ServingBinding.load(asdict(binding))
    ns = binding.namespace
    name = "gp-access-reader-" + UUID(binding.serving_group_id).hex
    rules = [
        dict(
            apiGroups=[GROUP],
            resources=["leaderworkersets"],
            resourceNames=[group_name(UUID(binding.serving_group_id))],
            verbs=["get"],
        ),
        dict(apiGroups=["apps"], resources=["statefulsets"], verbs=["list"]),
        dict(apiGroups=[""], resources=["pods"], verbs=["list"]),
    ]
    resources = [
        dict(
            apiVersion="v1",
            kind="ServiceAccount",
            metadata=dict(name=ACCOUNT, namespace=ns),
            automountServiceAccountToken=False,
        )
    ]
    for kind, namespaced, grants in (
        ("Role", True, rules),
        (
            "ClusterRole",
            False,
            [
                dict(
                    apiGroups=[""],
                    resources=["namespaces"],
                    resourceNames=["kube-system", ns],
                    verbs=["get"],
                )
            ],
        ),
    ):
        meta = dict(name=name, **(dict(namespace=ns) if namespaced else {}))
        resources.append(
            dict(apiVersion="rbac.authorization.k8s.io/v1", kind=kind, metadata=meta, rules=grants)
        )
        resources.append(
            dict(
                apiVersion="rbac.authorization.k8s.io/v1",
                kind=kind + "Binding",
                metadata=meta,
                subjects=[dict(kind="ServiceAccount", name=ACCOUNT, namespace=ns)],
                roleRef=dict(apiGroup="rbac.authorization.k8s.io", kind=kind, name=name),
            )
        )
    return dict(apiVersion="v1", kind="List", items=resources)
