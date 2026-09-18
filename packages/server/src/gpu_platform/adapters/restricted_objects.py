"""Private bounded read component. Not registered as an HTTP gateway.

The injected upstream must bind a fixed TLS origin and dedicated identity. This
module receives no user URL, headers, selector, continuation, or credential.
Deployment/provider activation and that network transport remain separate gates.
"""

import re
from dataclasses import dataclass
from typing import Protocol

from gpu_platform.domain.models import Problem


class ObjectUpstream(Protocol):
    def get(self, path: str) -> dict: ...


@dataclass(frozen=True)
class ObjectBinding:
    source_id: str
    cluster_uid: str
    namespace: str
    namespace_uid: str

    def __post_init__(self):
        if not re.fullmatch(r"[a-z0-9]([-a-z0-9]{0,61}[a-z0-9])?", self.namespace):
            raise ValueError("invalid pinned namespace")


class RestrictedObjectReader:
    def __init__(self, binding: ObjectBinding, upstream: ObjectUpstream, authority):
        self.binding, self.upstream, self.authority = binding, upstream, authority

    @staticmethod
    def invalid():
        return Problem("InvalidObjectSnapshot", 502, "조회 응답의 신원/형식을 확인할 수 없습니다.")

    def get(self, path):
        try:
            result = self.upstream.get(path)
        except Exception:
            raise Problem("ObjectUpstreamUnavailable", 503, "객체 조회에 실패했습니다.") from None
        if not isinstance(result, dict):
            raise self.invalid()
        return result

    def scope(self):
        for name, uid in (
            ("kube-system", self.binding.cluster_uid),
            (self.binding.namespace, self.binding.namespace_uid),
        ):
            meta = self.get("/api/v1/namespaces/" + name).get("metadata")
            if (
                not isinstance(meta, dict)
                or meta.get("uid") != uid
                or meta.get("deletionTimestamp")
            ):
                raise self.invalid()

    def checked(self, token, lease_id, attempt_id):
        proof = self.authority.read(token, lease_id, attempt_id)
        if any(
            str(proof[k]) != getattr(self.binding, k)
            for k in ("source_id", "cluster_uid", "namespace", "namespace_uid")
        ):
            raise Problem("ObjectTargetMismatch", 403, "고정 조회 대상과 다릅니다.")
        return proof

    def read(self, token, lease_id, attempt_id, resource, object_uid=None):
        if resource not in {"jobs", "pods"}:
            raise Problem("UnsupportedObjectResource", 400, "Job/Pod 요약만 지원합니다.")
        proof = self.checked(token, lease_id, attempt_id)
        allowed = {str(e["object_uid"]): e for e in proof["items"] if e["resource"] == resource}
        if object_uid is not None:
            allowed = {k: v for k, v in allowed.items() if k == str(object_uid)}
            if not allowed:
                raise Problem("NotFound", 404, "접근 가능한 객체 증거가 없습니다.")
        if not allowed:
            return {"items": [], "live_observation": False}
        self.scope()
        prefix = "/apis/batch/v1" if resource == "jobs" else "/api/v1"
        page = self.get(f"{prefix}/namespaces/{self.binding.namespace}/{resource}?limit=1000")
        result = self.select(page, resource, allowed)
        self.scope()
        current = self.checked(token, lease_id, attempt_id)
        if current != proof:
            raise Problem("ObjectAuthorityChanged", 403, "조회 도중 권한/증거가 변경되었습니다.")
        if object_uid is not None and not result:
            raise Problem("NotFound", 404, "해당 UID의 객체를 관측하지 못했습니다.")
        return {"items": result, "live_observation": True}

    def select(self, page, resource, allowed):
        kind, version = ("Job", "batch/v1") if resource == "jobs" else ("Pod", "v1")
        items, metadata = page.get("items"), page.get("metadata", {})
        if (
            page.get("kind") != kind + "List"
            or page.get("apiVersion") != version
            or not isinstance(items, list)
            or len(items) > 1000
            or not isinstance(metadata, dict)
            or metadata.get("continue")
        ):
            raise self.invalid()
        result, seen = [], set()
        for obj in items:
            if not isinstance(obj, dict) or not isinstance(obj.get("metadata"), dict):
                raise self.invalid()
            meta = obj["metadata"]
            uid = meta.get("uid")
            if not isinstance(uid, str):
                raise self.invalid()
            if uid not in allowed:
                continue
            if uid in seen or meta.get("namespace") != self.binding.namespace:
                raise self.invalid()
            seen.add(uid)
            if resource == "pods":
                refs = meta.get("ownerReferences", [])
                if not isinstance(refs, list) or len(refs) > 32:
                    raise self.invalid()
                controllers = [
                    r for r in refs if isinstance(r, dict) and r.get("controller") is True
                ]
                if (
                    len(controllers) != 1
                    or controllers[0].get("uid") != str(allowed[uid]["job_uid"])
                    or controllers[0].get("kind") != "Job"
                    or controllers[0].get("apiVersion") != "batch/v1"
                ):
                    raise self.invalid()
            # Kubernetes typed lists omit TypeMeta on individual items. Only
            # inherit absent fields after validating the enclosing list type;
            # explicit conflicting or null item types still fail projection.
            typed = {"kind": kind, "apiVersion": version, **obj}
            result.append(self.project(typed, resource))
        return result

    def watch_list(self, token, lease_id, attempt_id, resource):
        proof = self.checked(token, lease_id, attempt_id)
        self.scope()
        prefix = "/apis/batch/v1" if resource == "jobs" else "/api/v1"
        page = self.get(f"{prefix}/namespaces/{self.binding.namespace}/{resource}?limit=1000")
        allowed = {str(e["object_uid"]): e for e in proof["items"] if e["resource"] == resource}
        items = self.select(page, resource, allowed)
        rv = page.get("metadata", {}).get("resourceVersion")
        if not isinstance(rv, str) or not re.fullmatch(r"[0-9]{1,32}", rv):
            raise self.invalid()
        self.scope()
        if self.checked(token, lease_id, attempt_id) != proof:
            raise self.invalid()
        return {"items": items, "resourceVersion": rv}

    def project(self, obj, resource):
        kind, version = ("Job", "batch/v1") if resource == "jobs" else ("Pod", "v1")
        meta, status = obj["metadata"], obj.get("status", {})
        if (
            obj.get("kind") != kind
            or obj.get("apiVersion") != version
            or not isinstance(status, dict)
            or not isinstance(meta.get("name"), str)
            or not re.fullmatch(r"[a-z0-9][a-z0-9.-]{0,252}", meta["name"])
            or not isinstance(meta.get("resourceVersion"), str)
            or not re.fullmatch(r"[0-9]{1,32}", meta["resourceVersion"])
        ):
            raise self.invalid()
        summary: dict[str, str | int] = {}
        if resource == "pods":
            phase = status.get("phase")
            if phase is not None:
                if not isinstance(phase, str) or phase not in {
                    "Pending",
                    "Running",
                    "Succeeded",
                    "Failed",
                    "Unknown",
                }:
                    raise self.invalid()
                summary["phase"] = phase
        else:
            for key in ("active", "succeeded", "failed", "ready"):
                if key in status:
                    value = status[key]
                    if type(value) is not int or not 0 <= value <= 2**31 - 1:
                        raise self.invalid()
                    summary[key] = value
        return {
            "apiVersion": version,
            "kind": kind,
            "metadata": {k: meta[k] for k in ("name", "namespace", "uid", "resourceVersion")},
            "status": summary,
        }
