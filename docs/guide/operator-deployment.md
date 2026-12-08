# 운영자 설치·운영 가이드 (Operator Deployment & Day-2 Operations)

이 문서는 플랫폼·인프라 운영자가 임의의 Kubernetes 클러스터(RKE2, K3s, kubeadm, EKS, GKE, AKS)에 **Kube GPU Cloud**를 설치하고, **Full UI 모드 또는 Headless(API/CLI 전용) 모드**로 운영하며, 고가용성·유지보수·자가 치유·하이브리드 버스팅을 관리하는 표준 절차를 정리합니다.

---

## 1. 클러스터 전제조건 (Prerequisites)

| 구성 요소 | 최소 요구 버전 | 용도 |
|---|---|---|
| Kubernetes | `>= v1.34` (RKE2/K3s/kubeadm/EKS/GKE/AKS) | `resource.k8s.io/v1` (DRA) 및 `ValidatingAdmissionPolicy` |
| NVIDIA GPU Operator / Container Toolkit | DRA 지원 버전 (`v26.x` 등) | `gpu.nvidia.com` DeviceClass, `nvidia` RuntimeClass, DCGM Exporter |
| Volcano | 최신 안정판 | 다중 노드 분산 학습 Gang 스케줄링 (`Job`, `Queue`) |
| LeaderWorkerSet (LWS) | 최신 안정판 | 다중 노드 LLM 추론 서빙 |
| PostgreSQL | `16+` (번들 / 외부 RDS / CloudNativePG) | Append-Only 정산 원장(`001..068`) 및 `platform_ext` 영속 저장소 |

---

## 2. 3단계 설치 (Zero-SSH, Helm Only)

### Step 1. 클러스터 사전 진단 및 `values.json` 자동 생성
```bash
gpuctl cluster preflight \
  --kubeconfig ~/.kube/config \
  --write-values cluster-values.json
```
CRI 소켓(`/run/containerd/containerd.sock` 등), DNS Pod 라벨, GPU 노드 `ResourceSlice`, StorageClass, DRA/Volcano/LWS 설치 여부를 자동 판별합니다. 누락된 애드온이 있으면 설치 명령을 안내하고 종료 코드 `2`를 반환합니다.

### Step 2. Helm 설치 (Full UI 모드 vs. Headless API/CLI 전용 모드)

#### 옵션 A. Full 모드 (선택형 웹 콘솔 `/ui` 포함)
```bash
helm install kube-gpu-cloud deploy/gpu-platform \
  -n gpu-platform --create-namespace \
  -f cluster-values.json \
  --set image.tag=v2.0.0 \
  --set controlPlane.api.ui.enabled=true \
  --set controlPlane.api.uiOidc.issuer="https://idp.example.internal/realms/gpu" \
  --set controlPlane.api.uiOidc.clientId="gpu-platform-web"
```

#### 옵션 B. Headless 모드 (웹 UI 완전 비활성화 — API/CLI 전용)
```bash
helm install kube-gpu-cloud deploy/gpu-platform \
  -n gpu-platform --create-namespace \
  -f cluster-values.json \
  --set image.tag=v2.0.0 \
  --set controlPlane.api.ui.enabled=false
```
> [!IMPORTANT]
> `controlPlane.api.ui.enabled=false`로 배포하면 `GET /ui`와 `GET /ui/auth/config`는 아예 등록되지 않아 `404`를 반환합니다. `/version`은 `"mode": "headless", "ui_enabled": false`를 표시합니다.

### Step 3. 다중 레플리카 영속 저장소 (`platform_ext`) 초기화 & 설치 검증

API 레플리카를 2개 이상(HPA)으로 운영하거나 Pod 재시작 후에도 API 키·캘린더 예약·아티팩트 레지스트리·Webhook DLQ를 영구 보존하려면 `platform_ext.kv_records`를 초기화합니다.

```python
from gpu_platform.application.state_store import init_platform_extensions

# DB 소유자(migration) DSN으로 1회 멱등 실행 — 코어 스키마(001..068)는 전혀 건드리지 않음
init_platform_extensions(
    dsn="postgresql://gp_migration:...@postgres:5432/gpu_platform",
    runtime_roles=["gp_api", "gp_worker", "gp_serving_scope_worker"],
)
```
*(단일 노드 PVC 환경이라면 Helm에서 `--set controlPlane.api.stateStore.url="sqlite:///var/lib/gpu-platform/state.db"`로 SQLite WAL 영속화도 선택할 수 있습니다.)*

