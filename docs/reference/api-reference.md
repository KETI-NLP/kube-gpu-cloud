# REST & OpenAI API 전체 레퍼런스

모든 API는 HTTPS JSON을 기본으로 하며, 모든 응답에 W3C 분산 추적 헤더(`traceparent`, `X-Trace-Id`)가 포함됩니다.  
에러 응답은 표준 `Problem` 형식(`{"error": {"code", "message", "retryable", "correlation_id"}}`)을 따릅니다.

---

## 1. 공개 · 헬스 · 관측성 엔드포인트

| Method | Path | 인증 | 설명 |
|---|---|---|---|
| `GET` | `/health/ready` | 없음 | DB 스키마(`001..068`) 및 제어면 준비 상태 확인 |
| `GET` | `/version` | 없음 | 버전(`2.0.0`), 모드(`full`/`headless`), `ui_enabled`, `state_store_backend`, 활성 기능 목록 |
| `GET` | `/metrics` | 선택 (`GPU_PLATFORM_METRICS_TOKEN`) | Prometheus 메트릭 (HTTP 지연, DB 원장 KPI, OpenAI 토큰, DLQ, 캘린더, 아티팩트, 이상 탐지) |
| `GET` | `/ui` | 없음 *(비활성 가능)* | 선택형 All-in-One 웹 콘솔 (`GPU_PLATFORM_UI_ENABLED=false` 시 `404`) |
| `GET` | `/ui/auth/config` | 없음 *(비활성 가능)* | 브라우저 OIDC PKCE 공개 설정 |
| `GET` | `/api/v1/events/stream` | Bearer | 인증된 실시간 클러스터 KPI SSE 스트림 |

---

## 2. 인증 · API Keys · 조직/팀 RBAC

| Method | Path | 필요 권한 / 스코프 | 설명 |
|---|---|---|---|
| `GET` | `/api/v1/me` | Bearer | 현재 사용자 신원·프로젝트 조회 |
| `POST` | `/api/v1/api-keys` | Bearer | Scoped API Key(`gp_sk_...`) 발급 (원문 1회 반환) |
| `GET` | `/api/v1/api-keys` | Bearer | 테넌트 API 키 목록 (해시 비노출) |
| `POST` | `/api/v1/api-keys/{id}/rotate` | Bearer | 기존 키 폐기 + 동일 스코프 신규 키 발급 |
| `POST` / `DELETE` | `/api/v1/api-keys/{id}/revoke` (`/{id}`) | Bearer | API 키 즉시 폐기 |
| `POST` / `GET` | `/api/v1/orgs` | Admin / `ops:admin` | 조직 생성 및 목록 조회 |
| `POST` / `GET` | `/api/v1/orgs/{org_id}/teams` | Admin / `ops:admin` | 팀 생성(프로젝트·OIDC 그룹 연결) 및 목록 조회 |
| `POST` / `GET` | `/api/v1/orgs/oidc-mappings` | Admin / `ops:admin` | OIDC 그룹 → 역할 매핑 등록 및 조회 |
| `POST` | `/api/v1/orgs/oidc-resolve` | Admin / `ops:admin` | OIDC `groups` 클레임 → 실효 역할·팀·프로젝트 계산 |

---

## 3. OpenAI 호환 추론 게이트웨이

| Method | Path | 필요 스코프 | 설명 |
|---|---|---|---|
| `GET` | `/v1/models` | `inference:only` | 등록된 베이스 모델 및 LoRA 어댑터 목록 |
| `POST` | `/v1/chat/completions` | `inference:only` | 채팅 완성 (JSON / SSE 스트리밍, Prefix-Cache 라우팅, LoRA `base:adapter`, PII 가드레일, Scale-to-Zero) |
| `POST` | `/v1/embeddings` | `inference:only` | 텍스트 임베딩 생성 및 토큰 계측 |

---

## 4. 워크스페이스 · 블루프린트 · 캘린더 · 아티팩트 레지스트리

