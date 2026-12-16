# Kube GPU Cloud (`KETI-NLP/kube-gpu-cloud`)

> **[English README](README_EN.md)** · **[Documentation Portal (GitHub Pages)](https://keti-nlp.github.io/kube-gpu-cloud/)**

[![Release](https://img.shields.io/badge/release-v4.36.0-blue)](https://github.com/KETI-NLP/kube-gpu-cloud/releases/tag/v4.36.0)
[![CI Quality](https://github.com/KETI-NLP/kube-gpu-cloud/actions/workflows/ci-quality.yml/badge.svg)](https://github.com/KETI-NLP/kube-gpu-cloud/actions/workflows/ci-quality.yml)
[![Docs](https://img.shields.io/badge/docs-GitHub%20Pages-009688)](https://keti-nlp.github.io/kube-gpu-cloud/)
[![Kubernetes](https://img.shields.io/badge/kubernetes-%3E%3D1.34%20(DRA)-326CE5)](docs/architecture/overview.md)
[![Python](https://img.shields.io/badge/python-3.12-3776AB)](docs/guide/quickstart.md)
[![Helm](https://img.shields.io/badge/helm-deploy%2Fgpu--platform-0F1689)](docs/guide/operator-deployment.md)

**Kube GPU Cloud**는 온프레미스·하이브리드 Kubernetes GPU 클러스터를 **멀티테넌트 AI/GPU 클라우드**로 운영하기 위한 오픈소스 플랫폼입니다.  
한정된 고가 GPU를 여러 조직·팀·연구자가 충돌 없이 나눠 쓰고(Fair-Share·사전 예약·MIG 분할), **OpenAI 호환 추론 API**와 **원클릭 GPU 워크스페이스**를 제공하며, **Append-Only 정산 원장·보안 가드레일·자가 치유**까지 SSH 없이 Kubernetes API와 Helm만으로 완결합니다.

> [!TIP]
> **1분 만에 프로덕션 Control Plane 설치 (`v4.36.0` One-Command Install — Zero Mock)**  
> `./install.sh` (또는 `docker compose up -d --build`) 한 줄로 **PostgreSQL 16 + Redis 7 + 프로덕션 전용 Control Plane(`deploy/prod/Dockerfile.prod`)** 을 즉시 구동하고, 웹 콘솔(`/ui`)에서 외부 Kubernetes GPU 클러스터의 `kubeconfig`를 등록하여 멀티 클러스터 운영을 시작할 수 있습니다. Helm 설치는 `./install.sh --mode helm`을 사용하세요.
>
> **GPU 없이 3분 만에 로컬 체험해 보세요! (Zero-GPU Demo)**  
> `docker compose -f docker-compose.demo.yml up --build` 한 줄로 Fake-GPU Control Plane + Mock vLLM + `/ui` 콘솔 전체를 노트북에서 바로 띄울 수 있습니다.
>
> **웹 UI가 필요 없으신가요?**  
> 브라우저 콘솔(`/ui`)은 **완전 선택형**입니다. `GPU_PLATFORM_UI_ENABLED=false` (Helm `controlPlane.api.ui.enabled=false`)로 배포하면 HTML 표면이 전혀 없는 **순수 헤드리스 API/CLI 전용 플랫폼**으로 동작하며, `gpuctl` CLI·REST API·Streamable HTTP MCP(`/mcp`)로 모든 기능을 100% 사용할 수 있습니다.

### `v4.35.0` 최신 핵심 기능 하이라이트

| 영역 | 주요 기능 |
|---|---|
| **Researcher Zero-Friction** | 원클릭 브라우저 Live Workspace(`JupyterLab / VS Code / TensorBoard` + `Open IDE ↗` 리버스 프록시), Git Repo 자동 클론(`initContainer`) & 공용 Pip/HF 캐시 마운트, Zero-SSH Managed PVC 파일 브라우저(업로드/조회/삭제), Multi-Run Loss Curve 오버레이 비교 |
| **연구 과제 & 장비일지 (i-Tube)** | 노드별 커스텀 태그(`benchmark`, `itube-tracked`) & 태그 타겟 스케줄링, 국가연구시설장비 **i-Tube 22컬럼 표준 엑셀(`.xlsx`) 자동 출력**, 2단계 자동 초안/완료 기록 + 사용자 기본값 프로필 자동입력, **과제(`Grant`) 등록 및 과제별 GPU-hr/비용/장비일지 통합 정산 리포트** |
| **스케줄링 & 스토리지** | **APEX v5** 혼합 CPU+GPU 최적화 스케줄러(CPU-Only 라우팅, Anti-Stranding, Fair-Share, 4-Eyes 승인), NVIDIA **DRA v1** 자동 감지, **3-Tier 스토리지**(Managed PVC · Adopted PVC · S3/NFS · CSI 스냅샷 · TTL GC) & 멀티 클러스터 컨테이너 레지스트리 관리 |
| **Admin 운영 안정성** | **통합 Admin 승인 인박스**(4-Eyes Job · Quota 증설 · Credit Top-Up 원클릭 승인), **노드 유지보수 워크플로우**(`Cordon / Safe Drain / Uncordon` + 체크포인트 대피), **Kubeconfig X.509 인증서 만료 모니터**(`D-30 / D-7` 경고), **2단계 좀비 GPU 자동 회수기**(30분 경고 → 60분 체크포인트+회수, `keep-alive` 예외 태그) |
| **AI Agent Native (MCP)** | 서버 내장 **Streamable HTTP MCP (`/mcp`)** 65개+ 도구 지원 — `Bearer gp_sk_...` 키만으로 Claude, Cursor, Antigravity 등 AI 에이전트가 클러스터 탐색·할당·실행·로그 분석·장비일지 작성까지 자율 수행 |

---

## 이 플랫폼은 어떻게 동작하나요?

```mermaid
flowchart LR
    subgraph Clients["사용자 및 클라이언트"]
        CLI["gpuctl CLI / Python SDK"]
        APP["AI 앱 (OpenAI SDK)"]
        UI["선택형 웹 콘솔 (/ui)"]
    end

    subgraph ControlPlane["Kube GPU Cloud Control Plane"]
        API["FastAPI Control API<br/>Rate Limit · W3C Tracing · Enforcing Policy"]
        AUTH["Auth & RBAC<br/>OIDC SSO · Scoped API Keys · Org/Team Sync"]
        CORE["Core Engines<br/>Fair-Share · Calendar · MIG · Gang/Cache · Hybrid Burst"]
        AI["AI & FinOps<br/>OpenAI Gateway · PII Guardrail · Chargeback · Anomaly"]
        OPS["Autonomous Ops<br/>Autopilot · DCGM XID Heal · Maintenance Drain · Webhook DLQ"]
    end

    subgraph DataPlane["Kubernetes GPU Data Plane (Zero-SSH)"]
        DRA["NVIDIA DRA (resource.k8s.io/v1)"]
        VOL["Volcano (다중 노드 분산 학습)"]
        LWS["LeaderWorkerSet (다중 노드 LLM 서빙)"]
        WS["GPU Workspaces (JupyterLab / VS Code)"]
    end

    subgraph Storage["영속 저장소 & 관측성"]
        PG["PostgreSQL 16<br/>Append-Only 원장 (001..068) + platform_ext"]
        OBS["Prometheus /metrics · OTLP · SIEM 해시체인"]
    end

    CLI & APP & UI --> API
    API --> AUTH & CORE & AI & OPS
    CORE & OPS --> DRA & VOL & LWS & WS
    API & CORE & AI --> PG
    API & OPS --> OBS
```

---

## 역할별 10초 시작 가이드

처음 방문하셨다면 **본인의 역할에 맞는 문서** 하나만 먼저 여시면 됩니다.

| 역할 | 무엇을 할 수 있나요? | 시작 문서 |
|---|---|---|
| **처음 써보는 사용자** | 5분 만에 로그인, 블루프린트 비용 미리보기, 첫 작업·로그 확인 | [5분 퀵스타트](docs/guide/quickstart.md) |
| **ML 연구자 · 엔지니어** | Jupyter/VS Code GPU 워크스페이스, 분산 학습, GPU 사전 예약 캘린더, 모델/데이터셋 레지스트리 | [연구자 가이드](docs/guide/researcher-guide.md) |
| **AI 앱 개발자** | Scoped API Key(`gp_sk_...`) 발급, OpenAI SDK 연동, LoRA 라우팅, PII 가드레일 | [AI 앱 개발자 가이드](docs/guide/ai-developer-guide.md) |
| **플랫폼 · 인프라 운영자** | `preflight` 사전 진단, Helm 설치(Full/Headless), `platform_ext` 영속화, 유지보수·DLQ·버스팅 | [운영자 설치·운영 가이드](docs/guide/operator-deployment.md) |
| **FinOps · 보안 관리자** | Org/Team OIDC 매핑, Fair-Share, 월간 Chargeback CSV, 이상 탐지, SIEM 해시체인 감사 | [FinOps & 보안 가이드](docs/guide/finops-and-security.md) |

---

## 5분 퀵스타트 맛보기

### 1) CLI 설치 및 연결 확인
```bash
# 저장소 클론 및 CLI 설치 (Python 3.12+)
git clone https://github.com/KETI-NLP/kube-gpu-cloud.git
cd kube-gpu-cloud
pip install -e packages/contracts -e packages/client -e packages/cli

# 서버 주소 및 인증 설정 (OIDC 로그인 또는 헤드리스 API 키)
export GPU_PLATFORM_URL="https://gpu.your-org.internal"
export GPU_PLATFORM_API_KEY="gp_sk_..."   # 또는: gpuctl login --issuer <OIDC_URL> --client-id <ID>

# 서버 상태·모드(full/headless)·지원 기능 확인
gpuctl version
```

### 2) 검증된 블루프린트 조회 및 비용 미리보기
```bash
gpuctl blueprints list
gpuctl blueprints preview pytorch-ddp-lora --gpus 2 --hours 4
```

### 3) OpenAI SDK에서 2줄만 바꿔 사내 LLM 호출
```python
from openai import OpenAI

client = OpenAI(
    base_url="https://gpu.your-org.internal/v1",
    api_key="gp_sk_...",  # inference:only 최소 권한 키
)
resp = client.chat.completions.create(
    model="llama-3-8b:finance-lora",  # Prefix-Cache KV 라우팅 + LoRA 어댑터
    messages=[{"role": "user", "content": "이번 분기 GPU 비용 요약해줘"}],
)
print(resp.choices[0].message.content)
```

### 4) Kubernetes 클러스터에 Helm으로 바로 설치
```bash
# 1. 클러스터 전제조건(DRA, Volcano, LWS, NVIDIA Runtime) 자동 점검
gpuctl cluster preflight --kubeconfig ~/.kube/config --write-values cluster-values.json

# 2. 설치 (웹 UI 포함 기본 모드 / 헤드리스 API·CLI 전용 모드는 ui.enabled=false)
helm install kube-gpu-cloud deploy/gpu-platform \
  -n gpu-platform --create-namespace \
  -f cluster-values.json \
  --set controlPlane.api.ui.enabled=true
```

---

## 핵심 기능 한눈에 보기 (`v4.14.0`)

| 영역 | 주요 기능 |
|---|---|
| **멀티클러스터 플릿 스케줄러 · 자동 라우팅/페일오버 · 전 도메인 RBAC & 플릿 UI (`v4.14.0`)** | **클러스터별 독립 인벤토리(`cluster_monitor`) & `SmartGpuAllocator` `cluster_id="auto"` 크로스-클러스터 최적 배치/장애 클러스터(`Unreachable`) 자동 우회(미허용 클러스터 Spillover 0)** · **클러스터별 독립 스케줄러 큐/선점(`PausedByPreemption`)/체크포인트 자동 재개/EASY Backfill + `POST /api/v1/scheduler/failover`(소유자 RBAC 검증) + `BackgroundReconcilerDaemon` 주기 자동 디스패치** · **전 도메인(`Workspaces`/`Calendar`/`K8s Execution`) 멀티클러스터 RBAC 통일** · **`GET /api/v1/clusters/fleet-summary` & `Overview` Multi-Cluster Fleet Overview 카드 그리드 + 전 페이지 `#globalClusterSelect` 동기화** · **이기종 4-클러스터 + 20-스레드 동시 Race Condition(이중 할당 0건) 대규모 스트레스 검증 완료** |
| **멀티-페르소나 RBAC · 소유권 격리 · 가드레일/예산/IAM 하드닝 (`v4.13.1`)** | **실환경 8대 역할 적대적 보안 감사로 발견한 6대 권한·거버넌스 결함 전면 봉쇄**: `TeamLead` 전용 `approvals:manage` 분리 및 비-슈퍼관리자 권한 상승 차단(`403 PrivilegeEscalationDenied` · 4-Eyes 자가 승인 상시 차단) · GPU 할당 해제/작업 취소/워크스페이스 중지 **타인 자원 소유권 검증(`403 OwnershipViolation`)** · `SmartGpuAllocator` `allowed_skus` 후보 필터링(`preferred_sku` 미지정 우회 차단) · 스케줄러 자동 비용 추정(팀 월간 예산 `0 µC` 우회 차단 `402`) · **AWS 스타일 커스텀 IAM `Explicit Deny` 전 API 실시간 강제** · OpenAI Gateway 스코프 부족 `403` 정렬 |
| **사람 중심 UI/UX 전면 정밀 개선 (`v4.13.0`)** | **1440×900 실화면 스크린샷 감사 기반 7대 시각·인지 UX 대수술**: 상단 검색바 1줄 고정(오버플로우·잘림 0) · 우측 Copilot 기본 접힘(+320px 넓은 작업 캔버스) · 5-KPI 균형 1행 그리드 · 패브릭 토폴로지 SVG 텍스트 겹침/가로 스크롤 완전 제거 · `Connect AI Agent (MCP)` Step 2 JSON 상단 배치 & 폐기/세션 토큰 자동 숨김(`#showAllMcpKeysChk`) · `Smart GPU Allocator` 명시적 라벨 폼 그리드 · `Services & Storage` 3열 스크롤 노드 카드 · `Users` 멀티클러스터 배지 칼럼 & 가로 1줄 액션 버튼 · 한/영 `I18N` 전면 확장 |
| **멀티클러스터별 접근 권한·역할 오버라이드 & 스피너/토스트·Fail-Fast UX (`v4.12.0`)** | **사용자·가드레일별 허용 클러스터(`allowed_clusters`) 및 클러스터별 역할 오버라이드(`cluster_roles`: 예 `Prod=Viewer(조회 전용)` · `Dev=Researcher` · `Deny`)를 `/api/v1/clusters` 자동 필터링·모니터링·할당기·스케줄러·원격 HTTP `/mcp` 전 구간 실시간 강제(`403 ClusterAccessDenied`)** + **전역 우측 상단 토스트 알림 센터(`#toastContainer`) · 비동기 버튼 인라인 로딩 스피너(`withBusyButton`) · 원격 `Unreachable` 클러스터 3.5초 Fail-Fast & Helm `externalClustersEgressCidrs` 지원** |
| **멀티클러스터 원격 `kubeconfig` 실시간 폴링 & 엄격 가드레일 완결 (`v4.11.0`)** | **상단 클러스터 전환(`?cluster_id=...`) 및 원격 HTTP `/mcp` 도구 4종(`gpu_cluster_topology`/`services`/`storage`/`get_pod_logs`)에서 암호화 저장된 외부 `kubeconfig` 클러스터의 토폴로지·서비스 배치·스토리지·Zero-SSH 파드 로그를 실시간 직접 폴링** + **동시 실행 GPU 상한(`max_concurrent_gpus`, 할당기+스케줄러 합산 교차 차단 `403`) 및 개인 월간 예산 상한(`personal_budget_microcredits`, 자동 지출 집계·예산 소진 시 `0 µC` 우회까지 `402 BudgetCapExceeded` 차단)** |
| **3계층 통합 거버넌스(팀·OpenRouter 스타일 가드레일·모달 기반 유저 관리) & 무모킹 실환경 E2E (`v4.10.0`)** | **OpenRouter 스타일 재사용 가드레일 프로필(`/api/v1/guardrails/profiles`, 기본 프리셋 3종 + 커스텀: 최대 GPU/작업·허용 SKU·월간 예산·최대 시간·위험 MCP 도구 차단·긴급 점프 제어)** + **팀 월간 예산/초과 정책(`402 차단`/`Spot 강등`) 통합 허브(`/api/v1/teams/governance`)** + **Smart GPU Allocator · 스케줄러 · 원격 HTTP `/mcp` 실시간 강제 적용(`403 GuardrailViolation`)** + **상용급 모달 기반 `Users, Teams & Guardrails` 3-탭 허브(`#createUserModal`/`#editUserModal`/`#teamModal`/`#guardrailModal`)** |
| **역할 맞춤형 Admin/User UX · 셀프 비밀번호 변경 · 1-Click 초대장 & 내 MCP 키 관리 (`v4.9.0`)** | **역할 인식 콘솔(`applyRoleAwareUi`)**: 일반 연구자(`Researcher` 등) 로그인 시 관리자 전용 메뉴(`Administration`) 자동 숨김으로 `403` 혼선 제거 + 관리자 Day-0 vs 연구자 Day-1 맞춤 배너(`#personaBanner`)·체크리스트 자동 전환 + **본인 비밀번호 변경(`POST /api/v1/auth/change-password`) & 내 계정/권한 모달(`#accountModal`)** + **관리자 유저 생성 시 임시 비밀번호 자동 생성(`🎲 Gen PW`) 및 1-Click 웰컴 초대장 복사(`#userWelcomeInviteCard`)** + **`Connect AI Agent (MCP)` 내 본인 개인 키 목록/회전/폐기 테이블(`#myMcpKeysBody`)** + **한/영 다국어(`I18N`) & `⌘K` 전면 정렬** |
| **멀티클러스터 `kubeconfig` 등록 · 셀프서비스 API 키 · 원격 HTTP MCP (`POST /mcp`) (`v4.8.0`)** | **UI/API/CLI `kubeconfig` 파일 업로드·붙여넣기 클러스터 등록(`/api/v1/clusters/*`, `gpuctl clusters add`, 등록 전 라이브 K8s 연결 테스트, HKDF+HMAC 암호화 저장·시크릿 재노출 0)** + **일반 유저(`Researcher` 등) 본인 권한 범위 내 셀프서비스 개인 API 키 발급(권한 상승 `403` 차단)** + **서버 내장 원격 Streamable HTTP MCP(`POST /mcp`, `GET /mcp/info`, 31+ 핵심 자율 에이전트 도구 & 워크플로 `instructions`)** + **UI `🔌 Connect AI Agent (MCP)` 허브(Antigravity/Cursor/Claude/Gemini CLI 설정 JSON 원클릭 복사·다운로드·라이브 `/mcp` 테스트)** |
| **비주얼 GPU 예약 캘린더 · 실시간 큐/승인 보드 · Zero-SSH 파드 로그 뷰어 (`v4.7.0`)** | **주간 리소스 타임라인(`Week Timeline`, 오프피크 30% 야간대 음영·빈 슬롯 클릭 즉시 예약) · 월간 그리드(`Month Grid`) · 리스트 3-View 전환 + 스마트 빈 슬롯 원클릭 예약** + **실시간 스케줄러 큐 & 1-Click 승인/반려/긴급 점프(`Expedite`) 보드(`/api/v1/scheduler/queue` `pending_approvals` 통합)** + **Zero-SSH 읽기 전용 파드 로그 모달(`GET /api/v1/cluster-monitor/pods/{ns}/{pod}/logs`, `tail_lines`/실시간 검색 필터/복사)** + **전 페이지 Raw JSON 시각 카드화 · 실측 클러스터 GPU SKU(`NVIDIA-GB10`, `NVIDIA-TITAN-RTX`) 자동 동기화 · Overview 인프라 KPI 상태 바** |
| **클러스터 서비스 배치도 · 실측 스토리지(`DiskPressure`) · 스토리지 인식 스케줄링 (`v4.6.0`)** | **100% 실시간 K8s 읽기 전용 서비스 배치 맵(`/api/v1/cluster-monitor/services`)**: 레지스트리·스토리지(Longhorn/Postgres)·모니터링(DCGM/Prometheus/Node Probe)·GPU/스케줄러(DRA/Volcano/API)·네트워크·사용자 워크로드가 어느 노드에 어떤 포트/이미지로 올라가 있는지 노드별 배치 보드 & 검색 디렉터리로 시각화 + **실측 Longhorn 디스크·`DiskPressure` 경보·PVC/미회수 PV 관제(`/api/v1/cluster-monitor/storage`)** + **`SmartGpuAllocator` 작업당 GPU·CPU·RAM·스토리지(GiB) 통합 검증** |
| **실측 토폴로지 스케줄러 직결 · 서버/GPU별 그라파나 클릭 드릴다운 (`v4.5.0`)** | **프로메테우스+그라파나식 차분한 기본 `30s` 폴링(`Manual/15s/30s/1m/5m` · `15m/1h/6h/24h` 시간창)** 및 **서버별 컴팩트 카드 + GPU 클릭 드릴다운 패널(`/api/v1/cluster-monitor/nodes/{node}/history`: 해당 GPU만의 최근 SM%·VRAM%·온도·전력 시계열 + TFLOPS/메모리 대역폭/PCIe/NUMA 스펙)**, **`nvidia-smi topo -m`·DRA `pcieRoot`/`numaNode`·sysfs RDMA/NIC 실측 수집** 및 **`SmartGpuAllocator` 토폴로지-인식 배치(`NV18>NV4>PIX>PXB>PHB>SYS` 갱 최적 조합 + `NVIDIA-GB10`/`TITAN RTX`/`B200`/`RTX 5090` 실물 프로파일·`topology_evidence` UI 직결)** |
| **실제 K8s+DRA+DCGM 실시간 하드웨어 연동 · 상용급 UX/UI 대개편 (`v4.4.0`)** | **실제 K8s 노드·NVIDIA DRA `ResourceSlice`/`ResourceClaim`·`metrics-server`·라이브 `nvidia-dcgm-exporter` 프록시 통합 수집**(`● LIVE K8S + DRA + DCGM` vs `⚠ SIMULATED DEMO` 투명 배너, 0-GPU 컨트롤플레인·단일 GPU·이기종 GPU 자동 시각화), **5대 차트 Grafana 호버 크로스헤어·툴팁**, **JSON 대신 원클릭 액션 테이블(경보 Ack/Resolve · 좀비 GPU 레이더 · 프리셋 칩 & 할당 해제 · 캘린더 취소 · LLM/스케줄러/FinOps/IAM 시각 카드)**, **Overview 온보딩 체크리스트 · 영속 KO/EN 다국어 · 방향키 `⌘K` 커맨드 팔레트** |
| **라이브 스트리밍 관제 · 패브릭 토폴로지 SVG · 그룹형 콘솔 (`v4.3.0`)** | **상단 클러스터 선택 즉시 Grafana/Prometheus 스타일 SSE 실시간 스트리밍(`/api/v1/cluster-monitor/stream/telemetry`, 균형 2×2 + IB/NVLink 대역폭 차트, `5m/15m/1h` 시간창)**, **인터랙티브 SVG 패브릭 토폴로지 다이어그램(노드 간 `InfiniBand NDR 400G RDMA` vs `Ethernet 100G` 링크·대역폭 + 노드 내부 `NVSwitch 900GB/s` / 페어 `NVLink 600GB/s` / 듀얼 소켓 `PCIe Gen5` 배선 + `nvidia-smi topo -m` 매트릭스)**, **좌측 아코디언 그룹 사이드바 & 11개 전용 서브페이지 분리 (`gpuctl monitor clusters`, 총 246 확장 API)** |
| **자동 온보딩 · 클러스터 구성도 · 실시간 모니터링 (`v4.2.0`)** | **최초 관리자 미등록 시 즉시 관리자 생성 화면 자동 오픈 & 로그인 게이트(`/ui`, 비밀번호 확인 포함)**, **인터랙티브 클러스터 구성도(`Cluster → Zone/Rack → Node → GPU/NVLink/MIG/Pod`, Smart Allocator 실시간 병합, `/api/v1/cluster-monitor/topology|sync`, `gpuctl monitor topology`)**, **Zero-CDN 실시간 4대 시계열 SVG 모니터링 차트(SM%·VRAM·온도/전력·할당/경고/큐 + `5s/15s/30s` 자동 갱신, 총 244 확장 API)** |
| **3-Pane 상용 콘솔 & 사용자/권한 관리 허브 (`v4.1.0`)** | **GCP/Azure/Notion 스타일 3-Pane `/ui` 콘솔(라이트/다크 테마 전환 · 좌측 8대 도메인 네비게이션 사이드바 · 우측 접이식 AI 코파일럿 채팅/Live SSE/JSON 인스펙터 · 전용 로그인 모달)**, **PBKDF2-SHA256 로컬 사용자 계정·로그인/즉시 로그아웃 폐기·최초 관리자 부트스트랩(`/api/v1/auth/*`)**, **7대 프리셋 역할 기반 사용자 CRUD & IAM 자동 바인딩(`/api/v1/users/*`, `gpuctl users`, 총 242 확장 API)** |
| **지능형 자동 GPU 할당 & 실 실행 엔진 (`v4.0.0`)** | **워크로드 물리 기반 VRAM·TFLOPS·HBM 대역폭 자동 산정 + 라이브 클러스터 Best-Fit GPU 매칭·원자적 할당/반납(`/api/v1/allocator/*`, MIG 슬라이스·NVLink 갱 자동 선택, XID/고온/코든 노드 자동 제외, `gpuctl allocate`, MCP `gpu_smart_allocate_gpu`, 코파일럿 연동)**, **Zero-SSH 실 Kubernetes 액추에이터(`/api/v1/execution/k8s/apply|evict-pod|journal`, 안전 `dry_run` 기본값)**, **실 업스트림 추론 프록시 브리지(vLLM/TEI/Whisper/Flux/Eval 연결, `/api/v1/execution/upstreams`)**, **`platform_ext` 복합 인덱스 `(namespace, updated_at)` & 보존 기간 자동 GC(`/api/v1/ops/storage/*`, 234 확장 API)** |
| **자유도 · 활용성 · 확장 파워 (`v3.7.0`)** | **No-Code `IF-THEN` 이벤트 자동화 룰 엔진**, **사내 커스텀 블루프린트 마켓(파라미터 런처)**, **사내 AI 데모 앱 호스팅(Gradio/Streamlit/ComfyUI + Scale-to-Zero)**, **분산 GPU 배치 Map-Reduce(OCR/Whisper/임베딩/합성데이터)**, **멀티모델 VRAM Bin-Packing(최대 75% GPU 절감) & LoRA 핫스왑 LRU 풀**, **TTL 공유 스냅샷 & 1-Click Fork**, **캘린더 스마트 빈 슬롯 자동 추천**, **과제별 공식 인보이스(인쇄용 HTML + SHA-256) & 4-Eyes 크레딧 Top-Up 승인 (223 확장 API)** |
| **일상 UX · 폐쇄망 코파일럿 · 제로 마찰 DX (`v3.6.0`)** | **상용급 `/ui` 역할별 5대 탭 + `Ctrl+K` Command Palette + 한국어/English 실시간 전환**, **폐쇄망 한/영 자연어 코파일럿(`gpuctl ask` → 좀비 GPU·비용·3D 병렬화·예산·OOM 즉시 실행)**, **스마트 제출 어드바이저(`gpuctl estimate`: 최단 vs 오프피크 30% vs Spot 40% + 팀 예산 연동)**, **Zero-SSH IDE 연결 프로파일(`gpuctl connect`: VS Code/Cursor/`.devcontainer`/port-forward)**, **체크포인트 카탈로그·자동 보존 Prune·1-Click 재개/모델 승격**, **1-Click 6종 일괄 팀 온보딩(`gpuctl init-team` + 웰컴 킷, 201 확장 API)** |
| **자율 텔레메트리 운영 · Slurm 마이그레이션 · Eval 하네스 (`v3.5.0`)** | **Zero-SSH 라이브 텔레메트리 수집기(Helm CronJob) & 실시간 NOC SSE 스트림(`/api/v1/cluster-monitor/stream` + `/ui` Auto-Refresh)**, **Idle-GPU Auto-Reaper(유휴 경고→자동 회수, 리컨사일러 통합)**, **팀 월간 하드 예산 캡(`402` 차단/Spot 강등) & 일간 클러스터 다이제스트**, **Slurm `#SBATCH` 1-Click 마이그레이션(`gpuctl import-slurm`, Volcano/QuickRun 자동 변환)**, **SHA-256 캐시 커스텀 환경 레시피(Dockerfile + Rootless Kaniko Job)**, **모델·프롬프트 A/B Eval 하네스 & Canary 승격 게이트**, **Helm `values.schema.json` & 올그린 CI(193 확장 API)** |
| **라이브 클러스터 모니터링 & 관측 콘솔 (`v3.4.0`)** | **노드·GPU 텔레메트리 통합 수집 & DCGM Prometheus 병합(`/api/v1/cluster-monitor/*`)**, **인클러스터 K8s 노드 라이브 폴러(`/poll-k8s`)**, **할당-유휴 좀비 GPU 레이더(`/idle-radar` + 시간당 낭비 µC 추정)**, **내장 경보 센터(`NodeNotReady`/`XID`/`ECC`/`고온`/`유휴 낭비`, `Active→Ack→Resolved`)**, **120-포인트 시계열 이력 & Prometheus 5대 게이지**, **선택형 `/ui` Node×GPU 히트맵·SVG 스파크라인 콘솔**, **`gpuctl monitor`·Python/TS SDK·MCP 도구 3종**, **레거시 `v1.1`~`v1.3` 모듈 Scoped API Key(`gp_sk_...`) 전면 통합(180 확장 API)** |
| **멀티모달 · 자율 리컨사일러 · 엔터프라이즈 하드닝 (`v3.3.0`)** | **Anthropic `/v1/messages` 네이티브 SSE 스트리밍(`content_block_delta`)**, **Whisper 음성 인식(`/v1/audio/transcriptions`) & Flux/SDXL 이미지 생성(`/v1/images/generations`)**, **통합 백그라운드 자율 리컨사일러(`BackgroundReconcilerDaemon`: 쿼터 자동 만료 + GPU CronJob 자동 실행 + Autopilot)**, **Helm 14-패널 Grafana v3.3 대시보드 & Prometheus 경보**, **크로스-테넌트 보안 침투 검증 & `v1.1`~`v3.3` 전 버전 346/346 통합 인증(169 확장 API)** |
| **LLMOps · AI 거버넌스 · 용량 OS (`v3.2.0`)** | **버전형 프롬프트 레지스트리(Production/Canary 롤백) & 프로덕션 트레이스 → 1-Click SFT/DPO/GRPO 데이터 플라이휠**, **에이전트 Tool-Call 보안 가드레일(Deny/HITL 승인/SSRF·위험 인자 차단)**, **JSON Schema 검증·자동 복구 & 상태 저장형 `/v1/responses`**, **데이터셋 PII/중복 사전 감사 & End-to-End Model-Data 계보 그래프**, **저탄소 GPU CronJobs**, **하드웨어 Buy-vs-Burst ROI 손익분기 플래너**, **HMAC 서명 테넌트 DR 백업/복원**, **공개 상태 페이지 `/status` & 무의존 TypeScript SDK (`sdks/typescript`)** |
| **상용급 개발자 DX (`v3.1.0`)** | **원커맨드 `gpuctl run`/복제(`--clone`)**, **1-Click `gpuctl deploy hf://...`(VRAM·FP8/AWQ·TP 자동 산정 + `/v1` 즉시 등록)**, **`gpuctl context` 멀티 프로파일 & `gpuctl top`**, **공유 영구 볼륨(`volumes` RWX/스냅샷)**, **암호화 시크릿 금고(`secrets` + 로그 자동 마스킹)**, **실패 Job 원인 자동 진단기(`diagnose`: OOM/XID/NCCL/NaN → 해결 커맨드)**, **Anthropic `/v1/messages` & RAG `/v1/rerank` + API Key 하드 예산 캡(`402`)**, **폐쇄망 내장 실험 추적기(Run 메트릭·Diff)**, **개인 알림 구독·4-Eyes 임시 쿼터 증설·145개 확장 API 탐색기(`/api/v1/extensions/docs`) & `/ui` LLM Playground** |
| **자율 AI OS (`v3.0.0`)** | **라이브 NVIDIA DCGM Prometheus 파서 → K8s Node Cordon/Taint 액추에이션 브리지**, **GRPO/PPO-RLHF 멀티롤 배치 플래너**, **Model Factory 벤치마크 게이트 → 자동 Canary 승격**, **격리형 Warm Agent Sandbox 풀(Egress 차단)**, **선택형 `/ui` v3 Control Center(3D/GRPO·What-If·IAM 시뮬레이터·4-Eyes 승인함)**, **양방향 ChatOps(Slack/Discord 4-Eyes 승인 버튼)**, **멀티클러스터 페더레이션 글로벌 라우터(데이터 로컬리티·요금·탄소)**, **GitHub Actions Wheel & Helm OCI (`ghcr.io`) 자동 배포** |
| **AI 시스템 SOTA 알고리즘** | **P/D 분리·KV-Cache 압력 라우팅(DistServe)**, **한/영 시맨틱 프롬프트 유사도 캐시**, **TTFT/TPOT Holt 예측 오토스케일러**, **자동 3D 병렬화(`TP×PP×DP+ZeRO`) VRAM/MFU 플래너**, **Pollux Goodput 탄력 스케일러**, **Young-Daly 최적 체크포인트 주기**, **시간대별 전기요금·탄소 Temporal Shifting**, **SkyPilot 기대 비용 스팟 차익거래**, **CUSUM/MAD 사전 장애·Loss Spike 탐지기** |
| **지능형 스케줄링 & 워크플로** | **10종 선택형 스케줄링 알고리즘(`FIFO`/`Priority`/`DRF`/`Fair-Share Decay`/`SJF Fast-Lane`/`EASY Backfill`/`Tiresias 2D-LAS`/`Deadline EDF`/`Gavel 이기종 친화도`/`Multifactor`) + What-If 시뮬레이터**, **Slurm 스타일 Partition(큐)**, **긴급 큐 점프(Expedite + 월간 패스)**, **단계적 선점(`spot→borrowed→own_team→cross_team`) → 체크포인트 자동 재개**, **4-Eyes 자가 승인 차단 & 1-클릭 Replay**, **DAG 파이프라인(OOM 자동 복구)**, **Job Array(`0-99%8`)**, GPU 디프래그·쿼터 대여·노드 번인/스트래글러 검증 |
| **하이브리드 IAM & 보안** | **7개 프리셋 Managed Role + AWS 스타일 커스텀 정책(`Explicit Deny > Allow > Default Deny`, ABAC 조건, Permission Boundary, 권한 상승 방지)**, Zero-SSH, Scoped API Keys(`gp_sk_...`), CIDR IP Allowlist, 이미지 공급망 게이트(`@sha256`), 동적 `NetworkPolicy` + Confidential GPU, SIEM 감사 해시체인 & 1-클릭 SOC2/ISO27001 번들 |
| **LLM 추론 게이트웨이 Pro** | OpenAI 호환 API(`/v1/models`, `/v1/chat/completions`, `/v1/embeddings`, **50% 할인 비동기 `/v1/batches`**), **Redis 분산 0원 프롬프트 캐시 & 키별 RPM/TPM 쿼터**, 모델 폴백 체인, **Canary/Shadow A-B 모델 라우팅 및 자동 승격/롤백 평가**, Prefix-Cache Rendezvous 라우터, 멀티테넌트 LoRA(`base:adapter`), Scale-to-Zero, PII/시크릿 가드레일 |
| **멀티테넌시 & FinOps** | Org→Team→Project 계층 및 OIDC 그룹 자동 역할 매핑, 계층적 Fair-Share 탄력 차용·체크포인트 안전 회수, GPU SKU·야간/주말(30%)·스팟(40%)·MIG 비율 요금표, 월간 Chargeback JSON/CSV, MIG 적정 크기 어드바이저, 비용 급증·좀비 GPU 탐지, **탄소 인지(kWh/kgCO2e) FinOps 리포트** |
| **보안 & 컴플라이언스** | Zero-SSH 원칙, SHA-256 해시 저장 Scoped API Keys(`gp_sk_...`), 운영자 CIDR IP Allowlist 강제 미들웨어, 컨테이너 이미지 공급망 정책 게이트(`@sha256` 강제·`:latest` 차단), 동적 `NetworkPolicy` + Confidential GPU(`nvidia-cc`), 변조 방지 SHA-256 SIEM 감사 해시체인, **1-클릭 서명 SOC2/ISO27001 감사 번들**, 단기 `AccessLease` |
| **자율 운영 & 관측성** | **GitOps CRD Reconciler**(`GpuWorkspace`/`GpuReservation`/`ModelArtifact`), PostgreSQL `platform_ext` 다중 레플리카 영속화(+ SQLite WAL), **GPU 마이크로 프로파일링 병목 자동 진단**(DataLoader I/O vs NCCL vs VRAM), 네이티브 Prometheus `/metrics`(TTL 캐시·인증), W3C `traceparent`/OTLP 추적, 실시간 API SLO, DCGM XID 자가 치유, 유지보수 안전 드레인, HMAC Webhook/DLQ, 4-프로브 카오스 훈련, 하이브리드 버스팅 |
| **개발자 & AI 에이전트 DX** | **네이티브 JSON-RPC 2.0 MCP 서버(`gpuctl mcp-serve`)**, **3분 Zero-GPU 로컬 샌드박스(`docker-compose.demo.yml`)**, **`GpuCloud` 5줄 SDK + LangChain/ExperimentTracker 어댑터**, 원클릭 GPU 워크스페이스(**Pod 프로비저너 훅 & 인증 리버스 프록시 `/workspaces/{id}/proxy/`**), 공유 모델·데이터셋 아티팩트 레지스트리, 검증된 블루프린트, 헤드리스 `gpuctl`(`doctor` 포함) & 선택형 `/ui` 콘솔 |

---

## 전체 문서 목차 (Documentation Map)

### 사용자 & 운영 가이드 (`docs/guide/`)
- [5분 퀵스타트 (Quickstart)](docs/guide/quickstart.md)
- [ML 연구자 가이드 (Workspaces, Training, Calendar, Registry)](docs/guide/researcher-guide.md)
- [AI 앱 개발자 가이드 (OpenAI Gateway, Scoped Keys, LoRA, Guardrails)](docs/guide/ai-developer-guide.md)
- [실전 쿡북 (PyTorch 텔레메트리, RAG 백엔드, CI/CD, Webhook 검증, Chargeback 자동화)](docs/guide/cookbook.md)
- [지능형 스케줄러 10종 & 하이브리드 IAM 가이드 (EASY Backfill, Tiresias, EDF, Gavel, 7 프리셋 역할, AWS 스타일 정책)](docs/guide/iam-and-scheduler.md)
- [v2.1 고급 기능 가이드 (OpenAI 캐시/폴백/TPM·RPM, 스윕/Backfill, NetPol/SOC2 번들, 탄소 FinOps, `GpuCloud` SDK, GitOps CRDs)](docs/guide/v2-1-advanced.md)
- [운영자 설치·운영 가이드 (Helm Full/Headless, HA, Maintenance, DLQ, Bursting)](docs/guide/operator-deployment.md)
- [FinOps·멀티테넌시·보안 가이드 (Org/Team OIDC, Fair-Share, Chargeback, SIEM)](docs/guide/finops-and-security.md)
- [트러블슈팅 & 에러 코드 FAQ](docs/guide/troubleshooting.md)
- [로컬 개발 · 테스트 · 기여 가이드](docs/guide/contributing.md)

### 아키텍처 & 레퍼런스 (`docs/architecture/`, `docs/reference/`)
- [시스템 아키텍처 개요](docs/architecture/overview.md)
- [보안 모델 & 위협 대응 상세서](docs/architecture/security-model.md)
- [`gpuctl` CLI 전체 레퍼런스](docs/reference/cli-reference.md)
- [REST & OpenAI API 전체 레퍼런스](docs/reference/api-reference.md)
- [환경 변수 & Helm 설정 레퍼런스](docs/reference/configuration.md)

### 릴리스 노트 & 엔지니어링 기록
- **릴리스 노트**: [v4.14.0](docs/releases/v4.14.0.md) · [v4.13.1](docs/releases/v4.13.1.md) · [v4.13.0](docs/releases/v4.13.0.md) · [v4.12.0](docs/releases/v4.12.0.md) · [v4.11.0](docs/releases/v4.11.0.md) · [v4.10.0](docs/releases/v4.10.0.md) · [v4.9.0](docs/releases/v4.9.0.md) · [v4.8.0](docs/releases/v4.8.0.md) · [v4.7.0](docs/releases/v4.7.0.md) · [v4.6.0](docs/releases/v4.6.0.md) · [v4.5.1](docs/releases/v4.5.1.md) · [v4.5.0](docs/releases/v4.5.0.md) · [v4.4.0](docs/releases/v4.4.0.md) · [v4.3.0](docs/releases/v4.3.0.md) · [v4.2.0](docs/releases/v4.2.0.md) · [v4.1.0](docs/releases/v4.1.0.md) · [v4.0.0](docs/releases/v4.0.0.md) · [v3.7.0](docs/releases/v3.7.0.md) · [v3.6.0](docs/releases/v3.6.0.md) · [v3.5.0](docs/releases/v3.5.0.md) · [v3.4.0](docs/releases/v3.4.0.md) · [v3.3.0](docs/releases/v3.3.0.md) · [v3.2.0](docs/releases/v3.2.0.md) · [v3.1.0](docs/releases/v3.1.0.md) · [v3.0.0](docs/releases/v3.0.0.md) · [v2.5.0](docs/releases/v2.5.0.md) · [v2.4.0](docs/releases/v2.4.0.md) · [v2.3.0](docs/releases/v2.3.0.md) · [v2.2.0](docs/releases/v2.2.0.md) · [v2.1.0](docs/releases/v2.1.0.md) · [v2.0.0](docs/releases/v2.0.0.md) · [v1.5.0](docs/releases/v1.5.0.md) · [v1.4.0](docs/releases/v1.4.0.md) · [v1.3.0](docs/releases/v1.3.0.md) · [v1.2.0](docs/releases/v1.2.0.md) · [v1.1.0](docs/releases/v1.1.0.md) · [v1.0.0](docs/releases/v1.0.0.md)
- **운영 매트릭스 및 개발 상태**: [첫 팀 배포판 운영 가이드](docs/design/first-team-release-operations.md) · [현재 개발 상태](docs/design/status.md) · [이전 개발 이력 아카이브](docs/development-log-archive.md)
