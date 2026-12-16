"""v4.33.0 Priority-1 Researcher Features:
1) One-Click Live Interactive GPU Workspaces (JupyterLab / VS Code Web / TensorBoard)
   with automatic DRA v1 ResourceClaimTemplate or legacy GPU + Longhorn PVC mounting.
2) Built-In Air-Gapped Training Metrics & Loss Curve Tracker (structured SDK ingest +
   automatic regex/JSONL log parsing + NaN/loss-spike divergence detection).
3) Pre-Submit Job Cost, Budget Impact & Queue Wait-Time Estimator.
"""

from __future__ import annotations

import asyncio
import json
import math
import re
import ssl
import threading
from datetime import UTC, datetime
from typing import Any
from uuid import uuid4

from fastapi import Cookie, Header, Query, Request, WebSocket, WebSocketDisconnect
from fastapi.responses import HTMLResponse, JSONResponse, Response

from gpu_platform.application.org_teams import authenticate_actor_or_api_key
from gpu_platform.application.state_store import MemoryStateStore, PlatformStateStore

_NS_LIVE_WORKSPACES = "v4_33_live_workspaces"
_NS_TRAIN_METRICS = "v4_33_training_metrics"

WORKSPACE_PRESETS: dict[str, dict[str, Any]] = {
    "jupyterlab": {
        "label": "JupyterLab (PyTorch / CUDA)",
        "default_image": "nvcr.io/nvidia/pytorch:24.10-py3",
        "port": 8888,
        "command": [
            "jupyter",
            "lab",
            "--ip=0.0.0.0",
            "--port=8888",
            "--no-browser",
            "--allow-root",
        ],
    },
    "vscode": {
        "label": "VS Code Web (code-server)",
        "default_image": "codercom/code-server:4.96.4",
        "port": 8080,
        "command": ["code-server", "--bind-addr", "0.0.0.0:8080", "--auth", "none", "/workspace"],
    },
    "tensorboard": {
        "label": "TensorBoard Metrics Server",
        "default_image": "tensorflow/tensorflow:2.18.0",
        "port": 6006,
        "command": ["tensorboard", "--logdir=/workspace/logs", "--host=0.0.0.0", "--port=6006"],
    },
}

_SKU_RATE_UC_PER_GPU_HOUR: dict[str, int] = {
    "NVIDIA-B200": 4500,
    "NVIDIA-H200": 3800,
    "NVIDIA-H100-80GB": 3100,
    "NVIDIA-RTX-PRO-6000-Blackwell-Server-Edition": 2200,
    "NVIDIA-A100-80GB": 2100,
    "NVIDIA-L40S-48GB": 1400,
    "NVIDIA-GB10": 900,
    "Tesla-V100-SXM2-32GB": 850,
    "NVIDIA-TITAN-RTX": 650,
    "CPU-ONLY": 0,
}

_KV_METRIC_RE = re.compile(
    r"\b(step|epoch|loss|train_loss|eval_loss|val_loss|lr|learning_rate|acc|accuracy|throughput|tok_s)\s*[:=]\s*([-+]?(?:\d+(?:\.\d+)?|\.\d+)(?:[eE][-+]?\d+)?|nan|inf)\b",
    re.IGNORECASE,
)


def parse_training_metrics_from_logs(log_text: str) -> list[dict[str, Any]]:
    """Extract structured training metric points from standard PyTorch/HF/Lightning/JSONL log lines."""
    points: list[dict[str, Any]] = []
    auto_step = 0
    for raw_line in (log_text or "").splitlines():
        line = raw_line.strip()
        if not line:
            continue
        rec: dict[str, Any] = {}
        # Try JSONL line first
        if line.startswith("{") and line.endswith("}"):
            try:
                obj = json.loads(line)
                if isinstance(obj, dict):
                    for k, v in obj.items():
                        kl = str(k).lower()
                        if kl in {
                            "step",
                            "epoch",
                            "loss",
                            "train_loss",
                            "eval_loss",
                            "val_loss",
                            "lr",
                            "learning_rate",
                            "acc",
                            "accuracy",
                            "throughput",
                            "tok_s",
                        }:
                            rec[kl] = v
            except Exception:
                rec = {}
        if not rec:
            for m in _KV_METRIC_RE.finditer(line):
                k = m.group(1).lower()
                v_raw = m.group(2).lower()
                if v_raw in {"nan", "inf"}:
                    rec[k] = v_raw
                else:
                    try:
                        rec[k] = float(v_raw)
                    except ValueError:
                        pass
        if not rec:
            continue
        if "train_loss" in rec and "loss" not in rec:
            rec["loss"] = rec.pop("train_loss")
        if "val_loss" in rec and "eval_loss" not in rec:
            rec["eval_loss"] = rec.pop("val_loss")
        if "learning_rate" in rec and "lr" not in rec:
            rec["lr"] = rec.pop("learning_rate")
        if "acc" in rec and "accuracy" not in rec:
            rec["accuracy"] = rec.pop("acc")
        if "loss" not in rec and "eval_loss" not in rec and "accuracy" not in rec:
            continue
        auto_step += 1
        step_val = rec.get("step")
        step_num = int(float(step_val)) if isinstance(step_val, (int, float)) else auto_step
        pt: dict[str, Any] = {"step": step_num}
        for field in ("epoch", "loss", "eval_loss", "lr", "accuracy", "throughput", "tok_s"):
            if field in rec:
                pt[field] = rec[field]
        points.append(pt)
    return points


