"""Lightweight Kubernetes GitOps CRD Reconciler for GpuWorkspace, GpuReservation, and ModelArtifact."""

from __future__ import annotations

import hashlib
from datetime import UTC, datetime
from typing import Any

from fastapi import Header, Request
from fastapi.responses import JSONResponse

from gpu_platform.application.artifact_registry import ArtifactAlreadyExistsError
from gpu_platform.application.calendar_reservations import ReservationConflictError
from gpu_platform.transport.enforcement import authenticate_actor_or_api_key

CRD_API_VERSION = "platform.keti-nlp.io/v1alpha1"
SUPPORTED_CRD_KINDS = frozenset({"GpuWorkspace", "GpuReservation", "ModelArtifact"})


class GitOpsOperatorReconciler:
    """Idempotent reconciler bridging declarative Kubernetes CRDs to durable Control Plane managers."""

    def __init__(
        self,
        *,
        workspace_mgr,
        calendar_mgr,
        artifact_registry,
    ) -> None:
        self._workspaces = workspace_mgr
        self._calendar = calendar_mgr
        self._artifacts = artifact_registry

    def reconcile_manifest(
        self, manifest: dict[str, Any], *, tenant_id: str, owner_id: str
    ) -> dict[str, Any]:
        api_version = str(manifest.get("apiVersion", "")).strip()
        kind = str(manifest.get("kind", "")).strip()
        meta = dict(manifest.get("metadata") or {})
        spec = dict(manifest.get("spec") or {})
        name = str(meta.get("name", "")).strip()
        generation = int(meta.get("generation", 1))
        now = datetime.now(UTC).isoformat()

        if api_version != CRD_API_VERSION or kind not in SUPPORTED_CRD_KINDS or not name:
            raise ValueError(
                f"Expected apiVersion='{CRD_API_VERSION}', kind in {sorted(SUPPORTED_CRD_KINDS)}, and metadata.name"
            )

        if kind == "GpuWorkspace":
            ws = self._workspaces.launch(
                tenant_id=tenant_id,
                project_id=str(spec.get("projectId", "default")),
                owner_id=owner_id,
                ide=str(spec.get("ide", "jupyterlab")),
                gpus=int(spec.get("gpus", 1)),
                image=spec.get("image"),
                idle_timeout_minutes=int(spec.get("idleTimeoutMinutes", 30)),
            )
            status = {
                "state": ws.state,
                "workspaceId": ws.id,
                "proxyUrl": ws.proxy_url,
                "observedGeneration": generation,
                "lastReconciledAt": now,
                "conditions": [
                    {"type": "Ready", "status": "True", "reason": "WorkspaceProvisioned"}
                ],
            }
            return {"kind": kind, "name": name, "reconciled": True, "status": status}

        if kind == "GpuReservation":
            try:
                rec, forecast = self._calendar.book(
                    tenant_id=tenant_id,
                    project_id=str(spec.get("projectId", "default")),
                    owner_id=owner_id,
                    title=str(spec["title"]),
                    gpu_sku=str(spec.get("gpuSku", "NVIDIA-H100-80GB")),
                    gpu_count=int(spec["gpuCount"]),
                    start_at=str(spec["startAt"]),
                    end_at=str(spec["endAt"]),
                )
                status = {
                    "state": rec.state,
                    "reservationId": rec.id,
                    "availableGpusAfter": forecast["available_gpus"],
                    "observedGeneration": generation,
                    "lastReconciledAt": now,
                    "conditions": [
                        {"type": "Booked", "status": "True", "reason": "CapacityConfirmed"}
                    ],
                }
                return {"kind": kind, "name": name, "reconciled": True, "status": status}
            except ReservationConflictError as exc:
                status = {
                    "state": "Conflict",
                    "observedGeneration": generation,
                    "lastReconciledAt": now,
                    "conditions": [
                        {
                            "type": "Booked",
                            "status": "False",
                            "reason": "ReservationConflict",
                            "message": str(exc),
                        }
                    ],
                }
                return {"kind": kind, "name": name, "reconciled": False, "status": status}

        # ModelArtifact
        try:
            art = self._artifacts.register(
                tenant_id=tenant_id,
                owner_id=owner_id,
                kind=str(spec.get("kind", "model")),
                name=str(spec["name"]),
                version=str(spec["version"]),
                source_uri=str(spec["sourceUri"]),
                sha256=str(spec["sha256"]),
                size_gib=float(spec.get("sizeGib", 0.0)),
            )
            art_id = art.id
            shared_path = art.shared_pvc_path
            dedup = art.deduplicated_from
        except ArtifactAlreadyExistsError:
            existing = self._artifacts.list_for_tenant(
                tenant_id, kind=str(spec.get("kind", "model")), name=str(spec["name"])
            )
            match = next(
                (e for e in existing if e.get("version") == str(spec["version"])),
                existing[0] if existing else {},
            )
            art_id = str(match.get("id", ""))
            shared_path = str(match.get("shared_pvc_path", ""))
            dedup = match.get("deduplicated_from")

        sync_nodes = [str(n) for n in (spec.get("syncNodes") or []) if str(n).strip()]
        if sync_nodes and art_id:
            self._artifacts.sync_to_nodes(art_id, tenant_id=tenant_id, nodes=sync_nodes)

        status = {
            "state": "Synced" if sync_nodes else "Registered",
            "artifactId": art_id,
            "sharedPvcPath": shared_path,
            "deduplicatedFrom": dedup,
            "syncedNodes": sync_nodes,
            "observedGeneration": generation,
            "lastReconciledAt": now,
            "conditions": [{"type": "Ready", "status": "True", "reason": "ArtifactReconciled"}],
        }
        return {"kind": kind, "name": name, "reconciled": True, "status": status}


