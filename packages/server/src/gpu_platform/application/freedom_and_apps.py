"""v3.7.0 Freedom & Versatility Engine:
1) No-Code IF-THEN Event Automation Rule Engine (`/api/v1/automations/rules`, `/evaluate`),
2) Custom Blueprint Studio — Internal Org/Team App Store (`/api/v1/blueprints/custom`),
3) In-House AI Demo App Hosting — Gradio/Streamlit/ComfyUI/FastAPI with Scale-to-Zero (`/api/v1/apps`),
4) Distributed GPU Batch Map-Reduce Pipeline Engine — OCR/Whisper/Embeddings/Synthetic Data (`/api/v1/batch-jobs`)."""

from __future__ import annotations

import math
import re
import threading
from datetime import UTC, datetime
from typing import Any
from uuid import uuid4

from fastapi import Header, Request
from fastapi.responses import JSONResponse

from gpu_platform.application.org_teams import authenticate_actor_or_api_key
from gpu_platform.application.state_store import MemoryStateStore, PlatformStateStore

_NS_AUTOMATION_RULES = "v3_7_automation_rules"
_NS_CUSTOM_BLUEPRINTS = "v3_7_custom_blueprints"
_NS_HOSTED_APPS = "v3_7_hosted_apps"
_NS_BATCH_JOBS = "v3_7_gpu_batch_jobs"

_VALID_OPERATORS = {">=", "<=", ">", "<", "==", "!=", "contains"}
_VALID_ACTIONS = {
    "dispatch_webhook",
    "switch_to_spot",
    "retry_job",
    "grant_temp_quota",
    "promote_canary",
}
_VALID_FRAMEWORKS = {"gradio", "streamlit", "comfyui", "fastapi"}
_VALID_BATCH_TASKS = {"pdf_ocr", "audio_whisper", "embeddings", "synthetic_data", "custom"}


def _match_condition(actual: Any, operator: str, threshold: Any) -> bool:
    if actual is None:
        return False
    if operator == "contains":
        return str(threshold).lower() in str(actual).lower()
    if operator == "==":
        return str(actual).lower() == str(threshold).lower()
    if operator == "!=":
        return str(actual).lower() != str(threshold).lower()
    try:
        a_num = float(actual)
        t_num = float(threshold)
    except (TypeError, ValueError):
        return False
    if operator == ">=":
        return a_num >= t_num
    if operator == "<=":
        return a_num <= t_num
    if operator == ">":
        return a_num > t_num
    if operator == "<":
        return a_num < t_num
    return False