def analyze_training_metrics(points: list[dict[str, Any]]) -> dict[str, Any]:
    """Compute min/latest loss, convergence trend, and NaN/explosion divergence alerts."""
    valid_losses: list[float] = []
    alerts: list[dict[str, Any]] = []
    prev_loss: float | None = None
    for pt in points:
        raw_l = pt.get("loss")
        if isinstance(raw_l, str) and raw_l.lower() in {"nan", "inf"}:
            alerts.append(
                {
                    "severity": "critical",
                    "code": "LossNaNOrInf",
                    "step": pt.get("step"),
                    "message": f"Training loss became {raw_l} at step {pt.get('step')}",
                }
            )
            continue
        if isinstance(raw_l, (int, float)):
            fl = float(raw_l)
            if math.isnan(fl) or math.isinf(fl):
                alerts.append(
                    {
                        "severity": "critical",
                        "code": "LossNaNOrInf",
                        "step": pt.get("step"),
                        "message": f"Non-finite loss detected at step {pt.get('step')}",
                    }
                )
                continue
            if prev_loss is not None and prev_loss > 0.05 and fl > prev_loss * 3.0:
                alerts.append(
                    {
                        "severity": "warn",
                        "code": "LossSpike",
                        "step": pt.get("step"),
                        "message": f"Loss spiked >3x ({prev_loss:.3f} -> {fl:.3f}) at step {pt.get('step')}",
                    }
                )
            valid_losses.append(fl)
            prev_loss = fl

    summary = {
        "points_count": len(points),
        "latest_step": points[-1]["step"] if points else 0,
        "latest_loss": round(valid_losses[-1], 4) if valid_losses else None,
        "min_loss": round(min(valid_losses), 4) if valid_losses else None,
        "initial_loss": round(valid_losses[0], 4) if valid_losses else None,
        "loss_delta_pct": (
            round(((valid_losses[-1] - valid_losses[0]) / max(1e-6, valid_losses[0])) * 100.0, 1)
            if len(valid_losses) >= 2
            else 0.0
        ),
        "diverged": any(a["code"] == "LossNaNOrInf" for a in alerts),
        "alerts": alerts[:10],
    }
    return {"summary": summary, "points": points[-500:]}