def register_gitops_operator_routes(
    app,
    uow_factory,
    run,
    token_parser,
    *,
    reconciler: GitOpsOperatorReconciler | None = None,
) -> GitOpsOperatorReconciler:
    rec = (
        reconciler
        if reconciler is not None
        else GitOpsOperatorReconciler(
            workspace_mgr=app.state.workspace_manager,
            calendar_mgr=app.state.calendar_manager,
            artifact_registry=app.state.artifact_registry,
        )
    )
    app.state.gitops_reconciler = rec

    @app.post("/api/v1/gitops/reconcile", include_in_schema=False)
    async def reconcile_gitops_crds(
        request: Request, authorization: str | None = Header(default=None)
    ):
        credential = token_parser(authorization)
        key_store = getattr(app.state, "api_key_store", None)
        if credential.startswith("gp_sk_") and key_store is not None:
            tid, owner = authenticate_actor_or_api_key(
                uow_factory,
                run,
                token_parser,
                authorization,
                api_key_store=key_store,
                required_scope="ops:admin",
            )
        else:

            def _auth() -> tuple[str, str]:
                with uow_factory() as u:
                    actor = u.identity.authenticate(hashlib.sha256(credential.encode()).hexdigest())
                    return str(actor.tenant_id), str(actor.id)

            tid, owner = run(_auth)

        try:
            body = await request.json()
            manifests = (
                body.get("manifests") if isinstance(body, dict) and "manifests" in body else [body]
            )
            if not isinstance(manifests, list) or not manifests:
                raise ValueError("Provide a CRD manifest object or {'manifests': [...]}")
            results = [rec.reconcile_manifest(m, tenant_id=tid, owner_id=owner) for m in manifests]
        except (KeyError, ValueError, TypeError) as exc:
            return JSONResponse(
                {"error": {"code": "InvalidInput", "message": str(exc)}}, status_code=422
            )
        return JSONResponse(
            {
                "reconciled_count": sum(1 for r in results if r["reconciled"]),
                "total": len(results),
                "results": results,
            }
        )

    return rec
