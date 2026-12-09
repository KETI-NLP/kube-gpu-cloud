"""v3.2.0 LLMOps Data Flywheel, Prompt Registry, Agent Tool-Call Guardrails, JSON Schema Validator & /v1/responses."""

from __future__ import annotations

import hashlib
import json
import re
import threading
import time
from datetime import UTC, datetime
from typing import Any
from uuid import uuid4

from fastapi import Header, Request
from fastapi.responses import JSONResponse

from gpu_platform.application.org_teams import authenticate_actor_or_api_key
from gpu_platform.application.state_store import MemoryStateStore, PlatformStateStore

_NS_PROMPTS = "v3_2_prompt_registry"
_NS_TRACES = "v3_2_llmops_traces"
_NS_TOOL_POLICY = "v3_2_tool_guardrail_policy"
_NS_RESPONSES = "v3_2_stateful_responses"

_DEFAULT_BLOCKED_ARG_PATTERNS = [
    r"rm\s+-rf\s+/",
    r"\bdrop\s+table\b",
    r"169\.254\.169\.254",
    r"/etc/shadow",
]


def validate_and_repair_json_schema(raw_text: str, schema: dict[str, Any]) -> dict[str, Any]:
    """Zero-dependency Structured Outputs JSON extractor & schema validator."""
    cleaned = raw_text.strip()
    m_fence = re.search(r"```(?:json)?\s*(.*?)```", cleaned, flags=re.DOTALL | re.IGNORECASE)
    repaired = False
    if m_fence:
        cleaned = m_fence.group(1).strip()
        repaired = True

    try:
        parsed = json.loads(cleaned)
    except json.JSONDecodeError as exc:
        # Attempt single-object extraction from prose
        m_obj = re.search(r"(\{.*\})", cleaned, flags=re.DOTALL)
        if not m_obj:
            return {
                "valid": False,
                "repaired": repaired,
                "parsed": None,
                "errors": [f"Invalid JSON syntax: {exc}"],
            }
        try:
            parsed = json.loads(m_obj.group(1))
            repaired = True
        except json.JSONDecodeError as exc2:
            return {
                "valid": False,
                "repaired": repaired,
                "parsed": None,
                "errors": [f"Invalid JSON syntax after extraction: {exc2}"],
            }

    errors: list[str] = []

    def _check(val: Any, sch: dict[str, Any], path: str) -> None:
        expected_type = sch.get("type")
        if expected_type == "object":
            if not isinstance(val, dict):
                errors.append(f"{path}: expected object, got {type(val).__name__}")
                return
            for req in sch.get("required") or []:
                if req not in val:
                    errors.append(f"{path}.{req}: missing required field")
            props = sch.get("properties") or {}
            for k, prop_schema in props.items():
                if k in val and isinstance(prop_schema, dict):
                    _check(val[k], prop_schema, f"{path}.{k}")
        elif expected_type == "array":
            if not isinstance(val, list):
                errors.append(f"{path}: expected array, got {type(val).__name__}")
                return
            item_sch = sch.get("items")
            if isinstance(item_sch, dict):
                for idx, item in enumerate(val):
                    _check(item, item_sch, f"{path}[{idx}]")
        elif expected_type == "string":
            if not isinstance(val, str):
                errors.append(f"{path}: expected string, got {type(val).__name__}")
                return
        elif expected_type == "integer":
            if isinstance(val, bool) or not isinstance(val, int):
                errors.append(f"{path}: expected integer, got {type(val).__name__}")
                return
        elif expected_type == "number":
            if isinstance(val, bool) or not isinstance(val, (int, float)):
                errors.append(f"{path}: expected number, got {type(val).__name__}")
                return
        elif expected_type == "boolean":
            if not isinstance(val, bool):
                errors.append(f"{path}: expected boolean, got {type(val).__name__}")
                return

        if "enum" in sch and val not in sch["enum"]:
            errors.append(f"{path}: value {val!r} not in enum {sch['enum']}")
        if isinstance(val, (int, float)) and not isinstance(val, bool):
            if "minimum" in sch and val < sch["minimum"]:
                errors.append(f"{path}: {val} < minimum {sch['minimum']}")
            if "maximum" in sch and val > sch["maximum"]:
                errors.append(f"{path}: {val} > maximum {sch['maximum']}")

    _check(parsed, schema, "$")
    return {
        "valid": len(errors) == 0,
        "repaired": repaired,
        "parsed": parsed,
        "errors": errors,
    }


