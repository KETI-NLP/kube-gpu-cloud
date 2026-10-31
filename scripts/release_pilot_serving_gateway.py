"""Phased gateway extension of an existing pilot, using its create-only journal.

No database creation/migration, allocation/fence, release or accounting authority.
Immutable role inputs precede Pods; immutable UID-bound configuration follows.
"""

import argparse
import base64
import copy
import hashlib
import json
import os
import sys
from pathlib import Path
from uuid import UUID

if __package__ in (None, ""):
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from gpu_platform_contracts.serving_gateway import (  # noqa: E402
    GATEWAY_LABEL,
    ControlTLSPeer,
    IdentityTLSPeer,
    ServingControlGatewayBindingV2,
)
from gpu_platform_evidence import canonical, digest  # noqa: E402
from psycopg.conninfo import conninfo_to_dict, make_conninfo  # noqa: E402

from scripts import install_release_pilot_bundle as install  # noqa: E402
from scripts.exact_artifact_files import read_private  # noqa: E402
from scripts.pilot_serving_gateway_process import CONTRACT as STARTUP  # noqa: E402
from scripts.pilot_serving_gateway_process import files
from scripts.probe_nri_s1_pilot_target import _private_regular, _target  # noqa: E402
from scripts.release_pilot_kubernetes_bundle import (  # noqa: E402
    _b64,
    _product_pod_spec,
    _write_new,
)
from scripts.render_release_pilot_route_rbac import name  # noqa: E402
from scripts.verify_nri_s1_node_import import _access  # noqa: E402

CONTRACT = "gpu-platform-pilot-serving-gateway-bundle/v1"
RUNTIME = "/runtime/private"
CONTROL_LABEL = "gpu-platform.dev/gateway-control"
RESOURCES = {
    **install.RESOURCES,
    "Node": "nodes",
    "ResourceQuota": "resourcequotas",
    "Role": "roles",
    "RoleBinding": "rolebindings",
    "ClusterRole": "clusterroles",
    "ClusterRoleBinding": "clusterrolebindings",
}


def require(value):
    if not value:
        raise ValueError("PilotGatewayBundleRejected")


def read(path):
    return install.unique_json(read_private(Path(path), maximum=16 * 1048576))


def write(path, value):
    _write_new(Path(path), canonical(value) + b"\n", 0o600)


def metadata(plan, resource_name, namespace=None, **labels):
    return {
        "name": name(resource_name),
        **({"namespace": namespace} if namespace else {}),
        "labels": {
            "app.kubernetes.io/name": "gpu-platform",
            CONTROL_LABEL: plan["gateway_id"],
            **labels,
        },
    }


def object_(plan, api, kind, resource_name, namespace=None, **values):
    return {
        "apiVersion": api,
        "kind": kind,
        "metadata": metadata(plan, resource_name, namespace),
        **values,
    }


def names(plan):
    suffix = UUID(plan["gateway_id"]).hex[:12]
    return {
        "api-input": "gateway-api-input-" + suffix,
        "worker-input": "gateway-worker-input-" + suffix,
        "api-config": "gateway-api-config-" + suffix,
        "worker-config": "gateway-worker-config-" + suffix,
        "startup": "gateway-startup-" + suffix,
        "tls": "gateway-tls-" + suffix,
        "engine-tls": "gateway-engine-tls-" + suffix,
        "policy": "gateway-client",
        "peer-db": "allow-gateway-db-" + suffix,
        "peer-idp": "allow-gateway-idp-" + suffix,
        "reads": "gateway-read-" + suffix,
        "engine-reads": "gateway-engine-read-" + suffix,
    }


