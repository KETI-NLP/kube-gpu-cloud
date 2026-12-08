# 5분 퀵스타트 (Quickstart)

이 가이드는 처음 **Kube GPU Cloud**를 접하는 사용자가 **5분 안에** CLI 설치, 인증, 비용 미리보기, GPU 작업 실행, 실시간 로그·SLO 확인까지 끝내는 단계별 튜토리얼입니다.

---

## 사전 준비

- **Python 3.12+** (CLI 사용 시)
- 운영자에게 전달받은 **Control Plane URL** (예: `https://gpu.example.internal`)
- 인증 수단 1가지:
  - **OIDC 계정** (`gpuctl login` 또는 브라우저 `/ui` SSO), **또는**
  - **Scoped API Key (`gp_sk_...`)** *(브라우저·OIDC 없이 CLI/API만으로 바로 사용 가능)*

---

## Step 1. `gpuctl` CLI 설치

```bash
git clone https://github.com/KETI-NLP/kube-gpu-cloud.git
cd kube-gpu-cloud
pip install -e packages/contracts -e packages/client -e packages/cli
```

설치 확인:
```bash
gpuctl --help
```

---

## Step 2. 인증 설정 (3가지 방법 중 택 1)

### 방법 A. 헤드리스 Scoped API Key *(CLI/API 전용 환경 추천)*
```bash
export GPU_PLATFORM_URL="https://gpu.example.internal"
export GPU_PLATFORM_API_KEY="gp_sk_여기에_발급받은_키"
```

### 방법 B. OIDC 인터랙티브 로그인 (`gpuctl login`)
```bash
export GPU_PLATFORM_URL="https://gpu.example.internal"
gpuctl login \
  --issuer https://idp.example.internal/realms/gpu \
  --client-id gpu-platform-cli \
  --flow device   # 브라우저 환경이면 --flow pkce
```
발급된 토큰은 자동으로 `0600` 권한 파일에 안전 저장됩니다.

### 방법 C. 선택형 웹 콘솔 (`/ui`)
운영자가 UI를 활성화(`GPU_PLATFORM_UI_ENABLED=true`)한 경우, 브라우저에서 `https://gpu.example.internal/ui`에 접속해 **Sign in with OIDC SSO** 또는 Bearer 토큰으로 연결할 수 있습니다.

---

## Step 3. 서버 연결 및 동작 모드 확인

```bash
gpuctl version
```

예상 출력:
```json
{
  "version": "2.0.0",
  "mode": "full",
  "ui_enabled": true,
  "state_store_backend": "postgres",
  "features": [
    "prometheus_metrics",
    "openai_inference_gateway",
    "gpu_calendar_reservations",
    "shared_artifact_registry",
    "telemetry_logs_anomaly_breaker"
  ]
}
```
> [!NOTE]
> `mode`가 `"headless"`이면 운영자가 보안상 브라우저 UI(`/ui`)를 끈 상태입니다. 모든 CLI 및 API 기능은 동일하게 동작합니다.

---

## Step 4. 검증된 블루프린트로 비용 미리보기

블루프린트 앱스토어에는 다이제스트가 고정된 검증 워크로드 템플릿(vLLM, PyTorch DDP LoRA, Jupyter 등)이 준비되어 있습니다.

```bash
# 사용 가능한 블루프린트 목록 (테이블 형식으로 보기)
gpuctl --output table blueprints list

# 2 GPU × 4시간 실행 시 평일 피크 vs 야간/주말 스팟 절감액 미리보기
gpuctl blueprints preview pytorch-ddp-lora --gpus 2 --hours 4
```

예상 출력 (요약):
```json
{
  "selected": { "gpu_sku": "NVIDIA-H100-80GB", "gpus": 2, "duration_hours": 4.0 },
  "cost_comparison": {
    "weekday_peak_microcredits": 960000,
    "off_peak_spot_microcredits": 403200,
    "savings_microcredits": 556800,
    "savings_pct": 58.0
  }
}
```

---

## Step 5. GPU 워크스페이스 실행 또는 캘린더 예약

### 원클릭 JupyterLab GPU 워크스페이스 시작
```bash
gpuctl workspaces create \
  --project-id <PROJECT_UUID> \
  --ide jupyterlab \
  --gpus 1 \
  --idle-timeout-minutes 30
```
GPU 사용률이 30분 이상 유휴 상태가 되면 자동으로 스냅샷을 저장하고 GPU를 반환합니다.

### 대규모 실험용 GPU 사전 예약
```bash
gpuctl calendar book \
  --title "Llama3-FineTune" \
  --gpu-sku NVIDIA-H100-80GB \
  --gpus 4 \
  --start-at 2026-12-10T09:00:00Z \
  --end-at 2026-12-10T17:00:00Z
```

---

## Step 6. 실시간 SLO, 로그 및 월간 비용 리포트 확인

```bash
# API 실시간 가용성 SLO & 에러 버짓 확인
gpuctl slo

# 워크로드 실시간 로그 확인
gpuctl telemetry logs <WORKLOAD_ID> --tail 50

# 이번 달 프로젝트별 GPU 비용 Chargeback CSV 내려받기
gpuctl billing report --csv > chargeback.csv
```

---

## 다음 단계
- **분산 학습·아티팩트 캐싱·MIG 분할**이 궁금하다면 → [ML 연구자 가이드](researcher-guide.md)
- **OpenAI SDK로 사내 LLM 호출**이 필요하다면 → [AI 앱 개발자 가이드](ai-developer-guide.md)
- **내 클러스터에 직접 설치**하고 싶다면 → [운영자 설치·운영 가이드](operator-deployment.md)
