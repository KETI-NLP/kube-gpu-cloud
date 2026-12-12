"""v4.0.0 Real Execution Engine: Zero-SSH K8s Actuator, Real Upstream Inference Proxy Bridge & Storage Retention GC."""

from __future__ import annotations

import json
import os
import ssl
import threading
import time
import urllib.error
import urllib.parse
import urllib.request
from collections.abc import Callable
from datetime import UTC, datetime, timedelta
from pathlib import Path
from typing import Any
from uuid import uuid4

from fastapi import Header, Request
from fastapi.responses import JSONResponse

from gpu_platform.application.org_teams import authenticate_actor_or_api_key
from gpu_platform.application.state_store import MemoryStateStore, PlatformStateStore

_NS_K8S_EXEC_JOURNAL = "v4_0_k8s_execution_journal"
_NS_UPSTREAM_PROXY = "v4_0_upstream_proxy_config"

UPSTREAM_CHANNELS = ("anthropic", "rerank", "whisper", "image", "eval")

_DEFAULT_GC_NAMESPACES = (
    "v3_0_actuation_journal",
    "v3_4_cluster_monitor_history",
    "v3_4_cluster_monitor_alerts",
    "v3_5_reaper_history",
    "v3_7_automation_history",
    "v4_0_k8s_execution_journal",
)

_SUPPORTED_K8S_KINDS: dict[str, tuple[str, str]] = {
    "Deployment": ("/apis/apps/v1", "deployments"),
    "Job": ("/apis/batch/v1", "jobs"),
    "PersistentVolumeClaim": ("/api/v1", "persistentvolumeclaims"),
    "Service": ("/api/v1", "services"),
    "ConfigMap": ("/api/v1", "configmaps"),
    "Pod": ("/api/v1", "pods"),
}


