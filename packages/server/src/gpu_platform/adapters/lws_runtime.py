"""Scoped LWS I/O; structural readiness and API absence are never release evidence."""

import copy
import hashlib
import json
import ssl
import time
from datetime import UTC, datetime
from decimal import localcontext
from importlib.resources import files
from pathlib import Path
from urllib.parse import urlsplit
from uuid import UUID

import httpx

from gpu_platform.adapters.lws import compile_group, observe
from gpu_platform.domain.models import Problem
from gpu_platform.domain.serving_execution import group_name

OWNER = "gpu-platform.dev/group-attempt"
SCOPE = "gpu-platform.dev/serving-scope"
DIGEST = "gpu-platform.dev/manifest-sha256"


class LwsHTTPS:
    """Explicit fixed-origin TLS with a bounded, privately stored service-account credential."""

    def __init__(self, server, ca_file, ca_sha256, token_file, *, ca_pem=None):
        parsed = urlsplit(server)
        if (
            parsed.scheme != "https"
            or not parsed.hostname
            or parsed.username
            or parsed.password
            or parsed.path not in {"", "/"}
            or parsed.query
            or parsed.fragment
        ):
            raise ValueError("explicit HTTPS origin required")
        ca_bytes = Path(ca_file).read_bytes() if ca_pem is None else ca_pem
        if hashlib.sha256(ca_bytes).hexdigest() != ca_sha256:
            raise ValueError("CA pin mismatch")
        self.ca_sha256 = ca_sha256
        self.token_file = Path(token_file)
        self.http = httpx.Client(
            base_url=server.rstrip("/") + "/",
            verify=ssl.create_default_context(cadata=ca_bytes.decode("ascii")),
            trust_env=False,
            follow_redirects=False,
            timeout=10,
        )

    def close(self):
        self.http.close()

    def request(self, method, path, body=None):
        started = time.monotonic()
        if (
            method not in {"GET", "POST", "DELETE"}
            or not path.startswith(("/api/", "/apis/"))
            or ".." in path
        ):
            raise ValueError("unsupported request")
        if self.token_file.stat().st_mode & 0o077:
            raise ValueError("private credential file required")
        with self.token_file.open() as token_stream:
            token = token_stream.read(16385).strip()
        if not token or len(token) > 16384 or any(c.isspace() for c in token):
            raise ValueError("invalid credential file")
        with self.http.stream(
            method,
            path.lstrip("/"),
            json=body,
            headers={
                "Authorization": "Bearer " + token,
                "Accept": "application/json",
                "Accept-Encoding": "identity",
            },
        ) as response:
            read_not_found = method == "GET" and response.status_code == 404
            if response.status_code not in {200, 201, 202} and not read_not_found:
                return response.status_code, {}
            if response.headers.get("Content-Encoding", "identity") != "identity":
                if read_not_found:
                    return 404, {}
                raise Problem("ServingResponseEncoding", 502, "실행 API 응답 인코딩이 다릅니다.")
            if (
                response.headers.get("Content-Type", "").split(";", 1)[0].strip()
                != "application/json"
            ):
                if read_not_found:
                    return 404, {}
                raise Problem("ServingResponseType", 502, "실행 API JSON 응답이 필요합니다.")
            data = bytearray()
            for part in response.iter_raw():
                if time.monotonic() - started > 10:
                    raise Problem("ServingResponseTimeout", 504, "실행 API 응답 기한을 넘었습니다.")
                data.extend(part)
                if len(data) > 2**20:
                    raise Problem(
                        "ServingResponseTooLarge", 502, "실행 API 응답 한도를 넘었습니다."
                    )
            value = json.loads(data)
            if not isinstance(value, dict):
                raise ValueError("object response required")
            return response.status_code, value