| Method | Path | 필요 스코프 | 설명 |
|---|---|---|---|
| `POST` / `GET` | `/api/v1/workspaces` | `workspaces:launch` | JupyterLab / VS Code GPU 워크스페이스 실행 및 목록 |
| `POST` | `/api/v1/workspaces/{id}/heartbeat` | `workspaces:launch` | 워크스페이스 GPU 사용률 하트비트 보고 |
| `POST` | `/api/v1/workspaces/{id}/stop` | `workspaces:launch` | 워크스페이스 스냅샷 후 안전 종료 |
| `GET` | `/api/v1/blueprints` | `blueprints:read` | 검증된 다이제스트 고정 워크로드 블루프린트 목록 |
| `POST` | `/api/v1/blueprints/{id}/preview` | `blueprints:read` | 평일 피크 vs 오프피크+스팟 비용 절감 시뮬레이션 |
| `POST` / `GET` | `/api/v1/reservations/calendar` | `calendar:book` | GPU 사전 예약(충돌 시 `409`) 및 목록 조회 |
| `GET` | `/api/v1/reservations/calendar/availability` | `calendar:book` | 특정 시간대·SKU 잔여 예약 가능 GPU 조회 |
| `POST` | `/api/v1/reservations/calendar/{id}/cancel` | `calendar:book` | 캘린더 예약 취소 |
| `POST` / `GET` | `/api/v1/artifacts` | `artifacts:write` / `artifacts:read` | 모델·데이터셋 등록(SHA-256 중복 제거) 및 검색 |
| `GET` / `DELETE` | `/api/v1/artifacts/{id}` | `artifacts:read` / `artifacts:write` | 아티팩트 상세 조회 및 삭제 |
| `POST` | `/api/v1/artifacts/{id}/sync-nodes` | `artifacts:write` | 대상 GPU 노드 로컬 캐시 1-클릭 프리워밍 |

---

## 5. 스케줄링 · MIG · 토폴로지 · 멀티클러스터 버스팅

| Method | Path | 필요 권한 / 스코프 | 설명 |
|---|---|---|---|
| `GET` | `/api/v1/fair-share` | Bearer | 계층적 Fair-Share 차용 가능 GPU 및 사용률 조회 |
| `GET` | `/api/v1/gpu/profiles` | Bearer | 지원 NVIDIA MIG & Fractional MPS 프로필 목록 |
| `POST` | `/api/v1/gpu/quote-slice` | Bearer | 슬라이스 비율 과금 견적 + DRA `ResourceClaim` CEL 스펙 |
| `POST` / `GET` | `/api/v1/cache/warm` (`/status`) | Bearer | 공유 모델 캐시 워밍 등록 및 현황 조회 |
| `POST` | `/api/v1/placement/plan` | Bearer | NVLink/IB/랙/캐시 인지 Gang 배치 계획 (유지보수 노드 자동 제외) |
| `POST` | `/api/v1/fleet/route` | Admin (CIDR 보호) | 온프렘 우선 → 정책 준수 최저가 클라우드 버스팅 라우팅 |

---

## 6. FinOps · 텔레메트리 · 보안 · 자율 운영

