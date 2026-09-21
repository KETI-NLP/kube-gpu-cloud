"""Deterministic least-privilege user-serving scope plans."""

import copy
import hashlib
import json

from gpu_platform_contracts.serving_scopes import ServingScopePlanInput

SCOPE = "gpu-platform.dev/serving-scope"
OWNER = "gpu-platform.dev/provisioning-owner"
DIGEST = "gpu-platform.dev/desired-sha256"


def canonical(value):
    return json.dumps(
        value, sort_keys=True, separators=(",", ":"), ensure_ascii=True, allow_nan=False
    ).encode()


def desired_digest(body):
    value = copy.deepcopy(body)
    value.get("metadata", {}).get("annotations", {}).pop(DIGEST, None)
    return hashlib.sha256(
        b"gpu-platform:serving-scope-object:v1\x00" + canonical(value)
    ).hexdigest()


def _metadata(name, scope_id, owner, namespace=None):
    result = {
        "name": name,
        "labels": {SCOPE: str(scope_id)},
        "annotations": {SCOPE: str(scope_id), OWNER: str(owner)},
    }
    if namespace:
        result["namespace"] = namespace
    return result


def _object(version, kind, name, scope_id, owner, namespace=None, **values):
    return {
        "apiVersion": version,
        "kind": kind,
        "metadata": _metadata(name, scope_id, owner, namespace),
        **values,
    }


