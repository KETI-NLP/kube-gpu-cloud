"""Select only Pod-owned GPU claims of the submitted group before engine readiness."""

import re
from uuid import UUID

from gpu_platform.adapters.lws import name
from gpu_platform_contracts.serving_scopes import DRA_TEMPLATE
from gpu_platform_evidence import canonical

DRIVER = "gpu.nvidia.com"
ALLOCATOR_NS = "gpu-operator"
RESOURCE_API = "resource.k8s.io/v1"


def require(condition):
    if not condition:
        raise ValueError("DRASelectionIdentityChanged")


def object_meta(obj, api, kind, ns, expected_name):
    meta = obj["metadata"]
    require(
        obj["apiVersion"] == api
        and obj["kind"] == kind
        and meta.get("namespace") == ns
        and meta["name"] == expected_name
        and str(UUID(meta["uid"])) == meta["uid"]
        and not meta.get("deletionTimestamp")
    )
    return meta


def controller(meta):
    (ref,) = [r for r in meta.get("ownerReferences", []) if r.get("controller") is True]
    return ref


def verify_ancestry(get, pod, ns, lws):
    """Workers can descend through the leader Pod and a second StatefulSet."""
    meta = pod["metadata"]
    for _ in range(4):
        ref = controller(meta)
        kind, api, parent = ref["kind"], ref["apiVersion"], name(ref["name"])
        if kind == "LeaderWorkerSet":
            require(
                api == lws["apiVersion"]
                and parent == lws["metadata"]["name"]
                and ref["uid"] == lws["metadata"]["uid"]
            )
            return
        if (kind, api) == ("Pod", "v1"):
            path = f"/api/v1/namespaces/{ns}/pods/{parent}"
        else:
            require((kind, api) == ("StatefulSet", "apps/v1"))
            path = f"/apis/apps/v1/namespaces/{ns}/statefulsets/{parent}"
        meta = object_meta(get(path), api, kind, ns, parent)
        require(meta["uid"] == ref["uid"])
    raise ValueError("DRAOwnerChainTooDeep")


def claim_for(get, pod, ns, lws, template_spec):
    pm = object_meta(pod, "v1", "Pod", ns, name(pod["metadata"]["name"]))
    verify_ancestry(get, pod, ns, lws)
    spec = pod["spec"]
    require(spec["resourceClaims"] == [{"name": "gpu", "resourceClaimTemplateName": DRA_TEMPLATE}])
    (engine,) = spec["containers"]
    require(engine["name"] == "engine" and engine["resources"].get("claims") == [{"name": "gpu"}])
    require(
        all("nvidia.com/gpu" not in engine["resources"].get(k, {}) for k in ("limits", "requests"))
    )
    require(not any(c.get("resources", {}).get("claims") for c in spec.get("initContainers", [])))
    statuses = pod.get("status", {}).get("resourceClaimStatuses", [])
    if not statuses:
        return None
    (status,) = statuses
    require(status["name"] == "gpu")
    if not status.get("resourceClaimName"):
        return None
    claim_name = status["resourceClaimName"]
    # Generated claim names are DNS subdomains and can exceed a single label.
    require(
        isinstance(claim_name, str)
        and len(claim_name) <= 253
        and all(
            re.fullmatch(r"[a-z0-9](?:[-a-z0-9]{0,61}[a-z0-9])?", label)
            for label in claim_name.split(".")
        )
    )
    claim = get(f"/apis/{RESOURCE_API}/namespaces/{ns}/resourceclaims/{claim_name}")
    cm = object_meta(claim, RESOURCE_API, "ResourceClaim", ns, claim_name)
    owner = controller(cm)
    require(
        (owner["kind"], owner["apiVersion"], owner["name"], owner["uid"])
        == ("Pod", "v1", pm["name"], pm["uid"])
    )
    require(
        claim["spec"] == template_spec
        and cm.get("annotations", {}).get("gpu-platform.io/claim-lifecycle") == "v1"
    )
    stat = claim.get("status", {})
    reserved, allocation = stat.get("reservedFor"), stat.get("allocation")
    if not reserved or not allocation:
        return None
    (reservation,) = reserved
    (device,) = allocation["devices"]["results"]
    require(
        (
            reservation.get("apiGroup", ""),
            reservation["resource"],
            reservation["name"],
            reservation["uid"],
        )
        == ("", "pods", pm["name"], pm["uid"])
    )
    require(
        device["driver"] == DRIVER
        and device["request"] == "gpu"
        and device["pool"]
        and device["device"]
        and not device.get("adminAccess")
        and not device.get("shareID")
        and not device.get("consumedCapacity")
    )
    return cm["uid"]