def manifest(group):
    if "compiled_manifest" in group:
        return copy.deepcopy(group["compiled_manifest"])
    b = group["binding"]
    body = compile_group(b["namespace"], group_name(group["id"]), b["queue"], b["ranks"])
    body["metadata"]["annotations"][OWNER] = str(group["id"])
    guard = files("gpu_platform.domain").joinpath("serving_guard.py").read_text()
    for key in ("leaderTemplate", "workerTemplate"):
        c = body["spec"]["leaderWorkerTemplate"][key]["spec"]["containers"][0]
        c["args"] = [str(group["deadline"].timestamp()), *c["command"], *c["args"]]
        c["command"] = ["python3", "-u", "-c", guard]
        c["env"].append(
            {"name": "VLLM_HOST_IP", "valueFrom": {"fieldRef": {"fieldPath": "status.podIP"}}}
        )
    body["metadata"]["annotations"][DIGEST] = hashlib.sha256(
        json.dumps(body, sort_keys=True, separators=(",", ":")).encode()
    ).hexdigest()
    return body


class LwsRuntime:
    def __init__(self, api):
        self.api = api

    def get(self, path):
        status, value = self.api.request("GET", path)
        if status != 200:
            raise Problem("ServingScopeUnavailable", 503, "고정 실행 범위를 확인할 수 없습니다.")
        return value

    def scope(self, group, *, launch=False):
        b = group["binding"]
        for path, uid in [
            ("/api/v1/namespaces/kube-system", b["cluster_uid"]),
            ("/api/v1/namespaces/" + b["namespace"], b["namespace_uid"]),
        ]:
            obj = self.get(path)
            if obj["metadata"]["uid"] != uid or obj["metadata"].get("deletionTimestamp"):
                raise Problem("ServingScopeChanged", 409, "실행 범위 UID가 변경되었습니다.")
        if obj["metadata"].get("annotations", {}).get(SCOPE) != b["scope_id"]:
            raise Problem("ServingScopeChanged", 409, "실행 범위 소유권이 다릅니다.")
        if not launch:
            return
        queue = self.get("/apis/scheduling.volcano.sh/v1beta1/queues/" + b["queue"])
        if queue["metadata"]["uid"] != b["queue_uid"] or queue["metadata"].get("deletionTimestamp"):
            raise Problem("ServingScopeChanged", 409, "Queue UID가 변경되었습니다.")
        for rank in b["ranks"]:
            node = self.get("/api/v1/nodes/" + rank["node_name"])
            conditions = {
                c["type"]: c["status"] for c in node.get("status", {}).get("conditions", [])
            }
            if (
                node["metadata"]["uid"] != rank["node_uid"]
                or node["metadata"].get("labels", {}).get("kubernetes.io/arch")
                != rank["architecture"]
                or conditions.get("Ready") != "True"
                or any(
                    conditions.get(c) != "False"
                    for c in ("DiskPressure", "MemoryPressure", "PIDPressure")
                )
                or node.get("spec", {}).get("unschedulable")
                or node.get("spec", {}).get("taints")
            ):
                raise Problem("ServingNodeUnavailable", 409, "고정 노드 신원/상태가 다릅니다.")

    @staticmethod
    def path(group):
        return (
            "/apis/leaderworkerset.x-k8s.io/v1/namespaces/"
            + group["binding"]["namespace"]
            + "/leaderworkersets"
        )

    @staticmethod
    def owned(group, obj):
        meta = obj.get("metadata", {})
        if (
            obj.get("apiVersion") != "leaderworkerset.x-k8s.io/v1"
            or obj.get("kind") != "LeaderWorkerSet"
            or meta.get("name") != group_name(group["id"])
            or meta.get("namespace") != group["binding"]["namespace"]
            or meta.get("annotations", {}).get(OWNER) != str(group["id"])
            or meta.get("annotations", {}).get(DIGEST)
            != manifest(group)["metadata"]["annotations"][DIGEST]
        ):
            raise Problem("ServingOwnershipChanged", 409, "실행 객체 소유권이 다릅니다.")
        UUID(meta["uid"])

    def create(self, group):
        if "user_runtime" in group["binding"]:
            # The legacy transport validates trial scope only, not user PVC/Secret/network
            # dependencies. A generic launch authority cannot bypass this boundary.
            raise Problem(
                "UserServingRuntimeNotAccepted",
                409,
                "사용자 참조·네트워크·gateway 실행 수용이 필요합니다.",
            )
        self.scope(group, launch=True)
        now = datetime.now(UTC)
        if (
            not now < group["start_before"] < group["deadline"]
            or (group["deadline"] - now).total_seconds() > 900
        ):
            raise Problem("StartWindowExpired", 409, "실행 시작 창이 만료되었습니다.")
        path = self.path(group)
        status, _ = self.api.request("GET", path + "/" + group_name(group["id"]))
        if status != 404:
            raise Problem("ServingNameOccupied", 409, "실행 이름이 비어 있음을 확인할 수 없습니다.")
        status, obj = self.api.request("POST", path, manifest(group))
        if status != 201:
            raise Problem("ServingCreateUnverified", 503, "실행 생성 결과가 미확정입니다.")
        self.owned(group, obj)
        if not projected_lws(manifest(group), obj):
            raise Problem("ServingManifestChanged", 409, "생성된 실행 명세가 고정 계획과 다릅니다.")
        return {"lws_uid": str(UUID(obj["metadata"]["uid"]))}

    def delete(self, group):
        self.scope(group)
        if group["lws_uid"] is None:
            raise Problem("ServingUidMissing", 409, "삭제할 UID의 생성 증거가 필요합니다.")
        name = group_name(group["id"])
        target = f"{self.path(group)}/{name}"
        status, obj = self.api.request("GET", target)
        if status != 404:
            if status != 200 or obj.get("metadata", {}).get("uid") != str(group["lws_uid"]):
                raise Problem(
                    "ServingUidChanged", 409, "같은 이름의 다른 실행 객체를 삭제할 수 없습니다."
                )
            self.owned(group, obj)
            status, _ = self.api.request(
                "DELETE",
                target,
                {
                    "apiVersion": "v1",
                    "kind": "DeleteOptions",
                    "propagationPolicy": "Foreground",
                    "preconditions": {"uid": str(group["lws_uid"])},
                },
            )
            if status not in {200, 202, 404}:
                raise Problem("ServingDeleteUnverified", 503, "삭제 응답이 미확정입니다.")
            status, obj = self.api.request("GET", target)
        if not self._named_absence(status, obj, name):
            raise Problem("ServingDeleteUnverified", 503, "객체 삭제 완료가 확인되지 않았습니다.")
        self.scope(group)
        return {"api_absent": True}

    @staticmethod
    def _named_absence(status, result, name):
        details = result.get("details")
        return (
            status == 404
            and result.get("apiVersion") == "v1"
            and result.get("kind") == "Status"
            and result.get("status") == "Failure"
            and result.get("reason") == "NotFound"
            and result.get("code") == 404
            and isinstance(details, dict)
            and details.get("group") == "leaderworkerset.x-k8s.io"
            and details.get("kind") == "leaderworkersets"
            and details.get("name") == name
        )

    def observe_delete_absence(self, group):
        """Read the original scope and name without issuing another deletion."""
        self.scope(group)
        if group["lws_uid"] is None:
            return False
        name = group_name(group["id"])
        status, result = self.api.request("GET", f"{self.path(group)}/{name}")
        if not self._named_absence(status, result, name):
            return False
        self.scope(group)
        return True

    def observe(self, group):
        self.scope(group)
        obj = self.get(self.path(group) + "/" + group_name(group["id"]))
        self.owned(group, obj)
        if obj["metadata"]["uid"] != str(group["lws_uid"]):
            raise Problem("ServingUidChanged", 409, "실행 객체 UID가 변경되었습니다.")
        ns = group["binding"]["namespace"]
        sets = self.get("/apis/apps/v1/namespaces/" + ns + "/statefulsets")["items"]
        pods = self.get("/api/v1/namespaces/" + ns + "/pods")["items"]
        result = observe(obj, str(group["lws_uid"]), sets, pods)
        if len(result["pod_uids"]) > 16:
            raise Problem("ServingGraphTooLarge", 409, "예상 실행 객체 수를 넘었습니다.")
        latest = self.get(self.path(group) + "/" + group_name(group["id"]))
        if latest["metadata"]["uid"] != obj["metadata"]["uid"] or latest["metadata"].get(
            "generation"
        ) != obj["metadata"].get("generation"):
            raise Problem("ServingUidChanged", 409, "관측 중 실행 객체가 변경되었습니다.")
        return {**result, "lws_uid": str(group["lws_uid"])}