def validate(plan):
    require(
        set(plan)
        == {
            "contract",
            "cluster_uid",
            "gateway_id",
            "namespace",
            "product_namespace",
            "execution_namespace",
            "node",
            "image",
            "frontend_address",
            "node_port",
            "database",
            "kubernetes",
            "identity",
            "dns",
            "database_selector",
            "identity_selector",
            "peer_pods",
            "pins",
        }
    )
    require(plan["contract"] == CONTRACT)
    for value in (
        plan["cluster_uid"],
        plan["gateway_id"],
        plan["product_namespace"]["uid"],
        plan["execution_namespace"]["uid"],
        plan["node"]["uid"],
    ):
        require(str(UUID(value)) == value)
    namespace = name(plan["namespace"])
    require(
        namespace.startswith("gpu-platform-")
        and namespace
        not in {plan["product_namespace"]["name"], plan["execution_namespace"]["name"]}
    )
    require(type(plan["node_port"]) is int and 30000 <= plan["node_port"] <= 32767)
    ControlTLSPeer.model_validate(plan["database"])
    ControlTLSPeer.model_validate(plan["kubernetes"])
    IdentityTLSPeer.model_validate(plan["identity"])
    require(str(plan["kubernetes"]["address"]) == str(plan["kubernetes"]["server_name"]))
    IdentityTLSPeer.model_validate({**plan["identity"], "address": plan["frontend_address"]})
    require(
        plan["image"]["reference"].startswith("gpu-platform-pilot-runtime:local-")
        and len(plan["image"]["config_id"]) == 71
        and plan["image"]["config_id"].startswith("sha256:")
    )
    require(type(plan["pins"]) is list and plan["pins"])
    for pin in plan["pins"]:
        require(
            set(pin) == {"key", "uid"}
            and len(pin["key"]) == 3
            and pin["key"][0] in {"Namespace", "Service", "ConfigMap", "Node"}
        )
        require(str(UUID(pin["uid"])) == pin["uid"])
    require(set(plan["peer_pods"]) == {"database", "identity"})
    for peer in ("database", "identity"):
        pod = plan["peer_pods"][peer]
        require(set(pod) == {"name", "uid"} and str(UUID(pod["uid"])) == pod["uid"])
        name(pod["name"])
        selector = plan[peer + "_selector"]
        require(type(selector) is dict and selector and all(selector.values()))
    require(set(plan["dns"]) == {"address", "pod_labels", "service"})
    require(plan["dns"]["pod_labels"])
    require(str(UUID(plan["dns"]["service"]["uid"])) == plan["dns"]["service"]["uid"])
    name(plan["dns"]["service"]["name"])
    return plan


def host(address):
    from ipaddress import ip_address

    ip = ip_address(address)
    return {"ipBlock": {"cidr": f"{ip}/{ip.max_prefixlen}"}}


def bootstrap_policy(plan):
    egress = [
        {
            "to": [
                host(plan["dns"]["address"]),
                {
                    "namespaceSelector": {
                        "matchLabels": {"kubernetes.io/metadata.name": "kube-system"}
                    },
                    "podSelector": {"matchLabels": plan["dns"]["pod_labels"]},
                },
            ],
            "ports": [{"protocol": p, "port": 53} for p in ("UDP", "TCP")],
        }
    ]
    for key in ("database", "kubernetes", "identity"):
        peer = plan[key]
        egress.append(
            {"to": [host(peer["address"])], "ports": [{"protocol": "TCP", "port": peer["port"]}]}
        )
    return object_(
        plan,
        "networking.k8s.io/v1",
        "NetworkPolicy",
        names(plan)["policy"],
        plan["namespace"],
        spec={
            "podSelector": {},
            "policyTypes": ["Ingress", "Egress"],
            "ingress": [
                {
                    "from": [host(plan["frontend_address"])],
                    "ports": [{"protocol": "TCP", "port": 8443}],
                }
            ],
            "egress": egress,
        },
    )


