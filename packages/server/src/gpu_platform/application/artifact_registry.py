"""Shared Model & Dataset Artifact Registry with SHA-256 verification, deduplication, and node cache sync."""

from __future__ import annotations

import re
import threading
from dataclasses import asdict, dataclass
from datetime import UTC, datetime
from typing import Any
from uuid import uuid4

from fastapi import Header, Query, Request
from fastapi.responses import JSONResponse

from gpu_platform.application.state_store import MemoryStateStore, PlatformStateStore
from gpu_platform.transport.enforcement import authenticate_actor_or_api_key

_NS_ARTIFACTS = "v2_artifacts"
_SHA256_RE = re.compile(r"^[0-9a-fA-F]{64}$")
VALID_ARTIFACT_KINDS = frozenset({"model", "dataset"})
ALLOWED_URI_PREFIXES = ("hf://", "s3://", "gs://", "oci://", "https://", "pvc://")


@dataclass
class ArtifactRecord:
    id: str
    tenant_id: str
    owner_id: str
    kind: str  # model | dataset
    name: str
    version: str
    source_uri: str
    sha256: str
    size_gib: float
    license: str
    tags: list[str]
    shared_pvc_path: str
    deduplicated_from: str | None
    synced_nodes: list[str]
    created_at: str


class ArtifactAlreadyExistsError(Exception):
    pass


