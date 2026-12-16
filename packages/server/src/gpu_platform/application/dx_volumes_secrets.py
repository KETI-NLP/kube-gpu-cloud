"""v3.1.0 Commercial DX: Shared Volumes, Encrypted Secrets Vault, 1-Click Run/HF-Deploy & Failure Root-Cause Diagnoser."""

from __future__ import annotations

import base64
import fnmatch
import hashlib
import hmac
import json
import math
import os
import re
import secrets
import threading
from datetime import UTC, datetime, timedelta
from typing import Any
from uuid import uuid4

from fastapi import Header, Request
from fastapi.responses import JSONResponse

from gpu_platform.application.org_teams import authenticate_actor_or_api_key
from gpu_platform.application.state_store import MemoryStateStore, PlatformStateStore
from gpu_platform.transport.openai_gateway import ModelBackend

_NS_VOLUMES = "v3_1_shared_volumes"
_NS_SECRETS = "v3_1_secrets_vault"
_NS_QUICK_RUNS = "v3_1_quick_runs"
_NS_HF_DEPLOYS = "v3_1_hf_deployments"

_VALID_ACCESS_MODES = frozenset({"RWX", "ROX", "RWO"})
_VALID_VOLUME_TIERS = frozenset({"pvc_managed", "pvc_existing", "object_s3", "nfs"})
_K8S_NS_RE = re.compile(r"^[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?$")

_SKU_VRAM_GIB: dict[str, float] = {
    "NVIDIA-H200-141GB": 141.0,
    "NVIDIA-H100-80GB": 80.0,
    "NVIDIA-A100-80GB": 80.0,
    "NVIDIA-L40S-48GB": 48.0,
    "NVIDIA-RTX-4090-24GB": 24.0,
}

_QUANT_BYTES_PER_PARAM: dict[str, float] = {
    "bf16": 2.0,
    "fp16": 2.0,
    "fp8": 1.05,
    "awq": 0.58,
    "gptq": 0.58,
    "int4": 0.55,
}


def _derive_keystream(master_key: bytes, nonce: bytes, length: int) -> bytes:
    """Zero-dependency HKDF-CTR keystream using SHA-256."""
    out = bytearray()
    counter = 0
    while len(out) < length:
        block = hmac.new(master_key, nonce + counter.to_bytes(4, "big"), hashlib.sha256).digest()
        out.extend(block)
        counter += 1
    return bytes(out[:length])


def encrypt_secret_value(plaintext: str, master_key: bytes) -> dict[str, str]:
    """Authenticated stream encryption (XOR-HKDF + Encrypt-then-MAC HMAC-SHA256)."""
    nonce = secrets.token_bytes(16)
    raw = plaintext.encode("utf-8")
    stream = _derive_keystream(master_key, nonce, len(raw))
    ct = bytes(a ^ b for a, b in zip(raw, stream, strict=True))
    mac = hmac.new(master_key, b"mac|" + nonce + ct, hashlib.sha256).hexdigest()
    return {
        "alg": "hkdf-sha256-ctr+hmac-sha256",
        "nonce": base64.b64encode(nonce).decode("ascii"),
        "ciphertext": base64.b64encode(ct).decode("ascii"),
        "mac": mac,
    }


def decrypt_secret_value(envelope: dict[str, str], master_key: bytes) -> str:
    nonce = base64.b64decode(str(envelope["nonce"]))
    ct = base64.b64decode(str(envelope["ciphertext"]))
    expected_mac = hmac.new(master_key, b"mac|" + nonce + ct, hashlib.sha256).hexdigest()
    if not hmac.compare_digest(expected_mac, str(envelope.get("mac", ""))):
        raise ValueError("Secret MAC verification failed")
    stream = _derive_keystream(master_key, nonce, len(ct))
    raw = bytes(a ^ b for a, b in zip(ct, stream, strict=True))
    return raw.decode("utf-8")


def infer_params_b_from_hf_id(model_ref: str) -> float:
    """Infer parameter size in billions from a Hugging Face model ID like hf://Qwen/Qwen2.5-72B-Instruct."""
    cleaned = model_ref.replace("hf://", "").strip()
    m_moe = re.search(r"(\d+(?:\.\d+)?)x(\d+(?:\.\d+)?)b", cleaned, flags=re.IGNORECASE)
    if m_moe:
        return round(float(m_moe.group(1)) * float(m_moe.group(2)), 2)
    m = re.search(r"(\d+(?:\.\d+)?)b\b", cleaned, flags=re.IGNORECASE)
    if m:
        return round(float(m.group(1)), 2)
    return 8.0


def plan_hf_deployment(
    *,
    model_ref: str,
    params_b: float | None = None,
    gpu_sku: str = "NVIDIA-H100-80GB",
    quantization: str = "auto",
    max_model_len: int = 8192,
    engine: str = "vllm",
) -> dict[str, Any]:
    """Compute optimal quantization, tensor parallelism, VRAM budget, and vLLM/SGLang launch args for 1-click deploy."""
    clean_ref = model_ref.strip()
    hf_id = clean_ref[5:] if clean_ref.startswith("hf://") else clean_ref
    if not hf_id or "/" not in hf_id:
        raise ValueError("model_ref must look like 'hf://org/model-name' or 'org/model-name'")

    sku_vram = _SKU_VRAM_GIB.get(gpu_sku, 80.0)
    inferred_b = (
        float(params_b)
        if params_b is not None and params_b > 0
        else infer_params_b_from_hf_id(hf_id)
    )

    chosen_quant = quantization.lower().strip()
    if chosen_quant == "auto":
        if inferred_b * 2.0 * 1.25 <= sku_vram:
            chosen_quant = "bf16"
        elif inferred_b * 1.05 * 1.25 <= sku_vram * 4:
            chosen_quant = "fp8"
        else:
            chosen_quant = "awq"
    if chosen_quant not in _QUANT_BYTES_PER_PARAM:
        raise ValueError(
            f"Unsupported quantization '{chosen_quant}'; allowed: {sorted(_QUANT_BYTES_PER_PARAM)}"
        )

    bytes_per_param = _QUANT_BYTES_PER_PARAM[chosen_quant]
    weights_gib = inferred_b * bytes_per_param
    kv_overhead_gib = max(4.0, (max_model_len / 4096.0) * (inferred_b * 0.14))
    total_vram_gib = round(weights_gib + kv_overhead_gib + 3.0, 2)

    # Choose smallest power-of-2 TP (1, 2, 4, 8) that fits cleanly with 15% headroom
    tp = 1
    for cand in (1, 2, 4, 8, 16):
        if cand * sku_vram * 0.85 >= total_vram_gib:
            tp = cand
            break
    else:
        tp = max(1, int(math.ceil(total_vram_gib / max(1.0, sku_vram * 0.85))))

    served_model_id = hf_id.split("/")[-1].lower().replace("_", "-")
    eng = engine.lower().strip()
    if eng == "sglang":
        launch_args = [
            "python3",
            "-m",
            "sglang.launch_server",
            "--model-path",
            hf_id,
            "--tp",
            str(tp),
            "--context-length",
            str(max_model_len),
        ]
    else:
        eng = "vllm"
        launch_args = [
            "vllm",
            "serve",
            hf_id,
            "--served-model-name",
            served_model_id,
            "--tensor-parallel-size",
            str(tp),
            "--max-model-len",
            str(max_model_len),
            "--enable-prefix-caching",
        ]
        if chosen_quant in {"fp8", "awq", "gptq"}:
            launch_args.extend(["--quantization", chosen_quant])

    return {
        "hf_model_id": hf_id,
        "served_model_id": served_model_id,
        "inferred_params_b": inferred_b,
        "gpu_sku": gpu_sku,
        "sku_vram_gib": sku_vram,
        "quantization": chosen_quant,
        "tensor_parallel_size": tp,
        "required_gpus": tp,
        "estimated_vram_total_gib": total_vram_gib,
        "estimated_vram_per_gpu_gib": round(total_vram_gib / tp, 2),
        "engine": eng,
        "launch_args": launch_args,
    }


def diagnose_job_failure(
    *,
    job_id: str = "",
    exit_code: int | None = None,
    pod_events: list[str] | None = None,
    log_lines: list[str] | None = None,
) -> dict[str, Any]:
    """Root-cause analyzer for failed GPU workloads -> structured diagnosis + copy-paste fix command."""
    events_txt = "\n".join(str(e) for e in (pod_events or []))
    logs_txt = "\n".join(str(line) for line in (log_lines or []))
    combined = f"{events_txt}\n{logs_txt}"
    lower = combined.lower()

    findings: list[dict[str, Any]] = []

    if (
        "cuda out of memory" in lower
        or "torch.cuda.outofmemoryerror" in lower
        or "cublas_status_alloc_failed" in lower
    ):
        findings.append(
            {
                "category": "CUDAOutOfMemory",
                "severity": "critical",
                "confidence": 0.98,
                "summary": "GPU HBM(VRAM) 부족으로 학습/추론 프로세스가 종료되었습니다.",
                "recommended_actions": [
                    "micro_batch_size를 50% 줄이고 gradient_accumulation_steps를 2배로 늘리세요.",
                    "activation_checkpointing + ZeRO-3(또는 LoRA/FP8)를 활성화하세요.",
                    "gpuctl training plan-3d 로 최적 TP/PP/ZeRO 조합을 자동 계산하세요.",
                ],
                "fix_command": f"gpuctl run --clone {job_id or '<run_id>'} --env MICRO_BATCH_SIZE=1 --env GRAD_ACCUM=8",
            }
        )

    m_xid = re.search(r"xid(?:\s*\([^)]*\))?\s*[:=]?\s*(48|63|64|74|79|94|95)\b", lower)
    if m_xid:
        xid_num = m_xid.group(1)
        findings.append(
            {
                "category": "NvidiaXidHardwareFault",
                "severity": "critical",
                "confidence": 0.99,
                "summary": f"치명적 NVIDIA GPU 하드웨어 오류(XID {xid_num})가 감지되었습니다.",
                "recommended_actions": [
                    "해당 노드를 즉시 격리(Cordon/Taint)하고 마지막 완료 체크포인트에서 재개하세요.",
                    "POST /api/v1/actuation/dcgm-ingest 로 자동 Taint 패치를 생성할 수 있습니다.",
                ],
                "fix_command": f"gpuctl workload resume {job_id or '<workload_id>'}",
            }
        )

    if "nccl" in lower and any(
        tok in lower
        for tok in ("watchdog", "timeout", "unhandled system error", "socket", "infiniband")
    ):
        findings.append(
            {
                "category": "NCCLTimeoutOrFabricError",
                "severity": "high",
                "confidence": 0.95,
                "summary": "다중 GPU/노드 간 NCCL 집합 통신 타임아웃 또는 RDMA/InfiniBand 패브릭 오류가 발생했습니다.",
                "recommended_actions": [
                    "동일 NVLink/랙 토폴로지 Gang 배치를 강제하고 straggler 노드 여부를 번인 검증하세요.",
                    "임시 디버깅 시 NCCL_DEBUG=INFO 및 TORCH_NCCL_ASYNC_ERROR_HANDLING=1을 설정하세요.",
                ],
                "fix_command": "gpuctl cluster fleet && gpuctl scheduler explain <job_id>",
            }
        )

    if (
        "imagepullbackoff" in lower
        or "errimagepull" in lower
        or "gated repo" in lower
        or "401 unauthorized" in lower
        or "hf_token" in lower
    ):
        findings.append(
            {
                "category": "ImagePullOrAuthFailure",
                "severity": "high",
                "confidence": 0.94,
                "summary": "컨테이너 이미지 Pull 또는 Hugging Face Gated 모델 인증에 실패했습니다.",
                "recommended_actions": [
                    "이미지 공급망 정책에 따라 ':latest' 대신 '@sha256:...' 불변 다이제스트를 사용하세요.",
                    "Hugging Face Gated 모델인 경우 Secrets Vault에 HF_TOKEN을 안전하게 등록하세요.",
                ],
                "fix_command": "gpuctl secrets set HF_TOKEN --value <your_hf_token>",
            }
        )

    if (
        "loss=nan" in lower
        or "loss: nan" in lower
        or "grad norm is inf" in lower
        or "nan detected" in lower
    ):
        findings.append(
            {
                "category": "NaNLossDivergence",
                "severity": "high",
                "confidence": 0.92,
                "summary": "학습 손실(Loss)이 NaN/Inf로 발산했습니다.",
                "recommended_actions": [
                    "학습률(Learning Rate)을 0.5배로 낮추고 BF16 + Gradient Clipping(max_norm=1.0)을 적용하세요.",
                    "발산 직전 체크포인트에서 작업을 복제 재개하세요.",
                ],
                "fix_command": f"gpuctl run --clone {job_id or '<run_id>'} --env LR_SCALE=0.5 --env MAX_GRAD_NORM=1.0",
            }
        )

    if (exit_code == 137 or "oomkilled" in lower) and not any(
        f["category"] == "CUDAOutOfMemory" for f in findings
    ):
        findings.append(
            {
                "category": "ContainerOOMKilled",
                "severity": "high",
                "confidence": 0.93,
                "summary": "컨테이너 시스템 메모리(Host RAM) 한도 초과로 SIGKILL(Exit 137) 종료되었습니다.",
                "recommended_actions": [
                    "PyTorch DataLoader num_workers를 줄이거나 pin_memory=False로 전환하세요.",
                    "Pod CPU RAM 요청량을 늘려 재실행하세요.",
                ],
                "fix_command": f"gpuctl run --clone {job_id or '<run_id>'} --env DATALOADER_NUM_WORKERS=2",
            }
        )

    if not findings:
        findings.append(
            {
                "category": "ApplicationError",
                "severity": "medium",
                "confidence": 0.6,
                "summary": f"명확한 인프라 오류 패턴은 없으며 사용자 코드 예외로 종료되었습니다(exit_code={exit_code}).",
                "recommended_actions": [
                    "마지막 traceback 로그를 확인하고 gpuctl telemetry logs 로 전체 로그를 점검하세요."
                ],
                "fix_command": f"gpuctl telemetry logs {job_id or '<workload_id>'}",
            }
        )

    primary = findings[0]
    return {
        "job_id": job_id,
        "exit_code": exit_code,
        "primary_root_cause": primary["category"],
        "severity": primary["severity"],
        "confidence": primary["confidence"],
        "summary": primary["summary"],
        "fix_command": primary["fix_command"],
        "findings": findings,
        "analyzed_at": datetime.now(UTC).isoformat(),
    }


