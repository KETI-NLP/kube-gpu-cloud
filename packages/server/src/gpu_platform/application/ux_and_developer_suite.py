"""v3.6.0 Everyday UX & Zero-Friction Developer Suite:
1) Workspace 1-Click IDE Connect Profile (VS Code Remote / Cursor / .devcontainer / Zero-SSH port-forward),
2) Checkpoint Catalog, Retention Prune (keep_last + keep_best), 1-Click Resume & Model Promotion,
3) Smart Submit Advisor (Fastest Now vs Off-Peak 30% vs Spot Backfill 40% + Team Budget Check),
4) Air-Gapped Natural-Language Copilot (Korean/English intent router invoking live internal engines),
5) 1-Click Team Onboarding Bootstrapper (Org/Team + IAM + Budget Cap + Volume + Scoped API Key + Alerts + Welcome Kit)."""

from __future__ import annotations

import base64
import hashlib
import json
import re
import threading
from datetime import UTC, datetime
from typing import Any
from uuid import uuid4

from fastapi import Header, Request
from fastapi.responses import JSONResponse

from gpu_platform.application.dx_volumes_secrets import diagnose_job_failure
from gpu_platform.application.iam_policy import PRESET_ROLES
from gpu_platform.application.org_teams import authenticate_actor_or_api_key
from gpu_platform.application.state_store import MemoryStateStore, PlatformStateStore
from gpu_platform.application.training_algorithms import plan_3d_parallelism

_NS_CHECKPOINT_CATALOG = "v3_6_checkpoint_catalog"

_SKU_RATES_UC_HR: dict[str, tuple[int, float]] = {
    "NVIDIA-H200-141GB": (4200, 0.70),
    "NVIDIA-H100-80GB": (3100, 0.65),
    "NVIDIA-A100-80GB": (1850, 0.40),
    "NVIDIA-L40S-48GB": (1150, 0.35),
    "NVIDIA-RTX-4090-24GB": (650, 0.45),
}


def build_workspace_connect_profile(
    *,
    workspace_id: str,
    namespace: str = "gpu-platform",
    ide: str = "vscode",
    local_port: int = 8888,
    base_url: str = "https://gpu.your-org.internal",
    pod_name: str | None = None,
) -> dict[str, Any]:
    """Generate Zero-SSH IDE connection artifacts (VS Code/Cursor URI, port-forward, .devcontainer, Jupyter URL)."""
    ws_clean = workspace_id.strip()
    if not ws_clean:
        raise ValueError("workspace_id is required")
    pod = (pod_name or f"gp-ws-{re.sub(r'[^a-z0-9-]+', '-', ws_clean.lower())[:32]}").strip("-")
    port = max(1024, min(65535, int(local_port)))
    ide_norm = ide.strip().lower()
    if ide_norm not in {"vscode", "cursor", "jupyter", "pycharm"}:
        ide_norm = "vscode"

    k8s_payload = json.dumps({"pod": pod, "namespace": namespace}, separators=(",", ":")).encode()
    hex_ref = k8s_payload.hex()
    vscode_uri = (
        f"vscode://vscode-remote/k8s-container+podname={pod}+namespace={namespace}/workspace"
    )
    cursor_uri = (
        f"cursor://vscode-remote/k8s-container+podname={pod}+namespace={namespace}/workspace"
    )
    proxy_url = f"{base_url.rstrip('/')}/workspaces/{ws_clean}/proxy/"
    port_forward_cmd = f"kubectl -n {namespace} port-forward pod/{pod} {port}:8888"

    ssh_config_snippet = (
        f"# Zero-SSH Kubernetes port-forward tunnel for workspace {ws_clean}\n"
        f"Host gp-ws-{ws_clean[:12]}\n"
        f"  HostName 127.0.0.1\n"
        f"  Port {port}\n"
        f"  User researcher\n"
        f"  StrictHostKeyChecking no\n"
        f"  # Start tunnel first: {port_forward_cmd}\n"
    )

    devcontainer_json = {
        "name": f"Kube GPU Cloud Workspace ({ws_clean})",
        "remoteUser": "researcher",
        "workspaceFolder": "/workspace",
        "forwardPorts": [port, 6006],
        "customizations": {
            "vscode": {
                "extensions": [
                    "ms-python.python",
                    "ms-toolsai.jupyter",
                    "ms-kubernetes-tools.vscode-kubernetes-tools",
                ]
            }
        },
        "postStartCommand": "nvidia-smi || true",
    }

    return {
        "workspace_id": ws_clean,
        "zero_ssh_compliant": True,
        "preferred_ide": ide_norm,
        "pod_name": pod,
        "namespace": namespace,
        "local_port": port,
        "vscode_remote_uri": vscode_uri,
        "cursor_remote_uri": cursor_uri,
        "jupyter_proxy_url": proxy_url,
        "port_forward_command": port_forward_cmd,
        "attach_token_hint": base64.urlsafe_b64encode(hex_ref.encode()[:24]).decode().rstrip("="),
        "ssh_config_snippet": ssh_config_snippet,
        "devcontainer_json": devcontainer_json,
    }


