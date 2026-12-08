"""Lightweight 1-line ecosystem integrations for LangChain/Agent apps and MLflow/W&B experiment telemetry."""

from __future__ import annotations

from typing import Any

from gpu_platform_client.sdk import GpuCloud


class GpuCloudLangChainAdapter:
    """Zero-dependency LangChain/Runnable-compatible chat wrapper targeting Kube GPU Cloud OpenAI Gateway."""

    def __init__(
        self,
        *,
        model: str,
        url: str | None = None,
        api_key: str | None = None,
        temperature: float = 0.0,
        use_cache: bool = True,
    ) -> None:
        self.model = model
        self.temperature = temperature
        self.use_cache = use_cache
        self._sdk = GpuCloud(url=url, api_key=api_key)

    def invoke(self, prompt: str, *, system: str | None = None) -> dict[str, Any]:
        messages: list[dict[str, str]] = []
        if system:
            messages.append({"role": "system", "content": system})
        messages.append({"role": "user", "content": prompt})
        resp = self._sdk._client.request(
            "POST",
            "/v1/chat/completions",
            json={
                "model": self.model,
                "messages": messages,
                "temperature": self.temperature,
                "use_cache": self.use_cache,
            },
        )
        content = ""
        choices = resp.get("choices") or []
        if choices:
            content = str((choices[0].get("message") or {}).get("content", ""))
        return {"content": content, "usage": resp.get("usage") or {}, "raw": resp}

    def close(self) -> None:
        self._sdk.close()


class GpuCloudExperimentTracker:
    """Drop-in MLflow/W&B-style metric & bottleneck reporter bridging training scripts to Kube GPU Cloud."""

    def __init__(
        self,
        *,
        workload_id: str,
        project_id: str = "default",
        url: str | None = None,
        api_key: str | None = None,
    ) -> None:
        self.workload_id = workload_id
        self.project_id = project_id
        self._sdk = GpuCloud(url=url, api_key=api_key)

    def log_step(
        self,
        *,
        step: int,
        loss: float,
        gpu_util_pct: float = 90.0,
        vram_used_mib: float = 40960.0,
        hourly_burn_microcredits: int = 100_000,
        log_line: str | None = None,
    ) -> dict[str, Any]:
        return self._sdk._client.request(
            "POST",
            "/api/v1/telemetry/ingest",
            json={
                "workload_id": self.workload_id,
                "project_id": self.project_id,
                "step": step,
                "loss": loss,
                "gpu_util_pct": gpu_util_pct,
                "vram_used_mib": vram_used_mib,
                "hourly_burn_microcredits": hourly_burn_microcredits,
                "log_line": log_line or f"step={step} loss={loss:.4f}",
            },
        )

    def diagnose(
        self,
        *,
        gpu_util_pct: float,
        vram_used_pct: float = 50.0,
        dataloader_time_pct: float = 0.0,
        nccl_wait_pct: float = 0.0,
    ) -> dict[str, Any]:
        return self._sdk._client.request(
            "POST",
            "/api/v1/telemetry/diagnose-bottleneck",
            json={
                "workload_id": self.workload_id,
                "gpu_util_pct": gpu_util_pct,
                "vram_used_pct": vram_used_pct,
                "dataloader_time_pct": dataloader_time_pct,
                "nccl_wait_pct": nccl_wait_pct,
            },
        )

    def close(self) -> None:
        self._sdk.close()