설치 확인:
```bash
kubectl -n gpu-platform get pods
curl -sk https://<API_HOST>/health/ready
curl -sk https://<API_HOST>/version
```
`state_store_backend`가 `"postgres"`(또는 `"sqlite"`)이고 `version`이 `"2.0.0"`이면 정상입니다.

---

## 3. 프로덕션 고가용성(HA) & 보안 강화 옵션

```yaml
# prod-values.yaml 예시
ha:
  pdb: { enabled: true, minAvailable: 1 }
  hpa: { enabled: true, minReplicas: 2, maxReplicas: 8 }

database:
  bundled: false
  cnpg:
    enabled: true
    instances: 3
    backup: { enabled: true, schedule: "0 0 2 * * *" }
    pooler: { enabled: true }

controlPlane:
  api:
    rateLimit:
      rpm: 600
      burst: 120
      redisUrl: "redis://redis-master.gpu-platform.svc:6379/0"
    metrics:
      cacheTtlSeconds: 5
      bearerTokenSecret: "gpu-platform-metrics-secret"
    security:
      allowedRegistries: "ghcr.io/your-org/,nvcr.io/nvidia/"
      piiGuardrailMode: "redact"
      adminAllowedCidrs: "10.0.0.0/8,192.168.0.0/16"
      enforceImagePolicy: true
    autopilot:
      enabled: true
      intervalSeconds: 60
      dcgmUrl: "http://nvidia-dcgm-exporter.gpu-operator.svc:9400/metrics"

observability:
  serviceMonitor: { enabled: true }
  prometheusRule: { enabled: true }
  grafanaDashboard: { enabled: true }
maintenance:
  retiredPvcCleanup: { enabled: true }
```

---

## 4. Day-2 핵심 운영 절차

### 계획된 유지보수 창 & 체크포인트 안전 드레인
```bash
# 1) 유지보수 창 등록 — 활성 시간대에는 Gang 배치 플래너에서 해당 노드가 자동 제외됨
gpuctl maintenance schedule \
  --node workstation1 \
  --start-at 2026-12-15T01:00:00Z \
  --end-at 2026-12-15T04:00:00Z \
  --reason "CUDA-driver-upgrade"

# 2) 유지보수 창 및 현재 제외 중인 노드 목록 확인
gpuctl maintenance list
```

### 아웃바운드 이벤트 Webhook & Dead-Letter Queue (DLQ) 복구
```bash
# 1) Slack/PagerDuty/SIEM용 HMAC 서명 웹훅 등록
gpuctl webhooks create \
  --url https://hooks.slack.com/services/... \
  --topic budget.warning \
  --topic gpu.xid_evacuation \
  --topic cost.anomaly \
  --topic gpu.zombie_detected \
  --hmac-secret "your-signing-secret"

# 2) 외부 장애로 실패해 DLQ에 쌓인 이벤트 조회 및 일괄 재전송
gpuctl webhooks dlq
gpuctl webhooks replay <DELIVERY_ID>
```

### 멀티클러스터 플릿 현황 & 하이브리드 클라우드 버스팅
```bash
# 여러 Kubernetes 클러스터의 GPU 용량 및 준비 상태 통합 집계
gpuctl --output table cluster fleet \
  --target ~/.kube/onprem.yaml::prod-onprem \
  --target ~/.kube/eks.yaml::prod-aws-burst
```
온프렘 클러스터에 잔여 GPU가 부족할 때 `POST /api/v1/fleet/route`는 데이터 주권(`required_residency`), 최대 단가(`max_microcredits_per_gpu_hour`), SKU 조건을 모두 충족하는 최저가 클라우드 클러스터를 자동 선택합니다.

> [!NOTE]
> 실클러스터(RKE2 + `workstation1` amd64 + `spark-6bd6` arm64) 상세 운영 매트릭스와 CAS 무중단 롤아웃 절차는 [첫 팀 배포판 운영 가이드](../design/first-team-release-operations.md)를 참고하세요.