class RealK8sExecutionActuator:
    """Zero-SSH in-cluster Kubernetes HTTPS actuator with safe dry-run fallback and durable journal."""

    def __init__(
        self,
        *,
        state_store: PlatformStateStore | None = None,
        http_executor: Callable[[str, str, dict[str, Any] | None], tuple[int, dict[str, Any]]]
        | None = None,
    ) -> None:
        self._lock = threading.Lock()
        self._store: PlatformStateStore = (
            state_store if state_store is not None else MemoryStateStore()
        )
        self._http_executor = http_executor

    def runtime_status(self) -> dict[str, Any]:
        live_flag = (
            os.environ.get("GPU_PLATFORM_K8S_ACTUATION_LIVE", "false").strip().lower() == "true"
        )
        host = os.environ.get("KUBERNETES_SERVICE_HOST", "").strip()
        token_ok = Path("/var/run/secrets/kubernetes.io/serviceaccount/token").is_file()
        in_cluster = bool(host and token_ok)
        return {
            "live_env_enabled": live_flag,
            "in_cluster_sa_present": in_cluster,
            "custom_executor_injected": self._http_executor is not None,
            "live_capable": bool((live_flag and in_cluster) or self._http_executor is not None),
        }

    def _call_in_cluster(
        self, method: str, path: str, payload: dict[str, Any] | None = None, timeout_s: float = 5.0
    ) -> tuple[int, dict[str, Any]]:
        if self._http_executor is not None:
            return self._http_executor(method, path, payload)

        host = os.environ.get("KUBERNETES_SERVICE_HOST", "").strip()
        port = os.environ.get("KUBERNETES_SERVICE_PORT", "443").strip()
        token_path = Path("/var/run/secrets/kubernetes.io/serviceaccount/token")
        ca_path = Path("/var/run/secrets/kubernetes.io/serviceaccount/ca.crt")
        token = token_path.read_text(encoding="utf-8").strip()
        ctx = (
            ssl.create_default_context(cafile=str(ca_path))
            if ca_path.is_file()
            else ssl.create_default_context()
        )
        url = f"https://{host}:{port}{path}"
        headers = {"Authorization": f"Bearer {token}", "Accept": "application/json"}
        data_bytes: bytes | None = None
        if payload is not None:
            data_bytes = json.dumps(payload).encode("utf-8")
            headers["Content-Type"] = (
                "application/merge-patch+json" if method == "PATCH" else "application/json"
            )
        req = urllib.request.Request(url, data=data_bytes, headers=headers, method=method)
        try:
            with urllib.request.urlopen(req, context=ctx, timeout=timeout_s) as resp:
                raw = resp.read().decode("utf-8")
                return resp.status, (json.loads(raw) if raw.strip() else {})
        except urllib.error.HTTPError as exc:
            raw = exc.read().decode("utf-8", errors="replace")
            try:
                parsed = json.loads(raw)
            except Exception:
                parsed = {"message": raw[:400]}
            return exc.code, parsed

    def apply_manifest(
        self,
        *,
        tenant_id: str,
        owner: str,
        manifest: dict[str, Any],
        namespace: str = "default",
        dry_run: bool | None = None,
        metrics_registry=None,
    ) -> dict[str, Any]:
        if not isinstance(manifest, dict):
            raise ValueError("manifest must be a JSON object")
        kind = str(manifest.get("kind", "")).strip()
        if kind not in _SUPPORTED_K8S_KINDS:
            raise ValueError(
                f"Unsupported manifest kind '{kind}'. Supported: {', '.join(sorted(_SUPPORTED_K8S_KINDS))}"
            )
        meta = dict(manifest.get("metadata") or {})
        res_name = str(meta.get("name", "")).strip()
        if not res_name:
            raise ValueError("manifest.metadata.name is required")
        ns = str(meta.get("namespace") or namespace or "default").strip() or "default"
        api_prefix, plural = _SUPPORTED_K8S_KINDS[kind]
        create_path = f"{api_prefix}/namespaces/{ns}/{plural}"
        patch_path = f"{create_path}/{res_name}"

        st = self.runtime_status()
        eff_dry_run = True if dry_run is True else (not st["live_capable"])
        exec_id = f"k8s_{uuid4().hex[:12]}"
        now_iso = datetime.now(UTC).isoformat()

        http_status: int | None = None
        response_summary: dict[str, Any] = {}
        mode = "dry_run"
        ok = True

        if not eff_dry_run:
            mode = "live"
            http_status, body = self._call_in_cluster("POST", create_path, manifest)
            if http_status == 409:
                # Resource already exists -> idempotent merge-patch update
                http_status, body = self._call_in_cluster("PATCH", patch_path, manifest)
            ok = 200 <= int(http_status or 0) < 300
            response_summary = {
                "uid": (body.get("metadata") or {}).get("uid") if isinstance(body, dict) else None,
                "message": body.get("message") if isinstance(body, dict) else None,
            }

        rec: dict[str, Any] = {
            "id": exec_id,
            "tenant_id": tenant_id,
            "owner": owner,
            "action": "apply",
            "mode": mode,
            "ok": ok,
            "kind": kind,
            "name": res_name,
            "namespace": ns,
            "api_path": create_path,
            "http_status": http_status,
            "response": response_summary,
            "runtime_status": st,
            "created_at": now_iso,
        }
        with self._lock:
            self._store.put(_NS_K8S_EXEC_JOURNAL, exec_id, rec, tenant_id=tenant_id)
        if metrics_registry is not None and hasattr(metrics_registry, "inc_k8s_actuations"):
            metrics_registry.inc_k8s_actuations()
        return rec

    def evict_pod(
        self,
        *,
        tenant_id: str,
        owner: str,
        pod_name: str,
        namespace: str = "default",
        grace_period_seconds: int = 30,
        reason: str = "idle-reaper-or-preemption",
        dry_run: bool | None = None,
        metrics_registry=None,
    ) -> dict[str, Any]:
        pod = pod_name.strip()
        if not pod:
            raise ValueError("pod_name is required")
        ns = namespace.strip() or "default"
        grace = max(0, int(grace_period_seconds))
        del_path = f"/api/v1/namespaces/{ns}/pods/{pod}?gracePeriodSeconds={grace}"

        st = self.runtime_status()
        eff_dry_run = True if dry_run is True else (not st["live_capable"])
        exec_id = f"k8s_{uuid4().hex[:12]}"
        now_iso = datetime.now(UTC).isoformat()

        http_status: int | None = None
        response_summary: dict[str, Any] = {}
        mode = "dry_run"
        ok = True

        if not eff_dry_run:
            mode = "live"
            http_status, body = self._call_in_cluster("DELETE", del_path, None)
            ok = http_status in {200, 202, 204, 404}
            response_summary = {
                "status": body.get("status") if isinstance(body, dict) else None,
                "message": body.get("message") if isinstance(body, dict) else None,
            }

        rec: dict[str, Any] = {
            "id": exec_id,
            "tenant_id": tenant_id,
            "owner": owner,
            "action": "evict_pod",
            "mode": mode,
            "ok": ok,
            "kind": "Pod",
            "name": pod,
            "namespace": ns,
            "grace_period_seconds": grace,
            "reason": reason,
            "api_path": del_path,
            "http_status": http_status,
            "response": response_summary,
            "runtime_status": st,
            "created_at": now_iso,
        }
        with self._lock:
            self._store.put(_NS_K8S_EXEC_JOURNAL, exec_id, rec, tenant_id=tenant_id)
        if metrics_registry is not None and hasattr(metrics_registry, "inc_k8s_actuations"):
            metrics_registry.inc_k8s_actuations()
        return rec

    def list_journal(self, tenant_id: str, *, limit: int = 50) -> list[dict[str, Any]]:
        rows = self._store.list(_NS_K8S_EXEC_JOURNAL, tenant_id=tenant_id)
        rows.sort(key=lambda r: str(r.get("created_at", "")), reverse=True)
        return rows[: max(1, min(200, int(limit)))]