def process(plan, role):
    ns, chosen = plan["namespace"], names(plan)
    api = role == "api"
    key = "api" if api else "worker"
    image = plan["image"]["reference"]
    spec = _product_pod_spec(
        image,
        chosen[key + "-input"],
        ["gpu-platform-server", role],
        restart="Always",
        route_identity="gpu-platform-route",
        database_role=role,
    )
    del spec["initContainers"]
    spec["nodeName"] = plan["node"]["name"]
    selected = sorted(files(role) - {"config.json"})
    spec["volumes"][0] = {
        "name": "private-inputs",
        "projected": {
            "defaultMode": 0o440,
            "sources": [
                {
                    "secret": {
                        "name": chosen[key + "-input"],
                        "items": [{"key": f, "path": f} for f in selected],
                    }
                },
                {
                    "secret": {
                        "name": chosen[key + "-config"],
                        "optional": True,
                        "items": [
                            {"key": f, "path": f} for f in ("config.json", "gateway-startup.json")
                        ],
                    }
                },
            ],
        },
    }
    spec["volumes"].append(
        {"name": "startup", "configMap": {"name": chosen["startup"], "defaultMode": 0o444}}
    )
    # Exactly one container; refresh and normal child supervision happen inside it.
    container = spec["containers"][0]
    spec["containers"] = [container]
    container["command"] = ["/usr/local/bin/python", "-I", "-B", "/bootstrap/startup.py", role]
    container["volumeMounts"] = [
        {"name": "private-inputs", "mountPath": "/input", "readOnly": True},
        {"name": "runtime", "mountPath": "/runtime"},
        {"name": "projected-route-token", "mountPath": "/projected", "readOnly": True},
        {"name": "startup", "mountPath": "/bootstrap", "readOnly": True},
    ]
    container["env"] = [{"name": "PYTHONDONTWRITEBYTECODE", "value": "1"}] + [
        {"name": key, "valueFrom": {"fieldRef": {"fieldPath": path}}}
        for key, path in (
            ("POD_UID", "metadata.uid"),
            ("POD_NAME", "metadata.name"),
            ("POD_NAMESPACE", "metadata.namespace"),
        )
    ]
    if api:
        container["ports"] = [{"name": "https", "containerPort": 8443}]
        container["readinessProbe"] = {
            "httpGet": {"path": "/health/ready", "port": 8443, "scheme": "HTTPS"},
            "periodSeconds": 2,
        }
    labels = metadata(plan, "unused")["labels"]
    labels["app.kubernetes.io/component"] = "gateway-" + key
    if api:
        labels[GATEWAY_LABEL] = plan["gateway_id"]
    return object_(
        plan,
        "apps/v1",
        "Deployment",
        "gpu-platform-" + role,
        ns,
        spec={
            "replicas": 1,
            "selector": {
                "matchLabels": {
                    CONTROL_LABEL: plan["gateway_id"],
                    "app.kubernetes.io/component": "gateway-" + key,
                }
            },
            "template": {"metadata": {"labels": labels}, "spec": spec},
        },
    )


def tls_secret(plan, resource_name, namespace, material):
    require(set(material) == {"tls.crt", "tls.key", "ca.crt"})
    return object_(
        plan,
        "v1",
        "Secret",
        resource_name,
        namespace,
        immutable=True,
        type="kubernetes.io/tls",
        data={k: _b64(v) for k, v in material.items()},
    )


def network_policy_read_rule():
    """Required by the existing exact gateway policy-set verifier, not writes."""
    return {
        "apiGroups": ["networking.k8s.io"],
        "resources": ["networkpolicies"],
        "verbs": ["get", "list"],
    }


def network_policy_reads(plan):
    """Additive current-pilot upgrade; preserve original Role/install history.

    Same gateway namespace and route service account only. Existing create-only
    Installer supplies actual UID/replay/cleanup custody; these bodies are not
    permissions, an execution receipt, or authority to adopt another install.
    """
    validate(plan)
    resource_name = "gateway-policy-reads-" + UUID(plan["gateway_id"]).hex[:12]
    namespace = plan["namespace"]
    return [
        object_(
            plan,
            "rbac.authorization.k8s.io/v1",
            "Role",
            resource_name,
            namespace,
            rules=[network_policy_read_rule()],
        ),
        object_(
            plan,
            "rbac.authorization.k8s.io/v1",
            "RoleBinding",
            resource_name,
            namespace,
            subjects=[
                {"kind": "ServiceAccount", "name": "gpu-platform-route", "namespace": namespace}
            ],
            roleRef={
                "apiGroup": "rbac.authorization.k8s.io",
                "kind": "Role",
                "name": resource_name,
            },
        ),
    ]


