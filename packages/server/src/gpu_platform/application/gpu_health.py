"""DCGM GPU Health / NVIDIA XID error detector and self-healing checkpoint evacuation coordinator."""

from __future__ import annotations

import hashlib
import re
import subprocess
from dataclasses import asdict, dataclass
from typing import Any
from uuid import UUID

from fastapi import Header, Request
from fastapi.responses import JSONResponse

from gpu_platform.application.preemption import preempt_for_capacity

# NVIDIA fatal/critical XID codes requiring immediate node isolation & workload evacuation
FATAL_XID_CODES: dict[int, str] = {
    31: "GPU memory page fault (MMU)",
    43: "GPU stopped processing / channel reset",
    48: "Double-bit ECC memory error (DBE)",
    63: "ECC page retirement or row remapping recording failure",
    64: "ECC page retirement or row remapping failure",
    74: "NVLink link error",
    79: "GPU has fallen off the bus",
    94: "Contained ECC error",
    95: "Uncontained ECC error",
}

THERMAL_EMERGENCY_C = 92.0
PROM_LINE_RE = re.compile(
    r"^([a-zA-Z0-9_:]+)\{([^}]*)\}\s+([-+]?[0-9]*\.?[0-9]+(?:[eE][-+]?[0-9]+)?)$"
)
LABEL_RE = re.compile(r'([a-zA-Z_][a-zA-Z0-9_]*)="([^"]*)"')


@dataclass(frozen=True)
class GpuHealthIssue:
    node: str
    gpu_uuid: str
    device: str
    severity: str
    code: str
    detail: str


def parse_dcgm_metrics(metrics_text: str) -> list[dict[str, Any]]:
    """Parse DCGM Exporter Prometheus text lines into structured per-GPU telemetry samples."""
    samples: list[dict[str, Any]] = []
    for raw in metrics_text.splitlines():
        line = raw.strip()
        if not line or line.startswith("#"):
            continue
        m = PROM_LINE_RE.match(line)
        if not m:
            continue
        metric_name, labels_str, val_str = m.groups()
        if not metric_name.startswith("DCGM_FI_"):
            continue
        labels = dict(LABEL_RE.findall(labels_str))
        samples.append(
            {
                "metric": metric_name,
                "value": float(val_str),
                "node": labels.get("Hostname")
                or labels.get("kubernetes_node")
                or labels.get("node")
                or "unknown",
                "gpu_uuid": labels.get("UUID") or labels.get("gpu_uuid") or "unknown",
                "device": labels.get("gpu") or labels.get("device") or "gpu-0",
            }
        )
    return samples


def evaluate_dcgm_health(
    metrics_text: str,
    *,
    thermal_emergency_c: float = THERMAL_EMERGENCY_C,
) -> dict[str, Any]:
    """Evaluate parsed DCGM metrics and classify healthy vs unhealthy nodes requiring cordon."""
    samples = parse_dcgm_metrics(metrics_text)
    nodes_seen: set[str] = set()
    issues: list[GpuHealthIssue] = []

    for s in samples:
        node = str(s["node"])
        nodes_seen.add(node)
        metric = str(s["metric"])
        val = float(s["value"])
        uuid = str(s["gpu_uuid"])
        dev = str(s["device"])

        if metric == "DCGM_FI_DEV_XID_ERRORS" and val > 0:
            code = int(val)
            desc = FATAL_XID_CODES.get(code)
            if desc is not None:
                issues.append(
                    GpuHealthIssue(
                        node=node,
                        gpu_uuid=uuid,
                        device=dev,
                        severity="critical",
                        code=f"XID_{code}",
                        detail=f"NVIDIA XID {code}: {desc}",
                    )
                )
        elif (
            metric in {"DCGM_FI_DEV_ECC_DBE_VOL_TOTAL", "DCGM_FI_DEV_ECC_DBE_AGG_TOTAL"} and val > 0
        ):
            issues.append(
                GpuHealthIssue(
                    node=node,
                    gpu_uuid=uuid,
                    device=dev,
                    severity="critical",
                    code="ECC_DBE",
                    detail=f"Uncorrectable double-bit ECC errors detected ({int(val)})",
                )
            )
        elif metric == "DCGM_FI_DEV_GPU_TEMP" and val >= thermal_emergency_c:
            issues.append(
                GpuHealthIssue(
                    node=node,
                    gpu_uuid=uuid,
                    device=dev,
                    severity="critical",
                    code="THERMAL_EMERGENCY",
                    detail=f"GPU temperature {val:.1f}C >= {thermal_emergency_c:.1f}C limit",
                )
            )

    unhealthy_nodes = sorted({i.node for i in issues if i.severity == "critical"})
    return {
        "healthy": len(unhealthy_nodes) == 0,
        "nodes_inspected": sorted(nodes_seen),
        "unhealthy_nodes": unhealthy_nodes,
        "cordon_recommended": len(unhealthy_nodes) > 0,
        "issues": [asdict(i) for i in issues],
    }