class AutomationRuleManager:
    """Declarative IF-THEN Event Automation Rule Engine backed by PlatformStateStore."""

    def __init__(self, *, state_store: PlatformStateStore | None = None) -> None:
        self._lock = threading.Lock()
        self._store: PlatformStateStore = (
            state_store if state_store is not None else MemoryStateStore()
        )

    def create_rule(
        self,
        *,
        tenant_id: str,
        owner: str,
        name: str,
        trigger_event: str,
        condition_field: str,
        operator: str,
        threshold: Any,
        action_type: str,
        action_params: dict[str, Any] | None = None,
        enabled: bool = True,
    ) -> dict[str, Any]:
        clean_name = name.strip()
        trig = trigger_event.strip()
        field = condition_field.strip()
        op = operator.strip()
        act = action_type.strip()
        if not clean_name or not trig or not field:
            raise ValueError("name, trigger_event, and condition_field are required")
        if op not in _VALID_OPERATORS:
            raise ValueError(f"operator must be one of {sorted(_VALID_OPERATORS)}")
        if act not in _VALID_ACTIONS:
            raise ValueError(f"action_type must be one of {sorted(_VALID_ACTIONS)}")
        rule_id = f"rule_{uuid4().hex[:12]}"
        rec = {
            "id": rule_id,
            "tenant_id": tenant_id,
            "owner": owner,
            "name": clean_name,
            "trigger_event": trig,
            "condition_field": field,
            "operator": op,
            "threshold": threshold,
            "action_type": act,
            "action_params": dict(action_params or {}),
            "enabled": bool(enabled),
            "trigger_count": 0,
            "created_at": datetime.now(UTC).isoformat(),
        }
        with self._lock:
            self._store.put(_NS_AUTOMATION_RULES, rule_id, rec, tenant_id=tenant_id)
        return rec

    def list_rules(self, tenant_id: str) -> list[dict[str, Any]]:
        rows = self._store.list(_NS_AUTOMATION_RULES, tenant_id=tenant_id)
        rows.sort(key=lambda r: str(r.get("created_at", "")), reverse=True)
        return rows

    def delete_rule(self, tenant_id: str, rule_id: str) -> bool:
        with self._lock:
            rec = self._store.get(_NS_AUTOMATION_RULES, rule_id)
            if rec is None or rec.get("tenant_id") != tenant_id:
                return False
            self._store.delete(_NS_AUTOMATION_RULES, rule_id)
            return True

    def evaluate(
        self,
        *,
        tenant_id: str,
        event_type: str,
        metrics: dict[str, Any],
        dry_run: bool = False,
        notification_manager=None,
        metrics_registry=None,
    ) -> dict[str, Any]:
        matched: list[dict[str, Any]] = []
        ev = event_type.strip()
        with self._lock:
            rules = self._store.list(_NS_AUTOMATION_RULES, tenant_id=tenant_id)
            for rule in rules:
                if not rule.get("enabled", True):
                    continue
                if rule.get("trigger_event") not in {ev, "*"}:
                    continue
                actual = metrics.get(str(rule["condition_field"]))
                if _match_condition(actual, str(rule["operator"]), rule["threshold"]):
                    exec_info = {
                        "rule_id": rule["id"],
                        "rule_name": rule["name"],
                        "action_type": rule["action_type"],
                        "action_params": rule.get("action_params") or {},
                        "matched_field": rule["condition_field"],
                        "actual_value": actual,
                        "dry_run": dry_run,
                        "executed": not dry_run,
                    }
                    if not dry_run:
                        rule["trigger_count"] = int(rule.get("trigger_count", 0)) + 1
                        self._store.put(
                            _NS_AUTOMATION_RULES, str(rule["id"]), rule, tenant_id=tenant_id
                        )
                        if (
                            rule["action_type"] == "dispatch_webhook"
                            and notification_manager is not None
                            and hasattr(notification_manager, "dispatch_event")
                        ):
                            notification_manager.dispatch_event(
                                tenant_id=tenant_id,
                                event_type="job.failed",
                                message=f"[AUTOMATION:{rule['name']}] {ev} ({rule['condition_field']}={actual})",
                            )
                    matched.append(exec_info)

        if (
            not dry_run
            and matched
            and metrics_registry is not None
            and hasattr(metrics_registry, "inc_automation_triggers")
        ):
            metrics_registry.inc_automation_triggers(len(matched))

        return {
            "event_type": ev,
            "dry_run": dry_run,
            "matched_count": len(matched),
            "actions": matched,
        }