def initial(plan, role_inputs, api_tls, engine_tls, startup_source):
    validate(plan)
    ns, chosen = plan["namespace"], names(plan)
    require(set(role_inputs) == {"api", "user-serving-worker"})
    objects = [
        object_(
            plan,
            "v1",
            "Namespace",
            ns,
            **{
                "metadata": {
                    **metadata(plan, ns),
                    "labels": {
                        **metadata(plan, ns)["labels"],
                        "pod-security.kubernetes.io/enforce": "restricted",
                    },
                }
            },
        )
    ]
    objects += [
        object_(
            plan,
            "v1",
            "ServiceAccount",
            "gpu-platform-route",
            ns,
            automountServiceAccountToken=False,
        ),
        object_(
            plan,
            "v1",
            "ResourceQuota",
            "gateway-budget",
            ns,
            spec={
                "hard": {
                    "requests.cpu": "2",
                    "limits.cpu": "2",
                    "requests.memory": "2Gi",
                    "limits.memory": "2Gi",
                    "requests.nvidia.com/gpu": "0",
                    "pods": "2",
                }
            },
        ),
        object_(
            plan,
            "v1",
            "ConfigMap",
            chosen["startup"],
            ns,
            immutable=True,
            data={"startup.py": startup_source},
        ),
        tls_secret(plan, chosen["tls"], ns, api_tls),
        tls_secret(plan, chosen["engine-tls"], plan["execution_namespace"]["name"], engine_tls),
        bootstrap_policy(plan),
        object_(
            plan,
            "v1",
            "Service",
            "gpu-platform-api",
            ns,
            spec={
                "type": "NodePort",
                "externalTrafficPolicy": "Local",
                "selector": {GATEWAY_LABEL: plan["gateway_id"]},
                "ports": [
                    {
                        "name": "https",
                        "port": 8443,
                        "targetPort": 8443,
                        "nodePort": plan["node_port"],
                    }
                ],
            },
        ),
    ]
    for role in ("api", "user-serving-worker"):
        values = role_inputs[role]
        require(set(values) == files(role) - {"config.json"})
        key = "api" if role == "api" else "worker"
        objects.append(
            object_(
                plan,
                "v1",
                "Secret",
                chosen[key + "-input"],
                ns,
                immutable=True,
                type="Opaque",
                data={k: _b64(v) for k, v in values.items()},
            )
        )
    for peer, selector, label in (
        ("database", plan["database_selector"], "peer-db"),
        ("identity", plan["identity_selector"], "peer-idp"),
    ):
        objects.append(
            object_(
                plan,
                "networking.k8s.io/v1",
                "NetworkPolicy",
                chosen[label],
                plan["product_namespace"]["name"],
                spec={
                    "podSelector": {"matchLabels": selector},
                    "policyTypes": ["Ingress"],
                    "ingress": [
                        {
                            "from": [
                                {
                                    "namespaceSelector": {
                                        "matchLabels": {"kubernetes.io/metadata.name": ns}
                                    },
                                    "podSelector": {
                                        "matchLabels": {CONTROL_LABEL: plan["gateway_id"]}
                                    },
                                }
                            ],
                            "ports": [{"protocol": "TCP", "port": plan[peer]["port"]}],
                        }
                    ],
                },
            )
        )
    subject = {"kind": "ServiceAccount", "name": "gpu-platform-route", "namespace": ns}
    for namespace, resource_name, rules in (
        (
            ns,
            chosen["reads"],
            [
                {"apiGroups": [""], "resources": ["pods"], "verbs": ["get", "list"]},
                network_policy_read_rule(),
                {
                    "apiGroups": [""],
                    "resources": ["serviceaccounts"],
                    "resourceNames": ["gpu-platform-route"],
                    "verbs": ["get"],
                },
                {
                    "apiGroups": [""],
                    "resources": ["secrets"],
                    "resourceNames": [chosen["tls"]],
                    "verbs": ["get"],
                },
            ],
        ),
        (
            plan["execution_namespace"]["name"],
            chosen["engine-reads"],
            [
                {
                    "apiGroups": [""],
                    "resources": ["secrets"],
                    "resourceNames": [chosen["engine-tls"]],
                    "verbs": ["get"],
                }
            ],
        ),
    ):
        objects += [
            object_(
                plan, "rbac.authorization.k8s.io/v1", "Role", resource_name, namespace, rules=rules
            ),
            object_(
                plan,
                "rbac.authorization.k8s.io/v1",
                "RoleBinding",
                resource_name,
                namespace,
                subjects=[subject],
                roleRef={
                    "apiGroup": "rbac.authorization.k8s.io",
                    "kind": "Role",
                    "name": resource_name,
                },
            ),
        ]
    # Start the UID-bound wait loops last, after permissions and network policy.
    objects += [process(plan, role) for role in ("api", "user-serving-worker")]
    return objects


