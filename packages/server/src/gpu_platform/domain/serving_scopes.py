"""Deterministic least-privilege user-serving scope plans."""

import copy
import hashlib
import json
import re
from decimal import Decimal, InvalidOperation

from gpu_platform_contracts.serving_scopes import (
    DRA_QUOTA,
    DRA_SCOPE,
    DRA_TEMPLATE,
    ServingScopePlanInput,
)

SCOPE = "gpu-platform.dev/serving-scope"
OWNER = "gpu-platform.dev/provisioning-owner"
DIGEST = "gpu-platform.dev/desired-sha256"

_QUANTITY = re.compile(
    r"^([+-]?(?:[0-9]+(?:\.[0-9]*)?|\.[0-9]+))"
    r"((?:[eE][+-]?[0-9]+)|(?:[EPTGMKkmun]|[EPTGM]i)?)$"
)
_QUANTITY_MULTIPLIER = {
    "": Decimal(1),
    "n": Decimal("1e-9"),
    "u": Decimal("1e-6"),
    "m": Decimal("1e-3"),
    "k": Decimal("1e3"),
    "K": Decimal("1e3"),
    "M": Decimal("1e6"),
    "G": Decimal("1e9"),
    "T": Decimal("1e12"),
    "P": Decimal("1e15"),
    "E": Decimal("1e18"),
    "Ki": Decimal(1024),
    "Mi": Decimal(1024**2),
    "Gi": Decimal(1024**3),
    "Ti": Decimal(1024**4),
    "Pi": Decimal(1024**5),
    "Ei": Decimal(1024**6),
}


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


