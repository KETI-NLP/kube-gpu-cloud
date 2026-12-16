"""One-click interactive GPU workspaces (JupyterLab / VS Code Web) with idle GPU auto-reclaim."""

from __future__ import annotations

import hashlib
import threading
import time
import urllib.request
from collections.abc import Callable
from dataclasses import asdict, dataclass
from datetime import UTC, datetime
from typing import Any
from uuid import UUID, uuid4

from fastapi import Header, Query, Request
from fastapi.responses import JSONResponse, Response

from gpu_platform.application.state_store import MemoryStateStore, PlatformStateStore
from gpu_platform.transport.enforcement import authenticate_actor_or_api_key

_NS_WORKSPACES = "workspaces"

SUPPORTED_IDES = frozenset({"jupyterlab", "vscode"})
DEFAULT_IDE_IMAGES = {
    "jupyterlab": "ghcr.io/gpu-platform/workspace-jupyterlab:v1.2.0",
    "vscode": "ghcr.io/gpu-platform/workspace-vscode:v1.2.0",
}


@dataclass
class WorkspaceRecord:
    id: str
    tenant_id: str
    project_id: str
    owner_id: str
    ide: str
    image: str
    gpus: int
    idle_timeout_minutes: int
    idle_gpu_util_threshold_pct: float
    state: str  # Running | Reclaimed | Stopped
    proxy_url: str
    created_at: str
    last_active_mono: float
    last_gpu_util_pct: float
    snapshot_uri: str | None = None
    reclaim_reason: str | None = None
    stopped_at: str | None = None
    upstream_url: str | None = None
    cluster_id: str = "in-cluster-local"

    @classmethod
    def from_storage(cls, data: dict[str, Any]) -> WorkspaceRecord:
        return cls(
            id=str(data["id"]),
            tenant_id=str(data["tenant_id"]),
            project_id=str(data["project_id"]),
            owner_id=str(data["owner_id"]),
            ide=str(data["ide"]),
            image=str(data["image"]),
            gpus=int(data["gpus"]),
            idle_timeout_minutes=int(data["idle_timeout_minutes"]),
            idle_gpu_util_threshold_pct=float(data["idle_gpu_util_threshold_pct"]),
            state=str(data["state"]),
            proxy_url=str(data["proxy_url"]),
            created_at=str(data["created_at"]),
            last_active_mono=float(data.get("last_active_mono", time.monotonic())),
            last_gpu_util_pct=float(data.get("last_gpu_util_pct", 0.0)),
            snapshot_uri=str(data["snapshot_uri"]) if data.get("snapshot_uri") else None,
            reclaim_reason=str(data["reclaim_reason"]) if data.get("reclaim_reason") else None,
            stopped_at=str(data["stopped_at"]) if data.get("stopped_at") else None,
            upstream_url=str(data["upstream_url"]) if data.get("upstream_url") else None,
            cluster_id=str(data.get("cluster_id") or "in-cluster-local"),
        )


def render_workspace_pod_manifest(
    ws: WorkspaceRecord, *, namespace: str, runtime_class: str = "nvidia"
) -> dict[str, Any]:
    """Generate a hardened, Zero-SSH Kubernetes Pod manifest for an interactive GPU workspace."""
    port = 8888 if ws.ide == "jupyterlab" else 8080
    return {
        "apiVersion": "v1",
        "kind": "Pod",
        "metadata": {
            "name": f"gp-ws-{ws.id[:8]}",
            "namespace": namespace,
            "labels": {
                "app.kubernetes.io/part-of": "gpu-platform",
                "app.kubernetes.io/component": "workspace",
                "gpu-platform.io/workspace-id": ws.id,
                "gpu-platform.io/project-id": ws.project_id,
                "gpu-platform.io/ide": ws.ide,
            },
        },
        "spec": {
            "runtimeClassName": runtime_class,
            "automountServiceAccountToken": False,
            "securityContext": {
                "runAsNonRoot": True,
                "runAsUser": 10001,
                "runAsGroup": 10001,
                "seccompProfile": {"type": "RuntimeDefault"},
            },
            "containers": [
                {
                    "name": ws.ide,
                    "image": ws.image,
                    "ports": [{"containerPort": port, "name": "http"}],
                    "resources": {
                        "limits": {"nvidia.com/gpu": str(ws.gpus)},
                        "requests": {"nvidia.com/gpu": str(ws.gpus)},
                    },
                    "securityContext": {
                        "allowPrivilegeEscalation": False,
                        "capabilities": {"drop": ["ALL"]},
                    },
                }
            ],
        },
    }