class VolumeManager:
    """v4.27.0 3-Tier Storage & Volume Orchestrator:
    - Tier 2 (`pvc_managed`): Provision real Kubernetes PVCs on registered clusters (`cluster_id`, `namespace`, `storage_class`).
    - Tier 2 (`pvc_existing`): Safely adopt existing Kubernetes PVCs (live verification, never deleted on unbind).
    - Tier 3 (`object_s3` / `nfs`): Multi-cluster Object Storage (S3/MinIO/GCS/R2) & NFS DataSources with Pod mount specs.
    - Provides `resolve_volume_mounts(...)` and `get_storage_usage(...)` for Scheduler & Guardrail quota enforcement.
    """

    def __init__(
        self,
        *,
        state_store: PlatformStateStore | None = None,
        k8s_executor: Any | None = None,
    ) -> None:
        self._lock = threading.Lock()
        self._store: PlatformStateStore = (
            state_store if state_store is not None else MemoryStateStore()
        )
        self._k8s_executor = k8s_executor

    def _call_cluster_k8s(
        self,
        *,
        tenant_id: str,
        cluster_id: str,
        method: str,
        path: str,
        payload: dict[str, Any] | None = None,
        cluster_registry: Any | None = None,
    ) -> tuple[int, dict[str, Any]]:
        if self._k8s_executor is not None:
            return self._k8s_executor(cluster_id, method, path, payload)
        if cluster_registry is not None and hasattr(cluster_registry, "k8s_request"):
            return cluster_registry.k8s_request(tenant_id, cluster_id, method, path, payload)
        raise RuntimeError(
            f"Live Kubernetes provisioning unavailable for cluster '{cluster_id}' (no cluster_registry configured)"
        )

    @staticmethod
    def _parse_capacity_gib(raw: Any, default_gib: int) -> int:
        s = str(raw or "").strip()
        if not s:
            return default_gib
        m = re.fullmatch(r"(\d+(?:\.\d+)?)\s*(Ki|Mi|Gi|Ti|K|M|G|T)?", s)
        if not m:
            return default_gib
        val = float(m.group(1))
        unit = m.group(2) or ""
        mult = {
            "Ti": 1024.0,
            "T": 931.32,
            "Gi": 1.0,
            "G": 0.93132,
            "Mi": 1.0 / 1024.0,
            "M": 1.0 / 1073.74,
            "Ki": 1.0 / (1024.0 * 1024.0),
            "K": 1.0 / (1024.0 * 1024.0),
            "": 1.0 / (1024.0**3),
        }.get(unit, 1.0)
        return max(1, int(round(val * mult)))

    def create_volume(
        self,
        *,
        tenant_id: str,
        owner: str,
        name: str,
        size_gib: int = 100,
        access_mode: str = "RWX",
        mount_path: str = "/mnt/shared",
        storage_class: str = "fast-nvme-rwx",
        ttl_days: int | None = None,
        tier: str = "pvc_managed",
        cluster_id: str = "in-cluster-local",
        namespace: str = "default",
        team_id: str = "default",
        existing_pvc_name: str | None = None,
        bucket_uri: str | None = None,
        endpoint_url: str | None = None,
        secret_name: str | None = None,
        nfs_server: str | None = None,
        nfs_path: str | None = None,
        provision_k8s: bool = False,
        cluster_registry: Any | None = None,
    ) -> dict[str, Any]:
        clean_name = name.strip().lower()
        if not clean_name or not re.match(r"^[a-z0-9][a-z0-9_-]{1,62}$", clean_name):
            raise ValueError("Volume name must be 2-63 chars of [a-z0-9_-]")
        clean_tier = tier.strip().lower() or "pvc_managed"
        if clean_tier not in _VALID_VOLUME_TIERS:
            raise ValueError(f"tier must be one of {sorted(_VALID_VOLUME_TIERS)}")
        mode = access_mode.upper().strip()
        if mode not in _VALID_ACCESS_MODES:
            raise ValueError(f"access_mode must be one of {sorted(_VALID_ACCESS_MODES)}")
        if size_gib < 1 or size_gib > 102400:
            raise ValueError("size_gib must be between 1 and 102400")
        clean_ns = (namespace or "default").strip().lower()
        if not _K8S_NS_RE.match(clean_ns):
            raise ValueError("namespace must be a valid DNS-1123 label (e.g. 'default')")
        clean_cid = (cluster_id or "").strip() or (
            "all" if clean_tier in {"object_s3", "nfs"} else "in-cluster-local"
        )
        clean_mount = mount_path.strip() or "/mnt/shared"
        if not clean_mount.startswith("/"):
            raise ValueError("mount_path must be an absolute path starting with '/'")

        if clean_tier == "pvc_existing":
            if not (existing_pvc_name or "").strip():
                raise ValueError("existing_pvc_name is required when tier='pvc_existing'")
        elif clean_tier == "object_s3":
            uri = (bucket_uri or "").strip()
            if not uri or not uri.startswith(("s3://", "gs://", "r2://")):
                raise ValueError(
                    "bucket_uri must start with 's3://', 'gs://', or 'r2://' for tier='object_s3'"
                )
        elif clean_tier == "nfs":
            if not (nfs_server or "").strip() or not (nfs_path or "").strip().startswith("/"):
                raise ValueError("nfs_server and absolute nfs_path are required for tier='nfs'")

        vol_id = f"vol_{uuid4().hex[:12]}"
        k8s_mode = {
            "RWX": "ReadWriteMany",
            "ROX": "ReadOnlyMany",
            "RWO": "ReadWriteOnce",
        }[mode]
        pvc_name = (
            (existing_pvc_name or "").strip()
            if clean_tier == "pvc_existing"
            else f"gp-vol-{clean_name.replace('_', '-')}"
        )
        clean_sc = (storage_class or "").strip() or "fast-nvme-rwx"
        if clean_tier == "pvc_managed":
            self.validate_storage_class_capabilities(
                tenant_id=tenant_id,
                cluster_id=clean_cid,
                storage_class=clean_sc,
                access_mode=mode,
                require_expansion=False,
                check_live=provision_k8s,
                cluster_registry=cluster_registry,
            )
        pvc_manifest: dict[str, Any] | None = None
        if clean_tier in {"pvc_managed", "pvc_existing"}:
            pvc_manifest = {
                "apiVersion": "v1",
                "kind": "PersistentVolumeClaim",
                "metadata": {
                    "name": pvc_name,
                    "namespace": clean_ns,
                    "labels": {
                        "gpu-platform.io/volume-id": vol_id,
                        "gpu-platform.io/managed-by": "kube-gpu-cloud",
                        "gpu-platform.io/team": (team_id or "default").strip(),
                    },
                },
                "spec": {
                    "accessModes": [k8s_mode],
                    "storageClassName": clean_sc,
                    "resources": {"requests": {"storage": f"{int(size_gib)}Gi"}},
                },
            }

        k8s_phase = "Ready" if clean_tier in {"object_s3", "nfs"} else "ManifestOnly"
        provisioned_live = False
        k8s_message = ""
        resolved_size = int(size_gib)

        if provision_k8s and clean_tier == "pvc_managed" and pvc_manifest is not None:
            status_code, body = self._call_cluster_k8s(
                tenant_id=tenant_id,
                cluster_id=clean_cid,
                method="POST",
                path=f"/api/v1/namespaces/{clean_ns}/persistentvolumeclaims",
                payload=pvc_manifest,
                cluster_registry=cluster_registry,
            )
            if status_code in (200, 201):
                provisioned_live = True
                k8s_phase = str((body.get("status") or {}).get("phase") or "Pending")
                k8s_message = f"Provisioned PVC '{pvc_name}' in namespace '{clean_ns}'"
            elif status_code == 409:
                raise ValueError(
                    f"PVC '{pvc_name}' already exists in namespace '{clean_ns}' on cluster '{clean_cid}'"
                )
            else:
                msg = str(body.get("message") or f"HTTP {status_code}")
                raise ValueError(f"K8s PVC provisioning failed ({status_code}): {msg}")
        elif provision_k8s and clean_tier == "pvc_existing":
            status_code, body = self._call_cluster_k8s(
                tenant_id=tenant_id,
                cluster_id=clean_cid,
                method="GET",
                path=f"/api/v1/namespaces/{clean_ns}/persistentvolumeclaims/{pvc_name}",
                cluster_registry=cluster_registry,
            )
            if status_code == 200:
                provisioned_live = True
                st = body.get("status") or {}
                sp = body.get("spec") or {}
                k8s_phase = str(st.get("phase") or "Bound")
                cap_raw = (st.get("capacity") or {}).get("storage") or (
                    (sp.get("resources") or {}).get("requests") or {}
                ).get("storage")
                resolved_size = self._parse_capacity_gib(cap_raw, int(size_gib))
                if sp.get("storageClassName"):
                    clean_sc = str(sp["storageClassName"])
                k8s_message = (
                    f"Verified existing PVC '{pvc_name}' ({k8s_phase}, {resolved_size} GiB)"
                )
            else:
                msg = str(body.get("message") or f"HTTP {status_code}")
                raise ValueError(
                    f"Existing PVC '{pvc_name}' not found in '{clean_ns}' ({status_code}): {msg}"
                )

        now = datetime.now(UTC)
        rec: dict[str, Any] = {
            "id": vol_id,
            "tenant_id": tenant_id,
            "team_id": (team_id or "default").strip(),
            "owner": owner,
            "name": clean_name,
            "tier": clean_tier,
            "cluster_id": clean_cid,
            "namespace": clean_ns,
            "size_gib": resolved_size,
            "access_mode": mode,
            "mount_path": clean_mount,
            "storage_class": clean_sc
            if clean_tier in {"pvc_managed", "pvc_existing"}
            else clean_tier,
            "k8s_pvc_name": pvc_name if clean_tier in {"pvc_managed", "pvc_existing"} else None,
            "k8s_phase": k8s_phase,
            "provisioned_live": provisioned_live,
            "k8s_message": k8s_message,
            "bucket_uri": (bucket_uri or "").strip() or None,
            "endpoint_url": (endpoint_url or "").strip() or None,
            "secret_name": (secret_name or "").strip() or None,
            "nfs_server": (nfs_server or "").strip() or None,
            "nfs_path": (nfs_path or "").strip() or None,
            "state": "Ready"
            if k8s_phase in {"Ready", "Bound", "ManifestOnly", "Pending"}
            else k8s_phase,
            "snapshots": [],
            "created_at": now.isoformat(),
            "expires_at": (now + timedelta(days=ttl_days)).isoformat() if ttl_days else None,
            "k8s_pvc_manifest": pvc_manifest,
        }
        with self._lock:
            self._store.put(_NS_VOLUMES, vol_id, rec, tenant_id=tenant_id)
        return rec

    def get_volume(self, tenant_id: str, volume_id_or_name: str) -> dict[str, Any] | None:
        direct = self._store.get(_NS_VOLUMES, volume_id_or_name)
        if direct is not None and direct.get("tenant_id") == tenant_id:
            return direct
        key_l = volume_id_or_name.strip().lower()
        for row in self._store.list(_NS_VOLUMES, tenant_id=tenant_id):
            if str(row.get("name", "")).lower() == key_l:
                return row
        return None

    def list_volumes(
        self, tenant_id: str, *, cluster_id: str | None = None
    ) -> list[dict[str, Any]]:
        rows = self._store.list(_NS_VOLUMES, tenant_id=tenant_id)
        if cluster_id and cluster_id.strip() not in {"", "all", "*"}:
            cid = cluster_id.strip()
            rows = [
                r for r in rows if str(r.get("cluster_id") or "in-cluster-local") in {cid, "all"}
            ]
        rows.sort(key=lambda r: str(r.get("created_at", "")), reverse=True)
        return rows

    def get_storage_usage(
        self,
        tenant_id: str,
        *,
        team_id: str | None = None,
        owner: str | None = None,
    ) -> dict[str, Any]:
        rows = self._store.list(_NS_VOLUMES, tenant_id=tenant_id)
        if team_id:
            rows = [r for r in rows if str(r.get("team_id") or "default") == team_id]
        if owner:
            rows = [r for r in rows if str(r.get("owner") or "") == owner]
        by_tier: dict[str, int] = {}
        by_cluster: dict[str, int] = {}
        persistent_gib = 0
        for r in rows:
            t = str(r.get("tier") or "pvc_managed")
            sz = int(r.get("size_gib") or 0)
            by_tier[t] = by_tier.get(t, 0) + sz
            cid = str(r.get("cluster_id") or "in-cluster-local")
            by_cluster[cid] = by_cluster.get(cid, 0) + sz
            if t in {"pvc_managed", "pvc_existing"}:
                persistent_gib += sz
        return {
            "volume_count": len(rows),
            "persistent_gib": persistent_gib,
            "total_catalog_gib": sum(by_tier.values()),
            "by_tier_gib": by_tier,
            "by_cluster_gib": by_cluster,
        }

    def sync_volume_status(
        self,
        *,
        tenant_id: str,
        volume_id: str,
        cluster_registry: Any | None = None,
    ) -> dict[str, Any]:
        rec = self._store.get(_NS_VOLUMES, volume_id)
        if rec is None or rec.get("tenant_id") != tenant_id:
            raise KeyError(f"Volume '{volume_id}' not found")
        tier = str(rec.get("tier") or "pvc_managed")
        if tier not in {"pvc_managed", "pvc_existing"}:
            return rec
        pvc_name = str(rec.get("k8s_pvc_name") or f"gp-vol-{rec['name']}")
        ns = str(rec.get("namespace") or "default")
        cid = str(rec.get("cluster_id") or "in-cluster-local")
        status_code, body = self._call_cluster_k8s(
            tenant_id=tenant_id,
            cluster_id=cid,
            method="GET",
            path=f"/api/v1/namespaces/{ns}/persistentvolumeclaims/{pvc_name}",
            cluster_registry=cluster_registry,
        )
        with self._lock:
            if status_code == 200:
                st = body.get("status") or {}
                rec["k8s_phase"] = str(st.get("phase") or "Bound")
                rec["provisioned_live"] = True
                cap_raw = (st.get("capacity") or {}).get("storage")
                if cap_raw:
                    rec["size_gib"] = self._parse_capacity_gib(cap_raw, int(rec["size_gib"]))
                rec["k8s_message"] = f"Live synced: PVC '{pvc_name}' is {rec['k8s_phase']}"
            elif status_code == 404:
                rec["k8s_phase"] = "NotFoundInCluster"
                rec["provisioned_live"] = False
                rec["k8s_message"] = f"PVC '{pvc_name}' not found in namespace '{ns}'"
            else:
                rec["k8s_message"] = f"Sync warning (HTTP {status_code}): {body.get('message', '')}"
            rec["last_synced_at"] = datetime.now(UTC).isoformat()
            self._store.put(_NS_VOLUMES, volume_id, rec, tenant_id=tenant_id)
        return rec

    def resolve_volume_mounts(
        self,
        *,
        tenant_id: str,
        mounts: list[Any],
        cluster_id: str | None = None,
        gpus: int = 1,
        active_jobs: list[dict[str, Any]] | None = None,
        multi_node: bool = False,
    ) -> dict[str, Any]:
        """Validate job volume mounts (incl. RWO Multi-Attach & cross-cluster safety) and render K8s Pod specs."""
        resolved: list[dict[str, Any]] = []
        k8s_volumes: list[dict[str, Any]] = []
        k8s_mounts: list[dict[str, Any]] = []
        k8s_inits: list[dict[str, Any]] = []
        seen_paths: set[str] = set()
        act_jobs = list(active_jobs or [])

        for idx, raw in enumerate(mounts):
            if isinstance(raw, str):
                parts = raw.split(":")
                vol_ref = parts[0].strip()
                mpath = parts[1].strip() if len(parts) >= 2 and parts[1].strip() else ""
                ro = len(parts) >= 3 and parts[2].strip().lower() in {"ro", "readonly", "true"}
            elif isinstance(raw, dict):
                vol_ref = str(
                    raw.get("volume_id") or raw.get("volume") or raw.get("name") or ""
                ).strip()
                mpath = str(raw.get("mount_path") or "").strip()
                ro = bool(raw.get("read_only", False))
            else:
                raise ValueError(f"Invalid volume mount spec at index {idx}")

            vol = self.get_volume(tenant_id, vol_ref)
            if vol is None:
                raise ValueError(f"Unknown volume '{vol_ref}'")

            v_cid = str(vol.get("cluster_id") or "in-cluster-local")
            if cluster_id and cluster_id not in {"", "all"} and v_cid not in {cluster_id, "all"}:
                raise ValueError(
                    f"Volume '{vol['name']}' belongs to cluster '{v_cid}', cannot mount on cluster '{cluster_id}'"
                )

            access = str(vol.get("access_mode") or "RWX").upper()
            if access == "ROX":
                ro = True
            # P1-4: RWO Multi-Node & Concurrent Write Multi-Attach Guard
            if access == "RWO" and not ro:
                if multi_node or int(gpus) > 8:
                    raise ValueError(
                        f"RWO volume '{vol['name']}' cannot be mounted read-write across multi-node workloads; "
                        f"use an RWX volume or mount read-only (':ro')."
                    )
                for aj in act_jobs:
                    if aj.get("state") not in {"Running", "Queued", "PausedByPreemption"}:
                        continue
                    for am in list(aj.get("volume_mounts") or []):
                        same_v = str(am.get("volume_id") or "") == str(vol["id"]) or str(
                            am.get("name") or ""
                        ) == str(vol["name"])
                        if same_v and not bool(am.get("read_only", False)):
                            raise ValueError(
                                f"RWO volume '{vol['name']}' is already mounted read-write by active job "
                                f"'{aj.get('id')}' (Multi-Attach conflict); mount read-only or wait for completion."
                            )

            target_path = mpath or str(vol.get("mount_path") or "/mnt/shared")
            if not target_path.startswith("/"):
                raise ValueError(f"mount_path '{target_path}' must start with '/'")
            if target_path in seen_paths:
                raise ValueError(f"Duplicate mount_path '{target_path}'")
            seen_paths.add(target_path)

            k8s_vol_name = f"gp-v-{idx}-{re.sub(r'[^a-z0-9-]', '-', str(vol['name']).lower())}"[
                :56
            ].strip("-")
            tier = str(vol.get("tier") or "pvc_managed")
            if tier in {"pvc_managed", "pvc_existing"}:
                pvc_name = str(vol.get("k8s_pvc_name") or f"gp-vol-{vol['name']}")
                k8s_volumes.append(
                    {
                        "name": k8s_vol_name,
                        "persistentVolumeClaim": {"claimName": pvc_name, "readOnly": ro},
                    }
                )
            elif tier == "nfs":
                k8s_volumes.append(
                    {
                        "name": k8s_vol_name,
                        "nfs": {
                            "server": str(vol.get("nfs_server") or ""),
                            "path": str(vol.get("nfs_path") or "/"),
                            "readOnly": ro,
                        },
                    }
                )
            elif tier == "object_s3":
                k8s_volumes.append(
                    {"name": k8s_vol_name, "emptyDir": {"sizeLimit": f"{int(vol['size_gib'])}Gi"}}
                )
                env_list: list[dict[str, Any]] = []
                env_from: list[dict[str, Any]] = []
                if vol.get("endpoint_url"):
                    env_list.append(
                        {"name": "RCLONE_CONFIG_S3_ENDPOINT", "value": str(vol["endpoint_url"])}
                    )
                if vol.get("secret_name"):
                    sec_ref = (
                        re.sub(r"[^a-z0-9-]", "-", str(vol["secret_name"]).strip().lower()).strip(
                            "-"
                        )[:63]
                        or "s3-creds"
                    )
                    env_from.append({"secretRef": {"name": sec_ref}})
                init_c: dict[str, Any] = {
                    "name": f"sync-{k8s_vol_name}"[:56],
                    "image": "rclone/rclone:1.68",
                    "args": ["copy", str(vol.get("bucket_uri") or ""), target_path],
                    "env": env_list,
                    "volumeMounts": [{"name": k8s_vol_name, "mountPath": target_path}],
                }
                if env_from:
                    init_c["envFrom"] = env_from
                k8s_inits.append(init_c)
            k8s_mounts.append({"name": k8s_vol_name, "mountPath": target_path, "readOnly": ro})
            resolved.append(
                {
                    "volume_id": vol["id"],
                    "name": vol["name"],
                    "tier": tier,
                    "cluster_id": v_cid,
                    "mount_path": target_path,
                    "read_only": ro,
                    "access_mode": access,
                    "size_gib": int(vol["size_gib"]),
                }
            )

        return {
            "resolved_mounts": resolved,
            "k8s_pod_volumes": k8s_volumes,
            "k8s_volume_mounts": k8s_mounts,
            "k8s_init_containers": k8s_inits,
        }

    def find_active_jobs_using_volume(
        self,
        *,
        volume: dict[str, Any],
        active_jobs: list[dict[str, Any]] | None = None,
    ) -> list[str]:
        vid = str(volume.get("id") or "")
        vname = str(volume.get("name") or "")
        in_use: list[str] = []
        for j in list(active_jobs or []):
            if j.get("state") not in {"Running", "Queued", "PausedByPreemption"}:
                continue
            for m in list(j.get("volume_mounts") or []):
                if str(m.get("volume_id") or "") == vid or str(m.get("name") or "") == vname:
                    in_use.append(str(j.get("id") or ""))
                    break
        return in_use

    def resize_volume(
        self,
        *,
        tenant_id: str,
        volume_id: str,
        new_size_gib: int,
        apply_k8s: bool = False,
        cluster_registry: Any | None = None,
    ) -> dict[str, Any]:
        """Online PVC expansion (Kubernetes PVCs expand only; updates K8s PVC spec when apply_k8s=True)."""
        rec = self._store.get(_NS_VOLUMES, volume_id)
        if rec is None or rec.get("tenant_id") != tenant_id:
            raise KeyError(f"Volume '{volume_id}' not found")
        cur_size = int(rec.get("size_gib") or 0)
        target = int(new_size_gib)
        if target <= cur_size:
            raise ValueError(
                f"new_size_gib ({target}) must be strictly greater than current size ({cur_size} GiB)"
            )
        if target > 102400:
            raise ValueError("new_size_gib must be <= 102400")

        k8s_patched = False
        tier = str(rec.get("tier") or "pvc_managed")
        if (
            apply_k8s
            and tier in {"pvc_managed", "pvc_existing"}
            and bool(rec.get("provisioned_live"))
        ):
            sc_name = str(rec.get("storage_class") or "")
            if sc_name:
                self.validate_storage_class_capabilities(
                    tenant_id=tenant_id,
                    cluster_id=str(rec.get("cluster_id") or "in-cluster-local"),
                    storage_class=sc_name,
                    access_mode=None,
                    require_expansion=True,
                    check_live=True,
                    cluster_registry=cluster_registry,
                )
            pvc_name = str(rec.get("k8s_pvc_name") or f"gp-vol-{rec['name']}")
            ns = str(rec.get("namespace") or "default")
            cid = str(rec.get("cluster_id") or "in-cluster-local")
            sc, body = self._call_cluster_k8s(
                tenant_id=tenant_id,
                cluster_id=cid,
                method="PATCH",
                path=f"/api/v1/namespaces/{ns}/persistentvolumeclaims/{pvc_name}",
                payload={"spec": {"resources": {"requests": {"storage": f"{target}Gi"}}}},
                cluster_registry=cluster_registry,
            )
            if sc not in (200, 201):
                raise ValueError(f"K8s PVC resize failed ({sc}): {body.get('message', '')}")
            k8s_patched = True

        with self._lock:
            rec["size_gib"] = target
            rec["resized_at"] = datetime.now(UTC).isoformat()
            mf = rec.get("k8s_pvc_manifest")
            if isinstance(mf, dict):
                spec = mf.setdefault("spec", {})
                res_obj = spec.setdefault("resources", {})
                req_obj = res_obj.setdefault("requests", {})
                req_obj["storage"] = f"{target}Gi"
            rec["k8s_message"] = (
                f"Expanded live PVC to {target} GiB"
                if k8s_patched
                else f"Updated volume size to {target} GiB"
            )
            self._store.put(_NS_VOLUMES, volume_id, rec, tenant_id=tenant_id)
        return {**rec, "previous_size_gib": cur_size, "k8s_patched": k8s_patched}

    def gc_expired_volumes(
        self,
        *,
        tenant_id: str,
        dry_run: bool = True,
        delete_k8s_pvc: bool = False,
        active_jobs: list[dict[str, Any]] | None = None,
        cluster_registry: Any | None = None,
        now_dt: datetime | None = None,
    ) -> dict[str, Any]:
        """Find and optionally prune TTL-expired volumes while protecting any volume still mounted by active jobs."""
        now = now_dt if now_dt is not None else datetime.now(UTC)
        expired: list[dict[str, Any]] = []
        skipped_in_use: list[dict[str, Any]] = []
        deleted_ids: list[str] = []
        reclaimed_gib = 0

        for v in self.list_volumes(tenant_id):
            exp_raw = v.get("expires_at")
            if not exp_raw:
                continue
            try:
                exp_dt = datetime.fromisoformat(str(exp_raw).replace("Z", "+00:00"))
            except ValueError:
                continue
            if exp_dt > now:
                continue
            using_jobs = self.find_active_jobs_using_volume(volume=v, active_jobs=active_jobs)
            if using_jobs:
                skipped_in_use.append(
                    {"volume_id": v["id"], "name": v["name"], "active_job_ids": using_jobs}
                )
                continue
            expired.append(
                {
                    "volume_id": v["id"],
                    "name": v["name"],
                    "tier": v.get("tier"),
                    "size_gib": int(v.get("size_gib") or 0),
                    "expires_at": exp_raw,
                }
            )
            if not dry_run:
                res = self.delete_volume(
                    tenant_id=tenant_id,
                    volume_id=str(v["id"]),
                    delete_k8s_pvc=delete_k8s_pvc,
                    cluster_registry=cluster_registry,
                )
                if res is not None:
                    deleted_ids.append(str(v["id"]))
                    reclaimed_gib += int(v.get("size_gib") or 0)
            else:
                reclaimed_gib += int(v.get("size_gib") or 0)

        return {
            "dry_run": bool(dry_run),
            "expired_count": len(expired),
            "expired_volumes": expired,
            "deleted_ids": deleted_ids,
            "reclaimable_or_reclaimed_gib": reclaimed_gib,
            "skipped_in_use": skipped_in_use,
        }

    _RWO_ONLY_SC_OR_PROVISIONERS = frozenset(
        {
            "local-path",
            "hostpath",
            "standard-rwo",
            "gp2",
            "gp3",
            "ebs-sc",
            "rancher.io/local-path",
            "kubernetes.io/no-provisioner",
            "ebs.csi.aws.com",
            "pd.csi.storage.gke.io",
            "disk.csi.azure.com",
        }
    )

    def validate_storage_class_capabilities(
        self,
        *,
        tenant_id: str,
        cluster_id: str,
        storage_class: str,
        access_mode: str | None = None,
        require_expansion: bool = False,
        check_live: bool = False,
        cluster_registry: Any | None = None,
    ) -> dict[str, Any]:
        """Pre-flight validate StorageClass RWX compatibility and allowVolumeExpansion (v4.30.0)."""
        sc = (storage_class or "").strip()
        sc_low = sc.lower()
        mode = (access_mode or "").upper().strip()
        if mode == "RWX" and sc_low in self._RWO_ONLY_SC_OR_PROVISIONERS:
            raise ValueError(
                f"StorageClass '{sc}' only supports ReadWriteOnce (RWO), not RWX; "
                f"choose an RWX-capable StorageClass (e.g. 'longhorn', NFS, EFS) or set access_mode='RWO'."
            )
        info: dict[str, Any] = {"storage_class": sc, "live_checked": False}
        if check_live and sc and (self._k8s_executor is not None or cluster_registry is not None):
            try:
                status_code, body = self._call_cluster_k8s(
                    tenant_id=tenant_id,
                    cluster_id=cluster_id,
                    method="GET",
                    path=f"/apis/storage.k8s.io/v1/storageclasses/{sc}",
                    cluster_registry=cluster_registry,
                )
            except Exception:
                return info
            if status_code == 200 and isinstance(body, dict) and body.get("kind") == "StorageClass":
                info["live_checked"] = True
                prov = str(body.get("provisioner") or "").strip().lower()
                allow_exp = body.get("allowVolumeExpansion")
                info["provisioner"] = prov
                info["allow_volume_expansion"] = allow_exp
                if mode == "RWX" and prov in self._RWO_ONLY_SC_OR_PROVISIONERS:
                    raise ValueError(
                        f"StorageClass '{sc}' (provisioner '{prov}') only supports RWO, not RWX; "
                        f"switch to an RWX-capable StorageClass or set access_mode='RWO'."
                    )
                if require_expansion and allow_exp is False:
                    raise ValueError(
                        f"StorageClass '{sc}' has allowVolumeExpansion=false; online PVC resize is not supported."
                    )
        return info

    def sync_s3_secret_to_k8s(
        self,
        *,
        tenant_id: str,
        volume_id: str,
        cluster_id: str,
        namespace: str = "default",
        secrets_vault: SecretsVaultManager | None = None,
        cluster_registry: Any | None = None,
        dry_run: bool = False,
    ) -> dict[str, Any]:
        """Push an object_s3 volume's vault credentials to a cluster K8s Opaque Secret for envFrom.secretRef (v4.30.0)."""
        rec = self._store.get(_NS_VOLUMES, volume_id)
        if rec is None or rec.get("tenant_id") != tenant_id:
            raise KeyError(f"Volume '{volume_id}' not found")
        if str(rec.get("tier") or "") != "object_s3":
            raise ValueError("sync_s3_secret_to_k8s is only supported for tier='object_s3' volumes")
        raw_sec_name = str(rec.get("secret_name") or "").strip()
        if not raw_sec_name:
            raise ValueError(f"Volume '{rec['name']}' has no secret_name configured")
        clean_ns = (namespace or "default").strip().lower()
        if not _K8S_NS_RE.match(clean_ns):
            raise ValueError("namespace must be a valid DNS-1123 label")
        k8s_sec_name = (
            re.sub(r"[^a-z0-9-]", "-", raw_sec_name.lower()).strip("-")[:63] or "s3-creds"
        )

        string_data: dict[str, str] = {
            "RCLONE_CONFIG_S3_TYPE": "s3",
            "RCLONE_CONFIG_S3_PROVIDER": "Other",
        }
        if rec.get("endpoint_url"):
            string_data["RCLONE_CONFIG_S3_ENDPOINT"] = str(rec["endpoint_url"])
            string_data["AWS_ENDPOINT_URL"] = str(rec["endpoint_url"])

        if secrets_vault is not None:
            plain = secrets_vault.get_decrypted_secret(tenant_id, raw_sec_name)
            if plain is None:
                raise ValueError(
                    f"Vault secret '{raw_sec_name.upper()}' not found; store credentials in Secrets Vault first."
                )
            parsed_dict: dict[str, str] | None = None
            try:
                loaded = json.loads(plain)
                if isinstance(loaded, dict):
                    parsed_dict = {
                        str(k).strip(): str(v) for k, v in loaded.items() if str(k).strip()
                    }
            except Exception:
                parsed_dict = None
            if parsed_dict is not None:
                string_data.update(parsed_dict)
            elif "=" in plain:
                for line in plain.splitlines():
                    ln = line.strip()
                    if not ln or ln.startswith("#") or "=" not in ln:
                        continue
                    k, v = ln.split("=", 1)
                    if k.strip():
                        string_data[k.strip()] = v.strip()
            else:
                string_data[raw_sec_name.upper()] = plain

            # Mirror standard AWS keys to RCLONE_CONFIG_S3_* for zero-config rclone initContainer sync
            if string_data.get("AWS_ACCESS_KEY_ID") and not string_data.get(
                "RCLONE_CONFIG_S3_ACCESS_KEY_ID"
            ):
                string_data["RCLONE_CONFIG_S3_ACCESS_KEY_ID"] = string_data["AWS_ACCESS_KEY_ID"]
            if string_data.get("AWS_SECRET_ACCESS_KEY") and not string_data.get(
                "RCLONE_CONFIG_S3_SECRET_ACCESS_KEY"
            ):
                string_data["RCLONE_CONFIG_S3_SECRET_ACCESS_KEY"] = string_data[
                    "AWS_SECRET_ACCESS_KEY"
                ]

        secret_manifest = {
            "apiVersion": "v1",
            "kind": "Secret",
            "type": "Opaque",
            "metadata": {
                "name": k8s_sec_name,
                "namespace": clean_ns,
                "labels": {
                    "gpu-platform.io/managed-by": "kube-gpu-cloud",
                    "gpu-platform.io/volume-id": str(rec["id"]),
                },
            },
            "stringData": string_data,
        }
        redacted_manifest = {
            **secret_manifest,
            "stringData": {k: "[REDACTED]" for k in sorted(string_data.keys())},
        }
        if dry_run:
            return {
                "synced": False,
                "dry_run": True,
                "cluster_id": cluster_id,
                "namespace": clean_ns,
                "k8s_secret_name": k8s_sec_name,
                "keys": sorted(string_data.keys()),
                "manifest_preview": redacted_manifest,
            }

        sc, body = self._call_cluster_k8s(
            tenant_id=tenant_id,
            cluster_id=cluster_id,
            method="POST",
            path=f"/api/v1/namespaces/{clean_ns}/secrets",
            payload=secret_manifest,
            cluster_registry=cluster_registry,
        )
        action = "created"
        if sc == 409:
            sc, body = self._call_cluster_k8s(
                tenant_id=tenant_id,
                cluster_id=cluster_id,
                method="PUT",
                path=f"/api/v1/namespaces/{clean_ns}/secrets/{k8s_sec_name}",
                payload=secret_manifest,
                cluster_registry=cluster_registry,
            )
            action = "updated"
        if sc not in (200, 201):
            raise ValueError(f"K8s Secret sync failed ({sc}): {body.get('message', '')}")

        synced_at = datetime.now(UTC).isoformat()
        with self._lock:
            entries: list[dict[str, Any]] = [
                e
                for e in list(rec.get("synced_k8s_secrets") or [])
                if not (e.get("cluster_id") == cluster_id and e.get("namespace") == clean_ns)
            ]
            entries.append(
                {
                    "cluster_id": cluster_id,
                    "namespace": clean_ns,
                    "k8s_secret_name": k8s_sec_name,
                    "keys": sorted(string_data.keys()),
                    "synced_at": synced_at,
                }
            )
            rec["synced_k8s_secrets"] = entries
            self._store.put(_NS_VOLUMES, volume_id, rec, tenant_id=tenant_id)
        return {
            "synced": True,
            "action": action,
            "cluster_id": cluster_id,
            "namespace": clean_ns,
            "k8s_secret_name": k8s_sec_name,
            "keys": sorted(string_data.keys()),
            "synced_at": synced_at,
        }

    def snapshot_volume(
        self,
        *,
        tenant_id: str,
        volume_id: str,
        label: str = "",
        create_k8s_snapshot: bool = False,
        snapshot_class: str = "",
        cluster_registry: Any | None = None,
    ) -> dict[str, Any]:
        """Create a volume snapshot record + CSI VolumeSnapshot manifest (and optionally live K8s VolumeSnapshot)."""
        rec = self._store.get(_NS_VOLUMES, volume_id)
        if rec is None or rec.get("tenant_id") != tenant_id:
            raise KeyError(f"Volume '{volume_id}' not found")
        snap_id = f"snap_{uuid4().hex[:10]}"
        clean_label = label.strip() or f"snap-{len(rec.get('snapshots', [])) + 1}"
        k8s_snap_name = re.sub(r"[^a-z0-9-]", "-", f"gp-{snap_id}".lower())[:63]
        tier = str(rec.get("tier") or "pvc_managed")
        ns = str(rec.get("namespace") or "default")
        pvc_name = str(rec.get("k8s_pvc_name") or f"gp-vol-{rec['name']}")
        cid = str(rec.get("cluster_id") or "in-cluster-local")

        csi_manifest: dict[str, Any] | None = None
        if tier in {"pvc_managed", "pvc_existing"}:
            spec_obj: dict[str, Any] = {"source": {"persistentVolumeClaimName": pvc_name}}
            if snapshot_class.strip():
                spec_obj["volumeSnapshotClassName"] = snapshot_class.strip()
            csi_manifest = {
                "apiVersion": "snapshot.storage.k8s.io/v1",
                "kind": "VolumeSnapshot",
                "metadata": {
                    "name": k8s_snap_name,
                    "namespace": ns,
                    "labels": {
                        "gpu-platform.io/volume-id": str(rec["id"]),
                        "gpu-platform.io/snapshot-id": snap_id,
                        "gpu-platform.io/managed-by": "kube-gpu-cloud",
                    },
                },
                "spec": spec_obj,
            }

        k8s_created = False
        k8s_status = "ManifestOnly" if csi_manifest is not None else "CatalogOnly"
        if create_k8s_snapshot and csi_manifest is not None:
            sc, body = self._call_cluster_k8s(
                tenant_id=tenant_id,
                cluster_id=cid,
                method="POST",
                path=f"/apis/snapshot.storage.k8s.io/v1/namespaces/{ns}/volumesnapshots",
                payload=csi_manifest,
                cluster_registry=cluster_registry,
            )
            if sc not in (200, 201):
                raise ValueError(
                    f"K8s CSI VolumeSnapshot creation failed ({sc}): {body.get('message', '')}"
                )
            k8s_created = True
            st_obj = body.get("status") if isinstance(body, dict) else {}
            k8s_status = (
                "ReadyToUse"
                if (isinstance(st_obj, dict) and st_obj.get("readyToUse"))
                else "Creating"
            )

        with self._lock:
            snap = {
                "snapshot_id": snap_id,
                "label": clean_label,
                "size_gib": int(rec["size_gib"]),
                "k8s_snapshot_name": k8s_snap_name if csi_manifest is not None else None,
                "snapshot_class": snapshot_class.strip() or None,
                "k8s_created": k8s_created,
                "k8s_status": k8s_status,
                "k8s_manifest": csi_manifest,
                "created_at": datetime.now(UTC).isoformat(),
            }
            snaps: list[dict[str, Any]] = list(rec.get("snapshots") or [])
            snaps.append(snap)
            rec["snapshots"] = snaps
            self._store.put(_NS_VOLUMES, volume_id, rec, tenant_id=tenant_id)
            return snap

    def restore_from_snapshot(
        self,
        *,
        tenant_id: str,
        owner: str,
        source_volume_id: str,
        snapshot_id: str,
        new_name: str,
        size_gib: int | None = None,
        access_mode: str | None = None,
        mount_path: str | None = None,
        provision_k8s: bool = False,
        cluster_registry: Any | None = None,
    ) -> dict[str, Any]:
        """Restore a CSI VolumeSnapshot into a new managed PVC volume with spec.dataSource (v4.30.0)."""
        src = self._store.get(_NS_VOLUMES, source_volume_id)
        if src is None or src.get("tenant_id") != tenant_id:
            raise KeyError(f"Source volume '{source_volume_id}' not found")
        snap = next(
            (
                s
                for s in list(src.get("snapshots") or [])
                if str(s.get("snapshot_id") or "") == snapshot_id
            ),
            None,
        )
        if snap is None:
            raise KeyError(f"Snapshot '{snapshot_id}' not found on volume '{source_volume_id}'")
        min_size = int(snap.get("size_gib") or src.get("size_gib") or 1)
        req_size = int(size_gib) if size_gib is not None else min_size
        if req_size < min_size:
            raise ValueError(
                f"Restored volume size ({req_size} GiB) must be >= snapshot size ({min_size} GiB)"
            )

        k8s_snap_name = str(
            snap.get("k8s_snapshot_name") or re.sub(r"[^a-z0-9-]", "-", f"gp-{snapshot_id}".lower())
        )
        new_rec = self.create_volume(
            tenant_id=tenant_id,
            owner=owner,
            name=new_name,
            size_gib=req_size,
            access_mode=access_mode or str(src.get("access_mode") or "RWX"),
            mount_path=mount_path or str(src.get("mount_path") or "/mnt/shared"),
            storage_class=str(src.get("storage_class") or "longhorn"),
            tier="pvc_managed",
            cluster_id=str(src.get("cluster_id") or "in-cluster-local"),
            namespace=str(src.get("namespace") or "default"),
            team_id=str(src.get("team_id") or "default"),
            provision_k8s=False,
            cluster_registry=cluster_registry,
        )
        data_source = {
            "apiGroup": "snapshot.storage.k8s.io",
            "kind": "VolumeSnapshot",
            "name": k8s_snap_name,
        }
        mf = new_rec.get("k8s_pvc_manifest")
        if isinstance(mf, dict):
            mf.setdefault("spec", {})["dataSource"] = data_source
        new_rec["restored_from"] = {
            "source_volume_id": source_volume_id,
            "snapshot_id": snapshot_id,
            "k8s_snapshot_name": k8s_snap_name,
        }
        if provision_k8s and isinstance(mf, dict):
            ns = str(new_rec["namespace"])
            cid = str(new_rec["cluster_id"])
            sc, body = self._call_cluster_k8s(
                tenant_id=tenant_id,
                cluster_id=cid,
                method="POST",
                path=f"/api/v1/namespaces/{ns}/persistentvolumeclaims",
                payload=mf,
                cluster_registry=cluster_registry,
            )
            if sc not in (200, 201):
                with self._lock:
                    self._store.delete(_NS_VOLUMES, str(new_rec["id"]))
                raise ValueError(
                    f"K8s snapshot restore PVC creation failed ({sc}): {body.get('message', '')}"
                )
            new_rec["provisioned_live"] = True
            new_rec["k8s_phase"] = str((body.get("status") or {}).get("phase") or "Pending")
            new_rec["k8s_message"] = (
                f"Restoring PVC '{new_rec['k8s_pvc_name']}' from VolumeSnapshot '{k8s_snap_name}'"
            )
        with self._lock:
            self._store.put(_NS_VOLUMES, str(new_rec["id"]), new_rec, tenant_id=tenant_id)
        return new_rec

    def delete_volume(
        self,
        *,
        tenant_id: str,
        volume_id: str,
        delete_k8s_pvc: bool = False,
        cluster_registry: Any | None = None,
    ) -> dict[str, Any] | None:
        rec = self._store.get(_NS_VOLUMES, volume_id)
        if rec is None or rec.get("tenant_id") != tenant_id:
            return None
        k8s_deleted = False
        k8s_note = "Catalog entry deleted"
        tier = str(rec.get("tier") or "pvc_managed")
        if delete_k8s_pvc:
            if tier == "pvc_existing":
                k8s_note = (
                    "Adopted existing PVC preserved in cluster (safety guard); catalog unbound"
                )
            elif tier == "pvc_managed" and bool(rec.get("provisioned_live")):
                pvc_name = str(rec.get("k8s_pvc_name") or "")
                ns = str(rec.get("namespace") or "default")
                cid = str(rec.get("cluster_id") or "in-cluster-local")
                sc, body = self._call_cluster_k8s(
                    tenant_id=tenant_id,
                    cluster_id=cid,
                    method="DELETE",
                    path=f"/api/v1/namespaces/{ns}/persistentvolumeclaims/{pvc_name}",
                    cluster_registry=cluster_registry,
                )
                if sc in (200, 202, 204, 404):
                    k8s_deleted = True
                    k8s_note = f"Deleted managed PVC '{pvc_name}' in '{ns}' (HTTP {sc})"
                else:
                    raise ValueError(
                        f"Failed to delete K8s PVC '{pvc_name}' ({sc}): {body.get('message', '')}"
                    )
        with self._lock:
            self._store.delete(_NS_VOLUMES, volume_id)
        return {"deleted": True, "id": volume_id, "k8s_pvc_deleted": k8s_deleted, "note": k8s_note}


