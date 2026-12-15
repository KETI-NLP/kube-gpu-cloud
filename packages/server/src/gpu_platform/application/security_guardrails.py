"""Container image supply-chain policy evaluator and OpenAI LLM PII/secret guardrail."""

from __future__ import annotations

import os
import re
from typing import Any

from fastapi import Header, Request
from fastapi.responses import JSONResponse

DEFAULT_ALLOWED_REGISTRIES = (
    "ghcr.io/gpu-platform/",
    "nvcr.io/nvidia/",
    "127.0.0.1:31547/",
)
DIGEST_RE = re.compile(r"@sha256:[0-9a-f]{64}$")

PII_SECRET_PATTERNS: list[tuple[str, re.Pattern[str], str]] = [
    ("aws_access_key", re.compile(r"\bAKIA[0-9A-Z]{16}\b"), "[REDACTED:AWS_KEY]"),
    ("api_secret_key", re.compile(r"\b(?:sk-|gp_sk_)[A-Za-z0-9_-]{12,}\b"), "[REDACTED:API_KEY]"),
    (
        "email",
        re.compile(r"\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}\b"),
        "[REDACTED:EMAIL]",
    ),
    ("korean_rrn", re.compile(r"\b\d{6}-[1-4]\d{6}\b"), "[REDACTED:RRN]"),
    ("credit_card", re.compile(r"\b(?:\d{4}[-\s]?){3}\d{4}\b"), "[REDACTED:CARD]"),
]


def evaluate_image_policy(
    image: str,
    *,
    allowed_registries: tuple[str, ...] | None = None,
    require_digest: bool = False,
) -> dict[str, Any]:
    """Verify container image complies with registry allowlist, anti-:latest, and digest policy."""
    ref = image.strip()
    if allowed_registries is None:
        env_reg = os.environ.get("GPU_PLATFORM_ALLOWED_REGISTRIES", "").strip()
        allowed = (
            tuple(r.strip() for r in env_reg.split(",") if r.strip())
            if env_reg
            else DEFAULT_ALLOWED_REGISTRIES
        )
    else:
        allowed = allowed_registries

    violations: list[str] = []
    if not ref:
        violations.append("EmptyImageReference")
    else:
        if not any(ref.startswith(prefix) for prefix in allowed):
            violations.append("RegistryNotAllowed")
        if ref.endswith(":latest"):
            violations.append("MutableLatestTagForbidden")
        has_digest = bool(DIGEST_RE.search(ref))
        if require_digest and not has_digest:
            violations.append("ImmutableDigestRequired")
        if not has_digest and ":" not in ref.rsplit("/", 1)[-1]:
            violations.append("UntaggedImageForbidden")

    return {
        "image": ref,
        "allowed": len(violations) == 0,
        "violations": violations,
        "allowed_registries": list(allowed),
        "require_digest": require_digest,
    }


def sanitize_prompt_text(text: str) -> tuple[str, list[str]]:
    """Scan text for secrets/PII, returning (redacted_text, list_of_finding_types)."""
    out = text
    findings: list[str] = []
    for label, pattern, replacement in PII_SECRET_PATTERNS:
        if pattern.search(out):
            findings.append(label)
            out = pattern.sub(replacement, out)
    return out, findings


def apply_openai_guardrail(
    body: dict[str, Any], *, mode: str = "redact"
) -> tuple[dict[str, Any], list[str], bool]:
    """Apply PII/secret guardrail to OpenAI chat messages.

    Returns `(sanitized_body, findings, blocked)`.
    Modes: `"off"` (passthrough), `"redact"` (mask secrets/PII), `"block"` (reject request).
    """
    if mode == "off":
        return body, [], False
    messages = body.get("messages")
    if not isinstance(messages, list):
        return body, [], False

    all_findings: list[str] = []
    new_messages: list[Any] = []
    for msg in messages:
        if isinstance(msg, dict) and isinstance(msg.get("content"), str):
            redacted, found = sanitize_prompt_text(msg["content"])
            all_findings.extend(found)
            new_messages.append({**msg, "content": redacted})
        else:
            new_messages.append(msg)

    unique = sorted(set(all_findings))
    blocked = mode == "block" and len(unique) > 0
    return {**body, "messages": new_messages}, unique, blocked


def register_security_guardrail_routes(app, uow_factory, run, token_parser) -> None:
    def _auth_tenant(authorization: str | None) -> str:
        from gpu_platform.application.org_teams import authenticate_actor_or_api_key

        tid, _owner = authenticate_actor_or_api_key(
            uow_factory,
            run,
            token_parser,
            authorization,
            api_key_store=getattr(app.state, "api_key_store", None),
            required_scope="blueprints:read",
        )
        return tid

    @app.post("/api/v1/security/image-policy/evaluate", include_in_schema=False)
    async def check_image_policy(
        request: Request, authorization: str | None = Header(default=None)
    ):
        tid = _auth_tenant(authorization)
        try:
            body = await request.json()
            crm = getattr(app.state, "container_registry_manager", None)
            if crm is not None and hasattr(crm, "resolve_image_and_pull_secrets"):
                result = crm.resolve_image_and_pull_secrets(
                    tenant_id=tid,
                    image=str(body["image"]),
                    cluster_id=body.get("cluster_id"),
                    require_digest=bool(body.get("require_digest", False)),
                )
            else:
                result = evaluate_image_policy(
                    str(body["image"]),
                    require_digest=bool(body.get("require_digest", False)),
                )
        except (KeyError, ValueError, TypeError) as exc:
            return JSONResponse(
                {"error": {"code": "InvalidInput", "message": str(exc)}}, status_code=422
            )
        return JSONResponse(result)
