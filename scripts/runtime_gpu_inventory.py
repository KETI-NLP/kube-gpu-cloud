"""Verify one node's pre-reservation GPU advertisement through the Kubernetes API."""

import re
from uuid import UUID


def inventory(get, node, dra, pin):
    count = int(node["status"]["allocatable"].get("nvidia.com/gpu", "0"))
    if not dra:
        if count <= 0 or pin is not None:
            raise ValueError("GPU allocatable")
        return {"allocatable_gpus": count}

    if count or not isinstance(pin, dict) or set(pin) != {"slice", "slice_uid", "uuid"}:
        raise ValueError("expected exclusively DRA-managed GPU")
    name = pin["slice"]
    if (
        not re.fullmatch(r"[a-z0-9](?:[a-z0-9.-]{0,251}[a-z0-9])?", name)
        or str(UUID(pin["slice_uid"])) != pin["slice_uid"]
        or not re.fullmatch(r"GPU-[0-9a-f]{8}(?:-[0-9a-f]{4}){3}-[0-9a-f]{12}", pin["uuid"])
    ):
        raise ValueError("invalid GPU ResourceSlice pin")
    obj = get("/apis/resource.k8s.io/v1/resourceslices/" + name)
    meta, spec = obj["metadata"], obj["spec"]
    host = node["metadata"]
    owners = [o for o in meta.get("ownerReferences", []) if o.get("controller")]
    if (
        meta.get("name") != name
        or meta.get("uid") != pin["slice_uid"]
        or meta.get("deletionTimestamp")
        or len(owners) != 1
        or [owners[0].get(k) for k in ("kind", "apiVersion", "name", "uid")]
        != ["Node", "v1", host["name"], host["uid"]]
        or spec.get("driver") != "gpu.nvidia.com"
        or spec.get("nodeName") != host["name"]
        or spec["pool"]["name"] != host["name"]
        or spec["pool"]["resourceSliceCount"] != 1
    ):
        raise ValueError("GPU ResourceSlice identity changed")
    devices = [
        d for d in spec["devices"] if d.get("attributes", {}).get("type") == {"string": "gpu"}
    ]
    if len(devices) != 1 or devices[0]["attributes"].get("uuid") != {"string": pin["uuid"]}:
        raise ValueError("enrolled full GPU changed")
    return {"dra_inventory": dict(pin)}