class RealUpstreamProxyRegistry:
    """Configurable real HTTP upstream proxy bridge for LLM, Rerank, Whisper, Image & Eval backends."""

    def __init__(self, *, state_store: PlatformStateStore | None = None) -> None:
        self._lock = threading.Lock()
        self._store: PlatformStateStore = (
            state_store if state_store is not None else MemoryStateStore()
        )

    def _env_channel(self, channel: str) -> dict[str, Any] | None:
        up = channel.upper()
        url = os.environ.get(f"GPU_PLATFORM_UPSTREAM_{up}_URL", "").strip()
        if not url:
            return None
        return {
            "url": url,
            "api_key": os.environ.get(f"GPU_PLATFORM_UPSTREAM_{up}_API_KEY", "").strip(),
            "timeout_s": float(os.environ.get(f"GPU_PLATFORM_UPSTREAM_{up}_TIMEOUT_S", "15.0")),
            "source": "env",
        }

    def set_upstreams(
        self,
        *,
        tenant_id: str,
        upstreams: dict[str, Any],
    ) -> dict[str, Any]:
        with self._lock:
            cur = self._store.get(_NS_UPSTREAM_PROXY, tenant_id) or {"channels": {}}
            channels = dict(cur.get("channels") or {})
            for ch, cfg in upstreams.items():
                name = str(ch).strip().lower()
                if name not in UPSTREAM_CHANNELS:
                    raise ValueError(
                        f"Unknown upstream channel '{ch}'. Allowed: {', '.join(UPSTREAM_CHANNELS)}"
                    )
                if cfg is None or (isinstance(cfg, dict) and not str(cfg.get("url", "")).strip()):
                    channels.pop(name, None)
                    continue
                if isinstance(cfg, str):
                    url = cfg.strip()
                    api_key = ""
                    timeout_s = 15.0
                else:
                    url = str(cfg.get("url", "")).strip()
                    api_key = str(cfg.get("api_key", "")).strip()
                    timeout_s = max(1.0, min(120.0, float(cfg.get("timeout_s", 15.0))))
                parsed = urllib.parse.urlparse(url)
                if parsed.scheme not in {"http", "https"} or not parsed.netloc:
                    raise ValueError(
                        f"Invalid upstream URL for '{name}': must be http:// or https://"
                    )
                channels[name] = {
                    "url": url,
                    "api_key": api_key,
                    "timeout_s": timeout_s,
                    "source": "tenant_config",
                    "updated_at": datetime.now(UTC).isoformat(),
                }
            rec = {
                "tenant_id": tenant_id,
                "channels": channels,
                "updated_at": datetime.now(UTC).isoformat(),
            }
            self._store.put(_NS_UPSTREAM_PROXY, tenant_id, rec, tenant_id=tenant_id)
        return self.get_upstreams(tenant_id)

    def resolve_channel(self, tenant_id: str, channel: str) -> dict[str, Any] | None:
        ch = channel.strip().lower()
        saved = self._store.get(_NS_UPSTREAM_PROXY, tenant_id) or {}
        cfg = (saved.get("channels") or {}).get(ch)
        if cfg and cfg.get("url"):
            return dict(cfg)
        return self._env_channel(ch)

    def get_upstreams(self, tenant_id: str) -> dict[str, Any]:
        out: dict[str, Any] = {}
        for ch in UPSTREAM_CHANNELS:
            cfg = self.resolve_channel(tenant_id, ch)
            if cfg is None:
                out[ch] = {"configured": False, "url": None, "source": None}
            else:
                out[ch] = {
                    "configured": True,
                    "url": cfg["url"],
                    "has_api_key": bool(cfg.get("api_key")),
                    "timeout_s": float(cfg.get("timeout_s", 15.0)),
                    "source": cfg.get("source", "tenant_config"),
                }
        return {"tenant_id": tenant_id, "upstreams": out}

    def probe_upstreams(self, tenant_id: str, *, channel: str | None = None) -> dict[str, Any]:
        targets = [channel.strip().lower()] if channel else list(UPSTREAM_CHANNELS)
        results: dict[str, Any] = {}
        for ch in targets:
            if ch not in UPSTREAM_CHANNELS:
                raise ValueError(f"Unknown upstream channel '{ch}'")
            cfg = self.resolve_channel(tenant_id, ch)
            if cfg is None:
                results[ch] = {"configured": False, "reachable": False, "reason": "not_configured"}
                continue
            t0 = time.perf_counter()
            req = urllib.request.Request(cfg["url"], method="GET")
            if cfg.get("api_key"):
                req.add_header("Authorization", f"Bearer {cfg['api_key']}")
            try:
                with urllib.request.urlopen(
                    req, timeout=min(5.0, float(cfg.get("timeout_s", 5.0)))
                ) as resp:
                    results[ch] = {
                        "configured": True,
                        "reachable": True,
                        "url": cfg["url"],
                        "http_status": resp.status,
                        "latency_ms": round((time.perf_counter() - t0) * 1000.0, 2),
                    }
            except urllib.error.HTTPError as exc:
                # 405 Method Not Allowed on POST-only inference endpoint still proves server is reachable!
                results[ch] = {
                    "configured": True,
                    "reachable": exc.code in {200, 204, 400, 401, 403, 404, 405, 422},
                    "url": cfg["url"],
                    "http_status": exc.code,
                    "latency_ms": round((time.perf_counter() - t0) * 1000.0, 2),
                }
            except Exception as exc:
                results[ch] = {
                    "configured": True,
                    "reachable": False,
                    "url": cfg["url"],
                    "error": str(exc)[:200],
                    "latency_ms": round((time.perf_counter() - t0) * 1000.0, 2),
                }
        return {"tenant_id": tenant_id, "probes": results}

    def forward_json(
        self,
        *,
        tenant_id: str,
        channel: str,
        payload: dict[str, Any],
        metrics_registry=None,
    ) -> tuple[bool, dict[str, Any] | None, dict[str, Any]]:
        """Forward a JSON request to the configured real upstream inference server if set."""
        cfg = self.resolve_channel(tenant_id, channel)
        if cfg is None:
            return False, None, {"proxied": False, "reason": "not_configured"}
        t0 = time.perf_counter()
        headers = {"Content-Type": "application/json", "Accept": "application/json"}
        if cfg.get("api_key"):
            headers["Authorization"] = f"Bearer {cfg['api_key']}"
        req = urllib.request.Request(
            cfg["url"],
            data=json.dumps(payload).encode("utf-8"),
            headers=headers,
            method="POST",
        )
        try:
            with urllib.request.urlopen(req, timeout=float(cfg.get("timeout_s", 15.0))) as resp:
                raw = resp.read().decode("utf-8")
                parsed = json.loads(raw) if raw.strip() else {}
                dur_ms = round((time.perf_counter() - t0) * 1000.0, 2)
                if metrics_registry is not None and hasattr(
                    metrics_registry, "inc_upstream_proxy_calls"
                ):
                    metrics_registry.inc_upstream_proxy_calls()
                return (
                    True,
                    parsed if isinstance(parsed, dict) else {"data": parsed},
                    {
                        "proxied": True,
                        "upstream_url": cfg["url"],
                        "http_status": resp.status,
                        "latency_ms": dur_ms,
                    },
                )
        except Exception as exc:
            return (
                False,
                None,
                {
                    "proxied": False,
                    "upstream_url": cfg["url"],
                    "fallback_reason": str(exc)[:200],
                    "latency_ms": round((time.perf_counter() - t0) * 1000.0, 2),
                },
            )