def projected(expected, actual):
    if isinstance(expected, dict):
        return isinstance(actual, dict) and all(
            k in actual and projected(v, actual[k]) for k, v in expected.items()
        )
    if isinstance(expected, list):
        return (
            isinstance(actual, list)
            and len(expected) == len(actual)
            and all(projected(a, b) for a, b in zip(expected, actual, strict=True))
        )
    return type(actual) is type(expected) and actual == expected


def _cpu_projection(expected, actual):
    """Only container resource CPU spelling, using the existing exact parser.

    Kubernetes serializes 1000m as 1. No float tolerance, missing CPU, changed
    amount, other resource/value normalization, authority or accounting here.
    """
    from gpu_platform.domain.serving_resource_budget import quantity

    if not isinstance(expected, dict) or not isinstance(actual, dict):
        return None
    if expected.get("claims", []) != actual.get("claims", []):
        return None
    if expected.get("claims") and any(
        k not in expected[field] for field in ("requests", "limits") for k in actual.get(field, {})
    ):
        return None
    actual = copy.deepcopy(actual)
    for field in ("requests", "limits"):
        wanted = expected.get(field)
        if isinstance(wanted, dict) and "cpu" in wanted:
            observed = actual.get(field)
            if not isinstance(observed, dict) or "cpu" not in observed:
                return None
            try:
                # <=64-byte parser inputs and exponent <=18: keep every digit,
                # never inherit Decimal's rounded 28-digit default context.
                with localcontext() as context:
                    context.prec = 128
                    if quantity(wanted["cpu"]) != quantity(observed["cpu"]):
                        return None
            except (ValueError, ArithmeticError):
                return None
            observed["cpu"] = wanted["cpu"]
    return actual