class CustomBlueprintManager:
    """Internal Org/Team Custom Blueprint Studio with parameterized launch & cost preview."""

    def __init__(self, *, state_store: PlatformStateStore | None = None) -> None:
        self._lock = threading.Lock()
        self._store: PlatformStateStore = (
            state_store if state_store is not None else MemoryStateStore()
        )

    def create(
        self,
        *,
        tenant_id: str,
        owner: str,
        slug: str,
        title: str,
        image: str,
        command: list[str],
        category: str = "custom",
        version: str = "1.0.0",
        default_gpus: int = 1,
        gpu_sku: str = "NVIDIA-H100-80GB",
        parameters_schema: dict[str, Any] | None = None,
        visibility: str = "org",
        estimated_uc_per_gpu_hr: int = 3100,
    ) -> dict[str, Any]:
        s = re.sub(r"[^a-z0-9-]+", "-", slug.strip().lower()).strip("-")
        if not s or not title.strip() or not image.strip() or not command:
            raise ValueError("slug, title, image, and non-empty command are required")
        vis = visibility.strip().lower()
        if vis not in {"team", "org"}:
            vis = "org"
        bp_id = f"cbp_{uuid4().hex[:12]}"
        rec = {
            "id": bp_id,
            "tenant_id": tenant_id,
            "owner": owner,
            "slug": s,
            "title": title.strip(),
            "category": category.strip() or "custom",
            "version": version.strip() or "1.0.0",
            "image": image.strip(),
            "command": [str(c) for c in command],
            "default_gpus": max(1, int(default_gpus)),
            "gpu_sku": gpu_sku.strip() or "NVIDIA-H100-80GB",
            "parameters_schema": dict(parameters_schema or {}),
            "visibility": vis,
            "estimated_uc_per_gpu_hr": max(1, int(estimated_uc_per_gpu_hr)),
            "created_at": datetime.now(UTC).isoformat(),
        }
        with self._lock:
            self._store.put(_NS_CUSTOM_BLUEPRINTS, bp_id, rec, tenant_id=tenant_id)
        return rec

    def list_blueprints(self, tenant_id: str) -> list[dict[str, Any]]:
        rows = self._store.list(_NS_CUSTOM_BLUEPRINTS, tenant_id=tenant_id)
        rows.sort(key=lambda r: str(r.get("created_at", "")), reverse=True)
        return rows

    def get(self, tenant_id: str, blueprint_id: str) -> dict[str, Any]:
        rec = self._store.get(_NS_CUSTOM_BLUEPRINTS, blueprint_id)
        if rec is None or rec.get("tenant_id") != tenant_id:
            raise KeyError(f"Custom blueprint '{blueprint_id}' not found")
        return rec

    def delete(self, tenant_id: str, blueprint_id: str) -> bool:
        with self._lock:
            rec = self._store.get(_NS_CUSTOM_BLUEPRINTS, blueprint_id)
            if rec is None or rec.get("tenant_id") != tenant_id:
                return False
            self._store.delete(_NS_CUSTOM_BLUEPRINTS, blueprint_id)
            return True


