# 고급 기능 가이드 (`v2.1.0`: 캐시·폴백·스윕·컴플라이언스·탄소 FinOps·GitOps)

이 가이드는 **`v2.1.0`**에서 추가된 6대 고급 기능의 실전 사용법을 정리합니다.

---

## 1. OpenAI 게이트웨이 Pro (응답 캐시 · 모델 폴백 · 키별 TPM/RPM)

### 1) 키별 분당 요청(RPM)/토큰(TPM) 제한 설정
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
한도 초과 시 `429 KeyQuotaExceeded`와 `Retry-After` 헤더를 반환합니다.

### 2) 0원 응답 캐시 & 모델 폴백 체인
- `temperature <= 0.2`인 비스트리밍 요청은 동일 `(model, messages)` 반복 시 `PromptResponseCache`에서 **GPU 호출 0회·비용 0 마이크로크레딧**으로 즉시 응답합니다 (`X-GPU-Platform-Cache: HIT`, `X-GPU-Platform-Estimated-Microcredits: 0`, `/metrics` `gpu_platform_openai_cache_hits_total`).
- 모델 백엔드 설정(`GPU_PLATFORM_OPENAI_BACKENDS_JSON`)에 `"fallback_models": ["qwen-7b-fast"]`를 지정하면 1차 모델 전체 레플리카 장애 시 자동으로 2차 모델로 전환됩니다 (`X-GPU-Platform-Fallback-Model`).

---

## 2. 하이퍼파라미터 스윕(조기 종료) · 유휴 GPU Backfill · Elastic Scaling

```bash
# 1) 다중 트라이얼 스윕 등록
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

# 2) 트라이얼 메트릭 보고 (중앙값 대비 15% 이상 악화 시 자동 EarlyStopped -> GPU 즉시 회수!)
curl -sS -X POST "$GPU_PLATFORM_URL/api/v1/sweeps/<SWEEP_ID>/report-trial" \
  -H "Authorization: Bearer $GPU_PLATFORM_API_KEY" \
  -H "Content-Type: application/json" \
  -d '{"trial_id": "trial-003", "step": 100, "metric_value": 2.9}'

# 3) 야간/유휴 GPU 자동 Backfill 계획
gpuctl sweeps backfill --idle-gpus 8
```

---

## 3. 동적 워크로드 `NetworkPolicy`, Confidential GPU & 1-클릭 SOC2/ISO27001 감사 번들

```bash
# 1) 외부 인터넷 유출 차단 NetworkPolicy + NVIDIA Confidential Computing(nvidia-cc) 오버레이 생성
gpuctl compliance netpol \
  --workload-id wl-finance-llm \
  --namespace team-finance \
  --confidential-gpu

# 2) 서명된 SOC2-Type2 / ISO27001 컴플라이언스 감사 증빙 번들 1-클릭 추출
gpuctl compliance bundle --framework SOC2-Type2 > soc2-evidence-bundle.json
```

---

## 4. 탄소 인지 FinOps(Carbon-Aware FinOps) & 카오스 복원력 훈련

```bash
# 한국 전력망(415 gCO2e/kWh) 기준 H100 4 GPU × 10시간 전력(kWh)·탄소(kgCO2e) 및 그린 리전 절감률 산출
gpuctl billing carbon --gpu-sku NVIDIA-H100-80GB --gpus 4 --hours 10 --region kr-seoul

# 비파괴 제어면 카오스 복원력 자가 진단 (DB 68 스키마 · platform_ext 왕복 · 감사 해시체인 변조 탐지 · SLO)
gpuctl chaos-drill
```

---

## 5. `gpuctl doctor` 원클릭 진단 & 5줄 Python SDK (`GpuCloud`)

```bash
# API 연결 · 헬스 · 버전/모드/영속 저장소 · 실시간 SLO를 한 번에 점검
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