def namespace_reads(plan):
    """GET only this gateway namespace; a namespaced Role cannot grant this read."""
    validate(plan)
    resource_name = "gateway-namespace-read-" + UUID(plan["gateway_id"]).hex[:12]
    return [
        object_(
            plan,
            "rbac.authorization.k8s.io/v1",
            "ClusterRole",
            resource_name,
            rules=[
                {
                    "apiGroups": [""],
                    "resources": ["namespaces"],
                    "resourceNames": [plan["namespace"]],
                    "verbs": ["get"],
                }
            ],
        ),
        object_(
            plan,
            "rbac.authorization.k8s.io/v1",
            "ClusterRoleBinding",
            resource_name,
            subjects=[
                {
                    "kind": "ServiceAccount",
                    "name": "gpu-platform-route",
                    "namespace": plan["namespace"],
                }
            ],
            roleRef={
                "apiGroup": "rbac.authorization.k8s.io",
                "kind": "ClusterRole",
                "name": resource_name,
            },
        ),
    ]


def shifted(value):
    if isinstance(value, dict):
        return {k: shifted(v) for k, v in value.items()}
    if isinstance(value, list):
        return [shifted(v) for v in value]
    return (
        RUNTIME + value[8:] if isinstance(value, str) and value.startswith("/runtime/") else value
    )


def prepare_inputs(original_data, release_raw, api_tls, engine_ca, plan):
    """Reuse original roles/issuer/cursor; only the gateway has no archive mount."""
    original = {k: base64.b64decode(v, validate=True) for k, v in original_data.items()}
    config = shifted(json.loads(original["config.json"]))
    config.pop("observation_archive", None)
    config["release"]["manifest_sha256"] = hashlib.sha256(release_raw).hexdigest()
    config["api_tls"].update(
        listen_host="0.0.0.0",
        listen_port=8443,
        certificate_sha256=hashlib.sha256(api_tls["tls.crt"]).hexdigest(),
    )
    config["oidc"]["connect_address"] = plan["identity"]["address"]
    catalog = {
        "contract": "user-serving-transports-v1",
        "clusters": [
            {
                "cluster_uid": plan["cluster_uid"],
                "server": f"https://{plan['kubernetes']['address']}:{plan['kubernetes']['port']}",
                "ca_file": RUNTIME + "/cluster-ca.pem",
                "ca_sha256": plan["kubernetes"]["ca_sha256"],
                "token_file": RUNTIME + "/route.token",
            }
        ],
        "engine_trust": [
            {
                "ca_sha256": hashlib.sha256(engine_ca).hexdigest(),
                "ca_file": RUNTIME + "/engine-ca.pem",
            }
        ],
    }
    all_files = {
        **original,
        "release.json": release_raw,
        "api.crt": api_tls["tls.crt"],
        "api.key": api_tls["tls.key"],
        "api-ca.pem": api_tls["ca.crt"],
        "engine-ca.pem": engine_ca,
        "serving-catalog.json": canonical(catalog),
    }
    roles = {}
    for role in ("api", "user-serving-worker"):
        values = {k: all_files[k] for k in files(role) - {"config.json"}}
        parsed = conninfo_to_dict(values[role + ".dsn"].decode())
        require(parsed["sslrootcert"] == "/runtime/db-ca.pem")
        values[role + ".dsn"] = make_conninfo(
            values[role + ".dsn"].decode(), sslrootcert=RUNTIME + "/db-ca.pem"
        ).encode()
        roles[role] = values
    return config, roles