def compute_smart_submit_plan(
    *,
    gpu_sku: str = "NVIDIA-H100-80GB",
    gpus: int = 4,
    duration_hours: float = 6.0,
    team_id: str | None = None,
    budget_eval: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """Compare Fastest Now vs Off-Peak (30% off) vs Spot Backfill (40% off) with live team budget check."""
    sku = gpu_sku.strip() or "NVIDIA-H100-80GB"
    rate_uc_hr, kw_per_gpu = _SKU_RATES_UC_HR.get(sku, (2000, 0.45))
    n_gpus = max(1, int(gpus))
    hrs = max(0.25, float(duration_hours))

    base_cost = int(round(rate_uc_hr * n_gpus * hrs))
    offpeak_cost = int(round(base_cost * 0.70))
    spot_cost = int(round(base_cost * 0.60))

    # Carbon intensity: daytime ~0.46 kgCO2/kWh vs off-peak ~0.31 kgCO2/kWh
    energy_kwh = round(kw_per_gpu * n_gpus * hrs, 2)
    co2_now = round(energy_kwh * 0.46, 2)
    co2_offpeak = round(energy_kwh * 0.31, 2)

    options = [
        {
            "option": "fastest_now",
            "partition": "h100-vip" if "H100" in sku or "H200" in sku else "train-shared",
            "estimated_queue_wait_min": 2,
            "estimated_cost_microcredits": base_cost,
            "savings_pct": 0,
            "estimated_co2_kg": co2_now,
            "preemptible": False,
            "cli_command": f"gpuctl run --gpus {n_gpus} --sku {sku} -- python train.py",
        },
        {
            "option": "cheapest_offpeak",
            "partition": "train-shared",
            "scheduled_window_utc": "00:00-06:00 UTC (Off-Peak Tariff & Low Carbon)",
            "estimated_queue_wait_min": 90,
            "estimated_cost_microcredits": offpeak_cost,
            "savings_pct": 30,
            "estimated_co2_kg": co2_offpeak,
            "preemptible": False,
            "cli_command": f"gpuctl cronjobs create --name offpeak-run --schedule '0 1 * * *' --gpus {n_gpus}",
        },
        {
            "option": "spot_backfill",
            "partition": "spot-backfill",
            "estimated_queue_wait_min": 8,
            "estimated_cost_microcredits": spot_cost,
            "savings_pct": 40,
            "estimated_co2_kg": co2_now,
            "preemptible": True,
            "checkpoint_recommended": True,
            "cli_command": f"gpuctl run --gpus {n_gpus} --sku {sku} -- python train.py --save-ckpt-every 15m",
        },
    ]

    recommended = "fastest_now"
    reason = "Balanced turnaround and budget headroom."
    if budget_eval and budget_eval.get("cap_configured"):
        if not budget_eval.get("allowed", True) or budget_eval.get("status") in {
            "Exceeded",
            "ExceededDowngraded",
        }:
            recommended = "spot_backfill"
            reason = (
                f"Team '{team_id}' budget cap would be exceeded at standard rate ({base_cost} µC); "
                f"spot_backfill saves 40% ({spot_cost} µC)."
            )
        elif budget_eval.get("status") == "Warning":
            recommended = "cheapest_offpeak"
            reason = f"Team '{team_id}' is in budget Warning zone; off-peak saves 30% ({offpeak_cost} µC) and cuts CO2 by 33%."
    elif hrs >= 6.0:
        recommended = "cheapest_offpeak"
        reason = "Long training job (>=6h) saves 30% cost and 33% carbon in the off-peak window."

    return {
        "gpu_sku": sku,
        "gpus": n_gpus,
        "duration_hours": hrs,
        "energy_kwh": energy_kwh,
        "recommended_option": recommended,
        "recommendation_reason": reason,
        "team_budget_evaluation": budget_eval,
        "options": options,
    }


class CheckpointCatalogManager:
    """Checkpoint browser, automatic retention pruning (keep_last + keep_best), 1-click resume & model promotion."""

    def __init__(self, *, state_store: PlatformStateStore | None = None) -> None:
        self._lock = threading.Lock()
        self._store: PlatformStateStore = (
            state_store if state_store is not None else MemoryStateStore()
        )

    def register(
        self,
        *,
        tenant_id: str,
        owner: str,
        workload_name: str,
        step: int,
        val_loss: float,
        size_gib: float,
        storage_uri: str,
        sha256: str | None = None,
        metrics: dict[str, Any] | None = None,
        tags: list[str] | None = None,
    ) -> dict[str, Any]:
        w_name = workload_name.strip()
        uri = storage_uri.strip()
        if not w_name or not uri:
            raise ValueError("workload_name and storage_uri are required")
        digest = (
            sha256.strip()
            if sha256 and len(sha256.strip()) == 64
            else hashlib.sha256(f"{tenant_id}:{w_name}:{step}:{uri}".encode()).hexdigest()
        )
        ckpt_id = f"ckpt_{uuid4().hex[:12]}"
        rec = {
            "id": ckpt_id,
            "tenant_id": tenant_id,
            "owner": owner,
            "workload_name": w_name,
            "step": max(0, int(step)),
            "val_loss": round(float(val_loss), 6),
            "size_gib": round(max(0.0, float(size_gib)), 3),
            "storage_uri": uri,
            "sha256": digest,
            "metrics": dict(metrics or {}),
            "tags": [str(t).strip() for t in (tags or []) if str(t).strip()],
            "created_at": datetime.now(UTC).isoformat(),
        }
        with self._lock:
            self._store.put(_NS_CHECKPOINT_CATALOG, ckpt_id, rec, tenant_id=tenant_id)
        return rec

    def list_checkpoints(
        self, tenant_id: str, *, workload_name: str | None = None
    ) -> list[dict[str, Any]]:
        rows = self._store.list(_NS_CHECKPOINT_CATALOG, tenant_id=tenant_id)
        if workload_name:
            rows = [r for r in rows if r.get("workload_name") == workload_name.strip()]
        # Determine lowest val_loss per workload to tag is_best
        best_by_workload: dict[str, str] = {}
        for r in rows:
            wn = str(r.get("workload_name", ""))
            cur_id = best_by_workload.get(wn)
            if cur_id is None:
                best_by_workload[wn] = str(r["id"])
            else:
                cur_row = next(x for x in rows if x["id"] == cur_id)
                if float(r.get("val_loss", 1e9)) < float(cur_row.get("val_loss", 1e9)):
                    best_by_workload[wn] = str(r["id"])
        out = [
            {**r, "is_best": best_by_workload.get(str(r.get("workload_name", ""))) == r["id"]}
            for r in rows
        ]
        out.sort(key=lambda x: (str(x.get("workload_name", "")), -int(x.get("step", 0))))
        return out

    def get_checkpoint(self, tenant_id: str, checkpoint_id: str) -> dict[str, Any]:
        rec = self._store.get(_NS_CHECKPOINT_CATALOG, checkpoint_id)
        if rec is None or rec.get("tenant_id") != tenant_id:
            raise KeyError(f"Checkpoint '{checkpoint_id}' not found")
        return rec

    def prune(
        self,
        *,
        tenant_id: str,
        workload_name: str,
        keep_last: int = 2,
        keep_best: int = 1,
        dry_run: bool = False,
        metrics_registry=None,
    ) -> dict[str, Any]:
        with self._lock:
            rows = [
                r
                for r in self._store.list(_NS_CHECKPOINT_CATALOG, tenant_id=tenant_id)
                if r.get("workload_name") == workload_name.strip()
            ]
            by_step = sorted(rows, key=lambda x: int(x.get("step", 0)), reverse=True)
            by_loss = sorted(rows, key=lambda x: float(x.get("val_loss", 1e9)))
            keep_ids = {str(r["id"]) for r in by_step[: max(0, int(keep_last))]} | {
                str(r["id"]) for r in by_loss[: max(0, int(keep_best))]
            }
            pruned: list[dict[str, Any]] = []
            freed_gib = 0.0
            for r in rows:
                cid = str(r["id"])
                if cid not in keep_ids:
                    pruned.append(r)
                    freed_gib += float(r.get("size_gib", 0.0))
                    if not dry_run:
                        self._store.delete(_NS_CHECKPOINT_CATALOG, cid)

        if (
            not dry_run
            and pruned
            and metrics_registry is not None
            and hasattr(metrics_registry, "inc_checkpoints_pruned")
        ):
            metrics_registry.inc_checkpoints_pruned(len(pruned))

        return {
            "workload_name": workload_name.strip(),
            "dry_run": dry_run,
            "kept_count": len(keep_ids),
            "pruned_count": len(pruned),
            "freed_gib": round(freed_gib, 3),
            "pruned_ids": [str(r["id"]) for r in pruned],
        }


def run_airgapped_copilot(
    *,
    query: str,
    tenant_id: str,
    app_state,
    ckpt_mgr: CheckpointCatalogManager,
    metrics_registry=None,
) -> dict[str, Any]:
    """Zero-dependency air-gapped natural-language router (KO/EN) dispatching to live platform engines."""
    q = query.strip()
    if not q:
        raise ValueError("query must not be empty")
    low = q.lower()

    if metrics_registry is not None and hasattr(metrics_registry, "inc_copilot_queries"):
        metrics_registry.inc_copilot_queries()

    # Intent 0 (v4.0.0): Workload-Aware Smart GPU Auto-Matcher / Allocator
    if any(
        k in low
        for k in (
            "적절한 gpu",
            "적합한 gpu",
            "할당",
            "allocate",
            "match gpu",
            "best gpu",
            "추천 gpu",
        )
    ):
        alloc_mgr = getattr(app_state, "smart_gpu_allocator_manager", None)
        cm = getattr(app_state, "cluster_monitor_manager", None)
        if alloc_mgr is not None:
            m_b = re.search(r"(\d+(?:\.\d+)?)\s*b\b", low)
            m_vram = re.search(r"(\d+(?:\.\d+)?)\s*(?:gb|gib)", low)
            wtype = "inference"
            if any(k in low for k in ("lora", "qlora", "파인튜닝", "finetun")):
                wtype = "finetuning_lora"
            elif any(k in low for k in ("학습", "train", "pretrain", "sft")):
                wtype = "training"
            elif any(k in low for k in ("임베딩", "embed")):
                wtype = "embedding"
            prec = (
                "int4"
                if any(k in low for k in ("int4", "awq", "gptq", "4bit"))
                else ("fp8" if "fp8" in low else "bf16")
            )
            obj = (
                "min_cost"
                if any(k in low for k in ("저렴", "최소 비용", "cheap", "min_cost"))
                else (
                    "max_performance"
                    if any(k in low for k in ("성능", "빠른", "max_perf"))
                    else "balanced"
                )
            )
            match_res = alloc_mgr.match(
                tenant_id=tenant_id,
                cluster_monitor_manager=cm,
                workload_type=wtype,
                model_params_b=float(m_b.group(1)) if m_b else (None if m_vram else 14.0),
                required_vram_gib=float(m_vram.group(1)) if m_vram else None,
                precision=prec,
                objective=obj,
            )
            best = match_res.get("best_match")
            return {
                "intent": "smart_gpu_allocator",
                "query": q,
                "summary": match_res["explanation_ko"]
                if re.search(r"[가-힣]", q)
                else match_res["explanation_en"],
                "suggested_cli": best["cli_command"]
                if best
                else "gpuctl allocate --workload-type inference --params-b 14",
                "data": match_res,
            }

    # Intent 1: Idle / Zombie GPUs
    if any(k in low for k in ("좀비", "유휴", "zombie", "idle", "낭비", "waste")):
        cm = getattr(app_state, "cluster_monitor_manager", None)
        radar = (
            cm.idle_gpu_radar(tenant_id) if cm is not None else {"idle_gpu_count": 0, "items": []}
        )
        return {
            "intent": "idle_gpu_radar",
            "query": q,
            "summary": (
                f"Detected {radar['idle_gpu_count']} allocated-but-idle zombie GPU(s) "
                f"(estimated waste: {radar.get('estimated_total_waste_microcredits_per_hr', 0)} µC/hr)."
            ),
            "suggested_cli": "gpuctl monitor idle-radar",
            "data": radar,
        }

    # Intent 2: 3D Parallelism Planner
    if any(k in low for k in ("3d", "병렬", "parallel", "tp", "pp", "zero")):
        m = re.search(r"(\d+(?:\.\d+)?)\s*b", low)
        params_b = float(m.group(1)) if m else 70.0
        nodes_hint = max(1, min(16, int(params_b // 16) + 1)) if params_b >= 30.0 else 1
        plan = plan_3d_parallelism(model_params_b=params_b, nodes=nodes_hint)
        summary = (
            f"Recommended 3D parallelism for {params_b}B ({nodes_hint} nodes): "
            f"TP={plan['tp']} × PP={plan['pp']} × DP={plan['dp']} (ZeRO-{plan['zero_stage']})."
            if plan.get("feasible")
            else str(plan.get("reason", "Increase node count for this model size."))
        )
        return {
            "intent": "training_3d_parallelism",
            "query": q,
            "summary": summary,
            "suggested_cli": f"gpuctl training plan-3d --params-b {params_b}",
            "data": plan,
        }

    # Intent 3: Cost / Smart Submit Estimate
    if any(k in low for k in ("비용", "얼마", "견적", "cost", "estimate", "price", "싸", "cheap")):
        m_gpu = re.search(r"(\d+)\s*(?:장|개|gpu|gpus)", low)
        m_hr = re.search(r"(\d+(?:\.\d+)?)\s*(?:시간|h|hr|hours)", low)
        gpus = int(m_gpu.group(1)) if m_gpu else 4
        hours = float(m_hr.group(1)) if m_hr else 6.0
        sku = (
            "NVIDIA-A100-80GB"
            if "a100" in low
            else ("NVIDIA-H200-141GB" if "h200" in low else "NVIDIA-H100-80GB")
        )
        plan = compute_smart_submit_plan(gpu_sku=sku, gpus=gpus, duration_hours=hours)
        return {
            "intent": "smart_submit_advisor",
            "query": q,
            "summary": (
                f"For {gpus}× {sku} × {hours}h: recommended '{plan['recommended_option']}' "
                f"({plan['recommendation_reason']})"
            ),
            "suggested_cli": f"gpuctl estimate --sku {sku} --gpus {gpus} --hours {hours}",
            "data": plan,
        }

    # Intent 4: Team Budget Caps
    if any(k in low for k in ("예산", "budget", "한도", "cap", "과금")):
        bm = getattr(app_state, "team_budget_cap_manager", None)
        caps = bm.list_caps(tenant_id) if bm is not None else []
        return {
            "intent": "team_budgets",
            "query": q,
            "summary": f"Found {len(caps)} configured team monthly budget cap(s).",
            "suggested_cli": "gpuctl budgets list",
            "data": {"items": caps},
        }

    # Intent 5: Failure Diagnosis (OOM / XID / NCCL)
    if any(k in low for k in ("oom", "xid", "nccl", "실패", "에러", "오류", "fail", "diagnose")):
        diag = diagnose_job_failure(log_lines=[q])
        findings = list(diag.get("findings") or [])
        top = findings[0] if findings else {"category": "Unknown", "confidence": 0.5}
        return {
            "intent": "diagnose_failure",
            "query": q,
            "summary": f"Root cause: {top.get('category', 'Unknown')} (confidence={top.get('confidence', 0.5)}).",
            "suggested_cli": "gpuctl diagnose --logs-file err.log",
            "data": diag,
        }

    # Intent 6: Checkpoint Catalog
    if any(k in low for k in ("체크포인트", "checkpoint", "resume", "재개", "ckpt")):
        ckpts = ckpt_mgr.list_checkpoints(tenant_id)
        return {
            "intent": "checkpoint_catalog",
            "query": q,
            "summary": f"Tracked {len(ckpts)} checkpoint(s) in catalog.",
            "suggested_cli": "gpuctl checkpoints list",
            "data": {"items": ckpts},
        }

    # Intent 7: Cluster Overview / Alerts (Default live health summary)
    cm = getattr(app_state, "cluster_monitor_manager", None)
    ov = cm.overview(tenant_id) if cm is not None else {}
    return {
        "intent": "cluster_overview",
        "query": q,
        "summary": (
            f"Cluster: {ov.get('ready_nodes', 0)}/{ov.get('total_nodes', 0)} nodes ready, "
            f"{ov.get('allocated_gpus', 0)}/{ov.get('total_gpus', 0)} GPUs allocated, "
            f"avg SM {ov.get('avg_sm_util_pct', 0)}%, active alerts: {ov.get('active_alerts_count', 0)}."
        ),
        "suggested_cli": "gpuctl monitor overview",
        "data": ov,
    }


def register_ux_developer_suite_routes(
    app,
    uow_factory,
    run,
    token_parser,
    *,
    state_store: PlatformStateStore | None = None,
    metrics_registry=None,
) -> CheckpointCatalogManager:
    ckpt_mgr = CheckpointCatalogManager(state_store=state_store)
    app.state.checkpoint_catalog_manager = ckpt_mgr

    @app.post("/api/v1/workspaces/{workspace_id}/connect-profile", include_in_schema=False)
    async def workspace_connect_profile_route(
        workspace_id: str, request: Request, authorization: str | None = Header(default=None)
    ):
        authenticate_actor_or_api_key(
            uow_factory,
            run,
            token_parser,
            authorization,
            api_key_store=getattr(app.state, "api_key_store", None),
            required_scope="workspaces:launch",
        )
        try:
            body = await request.json()
        except Exception:
            body = {}
        try:
            return build_workspace_connect_profile(
                workspace_id=workspace_id,
                namespace=str(body.get("namespace", "gpu-platform")),
                ide=str(body.get("ide", "vscode")),
                local_port=int(body.get("local_port", 8888)),
                base_url=str(body.get("base_url", "https://gpu.your-org.internal")),
                pod_name=body.get("pod_name"),
            )
        except ValueError as exc:
            return JSONResponse(
                {"error": {"code": "InvalidInput", "message": str(exc)}}, status_code=422
            )

    @app.post("/api/v1/checkpoints/catalog", include_in_schema=False)
    async def register_checkpoint_route(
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
            rec = ckpt_mgr.register(
                tenant_id=tid,
                owner=owner,
                workload_name=str(body.get("workload_name", "")),
                step=int(body.get("step", 0)),
                val_loss=float(body.get("val_loss", 999.0)),
                size_gib=float(body.get("size_gib", 0.0)),
                storage_uri=str(body.get("storage_uri", "")),
                sha256=body.get("sha256"),
                metrics=body.get("metrics"),
                tags=body.get("tags"),
            )
            return JSONResponse(rec, status_code=201)
        except ValueError as exc:
            return JSONResponse(
                {"error": {"code": "InvalidInput", "message": str(exc)}}, status_code=422
            )

    @app.get("/api/v1/checkpoints/catalog", include_in_schema=False)
    def list_checkpoints_route(
        workload_name: str | None = None, authorization: str | None = Header(default=None)
    ):
        tid, _owner = authenticate_actor_or_api_key(
            uow_factory,
            run,
            token_parser,
            authorization,
            api_key_store=getattr(app.state, "api_key_store", None),
            required_scope="monitoring:read",
        )
        return {"items": ckpt_mgr.list_checkpoints(tid, workload_name=workload_name)}

    @app.post("/api/v1/checkpoints/catalog/prune", include_in_schema=False)
    async def prune_checkpoints_route(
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
        body = await request.json()
        return ckpt_mgr.prune(
            tenant_id=tid,
            workload_name=str(body.get("workload_name", "")),
            keep_last=int(body.get("keep_last", 2)),
            keep_best=int(body.get("keep_best", 1)),
            dry_run=bool(body.get("dry_run", False)),
            metrics_registry=metrics_registry,
        )

    @app.post("/api/v1/checkpoints/catalog/{checkpoint_id}/resume", include_in_schema=False)
    async def resume_checkpoint_route(
        checkpoint_id: str, request: Request, authorization: str | None = Header(default=None)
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
            rec = ckpt_mgr.get_checkpoint(tid, checkpoint_id)
        except KeyError as exc:
            return JSONResponse(
                {"error": {"code": "NotFound", "message": str(exc)}}, status_code=404
            )
        try:
            body = await request.json()
        except Exception:
            body = {}
        gpus = max(1, int(body.get("gpus", 2)))
        sku = str(body.get("gpu_sku", "NVIDIA-H100-80GB"))
        base_cmd = list(body.get("command") or ["python", "train.py"])
        resume_cmd = [*base_cmd, "--resume_from_checkpoint", str(rec["storage_uri"])]
        out: dict[str, Any] = {
            "checkpoint_id": checkpoint_id,
            "workload_name": rec["workload_name"],
            "resumed_from_step": rec["step"],
            "resume_command": resume_cmd,
            "gpus": gpus,
            "gpu_sku": sku,
        }
        if bool(body.get("auto_submit", True)):
            qr = getattr(app.state, "quick_run_manager", None)
            if qr is not None:
                out["submitted_run"] = qr.submit_quick_run(
                    tenant_id=tid,
                    owner=owner,
                    command=resume_cmd,
                    gpus=gpus,
                    gpu_sku=sku,
                    name=f"{rec['workload_name']}-resume-{rec['step']}",
                )
        return out

    @app.post("/api/v1/checkpoints/catalog/{checkpoint_id}/promote-model", include_in_schema=False)
    async def promote_checkpoint_model_route(
        checkpoint_id: str, request: Request, authorization: str | None = Header(default=None)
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
            rec = ckpt_mgr.get_checkpoint(tid, checkpoint_id)
        except KeyError as exc:
            return JSONResponse(
                {"error": {"code": "NotFound", "message": str(exc)}}, status_code=404
            )
        try:
            body = await request.json()
        except Exception:
            body = {}
        model_name = str(body.get("model_name") or f"{rec['workload_name']}-model")
        version = str(body.get("version") or f"step-{rec['step']}")
        reg = getattr(app.state, "artifact_registry", None)
        artifact_info: dict[str, Any] = {
            "name": model_name,
            "version": version,
            "source_uri": rec["storage_uri"],
            "sha256": rec["sha256"],
        }
        if reg is not None:
            art = reg.register(
                tenant_id=tid,
                owner_id=owner,
                kind="model",
                name=model_name,
                version=version,
                source_uri=str(rec["storage_uri"]),
                sha256=str(rec["sha256"]),
                size_gib=float(rec["size_gib"]),
                tags=["promoted-from-checkpoint", *list(rec.get("tags") or [])],
            )
            artifact_info["artifact_id"] = art.id
        return JSONResponse(
            {"promoted": True, "checkpoint_id": checkpoint_id, "artifact": artifact_info},
            status_code=201,
        )

    @app.post("/api/v1/advisor/submit-plan", include_in_schema=False)
    async def smart_submit_advisor_route(
        request: Request, authorization: str | None = Header(default=None)
    ):
        tid, _owner = authenticate_actor_or_api_key(
            uow_factory,
            run,
            token_parser,
            authorization,
            api_key_store=getattr(app.state, "api_key_store", None),
            required_scope="blueprints:read",
        )
        body = await request.json()
        sku = str(body.get("gpu_sku", "NVIDIA-H100-80GB"))
        gpus = max(1, int(body.get("gpus", 4)))
        hrs = max(0.25, float(body.get("duration_hours", 6.0)))
        team_id = str(body.get("team_id", "")).strip() or None

        budget_eval: dict[str, Any] | None = None
        bm = getattr(app.state, "team_budget_cap_manager", None)
        if team_id and bm is not None:
            rate_uc, _ = _SKU_RATES_UC_HR.get(sku, (2000, 0.45))
            est_cost = int(round(rate_uc * gpus * hrs))
            budget_eval = bm.evaluate_submission(
                tenant_id=tid, team_id=team_id, estimated_cost_microcredits=est_cost
            )
        return compute_smart_submit_plan(
            gpu_sku=sku, gpus=gpus, duration_hours=hrs, team_id=team_id, budget_eval=budget_eval
        )

    @app.post("/api/v1/copilot/query", include_in_schema=False)
    async def copilot_query_route(
        request: Request, authorization: str | None = Header(default=None)
    ):
        tid, _owner = authenticate_actor_or_api_key(
            uow_factory,
            run,
            token_parser,
            authorization,
            api_key_store=getattr(app.state, "api_key_store", None),
            required_scope="monitoring:read",
        )
        body = await request.json()
        try:
            return run_airgapped_copilot(
                query=str(body.get("query", "")),
                tenant_id=tid,
                app_state=app.state,
                ckpt_mgr=ckpt_mgr,
                metrics_registry=metrics_registry,
            )
        except ValueError as exc:
            return JSONResponse(
                {"error": {"code": "InvalidInput", "message": str(exc)}}, status_code=422
            )

    @app.post("/api/v1/onboarding/bootstrap-team", include_in_schema=False)
    async def bootstrap_team_route(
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
        team_name = str(body.get("team_name", "")).strip()
        if not team_name:
            return JSONResponse(
                {"error": {"code": "InvalidInput", "message": "team_name is required"}},
                status_code=422,
            )
        org_name = str(body.get("org_name") or f"{team_name}-org").strip()
        role_name = str(body.get("preset_role") or "researcher").strip()
        if role_name not in PRESET_ROLES:
            role_name = "researcher"
        monthly_budget = max(1000, int(body.get("monthly_budget_microcredits", 500_000)))
        action_on_exceed = str(body.get("action_on_exceed", "downgrade_to_spot"))
        volume_gib = max(10, int(body.get("volume_size_gib", 200)))
        gpu_quota = max(1, int(body.get("gpu_quota", 8)))
        notify_target = str(body.get("notification_target", "")).strip()
        raw_ch = str(body.get("notification_channel", "webhook")).strip().lower()
        notify_channel = "slack_dm" if raw_ch == "slack" else raw_ch
        base_url = str(body.get("base_url", "https://gpu.your-org.internal")).strip()

        provisioned: dict[str, Any] = {}

        # 1) Organization & Team
        org_mgr = getattr(app.state, "org_manager", None)
        if org_mgr is not None:
            org_rec = org_mgr.create_org(
                tenant_id=tid,
                name=org_name,
                gpu_quota=gpu_quota,
                monthly_budget_microcredits=monthly_budget,
            )
            team_rec = org_mgr.create_team(
                tenant_id=tid,
                org_id=org_rec.id,
                name=team_name,
                gpu_quota=gpu_quota,
                oidc_groups=[f"team:{team_name}"],
            )
            provisioned["org"] = {"id": org_rec.id, "name": org_rec.name}
            provisioned["team"] = {"id": team_rec.id, "name": team_rec.name}

        # 2) Hybrid IAM Role Binding
        iam_eng = getattr(app.state, "iam_engine", None)
        if iam_eng is not None:
            binding = iam_eng.bind_principal(
                tenant_id=tid,
                principal=f"team:{team_name}",
                preset_roles=[role_name],
            )
            provisioned["iam_binding"] = binding

        # 3) Team Monthly Hard Budget Cap
        bm = getattr(app.state, "team_budget_cap_manager", None)
        if bm is not None:
            cap = bm.set_cap(
                tenant_id=tid,
                team_id=team_name,
                monthly_limit_microcredits=monthly_budget,
                warn_pct=80.0,
                action_on_exceed=action_on_exceed,
            )
            provisioned["budget_cap"] = cap

        # 4) Shared Persistent Volume (RWX)
        vol_mgr = getattr(app.state, "volume_manager", None)
        if vol_mgr is not None:
            slug = re.sub(r"[^a-z0-9-]+", "-", team_name.lower()).strip("-") or "team"
            vol = vol_mgr.create_volume(
                tenant_id=tid,
                owner=owner,
                name=f"{slug}-shared",
                size_gib=volume_gib,
                access_mode="RWX",
            )
            provisioned["volume"] = {
                "id": vol["id"],
                "name": vol["name"],
                "size_gib": vol["size_gib"],
            }

        # 5) Scoped API Key for Team
        raw_api_key = ""
        ks = getattr(app.state, "api_key_store", None)
        if ks is not None:
            k_rec, raw_api_key = ks.create(
                tenant_id=tid,
                owner_id=f"team:{team_name}",
                name=f"{team_name}-starter-key",
                scopes=[
                    "workloads:submit",
                    "workspaces:launch",
                    "monitoring:read",
                    "blueprints:read",
                    "billing:read",
                    "inference:only",
                ],
            )
            provisioned["api_key"] = {"id": k_rec.id, "name": k_rec.name, "api_key": raw_api_key}

        # 6) Optional Notification Subscription
        notif_mgr = getattr(app.state, "notification_preference_manager", None)
        if notif_mgr is not None and notify_target:
            sub = notif_mgr.subscribe(
                tenant_id=tid,
                user_id=f"team:{team_name}",
                channel=notify_channel,
                target=notify_target,
                events=["job.failed", "job.completed"],
            )
            provisioned["notification"] = sub

        if metrics_registry is not None and hasattr(metrics_registry, "inc_teams_bootstrapped"):
            metrics_registry.inc_teams_bootstrapped()

        env_exports = (
            f'export GPU_PLATFORM_URL="{base_url}"\n'
            f'export GPU_PLATFORM_API_KEY="{raw_api_key or "<issued-key>"}"\n'
        )
        welcome_kit_md = (
            f"# Welcome to Kube GPU Cloud — Team `{team_name}`\n\n"
            f"- **Role**: `{role_name}` | **GPU Quota**: `{gpu_quota}` | **Monthly Budget**: `{monthly_budget:,} µC` (`{action_on_exceed}`)\n"
            f"- **Shared Volume**: `{provisioned.get('volume', {}).get('name', 'n/a')}` (`{volume_gib} GiB`, RWX)\n\n"
            f"## 1-Minute Setup\n```bash\n{env_exports}"
            f"gpuctl doctor\n"
            f'gpuctl ask "클러스터 상태 알려줘"\n'
            f"gpuctl estimate --sku NVIDIA-H100-80GB --gpus 2 --hours 4\n```\n"
        )

        return JSONResponse(
            {
                "bootstrapped": True,
                "team_name": team_name,
                "provisioned": provisioned,
                "env_exports": env_exports,
                "welcome_kit_md": welcome_kit_md,
            },
            status_code=201,
        )

    return ckpt_mgr