def render(scope_id, project_id, owner, values):
    """Return an immutable plan. No input can inject API paths or arbitrary manifests."""
    request = ServingScopePlanInput.model_validate(values)
    suffix = str(scope_id).replace("-", "")[:12]
    project = str(project_id).replace("-", "")[:8]
    namespace = f"gpu-platform-p-{project}-{suffix}"
    queue = f"gp-serve-{suffix}"
    executor_account = "agent-execution"
    workload_account = "workload"
    role = "user-serving-execution"
    identity = f"gp-serve-id-{suffix}"
    resources = request.resources.model_dump(mode="json")
    namespaced = lambda version, kind, name, **kw: _object(  # noqa: E731
        version, kind, name, scope_id, owner, namespace, **kw
    )

    namespace_body = _object("v1", "Namespace", namespace, scope_id, owner)
    namespace_body["metadata"]["labels"].update(
        {
            "pod-security.kubernetes.io/enforce": "restricted",
            "pod-security.kubernetes.io/enforce-version": "v1.35",
        }
    )
    items = [
        ("namespace", namespace_body),
        (
            "resource-quota",
            namespaced(
                "v1",
                "ResourceQuota",
                "user-serving",
                spec={
                    "hard": {
                        "requests.cpu": f"{resources['cpu_millicores']}m",
                        "limits.cpu": f"{resources['cpu_millicores']}m",
                        "requests.memory": str(resources["memory_bytes"]),
                        "limits.memory": str(resources["memory_bytes"]),
                        "requests.ephemeral-storage": str(resources["ephemeral_storage_bytes"]),
                        "limits.ephemeral-storage": str(resources["ephemeral_storage_bytes"]),
                        "requests.nvidia.com/gpu": str(resources["gpu"]),
                        "pods": str(resources["pods"]),
                        "count/leaderworkersets.leaderworkerset.x-k8s.io": str(resources["groups"]),
                    }
                },
            ),
        ),
        (
            "limit-range",
            namespaced(
                "v1",
                "LimitRange",
                "user-serving",
                spec={
                    "limits": [
                        {
                            "type": "Container",
                            "max": {
                                "cpu": f"{resources['cpu_millicores']}m",
                                "memory": str(resources["memory_bytes"]),
                                "ephemeral-storage": str(resources["ephemeral_storage_bytes"]),
                                "nvidia.com/gpu": str(resources["gpu"]),
                            },
                        }
                    ]
                },
            ),
        ),
        (
            "default-deny",
            namespaced(
                "networking.k8s.io/v1",
                "NetworkPolicy",
                "default-deny",
                spec={
                    "podSelector": {},
                    "policyTypes": ["Ingress", "Egress"],
                    "ingress": [],
                    "egress": [],
                },
            ),
        ),
        (
            "executor-service-account",
            namespaced(
                "v1", "ServiceAccount", executor_account, automountServiceAccountToken=False
            ),
        ),
        (
            "workload-service-account",
            namespaced(
                "v1", "ServiceAccount", workload_account, automountServiceAccountToken=False
            ),
        ),
        (
            "execution-role",
            namespaced(
                "rbac.authorization.k8s.io/v1",
                "Role",
                role,
                rules=[
                    {
                        "apiGroups": ["leaderworkerset.x-k8s.io"],
                        "resources": ["leaderworkersets"],
                        "verbs": ["get", "list", "create", "delete"],
                    },
                    {
                        "apiGroups": [""],
                        "resources": ["pods", "services", "events"],
                        "verbs": ["get", "list", "watch"],
                    },
                    {
                        "apiGroups": ["scheduling.volcano.sh"],
                        "resources": ["podgroups"],
                        "verbs": ["get", "list"],
                    },
                    *(
                        [
                            {
                                "apiGroups": [""],
                                "resources": ["secrets"],
                                "resourceNames": sorted(request.secret_names),
                                "verbs": ["get"],
                            }
                        ]
                        if request.secret_names
                        else []
                    ),
                    *(
                        [
                            {
                                "apiGroups": [""],
                                "resources": ["persistentvolumeclaims"],
                                "resourceNames": sorted(request.persistent_volume_claim_names),
                                "verbs": ["get"],
                            }
                        ]
                        if request.persistent_volume_claim_names
                        else []
                    ),
                ],
            ),
        ),
        (
            "execution-role-binding",
            namespaced(
                "rbac.authorization.k8s.io/v1",
                "RoleBinding",
                role,
                roleRef={
                    "apiGroup": "rbac.authorization.k8s.io",
                    "kind": "Role",
                    "name": role,
                },
                subjects=[
                    {"kind": "ServiceAccount", "name": executor_account, "namespace": namespace}
                ],
            ),
        ),
        (
            "volcano-queue",
            _object(
                "scheduling.volcano.sh/v1beta1",
                "Queue",
                queue,
                scope_id,
                owner,
                spec={
                    "weight": 1,
                    "reclaimable": False,
                    "capability": {
                        "cpu": f"{resources['cpu_millicores']}m",
                        "memory": str(resources["memory_bytes"]),
                        "nvidia.com/gpu": str(resources["gpu"]),
                    },
                },
            ),
        ),
        (
            "identity-role",
            _object(
                "rbac.authorization.k8s.io/v1",
                "ClusterRole",
                identity,
                scope_id,
                owner,
                rules=[
                    {
                        "apiGroups": [""],
                        "resources": ["namespaces"],
                        "resourceNames": ["kube-system", namespace],
                        "verbs": ["get"],
                    },
                    {
                        "apiGroups": [""],
                        "resources": ["nodes"],
                        "resourceNames": sorted(request.node_names),
                        "verbs": ["get"],
                    },
                    {
                        "apiGroups": ["scheduling.volcano.sh"],
                        "resources": ["queues"],
                        "resourceNames": [queue],
                        "verbs": ["get"],
                    },
                    *(
                        [
                            {
                                "apiGroups": [""],
                                "resources": ["persistentvolumes"],
                                "resourceNames": sorted(request.persistent_volume_names),
                                "verbs": ["get"],
                            }
                        ]
                        if request.persistent_volume_names
                        else []
                    ),
                ],
            ),
        ),
        (
            "identity-role-binding",
            _object(
                "rbac.authorization.k8s.io/v1",
                "ClusterRoleBinding",
                identity,
                scope_id,
                owner,
                roleRef={
                    "apiGroup": "rbac.authorization.k8s.io",
                    "kind": "ClusterRole",
                    "name": identity,
                },
                subjects=[
                    {"kind": "ServiceAccount", "name": executor_account, "namespace": namespace}
                ],
            ),
        ),
    ]
    plural = {
        "Namespace": "namespaces",
        "ResourceQuota": "resourcequotas",
        "LimitRange": "limitranges",
        "NetworkPolicy": "networkpolicies",
        "ServiceAccount": "serviceaccounts",
        "Role": "roles",
        "RoleBinding": "rolebindings",
        "Queue": "queues",
        "ClusterRole": "clusterroles",
        "ClusterRoleBinding": "clusterrolebindings",
    }
    objects = []
    for ordinal, (logical_key, body) in enumerate(items):
        version = body["apiVersion"]
        prefix = "/api/v1" if version == "v1" else "/apis/" + version
        if body["metadata"].get("namespace"):
            prefix += "/namespaces/" + namespace
        collection = prefix + "/" + plural[body["kind"]]
        sha = desired_digest(body)
        body["metadata"]["annotations"][DIGEST] = sha
        objects.append(
            {
                "logical_key": logical_key,
                "ordinal": ordinal,
                "api_version": version,
                "kind": body["kind"],
                "name": body["metadata"]["name"],
                "collection_path": collection,
                "object_path": collection + "/" + body["metadata"]["name"],
                "desired_body": body,
                "desired_sha256": sha,
            }
        )
    plan = {
        "contract": "user-serving-scope-plan-v1",
        "scope_id": str(scope_id),
        "project_id": str(project_id),
        "cluster_uid": str(request.cluster_uid),
        "namespace": namespace,
        "queue": queue,
        "service_account": workload_account,
        "executor_service_account": executor_account,
        "resources": resources,
        "nodes": sorted(request.node_names),
        "network": {
            "baseline": "default-deny",
            "gateway_namespace": request.gateway_namespace,
            "engine_port": request.engine_port,
            "group_policies": "required-before-launch",
        },
        "secret_references": sorted(request.secret_names),
        "persistent_volume_claim_references": sorted(request.persistent_volume_claim_names),
        "persistent_volume_references": sorted(request.persistent_volume_names),
        "ttl": {"expires_at": request.expires_at.isoformat()},
        "cleanup": {
            "product_owned_only": True,
            "uid_preconditions": True,
            "user_pvc_pv_secret_deleted": False,
            "unknown_retained": True,
        },
        "permissions": {
            "executor_subject": executor_account,
            "workload_subject": workload_account,
            "workload_api_permissions": [],
            "namespaced_create_delete": ["leaderworkersets.leaderworkerset.x-k8s.io"],
            "namespaced_read": ["pods", "services", "events", "podgroups"],
            "named_secret_read": sorted(request.secret_names),
            "named_pvc_read": sorted(request.persistent_volume_claim_names),
            "cluster_read": {
                "namespaces": ["kube-system", namespace],
                "nodes": sorted(request.node_names),
                "queues": [queue],
                "persistentvolumes": sorted(request.persistent_volume_names),
            },
            "credential_issue": False,
            "webhook_or_controller_mutation": False,
        },
        "object_count": len(objects),
    }
    return plan, objects


def projected(desired, observed):
    """Accept API-added fields, but require every submitted field and ownership marker."""

    def subset(wanted, actual):
        if isinstance(wanted, dict):
            return isinstance(actual, dict) and all(
                key in actual and subset(value, actual[key]) for key, value in wanted.items()
            )
        if isinstance(wanted, list):
            return wanted == actual
        return wanted == actual

    return subset(desired, observed) and desired_digest(desired) == observed.get(
        "metadata", {}
    ).get("annotations", {}).get(DIGEST)