| Method | Path | 필요 권한 / 스코프 | 설명 |
|---|---|---|---|
| `GET` | `/api/v1/billing/rate-card` | `billing:read` | GPU SKU · 오프피크 · 스팟 요금표 |
| `GET` | `/api/v1/billing/report` | `billing:read` | 월간 Chargeback 정산 리포트 (`?month=YYYY-MM&fmt=json\|csv`) |
| `POST` | `/api/v1/finops/efficiency` | `monitoring:read` | 워크로드별 GPU 효율 진단 및 MIG 절감 추천 |
| `GET` | `/api/v1/monitoring/slo` | `monitoring:read` | 실시간 가용성 SLO · P95 지연 · 에러 버짓 · 번 레이트 |
| `POST` | `/api/v1/telemetry/ingest` | `telemetry:write` | 워크로드 GPU 텔레메트리·Loss·로그 수집 |
| `GET` | `/api/v1/telemetry/workloads/{id}` | `telemetry:read` | 워크로드 텔레메트리 시계열 요약 |
| `GET` | `/api/v1/telemetry/workloads/{id}/logs` | `telemetry:read` | 워크로드 로그 조회 (`?tail=100` 또는 `?stream=true` SSE) |
| `POST` | `/api/v1/telemetry/evaluate-anomalies` | `telemetry:read` | 비용 급증 & 좀비 GPU 이상 탐지 + Webhook 발송 |
| `POST` | `/api/v1/security/image-policy/evaluate` | Bearer | 컨테이너 이미지 공급망 정책 검증 |
| `GET` | `/api/v1/audit/export` | Admin (CIDR 보호) | SHA-256 해시체인 SIEM 감사 로그 내보내기 (`json`/`ndjson`) |
| `POST` | `/api/v1/gpu-health/evaluate` | Admin (CIDR 보호) | DCGM XID/ECC/온도 이상 평가 및 자가 치유 대피 |
| `GET` / `POST` | `/api/v1/autopilot/status` (`/tick`) | Admin (CIDR 보호) | 자율 운영 루프 상태 조회 및 수동 1틱 실행 |
| `POST` / `GET` | `/api/v1/ops/maintenance-windows` | Admin (CIDR 보호) | 유지보수 창 등록 및 목록/제외 노드 조회 |
| `POST` / `GET` / `DELETE` | `/api/v1/ops/webhooks` (`/{id}`, `/publish`) | Admin (CIDR 보호) | 이벤트 Webhook 구독 관리 및 발행 |
| `GET` / `POST` | `/api/v1/ops/webhooks/dlq` (`/{id}/replay`) | Admin (CIDR 보호) | Webhook Dead-Letter Queue 조회 및 재전송 |


---

## `v2.3` – `v3.3` 확장 API 카탈로그 (169+ 엔드포인트)

> [!TIP]
> 실행 중인 서버에서 **`GET /api/v1/extensions/docs`**(인터랙티브 탐색기) 또는 **`GET /api/v1/extensions/openapi.json`**(OpenAPI 3.1 JSON)을 열면 코어 `/openapi.json` 계약에 영향 없이 전체 169+ 확장 엔드포인트를 실시간으로 확인할 수 있습니다.  
> 공개 서비스 상태는 무인증 **`GET /status`**(HTML/JSON), TypeScript 클라이언트는 **`sdks/typescript/`**를 참고하세요.

