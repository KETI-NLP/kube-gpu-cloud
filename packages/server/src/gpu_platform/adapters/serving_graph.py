"""Read-only, bounded Kubernetes graph reader. Readiness alone is never model evidence."""

import re
from uuid import UUID

from gpu_platform_evidence import canonical, digest

from gpu_platform.adapters.lws import LWS_LABEL, name, observe
from gpu_platform.adapters.lws_runtime import (
    SCOPE,
    LwsRuntime,
    manifest,
    projected,
    projected_lws,
    projected_resources,
)
from gpu_platform.domain.serving_acceptance import EngineConfiguration
from gpu_platform.domain.serving_execution import group_name


def metadata(obj, api, kind, namespace=None):
    if obj.get("apiVersion", api) != api or obj.get("kind", kind) != kind:
        raise ValueError("object type mismatch")
    meta = obj["metadata"]
    if str(UUID(meta["uid"])) != meta["uid"] or meta.get("deletionTimestamp"):
        raise ValueError("invalid or deleting object")
    name(meta["name"])
    if namespace is not None and meta.get("namespace") != namespace:
        raise ValueError("namespace mismatch")
    if not isinstance(meta.get("resourceVersion"), str) or not meta["resourceVersion"]:
        raise ValueError("object version required")
    return meta