def select_claims(kube, group, pods, lws, current):
    """Both ranks are checked before writing. Each installed slot is single-assignment."""
    binding = group["binding"]["user_runtime"]
    ns = name(binding["namespace"]["name"])
    template = binding["scope_resource_budget"]["claim_template"]
    require(template["name"] == DRA_TEMPLATE)
    obj = kube.get(f"/apis/{RESOURCE_API}/namespaces/{ns}/resourceclaimtemplates/{DRA_TEMPLATE}")
    require(
        object_meta(obj, RESOURCE_API, "ResourceClaimTemplate", ns, DRA_TEMPLATE)["uid"]
        == template["uid"]
    )
    require(obj["spec"]["metadata"]["annotations"].get("gpu-platform.io/claim-lifecycle") == "v1")
    attempt = str(UUID(group["attempt_id"]))
    require(attempt == binding["attempt_id"] and lws["metadata"]["uid"] == group["lws_uid"])
    expected = {n["name"]: n["uid"] for n in binding["nodes"]}
    require(
        len(expected) == len(pods) == 2 and {p["spec"]["nodeName"] for p in pods} == set(expected)
    )
    selections = []
    for pod in pods:
        uid = claim_for(kube.get, pod, ns, lws, obj["spec"]["spec"])
        if uid is None:
            return False
        node_uid = str(UUID(expected[pod["spec"]["nodeName"]]))
        slot = f"gp-dra-{attempt}.{node_uid}"
        path = f"/api/v1/namespaces/{ALLOCATOR_NS}/configmaps/{slot}"
        stored = kube.get(path)
        meta = object_meta(stored, "v1", "ConfigMap", ALLOCATOR_NS, slot)
        require(
            meta["annotations"]["gpu-platform.dev/serving-scope"] == binding["scope_id"]
            and meta["annotations"]["gpu-platform.dev/workspace-uid"] == binding["namespace"]["uid"]
        )
        selections.append((slot, path, meta, stored, uid))
    require(len({s[-1] for s in selections}) == 2)
    for _, _, _, stored, uid in selections:
        require(
            (stored["data"] == {"claim-uid": uid} and stored.get("immutable") is True)
            or (stored["data"] == {"claim-uid": ""} and not stored.get("immutable"))
        )
    for slot, path, meta, stored, uid in selections:
        if stored.get("immutable"):
            continue
        current()
        ops = [
            {"op": "test", "path": "/metadata/uid", "value": meta["uid"]},
            {"op": "test", "path": "/metadata/resourceVersion", "value": meta["resourceVersion"]},
            {"op": "test", "path": "/data", "value": {"claim-uid": ""}},
            {"op": "replace", "path": "/data/claim-uid", "value": uid},
            {"op": "add", "path": "/immutable", "value": True},
        ]
        try:
            kube._run(
                [
                    "patch",
                    "configmap",
                    slot,
                    "-n",
                    ALLOCATOR_NS,
                    "--type=json",
                    "--patch-file=/dev/stdin",
                    "-o",
                    "name",
                ],
                body=canonical(ops),
            )
        except Exception:
            # The server may have committed a write whose response was lost.
            after = kube.get(path)
            if after.get("data") != {"claim-uid": uid}:
                raise
        else:
            after = kube.get(path)
        require(
            object_meta(after, "v1", "ConfigMap", ALLOCATOR_NS, slot)["uid"] == meta["uid"]
            and after.get("immutable") is True
            and after.get("data") == {"claim-uid": uid}
        )
    return True