class SecretsVaultManager:
    """Encrypted project secrets vault (HF_TOKEN, WANDB_API_KEY, S3 keys) with automatic log redaction."""

    def __init__(
        self,
        *,
        state_store: PlatformStateStore | None = None,
        master_secret: str | None = None,
    ) -> None:
        self._lock = threading.Lock()
        self._store: PlatformStateStore = (
            state_store if state_store is not None else MemoryStateStore()
        )
        raw_master = (
            master_secret
            or os.environ.get("GPU_PLATFORM_SECRETS_KEY")
            or "kube-gpu-cloud-default-vault-key-rotate-in-prod"
        )
        self._master_key = hashlib.sha256(raw_master.encode("utf-8")).digest()

    def _storage_key(self, tenant_id: str, name: str) -> str:
        return f"{tenant_id}:{name}"

    def set_secret(
        self,
        *,
        tenant_id: str,
        owner: str,
        name: str,
        value: str,
        description: str = "",
    ) -> dict[str, Any]:
        clean = name.strip().upper()
        if not re.match(r"^[A-Z][A-Z0-9_]{1,63}$", clean):
            raise ValueError("Secret name must match ^[A-Z][A-Z0-9_]{1,63}$ (e.g. HF_TOKEN)")
        if not value:
            raise ValueError("Secret value cannot be empty")
        env = encrypt_secret_value(value, self._master_key)
        preview = f"{value[:3]}***{value[-2:]}" if len(value) >= 8 else "***"
        rec = {
            "name": clean,
            "tenant_id": tenant_id,
            "owner": owner,
            "description": description.strip(),
            "masked_preview": preview,
            "value_sha256": hashlib.sha256(value.encode("utf-8")).hexdigest()[:16],
            "envelope": env,
            "updated_at": datetime.now(UTC).isoformat(),
        }
        with self._lock:
            self._store.put(
                _NS_SECRETS, self._storage_key(tenant_id, clean), rec, tenant_id=tenant_id
            )
        return self._public_view(rec)

    @staticmethod
    def _public_view(rec: dict[str, Any]) -> dict[str, Any]:
        return {
            "name": rec["name"],
            "owner": rec.get("owner", ""),
            "description": rec.get("description", ""),
            "masked_preview": rec.get("masked_preview", "***"),
            "value_sha256": rec.get("value_sha256", ""),
            "encrypted": True,
            "updated_at": rec.get("updated_at", ""),
        }

    def list_secrets(self, tenant_id: str) -> list[dict[str, Any]]:
        rows = self._store.list(_NS_SECRETS, tenant_id=tenant_id)
        out = [self._public_view(r) for r in rows]
        out.sort(key=lambda r: str(r["name"]))
        return out

    def get_decrypted_secret(self, tenant_id: str, name: str) -> str | None:
        """Internal server-side decryption for syncing credentials to K8s Secrets (never exposed via GET API)."""
        clean = name.strip().upper()
        rec = self._store.get(_NS_SECRETS, self._storage_key(tenant_id, clean))
        if rec is None or rec.get("tenant_id") != tenant_id:
            return None
        env = rec.get("envelope")
        if not isinstance(env, dict):
            return None
        return decrypt_secret_value(env, self._master_key)

    def delete_secret(self, tenant_id: str, name: str) -> bool:
        clean = name.strip().upper()
        with self._lock:
            key = self._storage_key(tenant_id, clean)
            if self._store.get(_NS_SECRETS, key) is None:
                return False
            self._store.delete(_NS_SECRETS, key)
            return True

    def redact_text(self, tenant_id: str, text: str) -> dict[str, Any]:
        """Mask any stored secret values appearing in logs/stdout before rendering or export."""
        rows = self._store.list(_NS_SECRETS, tenant_id=tenant_id)
        redacted = text
        redacted_names: list[str] = []
        for row in rows:
            env = row.get("envelope")
            if not isinstance(env, dict):
                continue
            try:
                plain = decrypt_secret_value(env, self._master_key)
            except Exception:
                continue
            if plain and plain in redacted:
                redacted = redacted.replace(plain, f"[REDACTED:{row['name']}]")
                redacted_names.append(str(row["name"]))
        return {
            "redacted_text": redacted,
            "secrets_masked": sorted(set(redacted_names)),
            "redaction_count": len(redacted_names),
        }


