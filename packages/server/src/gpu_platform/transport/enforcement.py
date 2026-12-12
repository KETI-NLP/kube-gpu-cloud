"""Enforcing security middleware (operator CIDR allowlist, image supply-chain gate) and unified auth."""

from __future__ import annotations

import hashlib
import json
import os
from typing import Any

from gpu_platform.application.api_keys import ScopedApiKeyStore, is_ip_in_allowlist
from gpu_platform.application.security_guardrails import evaluate_image_policy
from gpu_platform.domain.models import Problem

OPERATOR_PROTECTED_PREFIXES = (
    "/api/v1/audit/export",
    "/api/v1/ops/",
    "/api/v1/autopilot/",
    "/api/v1/gpu-health/",
    "/api/v1/fleet/",
    "/api/v1/credit/grant",
    "/api/v1/admin/",
)

IMAGE_POLICY_GATED_POST_PATHS = frozenset(
    {
        "/api/v1/workloads",
        "/api/v1/user-workloads",
        "/api/v1/workspaces",
    }
)


def _extract_images_from_payload(payload: Any) -> list[str]:
    images: list[str] = []
    if not isinstance(payload, dict):
        return images
    top_img = payload.get("image")
    if isinstance(top_img, str) and top_img.strip():
        images.append(top_img.strip())
    spec = payload.get("spec")
    if isinstance(spec, dict):
        spec_img = spec.get("image")
        if isinstance(spec_img, str) and spec_img.strip():
            images.append(spec_img.strip())
        containers = spec.get("containers")
        if isinstance(containers, list):
            for c in containers:
                if isinstance(c, dict) and isinstance(c.get("image"), str) and c["image"].strip():
                    images.append(c["image"].strip())
    return images


def _client_ip_from_scope(scope: dict[str, Any], *, trust_proxy_headers: bool) -> str | None:
    if trust_proxy_headers:
        for k, v in scope.get("headers") or ():
            if k.lower() == b"x-forwarded-for":
                first = v.decode("latin-1", "ignore").split(",")[0].strip()
                if first:
                    return first
    client = scope.get("client")
    if isinstance(client, (list, tuple)) and client:
        return str(client[0])
    return None


class PolicyEnforcementMiddleware:
    """Pure ASGI enforcing middleware for operator CIDR allowlisting and image supply-chain policy."""

    def __init__(
        self,
        app,
        *,
        operator_cidrs: str | None = None,
        enforce_image_policy: bool | None = None,
        trust_proxy_headers: bool | None = None,
    ) -> None:
        self.app = app
        self._operator_cidrs = operator_cidrs
        self._enforce_image_policy = enforce_image_policy
        self._trust_proxy_headers = trust_proxy_headers

    def _is_image_enforcement_enabled(self) -> bool:
        if self._enforce_image_policy is not None:
            return self._enforce_image_policy
        return os.environ.get("GPU_PLATFORM_ENFORCE_IMAGE_POLICY", "false").lower() == "true"

    def _is_trust_proxy(self) -> bool:
        if self._trust_proxy_headers is not None:
            return self._trust_proxy_headers
        return os.environ.get("GPU_PLATFORM_TRUST_PROXY_HEADERS", "false").lower() == "true"

    async def _send_json_error(
        self, send, *, status: int, code: str, message: str, extra: dict[str, Any] | None = None
    ) -> None:
        err: dict[str, Any] = {"code": code, "message": message, "retryable": False}
        if extra:
            err.update(extra)
        body = json.dumps({"error": err}).encode("utf-8")
        await send(
            {
                "type": "http.response.start",
                "status": status,
                "headers": [
                    (b"content-type", b"application/json"),
                    (b"content-length", str(len(body)).encode("ascii")),
                ],
            }
        )
        await send({"type": "http.response.body", "body": body})

    async def __call__(self, scope, receive, send) -> None:
        if scope.get("type") != "http":
            await self.app(scope, receive, send)
            return

        path = str(scope.get("path", ""))
        method = str(scope.get("method", "GET")).upper()

        # 1. Enforcing Operator CIDR IP Allowlist
        if path.startswith(OPERATOR_PROTECTED_PREFIXES):
            client_ip = _client_ip_from_scope(scope, trust_proxy_headers=self._is_trust_proxy())
            if not is_ip_in_allowlist(client_ip, cidrs_csv=self._operator_cidrs):
                await self._send_json_error(
                    send,
                    status=403,
                    code="IpNotAllowed",
                    message="Client IP is outside the configured operator CIDR allowlist.",
                )
                return

        # 2. Enforcing Container Image Supply-Chain Admission Gate
        if (
            method == "POST"
            and path in IMAGE_POLICY_GATED_POST_PATHS
            and self._is_image_enforcement_enabled()
        ):
            chunks: list[bytes] = []
            more_body = True
            while more_body:
                message = await receive()
                if message.get("type") == "http.request":
                    chunk = message.get("body", b"")
                    if chunk:
                        chunks.append(chunk)
                    more_body = bool(message.get("more_body", False))
                else:
                    more_body = False
            raw_body = b"".join(chunks)

            try:
                parsed = json.loads(raw_body.decode("utf-8")) if raw_body else {}
            except Exception:
                parsed = {}

            for image in _extract_images_from_payload(parsed):
                verdict = evaluate_image_policy(image)
                if not verdict["allowed"]:
                    await self._send_json_error(
                        send,
                        status=403,
                        code="ImagePolicyViolation",
                        message=f"Container image '{image}' rejected by supply-chain policy.",
                        extra={"violations": verdict["violations"], "image": image},
                    )
                    return

            replayed = False

            async def _replay_receive():
                nonlocal replayed
                if not replayed:
                    replayed = True
                    return {"type": "http.request", "body": raw_body, "more_body": False}
                return {"type": "http.request", "body": b"", "more_body": False}

            await self.app(scope, _replay_receive, send)
            return

        await self.app(scope, receive, send)


def authenticate_actor_or_api_key(
    uow_factory,
    run,
    token_parser,
    authorization: str | None,
    *,
    api_key_store: ScopedApiKeyStore | None,
    required_scope: str,
    project_id: str | None = None,
) -> tuple[str, str]:
    """Authenticate either a standard Bearer token or a least-privilege `gp_sk_...` Scoped API Key.

    Returns `(tenant_id, actor_or_owner_id)`.
    """
    credential = token_parser(authorization)
    if credential.startswith("gp_sk_") and api_key_store is not None:
        rec = api_key_store.verify(credential, required_scope=required_scope, project_id=project_id)
        if rec is None:
            raise Problem(
                "Forbidden",
                403,
                f"Scoped API key is invalid, revoked, expired, or lacks scope '{required_scope}'.",
            )
        deny_checker = getattr(api_key_store, "_iam_deny_checker", None)
        if callable(deny_checker) and "*" not in (rec.scopes or []):
            denied_by = deny_checker(
                tenant_id=rec.tenant_id,
                owner_id=rec.owner_id,
                action=required_scope,
            )
            if denied_by:
                raise Problem(
                    "ExplicitDenyByIamPolicy",
                    403,
                    f"Action '{required_scope}' is explicitly denied by bound IAM policy ({denied_by}).",
                )
        return rec.tenant_id, rec.owner_id

    def _check() -> tuple[str, str]:
        with uow_factory() as u:
            actor = u.identity.authenticate(hashlib.sha256(credential.encode()).hexdigest())
            return str(actor.tenant_id), str(actor.id)

    return run(_check)