class WorkspaceManager:
    """Manages interactive GPU workspaces and enforces automatic idle GPU reclamation."""

    def __init__(
        self,
        *,
        proxy_base_url: str = "/workspaces",
        snapshot_hook: Callable[[WorkspaceRecord], str] | None = None,
        reclaim_hook: Callable[[WorkspaceRecord], bool] | None = None,
        pod_provisioner: Callable[[WorkspaceRecord, dict[str, Any]], str | None] | None = None,
        state_store: PlatformStateStore | None = None,
    ) -> None:
        self._lock = threading.Lock()
        self._store: PlatformStateStore = (
            state_store if state_store is not None else MemoryStateStore()
        )
        self.proxy_base_url = proxy_base_url.rstrip("/")
        self._snapshot_hook = snapshot_hook
        self._reclaim_hook = reclaim_hook
        self._pod_provisioner = pod_provisioner
        self.reclaimed_total: int = 0

    @property
    def backend_name(self) -> str:
        return self._store.backend_name

    def launch(
        self,
        *,
        tenant_id: str,
        project_id: str,
        owner_id: str,
        ide: str = "jupyterlab",
        gpus: int = 1,
        image: str | None = None,
        idle_timeout_minutes: int = 30,
        idle_gpu_util_threshold_pct: float = 5.0,
        upstream_url: str | None = None,
        cluster_id: str = "in-cluster-local",
        now: float | None = None,
    ) -> WorkspaceRecord:
        if ide not in SUPPORTED_IDES:
            raise ValueError(f"Unsupported ide '{ide}'; expected one of {sorted(SUPPORTED_IDES)}")
        if not (1 <= gpus <= 8):
            raise ValueError("gpus must be between 1 and 8")
        if not (1 <= idle_timeout_minutes <= 1440):
            raise ValueError("idle_timeout_minutes must be between 1 and 1440")
        ws_id = str(uuid4())
        ts = time.monotonic() if now is None else now
        norm_cid = (
            "in-cluster-local"
            if str(cluster_id or "").strip()
            in {"", "in-cluster", "in-cluster-local", "kube-gpu-cloud"}
            else str(cluster_id).strip()
        )
        rec = WorkspaceRecord(
            id=ws_id,
            tenant_id=tenant_id,
            project_id=project_id,
            owner_id=owner_id,
            ide=ide,
            image=image or DEFAULT_IDE_IMAGES[ide],
            gpus=gpus,
            idle_timeout_minutes=idle_timeout_minutes,
            idle_gpu_util_threshold_pct=float(idle_gpu_util_threshold_pct),
            state="Running",
            proxy_url=f"{self.proxy_base_url}/{ws_id}/proxy/",
            created_at=datetime.now(UTC).isoformat(),
            last_active_mono=ts,
            last_gpu_util_pct=100.0,
            upstream_url=upstream_url,
            cluster_id=norm_cid,
        )
        if self._pod_provisioner is not None and not rec.upstream_url:
            manifest = render_workspace_pod_manifest(rec, namespace=f"gp-project-{project_id[:8]}")
            provisioned_url = self._pod_provisioner(rec, manifest)
            if provisioned_url:
                rec.upstream_url = provisioned_url
        with self._lock:
            self._store.put(_NS_WORKSPACES, ws_id, asdict(rec), tenant_id=rec.tenant_id)
        return rec

    def list_for_tenant(
        self, tenant_id: str, *, project_id: str | None = None
    ) -> list[dict[str, Any]]:
        rows = self._store.list(_NS_WORKSPACES, tenant_id=tenant_id)
        items = [
            r for r in rows if project_id is None or str(r.get("project_id", "")) == project_id
        ]
        return sorted(items, key=lambda item: str(item.get("created_at", "")), reverse=True)

    def get(self, workspace_id: str) -> WorkspaceRecord | None:
        raw = self._store.get(_NS_WORKSPACES, workspace_id)
        return WorkspaceRecord.from_storage(raw) if raw is not None else None

    def record_activity(
        self, workspace_id: str, *, gpu_util_pct: float, now: float | None = None
    ) -> WorkspaceRecord | None:
        ts = time.monotonic() if now is None else now
        with self._lock:
            raw = self._store.get(_NS_WORKSPACES, workspace_id)
            if raw is None:
                return None
            ws = WorkspaceRecord.from_storage(raw)
            if ws.state != "Running":
                return ws
            ws.last_gpu_util_pct = float(gpu_util_pct)
            if gpu_util_pct >= ws.idle_gpu_util_threshold_pct:
                ws.last_active_mono = ts
            self._store.put(_NS_WORKSPACES, ws.id, asdict(ws), tenant_id=ws.tenant_id)
            return ws

    def stop(self, workspace_id: str, *, reason: str = "UserStopped") -> WorkspaceRecord | None:
        with self._lock:
            raw = self._store.get(_NS_WORKSPACES, workspace_id)
            if raw is None:
                return None
            ws = WorkspaceRecord.from_storage(raw)
            if ws.state != "Running":
                return ws
        snap_uri = (
            self._snapshot_hook(ws)
            if self._snapshot_hook is not None
            else f"snapshot://workspaces/{ws.id}/final"
        )
        if self._reclaim_hook is not None:
            self._reclaim_hook(ws)
        with self._lock:
            ws.snapshot_uri = snap_uri
            ws.reclaim_reason = reason
            ws.state = "Stopped"
            ws.stopped_at = datetime.now(UTC).isoformat()
            self._store.put(_NS_WORKSPACES, ws.id, asdict(ws), tenant_id=ws.tenant_id)
        return ws

    def reconcile_idle(self, *, now: float | None = None) -> list[dict[str, Any]]:
        """Auto-snapshot and reclaim Running workspaces whose GPU stayed idle past timeout."""
        ts = time.monotonic() if now is None else now
        candidates: list[WorkspaceRecord] = []
        rows = self._store.list(_NS_WORKSPACES)
        for raw in rows:
            ws = WorkspaceRecord.from_storage(raw)
            if ws.state != "Running":
                continue
            idle_sec = ts - ws.last_active_mono
            if (
                ws.last_gpu_util_pct < ws.idle_gpu_util_threshold_pct
                and idle_sec >= ws.idle_timeout_minutes * 60.0
            ):
                candidates.append(ws)

        reclaimed: list[dict[str, Any]] = []
        for ws in candidates:
            snap_uri = (
                self._snapshot_hook(ws)
                if self._snapshot_hook is not None
                else f"snapshot://workspaces/{ws.id}/idle-auto"
            )
            ok = True if self._reclaim_hook is None else bool(self._reclaim_hook(ws))
            if not ok:
                continue
            with self._lock:
                ws.snapshot_uri = snap_uri
                ws.reclaim_reason = "IdleGpuReclaimed"
                ws.state = "Reclaimed"
                ws.stopped_at = datetime.now(UTC).isoformat()
                self._store.put(_NS_WORKSPACES, ws.id, asdict(ws), tenant_id=ws.tenant_id)
                self.reclaimed_total += 1
            reclaimed.append(
                {
                    "workspace_id": ws.id,
                    "project_id": ws.project_id,
                    "gpus_freed": ws.gpus,
                    "snapshot_uri": snap_uri,
                    "reason": ws.reclaim_reason,
                }
            )
        return reclaimed

    def stats(self) -> dict[str, int]:
        rows = self._store.list(_NS_WORKSPACES)
        active = sum(1 for r in rows if r.get("state") == "Running")
        active_gpus = sum(int(r.get("gpus", 0)) for r in rows if r.get("state") == "Running")
        reclaimed_rows = sum(1 for r in rows if r.get("state") == "Reclaimed")
        return {
            "active_workspaces": active,
            "active_workspace_gpus": active_gpus,
            "reclaimed_total": max(self.reclaimed_total, reclaimed_rows),
        }