class QuickRunAndDeployManager:
    """1-Click Local Code Run/Clone (Modal/SkyPilot DX) & 1-Click Hugging Face Model Deploy."""

    def __init__(
        self,
        *,
        state_store: PlatformStateStore | None = None,
        secrets_vault: SecretsVaultManager | None = None,
    ) -> None:
        self._lock = threading.Lock()
        self._store: PlatformStateStore = (
            state_store if state_store is not None else MemoryStateStore()
        )
        self._vault = secrets_vault

    def submit_quick_run(
        self,
        *,
        tenant_id: str,
        owner: str,
        command: list[str],
        gpus: int = 1,
        gpu_sku: str = "NVIDIA-H100-80GB",
        files: dict[str, str] | None = None,
        ignore_patterns: list[str] | None = None,
        env_packages: list[str] | None = None,
        env_vars: dict[str, str] | None = None,
        volume_ids: list[str] | None = None,
        secret_names: list[str] | None = None,
        parent_run_id: str | None = None,
        name: str = "",
    ) -> dict[str, Any]:
        if not command or not any(c.strip() for c in command):
            raise ValueError("command must be a non-empty list of arguments")
        if gpus < 0 or gpus > 1024:
            raise ValueError("gpus must be between 0 and 1024")

        ignores = list(ignore_patterns or ["*.pyc", "__pycache__/*", ".git/*", "*.ckpt"])
        included_files: dict[str, str] = {}
        ignored_files: list[str] = []
        for path, content in sorted((files or {}).items()):
            if any(fnmatch.fnmatch(path, pat) for pat in ignores):
                ignored_files.append(path)
            else:
                included_files[path] = content

        hasher = hashlib.sha256()
        for path, content in included_files.items():
            hasher.update(path.encode("utf-8"))
            hasher.update(b"\x00")
            hasher.update(content.encode("utf-8"))
        bundle_sha = hasher.hexdigest()[:24]

        pkgs = sorted({p.strip() for p in (env_packages or []) if p.strip()})
        env_hash = hashlib.sha256(",".join(pkgs).encode("utf-8")).hexdigest()[:16]
        run_id = f"run_{uuid4().hex[:12]}"

        safe_env = dict(env_vars or {})
        if self._vault is not None:
            for k, v in list(safe_env.items()):
                res = self._vault.redact_text(tenant_id, str(v))
                if res["redaction_count"] > 0:
                    safe_env[k] = str(res["redacted_text"])

        rec: dict[str, Any] = {
            "id": run_id,
            "tenant_id": tenant_id,
            "owner": owner,
            "name": name.strip() or f"quick-{run_id[-6:]}",
            "command": [str(c) for c in command],
            "gpus": int(gpus),
            "gpu_sku": gpu_sku,
            "files_included": sorted(included_files.keys()),
            "files_ignored": ignored_files,
            "bundle_sha256": bundle_sha,
            "env_packages": pkgs,
            "env_cache_image": f"ghcr.io/keti-nlp/env-cache:{env_hash}",
            "env_vars": safe_env,
            "volume_ids": list(volume_ids or []),
            "secret_names": [s.strip().upper() for s in (secret_names or []) if s.strip()],
            "parent_run_id": parent_run_id,
            "state": "Queued",
            "clone_command": f"gpuctl run --clone {run_id}",
            "created_at": datetime.now(UTC).isoformat(),
        }
        with self._lock:
            self._store.put(_NS_QUICK_RUNS, run_id, rec, tenant_id=tenant_id)
        return rec

    def clone_quick_run(
        self,
        *,
        tenant_id: str,
        owner: str,
        source_run_id: str,
        command_override: list[str] | None = None,
        gpus_override: int | None = None,
        env_overrides: dict[str, str] | None = None,
        name: str = "",
    ) -> dict[str, Any]:
        orig = self._store.get(_NS_QUICK_RUNS, source_run_id)
        if orig is None or orig.get("tenant_id") != tenant_id:
            raise KeyError(f"Run '{source_run_id}' not found")
        merged_env = dict(orig.get("env_vars") or {})
        merged_env.update(env_overrides or {})
        return self.submit_quick_run(
            tenant_id=tenant_id,
            owner=owner,
            command=command_override if command_override else list(orig["command"]),
            gpus=gpus_override if gpus_override is not None else int(orig["gpus"]),
            gpu_sku=str(orig.get("gpu_sku", "NVIDIA-H100-80GB")),
            env_packages=list(orig.get("env_packages") or []),
            env_vars=merged_env,
            volume_ids=list(orig.get("volume_ids") or []),
            secret_names=list(orig.get("secret_names") or []),
            parent_run_id=source_run_id,
            name=name or f"{orig.get('name', 'run')}-clone",
        )

    def list_quick_runs(self, tenant_id: str) -> list[dict[str, Any]]:
        rows = self._store.list(_NS_QUICK_RUNS, tenant_id=tenant_id)
        rows.sort(key=lambda r: str(r.get("created_at", "")), reverse=True)
        return rows

    def deploy_hf_model(
        self,
        *,
        tenant_id: str,
        owner: str,
        model_ref: str,
        params_b: float | None = None,
        gpu_sku: str = "NVIDIA-H100-80GB",
        quantization: str = "auto",
        max_model_len: int = 8192,
        engine: str = "vllm",
        upstream_url: str | None = None,
        gateway_registry: Any = None,
    ) -> dict[str, Any]:
        plan = plan_hf_deployment(
            model_ref=model_ref,
            params_b=params_b,
            gpu_sku=gpu_sku,
            quantization=quantization,
            max_model_len=max_model_len,
            engine=engine,
        )
        dep_id = f"hfdep_{uuid4().hex[:12]}"
        served_id = str(plan["served_model_id"])
        endpoint = (
            upstream_url.strip()
            if upstream_url and upstream_url.strip()
            else f"http://vllm-{served_id}.gpu-serving.svc.cluster.local:8000"
        )
        gateway_registered = False
        if gateway_registry is not None and hasattr(gateway_registry, "register"):
            gateway_registry.register(
                ModelBackend(
                    model_id=served_id,
                    upstream_url=endpoint,
                    replicas=1,
                    microcredits_per_1k_prompt=20,
                    microcredits_per_1k_completion=60,
                    owned_by=f"hf:{plan['hf_model_id']}",
                )
            )
            gateway_registered = True

        rec: dict[str, Any] = {
            "id": dep_id,
            "tenant_id": tenant_id,
            "owner": owner,
            "plan": plan,
            "served_model_id": served_id,
            "upstream_url": endpoint,
            "gateway_registered": gateway_registered,
            "openai_endpoint": "/v1/chat/completions",
            "anthropic_endpoint": "/v1/messages",
            "state": "Deployed",
            "created_at": datetime.now(UTC).isoformat(),
        }
        with self._lock:
            self._store.put(_NS_HF_DEPLOYS, dep_id, rec, tenant_id=tenant_id)
        return rec

    def list_hf_deployments(self, tenant_id: str) -> list[dict[str, Any]]:
        rows = self._store.list(_NS_HF_DEPLOYS, tenant_id=tenant_id)
        rows.sort(key=lambda r: str(r.get("created_at", "")), reverse=True)
        return rows