class AppHostingManager:
    """In-House AI Demo App Hosting (Gradio / Streamlit / ComfyUI / FastAPI) with Scale-to-Zero."""

    def __init__(self, *, state_store: PlatformStateStore | None = None) -> None:
        self._lock = threading.Lock()
        self._store: PlatformStateStore = (
            state_store if state_store is not None else MemoryStateStore()
        )

    def deploy_app(
        self,
        *,
        tenant_id: str,
        owner: str,
        name: str,
        framework: str = "gradio",
        image: str = "nvcr.io/nvidia/pytorch:25.01-py3",
        entrypoint: str = "python app.py",
        gpu_count: int = 1,
        gpu_sku: str = "NVIDIA-L40S-48GB",
        access_level: str = "team",
        scale_to_zero_idle_min: int = 20,
        base_url: str = "https://gpu.your-org.internal",
        metrics_registry=None,
    ) -> dict[str, Any]:
        clean_name = name.strip()
        if not clean_name:
            raise ValueError("name is required")
        fw = framework.strip().lower()
        if fw not in _VALID_FRAMEWORKS:
            raise ValueError(f"framework must be one of {sorted(_VALID_FRAMEWORKS)}")
        acc = access_level.strip().lower()
        if acc not in {"private", "team", "org"}:
            acc = "team"
        port = {"gradio": 7860, "streamlit": 8501, "comfyui": 8188, "fastapi": 8000}[fw]
        app_id = f"app_{uuid4().hex[:12]}"
        slug = re.sub(r"[^a-z0-9-]+", "-", clean_name.lower()).strip("-") or "ai-app"

        k8s_manifest = {
            "apiVersion": "apps/v1",
            "kind": "Deployment",
            "metadata": {
                "name": f"gp-app-{slug[:32]}-{app_id[-6:]}",
                "annotations": {
                    "gpu-platform.io/scale-to-zero-idle-min": str(
                        max(1, int(scale_to_zero_idle_min))
                    ),
                    "gpu-platform.io/access-level": acc,
                },
            },
            "spec": {
                "replicas": 1,
                "template": {
                    "spec": {
                        "containers": [
                            {
                                "name": fw,
                                "image": image.strip(),
                                "command": ["bash", "-lc", entrypoint.strip() or "python app.py"],
                                "ports": [{"containerPort": port}],
                                "resources": {"limits": {"nvidia.com/gpu": max(0, int(gpu_count))}},
                            }
                        ]
                    }
                },
            },
        }

        rec = {
            "id": app_id,
            "tenant_id": tenant_id,
            "owner": owner,
            "name": clean_name,
            "framework": fw,
            "image": image.strip(),
            "entrypoint": entrypoint.strip(),
            "port": port,
            "gpu_count": max(0, int(gpu_count)),
            "gpu_sku": gpu_sku.strip(),
            "access_level": acc,
            "scale_to_zero_idle_min": max(1, int(scale_to_zero_idle_min)),
            "state": "Running",
            "share_url": f"{base_url.rstrip('/')}/apps/{app_id}/",
            "k8s_deployment_manifest": k8s_manifest,
            "created_at": datetime.now(UTC).isoformat(),
        }
        with self._lock:
            self._store.put(_NS_HOSTED_APPS, app_id, rec, tenant_id=tenant_id)
        if metrics_registry is not None and hasattr(metrics_registry, "inc_hosted_apps"):
            metrics_registry.inc_hosted_apps()
        return rec

    def list_apps(self, tenant_id: str) -> list[dict[str, Any]]:
        rows = self._store.list(_NS_HOSTED_APPS, tenant_id=tenant_id)
        rows.sort(key=lambda r: str(r.get("created_at", "")), reverse=True)
        return rows

    def set_state(self, tenant_id: str, app_id: str, new_state: str) -> dict[str, Any]:
        with self._lock:
            rec = self._store.get(_NS_HOSTED_APPS, app_id)
            if rec is None or rec.get("tenant_id") != tenant_id:
                raise KeyError(f"App '{app_id}' not found")
            rec["state"] = new_state
            rec["k8s_deployment_manifest"]["spec"]["replicas"] = 0 if new_state == "Sleeping" else 1
            rec["updated_at"] = datetime.now(UTC).isoformat()
            self._store.put(_NS_HOSTED_APPS, app_id, rec, tenant_id=tenant_id)
            return rec

    def delete_app(self, tenant_id: str, app_id: str) -> bool:
        with self._lock:
            rec = self._store.get(_NS_HOSTED_APPS, app_id)
            if rec is None or rec.get("tenant_id") != tenant_id:
                return False
            self._store.delete(_NS_HOSTED_APPS, app_id)
            return True