class PromptRegistryManager:
    """Versioned Prompt Registry with production/canary promotion and instant rollback."""

    def __init__(self, *, state_store: PlatformStateStore | None = None) -> None:
        self._lock = threading.Lock()
        self._store: PlatformStateStore = (
            state_store if state_store is not None else MemoryStateStore()
        )

    def _key(self, tenant_id: str, name: str) -> str:
        return f"{tenant_id}:{name}"

    def register_version(
        self,
        *,
        tenant_id: str,
        owner: str,
        name: str,
        template: str,
        model_hint: str = "",
        labels: list[str] | None = None,
    ) -> dict[str, Any]:
        clean = name.strip().lower()
        if not clean or not re.match(r"^[a-z0-9][a-z0-9_.-]{1,62}$", clean):
            raise ValueError("Prompt name must be 2-63 chars of [a-z0-9_.-]")
        if not template.strip():
            raise ValueError("Prompt template cannot be empty")
        with self._lock:
            existing = self._store.get(_NS_PROMPTS, self._key(tenant_id, clean)) or {
                "name": clean,
                "tenant_id": tenant_id,
                "production_version": None,
                "canary_version": None,
                "versions": [],
            }
            versions: list[dict[str, Any]] = list(existing.get("versions") or [])
            ver_num = len(versions) + 1
            ver_entry = {
                "version": ver_num,
                "owner": owner,
                "template": template,
                "template_sha256": hashlib.sha256(template.encode("utf-8")).hexdigest()[:16],
                "model_hint": model_hint.strip(),
                "labels": sorted({str(x).strip() for x in (labels or []) if str(x).strip()}),
                "created_at": datetime.now(UTC).isoformat(),
            }
            versions.append(ver_entry)
            existing["versions"] = versions
            if existing.get("production_version") is None:
                existing["production_version"] = ver_num
            existing["updated_at"] = datetime.now(UTC).isoformat()
            self._store.put(_NS_PROMPTS, self._key(tenant_id, clean), existing, tenant_id=tenant_id)
            return existing

    def promote_version(
        self,
        *,
        tenant_id: str,
        name: str,
        version: int,
        stage: str = "production",
    ) -> dict[str, Any]:
        clean = name.strip().lower()
        st = stage.lower().strip()
        if st not in {"production", "canary"}:
            raise ValueError("stage must be 'production' or 'canary'")
        with self._lock:
            rec = self._store.get(_NS_PROMPTS, self._key(tenant_id, clean))
            if rec is None:
                raise KeyError(f"Prompt '{clean}' not found")
            valid_nums = {int(v["version"]) for v in (rec.get("versions") or [])}
            if version not in valid_nums:
                raise ValueError(f"Version {version} does not exist for prompt '{clean}'")
            rec[f"{st}_version"] = int(version)
            rec["updated_at"] = datetime.now(UTC).isoformat()
            self._store.put(_NS_PROMPTS, self._key(tenant_id, clean), rec, tenant_id=tenant_id)
            return rec

    def list_prompts(self, tenant_id: str) -> list[dict[str, Any]]:
        rows = self._store.list(_NS_PROMPTS, tenant_id=tenant_id)
        rows.sort(key=lambda r: str(r.get("name", "")))
        return rows


