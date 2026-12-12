# Kube GPU Cloud 문서 포털

**Kube GPU Cloud** (`KETI-NLP/kube-gpu-cloud`, `v4.14.0`) 공식 문서에 오신 것을 환영합니다.  
역할에 맞는 가이드를 선택해 시작하세요.

- **NEW (`v4.14.0` True Multi-Cluster Fleet Scheduler, Auto-Placement & Fleet Overview UI)**: [`SmartGpuAllocator` `cluster_id="auto"` 크로스-클러스터 최적 배치·장애 클러스터 자동 우회, 클러스터별 독립 스케줄러 큐·선점/체크포인트 자동 재개·RBAC 페일오버(`POST /api/v1/scheduler/failover`)·리컨사일러 자동 디스패치, `Workspaces`/`Calendar`/`K8s Execution` 멀티클러스터 RBAC 통일, `Overview` Multi-Cluster Fleet Overview 보드 & 4-클러스터/20-스레드 Race Condition 대규모 검증](releases/v4.14.0.md)

- **NEW (`v4.13.1` Multi-Persona RBAC, Ownership Isolation & Live IAM Hardening)**: [실환경 8대 역할 적대적 컴퓨팅 테스트로 발견한 6대 보안·거버넌스 결함 전면 수정 — 권한 상승 차단(`403`)·타인 자원 소유권 보호(`403 OwnershipViolation`)·`SmartGpuAllocator` `allowed_skus` 강제·스케줄러 자동 비용 추정(`402` 예산 우회 차단)·AWS 커스텀 IAM `Explicit Deny` 전 API 실시간 강제·OpenAI `403` 정렬](releases/v4.13.1.md)

- **NEW (`v4.13.0` Human-Centered UI/UX Visual Overhaul)**: [실화면 1440×900 스크린샷 감사 기반 7대 시각·UX 전면 개선 — 상단바 1줄 고정, Copilot 기본 접힘(+320px), 5-KPI 1행 정렬, 토폴로지 SVG 텍스트 겹침 0, `Connect AI Agent` 상단 Step 2 JSON & 폐기/세션 키 숨김, `Smart GPU Allocator` 라벨 폼, `Services` 3열 스크롤 카드, `Users` 클러스터 배지·가로 액션 & 한/영 `I18N` 확장](releases/v4.13.0.md)

- **NEW (`v4.12.0` Multi-Cluster Per-Cluster RBAC, Spinner/Toast UX & Remote Fail-Fast)**: [유저/가드레일별 허용 클러스터(`allowed_clusters`) 및 클러스터별 역할 오버라이드(`cluster_roles`: 조회 전용 `Viewer`/`Researcher`/`Deny`, 전 구간 `403 ClusterAccessDenied`), 전역 토스트 알림·인라인 로딩 스피너·원격 `Unreachable` 3.5초 Fail-Fast & Helm `externalClustersEgressCidrs`](releases/v4.12.0.md)

- **NEW (`v4.11.0` True Multi-Cluster Remote Kubeconfig Polling & Strict Guardrail Closure)**: [등록된 외부 `kubeconfig` 클러스터 실시간 토폴로지·서비스·스토리지·Zero-SSH 파드 로그 폴링(`?cluster_id=...` 및 원격 `/mcp` 지원), 할당기·스케줄러 합산 `max_concurrent_gpus` 차단(`403`) 및 자동 지출 집계 `personal_budget_microcredits` 개인 예산 상한(`402`) 완결](releases/v4.11.0.md)

- **NEW (`v4.10.0` 3-Layer Teams, OpenRouter-Style Guardrails & Modal User Hub)**: [팀 월간 예산 + OpenRouter 스타일 재사용 가드레일(최대 GPU/허용 SKU/위험 MCP 도구 차단/예산 상한) + 모달 기반 `Users, Teams & Guardrails` 3-탭 허브 + 할당기/스케줄러/원격 `/mcp` 실시간 강제 적용 & 무모킹 실클러스터 Day-0→Day-1 E2E 검증](releases/v4.10.0.md)

- **NEW (`v4.9.0` Role-Aware Admin/User Lifecycle UX & Self-Service Account Security)**: [역할 인식 사이드바(일반 유저 관리자 메뉴 자동 숨김)·Admin Day-0 vs Researcher Day-1 맞춤 대시보드, 본인 비밀번호 변경(`POST /api/v1/auth/change-password`) & 내 계정 모달, 관리자 임시 비밀번호 자동 생성·1-Click 웰컴 초대장 복사, `Connect AI Agent` 내 본인 MCP 키 관리(회전/폐기) 및 한/영 `i18n`·`⌘K` 완비](releases/v4.9.0.md)