def binding(plan, namespace, account, api_pod, api_tls, engine_tls):
    chosen = names(plan)
    require(namespace["metadata"]["name"] == plan["namespace"])
    value = {
        "contract": "user-serving-control-gateway-binding-v2",
        "gateway_id": plan["gateway_id"],
        "namespace": {"name": plan["namespace"], "uid": namespace["metadata"]["uid"]},
        "service_account": {"name": "gpu-platform-route", "uid": account["metadata"]["uid"]},
        "pod": {"name": api_pod["metadata"]["name"], "uid": api_pod["metadata"]["uid"]},
        "pod_spec_sha256": digest(api_pod["spec"]),
        "port": 8080,
        "tls_secret": {"name": chosen["engine-tls"], "uid": engine_tls["metadata"]["uid"]},
        "tls_resource_version": engine_tls["metadata"]["resourceVersion"],
        "tls_server_name": "user-engine." + plan["namespace"] + ".internal",
        "ca_sha256": hashlib.sha256(base64.b64decode(engine_tls["data"]["ca.crt"])).hexdigest(),
        "control_plane": {
            "contract": "user-serving-control-plane-v2",
            "frontend_address": plan["frontend_address"],
            "listen_port": 8443,
            "server_name": "gpu-platform-api." + plan["namespace"] + ".svc.cluster.local",
            "ca_sha256": hashlib.sha256(base64.b64decode(api_tls["data"]["ca.crt"])).hexdigest(),
            "tls_secret": {"name": chosen["tls"], "uid": api_tls["metadata"]["uid"]},
            "tls_resource_version": api_tls["metadata"]["resourceVersion"],
            **{k: plan[k] for k in ("database", "kubernetes", "identity")},
        },
    }
    return ServingControlGatewayBindingV2.model_validate(value).model_dump(mode="json")


def activate(plan, config, role_inputs, selected_binding, pods):
    result = []
    config = copy.deepcopy(config)
    config["serving_control_gateway"] = {
        "binding": selected_binding,
        "ca_file": RUNTIME + "/api-ca.pem",
    }
    for role in ("api", "user-serving-worker"):
        pod = pods[role]
        values = {**role_inputs[role], "config.json": canonical(config)}
        manifest = {
            "contract": STARTUP,
            "role": role,
            "pod_name": pod["metadata"]["name"],
            "pod_uid": pod["metadata"]["uid"],
            "namespace": plan["namespace"],
            "files": {k: hashlib.sha256(v).hexdigest() for k, v in values.items()},
        }
        key = "api" if role == "api" else "worker"
        result.append(
            object_(
                plan,
                "v1",
                "Secret",
                names(plan)[key + "-config"],
                plan["namespace"],
                immutable=True,
                type="Opaque",
                data={
                    "config.json": _b64(values["config.json"]),
                    "gateway-startup.json": _b64(canonical(manifest)),
                },
            )
        )
    return result


class Remote(install.Kubernetes):
    def __init__(self, *args, plan, allowed, **kwargs):
        self.plan, self.allowed = plan, {tuple(k) for k in allowed}
        super().__init__(*args, **kwargs)

    def get(self, key):
        kind, namespace, resource_name = key
        return self.call(
            [
                "get",
                RESOURCES[kind],
                resource_name,
                *(["-n", namespace] if namespace else []),
                "--ignore-not-found",
                "-o",
                "json",
            ]
        )

    def authorize(self, key):
        require(tuple(key) in self.allowed)
        _access(
            self.fd,
            self.target,
            __import__("subprocess").run,
            verb="create",
            resource=RESOURCES[key[0]],
            namespace=key[1] or self.namespace,
            expected_subject=self.subject,
        )

    def guard(self, events):
        super().guard(events)
        for pin in self.plan["pins"]:
            current = self.get(pin["key"])
            require(
                current
                and current["metadata"]["uid"] == pin["uid"]
                and not current["metadata"].get("deletionTimestamp")
            )
        node = self.get(["Node", "", self.plan["node"]["name"]])
        require(
            node["metadata"]["uid"] == self.plan["node"]["uid"]
            and node["status"]["nodeInfo"]["bootID"] == self.plan["node"]["boot_id"]
        )
        for peer in ("database", "identity"):
            expected = self.plan["peer_pods"][peer]
            pod = self.call(
                [
                    "get",
                    "pod",
                    expected["name"],
                    "-n",
                    self.plan["product_namespace"]["name"],
                    "-o",
                    "json",
                ]
            )
            require(
                pod["metadata"]["uid"] == expected["uid"]
                and not pod["metadata"].get("deletionTimestamp")
                and pod["status"]["phase"] == "Running"
                and pod["status"]["podIP"] == self.plan[peer]["address"]
                and all(
                    pod["metadata"].get("labels", {}).get(k) == v
                    for k, v in self.plan[peer + "_selector"].items()
                )
            )
        dns = self.get(["Service", "kube-system", self.plan["dns"]["service"]["name"]])
        require(
            dns["metadata"]["uid"] == self.plan["dns"]["service"]["uid"]
            and dns["spec"]["clusterIP"] == self.plan["dns"]["address"]
            and dns["spec"]["selector"] == self.plan["dns"]["pod_labels"]
        )