def cordon_kubernetes_node(
    node_name: str,
    *,
    reason: str,
    kubeconfig: str | None = None,
    kubectl_bin: str = "kubectl",
) -> bool:
    """Cordon a GPU node via Kubernetes API (zero SSH / zero sudo)."""
    cmd = [kubectl_bin]
    if kubeconfig:
        cmd.extend(["--kubeconfig", kubeconfig])
    cmd.extend(["cordon", node_name])
    res = subprocess.run(cmd, capture_output=True, text=True, timeout=15)
    if res.returncode != 0:
        return False
    taint_cmd = [kubectl_bin]
    if kubeconfig:
        taint_cmd.extend(["--kubeconfig", kubeconfig])
    taint_cmd.extend(
        [
            "taint",
            "nodes",
            node_name,
            f"gpu-platform.io/gpu-unhealthy={reason}:NoSchedule",
            "--overwrite",
        ]
    )
    subprocess.run(taint_cmd, capture_output=True, text=True, timeout=15)
    return True


def heal_unhealthy_nodes(
    uow_factory,
    runtime,
    *,
    tenant_id: UUID,
    metrics_text: str,
    cordon_fn=None,
    evacuate_gpus: int = 1,
    require_checkpoint: bool = True,
) -> dict[str, Any]:
    """Evaluate DCGM telemetry, cordon unhealthy nodes, and evacuate checkpointed workloads.

    Evacuated workloads are stopped via standard fenced `Scheduler.stop()`, preserving
    DRA release verification and returning a structured `resume_manifest` with verified
    checkpoint IDs & hashes for immediate rescheduling onto healthy GPU nodes.
    """
    verdict = evaluate_dcgm_health(metrics_text)
    if verdict["healthy"]:
        return {**verdict, "actions_taken": False, "cordoned_nodes": [], "resume_manifest": []}

    cordoned: list[str] = []
    for node in verdict["unhealthy_nodes"]:
        node_codes = [i["code"] for i in verdict["issues"] if i["node"] == node]
        reason = node_codes[0] if node_codes else "gpu_fault"
        ok = False
        if cordon_fn is not None:
            ok = bool(cordon_fn(node, reason))
        if ok:
            cordoned.append(node)

    evac = preempt_for_capacity(
        uow_factory,
        runtime,
        tenant_id=tenant_id,
        needed_gpus=max(1, evacuate_gpus),
        require_checkpoint=require_checkpoint,
        stop_reason="Cancelled",
        preemption_note=f"SelfHealEvacuate:{','.join(verdict['unhealthy_nodes'])}",
    )
    resume_manifest = [
        {
            "workload_id": w["workload_id"],
            "attempt_id": w["attempt_id"],
            "checkpoint_id": w["checkpoint_id"],
            "checkpoint_hash": w["checkpoint_hash"],
            "evacuated_from_nodes": verdict["unhealthy_nodes"],
            "resume_ready": w["resume_ready"],
        }
        for w in evac["preempted"]
    ]
    return {
        **verdict,
        "actions_taken": True,
        "cordoned_nodes": cordoned,
        "evacuated_gpus": evac["freed_gpus"],
        "resume_manifest": resume_manifest,
    }


def register_gpu_health_routes(app, uow_factory, run, token_parser) -> None:
    @app.post("/api/v1/gpu-health/evaluate", include_in_schema=False)
    async def evaluate_gpu_health_endpoint(
        request: Request,
        authorization: str | None = Header(default=None),
    ):
        """Operator-only DCGM XID/ECC/thermal health evaluation endpoint."""
        credential = token_parser(authorization)
        if (
            credential.startswith("gp_sk_")
            and getattr(app.state, "api_key_store", None) is not None
        ):
            rec = app.state.api_key_store.verify(credential, required_scope="ops:admin")
            if rec is None:
                return JSONResponse(
                    {"error": {"code": "Forbidden", "message": "ops:admin scope required"}},
                    status_code=403,
                )
        else:

            def _auth() -> None:
                with uow_factory() as u:
                    actor = u.identity.authenticate(hashlib.sha256(credential.encode()).hexdigest())
                    u.identity.require_admin(actor)

            run(_auth)
        try:
            body = await request.json()
        except Exception:
            return JSONResponse(
                {
                    "error": {
                        "code": "InvalidInput",
                        "message": "JSON body with metrics_text required.",
                    }
                },
                status_code=400,
            )
        metrics_text = str(body.get("metrics_text", ""))
        verdict = evaluate_dcgm_health(metrics_text)
        return JSONResponse(verdict)