class LlmTraceFlywheelManager:
    """Production LLM trace collector, feedback store & 1-Click SFT/DPO/GRPO Data Flywheel exporter."""

    def __init__(self, *, state_store: PlatformStateStore | None = None) -> None:
        self._lock = threading.Lock()
        self._store: PlatformStateStore = (
            state_store if state_store is not None else MemoryStateStore()
        )

    def record_trace(
        self,
        *,
        tenant_id: str,
        model: str,
        prompt_text: str,
        output_text: str,
        prompt_name: str = "",
        prompt_version: int | None = None,
        latency_ms: float = 0.0,
        input_tokens: int = 0,
        output_tokens: int = 0,
        cost_microcredits: int = 0,
        tags: list[str] | None = None,
    ) -> dict[str, Any]:
        trace_id = f"trc_{uuid4().hex[:14]}"
        rec: dict[str, Any] = {
            "id": trace_id,
            "tenant_id": tenant_id,
            "model": model.strip() or "unknown",
            "prompt_name": prompt_name.strip(),
            "prompt_version": prompt_version,
            "prompt_text": prompt_text,
            "output_text": output_text,
            "latency_ms": round(max(0.0, float(latency_ms)), 2),
            "input_tokens": max(0, int(input_tokens)),
            "output_tokens": max(0, int(output_tokens)),
            "cost_microcredits": max(0, int(cost_microcredits)),
            "tags": sorted({str(t).strip() for t in (tags or []) if str(t).strip()}),
            "feedback": None,
            "created_at": datetime.now(UTC).isoformat(),
        }
        with self._lock:
            self._store.put(_NS_TRACES, trace_id, rec, tenant_id=tenant_id)
        return rec

    def add_feedback(
        self,
        *,
        tenant_id: str,
        trace_id: str,
        rating: str,
        score: float | None = None,
        corrected_output: str | None = None,
        comment: str = "",
    ) -> dict[str, Any]:
        rat = rating.lower().strip()
        if rat not in {"up", "down"}:
            raise ValueError("rating must be 'up' or 'down'")
        with self._lock:
            rec = self._store.get(_NS_TRACES, trace_id)
            if rec is None or rec.get("tenant_id") != tenant_id:
                raise KeyError(f"Trace '{trace_id}' not found")
            rec["feedback"] = {
                "rating": rat,
                "score": float(score) if score is not None else (1.0 if rat == "up" else 0.0),
                "corrected_output": corrected_output,
                "comment": comment.strip(),
                "recorded_at": datetime.now(UTC).isoformat(),
            }
            self._store.put(_NS_TRACES, trace_id, rec, tenant_id=tenant_id)
            return rec

    def list_traces(
        self, tenant_id: str, *, model: str | None = None, rating: str | None = None
    ) -> list[dict[str, Any]]:
        rows = self._store.list(_NS_TRACES, tenant_id=tenant_id)
        if model:
            rows = [r for r in rows if r.get("model") == model]
        if rating:
            rows = [r for r in rows if (r.get("feedback") or {}).get("rating") == rating]
        rows.sort(key=lambda r: str(r.get("created_at", "")), reverse=True)
        return rows

    def export_flywheel_dataset(
        self,
        *,
        tenant_id: str,
        export_format: str = "dpo",
        model: str | None = None,
        rating_filter: str | None = None,
    ) -> dict[str, Any]:
        """Turn annotated production traces into ready-to-train SFT or DPO/GRPO JSONL datasets."""
        fmt = export_format.lower().strip()
        if fmt not in {"sft", "dpo", "grpo"}:
            raise ValueError("export_format must be 'sft', 'dpo', or 'grpo'")
        traces = self.list_traces(tenant_id, model=model, rating=rating_filter)
        records: list[dict[str, Any]] = []
        for t in traces:
            fb = t.get("feedback") or {}
            prompt = str(t.get("prompt_text", ""))
            output = str(t.get("output_text", ""))
            corrected = fb.get("corrected_output")
            if fmt == "sft":
                target = str(corrected) if corrected else output
                if fb.get("rating") == "down" and not corrected:
                    continue
                records.append(
                    {
                        "trace_id": t["id"],
                        "messages": [
                            {"role": "user", "content": prompt},
                            {"role": "assistant", "content": target},
                        ],
                    }
                )
            else:
                if not corrected:
                    continue
                records.append(
                    {
                        "trace_id": t["id"],
                        "prompt": prompt,
                        "chosen": str(corrected),
                        "rejected": output,
                    }
                )

        jsonl = "\n".join(json.dumps(r, ensure_ascii=False, sort_keys=True) for r in records)
        sha = hashlib.sha256(jsonl.encode("utf-8")).hexdigest()
        return {
            "export_id": f"fly_{uuid4().hex[:12]}",
            "format": fmt,
            "record_count": len(records),
            "dataset_sha256": sha,
            "records": records,
            "jsonl": jsonl,
            "exported_at": datetime.now(UTC).isoformat(),
        }