def load_bundle(directory, expected):
    directory = Path(directory)
    raw = read_private(directory / "bundle.json", maximum=16 * 1048576)
    require(hashlib.sha256(raw).hexdigest() == expected)
    value = install.unique_json(raw)
    validate(value["plan"])
    require(
        value["initial"]
        == initial(
            value["plan"],
            {
                role: {k: base64.b64decode(v) for k, v in values.items()}
                for role, values in value["role_inputs"].items()
            },
            {k: base64.b64decode(v) for k, v in value["api_tls"].items()},
            {k: base64.b64decode(v) for k, v in value["engine_tls"].items()},
            value["startup_source"],
        )
    )
    return value


def owned(installer, remote, obj):
    """Read-only original CREATE proof, including immutable private input bytes."""
    key = install.object_key(obj)
    rows = installer.rows("Created", key)
    require(len(rows) == 1 and rows[0]["body_sha256"] == digest(obj))
    desired = copy.deepcopy(obj)
    desired["metadata"].setdefault("annotations", {}).update(
        {
            "gpu-platform.dev/fresh-install-session": installer.session,
            "gpu-platform.dev/fresh-install-body": digest(obj),
        }
    )
    current = remote.get(key)
    require(
        current
        and current["metadata"]["uid"] == rows[0]["uid"]
        and install.accepted(current, desired)
    )
    return current


def current_binding(installer, remote, value):
    plan = value["plan"]
    remote.guard(installer.events)
    originals = {
        tuple(install.object_key(obj)): owned(installer, remote, obj) for obj in value["initial"]
    }
    ns = plan["namespace"]
    chosen = names(plan)
    selected = remote.call(
        ["get", "pods", "-n", ns, "-l", CONTROL_LABEL + "=" + plan["gateway_id"], "-o", "json"]
    )["items"]
    sets = remote.call(["get", "replicasets", "-n", ns, "-o", "json"])["items"]
    pods = {}
    for role in ("api", "user-serving-worker"):
        component = "gateway-" + ("api" if role == "api" else "worker")
        rows = [
            pod
            for pod in selected
            if pod["metadata"].get("labels", {}).get("app.kubernetes.io/component") == component
        ]
        require(len(rows) == 1)
        pod = rows[0]
        deployment = originals[("Deployment", ns, "gpu-platform-" + role)]
        refs = [
            r
            for r in pod["metadata"].get("ownerReferences", [])
            if r.get("controller") is True and r.get("kind") == "ReplicaSet"
        ]
        require(len(refs) == 1)
        matching = [
            r
            for r in sets
            if r["metadata"]["uid"] == refs[0]["uid"] and r["metadata"]["name"] == refs[0]["name"]
        ]
        require(
            len(matching) == 1
            and any(
                r.get("controller") is True
                and r.get("kind") == "Deployment"
                and r["uid"] == deployment["metadata"]["uid"]
                and r["name"] == deployment["metadata"]["name"]
                for r in matching[0]["metadata"].get("ownerReferences", [])
            )
        )
        require(
            pod["metadata"]["namespace"] == ns
            and not pod["metadata"].get("deletionTimestamp")
            and pod["status"]["phase"] == "Running"
            and len(pod["spec"]["containers"]) == 1
            and not pod["spec"].get("initContainers")
            and not any(
                pod["spec"].get(k)
                for k in (
                    "hostNetwork",
                    "hostPID",
                    "hostIPC",
                    "ephemeralContainers",
                    "imagePullSecrets",
                    "runtimeClassName",
                )
            )
            and not pod["spec"]["containers"][0].get("envFrom")
            and not pod["spec"]["containers"][0].get("securityContext", {}).get("privileged")
            and install._contains_expected(pod["spec"], deployment["spec"]["template"]["spec"])
        )
        statuses = pod["status"].get("containerStatuses", [])
        require(
            len(statuses) == 1
            and statuses[0]["restartCount"] == 0
            and "running" in statuses[0].get("state", {})
            and statuses[0]["imageID"] == plan["image"]["config_id"]
        )
        pods[role] = pod
    require(len({p["metadata"]["uid"] for p in pods.values()}) == 2)
    bound = binding(
        plan,
        originals[("Namespace", "", ns)],
        originals[("ServiceAccount", ns, "gpu-platform-route")],
        pods["api"],
        originals[("Secret", ns, chosen["tls"])],
        originals[("Secret", plan["execution_namespace"]["name"], chosen["engine-tls"])],
    )
    remote.guard(installer.events)
    return bound, pods