| 도메인 | 주요 엔드포인트 | 설명 |
|---|---|---|
| **멀티모달 & 차세대 LLM 게이트웨이** | `POST /v1/messages` (JSON & SSE `stream: true`)<br>`POST /v1/responses`, `GET /v1/responses/{id}`<br>`POST /v1/rerank`<br>`POST /v1/audio/transcriptions`<br>`POST /v1/images/generations`<br>`PUT /api/v1/api-keys/{id}/budget` | Anthropic Messages(Claude Code/Cursor 네이티브 SSE), 상태 저장형 Responses, 한/영 RAG 리랭커, Whisper 음성 인식, Flux/SDXL 이미지 생성, API Key 하드 예산 캡(`402`) |
| **상용급 DX · 볼륨 · 시크릿 · 진단** | `POST/GET /api/v1/volumes`, `/{id}/snapshot`<br>`POST/GET /api/v1/secrets`, `/redact`<br>`POST /api/v1/quick/run`, `/{id}/clone`<br>`POST /api/v1/quick/deploy-model`<br>`POST /api/v1/diagnostics/analyze-failure` | RWX 공유 볼륨, HKDF+HMAC 암호화 시크릿 금고 + 로그 마스킹, 1-Click 코드 실행/복제, `hf://` 1-Click 자동 서빙, OOM/XID/NCCL 실패 원인 자동 진단 |
| **지능형 스케줄러 & 하이브리드 IAM** | `PUT/GET /api/v1/scheduler/policy`, `/partitions`, `/simulate`<br>`POST /api/v1/scheduler/jobs`, `/{id}/expedite`, `/approval`, `/replay`<br>`GET /api/v1/iam/roles`, `POST /api/v1/iam/policies`, `/evaluate` | 10종 스케줄러(EASY Backfill·Tiresias·EDF·Gavel 등), Slurm 파티션, 4-Eyes 승인, 하이브리드 IAM(7 프리셋 + AWS 정책 + Permission Boundary) |
| **AI 시스템 알고리즘 & 차세대 워크로드** | `POST /api/v1/serving/route-pd`, `/semantic-cache/*`, `/autoscale-slo`<br>`POST /api/v1/training/plan-3d-parallel`, `/goodput-scale`, `/checkpoint-interval`<br>`POST /api/v1/ai-workloads/grpo-plan`, `/model-factory`, `/sandboxes/*` | DistServe P/D 분리, 시맨틱 캐시, Holt SLO, 3D 병렬화, Pollux, Young-Daly, GRPO/RLHF 배치, Model Factory 자동 Canary 승격, 격리형 Warm Agent Sandbox |
| **LLMOps · AI 거버넌스 · 용량 · DR · 자율 운영** | `POST/GET /api/v1/llmops/prompts`, `/traces`, `/flywheel/export-dataset`<br>`POST /api/v1/guardrails/tools/evaluate`, `/validate-json`<br>`POST /api/v1/datasets/audit`, `GET /api/v1/lineage/trace/{id}`<br>`POST /api/v1/cronjobs`, `/capacity/roi-plan`, `/dr/export`, `/dr/import`<br>`POST /api/v1/actuation/dcgm-ingest`, `GET /api/v1/reconciler/status`, `POST /api/v1/reconciler/run-once`<br>`POST /api/v1/quota-requests`, `/notifications/subscriptions`, `/billing/executive-summary` | 프롬프트 레지스트리, SFT/DPO 데이터 플라이휠, Tool 가드레일(HITL), 데이터셋 PII/중복 감사, 계보 그래프, GPU CronJobs, Buy-vs-Burst ROI, HMAC DR 백업/복원, DCGM→K8s Node Taint, 백그라운드 자율 리컨사일러 |
| **라이브 클러스터 모니터링 (`v3.4.0`)** | `POST /api/v1/cluster-monitor/ingest`, `POST /api/v1/cluster-monitor/poll-k8s`<br>`GET /api/v1/cluster-monitor/overview`, `/nodes`, `/gpus`, `/events`, `/history`<br>`GET /api/v1/cluster-monitor/idle-radar`<br>`GET /api/v1/cluster-monitor/alerts`, `POST /alerts/{id}/ack`, `/resolve` | 노드·GPU 텔레메트리 통합 수집 & DCGM 병합, 인클러스터 K8s 노드 라이브 폴러, 할당-유휴 좀비 GPU 레이더, 120-포인트 시계열 이력, 내장 경보 센터 & 알림 연동 |
| **자율 텔레메트리 운영 · Slurm 이주 · Eval (`v3.5.0`)** | `GET /api/v1/cluster-monitor/stream`, `PUT/GET /reaper-policy`, `POST /reap-idle`, `GET /reap-history`, `POST /daily-digest`<br>`PUT/GET /api/v1/budgets/team-caps`, `POST /{team_id}/spend`, `POST /evaluate`<br>`POST /api/v1/migrate/slurm`<br>`POST/GET/DELETE /api/v1/environments`<br>`POST/GET /api/v1/evals/runs` | 실시간 NOC SSE 스트림, Idle-GPU Auto-Reaper(리컨사일러 연동), 팀 월간 예산 하드 캡(`402`/Spot 강등), 일간 다이제스트, Slurm `#SBATCH` 1-Click 변환, SHA-256 환경 레시피/Kaniko, 모델·프롬프트 A/B Eval 하네스 |
| **일상 UX · 코파일럿 · 체크포인트 · 팀 온보딩 (`v3.6.0`)** | `POST /api/v1/copilot/query`, `POST /api/v1/advisor/submit-plan`<br>`POST /api/v1/workspaces/{id}/connect-profile`<br>`POST/GET /api/v1/checkpoints/catalog`, `POST /prune`, `/{id}/resume`, `/{id}/promote-model`<br>`POST /api/v1/onboarding/bootstrap-team` | 폐쇄망 한/영 자연어 코파일럿, 최단/오프피크/Spot 스마트 제출 어드바이저, Zero-SSH VS Code/Cursor 연결 프로파일, 체크포인트 자동 보존/재개/모델 승격, 6종 일괄 1-Click 팀 온보딩 |
| **자유도 · 앱 호스팅 · VRAM 패킹 · 인보이스 (`v3.7.0`)** | `POST/GET/DELETE /api/v1/automations/rules`, `POST /evaluate`<br>`POST/GET/DELETE /api/v1/blueprints/custom`, `POST /{id}/launch`<br>`POST/GET/DELETE /api/v1/apps`, `POST /{id}/sleep`, `/wake`<br>`POST/GET /api/v1/batch-jobs`, `POST /{id}/advance`<br>`POST /api/v1/serving-fleet/pack`, `POST/GET /lora-pool`<br>`POST/GET /api/v1/shares`, `POST /{id}/fork`, `POST /api/v1/reservations/calendar/find-slots`<br>`POST/GET /api/v1/billing/invoices/*`, `/topup-requests` | IF-THEN 자동화 룰, 커스텀 블루프린트 마켓, AI 데모 앱 호스팅(Scale-to-Zero), GPU 배치 Map-Reduce, 멀티모델 VRAM Bin-Packing & LoRA 풀, TTL 공유 스냅샷/Fork, 스마트 빈 슬롯 추천, 과제별 인보이스 & 4-Eyes Top-Up (223 확장 API) |
| **지능형 자동 GPU 할당 & 실 실행 엔진 (`v4.0.0`)** | `POST /api/v1/allocator/match`, `POST /api/v1/allocator/allocate`, `POST /api/v1/allocator/release/{id}`, `GET /api/v1/allocator/allocations`<br>`POST /api/v1/execution/k8s/apply`, `POST /api/v1/execution/k8s/evict-pod`, `GET /api/v1/execution/k8s/journal`<br>`PUT/GET /api/v1/execution/upstreams`, `POST /api/v1/execution/upstreams/probe`<br>`GET /api/v1/ops/storage/stats`, `POST /api/v1/ops/storage/gc` | 워크로드 VRAM·TFLOPS 자동 산정 + 라이브 클러스터 Best-Fit GPU 매칭·원자적 할당/반납(MIG·NVLink), Zero-SSH 실 K8s 액추에이터, 실 업스트림 추론 프록시 브리지, `platform_ext` 저장소 통계·보존 GC (234 확장 API) |
| **로컬 인증 & 사용자/RBAC 디렉터리 (`v4.1.0`)** | `GET /api/v1/auth/status`, `POST /api/v1/auth/bootstrap-admin`, `POST /api/v1/auth/login`, `POST /api/v1/auth/logout`, `GET /api/v1/auth/me`<br>`GET/POST /api/v1/users`, `PATCH/DELETE /api/v1/users/{id}`, `POST /api/v1/users/{id}/reset-password` | PBKDF2-SHA256 로컬 로그인/세션 폐기, 최초 관리자 부트스트랩, 7대 역할 기반 사용자 CRUD & IAM 자동 바인딩 |
| **클러스터 토폴로지 & 4대 실시간 모니터링 (`v4.2.0`)** | `GET /api/v1/cluster-monitor/topology`, `POST /api/v1/cluster-monitor/topology/sync` | 계층형 `Cluster → Zone/Rack → Node → GPU/NVLink/MIG/Pod` 토폴로지 맵(K8s 노드·Pod + Smart Allocator 실시간 병합) 및 4대 시계열 텔레메트리 |
| **라이브 SSE 텔레메트리 & 패브릭 그래프 (`v4.3.0`)** | `GET /api/v1/cluster-monitor/clusters`, `GET /api/v1/cluster-monitor/stream/telemetry` | 멀티클러스터 선택, Grafana/Prometheus 스타일 실시간 SSE 텔레메트리 스트리밍, IB NDR/Ethernet·NVSwitch/NVLink/PCIe 패브릭 그래프 & `topo -m` 매트릭스 (총 **246** 확장 API) |