class StorageRetentionGcManager:
    """Operational telemetry & retention GC for `platform_ext.kv_records` (zero touch to core 001..068)."""

    def stats(self, state_store: PlatformStateStore) -> dict[str, Any]:
        ns_stats = state_store.namespace_stats() if hasattr(state_store, "namespace_stats") else []
        total = sum(int(item.get("records", 0)) for item in ns_stats)
        return {
            "backend": getattr(state_store, "backend_name", "unknown"),
            "indexed_on": ["(namespace, tenant_id)", "(namespace, updated_at)"],
            "total_records": total,
            "namespaces_count": len(ns_stats),
            "default_gc_namespaces": list(_DEFAULT_GC_NAMESPACES),
            "namespaces": ns_stats,
        }

    def run_gc(
        self,
        state_store: PlatformStateStore,
        *,
        retention_days: int = 30,
        namespaces: list[str] | None = None,
        dry_run: bool = True,
        now: datetime | None = None,
        metrics_registry=None,
    ) -> dict[str, Any]:
        days = max(0, int(retention_days))
        ref = now if now is not None else datetime.now(UTC)
        cutoff = (ref - timedelta(days=days)).isoformat()
        target_ns = (
            [str(n).strip() for n in namespaces if str(n).strip()]
            if namespaces
            else list(_DEFAULT_GC_NAMESPACES)
        )
        per_ns: dict[str, int] = {}
        total_pruned = 0
        if hasattr(state_store, "prune_older_than"):
            for ns in target_ns:
                cnt = int(state_store.prune_older_than(ns, cutoff, dry_run=dry_run))
                per_ns[ns] = cnt
                total_pruned += cnt

        if (
            not dry_run
            and total_pruned > 0
            and metrics_registry is not None
            and hasattr(metrics_registry, "inc_storage_gc_pruned")
        ):
            metrics_registry.inc_storage_gc_pruned(total_pruned)

        return {
            "backend": getattr(state_store, "backend_name", "unknown"),
            "dry_run": dry_run,
            "retention_days": days,
            "cutoff_iso": cutoff,
            "namespaces_scanned": target_ns,
            "pruned_by_namespace": per_ns,
            "total_pruned": total_pruned,
        }