class ArtifactRegistry:
    """Durable, content-addressed shared Model & Dataset registry integrated with node model cache."""

    def __init__(
        self,
        *,
        state_store: PlatformStateStore | None = None,
        model_cache=None,
    ) -> None:
        self._lock = threading.Lock()
        self._store: PlatformStateStore = (
            state_store if state_store is not None else MemoryStateStore()
        )
        self._model_cache = model_cache

    @property
    def backend_name(self) -> str:
        return self._store.backend_name

    def register(
        self,
        *,
        tenant_id: str,
        owner_id: str,
        kind: str,
        name: str,
        version: str,
        source_uri: str,
        sha256: str,
        size_gib: float = 0.0,
        license_name: str = "apache-2.0",
        tags: list[str] | None = None,
    ) -> ArtifactRecord:
        clean_kind = kind.strip().lower()
        clean_name = name.strip()
        clean_ver = version.strip()
        clean_uri = source_uri.strip()
        clean_sha = sha256.strip().lower()
        if clean_kind not in VALID_ARTIFACT_KINDS:
            raise ValueError(
                f"Unsupported kind '{kind}'; expected one of {sorted(VALID_ARTIFACT_KINDS)}"
            )
        if not clean_name or not clean_ver:
            raise ValueError("name and version are required")
        if not clean_uri.startswith(ALLOWED_URI_PREFIXES):
            raise ValueError(f"source_uri must start with one of {ALLOWED_URI_PREFIXES}")
        if not _SHA256_RE.match(clean_sha):
            raise ValueError("sha256 must be a valid 64-character hex digest")
        if size_gib < 0:
            raise ValueError("size_gib must be non-negative")

        with self._lock:
            existing = self._store.list(_NS_ARTIFACTS, tenant_id=tenant_id)
            dedup_from: str | None = None
            shared_path = f"/mnt/gpu-platform-shared/{clean_kind}s/{clean_sha[:16]}"
            for item in existing:
                if (
                    item.get("kind") == clean_kind
                    and item.get("name") == clean_name
                    and item.get("version") == clean_ver
                ):
                    raise ArtifactAlreadyExistsError(
                        f"Artifact {clean_kind}/{clean_name}:{clean_ver} already exists"
                    )
                if item.get("sha256") == clean_sha and dedup_from is None:
                    dedup_from = str(item["id"])
                    shared_path = str(item.get("shared_pvc_path", shared_path))

            rec = ArtifactRecord(
                id=str(uuid4()),
                tenant_id=tenant_id,
                owner_id=owner_id,
                kind=clean_kind,
                name=clean_name,
                version=clean_ver,
                source_uri=clean_uri,
                sha256=clean_sha,
                size_gib=round(float(size_gib), 3),
                license=license_name.strip() or "unspecified",
                tags=sorted({t.strip() for t in (tags or []) if t.strip()}),
                shared_pvc_path=shared_path,
                deduplicated_from=dedup_from,
                synced_nodes=[],
                created_at=datetime.now(UTC).isoformat(),
            )
            self._store.put(_NS_ARTIFACTS, rec.id, asdict(rec), tenant_id=tenant_id)
            return rec

    def get(self, artifact_id: str, *, tenant_id: str) -> dict[str, Any] | None:
        raw = self._store.get(_NS_ARTIFACTS, artifact_id)
        if raw is None or str(raw.get("tenant_id")) != tenant_id:
            return None
        return raw

    def list_for_tenant(
        self,
        tenant_id: str,
        *,
        kind: str | None = None,
        tag: str | None = None,
        name: str | None = None,
    ) -> list[dict[str, Any]]:
        rows = self._store.list(_NS_ARTIFACTS, tenant_id=tenant_id)
        out: list[dict[str, Any]] = []
        for r in rows:
            if kind and str(r.get("kind")) != kind.lower():
                continue
            if tag and tag not in (r.get("tags") or []):
                continue
            if name and name.lower() not in str(r.get("name", "")).lower():
                continue
            out.append(r)
        return sorted(out, key=lambda x: str(x.get("created_at", "")), reverse=True)

    def sync_to_nodes(
        self, artifact_id: str, *, tenant_id: str, nodes: list[str]
    ) -> dict[str, Any]:
        clean_nodes = sorted({n.strip() for n in nodes if n and n.strip()})
        if not clean_nodes:
            raise ValueError("Non-empty nodes list is required")
        with self._lock:
            raw = self._store.get(_NS_ARTIFACTS, artifact_id)
            if raw is None or str(raw.get("tenant_id")) != tenant_id:
                raise KeyError("ArtifactNotFound")
            cache_entries: list[dict[str, Any]] = []
            if self._model_cache is not None:
                cache_entries = self._model_cache.warm(
                    model_uri=str(raw["source_uri"]),
                    nodes=clean_nodes,
                    artifact_sha256=str(raw["sha256"]),
                    size_gib=float(raw.get("size_gib", 0.0)),
                    mark_ready=True,
                )
            merged_nodes = sorted(set(raw.get("synced_nodes") or []) | set(clean_nodes))
            raw["synced_nodes"] = merged_nodes
            self._store.put(_NS_ARTIFACTS, artifact_id, raw, tenant_id=tenant_id)
            return {"artifact": raw, "cache_entries": cache_entries}

    def delete(self, artifact_id: str, *, tenant_id: str) -> bool:
        with self._lock:
            raw = self._store.get(_NS_ARTIFACTS, artifact_id)
            if raw is None or str(raw.get("tenant_id")) != tenant_id:
                return False
            return self._store.delete(_NS_ARTIFACTS, artifact_id)

    def total_count(self) -> int:
        return len(self._store.list(_NS_ARTIFACTS))