class LiveWorkspaceAndMetricsManager:
    """Manages live interactive GPU workspaces (Jupyter/VS Code/TensorBoard) & training metrics."""

    def __init__(self, *, state_store: PlatformStateStore | None = None) -> None:
        self._lock = threading.Lock()
        self._store: PlatformStateStore = (
            state_store if state_store is not None else MemoryStateStore()
        )

    def build_workspace_manifests(
        self,
        *,
        ws_id: str,
        name: str,
        ide: str,
        namespace: str,
        gpus: int,
        cpus: int,
        memory_gib: int,
        image: str,
        idle_timeout_min: int,
        gpu_allocation_mode: str = "device_plugin",
        dra_device_class: str = "gpu.nvidia.com",
        pvc_name: str | None = None,
        mount_path: str = "/workspace",
        pull_secrets: list[dict[str, str]] | None = None,
        required_node_tags: list[str] | None = None,
        git_repo: str | None = None,
        git_branch: str = "main",
        mount_shared_cache: bool = False,
    ) -> dict[str, Any]:
        preset = WORKSPACE_PRESETS.get(ide, WORKSPACE_PRESETS["jupyterlab"])
        port = int(preset["port"])
        clean_ns = (namespace or "default").strip().lower()
        k8s_name = f"gp-ws-{re.sub(r'[^a-z0-9-]', '-', name.lower()).strip('-')[:36]}-{ws_id[-6:]}"[
            :58
        ]
        use_dra = gpus > 0 and gpu_allocation_mode == "dra"
        tpl_name = f"{k8s_name}-gpu"[:63]

        req_res: dict[str, str] = {"cpu": str(max(1, cpus)), "memory": f"{max(1, memory_gib)}Gi"}
        lim_res: dict[str, str] = {"cpu": str(max(1, cpus)), "memory": f"{max(1, memory_gib)}Gi"}
        if gpus > 0 and not use_dra:
            req_res["nvidia.com/gpu"] = str(gpus)
            lim_res["nvidia.com/gpu"] = str(gpus)

        res_block: dict[str, Any] = {"requests": req_res, "limits": lim_res}
        if use_dra:
            res_block["claims"] = [{"name": "gpu"}]

        container: dict[str, Any] = {
            "name": "ide",
            "image": image or str(preset["default_image"]),
            "ports": [{"containerPort": port, "name": "http"}],
            "command": list(preset["command"]),
            "resources": res_block,
        }
        volumes: list[dict[str, Any]] = []
        vol_mounts: list[dict[str, Any]] = []
        init_containers: list[dict[str, Any]] = []
        if pvc_name:
            volumes.append(
                {"name": "workspace-data", "persistentVolumeClaim": {"claimName": pvc_name}}
            )
            vol_mounts.append({"name": "workspace-data", "mountPath": mount_path})
        if git_repo:
            volumes.append({"name": "git-repo", "emptyDir": {}})
            vol_mounts.append({"name": "git-repo", "mountPath": "/workspace/repo"})
            safe_branch = re.sub(r"[^a-zA-Z0-9._/-]", "", git_branch or "main") or "main"
            init_containers.append(
                {
                    "name": "git-clone",
                    "image": "alpine/git:2.47.2",
                    "args": [
                        "clone",
                        "--depth",
                        "1",
                        "--branch",
                        safe_branch,
                        git_repo,
                        "/workspace/repo",
                    ],
                    "volumeMounts": [{"name": "git-repo", "mountPath": "/workspace/repo"}],
                }
            )
        if mount_shared_cache:
            volumes.append({"name": "shared-ml-cache", "emptyDir": {}})
            vol_mounts.append({"name": "shared-ml-cache", "mountPath": "/root/.cache"})
            container.setdefault("env", []).extend(
                [
                    {"name": "HF_HOME", "value": "/root/.cache/huggingface"},
                    {"name": "PIP_CACHE_DIR", "value": "/root/.cache/pip"},
                ]
            )
        if vol_mounts:
            container["volumeMounts"] = vol_mounts

        pod_spec: dict[str, Any] = {"containers": [container]}
        if init_containers:
            pod_spec["initContainers"] = init_containers
        if volumes:
            pod_spec["volumes"] = volumes
        if use_dra:
            pod_spec["resourceClaims"] = [{"name": "gpu", "resourceClaimTemplateName": tpl_name}]
        if pull_secrets:
            pod_spec["imagePullSecrets"] = pull_secrets
        if required_node_tags:
            pod_spec["nodeSelector"] = {
                f"gpu-platform.io/tag-{t}": "true" for t in required_node_tags
            }

        labels = {
            "app.kubernetes.io/name": k8s_name,
            "gpu-platform.io/workspace-id": ws_id,
            "gpu-platform.io/ide": ide,
            "gpu-platform.io/idle-timeout-min": str(max(5, idle_timeout_min)),
            "gpu-platform.io/managed-by": "kube-gpu-cloud",
        }
        deployment = {
            "apiVersion": "apps/v1",
            "kind": "Deployment",
            "metadata": {"name": k8s_name, "namespace": clean_ns, "labels": labels},
            "spec": {
                "replicas": 1,
                "selector": {"matchLabels": {"gpu-platform.io/workspace-id": ws_id}},
                "template": {"metadata": {"labels": labels}, "spec": pod_spec},
            },
        }
        service = {
            "apiVersion": "v1",
            "kind": "Service",
            "metadata": {"name": k8s_name, "namespace": clean_ns, "labels": labels},
            "spec": {
                "type": "ClusterIP",
                "selector": {"gpu-platform.io/workspace-id": ws_id},
                "ports": [{"name": "http", "port": port, "targetPort": port}],
            },
        }
        dra_tpl: dict[str, Any] | None = None
        if use_dra:
            dra_tpl = {
                "apiVersion": "resource.k8s.io/v1",
                "kind": "ResourceClaimTemplate",
                "metadata": {"name": tpl_name, "namespace": clean_ns, "labels": labels},
                "spec": {
                    "spec": {
                        "devices": {
                            "requests": [
                                {
                                    "name": "gpu",
                                    "exactly": {
                                        "deviceClassName": dra_device_class,
                                        "allocationMode": "ExactCount",
                                        "count": gpus,
                                    },
                                }
                            ]
                        }
                    }
                },
            }
        return {
            "k8s_name": k8s_name,
            "port": port,
            "deployment": deployment,
            "service": service,
            "dra_claim_template": dra_tpl,
        }

    def list_workspaces(self, tenant_id: str) -> list[dict[str, Any]]:
        rows = self._store.list(_NS_LIVE_WORKSPACES, tenant_id=tenant_id)
        rows.sort(key=lambda x: str(x.get("created_at") or ""), reverse=True)
        return rows

    def save_workspace(self, tenant_id: str, rec: dict[str, Any]) -> dict[str, Any]:
        with self._lock:
            self._store.put(_NS_LIVE_WORKSPACES, str(rec["id"]), rec, tenant_id=tenant_id)
        return rec

    def get_workspace(self, tenant_id: str, ws_id: str) -> dict[str, Any] | None:
        rec = self._store.get(_NS_LIVE_WORKSPACES, ws_id)
        if rec is None or rec.get("tenant_id") != tenant_id:
            return None
        return rec

    def delete_workspace(self, tenant_id: str, ws_id: str) -> bool:
        with self._lock:
            rec = self._store.get(_NS_LIVE_WORKSPACES, ws_id)
            if rec is None or rec.get("tenant_id") != tenant_id:
                return False
            self._store.delete(_NS_LIVE_WORKSPACES, ws_id)
            return True

    def append_training_metrics(
        self, *, tenant_id: str, job_id: str, points: list[dict[str, Any]]
    ) -> dict[str, Any]:
        key = f"{tenant_id}:{job_id}"
        with self._lock:
            doc = self._store.get(_NS_TRAIN_METRICS, key) or {
                "job_id": job_id,
                "tenant_id": tenant_id,
                "points": [],
            }
            existing: list[dict[str, Any]] = list(doc.get("points") or [])
            for pt in points:
                if not isinstance(pt, dict):
                    continue
                clean_pt = dict(pt)
                if "step" not in clean_pt:
                    clean_pt["step"] = len(existing) + 1
                clean_pt.setdefault("ts", datetime.now(UTC).isoformat())
                existing.append(clean_pt)
            doc["points"] = existing[-1000:]
            doc["updated_at"] = datetime.now(UTC).isoformat()
            self._store.put(_NS_TRAIN_METRICS, key, doc, tenant_id=tenant_id)
        return analyze_training_metrics(doc["points"])

    def get_training_metrics(self, *, tenant_id: str, job_id: str) -> dict[str, Any]:
        key = f"{tenant_id}:{job_id}"
        doc = self._store.get(_NS_TRAIN_METRICS, key)
        pts = list((doc or {}).get("points") or [])
        return analyze_training_metrics(pts)