class GpuBatchPipelineManager:
    """Distributed GPU Batch Map-Reduce Pipeline Engine (OCR/Whisper/Embeddings/Synthetic Data)."""

    def __init__(self, *, state_store: PlatformStateStore | None = None) -> None:
        self._lock = threading.Lock()
        self._store: PlatformStateStore = (
            state_store if state_store is not None else MemoryStateStore()
        )

    def submit_job(
        self,
        *,
        tenant_id: str,
        owner: str,
        name: str,
        task_type: str = "pdf_ocr",
        total_items: int = 1000,
        chunk_size: int = 100,
        worker_gpus: int = 2,
        gpu_sku: str = "NVIDIA-L40S-48GB",
        max_retries: int = 2,
    ) -> dict[str, Any]:
        clean_name = name.strip()
        if not clean_name:
            raise ValueError("name is required")
        tt = task_type.strip().lower()
        if tt not in _VALID_BATCH_TASKS:
            raise ValueError(f"task_type must be one of {sorted(_VALID_BATCH_TASKS)}")
        tot = max(1, int(total_items))
        csz = max(1, int(chunk_size))
        n_chunks = math.ceil(tot / csz)
        job_id = f"bjob_{uuid4().hex[:12]}"
        rec = {
            "id": job_id,
            "tenant_id": tenant_id,
            "owner": owner,
            "name": clean_name,
            "task_type": tt,
            "total_items": tot,
            "chunk_size": csz,
            "total_chunks": n_chunks,
            "completed_chunks": 0,
            "failed_chunks": 0,
            "retried_chunks": 0,
            "worker_gpus": max(1, int(worker_gpus)),
            "gpu_sku": gpu_sku.strip(),
            "max_retries": max(0, int(max_retries)),
            "status": "Running",
            "progress_pct": 0.0,
            "items_per_sec": 0.0,
            "eta_seconds": None,
            "created_at": datetime.now(UTC).isoformat(),
        }
        with self._lock:
            self._store.put(_NS_BATCH_JOBS, job_id, rec, tenant_id=tenant_id)
        return rec

    def list_jobs(self, tenant_id: str) -> list[dict[str, Any]]:
        rows = self._store.list(_NS_BATCH_JOBS, tenant_id=tenant_id)
        rows.sort(key=lambda r: str(r.get("created_at", "")), reverse=True)
        return rows

    def get_job(self, tenant_id: str, job_id: str) -> dict[str, Any]:
        rec = self._store.get(_NS_BATCH_JOBS, job_id)
        if rec is None or rec.get("tenant_id") != tenant_id:
            raise KeyError(f"Batch job '{job_id}' not found")
        return rec

    def advance_job(
        self,
        *,
        tenant_id: str,
        job_id: str,
        completed_delta: int = 0,
        failed_delta: int = 0,
        elapsed_seconds: float = 10.0,
        metrics_registry=None,
    ) -> dict[str, Any]:
        with self._lock:
            rec = self._store.get(_NS_BATCH_JOBS, job_id)
            if rec is None or rec.get("tenant_id") != tenant_id:
                raise KeyError(f"Batch job '{job_id}' not found")
            tot_chunks = int(rec["total_chunks"])
            comp = min(tot_chunks, int(rec["completed_chunks"]) + max(0, int(completed_delta)))
            # Automatically schedule retries for failed chunks if budget allows
            fail_in = max(0, int(failed_delta))
            auto_retried = 0
            perm_failed = int(rec["failed_chunks"])
            if fail_in > 0:
                if int(rec["retried_chunks"]) < int(rec["max_retries"]) * tot_chunks:
                    auto_retried = fail_in
                else:
                    perm_failed += fail_in
            rec["completed_chunks"] = comp
            rec["retried_chunks"] = int(rec["retried_chunks"]) + auto_retried
            rec["failed_chunks"] = perm_failed
            done_items = min(int(rec["total_items"]), comp * int(rec["chunk_size"]))
            ips = round(done_items / max(0.1, float(elapsed_seconds)), 1)
            rem_items = max(0, int(rec["total_items"]) - done_items)
            rec["progress_pct"] = round((comp / max(1, tot_chunks)) * 100.0, 1)
            rec["items_per_sec"] = ips
            rec["eta_seconds"] = round(rem_items / ips, 1) if ips > 0 and rem_items > 0 else 0.0
            if comp + perm_failed >= tot_chunks:
                rec["status"] = "Completed" if perm_failed == 0 else "PartialFailed"
            rec["updated_at"] = datetime.now(UTC).isoformat()
            self._store.put(_NS_BATCH_JOBS, job_id, rec, tenant_id=tenant_id)

        if (
            completed_delta > 0
            and metrics_registry is not None
            and hasattr(metrics_registry, "inc_batch_chunks_completed")
        ):
            metrics_registry.inc_batch_chunks_completed(int(completed_delta))
        return rec


