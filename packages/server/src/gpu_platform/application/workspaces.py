"""One-click interactive GPU workspaces (JupyterLab / VS Code Web) with idle GPU auto-reclaim."""

from __future__ import annotations

import hashlib
import threading
import time
from collections.abc import Callable
from dataclasses import asdict, dataclass
from datetime import UTC, datetime
from typing import Any
from uuid import UUID, uuid4

from fastapi import Header, Query, Request
from fastapi.responses import JSONResponse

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
    ) -> None:
        self._lock = threading.Lock()
        self._workspaces: dict[str, WorkspaceRecord] = {}
        self.proxy_base_url = proxy_base_url.rstrip("/")
        self._snapshot_hook = snapshot_hook
        self._reclaim_hook = reclaim_hook
        self.reclaimed_total: int = 0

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
            proxy_url=f"{self.proxy_base_url}/{ws_id}/",
            created_at=datetime.now(UTC).isoformat(),
            last_active_mono=ts,
            last_gpu_util_pct=100.0,
        )
        with self._lock:
            self._workspaces[ws_id] = rec
        return rec

    def list_for_tenant(
        self, tenant_id: str, *, project_id: str | None = None
    ) -> list[dict[str, Any]]:
        with self._lock:
            items = [
                asdict(ws)
                for ws in self._workspaces.values()
                if ws.tenant_id == tenant_id and (project_id is None or ws.project_id == project_id)
            ]
        return sorted(items, key=lambda item: item["created_at"], reverse=True)

    def get(self, workspace_id: str) -> WorkspaceRecord | None:
        with self._lock:
            return self._workspaces.get(workspace_id)

    def record_activity(
        self, workspace_id: str, *, gpu_util_pct: float, now: float | None = None
    ) -> WorkspaceRecord | None:
        ts = time.monotonic() if now is None else now
        with self._lock:
            ws = self._workspaces.get(workspace_id)
            if ws is None or ws.state != "Running":
                return ws
            ws.last_gpu_util_pct = float(gpu_util_pct)
            if gpu_util_pct >= ws.idle_gpu_util_threshold_pct:
                ws.last_active_mono = ts
            return ws

    def stop(self, workspace_id: str, *, reason: str = "UserStopped") -> WorkspaceRecord | None:
        with self._lock:
            ws = self._workspaces.get(workspace_id)
            if ws is None or ws.state != "Running":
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
        return ws

    def reconcile_idle(self, *, now: float | None = None) -> list[dict[str, Any]]:
        """Auto-snapshot and reclaim Running workspaces whose GPU stayed idle past timeout."""
        ts = time.monotonic() if now is None else now
        candidates: list[WorkspaceRecord] = []
        with self._lock:
            for ws in self._workspaces.values():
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
        with self._lock:
            active = sum(1 for ws in self._workspaces.values() if ws.state == "Running")
            active_gpus = sum(ws.gpus for ws in self._workspaces.values() if ws.state == "Running")
            return {
                "active_workspaces": active,
                "active_workspace_gpus": active_gpus,
                "reclaimed_total": self.reclaimed_total,
            }


def register_workspace_routes(
    app,
    uow_factory,
    run,
    token_parser,
    *,
    manager: WorkspaceManager | None = None,
) -> WorkspaceManager:
    mgr = manager if manager is not None else WorkspaceManager()
    app.state.workspace_manager = mgr

    @app.post("/api/v1/workspaces", include_in_schema=False)
    async def launch_workspace(request: Request, authorization: str | None = Header(default=None)):
        credential = token_parser(authorization)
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
            with uow_factory() as u:
                actor = u.identity.authenticate(hashlib.sha256(credential.encode()).hexdigest())
                u.identity.authorize(actor, pid, "submit")
                return str(actor.tenant_id), str(actor.id)

        tenant_id, owner_id = run(_auth)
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
        credential = token_parser(authorization)

        def _tenant() -> str:
            with uow_factory() as u:
                actor = u.identity.authenticate(hashlib.sha256(credential.encode()).hexdigest())
                return str(actor.tenant_id)

        tid = run(_tenant)
        items = mgr.list_for_tenant(tid, project_id=project_id)
        return JSONResponse({"items": items, "stats": mgr.stats()})

    @app.post("/api/v1/workspaces/{workspace_id}/heartbeat", include_in_schema=False)
    async def heartbeat_workspace(
        workspace_id: str,
        request: Request,
        authorization: str | None = Header(default=None),
    ):
        credential = token_parser(authorization)

        def _tenant() -> str:
            with uow_factory() as u:
                actor = u.identity.authenticate(hashlib.sha256(credential.encode()).hexdigest())
                return str(actor.tenant_id)

        tid = run(_tenant)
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
        credential = token_parser(authorization)

        def _tenant() -> str:
            with uow_factory() as u:
                actor = u.identity.authenticate(hashlib.sha256(credential.encode()).hexdigest())
                return str(actor.tenant_id)

        tid = run(_tenant)
        ws = mgr.get(workspace_id)
        if ws is None or ws.tenant_id != tid:
            return JSONResponse(
                {"error": {"code": "NotFound", "message": "Workspace not found"}}, status_code=404
            )
        stopped = mgr.stop(workspace_id, reason="UserStopped")
        return JSONResponse(asdict(stopped) if stopped is not None else {})

    return mgr
