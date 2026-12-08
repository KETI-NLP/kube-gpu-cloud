# ML 연구자 가이드 (Researcher Guide)

이 가이드는 ML 연구자·엔지니어가 **Kube GPU Cloud**에서 SSH 없이 인터랙티브 GPU 개발, 다중 노드 분산 학습, 대규모 실험 사전 예약, 모델/데이터셋 공유 캐싱을 수행하는 실전 워크플로우를 다룹니다.

---

## 1. 원클릭 Zero-SSH GPU 워크스페이스 (JupyterLab / VS Code)

연구용 노트북이나 VS Code Web을 Pod로 즉시 띄우고, GPU를 방치하면 자동으로 스냅샷 후 회수해 예산을 아낍니다.

```bash
# 1) VS Code Web 1-GPU 워크스페이스 실행 (45분 유휴 시 자동 스냅샷 & 회수)
gpuctl workspaces create \
  --project-id <PROJECT_UUID> \
  --ide vscode \
  --gpus 1 \
  --idle-timeout-minutes 45

# 2) 내 워크스페이스 목록 조회
gpuctl --output table workspaces list --project-id <PROJECT_UUID>

# 3) 작업 완료 후 안전 종료 (최종 스냅샷 저장 + GPU 반환)
gpuctl workspaces stop <WORKSPACE_ID>
```

> [!TIP]
> 모든 워크스페이스 Pod는 비루트(`runAsNonRoot: true`, `capabilities.drop: [ALL]`, `automountServiceAccountToken: false`)로 자동 경화되어 배포됩니다.

---

## 2. GPU 사전 예약 캘린더 (Calendar Reservations)

다음 주 대규모 파인튜닝을 위해 GPU가 필요할 때, 미리 슬롯을 예약해 다른 팀 작업과 충돌을 방지합니다.

```bash
# 1) 원하는 시간대의 잔여 GPU 가용성 먼저 확인
gpuctl calendar availability \
  --gpu-sku NVIDIA-H100-80GB \
  --start-at 2026-12-12T00:00:00Z \
  --end-at 2026-12-12T12:00:00Z

# 2) 8-GPU 사전 예약
gpuctl calendar book \
  --title "Qwen2.5-72B-DPO-Stage2" \
  --gpu-sku NVIDIA-H100-80GB \
  --gpus 8 \
  --start-at 2026-12-12T00:00:00Z \
  --end-at 2026-12-12T12:00:00Z

# 3) 예약 목록 확인 및 취소
gpuctl --output table calendar list
gpuctl calendar cancel <RESERVATION_ID>
```

잔여 용량을 초과해 예약하면 서버가 **`409 ReservationConflict`**와 함께 겹치는 예약 ID와 가용 GPU 수를 즉시 반환합니다.

---

## 3. 공유 모델 & 데이터셋 아티팩트 레지스트리

팀원마다 30GB 모델을 중복 다운로드할 필요가 없습니다. SHA-256 체크섬과 함께 한 번 등록하면 동일 해시 파일은 자동으로 스토리지가 중복 제거되고, 1-클릭으로 GPU 노드 로컬 캐시에 프리워밍됩니다.

```bash
# 1) 모델 등록 (64-hex SHA-256 필수)
gpuctl artifacts register \
  --kind model \
  --name llama-3-8b-instruct \
  --version 1.0.0 \
  --source-uri hf://meta-llama/Llama-3-8B-Instruct \
  --sha256 <64_HEX_SHA256> \
  --size-gib 16.1

# 2) 등록된 모델/데이터셋 검색
gpuctl --output table artifacts list --kind model

# 3) 학습/추론 전에 대상 GPU 노드들에 미리 캐시 워밍 (Gang 배치 점수 +40점/노드!)
gpuctl artifacts sync-nodes <ARTIFACT_ID> \
  --node gpu-node-01 \
  --node gpu-node-02
```

---

## 4. 토폴로지 인지 Gang 배치 & MIG / Fractional 분할 견적

### NVLink · InfiniBand · 모델 캐시 인지 Gang 배치 플래너
다중 노드 분산 학습(Volcano / PyTorch DDP) 제출 전 최적의 노드 조합과 Kubernetes `nodeAffinity`를 자동 계산합니다.

```bash
curl -sS -X POST "$GPU_PLATFORM_URL/api/v1/placement/plan" \
  -H "Authorization: Bearer $GPU_PLATFORM_API_KEY" \
  -H "Content-Type: application/json" \
  -d '{
    "needed_gpus": 16,
    "gpus_per_node": 8,
    "preferred_model_cache": "hf://meta-llama/Llama-3-8B-Instruct",
    "nodes": [
      {"name": "h100-01", "free_gpus": 8, "nvlink_domain": "nv0", "ib_fabric": "ib0", "rack": "r1"},
      {"name": "h100-02", "free_gpus": 8, "nvlink_domain": "nv0", "ib_fabric": "ib0", "rack": "r1"},
      {"name": "h100-03", "free_gpus": 8, "nvlink_domain": "nv1", "ib_fabric": "ib0", "rack": "r2"}
    ]
  }'
```
> [!NOTE]
> 현재 유지보수 창(`MaintenanceWindow`)이 활성화된 노드는 자동으로 후보에서 제외(`excluded_maintenance_nodes`)됩니다.

### NVIDIA MIG & Fractional MPS 분할 견적
풀 GPU(80GB)가 과한 소형 모델·평가 작업은 MIG(`1g.10gb`, `2g.20gb`, `3g.40gb`)나 MPS(`0.25`, `0.5`)로 쪼개 비율 과금으로 실행할 수 있습니다.

```bash
# 지원 프로필 조회
curl -sS "$GPU_PLATFORM_URL/api/v1/gpu/profiles" \
  -H "Authorization: Bearer $GPU_PLATFORM_API_KEY"

# H100 1g.10gb 슬라이스 4시간 예상 비용 + Kubernetes DRA ResourceClaim CEL 스펙 생성
curl -sS -X POST "$GPU_PLATFORM_URL/api/v1/gpu/quote-slice" \
  -H "Authorization: Bearer $GPU_PLATFORM_API_KEY" \
  -H "Content-Type: application/json" \
  -d '{"gpu_sku": "NVIDIA-H100-80GB", "mig_profile": "1g.10gb", "duration_seconds": 14400}'
```

---

## 5. 실시간 학습 텔레메트리, 로그 스트리밍 & 체크포인트 안전 선점

```bash
# 워크로드의 GPU 사용률 · VRAM · 온도 · 전력 · 최신 Loss/Step 요약 조회
gpuctl telemetry show <WORKLOAD_ID>

# 워크로드 최근 로그 100줄 조회
gpuctl telemetry logs <WORKLOAD_ID> --tail 100

# SSE 실시간 로그 스트리밍 (curl)
curl -N "$GPU_PLATFORM_URL/api/v1/telemetry/workloads/<WORKLOAD_ID>/logs?stream=true" \
  -H "Authorization: Bearer $GPU_PLATFORM_API_KEY"
```

### 체크포인트 기록을 권장하는 이유
Kube GPU Cloud의 Fair-Share 회수·유지보수 드레인·DCGM XID 장애 대피는 **`Complete` 체크포인트가 확인된 작업만 안전하게 선점**합니다. 주기적으로 체크포인트를 기록하면 클러스터 장애나 우선순위 조정 시에도 학습 손실 없이 즉시 재개할 수 있습니다.