def projected_resources(expected, actual):
    """Explicit engine resources context; all other fields keep strict projection."""
    normalized = _cpu_projection(expected, actual)
    return normalized is not None and projected(expected, normalized)


def projected_lws(expected, actual):
    """Exact LWS projection, except equal CPU quantities in its two Pod templates.

    Preserve the original manifest/hash and actual response. A positive is only
    object correspondence, never a launch/fence/physical return/usage grant.
    """
    actual = copy.deepcopy(actual)
    try:
        for role in ("leaderTemplate", "workerTemplate"):
            source_spec = expected["spec"]["leaderWorkerTemplate"][role]["spec"]
            actual_spec = actual["spec"]["leaderWorkerTemplate"][role]["spec"]
            if source_spec.get("resourceClaims", []) != actual_spec.get("resourceClaims", []):
                return False
            wanted = source_spec["containers"]
            observed = actual["spec"]["leaderWorkerTemplate"][role]["spec"]["containers"]
            if not isinstance(wanted, list) or not isinstance(observed, list):
                return False
            if len(wanted) != len(observed):
                return False
            for container, peer in zip(wanted, observed, strict=True):
                normalized = _cpu_projection(container["resources"], peer["resources"])
                if normalized is None:
                    return False
                peer["resources"] = normalized
    except (KeyError, TypeError):
        return False
    return projected(expected, actual)