def register_artifact_registry_routes(
    app,
    uow_factory,
    run,
    token_parser,
    *,
    registry: ArtifactRegistry | None = None,
    state_store: PlatformStateStore | None = None,
    model_cache=None,
    metrics_registry=None,
) -> ArtifactRegistry:
    reg = (
        registry
        if registry is not None
        else ArtifactRegistry(
            state_store=state_store,
            model_cache=model_cache or getattr(app.state, "model_cache", None),
        )
    )
    app.state.artifact_registry = reg

    def _sync_metric() -> None:
        if metrics_registry is not None and hasattr(metrics_registry, "set_registered_artifacts"):
            metrics_registry.set_registered_artifacts(reg.total_count())

    _sync_metric()

    @app.post("/api/v1/artifacts", include_in_schema=False)
    async def register_artifact(request: Request, authorization: str | None = Header(default=None)):
        tid, owner = authenticate_actor_or_api_key(
            uow_factory,
            run,
            token_parser,
            authorization,
            api_key_store=getattr(app.state, "api_key_store", None),
            required_scope="artifacts:write",
        )
        try:
            body = await request.json()
            rec = reg.register(
                tenant_id=tid,
                owner_id=owner,
                kind=str(body.get("kind", "model")),
                name=str(body["name"]),
                version=str(body["version"]),
                source_uri=str(body["source_uri"]),
                sha256=str(body["sha256"]),
                size_gib=float(body.get("size_gib", 0.0)),
                license_name=str(body.get("license", "apache-2.0")),
                tags=[str(t) for t in (body.get("tags") or [])],
            )
        except ArtifactAlreadyExistsError as exc:
            return JSONResponse(
                {"error": {"code": "ArtifactAlreadyExists", "message": str(exc)}},
                status_code=409,
            )
        except (KeyError, ValueError, TypeError) as exc:
            return JSONResponse(
                {"error": {"code": "InvalidInput", "message": str(exc)}}, status_code=422
            )
        _sync_metric()
        return JSONResponse(asdict(rec), status_code=201)

    @app.get("/api/v1/artifacts", include_in_schema=False)
    def list_artifacts(
        kind: str | None = Query(default=None),
        tag: str | None = Query(default=None),
        name: str | None = Query(default=None),
        authorization: str | None = Header(default=None),
    ):
        tid, _owner = authenticate_actor_or_api_key(
            uow_factory,
            run,
            token_parser,
            authorization,
            api_key_store=getattr(app.state, "api_key_store", None),
            required_scope="artifacts:read",
        )
        return JSONResponse(
            {
                "items": reg.list_for_tenant(tid, kind=kind, tag=tag, name=name),
                "backend": reg.backend_name,
            }
        )

    @app.get("/api/v1/artifacts/{artifact_id}", include_in_schema=False)
    def get_artifact(artifact_id: str, authorization: str | None = Header(default=None)):
        tid, _owner = authenticate_actor_or_api_key(
            uow_factory,
            run,
            token_parser,
            authorization,
            api_key_store=getattr(app.state, "api_key_store", None),
            required_scope="artifacts:read",
        )
        item = reg.get(artifact_id, tenant_id=tid)
        if item is None:
            return JSONResponse(
                {"error": {"code": "NotFound", "message": "Artifact not found"}}, status_code=404
            )
        return JSONResponse(item)

    @app.post("/api/v1/artifacts/{artifact_id}/sync-nodes", include_in_schema=False)
    async def sync_artifact_nodes(
        artifact_id: str, request: Request, authorization: str | None = Header(default=None)
    ):
        tid, _owner = authenticate_actor_or_api_key(
            uow_factory,
            run,
            token_parser,
            authorization,
            api_key_store=getattr(app.state, "api_key_store", None),
            required_scope="artifacts:write",
        )
        try:
            body = await request.json()
            res = reg.sync_to_nodes(
                artifact_id, tenant_id=tid, nodes=[str(n) for n in (body.get("nodes") or [])]
            )
        except KeyError:
            return JSONResponse(
                {"error": {"code": "NotFound", "message": "Artifact not found"}}, status_code=404
            )
        except (ValueError, TypeError) as exc:
            return JSONResponse(
                {"error": {"code": "InvalidInput", "message": str(exc)}}, status_code=422
            )
        if metrics_registry is not None and reg._model_cache is not None:
            metrics_registry.set_cache_warm_models(reg._model_cache.status()["warm_model_count"])
        return JSONResponse(res)

    @app.delete("/api/v1/artifacts/{artifact_id}", include_in_schema=False)
    def delete_artifact(artifact_id: str, authorization: str | None = Header(default=None)):
        tid, _owner = authenticate_actor_or_api_key(
            uow_factory,
            run,
            token_parser,
            authorization,
            api_key_store=getattr(app.state, "api_key_store", None),
            required_scope="artifacts:write",
        )
        if not reg.delete(artifact_id, tenant_id=tid):
            return JSONResponse(
                {"error": {"code": "NotFound", "message": "Artifact not found"}}, status_code=404
            )
        _sync_metric()
        return JSONResponse({"deleted": True, "id": artifact_id})

    return reg