def register_workspaces_and_metrics_routes(
    app,
    uow_factory,
    run,
    token_parser,
    *,
    state_store: PlatformStateStore | None = None,
) -> LiveWorkspaceAndMetricsManager:
    mgr = LiveWorkspaceAndMetricsManager(state_store=state_store)
    app.state.live_workspace_manager = mgr

    @app.get("/api/v1/workspaces/live", include_in_schema=False)
    def list_live_workspaces_route(authorization: str | None = Header(default=None)):
        tid, _owner = authenticate_actor_or_api_key(
            uow_factory,
            run,
            token_parser,
            authorization,
            api_key_store=getattr(app.state, "api_key_store", None),
            required_scope="monitoring:read",
        )
        return JSONResponse({"presets": WORKSPACE_PRESETS, "items": mgr.list_workspaces(tid)})

    @app.post("/api/v1/workspaces/live", include_in_schema=False)
    async def create_live_workspace_route(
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
            name = str(body.get("name") or f"ide-{uuid4().hex[:4]}").strip()
            ide = str(body.get("ide") or body.get("preset") or "jupyterlab").strip().lower()
            if ide == "jupyter":
                ide = "jupyterlab"
            if ide not in WORKSPACE_PRESETS:
                raise ValueError(f"ide must be one of {sorted(WORKSPACE_PRESETS)}")
            gpus = max(0, int(body.get("gpus", 1)))
            cpus = max(1, int(body.get("cpus", 4)))
            mem = max(1, int(body.get("memory_gib", body.get("ram_gib", 16))))
            idle_min = max(
                5, int(body.get("idle_timeout_min", body.get("idle_timeout_minutes", 60)))
            )
            ns = str(body.get("namespace") or "default").strip().lower()
            dry_run = bool(body.get("dry_run", True))
            dra_dc = str(body.get("dra_device_class") or "gpu.nvidia.com").strip()

            reg = getattr(app.state, "cluster_registry", None)
            cid = str(body.get("cluster_id") or "").strip()
            if not cid:
                d_cls = (
                    reg.get_default_cluster(tid)
                    if (reg is not None and hasattr(reg, "get_default_cluster"))
                    else None
                )
                cid = str(d_cls["id"]) if (d_cls and d_cls.get("id")) else "in-cluster-local"

            # Guardrail check
            gr_mgr = getattr(app.state, "guardrail_profile_manager", None)
            if gr_mgr is not None:
                ok_g, viol = gr_mgr.check_action(
                    tenant_id=tid,
                    owner_id=owner,
                    gpus=gpus,
                    cluster_id=cid,
                    cluster_action="submit",
                    user_account_manager=getattr(app.state, "user_account_manager", None),
                    team_budget_cap_manager=getattr(app.state, "team_budget_cap_manager", None),
                    smart_allocator_manager=getattr(app.state, "smart_gpu_allocator_manager", None),
                    scheduling_policy_engine=getattr(app.state, "scheduler_engine", None),
                )
                if not ok_g and viol is not None:
                    return JSONResponse(
                        {"error": viol}, status_code=int(viol.get("status_code", 403))
                    )

            # Optional managed PVC resolution
            pvc_name: str | None = None
            vol_ref = str(body.get("volume_name") or "").strip()
            if vol_ref:
                vm = getattr(app.state, "volume_manager", None)
                if vm is not None:
                    v_obj = vm.get_volume(tid, vol_ref)
                    if v_obj is None:
                        raise ValueError(f"Volume '{vol_ref}' not found")
                    pvc_name = str(v_obj.get("k8s_pvc_name") or f"gp-vol-{v_obj['name']}")

            # Detect DRA v1 vs legacy device-plugin
            sched_eng = getattr(app.state, "scheduler_engine", None)
            req_mode = str(body.get("gpu_allocation_mode") or "auto").strip().lower()
            if req_mode == "auto":
                eff_mode = (
                    sched_eng.detect_cluster_gpu_mode(
                        tenant_id=tid, cluster_id=cid, dra_device_class=dra_dc, cluster_registry=reg
                    )
                    if (
                        gpus > 0
                        and sched_eng is not None
                        and hasattr(sched_eng, "detect_cluster_gpu_mode")
                    )
                    else ("cpu_only" if gpus == 0 else "device_plugin")
                )
            else:
                eff_mode = req_mode

            # Optional node tags & equipment log enforcement
            from gpu_platform.application.node_governance_and_logs import normalize_node_tags

            req_tags = normalize_node_tags(body.get("required_node_tags"))
            git_repo = str(body.get("git_repo") or "").strip() or None
            git_branch = str(body.get("git_branch") or "main").strip() or "main"
            mount_cache = bool(body.get("mount_shared_cache", False))
            grant_code = str(body.get("grant_code") or "").strip() or None
            ngm = getattr(app.state, "node_governance_manager", None)
            raw_eq = (
                body.get("equipment_log") if isinstance(body.get("equipment_log"), dict) else None
            )
            eq_log_in = (
                ngm.merge_with_user_defaults(
                    tenant_id=tid, owner=owner, incoming=raw_eq, fallback_summary=name
                )
                if ngm is not None
                else raw_eq
            )
            enforced_pol: dict[str, Any] | None = None
            enforced_tpl: dict[str, Any] | None = None
            if ngm is not None:
                enforced_pol = ngm.resolve_required_log_policy(
                    tenant_id=tid,
                    cluster_id=cid,
                    node_name=str(body.get("target_node") or "").strip() or None,
                    required_node_tags=req_tags,
                )
                if enforced_pol is not None:
                    enforced_tpl = ngm.get_template(
                        tid, str(enforced_pol.get("log_template_id") or "tpl-itube-v1")
                    )
                    if enforced_tpl is not None:
                        if not eq_log_in:
                            return JSONResponse(
                                {
                                    "error": ngm.build_missing_log_error(
                                        enforced_pol,
                                        enforced_tpl,
                                        [
                                            "equipment_log is required before launching workspace on this equipment"
                                        ],
                                    )
                                },
                                status_code=422,
                            )
                        errs_l = ngm.validate_log_values(
                            template=enforced_tpl, values=eq_log_in, stage="pre_start"
                        )
                        if errs_l:
                            return JSONResponse(
                                {
                                    "error": ngm.build_missing_log_error(
                                        enforced_pol, enforced_tpl, errs_l
                                    )
                                },
                                status_code=422,
                            )

            ws_id = f"ws_{uuid4().hex[:10]}"
            img = str(body.get("image") or WORKSPACE_PRESETS[ide]["default_image"]).strip()
            mf = mgr.build_workspace_manifests(
                ws_id=ws_id,
                name=name,
                ide=ide,
                namespace=ns,
                gpus=gpus,
                cpus=cpus,
                memory_gib=mem,
                image=img,
                idle_timeout_min=idle_min,
                gpu_allocation_mode=eff_mode,
                dra_device_class=dra_dc,
                pvc_name=pvc_name,
                required_node_tags=req_tags,
                git_repo=git_repo,
                git_branch=git_branch,
                mount_shared_cache=mount_cache,
            )

            launched = False
            if not dry_run:
                if reg is None or not hasattr(reg, "k8s_request"):
                    raise ValueError(
                        "Cluster registry connector unavailable for live workspace launch"
                    )
                if mf["dra_claim_template"] is not None:
                    sc_d, rd = reg.k8s_request(
                        tid,
                        cid,
                        "POST",
                        f"/apis/resource.k8s.io/v1/namespaces/{ns}/resourceclaimtemplates",
                        mf["dra_claim_template"],
                    )
                    if sc_d not in (200, 201, 409):
                        raise ValueError(f"DRA template failed ({sc_d}): {rd.get('message', '')}")
                sc_dep, rdep = reg.k8s_request(
                    tid, cid, "POST", f"/apis/apps/v1/namespaces/{ns}/deployments", mf["deployment"]
                )
                if sc_dep not in (200, 201):
                    raise ValueError(
                        f"Workspace Deployment failed ({sc_dep}): {rdep.get('message', '')}"
                    )
                sc_svc, rsvc = reg.k8s_request(
                    tid, cid, "POST", f"/api/v1/namespaces/{ns}/services", mf["service"]
                )
                if sc_svc not in (200, 201, 409):
                    raise ValueError(
                        f"Workspace Service failed ({sc_svc}): {rsvc.get('message', '')}"
                    )
                launched = True

            rec = {
                "id": ws_id,
                "tenant_id": tid,
                "owner": owner,
                "name": name,
                "ide": ide,
                "cluster_id": cid,
                "namespace": ns,
                "k8s_name": mf["k8s_name"],
                "port": mf["port"],
                "gpus": gpus,
                "cpus": cpus,
                "memory_gib": mem,
                "image": img,
                "pvc_name": pvc_name,
                "idle_timeout_min": idle_min,
                "gpu_allocation_mode": eff_mode,
                "status": "Running" if launched else "ManifestReady",
                "launched_live": launched,
                "proxy_path": f"/api/v1/namespaces/{ns}/services/http:{mf['k8s_name']}:{mf['port']}/proxy/",
                "browser_open_url": f"/api/v1/workspaces/live/{ws_id}/open/",
                "kubectl_port_forward": f"kubectl -n {ns} port-forward svc/{mf['k8s_name']} {mf['port']}:{mf['port']}",
                "required_node_tags": req_tags,
                "git_repo": git_repo,
                "git_branch": git_branch if git_repo else None,
                "mount_shared_cache": mount_cache,
                "grant_code": grant_code,
                "manifests": mf,
                "created_at": datetime.now(UTC).isoformat(),
            }
            if ngm is not None and (enforced_pol is not None or eq_log_in is not None):
                elog = ngm.create_log(
                    tenant_id=tid,
                    owner=owner,
                    template_id=str(
                        (enforced_tpl or {}).get("id")
                        or (eq_log_in or {}).get("template_id")
                        or "tpl-itube-v1"
                    ),
                    values=eq_log_in or {},
                    cluster_id=cid,
                    node_name=str(
                        (enforced_pol or {}).get("node_name") or body.get("target_node") or ""
                    ),
                    workspace_id=ws_id,
                    status="InProgress",
                    strict=enforced_pol is not None,
                )
                rec["equipment_log_id"] = elog["id"]
                rec["equipment_log"] = elog
            mgr.save_workspace(tid, rec)
            return JSONResponse(rec, status_code=201)
        except (ValueError, KeyError, RuntimeError) as exc:
            return JSONResponse(
                {"error": {"code": "WorkspaceError", "message": str(exc)}}, status_code=422
            )

    @app.delete("/api/v1/workspaces/live/{ws_id}", include_in_schema=False)
    def delete_live_workspace_route(
        ws_id: str,
        delete_k8s: bool = False,
        authorization: str | None = Header(default=None),
    ):
        tid, owner = authenticate_actor_or_api_key(
            uow_factory,
            run,
            token_parser,
            authorization,
            api_key_store=getattr(app.state, "api_key_store", None),
            required_scope="workloads:submit",
        )
        ws = mgr.get_workspace(tid, ws_id)
        if ws is None:
            return JSONResponse(
                {"error": {"code": "NotFound", "message": "Workspace not found"}}, status_code=404
            )
        gr_mgr = getattr(app.state, "guardrail_profile_manager", None)
        eff = (
            gr_mgr.resolve_effective(
                tenant_id=tid,
                owner_id=owner,
                user_account_manager=getattr(app.state, "user_account_manager", None),
            )
            if gr_mgr
            else {"is_admin": True}
        )
        if not eff.get("is_admin") and str(ws.get("owner") or "") != str(owner):
            return JSONResponse(
                {
                    "error": {
                        "code": "Forbidden",
                        "message": "Only owner or admin can delete workspace",
                    }
                },
                status_code=403,
            )
        k8s_cleaned = False
        if delete_k8s and ws.get("launched_live"):
            reg = getattr(app.state, "cluster_registry", None)
            if reg is not None and hasattr(reg, "k8s_request"):
                cid = str(ws["cluster_id"])
                ns = str(ws["namespace"])
                kn = str(ws["k8s_name"])
                reg.k8s_request(
                    tid, cid, "DELETE", f"/apis/apps/v1/namespaces/{ns}/deployments/{kn}", None
                )
                reg.k8s_request(tid, cid, "DELETE", f"/api/v1/namespaces/{ns}/services/{kn}", None)
                if ws.get("gpu_allocation_mode") == "dra":
                    reg.k8s_request(
                        tid,
                        cid,
                        "DELETE",
                        f"/apis/resource.k8s.io/v1/namespaces/{ns}/resourceclaimtemplates/{kn}-gpu",
                        None,
                    )
                k8s_cleaned = True
        mgr.delete_workspace(tid, ws_id)
        ngm = getattr(app.state, "node_governance_manager", None)
        closed_logs = (
            ngm.auto_finalize_by_ref(tenant_id=tid, workspace_id=ws_id)
            if (ngm is not None and hasattr(ngm, "auto_finalize_by_ref"))
            else 0
        )
        return JSONResponse(
            {
                "deleted": True,
                "id": ws_id,
                "k8s_cleaned": k8s_cleaned,
                "equipment_logs_finalized": closed_logs,
            }
        )

    @app.post("/api/v1/workspaces/live/{ws_id}/session-cookie", include_in_schema=False)
    def issue_workspace_session_cookie_route(
        ws_id: str,
        authorization: str | None = Header(default=None),
    ):
        """Issue an HttpOnly SameSite=Lax session cookie so JupyterLab / VS Code subrequests & WebSockets authenticate seamlessly."""
        tid, owner = authenticate_actor_or_api_key(
            uow_factory,
            run,
            token_parser,
            authorization,
            api_key_store=getattr(app.state, "api_key_store", None),
            required_scope="monitoring:read",
        )
        ws = mgr.get_workspace(tid, ws_id)
        if ws is None:
            return JSONResponse(
                {"error": {"code": "NotFound", "message": "Workspace not found"}}, status_code=404
            )
        gr_mgr = getattr(app.state, "guardrail_profile_manager", None)
        eff = (
            gr_mgr.resolve_effective(
                tenant_id=tid,
                owner_id=owner,
                user_account_manager=getattr(app.state, "user_account_manager", None),
            )
            if gr_mgr
            else {"is_admin": True}
        )
        if not eff.get("is_admin") and str(ws.get("owner") or "").removeprefix(
            "user:"
        ) != owner.removeprefix("user:"):
            return JSONResponse(
                {
                    "error": {
                        "code": "Forbidden",
                        "message": "Only owner or admin may access this workspace",
                    }
                },
                status_code=403,
            )
        raw_tok = (authorization or "").removeprefix("Bearer ").strip()
        resp = JSONResponse(
            {
                "ok": True,
                "workspace_id": ws_id,
                "browser_open_url": f"/api/v1/workspaces/live/{ws_id}/open/",
                "websocket_url": f"/api/v1/workspaces/live/{ws_id}/open/ws",
            }
        )
        resp.set_cookie(
            key="gp_ws_token",
            value=raw_tok,
            httponly=True,
            samesite="lax",
            path=f"/api/v1/workspaces/live/{ws_id}/open",
            max_age=3600,
        )
        return resp

    @app.get("/api/v1/workspaces/live/{ws_id}/open", include_in_schema=False)
    @app.get("/api/v1/workspaces/live/{ws_id}/open/{rest:path}", include_in_schema=False)
    def open_live_workspace_browser_proxy(
        ws_id: str,
        rest: str = "",
        token: str | None = Query(default=None),
        authorization: str | None = Header(default=None),
        gp_ws_token: str | None = Cookie(default=None),
    ):
        """1-Click Browser Reverse Proxy to a running JupyterLab / VS Code / TensorBoard workspace (Zero-kubectl)."""
        tok_fallback = token or gp_ws_token
        eff_auth = authorization or (f"Bearer {tok_fallback}" if tok_fallback else None)
        tid, owner = authenticate_actor_or_api_key(
            uow_factory,
            run,
            token_parser,
            eff_auth,
            api_key_store=getattr(app.state, "api_key_store", None),
            required_scope="monitoring:read",
        )
        ws = mgr.get_workspace(tid, ws_id)
        if ws is None:
            return JSONResponse(
                {"error": {"code": "NotFound", "message": "Workspace not found"}}, status_code=404
            )
        gr_mgr = getattr(app.state, "guardrail_profile_manager", None)
        eff = (
            gr_mgr.resolve_effective(
                tenant_id=tid,
                owner_id=owner,
                user_account_manager=getattr(app.state, "user_account_manager", None),
            )
            if gr_mgr
            else {"is_admin": True}
        )
        if not eff.get("is_admin") and str(ws.get("owner") or "").removeprefix(
            "user:"
        ) != owner.removeprefix("user:"):
            return JSONResponse(
                {
                    "error": {
                        "code": "Forbidden",
                        "message": "Only owner or admin may access this workspace",
                    }
                },
                status_code=403,
            )
        if not ws.get("launched_live"):
            return HTMLResponse(
                f"<html><body style='font-family:Inter,sans-serif;background:#09090b;color:#fafafa;padding:36px;'>"
                f"<h2>Workspace {ws['name']} ({ws['ide']}) — ManifestReady (Dry-Run)</h2>"
                f"<p style='color:#a1a1aa;'>Launch live on cluster <code>{ws['cluster_id']}</code> to proxy HTTP &amp; WebSocket traffic directly here, "
                f"or run: <code>{ws['kubectl_port_forward']}</code></p>"
                f"<p style='color:#10b981;font-size:13px;'>WebSocket Tunnel Endpoint Ready: <code>/api/v1/workspaces/live/{ws_id}/open/ws</code></p></body></html>",
                status_code=200,
            )
        reg = getattr(app.state, "cluster_registry", None)
        if reg is not None and hasattr(reg, "k8s_request"):
            proxy_sub = f"{str(ws['proxy_path']).rstrip('/')}/{rest.lstrip('/')}"
            sc, body_p = reg.k8s_request(tid, str(ws["cluster_id"]), "GET", proxy_sub, None)
            if isinstance(body_p, dict) and body_p.get("raw"):
                return Response(
                    content=str(body_p["raw"]).encode("utf-8"),
                    media_type="text/html; charset=utf-8",
                    status_code=sc if 200 <= sc < 600 else 502,
                )
            return JSONResponse(
                {"workspace_id": ws_id, "proxy_status": sc, "upstream": body_p},
                status_code=200 if sc < 400 else 502,
            )
        return JSONResponse(
            {
                "workspace_id": ws_id,
                "proxy_path": ws["proxy_path"],
                "kubectl_port_forward": ws["kubectl_port_forward"],
            }
        )

    @app.websocket("/api/v1/workspaces/live/{ws_id}/open")
    @app.websocket("/api/v1/workspaces/live/{ws_id}/open/{rest:path}")
    async def workspace_websocket_tunnel(websocket: WebSocket, ws_id: str, rest: str = ""):
        """Bidirectional WebSocket proxy for JupyterLab kernels & VS Code Web integrated terminals."""
        raw_auth = websocket.headers.get("authorization")
        q_tok = websocket.query_params.get("token") or websocket.cookies.get("gp_ws_token")
        eff_auth = raw_auth or (f"Bearer {q_tok}" if q_tok else None)
        try:
            tid, owner = authenticate_actor_or_api_key(
                uow_factory,
                run,
                token_parser,
                eff_auth,
                api_key_store=getattr(app.state, "api_key_store", None),
                required_scope="monitoring:read",
            )
        except Exception:
            await websocket.close(code=4401, reason="Unauthorized")
            return

        ws = mgr.get_workspace(tid, ws_id)
        if ws is None:
            await websocket.close(code=4404, reason="WorkspaceNotFound")
            return
        gr_mgr = getattr(app.state, "guardrail_profile_manager", None)
        eff = (
            gr_mgr.resolve_effective(
                tenant_id=tid,
                owner_id=owner,
                user_account_manager=getattr(app.state, "user_account_manager", None),
            )
            if gr_mgr
            else {"is_admin": True}
        )
        if not eff.get("is_admin") and str(ws.get("owner") or "").removeprefix(
            "user:"
        ) != owner.removeprefix("user:"):
            await websocket.close(code=4403, reason="Forbidden")
            return

        await websocket.accept()

        # Live cluster WebSocket forwarding when workspace is launched live and websockets pkg is available
        if ws.get("launched_live"):
            reg = getattr(app.state, "cluster_registry", None)
            conn = (
                reg.get_decrypted_connection(tid, str(ws["cluster_id"]))
                if (reg and hasattr(reg, "get_decrypted_connection"))
                else None
            )
            if conn and conn.get("server"):
                try:
                    import websockets  # type: ignore[import-untyped]

                    srv = str(conn["server"]).rstrip("/")
                    ws_srv = srv.replace("https://", "wss://", 1).replace("http://", "ws://", 1)
                    up_url = f"{ws_srv}{str(ws['proxy_path']).rstrip('/')}/{rest.lstrip('/')}"
                    extra_hdrs = {}
                    if conn.get("token"):
                        extra_hdrs["Authorization"] = f"Bearer {conn['token']}"
                    ssl_ctx = ssl.create_default_context()
                    if conn.get("insecure_skip_tls_verify"):
                        ssl_ctx.check_hostname = False
                        ssl_ctx.verify_mode = ssl.CERT_NONE
                    async with websockets.connect(
                        up_url,
                        additional_headers=extra_hdrs,
                        ssl=ssl_ctx if up_url.startswith("wss://") else None,
                        open_timeout=5,
                    ) as upstream:

                        async def _c2u() -> None:
                            while True:
                                msg = await websocket.receive()
                                if msg.get("type") == "websocket.disconnect":
                                    break
                                if msg.get("text") is not None:
                                    await upstream.send(msg["text"])
                                elif msg.get("bytes") is not None:
                                    await upstream.send(msg["bytes"])

                        async def _u2c() -> None:
                            async for frame in upstream:
                                if isinstance(frame, bytes):
                                    await websocket.send_bytes(frame)
                                else:
                                    await websocket.send_text(str(frame))

                        t1 = asyncio.create_task(_c2u())
                        t2 = asyncio.create_task(_u2c())
                        _done, pending = await asyncio.wait(
                            {t1, t2}, return_when=asyncio.FIRST_COMPLETED
                        )
                        for p_task in pending:
                            p_task.cancel()
                        return
                except Exception as exc:
                    await websocket.send_json(
                        {
                            "type": "ws_tunnel_fallback",
                            "workspace_id": ws_id,
                            "reason": str(exc)[:180],
                        }
                    )

        # Authenticated local/dry-run bidirectional tunnel bridge (for ManifestReady verification & health pings)
        await websocket.send_json(
            {
                "type": "ws_tunnel_ready",
                "workspace_id": ws_id,
                "name": ws.get("name"),
                "ide": ws.get("ide"),
                "path": rest,
                "mode": "live" if ws.get("launched_live") else "manifest_ready_bridge",
                "authenticated_as": owner,
            }
        )
        try:
            while True:
                data = await websocket.receive_text()
                if data.strip() == "close":
                    await websocket.close(code=1000)
                    return
                await websocket.send_json(
                    {"type": "ws_echo", "workspace_id": ws_id, "payload": data}
                )
        except WebSocketDisconnect:
            return

    @app.post("/api/v1/scheduler/metrics/compare", include_in_schema=False)
    async def compare_training_runs_route(
        request: Request, authorization: str | None = Header(default=None)
    ):
        """Compare 2..6 training runs side-by-side (overlay loss curves + min/latest loss + best run winner)."""
        tid, _owner = authenticate_actor_or_api_key(
            uow_factory,
            run,
            token_parser,
            authorization,
            api_key_store=getattr(app.state, "api_key_store", None),
            required_scope="monitoring:read",
        )
        body = await request.json()
        job_ids = [str(j).strip() for j in (body.get("job_ids") or []) if str(j).strip()][:8]
        metric_key = str(body.get("metric") or "loss").strip()
        if metric_key not in {"loss", "eval_loss", "lr", "accuracy"}:
            metric_key = "loss"
        sched_eng = getattr(app.state, "scheduler_engine", None)
        runs: list[dict[str, Any]] = []
        series: list[dict[str, Any]] = []
        best_job_id: str | None = None
        best_min_loss: float | None = None
        for jid in job_ids:
            m = mgr.get_training_metrics(tenant_id=tid, job_id=jid)
            j_obj = (
                sched_eng.get_job(jid, tenant_id=tid)
                if (sched_eng and hasattr(sched_eng, "get_job"))
                else None
            )
            ml = m["summary"].get("min_loss")
            if ml is not None and (best_min_loss is None or float(ml) < best_min_loss):
                best_min_loss = float(ml)
                best_job_id = jid
            raw_pts = m["points"]
            proj_pts = [
                {"step": p.get("step", idx), "value": float(p[metric_key])}
                for idx, p in enumerate(raw_pts)
                if p.get(metric_key) is not None
            ]
            vals = [pt["value"] for pt in proj_pts]
            series.append(
                {
                    "job_id": jid,
                    "name": str((j_obj or {}).get("name") or jid),
                    "metric": metric_key,
                    "points": proj_pts,
                    "latest": vals[-1] if vals else None,
                    "min": min(vals) if vals else None,
                    "max": max(vals) if vals else None,
                }
            )
            runs.append(
                {
                    "job_id": jid,
                    "name": str((j_obj or {}).get("name") or jid),
                    "gpu_sku": str((j_obj or {}).get("gpu_sku") or "-"),
                    "gpus": int((j_obj or {}).get("gpus") or 0),
                    "grant_code": (j_obj or {}).get("grant_code"),
                    "summary": m["summary"],
                    "points": raw_pts,
                }
            )
        return JSONResponse(
            {
                "metric": metric_key,
                "series": series,
                "runs": runs,
                "best_job_id": best_job_id,
                "best_min_loss": best_min_loss,
            }
        )

    @app.post("/api/v1/scheduler/jobs/{job_id}/metrics", include_in_schema=False)
    async def ingest_job_training_metrics_route(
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
        pts: list[dict[str, Any]] = []
        if isinstance(body.get("points"), list):
            pts.extend(body["points"])
        if body.get("log_text"):
            pts.extend(parse_training_metrics_from_logs(str(body["log_text"])))
        if "loss" in body or "eval_loss" in body or "accuracy" in body:
            pts.append(body)
        res = mgr.append_training_metrics(tenant_id=tid, job_id=job_id, points=pts)
        return JSONResponse({"job_id": job_id, **res}, status_code=201)

    @app.get("/api/v1/scheduler/jobs/{job_id}/metrics", include_in_schema=False)
    def get_job_training_metrics_route(
        job_id: str, authorization: str | None = Header(default=None)
    ):
        tid, _owner = authenticate_actor_or_api_key(
            uow_factory,
            run,
            token_parser,
            authorization,
            api_key_store=getattr(app.state, "api_key_store", None),
            required_scope="monitoring:read",
        )
        res = mgr.get_training_metrics(tenant_id=tid, job_id=job_id)
        return JSONResponse({"job_id": job_id, **res})

    @app.get("/api/v1/scheduler/estimate-cost", include_in_schema=False)
    def estimate_job_cost_route(
        gpus: int = Query(default=1, ge=0, le=64),
        cpus: int = Query(default=4, ge=1, le=256),
        gpu_sku: str = Query(default="NVIDIA-RTX-PRO-6000-Blackwell-Server-Edition"),
        estimated_minutes: float = Query(default=60.0, ge=1.0, le=43200.0),
        priority_tier: str = Query(default="normal"),
        authorization: str | None = Header(default=None),
    ):
        tid, owner = authenticate_actor_or_api_key(
            uow_factory,
            run,
            token_parser,
            authorization,
            api_key_store=getattr(app.state, "api_key_store", None),
            required_scope="monitoring:read",
        )
        hrs = estimated_minutes / 60.0
        sku_rate = _SKU_RATE_UC_PER_GPU_HOUR.get(gpu_sku, 1500 if gpus > 0 else 0)
        prio_mult = {
            "emergency": 1.5,
            "urgent": 1.25,
            "high": 1.25,
            "normal": 1.0,
            "spot": 0.6,
            "preemptible": 0.6,
        }.get(priority_tier.strip().lower(), 1.0)
        gpu_cost = int(round(gpus * sku_rate * hrs * prio_mult))
        cpu_cost = int(round(cpus * 15 * hrs))
        total_uc = gpu_cost + cpu_cost

        gr_mgr = getattr(app.state, "guardrail_profile_manager", None)
        eff = (
            gr_mgr.resolve_effective(
                tenant_id=tid,
                owner_id=owner,
                user_account_manager=getattr(app.state, "user_account_manager", None),
                team_budget_cap_manager=getattr(app.state, "team_budget_cap_manager", None),
            )
            if gr_mgr is not None
            else {"is_admin": True, "username": owner, "guardrail": {}}
        )
        uname = str(eff.get("username") or owner.removeprefix("user:"))
        spent_uc = (
            int(gr_mgr.get_user_monthly_spend(tid, uname))
            if (gr_mgr and hasattr(gr_mgr, "get_user_monthly_spend"))
            else 0
        )
        raw_gr = eff.get("guardrail")
        gr = raw_gr if isinstance(raw_gr, dict) else {}
        cap_raw = (
            eff.get("effective_monthly_budget_microcredits")
            or gr.get("monthly_budget_microcredits")
            or 0
        )
        cap_uc = int(cap_raw) if isinstance(cap_raw, (int, float, str)) else 0
        pct_of_budget = round((total_uc / cap_uc) * 100.0, 1) if cap_uc > 0 else 0.0
        would_exceed = bool(
            cap_uc > 0 and (spent_uc + total_uc) > cap_uc and not eff.get("is_admin")
        )

        sched_eng = getattr(app.state, "scheduler_engine", None)
        q_depth = (
            sum(1 for j in sched_eng.list_jobs(tid) if j.get("state") == "Queued")
            if (sched_eng is not None and hasattr(sched_eng, "list_jobs"))
            else 0
        )
        eta_label = "Immediate" if q_depth == 0 else f"~{q_depth * 5} min ({q_depth} queued)"

        return JSONResponse(
            {
                "gpus": gpus,
                "cpus": cpus,
                "gpu_sku": gpu_sku,
                "estimated_minutes": estimated_minutes,
                "priority_tier": priority_tier,
                "estimated_microcredits": total_uc,
                "gpu_microcredits": gpu_cost,
                "cpu_microcredits": cpu_cost,
                "monthly_spend_microcredits": spent_uc,
                "monthly_budget_microcredits": cap_uc,
                "budget_impact_pct": pct_of_budget,
                "would_exceed_budget": would_exceed,
                "estimated_wait": eta_label,
            }
        )

    return mgr