- **NEW (`v4.8.0` Kubeconfig Cluster Registry, Self-Service Keys & Remote HTTP `/mcp`)**: [UI/API/CLI `kubeconfig` 멀티클러스터 등록·암호화 저장·연결 테스트(`/api/v1/clusters/*`), 일반 유저 권한 범위 내 셀프서비스 개인 API 키 발급, 서버 내장 원격 Streamable HTTP MCP(`POST /mcp`·`GET /mcp/info`) 및 AI 에이전트 원클릭 연결 허브(`Connect AI Agent`)](releases/v4.8.0.md)

- **NEW (`v4.7.0` Visual GPU Reservation Calendar, Live Queue Board & Zero-SSH Pod Log Viewer)**: [주간 타임라인·월간 그리드·리스트 3-View 비주얼 GPU 예약 캘린더(빈 슬롯 클릭 예약 + 오프피크 30% + 스마트 빈 슬롯), 실시간 스케줄러 큐 & 1-Click 승인/긴급 점프 보드, Zero-SSH 읽기 전용 파드 로그 모달(`/api/v1/cluster-monitor/pods/{ns}/{pod}/logs`), 실측 SKU 자동 동기화 및 전 페이지 시각 카드 UX 개선](releases/v4.7.0.md)

- **NEW (`v4.6.0` Cluster Services Placement Map & Storage-Aware Scheduling)**: [레지스트리·스토리지·모니터링·스케줄러 실시간 노드별 배치 맵(`/api/v1/cluster-monitor/services`), Longhorn 물리 디스크·`DiskPressure` 경보·미회수 PV 관제(`/api/v1/cluster-monitor/storage`), 작업당 GPU·CPU·RAM·스토리지(GiB) 통합 스케줄링](releases/v4.6.0.md)
- **NEW (`v4.5.1` Zero-Guesswork Observed Topology & Node Probe DaemonSet)**: [추측 IB/10G 제거, 실제 `ACTIVE+LinkUp` IB/RDMA 및 `carrier=1` 이더넷 실측 프로브 데몬셋(`gpu-platform-node-probe`)·1GbE 스케줄러 반영](releases/v4.5.1.md)
- **NEW (`v4.5.0` Topology-Aware Scheduler & Per-Server/GPU Grafana Drill-Down)**: [프로메테우스+그라파나식 차분한 `30s` 주기 + 서버/GPU 클릭 드릴다운 시계열(`/api/v1/cluster-monitor/nodes/{node}/history`), 실측 `nvidia-smi topo -m`·DRA `pcieRoot`/`numaNode`·RDMA 토폴로지를 `SmartGpuAllocator` 최적 배치에 직결](releases/v4.5.0.md)
- **NEW (`v4.4.0` Real Live K8s + DRA + DCGM Telemetry & Commercial UX/UI Overhaul)**: [실제 K8s 노드·NVIDIA DRA·`metrics-server`·라이브 DCGM 텔레메트리 실시간 연동, Grafana 호버 크로스헤어 툴팁, 원클릭 액션 테이블(경보 Ack/Resolve · 할당 해제 · 캘린더 취소 · 프리셋 칩), 온보딩 체크리스트, 영속 KO/EN i18n & 방향키 `⌘K` 커맨드 팔레트](releases/v4.4.0.md)
- **NEW (`v4.3.0` Live Streaming Telemetry, Visual Fabric Topology & Grouped Console)**: [클러스터 선택 즉시 Grafana/Prometheus 스타일 SSE 실시간 스트리밍(2×2 + IB/NVLink 차트), 인터랙티브 SVG 패브릭 구성도(InfiniBand NDR 400G / Ethernet 100G + NVSwitch / Pairwise NVLink / Dual-NUMA PCIe + `nvidia-smi topo -m` 매트릭스) 및 좌측 아코디언 그룹 11개 전용 서브페이지(`/api/v1/cluster-monitor/clusters|stream/telemetry`, 246 확장 API)](releases/v4.3.0.md)
- **Auto-Onboarding, Cluster Topology & Real-Time Monitoring (`v4.2.0`)**: [최초 접속 즉시 관리자 생성·로그인 게이트, 인터랙티브 클러스터 구성도(`Cluster → Zone/Rack → Node → GPU/NVLink/MIG/Pod` + K8s/Smart Allocator 실시간 병합), Zero-CDN 4대 시계열 SVG 모니터링 차트(`/api/v1/cluster-monitor/topology|sync`, `gpuctl monitor topology`, 244 확장 API)](releases/v4.2.0.md)
- **Enterprise 3-Pane Console & User/IAM Hub (`v4.1.0`)**: [GCP/Azure/Notion 스타일 3-Pane 웹 콘솔(라이트·다크 테마 전환, 좌측 8대 도메인 사이드바, 우측 AI 코파일럿 채팅·Live SSE·JSON 인스펙터, 전용 로그인 모달) 및 PBKDF2 로컬 사용자·세션·7대 역할 RBAC 디렉터리(`/api/v1/auth/*`, `/api/v1/users/*`, `gpuctl users`, 242 확장 API)](releases/v4.1.0.md)
- **Intelligent Auto-Allocator & Real Execution Engine (`v4.0.0`)**: [워크로드 VRAM·TFLOPS 물리 계산 + 라이브 클러스터 Best-Fit 자동 GPU 매칭/원자적 할당(`gpuctl allocate` · MCP `gpu_smart_allocate_gpu` · MIG/NVLink 자동 선택 · 폐쇄망 코파일럿 연동), Zero-SSH 실 Kubernetes 액추에이터(`/api/v1/execution/k8s/*`), 실 업스트림 추론 프록시 브리지(`/api/v1/execution/upstreams`), `platform_ext` 복합 인덱스 및 보존 기간 GC(`/api/v1/ops/storage/*`, 234 확장 API)](releases/v4.0.0.md)
- **Freedom, Versatility & Everyday Power (`v3.7.0`)**: [No-Code `IF-THEN` 이벤트 자동화 룰, 사내 커스텀 블루프린트 마켓, 사내 AI 데모 앱 호스팅(Gradio/Streamlit/ComfyUI + Scale-to-Zero), 분산 GPU 배치 Map-Reduce, 멀티모델 VRAM Bin-Packing & LoRA 핫스왑, 1-Click 공유 스냅샷/Fork, 캘린더 스마트 빈 슬롯 추천, 과제별 공식 인보이스(인쇄용 HTML + SHA-256) & 4-Eyes 크레딧 Top-Up 승인(223 확장 API)](releases/v3.7.0.md)
- **Everyday UX & Zero-Friction Developer Suite (`v3.6.0`)**: [`/ui` 역할별 5대 탭·`Ctrl+K` Command Palette·한/영 전환 토글, 폐쇄망 한/영 자연어 코파일럿(`gpuctl ask`), 스마트 제출 비용·탄소 어드바이저(`gpuctl estimate`), Zero-SSH IDE 연결 프로파일(`gpuctl connect` — VS Code/Cursor/`.devcontainer`), 체크포인트 카탈로그·자동 보존 Prune·1-Click 재개/모델 승격, 6단계 일괄 1-Click 팀 온보딩(`gpuctl init-team`, 201 확장 API)](releases/v3.6.0.md)
- **Autonomous Telemetry Ops, Researcher Migration & Eval Harness (`v3.5.0`)**: [Zero-SSH 라이브 텔레메트리 수집기(Helm CronJob)·실시간 NOC SSE 스트림(`/stream`)·Idle-GPU Auto-Reaper(리컨사일러 연동), 팀 월간 하드 예산 캡(`402` 차단/Spot 강등) & 일간 클러스터 다이제스트, Slurm `#SBATCH` 1-Click 마이그레이션(`gpuctl import-slurm`), SHA-256 캐시 커스텀 환경 레시피/Rootless Kaniko, 모델·프롬프트 A/B Eval 하네스 & Canary 게이트, Helm `values.schema.json` & 올그린 CI(193 확장 API)](releases/v3.5.0.md)
- **Live Cluster Monitoring & Observability Console (`v3.4.0`)**: [실시간 노드·GPU 히트맵 & SVG 스파크라인 콘솔(`/ui`), 인클러스터 K8s 노드 라이브 폴러(`/api/v1/cluster-monitor/poll-k8s`), 할당-유휴 좀비 GPU 레이더(`/idle-radar`), 내장 경보 센터(`Active→Ack→Resolved`), 120-포인트 시계열 이력, Prometheus 5대 게이지, `gpuctl monitor`·SDK·MCP 및 레거시 `v1.1`~`v1.3` Scoped API Key 통합 지원(180 확장 API)](releases/v3.4.0.md)
- **Production Hardening & Multimodal (`v3.3.0`)**: [Anthropic `/v1/messages` 네이티브 SSE 스트리밍, Whisper 음성(`/v1/audio/transcriptions`)·Flux 이미지(`/v1/images/generations`) 멀티모달 게이트웨이, 통합 백그라운드 자율 리컨사일러 데몬, Helm 14-패널 Grafana v3.3 대시보드 & 경보, 크로스-테넌트 보안 침투 & 전 버전(`v1.1`~`v3.3`) 346/346 통합 인증](releases/v3.3.0.md)
- **LLMOps Flywheel & Governance (`v3.2.0`)**: [프로덕션 프롬프트 레지스트리·트레이스·1-Click SFT/DPO 데이터 플라이휠, 에이전트 Tool 보안 가드레일·JSON Schema 검증·상태 저장형 `/v1/responses`, 데이터셋 PII/중복 감사·Model-Data 계보 그래프, GPU CronJobs·Buy-vs-Burst ROI 플래너·서명된 DR 백업/복원, 공개 `/status` & 무의존 TypeScript SDK](releases/v3.2.0.md)
- **Commercial DX (`v3.1.0`)**: [원커맨드 `gpuctl run`/`deploy hf://...`/`context`/`top`, 공유 볼륨 & 암호화 시크릿 금고(로그 자동 마스킹), 실패 원인 자동 진단기, Anthropic `/v1/messages` & RAG `/v1/rerank` + API Key 하드 예산 캡, 폐쇄망 실험 추적 & Diff, 개인 알림·4-Eyes 임시 쿼터 요청, 165개 확장 API 전용 Swagger(`/api/v1/extensions/docs`)](releases/v3.1.0.md)
- **Autonomous AI OS (`v3.0.0`)**: [라이브 DCGM→K8s Node Taint 액추에이션, GRPO/RLHF 배치 플래너, Model Factory 자동 Canary 승격 게이트, 격리형 Warm Agent Sandbox 풀, 선택형 `/ui` v3 Control Center, 양방향 ChatOps & 멀티클러스터 페더레이션, Helm OCI 자동 배포](releases/v3.0.0.md)
- **AI 알고리즘 (`v2.5.0`)**: [AI 시스템 SOTA 알고리즘 9종 — P/D 분리·KV-Cache 라우팅, 시맨틱 캐시, Holt SLO 오토스케일러, 자동 3D 병렬화(`TP×PP×DP+ZeRO`), Pollux Goodput, Young-Daly 체크포인트, 시계열 전기요금/탄소 시프팅, 스팟 차익거래, CUSUM/MAD 사전 장애 탐지](releases/v2.5.0.md)
- **스케줄러 & IAM (`v2.4.0`)**: [지능형 스케줄러 10종 & 하이브리드 IAM(7 프리셋 역할 + AWS 스타일 정책·4-Eyes·Permission Boundary)](guide/iam-and-scheduler.md)
- **GPU 없이 3분 로컬 체험**: 저장소 루트에서 `docker compose -f docker-compose.demo.yml up --build` 실행 후 `http://localhost:8000/ui` 접속 ([v2.2.0 릴리스 노트](releases/v2.2.0.md))
- **처음 써보기 (5분 완성)**: [5분 퀵스타트](guide/quickstart.md)
- **v2.1–v2.2 고급 기능**: [OpenAI 캐시/폴백/Batch/Canary·GitOps Operator·병목 프로파일러·MCP 서버·SOC2 번들·탄소 FinOps·`GpuCloud` SDK](guide/v2-1-advanced.md)
- **ML 연구자 · 엔지니어**: [연구자 가이드](guide/researcher-guide.md) (Workspaces, 분산 학습, 캘린더 예약, 아티팩트 레지스트리)
- **AI 앱 개발자**: [AI 앱 개발자 가이드](guide/ai-developer-guide.md) (Scoped API Key, OpenAI SDK, LoRA, PII 가드레일)
- **플랫폼 · 인프라 운영자**: [운영자 설치·운영 가이드](guide/operator-deployment.md) (Helm Full/Headless, `platform_ext`, HA, 유지보수, DLQ)
- **FinOps · 보안 관리자**: [FinOps & 보안 가이드](guide/finops-and-security.md) (Org/Team OIDC, Fair-Share, Chargeback, SIEM)
- **실전 코드 레시피**: [End-to-End 쿡북 (PyTorch · RAG · CI/CD · Webhook · Chargeback)](guide/cookbook.md)
- **아키텍처 & 보안**: [시스템 아키텍처](architecture/overview.md) · [보안 모델 & 위협 대응](architecture/security-model.md)
- **레퍼런스 & 개발**: [`gpuctl` CLI](reference/cli-reference.md) · [REST & OpenAI API](reference/api-reference.md) · [환경 변수 & Helm 설정](reference/configuration.md) · [트러블슈팅](guide/troubleshooting.md) · [로컬 개발 & 기여](guide/contributing.md)
