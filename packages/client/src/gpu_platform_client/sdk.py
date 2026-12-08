"""High-level ergonomic Python SDK (`GpuCloud`) for Kube GPU Cloud v2.1+."""

from __future__ import annotations

import os
from typing import Any

from gpu_platform_client.client import Client


class GpuCloud:
    """5-line Python SDK wrapping Kube GPU Cloud's REST APIs with OIDC or Scoped API Key auth."""

    def __init__(
        self,
        url: str | None = None,
        api_key: str | None = None,
        *,
        timeout: float = 15.0,
        verify: Any = True,
    ) -> None:
        resolved_url = (url or os.environ.get("GPU_PLATFORM_URL", "http://127.0.0.1:8000")).rstrip(
            "/"
        )
        resolved_key = (api_key or os.environ.get("GPU_PLATFORM_API_KEY", "")).strip()
        self._client = Client(resolved_url, resolved_key, timeout=timeout, verify=verify)

    def close(self) -> None:
        self._client.close()

    def __enter__(self) -> GpuCloud:
        return self

    def __exit__(self, *exc) -> None:
        self.close()

    def version(self) -> dict[str, Any]:
        return self._client.request("GET", "/version")

    def slo(self) -> dict[str, Any]:
        return self._client.request("GET", "/api/v1/monitoring/slo")

    def blueprints(self) -> list[dict[str, Any]]:
        return list(self._client.request("GET", "/api/v1/blueprints").get("items") or [])

    def preview_blueprint(
        self, blueprint_id: str, *, gpus: int | None = None, hours: float | None = None
    ) -> dict[str, Any]:
        body: dict[str, Any] = {}
        if gpus is not None:
            body["gpus"] = gpus
        if hours is not None:
            body["duration_hours"] = hours
        return self._client.request("POST", f"/api/v1/blueprints/{blueprint_id}/preview", json=body)

    def book_calendar(
        self,
        *,
        title: str,
        gpu_count: int,
        start_at: str,
        end_at: str,
        gpu_sku: str = "NVIDIA-H100-80GB",
        project_id: str = "default",
    ) -> dict[str, Any]:
        return self._client.request(
            "POST",
            "/api/v1/reservations/calendar",
            json={
                "title": title,
                "gpu_count": gpu_count,
                "gpu_sku": gpu_sku,
                "start_at": start_at,
                "end_at": end_at,
                "project_id": project_id,
            },
        )

    def register_artifact(
        self,
        *,
        name: str,
        version: str,
        source_uri: str,
        sha256: str,
        kind: str = "model",
        size_gib: float = 0.0,
        tags: list[str] | None = None,
    ) -> dict[str, Any]:
        return self._client.request(
            "POST",
            "/api/v1/artifacts",
            json={
                "kind": kind,
                "name": name,
                "version": version,
                "source_uri": source_uri,
                "sha256": sha256,
                "size_gib": size_gib,
                "tags": tags or [],
            },
        )

    def sync_artifact(self, artifact_id: str, nodes: list[str]) -> dict[str, Any]:
        return self._client.request(
            "POST", f"/api/v1/artifacts/{artifact_id}/sync-nodes", json={"nodes": nodes}
        )

    def create_sweep(
        self,
        *,
        name: str,
        trials: list[dict[str, Any]],
        metric_name: str = "val_loss",
        goal: str = "minimize",
        gpus_per_trial: int = 1,
    ) -> dict[str, Any]:
        return self._client.request(
            "POST",
            "/api/v1/sweeps",
            json={
                "name": name,
                "trials": trials,
                "metric_name": metric_name,
                "goal": goal,
                "gpus_per_trial": gpus_per_trial,
            },
        )

    def render_network_policy(
        self,
        *,
        workload_id: str,
        namespace: str = "gpu-platform",
        allowed_egress_cidrs: list[str] | None = None,
        confidential_gpu: bool = False,
    ) -> dict[str, Any]:
        return self._client.request(
            "POST",
            "/api/v1/security/network-policy/render",
            json={
                "namespace": namespace,
                "workload_id": workload_id,
                "allowed_egress_cidrs": allowed_egress_cidrs or [],
                "confidential_gpu": confidential_gpu,
            },
        )

    def export_compliance_bundle(
        self, *, framework: str = "SOC2-Type2", hmac_secret: str = ""
    ) -> dict[str, Any]:
        return self._client.request(
            "POST",
            "/api/v1/compliance/bundle",
            json={"framework": framework, "hmac_secret": hmac_secret},
        )

    def carbon_report(
        self, workloads: list[dict[str, Any]], *, region: str = "kr-seoul"
    ) -> dict[str, Any]:
        return self._client.request(
            "POST",
            "/api/v1/finops/carbon-report",
            json={"workloads": workloads, "region": region},
        )

    def run_chaos_drill(self) -> dict[str, Any]:
        return self._client.request("POST", "/api/v1/ops/chaos/drill")