def register_dx_volumes_secrets_routes(
    app,
    uow_factory,
    run,
    token_parser,
    *,
    state_store: PlatformStateStore | None = None,
    master_secret: str | None = None,
    metrics_registry=None,
) -> tuple[VolumeManager, SecretsVaultManager, QuickRunAndDeployManager]:
    vol_mgr = VolumeManager(state_store=state_store)
    vault_mgr = SecretsVaultManager(state_store=state_store, master_secret=master_secret)
    quick_mgr = QuickRunAndDeployManager(state_store=state_store, secrets_vault=vault_mgr)
    app.state.volume_manager = vol_mgr
    app.state.secrets_vault_manager = vault_mgr
    app.state.quick_run_manager = quick_mgr

    @app.post("/api/v1/volumes", include_in_schema=False)
    async def create_volume_route(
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
            tier = str(body.get("tier") or "pvc_managed").strip().lower()
            req_cid = str(body.get("cluster_id") or "").strip()
            reg = getattr(app.state, "cluster_registry", None)
            if not req_cid or req_cid.lower() == "auto":
                if tier in {"object_s3", "nfs"}:
                    req_cid = "all"
                else:
                    d_cls = (
                        reg.get_default_cluster(tid)
                        if (reg is not None and hasattr(reg, "get_default_cluster"))
                        else None
                    )
                    req_cid = (
                        str(d_cls["id"]) if (d_cls and d_cls.get("id")) else "in-cluster-local"
                    )
            req_size = int(body.get("size_gib", 100))
            req_team = str(body.get("team_id") or "default").strip()

            gr_mgr = getattr(app.state, "guardrail_profile_manager", None)
            if gr_mgr is not None:
                eff = gr_mgr.resolve_effective(
                    tenant_id=tid,
                    owner_id=owner,
                    user_account_manager=getattr(app.state, "user_account_manager", None),
                    team_budget_cap_manager=getattr(app.state, "team_budget_cap_manager", None),
                )
                if req_team == "default" and eff.get("team_id"):
                    req_team = str(eff["team_id"])
                if req_cid != "all":
                    ok_c, viol_c = gr_mgr.check_cluster_access(
                        tenant_id=tid,
                        owner_id=owner,
                        cluster_id=req_cid,
                        action="submit",
                        user_account_manager=getattr(app.state, "user_account_manager", None),
                        team_budget_cap_manager=getattr(app.state, "team_budget_cap_manager", None),
                    )
                    if not ok_c and viol_c is not None:
                        return JSONResponse(
                            {"error": viol_c}, status_code=int(viol_c.get("status_code", 403))
                        )
                if not eff.get("is_admin") and tier in {"pvc_managed", "pvc_existing"}:
                    raw_gr = eff.get("guardrail")
                    gr = raw_gr if isinstance(raw_gr, dict) else {}
                    max_pvc_gib = int(gr.get("max_persistent_storage_gib") or 0)
                    if max_pvc_gib > 0:
                        used_gib = vol_mgr.get_storage_usage(tid, owner=owner)["persistent_gib"]
                        if used_gib + req_size > max_pvc_gib:
                            return JSONResponse(
                                {
                                    "error": {
                                        "code": "StorageQuotaExceeded",
                                        "status_code": 403,
                                        "rule": "max_persistent_storage_gib",
                                        "used_gib": used_gib,
                                        "requested_gib": req_size,
                                        "limit_gib": max_pvc_gib,
                                        "message": (
                                            f"Persistent storage quota exceeded: used {used_gib} GiB + requested "
                                            f"{req_size} GiB > limit {max_pvc_gib} GiB."
                                        ),
                                    }
                                },
                                status_code=403,
                            )
                    max_team_pvc_gib = int(gr.get("max_team_persistent_storage_gib") or 0)
                    if max_team_pvc_gib > 0:
                        team_used = vol_mgr.get_storage_usage(tid, team_id=req_team)[
                            "persistent_gib"
                        ]
                        if team_used + req_size > max_team_pvc_gib:
                            return JSONResponse(
                                {
                                    "error": {
                                        "code": "StorageQuotaExceeded",
                                        "status_code": 403,
                                        "rule": "max_team_persistent_storage_gib",
                                        "team_id": req_team,
                                        "used_gib": team_used,
                                        "requested_gib": req_size,
                                        "limit_gib": max_team_pvc_gib,
                                        "message": (
                                            f"Team '{req_team}' persistent storage quota exceeded: used {team_used} GiB + "
                                            f"requested {req_size} GiB > limit {max_team_pvc_gib} GiB."
                                        ),
                                    }
                                },
                                status_code=403,
                            )

            rec = vol_mgr.create_volume(
                tenant_id=tid,
                owner=owner,
                name=str(body.get("name", "")),
                size_gib=req_size,
                access_mode=str(body.get("access_mode", "RWX")),
                mount_path=str(body.get("mount_path", "/mnt/shared")),
                storage_class=str(body.get("storage_class", "fast-nvme-rwx")),
                ttl_days=int(body["ttl_days"]) if body.get("ttl_days") is not None else None,
                tier=tier,
                cluster_id=req_cid,
                namespace=str(body.get("namespace", "default")),
                team_id=req_team,
                existing_pvc_name=body.get("existing_pvc_name"),
                bucket_uri=body.get("bucket_uri"),
                endpoint_url=body.get("endpoint_url"),
                secret_name=body.get("secret_name"),
                nfs_server=body.get("nfs_server"),
                nfs_path=body.get("nfs_path"),
                provision_k8s=bool(body.get("provision_k8s", False)),
                cluster_registry=reg,
            )
            return JSONResponse(rec, status_code=201)
        except (ValueError, KeyError, RuntimeError) as exc:
            return JSONResponse(
                {"error": {"code": "ValidationError", "message": str(exc)}}, status_code=422
            )

    @app.get("/api/v1/volumes", include_in_schema=False)
    def list_volumes_route(
        cluster_id: str | None = None,
        authorization: str | None = Header(default=None),
    ):
        tid, _owner = authenticate_actor_or_api_key(
            uow_factory,
            run,
            token_parser,
            authorization,
            api_key_store=getattr(app.state, "api_key_store", None),
            required_scope="blueprints:read",
        )
        return {
            "items": vol_mgr.list_volumes(tid, cluster_id=cluster_id),
            "usage": vol_mgr.get_storage_usage(tid),
        }

    @app.post("/api/v1/volumes/resolve-mounts", include_in_schema=False)
    async def resolve_volume_mounts_route(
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
        try:
            body = await request.json()
            res = vol_mgr.resolve_volume_mounts(
                tenant_id=tid,
                mounts=list(body.get("mounts") or []),
                cluster_id=body.get("cluster_id"),
                gpus=int(body.get("gpus", 1)),
            )
            return JSONResponse(res)
        except ValueError as exc:
            return JSONResponse(
                {"error": {"code": "ValidationError", "message": str(exc)}}, status_code=422
            )

    @app.post("/api/v1/volumes/{volume_id}/sync", include_in_schema=False)
    def sync_volume_route(volume_id: str, authorization: str | None = Header(default=None)):
        tid, _owner = authenticate_actor_or_api_key(
            uow_factory,
            run,
            token_parser,
            authorization,
            api_key_store=getattr(app.state, "api_key_store", None),
            required_scope="workloads:submit",
        )
        try:
            rec = vol_mgr.sync_volume_status(
                tenant_id=tid,
                volume_id=volume_id,
                cluster_registry=getattr(app.state, "cluster_registry", None),
            )
            return JSONResponse(rec)
        except KeyError as exc:
            return JSONResponse(
                {"error": {"code": "NotFound", "message": str(exc)}}, status_code=404
            )
        except (ValueError, RuntimeError) as exc:
            return JSONResponse(
                {"error": {"code": "SyncError", "message": str(exc)}}, status_code=422
            )

    @app.post("/api/v1/volumes/{volume_id}/snapshot", include_in_schema=False)
    @app.post("/api/v1/volumes/{volume_id}/snapshots", include_in_schema=False)
    async def snapshot_volume_route(
        volume_id: str, request: Request, authorization: str | None = Header(default=None)
    ):
        tid, owner = authenticate_actor_or_api_key(
            uow_factory,
            run,
            token_parser,
            authorization,
            api_key_store=getattr(app.state, "api_key_store", None),
            required_scope="workloads:submit",
        )
        existing = vol_mgr.get_volume(tid, volume_id)
        if existing is None:
            return JSONResponse(
                {"error": {"code": "NotFound", "message": "Volume not found"}}, status_code=404
            )
        gr_mgr = getattr(app.state, "guardrail_profile_manager", None)
        eff = (
            gr_mgr.resolve_effective(
                tenant_id=tid,
                owner_id=owner,
                user_account_manager=getattr(app.state, "user_account_manager", None),
                team_budget_cap_manager=getattr(app.state, "team_budget_cap_manager", None),
            )
            if gr_mgr is not None
            else {"is_admin": True}
        )
        if not eff.get("is_admin") and str(existing.get("owner") or "") != str(owner):
            return JSONResponse(
                {
                    "error": {
                        "code": "VolumeAccessDenied",
                        "message": f"Only volume owner '{existing.get('owner')}' or an admin can snapshot '{existing['name']}'.",
                    }
                },
                status_code=403,
            )
        try:
            body = await request.json() if (await request.body()) else {}
            snap = vol_mgr.snapshot_volume(
                tenant_id=tid,
                volume_id=volume_id,
                label=str(body.get("label", "")),
                create_k8s_snapshot=bool(body.get("create_k8s_snapshot", False)),
                snapshot_class=str(body.get("snapshot_class", "")),
                cluster_registry=getattr(app.state, "cluster_registry", None),
            )
            return JSONResponse(snap, status_code=201)
        except KeyError as exc:
            return JSONResponse(
                {"error": {"code": "NotFound", "message": str(exc)}}, status_code=404
            )
        except (ValueError, RuntimeError) as exc:
            return JSONResponse(
                {"error": {"code": "SnapshotError", "message": str(exc)}}, status_code=422
            )

    @app.post(
        "/api/v1/volumes/{volume_id}/snapshots/{snapshot_id}/restore", include_in_schema=False
    )
    async def restore_volume_snapshot_route(
        volume_id: str,
        snapshot_id: str,
        request: Request,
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
        src = vol_mgr.get_volume(tid, volume_id)
        if src is None:
            return JSONResponse(
                {"error": {"code": "NotFound", "message": "Source volume not found"}},
                status_code=404,
            )
        gr_mgr = getattr(app.state, "guardrail_profile_manager", None)
        eff = (
            gr_mgr.resolve_effective(
                tenant_id=tid,
                owner_id=owner,
                user_account_manager=getattr(app.state, "user_account_manager", None),
                team_budget_cap_manager=getattr(app.state, "team_budget_cap_manager", None),
            )
            if gr_mgr is not None
            else {"is_admin": True}
        )
        try:
            body = await request.json() if (await request.body()) else {}
            new_name = str(
                body.get("new_name") or body.get("name") or f"{src['name']}-restored"
            ).strip()
            req_size = (
                int(body["size_gib"])
                if body.get("size_gib") is not None
                else int(src.get("size_gib") or 100)
            )
            if not eff.get("is_admin"):
                raw_gr = eff.get("guardrail")
                gr = raw_gr if isinstance(raw_gr, dict) else {}
                max_pvc = int(gr.get("max_persistent_storage_gib") or 0)
                if max_pvc > 0:
                    used = vol_mgr.get_storage_usage(tid, owner=owner)["persistent_gib"]
                    if used + req_size > max_pvc:
                        return JSONResponse(
                            {
                                "error": {
                                    "code": "StorageQuotaExceeded",
                                    "rule": "max_persistent_storage_gib",
                                    "message": f"Restore exceeds user persistent quota ({used + req_size} > {max_pvc} GiB).",
                                }
                            },
                            status_code=403,
                        )
                max_team = int(gr.get("max_team_persistent_storage_gib") or 0)
                if max_team > 0:
                    tname = str(src.get("team_id") or "default")
                    t_used = vol_mgr.get_storage_usage(tid, team_id=tname)["persistent_gib"]
                    if t_used + req_size > max_team:
                        return JSONResponse(
                            {
                                "error": {
                                    "code": "StorageQuotaExceeded",
                                    "rule": "max_team_persistent_storage_gib",
                                    "message": f"Restore exceeds team '{tname}' persistent quota ({t_used + req_size} > {max_team} GiB).",
                                }
                            },
                            status_code=403,
                        )
            rec = vol_mgr.restore_from_snapshot(
                tenant_id=tid,
                owner=owner,
                source_volume_id=volume_id,
                snapshot_id=snapshot_id,
                new_name=new_name,
                size_gib=req_size,
                access_mode=body.get("access_mode"),
                mount_path=body.get("mount_path"),
                provision_k8s=bool(body.get("provision_k8s", False)),
                cluster_registry=getattr(app.state, "cluster_registry", None),
            )
            return JSONResponse(rec, status_code=201)
        except KeyError as exc:
            return JSONResponse(
                {"error": {"code": "NotFound", "message": str(exc)}}, status_code=404
            )
        except (ValueError, RuntimeError) as exc:
            return JSONResponse(
                {"error": {"code": "RestoreError", "message": str(exc)}}, status_code=422
            )

    @app.post("/api/v1/volumes/{volume_id}/sync-secret", include_in_schema=False)
    async def sync_volume_s3_secret_route(
        volume_id: str, request: Request, authorization: str | None = Header(default=None)
    ):
        tid, owner = authenticate_actor_or_api_key(
            uow_factory,
            run,
            token_parser,
            authorization,
            api_key_store=getattr(app.state, "api_key_store", None),
            required_scope="workloads:submit",
        )
        existing = vol_mgr.get_volume(tid, volume_id)
        if existing is None:
            return JSONResponse(
                {"error": {"code": "NotFound", "message": "Volume not found"}}, status_code=404
            )
        gr_mgr = getattr(app.state, "guardrail_profile_manager", None)
        eff = (
            gr_mgr.resolve_effective(
                tenant_id=tid,
                owner_id=owner,
                user_account_manager=getattr(app.state, "user_account_manager", None),
                team_budget_cap_manager=getattr(app.state, "team_budget_cap_manager", None),
            )
            if gr_mgr is not None
            else {"is_admin": True}
        )
        if not eff.get("is_admin") and str(existing.get("owner") or "") != str(owner):
            return JSONResponse(
                {
                    "error": {
                        "code": "VolumeAccessDenied",
                        "message": f"Only volume owner '{existing.get('owner')}' or an admin can sync S3 secrets for '{existing['name']}'.",
                    }
                },
                status_code=403,
            )
        try:
            body = await request.json() if (await request.body()) else {}
            cid = str(body.get("cluster_id") or "").strip()
            if not cid:
                reg = getattr(app.state, "cluster_registry", None)
                d_cls = (
                    reg.get_default_cluster(tid)
                    if (reg is not None and hasattr(reg, "get_default_cluster"))
                    else None
                )
                cid = str(d_cls["id"]) if (d_cls and d_cls.get("id")) else "in-cluster-local"
            res = vol_mgr.sync_s3_secret_to_k8s(
                tenant_id=tid,
                volume_id=volume_id,
                cluster_id=cid,
                namespace=str(body.get("namespace") or "default"),
                secrets_vault=vault_mgr,
                cluster_registry=getattr(app.state, "cluster_registry", None),
                dry_run=bool(body.get("dry_run", False)),
            )
            return JSONResponse(res)
        except KeyError as exc:
            return JSONResponse(
                {"error": {"code": "NotFound", "message": str(exc)}}, status_code=404
            )
        except (ValueError, RuntimeError) as exc:
            return JSONResponse(
                {"error": {"code": "SecretSyncError", "message": str(exc)}}, status_code=422
            )

    @app.post("/api/v1/volumes/gc", include_in_schema=False)
    async def gc_expired_volumes_route(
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
        body = await request.json() if (await request.body()) else {}
        sched_eng = getattr(app.state, "scheduler_engine", None) or getattr(
            app.state, "scheduling_policy_engine", None
        )
        active_jobs = (
            sched_eng.list_jobs(tid)
            if (sched_eng is not None and hasattr(sched_eng, "list_jobs"))
            else []
        )
        res = vol_mgr.gc_expired_volumes(
            tenant_id=tid,
            dry_run=bool(body.get("dry_run", True)),
            delete_k8s_pvc=bool(body.get("delete_k8s_pvc", False)),
            active_jobs=active_jobs,
            cluster_registry=getattr(app.state, "cluster_registry", None),
        )
        return JSONResponse(res)

    @app.post("/api/v1/volumes/{volume_id}/resize", include_in_schema=False)
    async def resize_volume_route(
        volume_id: str, request: Request, authorization: str | None = Header(default=None)
    ):
        tid, owner = authenticate_actor_or_api_key(
            uow_factory,
            run,
            token_parser,
            authorization,
            api_key_store=getattr(app.state, "api_key_store", None),
            required_scope="workloads:submit",
        )
        existing = vol_mgr.get_volume(tid, volume_id)
        if existing is None:
            return JSONResponse(
                {"error": {"code": "NotFound", "message": "Volume not found"}}, status_code=404
            )
        gr_mgr = getattr(app.state, "guardrail_profile_manager", None)
        eff = (
            gr_mgr.resolve_effective(
                tenant_id=tid,
                owner_id=owner,
                user_account_manager=getattr(app.state, "user_account_manager", None),
                team_budget_cap_manager=getattr(app.state, "team_budget_cap_manager", None),
            )
            if gr_mgr is not None
            else {"is_admin": True}
        )
        if not eff.get("is_admin") and str(existing.get("owner") or "") != str(owner):
            return JSONResponse(
                {
                    "error": {
                        "code": "VolumeAccessDenied",
                        "message": f"Only volume owner '{existing.get('owner')}' or an admin can resize '{existing['name']}'.",
                    }
                },
                status_code=403,
            )
        try:
            body = await request.json()
            new_size = int(body.get("new_size_gib") or body.get("size_gib") or 0)
            delta = new_size - int(existing.get("size_gib") or 0)
            if (
                not eff.get("is_admin")
                and delta > 0
                and existing.get("tier") in {"pvc_managed", "pvc_existing"}
            ):
                raw_gr = eff.get("guardrail")
                gr = raw_gr if isinstance(raw_gr, dict) else {}
                max_pvc = int(gr.get("max_persistent_storage_gib") or 0)
                if max_pvc > 0:
                    used = vol_mgr.get_storage_usage(tid, owner=owner)["persistent_gib"]
                    if used + delta > max_pvc:
                        return JSONResponse(
                            {
                                "error": {
                                    "code": "StorageQuotaExceeded",
                                    "rule": "max_persistent_storage_gib",
                                    "message": f"Resize exceeds persistent storage quota ({used + delta} > {max_pvc} GiB).",
                                }
                            },
                            status_code=403,
                        )
                max_team_pvc = int(gr.get("max_team_persistent_storage_gib") or 0)
                if max_team_pvc > 0:
                    team_name = str(existing.get("team_id") or "default")
                    t_used = vol_mgr.get_storage_usage(tid, team_id=team_name)["persistent_gib"]
                    if t_used + delta > max_team_pvc:
                        return JSONResponse(
                            {
                                "error": {
                                    "code": "StorageQuotaExceeded",
                                    "rule": "max_team_persistent_storage_gib",
                                    "team_id": team_name,
                                    "message": f"Resize exceeds team '{team_name}' persistent storage quota ({t_used + delta} > {max_team_pvc} GiB).",
                                }
                            },
                            status_code=403,
                        )
            res = vol_mgr.resize_volume(
                tenant_id=tid,
                volume_id=existing["id"],
                new_size_gib=new_size,
                apply_k8s=bool(body.get("apply_k8s", body.get("patch_k8s", False))),
                cluster_registry=getattr(app.state, "cluster_registry", None),
            )
            return JSONResponse(res)
        except (ValueError, RuntimeError) as exc:
            return JSONResponse(
                {"error": {"code": "ResizeError", "message": str(exc)}}, status_code=422
            )

    @app.delete("/api/v1/volumes/{volume_id}", include_in_schema=False)
    def delete_volume_route(
        volume_id: str,
        delete_k8s_pvc: bool = False,
        force: bool = False,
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
        existing = vol_mgr.get_volume(tid, volume_id)
        if existing is None:
            return JSONResponse(
                {"error": {"code": "NotFound", "message": "Volume not found"}}, status_code=404
            )
        gr_mgr = getattr(app.state, "guardrail_profile_manager", None)
        eff = (
            gr_mgr.resolve_effective(
                tenant_id=tid,
                owner_id=owner,
                user_account_manager=getattr(app.state, "user_account_manager", None),
                team_budget_cap_manager=getattr(app.state, "team_budget_cap_manager", None),
            )
            if gr_mgr is not None
            else {"is_admin": True}
        )
        is_admin = bool(eff.get("is_admin"))
        # P0-1A: Volume Ownership RBAC
        if not is_admin and str(existing.get("owner") or "") != str(owner):
            return JSONResponse(
                {
                    "error": {
                        "code": "VolumeAccessDenied",
                        "message": f"Only volume owner '{existing.get('owner')}' or an admin can delete '{existing['name']}'.",
                    }
                },
                status_code=403,
            )
        # P0-1B: In-Use Delete Guard (blocks deleting a volume mounted by Running/Queued jobs!)
        sched_eng = getattr(app.state, "scheduler_engine", None) or getattr(
            app.state, "scheduling_policy_engine", None
        )
        active_jobs = (
            sched_eng.list_jobs(tid)
            if (sched_eng is not None and hasattr(sched_eng, "list_jobs"))
            else []
        )
        in_use_jobs = vol_mgr.find_active_jobs_using_volume(
            volume=existing, active_jobs=active_jobs
        )
        if in_use_jobs and not (force and is_admin):
            return JSONResponse(
                {
                    "error": {
                        "code": "VolumeInUse",
                        "active_job_ids": in_use_jobs,
                        "message": (
                            f"Volume '{existing['name']}' is currently mounted by active job(s): "
                            f"{', '.join(in_use_jobs)}. Cancel/complete jobs first or pass force=true as admin."
                        ),
                    }
                },
                status_code=409,
            )
        try:
            res = vol_mgr.delete_volume(
                tenant_id=tid,
                volume_id=existing["id"],
                delete_k8s_pvc=delete_k8s_pvc,
                cluster_registry=getattr(app.state, "cluster_registry", None),
            )
        except (ValueError, RuntimeError) as exc:
            return JSONResponse(
                {"error": {"code": "DeleteError", "message": str(exc)}}, status_code=422
            )
        if res is None:
            return JSONResponse(
                {"error": {"code": "NotFound", "message": "Volume not found"}}, status_code=404
            )
        return res

    @app.post("/api/v1/secrets", include_in_schema=False)
    async def set_secret_route(request: Request, authorization: str | None = Header(default=None)):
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
            rec = vault_mgr.set_secret(
                tenant_id=tid,
                owner=owner,
                name=str(body.get("name", "")),
                value=str(body.get("value", "")),
                description=str(body.get("description", "")),
            )
            return JSONResponse(rec, status_code=201)
        except ValueError as exc:
            return JSONResponse(
                {"error": {"code": "ValidationError", "message": str(exc)}}, status_code=422
            )

    @app.get("/api/v1/secrets", include_in_schema=False)
    def list_secrets_route(authorization: str | None = Header(default=None)):
        tid, _owner = authenticate_actor_or_api_key(
            uow_factory,
            run,
            token_parser,
            authorization,
            api_key_store=getattr(app.state, "api_key_store", None),
            required_scope="blueprints:read",
        )
        return {"items": vault_mgr.list_secrets(tid)}

    @app.delete("/api/v1/secrets/{name}", include_in_schema=False)
    def delete_secret_route(name: str, authorization: str | None = Header(default=None)):
        tid, _owner = authenticate_actor_or_api_key(
            uow_factory,
            run,
            token_parser,
            authorization,
            api_key_store=getattr(app.state, "api_key_store", None),
            required_scope="workloads:submit",
        )
        if not vault_mgr.delete_secret(tid, name):
            return JSONResponse(
                {"error": {"code": "NotFound", "message": "Secret not found"}}, status_code=404
            )
        return {"deleted": True, "name": name.upper()}

    @app.post("/api/v1/secrets/redact", include_in_schema=False)
    async def redact_secrets_route(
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
        return vault_mgr.redact_text(tid, str(body.get("text", "")))

    @app.post("/api/v1/quick/run", include_in_schema=False)
    async def quick_run_route(request: Request, authorization: str | None = Header(default=None)):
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
            rec = quick_mgr.submit_quick_run(
                tenant_id=tid,
                owner=owner,
                command=list(body.get("command") or []),
                gpus=int(body.get("gpus", 1)),
                gpu_sku=str(body.get("gpu_sku", "NVIDIA-H100-80GB")),
                files=dict(body.get("files") or {}),
                ignore_patterns=body.get("ignore_patterns"),
                env_packages=body.get("env_packages"),
                env_vars=body.get("env_vars"),
                volume_ids=body.get("volume_ids"),
                secret_names=body.get("secret_names"),
                name=str(body.get("name", "")),
            )
            return JSONResponse(rec, status_code=201)
        except ValueError as exc:
            return JSONResponse(
                {"error": {"code": "ValidationError", "message": str(exc)}}, status_code=422
            )

    @app.get("/api/v1/quick/runs", include_in_schema=False)
    def list_quick_runs_route(authorization: str | None = Header(default=None)):
        tid, _owner = authenticate_actor_or_api_key(
            uow_factory,
            run,
            token_parser,
            authorization,
            api_key_store=getattr(app.state, "api_key_store", None),
            required_scope="blueprints:read",
        )
        return {"items": quick_mgr.list_quick_runs(tid)}

    @app.post("/api/v1/quick/runs/{run_id}/clone", include_in_schema=False)
    async def clone_quick_run_route(
        run_id: str, request: Request, authorization: str | None = Header(default=None)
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
            body = await request.json() if (await request.body()) else {}
            rec = quick_mgr.clone_quick_run(
                tenant_id=tid,
                owner=owner,
                source_run_id=run_id,
                command_override=body.get("command"),
                gpus_override=int(body["gpus"]) if body.get("gpus") is not None else None,
                env_overrides=body.get("env_vars"),
                name=str(body.get("name", "")),
            )
            return JSONResponse(rec, status_code=201)
        except KeyError as exc:
            return JSONResponse(
                {"error": {"code": "NotFound", "message": str(exc)}}, status_code=404
            )

    @app.post("/api/v1/quick/deploy-model", include_in_schema=False)
    async def deploy_hf_model_route(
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
            rec = quick_mgr.deploy_hf_model(
                tenant_id=tid,
                owner=owner,
                model_ref=str(body.get("model_ref", "")),
                params_b=float(body["params_b"]) if body.get("params_b") is not None else None,
                gpu_sku=str(body.get("gpu_sku", "NVIDIA-H100-80GB")),
                quantization=str(body.get("quantization", "auto")),
                max_model_len=int(body.get("max_model_len", 8192)),
                engine=str(body.get("engine", "vllm")),
                upstream_url=body.get("upstream_url"),
                gateway_registry=getattr(app.state, "openai_gateway", None),
            )
            if metrics_registry is not None and hasattr(metrics_registry, "inc_hf_deployments"):
                metrics_registry.inc_hf_deployments()
            return JSONResponse(rec, status_code=201)
        except ValueError as exc:
            return JSONResponse(
                {"error": {"code": "ValidationError", "message": str(exc)}}, status_code=422
            )

    @app.get("/api/v1/quick/deployments", include_in_schema=False)
    def list_hf_deployments_route(authorization: str | None = Header(default=None)):
        tid, _owner = authenticate_actor_or_api_key(
            uow_factory,
            run,
            token_parser,
            authorization,
            api_key_store=getattr(app.state, "api_key_store", None),
            required_scope="blueprints:read",
        )
        return {"items": quick_mgr.list_hf_deployments(tid)}

    @app.post("/api/v1/diagnostics/analyze-failure", include_in_schema=False)
    async def analyze_failure_route(
        request: Request, authorization: str | None = Header(default=None)
    ):
        authenticate_actor_or_api_key(
            uow_factory,
            run,
            token_parser,
            authorization,
            api_key_store=getattr(app.state, "api_key_store", None),
            required_scope="blueprints:read",
        )
        body = await request.json()
        return diagnose_job_failure(
            job_id=str(body.get("job_id", "")),
            exit_code=int(body["exit_code"]) if body.get("exit_code") is not None else None,
            pod_events=list(body.get("pod_events") or []),
            log_lines=list(body.get("log_lines") or []),
        )

    return vol_mgr, vault_mgr, quick_mgr