def register_workspace_routes(
    app,
    uow_factory,
    run,
    token_parser,
    *,
    manager: WorkspaceManager | None = None,
    state_store: PlatformStateStore | None = None,
) -> WorkspaceManager:
    mgr = manager if manager is not None else WorkspaceManager(state_store=state_store)
    app.state.workspace_manager = mgr

    @app.post("/api/v1/workspaces", include_in_schema=False)
    async def launch_workspace(request: Request, authorization: str | None = Header(default=None)):
        credential = token_parser(authorization)
        key_store = getattr(app.state, "api_key_store", None)
        # Always authenticate & enforce scope BEFORE request body validation (defense-in-depth)
        if credential.startswith("gp_sk_") and key_store is not None:
            tenant_id, owner_id = authenticate_actor_or_api_key(
                uow_factory,
                run,
                token_parser,
                authorization,
                api_key_store=key_store,
                required_scope="workspaces:launch",
            )
        try:
            body = await request.json()
        except Exception:
            return JSONResponse(
                {"error": {"code": "InvalidInput", "message": "Invalid JSON"}}, status_code=400
            )
        pid_raw = str(body.get("project_id", "")).strip()
        try:
            pid = UUID(pid_raw)
        except ValueError:
            return JSONResponse(
                {"error": {"code": "InvalidInput", "message": "Valid project_id UUID required"}},
                status_code=422,
            )

        def _auth() -> tuple[str, str]:
            if credential.startswith("gp_sk_") and key_store is not None:
                return authenticate_actor_or_api_key(
                    uow_factory,
                    run,
                    token_parser,
                    authorization,
                    api_key_store=key_store,
                    required_scope="workspaces:launch",
                    project_id=str(pid),
                )
            with uow_factory() as u:
                actor = u.identity.authenticate(hashlib.sha256(credential.encode()).hexdigest())
                u.identity.authorize(actor, pid, "submit")
                return str(actor.tenant_id), str(actor.id)

        tenant_id, owner_id = _auth() if credential.startswith("gp_sk_") else run(_auth)
        req_cid = str(body.get("cluster_id") or "").strip() or "in-cluster-local"
        gr_mgr = getattr(app.state, "guardrail_profile_manager", None)
        if gr_mgr is not None and hasattr(gr_mgr, "check_cluster_access"):
            ok_c, viol_c = gr_mgr.check_cluster_access(
                tenant_id=tenant_id,
                owner_id=owner_id,
                cluster_id=req_cid,
                action="submit",
                user_account_manager=getattr(app.state, "user_account_manager", None),
                team_budget_cap_manager=getattr(app.state, "team_budget_cap_manager", None),
            )
            if not ok_c and viol_c is not None:
                return JSONResponse({"error": viol_c}, status_code=403)
        try:
            ws = mgr.launch(
                tenant_id=tenant_id,
                project_id=str(pid),
                owner_id=owner_id,
                ide=str(body.get("ide", "jupyterlab")),
                gpus=int(body.get("gpus", 1)),
                image=body.get("image"),
                idle_timeout_minutes=int(body.get("idle_timeout_minutes", 30)),
                idle_gpu_util_threshold_pct=float(body.get("idle_gpu_util_threshold_pct", 5.0)),
                cluster_id=req_cid,
            )
        except (ValueError, TypeError) as exc:
            return JSONResponse(
                {"error": {"code": "InvalidInput", "message": str(exc)}}, status_code=422
            )
        manifest = render_workspace_pod_manifest(ws, namespace=f"gp-project-{str(pid)[:8]}")
        return JSONResponse(
            {**asdict(ws), "pod_manifest_name": manifest["metadata"]["name"]}, status_code=201
        )

    @app.get("/api/v1/workspaces", include_in_schema=False)
    def list_workspaces(
        project_id: str | None = Query(default=None),
        authorization: str | None = Header(default=None),
    ):
        tid, _owner = authenticate_actor_or_api_key(
            uow_factory,
            run,
            token_parser,
            authorization,
            api_key_store=getattr(app.state, "api_key_store", None),
            required_scope="workspaces:launch",
            project_id=project_id,
        )
        items = mgr.list_for_tenant(tid, project_id=project_id)
        return JSONResponse({"items": items, "stats": mgr.stats(), "backend": mgr.backend_name})

    @app.post("/api/v1/workspaces/{workspace_id}/heartbeat", include_in_schema=False)
    async def heartbeat_workspace(
        workspace_id: str,
        request: Request,
        authorization: str | None = Header(default=None),
    ):
        tid, _owner = authenticate_actor_or_api_key(
            uow_factory,
            run,
            token_parser,
            authorization,
            api_key_store=getattr(app.state, "api_key_store", None),
            required_scope="workspaces:launch",
        )
        ws = mgr.get(workspace_id)
        if ws is None or ws.tenant_id != tid:
            return JSONResponse(
                {"error": {"code": "NotFound", "message": "Workspace not found"}}, status_code=404
            )
        body = await request.json()
        updated = mgr.record_activity(
            workspace_id, gpu_util_pct=float(body.get("gpu_util_pct", 0.0))
        )
        return JSONResponse(asdict(updated) if updated is not None else {})

    @app.post("/api/v1/workspaces/{workspace_id}/stop", include_in_schema=False)
    def stop_workspace(workspace_id: str, authorization: str | None = Header(default=None)):
        tid, owner = authenticate_actor_or_api_key(
            uow_factory,
            run,
            token_parser,
            authorization,
            api_key_store=getattr(app.state, "api_key_store", None),
            required_scope="workspaces:launch",
        )
        ws = mgr.get(workspace_id)
        if ws is None or ws.tenant_id != tid:
            return JSONResponse(
                {"error": {"code": "NotFound", "message": "Workspace not found"}}, status_code=404
            )
        uname = owner[5:] if owner.startswith("user:") else owner
        owner_aliases = {owner, uname, f"user:{uname}"}
        is_priv = False
        raw = (
            authorization[7:].strip()
            if authorization and authorization.startswith("Bearer ")
            else ""
        )
        ks = getattr(app.state, "api_key_store", None)
        if not raw.startswith("gp_sk_"):
            is_priv = True
        elif ks is not None:
            krec = ks.verify(raw)
            if krec is not None and (
                "*" in (krec.scopes or []) or "ops:admin" in (krec.scopes or [])
            ):
                is_priv = True
        if ws.owner_id and ws.owner_id not in owner_aliases and not is_priv:
            return JSONResponse(
                {
                    "error": {
                        "code": "OwnershipViolation",
                        "message": "Only the workspace owner or a platform admin may stop this workspace.",
                    }
                },
                status_code=403,
            )
        stopped = mgr.stop(workspace_id, reason="UserStopped")
        return JSONResponse(asdict(stopped) if stopped is not None else {})

    @app.api_route(
        "/workspaces/{workspace_id}/proxy/{subpath:path}",
        methods=["GET", "POST"],
        include_in_schema=False,
    )
    async def proxy_workspace_http(
        workspace_id: str,
        subpath: str,
        request: Request,
        authorization: str | None = Header(default=None),
    ):
        tid, _owner = authenticate_actor_or_api_key(
            uow_factory,
            run,
            token_parser,
            authorization,
            api_key_store=getattr(app.state, "api_key_store", None),
            required_scope="workspaces:launch",
        )
        ws = mgr.get(workspace_id)
        if ws is None or ws.tenant_id != tid or ws.state != "Running":
            return JSONResponse(
                {"error": {"code": "NotFound", "message": "Running workspace not found"}},
                status_code=404,
            )
        if not ws.upstream_url:
            return JSONResponse(
                {
                    "error": {
                        "code": "WorkspaceUpstreamNotConfigured",
                        "message": "Workspace pod upstream URL is not provisioned.",
                    }
                },
                status_code=503,
            )
        target = f"{ws.upstream_url.rstrip('/')}/{subpath.lstrip('/')}"
        raw_body = await request.body() if request.method == "POST" else None
        req = urllib.request.Request(
            target,
            data=raw_body,
            method=request.method,
            headers={"X-GPU-Workspace-Id": ws.id, "X-GPU-Tenant-Id": tid},
        )
        try:
            with urllib.request.urlopen(req, timeout=15.0) as resp:
                content = resp.read()
                ctype = resp.headers.get("Content-Type", "text/plain")
                return Response(content=content, status_code=resp.status, media_type=ctype)
        except Exception as exc:
            return JSONResponse(
                {"error": {"code": "WorkspaceProxyError", "message": str(exc)[:200]}},
                status_code=502,
            )

    return mgr