def register_real_execution_engine_routes(
    app,
    uow_factory,
    run,
    token_parser,
    *,
    state_store: PlatformStateStore | None = None,
    metrics_registry=None,
) -> tuple[RealK8sExecutionActuator, RealUpstreamProxyRegistry, StorageRetentionGcManager]:
    active_store = state_store if state_store is not None else MemoryStateStore()
    actuator = RealK8sExecutionActuator(state_store=active_store)
    upstream_reg = RealUpstreamProxyRegistry(state_store=active_store)
    gc_mgr = StorageRetentionGcManager()

    app.state.real_k8s_actuator = actuator
    app.state.upstream_proxy_registry = upstream_reg
    app.state.storage_gc_manager = gc_mgr

    @app.post("/api/v1/execution/k8s/apply", include_in_schema=False)
    async def k8s_apply_route(request: Request, authorization: str | None = Header(default=None)):
        tid, owner = authenticate_actor_or_api_key(
            uow_factory,
            run,
            token_parser,
            authorization,
            api_key_store=getattr(app.state, "api_key_store", None),
            required_scope="ops:admin",
        )
        body = await request.json()
        req_cid = str(body.get("cluster_id") or "").strip() or "in-cluster-local"
        gr_mgr = getattr(app.state, "guardrail_profile_manager", None)
        if gr_mgr is not None and hasattr(gr_mgr, "check_cluster_access"):
            ok_c, viol_c = gr_mgr.check_cluster_access(
                tenant_id=tid,
                owner_id=owner,
                cluster_id=req_cid,
                action="admin",
                user_account_manager=getattr(app.state, "user_account_manager", None),
                team_budget_cap_manager=getattr(app.state, "team_budget_cap_manager", None),
            )
            if not ok_c and viol_c is not None:
                return JSONResponse({"ok": False, "error": viol_c}, status_code=403)
        try:
            rec = actuator.apply_manifest(
                tenant_id=tid,
                owner=owner,
                manifest=body.get("manifest") or {},
                namespace=str(body.get("namespace", "default")),
                dry_run=body.get("dry_run"),
                metrics_registry=metrics_registry,
            )
            return JSONResponse(rec, status_code=200 if rec["ok"] else 502)
        except ValueError as exc:
            return JSONResponse(
                {"error": {"code": "InvalidInput", "message": str(exc)}}, status_code=422
            )

    @app.post("/api/v1/execution/k8s/evict-pod", include_in_schema=False)
    async def k8s_evict_pod_route(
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
        req_cid = str(body.get("cluster_id") or "").strip() or "in-cluster-local"
        gr_mgr = getattr(app.state, "guardrail_profile_manager", None)
        if gr_mgr is not None and hasattr(gr_mgr, "check_cluster_access"):
            ok_c, viol_c = gr_mgr.check_cluster_access(
                tenant_id=tid,
                owner_id=owner,
                cluster_id=req_cid,
                action="admin",
                user_account_manager=getattr(app.state, "user_account_manager", None),
                team_budget_cap_manager=getattr(app.state, "team_budget_cap_manager", None),
            )
            if not ok_c and viol_c is not None:
                return JSONResponse({"ok": False, "error": viol_c}, status_code=403)
        try:
            rec = actuator.evict_pod(
                tenant_id=tid,
                owner=owner,
                pod_name=str(body.get("pod_name", "")),
                namespace=str(body.get("namespace", "default")),
                grace_period_seconds=int(body.get("grace_period_seconds", 30)),
                reason=str(body.get("reason", "operator-eviction")),
                dry_run=body.get("dry_run"),
                metrics_registry=metrics_registry,
            )
            return JSONResponse(rec, status_code=200 if rec["ok"] else 502)
        except ValueError as exc:
            return JSONResponse(
                {"error": {"code": "InvalidInput", "message": str(exc)}}, status_code=422
            )

    @app.get("/api/v1/execution/k8s/journal", include_in_schema=False)
    def k8s_journal_route(limit: int = 50, authorization: str | None = Header(default=None)):
        tid, _owner = authenticate_actor_or_api_key(
            uow_factory,
            run,
            token_parser,
            authorization,
            api_key_store=getattr(app.state, "api_key_store", None),
            required_scope="monitoring:read",
        )
        return {
            "runtime_status": actuator.runtime_status(),
            "items": actuator.list_journal(tid, limit=limit),
        }

    @app.put("/api/v1/execution/upstreams", include_in_schema=False)
    async def set_upstreams_route(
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
        try:
            upstreams = body.get("upstreams") if isinstance(body.get("upstreams"), dict) else body
            return upstream_reg.set_upstreams(tenant_id=tid, upstreams=upstreams)
        except ValueError as exc:
            return JSONResponse(
                {"error": {"code": "InvalidInput", "message": str(exc)}}, status_code=422
            )

    @app.get("/api/v1/execution/upstreams", include_in_schema=False)
    def get_upstreams_route(authorization: str | None = Header(default=None)):
        tid, _owner = authenticate_actor_or_api_key(
            uow_factory,
            run,
            token_parser,
            authorization,
            api_key_store=getattr(app.state, "api_key_store", None),
            required_scope="monitoring:read",
        )
        return upstream_reg.get_upstreams(tid)

    @app.post("/api/v1/execution/upstreams/probe", include_in_schema=False)
    async def probe_upstreams_route(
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
        except Exception:
            body = {}
        try:
            return upstream_reg.probe_upstreams(tid, channel=body.get("channel"))
        except ValueError as exc:
            return JSONResponse(
                {"error": {"code": "InvalidInput", "message": str(exc)}}, status_code=422
            )

    @app.get("/api/v1/ops/storage/stats", include_in_schema=False)
    def storage_stats_route(authorization: str | None = Header(default=None)):
        authenticate_actor_or_api_key(
            uow_factory,
            run,
            token_parser,
            authorization,
            api_key_store=getattr(app.state, "api_key_store", None),
            required_scope="monitoring:read",
        )
        return gc_mgr.stats(active_store)

    @app.post("/api/v1/ops/storage/gc", include_in_schema=False)
    async def storage_gc_route(request: Request, authorization: str | None = Header(default=None)):
        authenticate_actor_or_api_key(
            uow_factory,
            run,
            token_parser,
            authorization,
            api_key_store=getattr(app.state, "api_key_store", None),
            required_scope="ops:admin",
        )
        try:
            body = await request.json()
        except Exception:
            body = {}
        return gc_mgr.run_gc(
            active_store,
            retention_days=int(body.get("retention_days", 30)),
            namespaces=body.get("namespaces"),
            dry_run=bool(body.get("dry_run", True)),
            metrics_registry=metrics_registry,
        )

    return actuator, upstream_reg, gc_mgr
