"""v3.1.0 Commercial DX: Shared Volumes, Encrypted Secrets Vault, 1-Click Run/HF-Deploy & Failure Root-Cause Diagnoser."""

from __future__ import annotations

import base64
import fnmatch
import hashlib
import hmac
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
    """First-class shared persistent volumes (RWX/ROX/RWO) with snapshots & K8s PVC specs."""

    def __init__(self, *, state_store: PlatformStateStore | None = None) -> None:
        self._lock = threading.Lock()
        self._store: PlatformStateStore = (
            state_store if state_store is not None else MemoryStateStore()
        )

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
    ) -> dict[str, Any]:
        clean_name = name.strip().lower()
        if not clean_name or not re.match(r"^[a-z0-9][a-z0-9_-]{1,62}$", clean_name):
            raise ValueError("Volume name must be 2-63 chars of [a-z0-9_-]")
        mode = access_mode.upper().strip()
        if mode not in _VALID_ACCESS_MODES:
            raise ValueError(f"access_mode must be one of {sorted(_VALID_ACCESS_MODES)}")
        if size_gib < 1 or size_gib > 102400:
            raise ValueError("size_gib must be between 1 and 102400")

        vol_id = f"vol_{uuid4().hex[:12]}"
        k8s_mode = {
            "RWX": "ReadWriteMany",
            "ROX": "ReadOnlyMany",
            "RWO": "ReadWriteOnce",
        }[mode]
        now = datetime.now(UTC)
        rec: dict[str, Any] = {
            "id": vol_id,
            "tenant_id": tenant_id,
            "owner": owner,
            "name": clean_name,
            "size_gib": int(size_gib),
            "access_mode": mode,
            "mount_path": mount_path.strip() or "/mnt/shared",
            "storage_class": storage_class.strip() or "fast-nvme-rwx",
            "state": "Ready",
            "snapshots": [],
            "created_at": now.isoformat(),
            "expires_at": (now + timedelta(days=ttl_days)).isoformat() if ttl_days else None,
            "k8s_pvc_manifest": {
                "apiVersion": "v1",
                "kind": "PersistentVolumeClaim",
                "metadata": {
                    "name": f"gp-vol-{clean_name}",
                    "labels": {"gpu-platform.io/volume-id": vol_id},
                },
                "spec": {
                    "accessModes": [k8s_mode],
                    "storageClassName": storage_class.strip() or "fast-nvme-rwx",
                    "resources": {"requests": {"storage": f"{int(size_gib)}Gi"}},
                },
            },
        }
        with self._lock:
            self._store.put(_NS_VOLUMES, vol_id, rec, tenant_id=tenant_id)
        return rec

    def list_volumes(self, tenant_id: str) -> list[dict[str, Any]]:
        rows = self._store.list(_NS_VOLUMES, tenant_id=tenant_id)
        rows.sort(key=lambda r: str(r.get("created_at", "")), reverse=True)
        return rows

    def snapshot_volume(self, *, tenant_id: str, volume_id: str, label: str = "") -> dict[str, Any]:
        with self._lock:
            rec = self._store.get(_NS_VOLUMES, volume_id)
            if rec is None or rec.get("tenant_id") != tenant_id:
                raise KeyError(f"Volume '{volume_id}' not found")
            snap = {
                "snapshot_id": f"snap_{uuid4().hex[:10]}",
                "label": label.strip() or f"snap-{len(rec.get('snapshots', [])) + 1}",
                "size_gib": rec["size_gib"],
                "created_at": datetime.now(UTC).isoformat(),
            }
            snaps: list[dict[str, Any]] = list(rec.get("snapshots") or [])
            snaps.append(snap)
            rec["snapshots"] = snaps
            self._store.put(_NS_VOLUMES, volume_id, rec, tenant_id=tenant_id)
            return snap

    def delete_volume(self, *, tenant_id: str, volume_id: str) -> bool:
        with self._lock:
            rec = self._store.get(_NS_VOLUMES, volume_id)
            if rec is None or rec.get("tenant_id") != tenant_id:
                return False
            self._store.delete(_NS_VOLUMES, volume_id)
            return True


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
            rec = vol_mgr.create_volume(
                tenant_id=tid,
                owner=owner,
                name=str(body.get("name", "")),
                size_gib=int(body.get("size_gib", 100)),
                access_mode=str(body.get("access_mode", "RWX")),
                mount_path=str(body.get("mount_path", "/mnt/shared")),
                storage_class=str(body.get("storage_class", "fast-nvme-rwx")),
                ttl_days=int(body["ttl_days"]) if body.get("ttl_days") is not None else None,
            )
            return JSONResponse(rec, status_code=201)
        except ValueError as exc:
            return JSONResponse(
                {"error": {"code": "ValidationError", "message": str(exc)}}, status_code=422
            )

    @app.get("/api/v1/volumes", include_in_schema=False)
    def list_volumes_route(authorization: str | None = Header(default=None)):
        tid, _owner = authenticate_actor_or_api_key(
            uow_factory,
            run,
            token_parser,
            authorization,
            api_key_store=getattr(app.state, "api_key_store", None),
            required_scope="blueprints:read",
        )
        return {"items": vol_mgr.list_volumes(tid)}

    @app.post("/api/v1/volumes/{volume_id}/snapshot", include_in_schema=False)
    async def snapshot_volume_route(
        volume_id: str, request: Request, authorization: str | None = Header(default=None)
    ):
        tid, _owner = authenticate_actor_or_api_key(
            uow_factory,
            run,
            token_parser,
            authorization,
            api_key_store=getattr(app.state, "api_key_store", None),
            required_scope="workloads:submit",
        )
        try:
            body = await request.json() if (await request.body()) else {}
            snap = vol_mgr.snapshot_volume(
                tenant_id=tid, volume_id=volume_id, label=str(body.get("label", ""))
            )
            return JSONResponse(snap, status_code=201)
        except KeyError as exc:
            return JSONResponse(
                {"error": {"code": "NotFound", "message": str(exc)}}, status_code=404
            )

    @app.delete("/api/v1/volumes/{volume_id}", include_in_schema=False)
    def delete_volume_route(volume_id: str, authorization: str | None = Header(default=None)):
        tid, _owner = authenticate_actor_or_api_key(
            uow_factory,
            run,
            token_parser,
            authorization,
            api_key_store=getattr(app.state, "api_key_store", None),
            required_scope="workloads:submit",
        )
        if not vol_mgr.delete_volume(tenant_id=tid, volume_id=volume_id):
            return JSONResponse(
                {"error": {"code": "NotFound", "message": "Volume not found"}}, status_code=404
            )
        return {"deleted": True, "id": volume_id}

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