class ToolGuardrailManager:
    """Agent Tool/Function-Call security policy engine (Allow / Deny / Human-in-the-Loop Approval)."""

    def __init__(self, *, state_store: PlatformStateStore | None = None) -> None:
        self._lock = threading.Lock()
        self._store: PlatformStateStore = (
            state_store if state_store is not None else MemoryStateStore()
        )

    def get_policy(self, tenant_id: str) -> dict[str, Any]:
        saved = self._store.get(_NS_TOOL_POLICY, tenant_id)
        if saved is not None:
            return saved
        return {
            "tenant_id": tenant_id,
            "allowed_tools": [],
            "denied_tools": ["shell_exec_root", "delete_database"],
            "require_hitl_tools": ["deploy_production", "transfer_funds", "delete_volume"],
            "blocked_arg_patterns": list(_DEFAULT_BLOCKED_ARG_PATTERNS),
            "default_effect": "allow",
        }

    def set_policy(
        self,
        *,
        tenant_id: str,
        allowed_tools: list[str] | None = None,
        denied_tools: list[str] | None = None,
        require_hitl_tools: list[str] | None = None,
        blocked_arg_patterns: list[str] | None = None,
        default_effect: str = "allow",
    ) -> dict[str, Any]:
        eff = default_effect.lower().strip()
        if eff not in {"allow", "deny"}:
            raise ValueError("default_effect must be 'allow' or 'deny'")
        pol = {
            "tenant_id": tenant_id,
            "allowed_tools": sorted(
                {str(t).strip() for t in (allowed_tools or []) if str(t).strip()}
            ),
            "denied_tools": sorted(
                {str(t).strip() for t in (denied_tools or []) if str(t).strip()}
            ),
            "require_hitl_tools": sorted(
                {str(t).strip() for t in (require_hitl_tools or []) if str(t).strip()}
            ),
            "blocked_arg_patterns": list(
                blocked_arg_patterns
                if blocked_arg_patterns is not None
                else _DEFAULT_BLOCKED_ARG_PATTERNS
            ),
            "default_effect": eff,
            "updated_at": datetime.now(UTC).isoformat(),
        }
        with self._lock:
            self._store.put(_NS_TOOL_POLICY, tenant_id, pol, tenant_id=tenant_id)
        return pol

    def evaluate_tool_call(
        self,
        *,
        tenant_id: str,
        tool_name: str,
        arguments: dict[str, Any] | None = None,
    ) -> dict[str, Any]:
        pol = self.get_policy(tenant_id)
        name = tool_name.strip()
        args_str = json.dumps(arguments or {}, ensure_ascii=False)

        if name in set(pol.get("denied_tools") or []):
            return {
                "tool_name": name,
                "decision": "Deny",
                "reason": f"Tool '{name}' is explicitly denied by security policy.",
            }

        for pat in pol.get("blocked_arg_patterns") or []:
            if re.search(str(pat), args_str, flags=re.IGNORECASE):
                return {
                    "tool_name": name,
                    "decision": "Deny",
                    "reason": f"Arguments matched blocked security pattern '{pat}'.",
                }

        if name in set(pol.get("require_hitl_tools") or []):
            return {
                "tool_name": name,
                "decision": "RequireApproval",
                "reason": f"Tool '{name}' requires Human-in-the-Loop (4-Eyes/ChatOps) approval.",
                "approval_token": f"hitl_{uuid4().hex[:10]}",
            }

        allowed = set(pol.get("allowed_tools") or [])
        if allowed and name not in allowed and pol.get("default_effect") == "deny":
            return {
                "tool_name": name,
                "decision": "Deny",
                "reason": f"Tool '{name}' is not in allowlist under default-deny policy.",
            }

        return {
            "tool_name": name,
            "decision": "Allow",
            "reason": "Passed agent tool security policy.",
        }


