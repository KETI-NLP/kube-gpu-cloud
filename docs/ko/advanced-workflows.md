# 고급 워크플로우 & GitOps 가이드

> [English](../guide/v2-1-advanced.md) · **한국어**

OpenAI 응답 캐시·폴백, 하이퍼파라미터 스윕 조기 종료, SOC2/ISO27001 감사 번들, 탄소 인지 FinOps, Python SDK 및 선언형 GitOps CRDs 사용법을 정리합니다.

---

## 1. OpenAI 게이트웨이 Pro (응답 캐시 · 모델 폴백 · 키별 TPM/RPM)

```bash
curl -sS -X POST "$GPU_PLATFORM_URL/api/v1/api-keys" \
  -H "Authorization: Bearer $OIDC_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{
    "name": "rag-production",
    "scopes": ["inference:only"],
    "rpm_limit": 120,
    "tpm_limit": 200000
  }'
```
- `temperature <= 0.2` 비스트리밍 요청은 동일 `(model, messages)` 반복 시 `PromptResponseCache`에서 **0원·0 GPU 호출**로 즉시 반환됩니다 (`X-GPU-Platform-Cache: HIT`).
- `GPU_PLATFORM_OPENAI_BACKENDS_JSON`에 `"fallback_models": ["qwen-7b-fast"]`를 지정하면 1차 모델 장애 시 자동 페일오버합니다.

---

## 2. 하이퍼파라미터 스윕(조기 종료) · 유휴 GPU Backfill

```bash
curl -sS -X POST "$GPU_PLATFORM_URL/api/v1/sweeps" \
  -H "Authorization: Bearer $GPU_PLATFORM_API_KEY" \
  -H "Content-Type: application/json" \
  -d '{
    "name": "llama3-lr-sweep",
    "metric_name": "val_loss",
    "goal": "minimize",
    "gpus_per_trial": 2,
    "trials": [{"lr": 1e-4}, {"lr": 3e-4}, {"lr": 1e-2}]
  }'

# 중앙값 대비 15% 이상 악화 시 자동 EarlyStopped -> GPU 즉시 회수
curl -sS -X POST "$GPU_PLATFORM_URL/api/v1/sweeps/<SWEEP_ID>/report-trial" \
  -H "Authorization: Bearer $GPU_PLATFORM_API_KEY" \
  -H "Content-Type: application/json" \
  -d '{"trial_id": "trial-003", "step": 100, "metric_value": 2.9}'

gpuctl sweeps backfill --idle-gpus 8
```

---

## 3. 동적 `NetworkPolicy`, Confidential GPU & 1-클릭 SOC2/ISO27001 감사 번들

```bash
gpuctl compliance netpol --workload-id wl-finance-llm --namespace team-finance --confidential-gpu
gpuctl compliance bundle --framework SOC2-Type2 > soc2-evidence-bundle.json
```

---

## 4. 탄소 인지 FinOps & 카오스 복원력 훈련

```bash
gpuctl billing carbon --gpu-sku NVIDIA-H100-80GB --gpus 4 --hours 10 --region kr-seoul
gpuctl chaos-drill
```

---

## 5. `gpuctl doctor` 원클릭 진단 & Python SDK (`GpuCloud`)

```bash
gpuctl --output table doctor
```

```python
from gpu_platform_client.sdk import GpuCloud

with GpuCloud(url="https://gpu.your-org.internal", api_key="gp_sk_...") as gpu:
    print("Version:", gpu.version()["version"])
    print("SLO Healthy:", gpu.slo()["slo_healthy"])
    print("Chaos Drill:", gpu.run_chaos_drill()["passed"])
```

---

## 6. Kubernetes 선언형 GitOps CRDs (ArgoCD / Flux)

`deploy/gpu-platform/crds/gpu-platform-crds.yaml`에 `platform.keti-nlp.io/v1alpha1` 그룹의 3개 CRD(`GpuWorkspace`, `GpuReservation`, `ModelArtifact`)가 포함되어 있습니다.

```bash
kubectl apply -f deploy/gpu-platform/crds/gpu-platform-crds.yaml
kubectl apply -f deploy/gpu-platform/examples/gitops-sample.yaml
```