def register_freedom_and_apps_routes(
    app,
    uow_factory,
    run,
    token_parser,
    *,
    state_store: PlatformStateStore | None = None,
    metrics_registry=None,
) -> tuple[
    AutomationRuleManager, CustomBlueprintManager, AppHostingManager, GpuBatchPipelineManager
]:
    auto_mgr = AutomationRuleManager(state_store=state_store)
    cbp_mgr = CustomBlueprintManager(state_store=state_store)
    app_mgr = AppHostingManager(state_store=state_store)
    batch_mgr = GpuBatchPipelineManager(state_store=state_store)
    app.state.automation_rule_manager = auto_mgr
    app.state.custom_blueprint_manager = cbp_mgr
    app.state.app_hosting_manager = app_mgr
    app.state.gpu_batch_pipeline_manager = batch_mgr

    # 1) IF-THEN Automation Rules
    @app.post("/api/v1/automations/rules", include_in_schema=False)
    async def create_auto_rule_route(
        request: Request, authorization: str | None = Header(default=None)
    ):
        tid, owner = authenticate_actor_or_api_key(
            uow_factory,
            run,
            token_parser,
            authorization,
            api_key_store=getattr(app.state, "api_key_store", None),
            required_scope="ops:admin",
        )
        body = await request.json()
        try:
            rec = auto_mgr.create_rule(
                tenant_id=tid,
                owner=owner,
                name=str(body.get("name", "")),
                trigger_event=str(body.get("trigger_event", "")),
                condition_field=str(body.get("condition_field", "")),
                operator=str(body.get("operator", ">=")),
                threshold=body.get("threshold"),
                action_type=str(body.get("action_type", "dispatch_webhook")),
                action_params=body.get("action_params"),
                enabled=bool(body.get("enabled", True)),
            )
            return JSONResponse(rec, status_code=201)
        except ValueError as exc:
            return JSONResponse(
                {"error": {"code": "InvalidInput", "message": str(exc)}}, status_code=422
            )

    @app.get("/api/v1/automations/rules", include_in_schema=False)
    def list_auto_rules_route(authorization: str | None = Header(default=None)):
        tid, _owner = authenticate_actor_or_api_key(
            uow_factory,
            run,
            token_parser,
            authorization,
            api_key_store=getattr(app.state, "api_key_store", None),
            required_scope="monitoring:read",
        )
        return {"items": auto_mgr.list_rules(tid)}

    @app.delete("/api/v1/automations/rules/{rule_id}", include_in_schema=False)
    def delete_auto_rule_route(rule_id: str, authorization: str | None = Header(default=None)):
        tid, _owner = authenticate_actor_or_api_key(
            uow_factory,
            run,
            token_parser,
            authorization,
            api_key_store=getattr(app.state, "api_key_store", None),
            required_scope="ops:admin",
        )
        if not auto_mgr.delete_rule(tid, rule_id):
            return JSONResponse(
                {"error": {"code": "NotFound", "message": f"Rule '{rule_id}' not found"}},
                status_code=404,
            )
        return {"deleted": True, "id": rule_id}

    @app.post("/api/v1/automations/evaluate", include_in_schema=False)
    async def eval_auto_rules_route(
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
        body = await request.json()
        return auto_mgr.evaluate(
            tenant_id=tid,
            event_type=str(body.get("event_type", "")),
            metrics=dict(body.get("metrics") or {}),
            dry_run=bool(body.get("dry_run", False)),
            notification_manager=getattr(app.state, "notification_preference_manager", None),
            metrics_registry=metrics_registry,
        )

    # 2) Custom Blueprint Studio
    @app.post("/api/v1/blueprints/custom", include_in_schema=False)
    async def create_custom_bp_route(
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
        body = await request.json()
        try:
            rec = cbp_mgr.create(
                tenant_id=tid,
                owner=owner,
                slug=str(body.get("slug", "")),
                title=str(body.get("title", "")),
                image=str(body.get("image", "")),
                command=list(body.get("command") or []),
                category=str(body.get("category", "custom")),
                version=str(body.get("version", "1.0.0")),
                default_gpus=int(body.get("default_gpus", 1)),
                gpu_sku=str(body.get("gpu_sku", "NVIDIA-H100-80GB")),
                parameters_schema=body.get("parameters_schema"),
                visibility=str(body.get("visibility", "org")),
                estimated_uc_per_gpu_hr=int(body.get("estimated_uc_per_gpu_hr", 3100)),
            )
            return JSONResponse(rec, status_code=201)
        except ValueError as exc:
            return JSONResponse(
                {"error": {"code": "InvalidInput", "message": str(exc)}}, status_code=422
            )

    @app.get("/api/v1/blueprints/custom", include_in_schema=False)
    def list_custom_bps_route(authorization: str | None = Header(default=None)):
        tid, _owner = authenticate_actor_or_api_key(
            uow_factory,
            run,
            token_parser,
            authorization,
            api_key_store=getattr(app.state, "api_key_store", None),
            required_scope="blueprints:read",
        )
        return {"items": cbp_mgr.list_blueprints(tid)}

    @app.delete("/api/v1/blueprints/custom/{blueprint_id}", include_in_schema=False)
    def delete_custom_bp_route(blueprint_id: str, authorization: str | None = Header(default=None)):
        tid, _owner = authenticate_actor_or_api_key(
            uow_factory,
            run,
            token_parser,
            authorization,
            api_key_store=getattr(app.state, "api_key_store", None),
            required_scope="workloads:submit",
        )
        if not cbp_mgr.delete(tid, blueprint_id):
            return JSONResponse(
                {"error": {"code": "NotFound", "message": "Blueprint not found"}}, status_code=404
            )
        return {"deleted": True, "id": blueprint_id}

    @app.post("/api/v1/blueprints/custom/{blueprint_id}/launch", include_in_schema=False)
    async def launch_custom_bp_route(
        blueprint_id: str, request: Request, authorization: str | None = Header(default=None)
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
            bp = cbp_mgr.get(tid, blueprint_id)
        except KeyError as exc:
            return JSONResponse(
                {"error": {"code": "NotFound", "message": str(exc)}}, status_code=404
            )
        try:
            body = await request.json()
        except Exception:
            body = {}
        params = dict(body.get("parameters") or {})
        gpus = max(1, int(body.get("gpus", bp["default_gpus"])))
        hours = max(0.5, float(body.get("hours", 2.0)))
        rendered_cmd = [
            c.format(**params) if params and "{" in c else c for c in list(bp["command"])
        ]
        out: dict[str, Any] = {
            "blueprint_id": blueprint_id,
            "slug": bp["slug"],
            "rendered_command": rendered_cmd,
            "gpus": gpus,
            "gpu_sku": bp["gpu_sku"],
            "estimated_microcredits": int(round(gpus * hours * int(bp["estimated_uc_per_gpu_hr"]))),
        }
        if bool(body.get("auto_submit", True)):
            qr = getattr(app.state, "quick_run_manager", None)
            if qr is not None:
                out["submitted_run"] = qr.submit_quick_run(
                    tenant_id=tid,
                    owner=owner,
                    command=rendered_cmd,
                    gpus=gpus,
                    gpu_sku=str(bp["gpu_sku"]),
                    name=f"bp-{bp['slug']}",
                )
        return out

    # 3) In-House AI Demo App Hosting (Gradio/Streamlit/ComfyUI/FastAPI)
    @app.post("/api/v1/apps", include_in_schema=False)
    async def deploy_hosted_app_route(
        request: Request, authorization: str | None = Header(default=None)
    ):
        tid, owner = authenticate_actor_or_api_key(
            uow_factory,
            run,
            token_parser,
            authorization,
            api_key_store=getattr(app.state, "api_key_store", None),
            required_scope="workspaces:launch",
        )
        body = await request.json()
        try:
            rec = app_mgr.deploy_app(
                tenant_id=tid,
                owner=owner,
                name=str(body.get("name", "")),
                framework=str(body.get("framework", "gradio")),
                image=str(body.get("image", "nvcr.io/nvidia/pytorch:25.01-py3")),
                entrypoint=str(body.get("entrypoint", "python app.py")),
                gpu_count=int(body.get("gpu_count", 1)),
                gpu_sku=str(body.get("gpu_sku", "NVIDIA-L40S-48GB")),
                access_level=str(body.get("access_level", "team")),
                scale_to_zero_idle_min=int(body.get("scale_to_zero_idle_min", 20)),
                metrics_registry=metrics_registry,
            )
            return JSONResponse(rec, status_code=201)
        except ValueError as exc:
            return JSONResponse(
                {"error": {"code": "InvalidInput", "message": str(exc)}}, status_code=422
            )

    @app.get("/api/v1/apps", include_in_schema=False)
    def list_hosted_apps_route(authorization: str | None = Header(default=None)):
        tid, _owner = authenticate_actor_or_api_key(
            uow_factory,
            run,
            token_parser,
            authorization,
            api_key_store=getattr(app.state, "api_key_store", None),
            required_scope="monitoring:read",
        )
        return {"items": app_mgr.list_apps(tid)}

    @app.post("/api/v1/apps/{app_id}/sleep", include_in_schema=False)
    def sleep_hosted_app_route(app_id: str, authorization: str | None = Header(default=None)):
        tid, _owner = authenticate_actor_or_api_key(
            uow_factory,
            run,
            token_parser,
            authorization,
            api_key_store=getattr(app.state, "api_key_store", None),
            required_scope="workspaces:launch",
        )
        try:
            return app_mgr.set_state(tid, app_id, "Sleeping")
        except KeyError as exc:
            return JSONResponse(
                {"error": {"code": "NotFound", "message": str(exc)}}, status_code=404
            )

    @app.post("/api/v1/apps/{app_id}/wake", include_in_schema=False)
    def wake_hosted_app_route(app_id: str, authorization: str | None = Header(default=None)):
        tid, _owner = authenticate_actor_or_api_key(
            uow_factory,
            run,
            token_parser,
            authorization,
            api_key_store=getattr(app.state, "api_key_store", None),
            required_scope="workspaces:launch",
        )
        try:
            return app_mgr.set_state(tid, app_id, "Running")
        except KeyError as exc:
            return JSONResponse(
                {"error": {"code": "NotFound", "message": str(exc)}}, status_code=404
            )

    @app.delete("/api/v1/apps/{app_id}", include_in_schema=False)
    def delete_hosted_app_route(app_id: str, authorization: str | None = Header(default=None)):
        tid, _owner = authenticate_actor_or_api_key(
            uow_factory,
            run,
            token_parser,
            authorization,
            api_key_store=getattr(app.state, "api_key_store", None),
            required_scope="workspaces:launch",
        )
        if not app_mgr.delete_app(tid, app_id):
            return JSONResponse(
                {"error": {"code": "NotFound", "message": "App not found"}}, status_code=404
            )
        return {"deleted": True, "id": app_id}

    # 4) Distributed GPU Batch Map-Reduce Pipeline Engine
    @app.post("/api/v1/batch-jobs", include_in_schema=False)
    async def create_batch_job_route(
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
        body = await request.json()
        try:
            rec = batch_mgr.submit_job(
                tenant_id=tid,
                owner=owner,
                name=str(body.get("name", "")),
                task_type=str(body.get("task_type", "pdf_ocr")),
                total_items=int(body.get("total_items", 1000)),
                chunk_size=int(body.get("chunk_size", 100)),
                worker_gpus=int(body.get("worker_gpus", 2)),
                gpu_sku=str(body.get("gpu_sku", "NVIDIA-L40S-48GB")),
                max_retries=int(body.get("max_retries", 2)),
            )
            return JSONResponse(rec, status_code=201)
        except ValueError as exc:
            return JSONResponse(
                {"error": {"code": "InvalidInput", "message": str(exc)}}, status_code=422
            )

    @app.get("/api/v1/batch-jobs", include_in_schema=False)
    def list_batch_jobs_route(authorization: str | None = Header(default=None)):
        tid, _owner = authenticate_actor_or_api_key(
            uow_factory,
            run,
            token_parser,
            authorization,
            api_key_store=getattr(app.state, "api_key_store", None),
            required_scope="monitoring:read",
        )
        return {"items": batch_mgr.list_jobs(tid)}

    @app.post("/api/v1/batch-jobs/{job_id}/advance", include_in_schema=False)
    async def advance_batch_job_route(
        job_id: str, request: Request, authorization: str | None = Header(default=None)
    ):
        tid, _owner = authenticate_actor_or_api_key(
            uow_factory,
            run,
            token_parser,
            authorization,
            api_key_store=getattr(app.state, "api_key_store", None),
            required_scope="workloads:submit",
        )
        body = await request.json()
        try:
            return batch_mgr.advance_job(
                tenant_id=tid,
                job_id=job_id,
                completed_delta=int(body.get("completed_delta", 0)),
                failed_delta=int(body.get("failed_delta", 0)),
                elapsed_seconds=float(body.get("elapsed_seconds", 10.0)),
                metrics_registry=metrics_registry,
            )
        except KeyError as exc:
            return JSONResponse(
                {"error": {"code": "NotFound", "message": str(exc)}}, status_code=404
            )

    return auto_mgr, cbp_mgr, app_mgr, batch_mgr