def plan_digest(plan, objects):
    return hashlib.sha256(
        json.dumps(
            {
                "plan": plan,
                "objects": [
                    {"logical_key": item["logical_key"], "sha256": item["desired_sha256"]}
                    for item in objects
                ],
            },
            sort_keys=True,
            separators=(",", ":"),
        ).encode()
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


def default_deny(scope_id, owner, namespace):
    return _object(
        "networking.k8s.io/v1",
        "NetworkPolicy",
        "default-deny",
        scope_id,
        owner,
        namespace,
        spec={"podSelector": {}, "policyTypes": ["Ingress", "Egress"], "ingress": [], "egress": []},
    )


def dra_template(scope_id, owner, namespace):
    request = {
        "name": "gpu",
        "exactly": {
            "deviceClassName": "gpu.nvidia.com",
            "allocationMode": "ExactCount",
            "count": 1,
            "selectors": [
                {
                    "cel": {
                        "expression": "device.driver == 'gpu.nvidia.com' && device.attributes['gpu.nvidia.com'].type == 'gpu'"
                    }
                }
            ],
        },
    }
    return _object(
        "resource.k8s.io/v1",
        "ResourceClaimTemplate",
        DRA_TEMPLATE,
        scope_id,
        owner,
        namespace,
        spec={
            "metadata": {"annotations": {"gpu-platform.io/claim-lifecycle": "v1"}},
            "spec": {"devices": {"requests": [request]}},
        },
    )


def resource_policy(scope_id, owner, namespace, resources, pod_defaults=None, *, dra=False):
    """Immutable aggregate quota and explicit v2 per-container admission defaults."""
    maximum = {
        "cpu": f"{resources['cpu_millicores']}m",
        "memory": str(resources["memory_bytes"]),
        "ephemeral-storage": str(resources["ephemeral_storage_bytes"]),
        "nvidia.com/gpu": str(resources["gpu"]),
    }
    hard = {
        prefix + key: value
        for prefix in ("requests.", "limits.")
        for key, value in maximum.items()
        if key != "nvidia.com/gpu"
    }
    hard.update(
        {
            "requests.nvidia.com/gpu": maximum["nvidia.com/gpu"],
            "pods": str(resources["pods"]),
            "count/leaderworkersets.leaderworkerset.x-k8s.io": str(resources["groups"]),
        }
    )
    if dra:
        hard[DRA_QUOTA] = maximum.pop("nvidia.com/gpu")
        hard["requests.nvidia.com/gpu"] = "0"
    rule = {"type": "Container", "max": maximum}
    if pod_defaults is not None:
        defaults = {
            "cpu": f"{pod_defaults['cpu_millicores']}m",
            "memory": str(pod_defaults["memory_bytes"]),
            "ephemeral-storage": str(pod_defaults["ephemeral_storage_bytes"]),
            "nvidia.com/gpu": "0",
        }
        if dra:
            del defaults["nvidia.com/gpu"]
        rule.update(default=defaults, defaultRequest=dict(defaults))
    return (
        _object(
            "v1", "ResourceQuota", "user-serving", scope_id, owner, namespace, spec={"hard": hard}
        ),
        _object(
            "v1", "LimitRange", "user-serving", scope_id, owner, namespace, spec={"limits": [rule]}
        ),
    )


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
    defaults = request.pod_defaults.model_dump(mode="json") if request.pod_defaults else None
    dra = request.contract == DRA_SCOPE
    if defaults is not None:
        namespace_body["metadata"]["annotations"]["gpu-platform.dev/pod-resources"] = (
            "dra-v1" if dra else "bounded-v1"
        )
    quota_body, limit_body = resource_policy(
        scope_id, owner, namespace, resources, defaults, dra=dra
    )
    items = [
        ("namespace", namespace_body),
        (
            "resource-quota",
            quota_body,
        ),
        (
            "limit-range",
            limit_body,
        ),
        (
            "default-deny",
            default_deny(scope_id, owner, namespace),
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
                                "apiGroups": ["resource.k8s.io"],
                                "resources": ["resourceclaimtemplates"],
                                "resourceNames": [DRA_TEMPLATE],
                                "verbs": ["get"],
                            }
                        ]
                        if dra
                        else []
                    ),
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
    if dra:
        items.append(("gpu-claim-template", dra_template(scope_id, owner, namespace)))
    plural = {
        "ResourceClaimTemplate": "resourceclaimtemplates",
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
        "contract": request.contract,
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
            **({"named_claim_template_read": [DRA_TEMPLATE]} if dra else {}),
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
    if defaults is not None:
        plan["pod_defaults"] = defaults
    return plan, objects


def verify_stored_plan(row, objects):
    """Re-render immutable DB input and reject any path/body/hash substitution."""
    try:
        plan = row["plan"]
        request = {
            "contract": plan["contract"],
            "cluster_uid": plan["cluster_uid"],
            "resources": plan["resources"],
            "gateway_namespace": plan["network"]["gateway_namespace"],
            "engine_port": plan["network"]["engine_port"],
            "node_names": plan["nodes"],
            "secret_names": plan["secret_references"],
            "persistent_volume_claim_names": plan["persistent_volume_claim_references"],
            "persistent_volume_names": plan["persistent_volume_references"],
            "expires_at": plan["ttl"]["expires_at"],
            "reason": "stored plan integrity verification",
        }
        if "pod_defaults" in plan:
            request["pod_defaults"] = plan["pod_defaults"]
        expected_plan, expected_objects = render(
            row["id"], row["project_id"], row["ownership_token"], request
        )
        immutable = (
            "logical_key",
            "ordinal",
            "api_version",
            "kind",
            "name",
            "collection_path",
            "object_path",
            "desired_body",
            "desired_sha256",
        )
        ordered = sorted(objects, key=lambda item: item["ordinal"])
        if (
            plan != expected_plan
            or str(row["cluster_uid"]) != expected_plan["cluster_uid"]
            or row["namespace"] != expected_plan["namespace"]
            or row["queue"] != expected_plan["queue"]
            or len(ordered) != len(expected_objects)
            or any(
                any(actual[key] != expected[key] for key in immutable)
                for actual, expected in zip(ordered, expected_objects, strict=True)
            )
            or any(
                item["desired_sha256"] != desired_digest(item["desired_body"])
                or item["desired_body"]["metadata"]["annotations"].get(DIGEST)
                != item["desired_sha256"]
                for item in ordered
            )
            or row["plan_sha256"] != plan_digest(expected_plan, expected_objects)
        ):
            raise ValueError
    except (KeyError, TypeError, ValueError):
        raise ValueError("ServingScopePlanIntegrityChanged") from None
    return {
        "plan_sha256": row["plan_sha256"],
        "objects_sha256": hashlib.sha256(
            canonical(
                [{key: item[key] for key in immutable if key != "desired_body"} for item in ordered]
            )
        ).hexdigest(),
        "objects": [
            {
                "logical_key": item["logical_key"],
                "ordinal": item["ordinal"],
                "kind": item["kind"],
                "collection_path": item["collection_path"],
                "object_path": item["object_path"],
                "desired_sha256": item["desired_sha256"],
            }
            for item in ordered
        ],
    }


def projected(desired, observed):
    """Accept API-added fields, but require every submitted field and ownership marker."""

    def resource_quantity(path):
        return (len(path) == 3 and path[:2] == ("spec", "hard")) or (
            len(path) == 5
            and path[:2] == ("spec", "limits")
            and isinstance(path[2], int)
            and path[3] in {"max", "min", "default", "defaultRequest", "maxLimitRequestRatio"}
        )

    def quantity(value):
        if not isinstance(value, str) or not (match := _QUANTITY.fullmatch(value)):
            return None
        try:
            suffix = match.group(2)
            if suffix.startswith(("e", "E")):
                return Decimal(match.group(1)) * (Decimal(10) ** int(suffix[1:]))
            return Decimal(match.group(1)) * _QUANTITY_MULTIPLIER[suffix]
        except (InvalidOperation, KeyError, OverflowError, ValueError):
            return None

    def subset(wanted, actual, path=()):
        if isinstance(wanted, dict):
            if not isinstance(actual, dict):
                return False
            for key, value in wanted.items():
                if key not in actual:
                    network_policy_empty_rule = (
                        desired.get("kind") == "NetworkPolicy"
                        and path == ("spec",)
                        and key in {"ingress", "egress"}
                        and value == []
                    )
                    if not network_policy_empty_rule:
                        return False
                elif not subset(value, actual[key], (*path, key)):
                    return False
            return True
        if isinstance(wanted, list):
            return (
                isinstance(actual, list)
                and len(wanted) == len(actual)
                and all(
                    subset(expected, current, (*path, position))
                    for position, (expected, current) in enumerate(zip(wanted, actual, strict=True))
                )
            )
        if resource_quantity(path):
            expected_quantity, actual_quantity = quantity(wanted), quantity(actual)
            return expected_quantity is not None and expected_quantity == actual_quantity
        return wanted == actual

    return subset(desired, observed) and desired_digest(desired) == observed.get(
        "metadata", {}
    ).get("annotations", {}).get(DIGEST)