def register_llmops_flywheel_routes(
    app,
    uow_factory,
    run,
    token_parser,
    *,
    state_store: PlatformStateStore | None = None,
    metrics_registry=None,
) -> tuple[PromptRegistryManager, LlmTraceFlywheelManager, ToolGuardrailManager]:
    prompt_mgr = PromptRegistryManager(state_store=state_store)
    trace_mgr = LlmTraceFlywheelManager(state_store=state_store)
    tool_mgr = ToolGuardrailManager(state_store=state_store)
    store: PlatformStateStore = state_store if state_store is not None else MemoryStateStore()
    app.state.prompt_registry = prompt_mgr
    app.state.llmops_trace_manager = trace_mgr
    app.state.tool_guardrail_manager = tool_mgr

    @app.post("/api/v1/llmops/prompts", include_in_schema=False)
    async def register_prompt_route(
        request: Request, authorization: str | None = Header(default=None)
    ):
        tid, owner = authenticate_actor_or_api_key(
            uow_factory,
            run,
            token_parser,
            authorization,
            api_key_store=getattr(app.state, "api_key_store", None),
            required_scope="workloads:submit",
        )
        try:
            body = await request.json()
            rec = prompt_mgr.register_version(
                tenant_id=tid,
                owner=owner,
                name=str(body.get("name", "")),
                template=str(body.get("template", "")),
                model_hint=str(body.get("model_hint", "")),
                labels=body.get("labels"),
            )
            return JSONResponse(rec, status_code=201)
        except ValueError as exc:
            return JSONResponse(
                {"error": {"code": "ValidationError", "message": str(exc)}}, status_code=422
            )

    @app.get("/api/v1/llmops/prompts", include_in_schema=False)
    def list_prompts_route(authorization: str | None = Header(default=None)):
        tid, _owner = authenticate_actor_or_api_key(
            uow_factory,
            run,
            token_parser,
            authorization,
            api_key_store=getattr(app.state, "api_key_store", None),
            required_scope="blueprints:read",
        )
        return {"items": prompt_mgr.list_prompts(tid)}

    @app.post("/api/v1/llmops/prompts/{name}/promote", include_in_schema=False)
    async def promote_prompt_route(
        name: str, request: Request, authorization: str | None = Header(default=None)
    ):
        tid, _owner = authenticate_actor_or_api_key(
            uow_factory,
            run,
            token_parser,
            authorization,
            api_key_store=getattr(app.state, "api_key_store", None),
            required_scope="workloads:submit",
        )
        try:
            body = await request.json()
            return prompt_mgr.promote_version(
                tenant_id=tid,
                name=name,
                version=int(body.get("version", 1)),
                stage=str(body.get("stage", "production")),
            )
        except KeyError as exc:
            return JSONResponse(
                {"error": {"code": "NotFound", "message": str(exc)}}, status_code=404
            )
        except ValueError as exc:
            return JSONResponse(
                {"error": {"code": "ValidationError", "message": str(exc)}}, status_code=422
            )

    @app.post("/api/v1/llmops/traces", include_in_schema=False)
    async def record_trace_route(
        request: Request, authorization: str | None = Header(default=None)
    ):
        tid, _owner = authenticate_actor_or_api_key(
            uow_factory,
            run,
            token_parser,
            authorization,
            api_key_store=getattr(app.state, "api_key_store", None),
            required_scope="inference:only",
        )
        body = await request.json()
        rec = trace_mgr.record_trace(
            tenant_id=tid,
            model=str(body.get("model", "")),
            prompt_text=str(body.get("prompt_text", "")),
            output_text=str(body.get("output_text", "")),
            prompt_name=str(body.get("prompt_name", "")),
            prompt_version=int(body["prompt_version"])
            if body.get("prompt_version") is not None
            else None,
            latency_ms=float(body.get("latency_ms", 0.0)),
            input_tokens=int(body.get("input_tokens", 0)),
            output_tokens=int(body.get("output_tokens", 0)),
            cost_microcredits=int(body.get("cost_microcredits", 0)),
            tags=body.get("tags"),
        )
        return JSONResponse(rec, status_code=201)

    @app.get("/api/v1/llmops/traces", include_in_schema=False)
    def list_traces_route(
        model: str | None = None,
        rating: str | None = None,
        authorization: str | None = Header(default=None),
    ):
        tid, _owner = authenticate_actor_or_api_key(
            uow_factory,
            run,
            token_parser,
            authorization,
            api_key_store=getattr(app.state, "api_key_store", None),
            required_scope="blueprints:read",
        )
        return {"items": trace_mgr.list_traces(tid, model=model, rating=rating)}

    @app.post("/api/v1/llmops/traces/{trace_id}/feedback", include_in_schema=False)
    async def trace_feedback_route(
        trace_id: str, request: Request, authorization: str | None = Header(default=None)
    ):
        tid, _owner = authenticate_actor_or_api_key(
            uow_factory,
            run,
            token_parser,
            authorization,
            api_key_store=getattr(app.state, "api_key_store", None),
            required_scope="inference:only",
        )
        try:
            body = await request.json()
            return trace_mgr.add_feedback(
                tenant_id=tid,
                trace_id=trace_id,
                rating=str(body.get("rating", "")),
                score=float(body["score"]) if body.get("score") is not None else None,
                corrected_output=body.get("corrected_output"),
                comment=str(body.get("comment", "")),
            )
        except KeyError as exc:
            return JSONResponse(
                {"error": {"code": "NotFound", "message": str(exc)}}, status_code=404
            )
        except ValueError as exc:
            return JSONResponse(
                {"error": {"code": "ValidationError", "message": str(exc)}}, status_code=422
            )

    @app.post("/api/v1/llmops/flywheel/export-dataset", include_in_schema=False)
    async def export_flywheel_route(
        request: Request, authorization: str | None = Header(default=None)
    ):
        tid, _owner = authenticate_actor_or_api_key(
            uow_factory,
            run,
            token_parser,
            authorization,
            api_key_store=getattr(app.state, "api_key_store", None),
            required_scope="workloads:submit",
        )
        try:
            body = await request.json() if (await request.body()) else {}
            res = trace_mgr.export_flywheel_dataset(
                tenant_id=tid,
                export_format=str(body.get("format", "dpo")),
                model=body.get("model"),
                rating_filter=body.get("rating"),
            )
            if metrics_registry is not None and hasattr(metrics_registry, "inc_flywheel_exports"):
                metrics_registry.inc_flywheel_exports()
            return res
        except ValueError as exc:
            return JSONResponse(
                {"error": {"code": "ValidationError", "message": str(exc)}}, status_code=422
            )

    @app.put("/api/v1/guardrails/tools/policy", include_in_schema=False)
    async def set_tool_policy_route(
        request: Request, authorization: str | None = Header(default=None)
    ):
        tid, _owner = authenticate_actor_or_api_key(
            uow_factory,
            run,
            token_parser,
            authorization,
            api_key_store=getattr(app.state, "api_key_store", None),
            required_scope="ops:admin",
        )
        try:
            body = await request.json()
            return tool_mgr.set_policy(
                tenant_id=tid,
                allowed_tools=body.get("allowed_tools"),
                denied_tools=body.get("denied_tools"),
                require_hitl_tools=body.get("require_hitl_tools"),
                blocked_arg_patterns=body.get("blocked_arg_patterns"),
                default_effect=str(body.get("default_effect", "allow")),
            )
        except ValueError as exc:
            return JSONResponse(
                {"error": {"code": "ValidationError", "message": str(exc)}}, status_code=422
            )

    @app.get("/api/v1/guardrails/tools/policy", include_in_schema=False)
    def get_tool_policy_route(authorization: str | None = Header(default=None)):
        tid, _owner = authenticate_actor_or_api_key(
            uow_factory,
            run,
            token_parser,
            authorization,
            api_key_store=getattr(app.state, "api_key_store", None),
            required_scope="blueprints:read",
        )
        return tool_mgr.get_policy(tid)

    @app.post("/api/v1/guardrails/tools/evaluate", include_in_schema=False)
    async def eval_tool_policy_route(
        request: Request, authorization: str | None = Header(default=None)
    ):
        tid, _owner = authenticate_actor_or_api_key(
            uow_factory,
            run,
            token_parser,
            authorization,
            api_key_store=getattr(app.state, "api_key_store", None),
            required_scope="inference:only",
        )
        body = await request.json()
        res = tool_mgr.evaluate_tool_call(
            tenant_id=tid,
            tool_name=str(body.get("tool_name", "")),
            arguments=body.get("arguments"),
        )
        if (
            res["decision"] != "Allow"
            and metrics_registry is not None
            and hasattr(metrics_registry, "inc_tool_guardrail_blocks")
        ):
            metrics_registry.inc_tool_guardrail_blocks()
        return res

    @app.post("/api/v1/guardrails/validate-json", include_in_schema=False)
    async def validate_json_route(
        request: Request, authorization: str | None = Header(default=None)
    ):
        authenticate_actor_or_api_key(
            uow_factory,
            run,
            token_parser,
            authorization,
            api_key_store=getattr(app.state, "api_key_store", None),
            required_scope="inference:only",
        )
        body = await request.json()
        return validate_and_repair_json_schema(
            str(body.get("raw_text", "")), dict(body.get("schema") or {})
        )

    @app.post("/v1/responses", include_in_schema=False)
    async def create_stateful_response_route(
        request: Request, authorization: str | None = Header(default=None)
    ):
        """OpenAI Responses API compatible stateful endpoint with previous_response_id chaining & tool guardrails."""
        tid, _owner = authenticate_actor_or_api_key(
            uow_factory,
            run,
            token_parser,
            authorization,
            api_key_store=getattr(app.state, "api_key_store", None),
            required_scope="inference:only",
        )
        body = await request.json()
        model = str(body.get("model", "")).strip()
        user_input = body.get("input", "")
        if not model:
            return JSONResponse(
                {"error": {"code": "ValidationError", "message": "model is required"}},
                status_code=422,
            )

        prev_id = body.get("previous_response_id")
        history: list[dict[str, Any]] = []
        if prev_id:
            prev = store.get(_NS_RESPONSES, str(prev_id))
            if prev is None or prev.get("tenant_id") != tid:
                return JSONResponse(
                    {
                        "error": {
                            "code": "NotFound",
                            "message": f"previous_response_id '{prev_id}' not found",
                        }
                    },
                    status_code=404,
                )
            history = list(prev.get("history") or [])

        # Evaluate any requested tool calls through ToolGuardrailManager
        tool_decisions: list[dict[str, Any]] = []
        blocked_or_hitl = False
        for tc in list(body.get("tool_calls") or []):
            dec = tool_mgr.evaluate_tool_call(
                tenant_id=tid,
                tool_name=str(tc.get("name", "")),
                arguments=tc.get("arguments"),
            )
            tool_decisions.append(dec)
            if dec["decision"] != "Allow":
                blocked_or_hitl = True
                if metrics_registry is not None and hasattr(
                    metrics_registry, "inc_tool_guardrail_blocks"
                ):
                    metrics_registry.inc_tool_guardrail_blocks()

        resp_id = f"resp_{uuid4().hex[:16]}"
        input_str = (
            user_input
            if isinstance(user_input, str)
            else json.dumps(user_input, ensure_ascii=False)
        )
        status = "requires_action" if blocked_or_hitl else "completed"
        output_text = (
            f"Tool guardrail halted execution: {tool_decisions}"
            if blocked_or_hitl
            else f"[{model}] Stateful turn #{len(history) + 1}: {input_str[:180]}"
        )

        # Optional JSON Schema validation if text.format.schema is supplied
        schema_check = None
        fmt_cfg = (
            (body.get("text") or {}).get("format") if isinstance(body.get("text"), dict) else None
        )
        if isinstance(fmt_cfg, dict) and isinstance(fmt_cfg.get("schema"), dict):
            candidate = str(body.get("structured_candidate") or output_text)
            schema_check = validate_and_repair_json_schema(candidate, fmt_cfg["schema"])

        history.append({"input": input_str, "output": output_text})
        record = {
            "id": resp_id,
            "object": "response",
            "tenant_id": tid,
            "model": model,
            "status": status,
            "previous_response_id": prev_id,
            "turn_count": len(history),
            "output_text": output_text,
            "output": [
                {
                    "type": "message",
                    "role": "assistant",
                    "content": [{"type": "output_text", "text": output_text}],
                }
            ],
            "tool_guardrail_decisions": tool_decisions,
            "schema_validation": schema_check,
            "history": history,
            "created_at": int(time.time()),
        }
        store.put(_NS_RESPONSES, resp_id, record, tenant_id=tid)
        # Automatically record trace into LLMOps flywheel!
        trace_mgr.record_trace(
            tenant_id=tid,
            model=model,
            prompt_text=input_str,
            output_text=output_text,
            tags=["responses-api"],
        )
        if metrics_registry is not None and hasattr(metrics_registry, "inc_responses_api"):
            metrics_registry.inc_responses_api()
        return record

    @app.get("/v1/responses/{response_id}", include_in_schema=False)
    def get_stateful_response_route(
        response_id: str, authorization: str | None = Header(default=None)
    ):
        tid, _owner = authenticate_actor_or_api_key(
            uow_factory,
            run,
            token_parser,
            authorization,
            api_key_store=getattr(app.state, "api_key_store", None),
            required_scope="inference:only",
        )
        rec = store.get(_NS_RESPONSES, response_id)
        if rec is None or rec.get("tenant_id") != tid:
            return JSONResponse(
                {"error": {"code": "NotFound", "message": "Response not found"}}, status_code=404
            )
        return rec

    return prompt_mgr, trace_mgr, tool_mgr