def sealed_activation(value, bound, pods):
    roles = {
        role: {k: base64.b64decode(raw, validate=True) for k, raw in values.items()}
        for role, values in value["role_inputs"].items()
    }
    return activate(value["plan"], value["configuration"], roles, bound, pods)


def write_once(path, value):
    if Path(path).exists():
        require(read(path) == value)
    else:
        write(path, value)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--bundle", required=True)
    parser.add_argument("--bundle-sha256", required=True)
    parser.add_argument("--history", required=True)
    parser.add_argument("--target", required=True)
    parser.add_argument("--kubeconfig", required=True)
    parser.add_argument("--expected-subject", required=True)
    parser.add_argument("--phase", choices=("initial", "bind", "access", "activate"), required=True)
    parser.add_argument("--activation-sha256")
    args = parser.parse_args()
    installer = None
    fd = None
    try:
        value = load_bundle(args.bundle, args.bundle_sha256)
        plan = value["plan"]
        documents = value["initial"]
        target = _target(args.target)
        require(target["cluster_uid"] == plan["cluster_uid"])
        preserved = {
            v["name"]: v["uid"] for v in (plan["product_namespace"], plan["execution_namespace"])
        }
        header = {
            "contract": CONTRACT,
            "bundle_sha256": args.bundle_sha256,
            "target_sha256": digest(target),
            "expected_subject": args.expected_subject,
            "namespace": plan["namespace"],
        }
        installer = install.Installer(args.history, header)
        fd = _private_regular(args.kubeconfig)
        allowed = [install.object_key(v) for v in documents]
        remote = Remote(
            fd,
            target,
            args.expected_subject,
            plan["namespace"],
            preserved,
            args.history,
            plan=plan,
            allowed=allowed,
        )
        if args.phase == "access":
            # Read all original CREATE proofs and current Pod incarnations first.
            current_binding(installer, remote, value)
            documents = namespace_reads(plan)
            remote.allowed = {tuple(install.object_key(obj)) for obj in documents}
        elif args.phase != "initial":
            bound, pods = current_binding(installer, remote, value)
            documents = sealed_activation(value, bound, pods)
            root = Path(args.bundle)
            receipt = {
                "contract": CONTRACT,
                "bundle_sha256": args.bundle_sha256,
                "binding_sha256": digest(bound),
                "activate_sha256": digest(documents),
            }
            if args.phase == "bind":
                write_once(root / "binding.json", bound)
                write_once(root / "activate.json", documents)
                write_once(root / "activation-receipt.json", receipt)
                print(
                    json.dumps(
                        {
                            "phase": "bind",
                            "gateway_Pod_UID": bound["pod"]["uid"],
                            "receipt_sha256": hashlib.sha256(
                                read_private(root / "activation-receipt.json", maximum=1048576)
                            ).hexdigest(),
                            "external_writes": False,
                        }
                    ),
                    flush=True,
                )
                return
            require(
                args.activation_sha256
                and hashlib.sha256(
                    read_private(root / "activation-receipt.json", maximum=1048576)
                ).hexdigest()
                == args.activation_sha256
                and read(root / "activation-receipt.json") == receipt
                and read(root / "binding.json") == bound
                and read(root / "activate.json") == documents
            )
            remote.allowed = {tuple(install.object_key(obj)) for obj in documents}
        created = [installer.create(obj, remote) for obj in documents]
        print(
            json.dumps(
                {
                    "phase": args.phase,
                    "objects": len(created),
                    "history_head": installer.head,
                    "reservation_or_accounting_authority": False,
                }
            ),
            flush=True,
        )
    except Exception as error:
        print(
            type(error).__name__ + ": pilot gateway install failed; preserve original journal",
            file=sys.stderr,
        )
        raise SystemExit(1) from None
    finally:
        if installer is not None:
            installer.close()
        if fd is not None:
            os.close(fd)


if __name__ == "__main__":
    main()
