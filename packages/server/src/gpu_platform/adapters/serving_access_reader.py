"""Live metadata-only LWS descendants, with fixed scope and repeated UID-chain checks."""

import re
from uuid import UUID

from gpu_platform_evidence import canonical

from gpu_platform.adapters.lws import LWS_LABEL
from gpu_platform.adapters.serving_access_provider import GROUP
from gpu_platform.adapters.serving_graph import ServingGraphReader, metadata
from gpu_platform.domain.models import Problem
from gpu_platform.domain.serving_execution import group_name

TYPES = {
    "leaderworkersets": (GROUP + "/v1", "LeaderWorkerSet"),
    "statefulsets": ("apps/v1", "StatefulSet"),
    "pods": ("v1", "Pod"),
}


class RestrictedServingReader:
    def __init__(self, binding, upstream, authority):
        self.binding, self.upstream, self.authority = binding, upstream, authority

    def checked(self, token, lease_id, attempt_id):
        proof = self.authority.read(token, lease_id, attempt_id)
        if proof.get("target_kind") != "serving-group" or any(
            str(proof.get(k)) != self.binding[k]
            for k in (
                "project_id",
                "serving_group_id",
                "serving_lws_uid",
                "cluster_uid",
                "namespace",
                "namespace_uid",
            )
        ):
            raise Problem("ObjectTargetMismatch", 403, "승인된 중앙 LWS 대상이 다릅니다.")
        return proof

    def snapshot(self):
        b = self.binding
        reader = ServingGraphReader(self.upstream)
        ns, root = b["namespace"], b["serving_lws_uid"]
        scope = []
        for name, uid in (("kube-system", b["cluster_uid"]), (ns, b["namespace_uid"])):
            obj = reader.get("/api/v1/namespaces/" + name)
            meta = metadata(obj, "v1", "Namespace")
            if meta["name"] != name or meta["uid"] != uid:
                raise ValueError("namespace identity changed")
            scope.append(meta["uid"])
        root_name = group_name(UUID(b["serving_group_id"]))
        lws = reader.get(f"/apis/{GROUP}/v1/namespaces/{ns}/leaderworkersets/{root_name}")
        meta = metadata(lws, *TYPES["leaderworkersets"], ns)
        if meta["uid"] != root or meta["name"] != root_name:
            raise ValueError("LWS replaced")
        objects = {root: (lws, "leaderworkersets")}
        for resource in ("statefulsets", "pods"):
            version, kind = TYPES[resource]
            prefix = "/api/v1" if resource == "pods" else "/apis/apps/v1"
            for obj in reader.listing(f"{prefix}/namespaces/{ns}/{resource}", version, kind):
                meta = metadata(obj, version, kind, ns)
                if meta["uid"] in objects:
                    raise ValueError("duplicate UID")
                objects[meta["uid"]] = (obj, resource)

        def chain(uid):
            seen = set()
            while uid != root:
                if uid in seen or uid not in objects:
                    return False
                seen.add(uid)
                obj, _ = objects[uid]
                refs = obj["metadata"].get("ownerReferences", [])
                if (
                    not isinstance(refs, list)
                    or len(refs) > 32
                    or any(not isinstance(r, dict) for r in refs)
                ):
                    raise ValueError("malformed owner references")
                controllers = [r for r in refs if r.get("controller") is True]
                if len(controllers) != 1:
                    return False
                owner = controllers[0]
                if owner.get("uid") not in objects:
                    return False
                parent, resource = objects[owner["uid"]]
                api, kind = TYPES[resource]
                if (owner.get("apiVersion"), owner.get("kind"), owner.get("name")) != (
                    api,
                    kind,
                    parent["metadata"]["name"],
                ):
                    return False
                uid = owner["uid"]
            return True

        selected = {uid: value for uid, value in objects.items() if chain(uid)}
        # A malformed edge to a selected object is a conflict, not an unrelated object.
        for uid, (obj, _) in objects.items():
            if uid not in selected and (
                obj["metadata"].get("labels", {}).get(LWS_LABEL) == root_name
                or any(r.get("uid") in selected for r in obj["metadata"].get("ownerReferences", []))
            ):
                raise ValueError("conflicting descendant ownership")
        return scope, selected

    @staticmethod
    def project(obj, resource):
        version, kind = TYPES[resource]
        meta, status = obj["metadata"], obj.get("status", {})
        if not isinstance(status, dict) or not re.fullmatch(
            r"[0-9]{1,32}", meta["resourceVersion"]
        ):
            raise ValueError("invalid status/version")
        summary = {}
        if resource == "pods":
            phase = status.get("phase")
            if phase is not None:
                if phase not in ("Pending", "Running", "Succeeded", "Failed", "Unknown"):
                    raise ValueError("invalid phase")
                summary["phase"] = phase
        else:
            for key in ("replicas", "readyReplicas", "currentReplicas", "updatedReplicas"):
                if key in status:
                    value = status[key]
                    if type(value) is not int or not 0 <= value < 2**31:
                        raise ValueError("invalid replica count")
                    summary[key] = value
        return dict(
            apiVersion=version,
            kind=kind,
            metadata={k: meta[k] for k in ("name", "namespace", "uid", "resourceVersion")},
            status=summary,
        )

    def read(self, token, lease_id, attempt_id, resource):
        if resource not in TYPES:
            raise Problem(
                "UnsupportedObjectResource", 400, "LWS/StatefulSet/Pod 요약만 지원합니다."
            )
        proof = self.checked(token, lease_id, attempt_id)
        if not any(
            i["resource"] == "leaderworkersets"
            and str(i["object_uid"]) == self.binding["serving_lws_uid"]
            for i in proof["items"]
        ):
            raise Problem("ObjectIdentityConflict", 409, "원래 LWS UID receipt가 필요합니다.")
        try:
            first = self.snapshot()
            items = [
                self.project(obj, r) for _, (obj, r) in sorted(first[1].items()) if r == resource
            ]
            if canonical(first) != canonical(self.snapshot()):
                raise ValueError("graph changed during read")
        except Problem:
            raise
        except (ValueError, TypeError, KeyError, AttributeError, RecursionError):
            raise Problem(
                "InvalidServingSnapshot", 502, "현재 LWS UID 연결을 검증하지 못했습니다."
            ) from None
        if proof != self.checked(token, lease_id, attempt_id):
            raise Problem("ObjectAuthorityChanged", 403, "조회 중 승인/증거가 변경되었습니다.")
        return dict(items=items, live_observation=True)