class ServingGraphReader:
    """get(path) must use an independently authorized fixed-origin, bounded TLS transport.

    No exec, logs, mutation, user URL or kubeconfig is accepted. Typed lists are complete
    namespace snapshots: pagination is rejected, never interpreted as absence.
    """

    def __init__(self, upstream):
        self.upstream = upstream

    def get(self, path):
        obj = self.upstream.get(path)
        if not isinstance(obj, dict) or len(canonical(obj)) > 2**20:
            raise ValueError("bounded object required")
        return obj

    def listing(self, path, api, kind):
        obj = self.get(path + "?limit=128")
        if obj.get("apiVersion") != api or obj.get("kind") != kind + "List":
            raise ValueError("typed list required")
        meta = obj.get("metadata", {})
        if meta.get("continue") or meta.get("remainingItemCount", 0) != 0:
            raise ValueError("incomplete graph")
        items = obj["items"]
        if not isinstance(items, list) or len(items) > 128:
            raise ValueError("graph too large")
        return items

    def __call__(self, configuration, group):
        c = EngineConfiguration.model_validate(configuration)
        b = group["binding"]
        ns = name(b["namespace"])
        ranks = b["ranks"]
        if (
            str(c.group_id) != str(group["id"])
            or str(c.lws_uid) != str(group["lws_uid"])
            or str(c.cluster_uid) != b["cluster_uid"]
            or str(c.namespace_uid) != b["namespace_uid"]
            or len(ranks) != 2
            or {r["node_uid"] for r in ranks} != set(map(str, c.node_uids))
            or len({r["node_name"] for r in ranks}) != 2
        ):
            raise ValueError("configuration/group mismatch")
        scope = []
        for ns_name, uid in (("kube-system", c.cluster_uid), (ns, c.namespace_uid)):
            obj = self.get("/api/v1/namespaces/" + ns_name)
            meta = metadata(obj, "v1", "Namespace")
            if meta["uid"] != str(uid) or meta["name"] != ns_name:
                raise ValueError("namespace identity changed")
            if ns_name == ns and meta.get("annotations", {}).get(SCOPE) != b["scope_id"]:
                raise ValueError("namespace ownership changed")
            scope.append({"uid": meta["uid"], "version": meta["resourceVersion"]})
        nodes = {}
        for rank in ranks:
            node_name = name(rank["node_name"])
            obj = self.get("/api/v1/nodes/" + node_name)
            meta = metadata(obj, "v1", "Node")
            conditions = obj.get("status", {}).get("conditions", [])
            state = {v["type"]: v["status"] for v in conditions}
            if (
                meta["uid"] != rank["node_uid"]
                or meta["name"] != node_name
                or meta.get("labels", {}).get("kubernetes.io/arch") != rank["architecture"]
                or len(state) != len(conditions)
                or state.get("Ready") != "True"
                or any(
                    state.get(k) != "False"
                    for k in ("DiskPressure", "MemoryPressure", "PIDPressure")
                )
                or obj.get("spec", {}).get("unschedulable")
                or obj.get("spec", {}).get("taints")
            ):
                raise ValueError("node identity/health changed")
            nodes[node_name] = {"uid": meta["uid"], "version": meta["resourceVersion"]}
        lws = self.get(LwsRuntime.path(group) + "/" + group_name(group["id"]))
        meta = metadata(lws, "leaderworkerset.x-k8s.io/v1", "LeaderWorkerSet", ns)
        LwsRuntime.owned(group, lws)
        if meta["uid"] != str(c.lws_uid) or not projected_lws(manifest(group), lws):
            raise ValueError("LWS manifest/UID changed")
        sets = self.listing(
            "/apis/apps/v1/namespaces/" + ns + "/statefulsets", "apps/v1", "StatefulSet"
        )
        pods = self.listing("/api/v1/namespaces/" + ns + "/pods", "v1", "Pod")
        objects = {meta["uid"]: (lws, "leaderworkerset.x-k8s.io/v1", "LeaderWorkerSet")}
        for items, api, kind in ((sets, "apps/v1", "StatefulSet"), (pods, "v1", "Pod")):
            for obj in items:
                uid = obj["metadata"]["uid"]
                if uid in objects:
                    raise ValueError("duplicate UID")
                objects[uid] = (obj, api, kind)

        def chain(uid):
            result = []
            while uid != str(c.lws_uid):
                if uid in result or uid not in objects:
                    return None
                result.append(uid)
                obj, _, _ = objects[uid]
                owners = [
                    o
                    for o in obj["metadata"].get("ownerReferences", [])
                    if o.get("controller") is True
                ]
                if len(owners) != 1 or owners[0].get("uid") not in objects:
                    return None
                owner = owners[0]
                parent, api, kind = objects[owner["uid"]]
                if (owner.get("apiVersion"), owner.get("kind"), owner.get("name")) != (
                    api,
                    kind,
                    parent["metadata"]["name"],
                ):
                    return None
                uid = owner["uid"]
            return [*result, uid]

        selected = set()
        bound = []
        for uid, (obj, _, kind) in objects.items():
            path = chain(uid)
            claims = obj["metadata"].get("labels", {}).get(LWS_LABEL) == meta["name"]
            if claims and path is None:
                raise ValueError("orphan/conflicting owner graph")
            if path is not None:
                selected.update(path)
                if kind == "Pod":
                    bound.append(obj)
        for uid in selected:
            obj, api, kind = objects[uid]
            metadata(obj, api, kind, ns)
        for uid, (obj, _, _) in objects.items():
            if uid not in selected and any(
                owner.get("uid") in selected for owner in obj["metadata"].get("ownerReferences", [])
            ):
                raise ValueError("ambiguous descendant ownership")
        if len(bound) != 2 or observe(lws, str(c.lws_uid), sets, pods)["state"] != "GroupReady":
            raise ValueError("exactly two ready ranks required")
        images = dict(zip(map(str, c.node_uids), c.image_sha256, strict=True))
        measured = []
        for pod in bound:
            index = int(pod["metadata"]["labels"]["leaderworkerset.sigs.k8s.io/worker-index"])
            node_name = pod["spec"]["nodeName"]
            if node_name != ranks[index]["node_name"]:
                raise ValueError("rank/node mismatch")
            containers = pod["spec"]["containers"]
            statuses = pod["status"]["containerStatuses"]
            if len(containers) != 1 or containers[0]["name"] != "engine" or len(statuses) != 1:
                raise ValueError("single engine container required")
            template = "leaderTemplate" if index == 0 else "workerTemplate"
            expected = manifest(group)["spec"]["leaderWorkerTemplate"][template]["spec"][
                "containers"
            ][0]
            expected_pod = manifest(group)["spec"]["leaderWorkerTemplate"][template]["spec"]
            if pod["spec"].get("resourceClaims", []) != expected_pod.get("resourceClaims", []):
                raise ValueError("engine GPU claim changed")
            if (
                any(
                    not (projected_resources if key == "resources" else projected)(
                        expected[key], containers[0].get(key)
                    )
                    for key in (
                        "image",
                        "command",
                        "args",
                        "resources",
                        "securityContext",
                        "volumeMounts",
                    )
                )
                or pod["spec"].get("initContainers")
                or pod["spec"].get("ephemeralContainers")
            ):
                raise ValueError("engine pod specification changed")
            status = statuses[0]
            pod_conditions = pod["status"].get("conditions", [])
            pod_state = {v["type"]: v["status"] for v in pod_conditions}
            if len(pod_state) != len(pod_conditions) or pod_state.get("Ready") != "True":
                raise ValueError("ambiguous Pod readiness")
            image_id = status["imageID"]
            expected_image = images[nodes[node_name]["uid"]]
            # Only digest-bearing CRI image IDs; tags and arbitrary suffixes are not evidence.
            if not re.fullmatch(r"(?:[a-zA-Z0-9./_:-]+@)?sha256:" + expected_image, image_id):
                raise ValueError("runtime image digest mismatch")
            if (
                status["name"] != "engine"
                or status.get("ready") is not True
                or set(status.get("state", {})) != {"running"}
                or not re.fullmatch(r"[a-z0-9-]+://[^\s]{1,480}", status["containerID"])
                or type(status.get("restartCount")) is not int
                or not 0 <= status["restartCount"] < 2**31
            ):
                raise ValueError("engine generation unverified")
            measured.append(
                {
                    "rank": index,
                    "pod_uid": pod["metadata"]["uid"],
                    "node_uid": nodes[node_name]["uid"],
                    "container_id": status["containerID"],
                    "restart_count": status["restartCount"],
                    "image_sha256": expected_image,
                }
            )
        return {
            "scope": scope,
            "nodes": nodes,
            "objects": [
                {
                    "uid": uid,
                    "version": objects[uid][0]["metadata"]["resourceVersion"],
                    "sha256": digest(objects[uid][0]),
                }
                for uid in sorted(selected)
            ],
            "ranks": sorted(measured, key=lambda r: r["rank"]),
        }
