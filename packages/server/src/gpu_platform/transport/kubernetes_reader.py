"""Small JSON-only Kubernetes read surface; every request rechecks authority."""

import re
from uuid import UUID

from fastapi import Header, Request
from fastapi.responses import JSONResponse
from pydantic import BaseModel, ConfigDict

from gpu_platform.domain.models import Problem
from gpu_platform.modules.identity.cluster_ports import CLUSTER_AUDIENCE
from gpu_platform.transport.access_credentials import CredentialResponse


class GatewayView(BaseModel):
    server: str
    certificate_authority_data: str
    namespace: str
    lease_id: UUID
    attempt_id: UUID


class GatewayCredentialRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")
    server: str
    certificate_authority_data: str


def status_response(code, reason, message):
    return JSONResponse(
        {
            "apiVersion": "v1",
            "kind": "Status",
            "status": "Failure",
            "reason": reason,
            "message": message,
            "code": code,
            "metadata": {},
        },
        status_code=code,
        headers={"WWW-Authenticate": "Bearer"} if code == 401 else {},
    )


def discovery(path):
    version = {"groupVersion": "batch/v1", "version": "v1"}
    group = {"name": "batch", "versions": [version], "preferredVersion": version}
    if path == "api":
        return {
            "kind": "APIVersions",
            "apiVersion": "v1",
            "versions": ["v1"],
            "serverAddressByClientCIDRs": [],
        }
    if path == "apis":
        return {"kind": "APIGroupList", "apiVersion": "v1", "groups": [group]}
    if path == "apis/batch":
        return {"kind": "APIGroup", "apiVersion": "v1", **group}
    if path in {"api/v1", "apis/batch/v1"}:
        pod = path == "api/v1"
        return {
            "kind": "APIResourceList",
            "apiVersion": "v1",
            "groupVersion": "v1" if pod else "batch/v1",
            "resources": [
                {
                    "name": "pods" if pod else "jobs",
                    "singularName": "pod" if pod else "job",
                    "namespaced": True,
                    "kind": "Pod" if pod else "Job",
                    "verbs": ["get", "list"],
                    "shortNames": ["po"] if pod else [],
                }
            ],
        }
    return None


def validate_request(request, is_discovery):
    if request.method != "GET":
        raise Problem("MethodNotAllowed", 405, "GET만 지원합니다.")
    if any(h.lower().startswith("impersonate-") for h in request.headers):
        raise Problem("BadRequest", 400, "impersonation은 지원하지 않습니다.")
    # JSON fallback in kubectl's Table/aggregated-discovery Accept is supported.
    accepted = False
    for part in request.headers.get("accept", "*/*").split(","):
        fields = [p.strip() for p in part.split(";")]
        if fields[0] in {"application/json", "*/*"} and all(
            p.startswith("q=") and p != "q=0" for p in fields[1:]
        ):
            accepted = True
    if not accepted:
        raise Problem("NotAcceptable", 406, "JSON 객체만 지원합니다.")
    pairs = list(request.query_params.multi_items())
    if len({k for k, _ in pairs}) != len(pairs):
        raise Problem("BadRequest", 400, "중복 query는 지원하지 않습니다.")
    for key, value in pairs:
        if key == "timeout" and re.fullmatch(r"(?:[1-9]|[1-5][0-9]|60)s", value):
            continue
        if not is_discovery and key == "limit" and re.fullmatch(r"[0-9]{1,4}", value):
            if int(value) <= 1000:
                continue
        raise Problem("BadRequest", 400, "지원하지 않는 query입니다.")


def register_kubernetes_reader(app, manager, run, token, gateway, reader):
    base = "/api/v1/cluster-access-leases/{lease_id}/attempts/{attempt_id}/gateway"

    def configured():
        if gateway is None or reader is None:
            raise Problem("GatewayUnavailable", 503, "TLS gateway가 구성되지 않았습니다.")
        gateway.current()

    def descriptor(authorization, lease_id, attempt_id):
        configured()
        proof = manager.owner_objects(token(authorization), lease_id, attempt_id)
        return gateway.descriptor(lease_id, attempt_id, proof["namespace"])

    @app.get(base, response_model=GatewayView)
    def show(lease_id: UUID, attempt_id: UUID, authorization: str | None = Header(None)):
        return run(lambda: descriptor(authorization, lease_id, attempt_id))

    @app.post(base + ":credential", response_model=CredentialResponse)
    def issue(
        lease_id: UUID,
        attempt_id: UUID,
        body: GatewayCredentialRequest,
        authorization: str | None = Header(None),
        idempotency_key: str | None = Header(None),
    ):
        if idempotency_key is not None:
            raise Problem("CredentialReplayUnsupported", 400, "발급 응답은 재생하지 않습니다.")

        def work():
            expected = descriptor(authorization, lease_id, attempt_id)
            if any(
                getattr(body, k) != expected[k] for k in ("server", "certificate_authority_data")
            ):
                raise Problem("GatewayBindingMismatch", 403, "gateway 주소/CA가 다릅니다.")
            result = manager.issue(token(authorization), lease_id, CLUSTER_AUDIENCE, attempt_id)
            gateway.current()
            return result

        return run(work)

    @app.middleware("http")
    async def private(request, call_next):
        response = await call_next(request)
        if request.url.path.startswith("/kubernetes/"):
            response.headers["Cache-Control"] = "no-store"
            response.headers["Pragma"] = "no-cache"
        return response

    @app.api_route(
        "/kubernetes/{lease_id}/attempts/{attempt_id}/{path:path}",
        methods=["GET", "POST", "PUT", "PATCH", "DELETE", "HEAD", "OPTIONS"],
        include_in_schema=False,
    )
    def read(
        lease_id: UUID,
        attempt_id: UUID,
        path: str,
        request: Request,
        authorization: str | None = Header(None),
    ):
        def work():
            configured()
            credential = token(authorization)
            proof = manager.objects(credential, lease_id, attempt_id)
            value = discovery(path)
            validate_request(request, value is not None)
            if value is None:
                match = re.fullmatch(
                    r"(api/v1|apis/batch/v1)/namespaces/([a-z0-9-]+)/(pods|jobs)(?:/([a-z0-9.-]+))?",
                    path,
                )
                if not match:
                    raise Problem("NotFound", 404, "지원하지 않는 resource입니다.")
                prefix, namespace, resource, name = match.groups()
                if namespace != proof["namespace"] or (prefix == "api/v1") != (resource == "pods"):
                    raise Problem("NotFound", 404, "접근 가능한 resource가 없습니다.")
                snapshot = reader(manager, credential, lease_id, attempt_id, resource)
                items = snapshot["items"]
                if name:
                    items = [i for i in items if i["metadata"]["name"] == name]
                    if len(items) != 1:
                        raise Problem("NotFound", 404, "접근 가능한 객체가 없습니다.")
                    value = items[0]
                else:
                    limit = int(request.query_params.get("limit", "0"))
                    if limit and len(items) > limit:
                        raise Problem("RequestEntityTooLarge", 413, "chunk-size=0으로 요청하세요.")
                    value = {
                        "apiVersion": "v1" if resource == "pods" else "batch/v1",
                        "kind": "PodList" if resource == "pods" else "JobList",
                        "metadata": {},
                        "items": items,
                    }
            manager.objects(credential, lease_id, attempt_id)
            gateway.current()
            return value

        try:
            return run(work)
        except Problem as error:
            return status_response(error.status, error.code, error.message)
