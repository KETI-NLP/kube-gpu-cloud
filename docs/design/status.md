# 공용 GPU 플랫폼 현재 개발 상태

## 2026-12-07 첫 팀 배포판 실환경 검증 완료

| 단계 | 확인한 결과 | 비고 |
|---|---|---|
| `1f2b89c1` 재입장 및 보류 보존 | 보존된 두 GPU 취소 서명(`LWS UID 243cfc30`, 사고 `6ebc157f`)으로 독립 재입장 심사(`83bd3129-c756-45fa-afd6-60b509c2ed7c`) 완료. 기존 4건의 사고 보류 합계 **4,080 µC**(`Unknown`, `finalized=0`) 전후 무변경 보존. | 공식 사고 처분 전까지 임의 해제 없음. |
| 계측기 준비 Job HTTP 422 수정 | `deploy/runtime-observer-installer/templates/workload-access.yaml`에서 Kubernetes v1.35 `ValidatingAdmissionPolicy`의 `paramKind`를 `v1/PodTemplate` 앵커(`gp-meter-s1-<requestUID>`)로 전환(`parameterNotFoundAction: Deny`, `failurePolicy: Fail` 및 노드 SA Pod/Job 생성 권한 0 유지). `installer-network.yaml`에 Canal post-DNAT API egress 규칙 추가, `scripts/verify_meter_workload_gate.py`로 설치 SA 허용/거절 사전 검증 및 실환경 HTTP 422 0건 입증. | 예약 생성 전 사전 검증 단계로 통합. |
| 단일 LWS GPU 실행·반환·정산 | 승인된 단일 LWS(`deployment_id: ca477f70-784d-4583-b2a2-84a043a3d893`, `group_id: e81b1335-8d6c-4c45-9877-547da6068da3`, `LWS UID: 4a7be4f5-220a-4519-bd6d-71081e8c4885`)에서 예약 전 S1 두 건 재조회 일치(`99c8fa18`, `sha256: 7d9f8139...`), 양 노드(`workstation1` amd64 + `spark-6bd6` arm64) GPU 참여 및 계산 결과 **`9.0`**(`invocation_id: 9567848b`), 정상 종료, 두 노드 DRA 반환 서명(`19cbe337`, `2a2eda8c`), 실측 시간 비영 원장 차감(`470.919s` -> `471 µC`, `550.736s` -> `551 µC`, 합계 **`1,022 µC`**, 누적 `3,398 µC`), 잔여 예약·보류 해제(`settlement_id: e91eaa24`, `Settled`, `release_verified=true`, `reserved.gpu=0`), 중복 보고 재전송 멱등성(중복 차감 0) 입증. | 임시 쿼터·정책·드라이버·VAPBinding·관측기·게이트웨이·OIDC·퇴역 PVC 전량 원복 완료. |
| 다중 노드 학습·사용자 CLI·장애 복구 | 같은 클러스터에서 Volcano 2노드 학습(`dec07a1002`: `weight=1.75`, `2.625` 정확 일치, SDK 진행률/ETA·공식 CLI 검증) 및 장애/취소/타임아웃/에이전트 재시작 매트릭스(`dec07b2003`) 통과. 실환경 파일럿 공식 CLI(`whoami`, `serving`, `credit`, `quota`, `usage`), 역할 경계/정책 차단 거절, `AccessLease` 생명주기(`43825422`: `Requested -> Approved -> Revoked`), `gpu-platform-worker` 실 Pod 재시작 무중복 차감 확인. | `GET /api/v1/credit/entries`의 `IncidentDisposition` 스키마 수정 반영. |
| 백업·격리 복원 및 운영 문서 | 실운영 `postgres-0`(`gpu_platform_pilot`) `pg_dump -Fc`(`6,426,477` bytes, `1.553s`) -> 격리 일회용 `/tmp` PostgreSQL 복원(`4.070s`) 전 항목 100% 일치(보존 DB 미접촉). 운영·사용자 가이드 및 지원 매트릭스([first-team-release-operations.md](first-team-release-operations.md)) 작성. | 후보 커밋 고정 및 전체 회귀 검증 완료. |
| `v1.0.0-rc1` 이미지 롤아웃·보완 완료 | 신규 `pilot-runtime` 이미지(`127.0.0.1:31547/gpu-platform/pilot-runtime@sha256:68dbd6bf...`)를 `gp-controller-registry`로 푸시 후 공식 CAS 롤아웃(`update_release_pilot_runtime.py`, 영수증 `e3ef9910...`)으로 `gpu-platform-api`/`worker`/`serving-scope-worker` 무중단 교체 완료(실운영 DB 크레딧 원장 45건 `Charge 4`·`Grant 13`·`IncidentDisposition 28` 네이티브 검증). `AccessLease` 단기 클러스터 세션 실환경 검증(`validate_cluster_sessions_live.py`, `lease_id: 14829936`, TTL ≤ 60초, 폐기 403/401, 잔여 객체 0), 퇴역 캐시 PVC 회수 도구(`scripts/cleanup_retired_serving_pvcs.py`)·동적 API 엔드포인트 폴백 추가, 전체 저장소 `mypy` 928개 파일 0오류 및 핵심 248개 파일 회귀 5,264/5,264 통과 달성. | 추가 보완 항목 전량 완료. |
| `v1.0.0-rc2` 사용성·관측성·대규모 부하 업그레이드 및 라이브 롤아웃 | 네이티브 Prometheus `/metrics`(UUID 정규화·히스토그램·실 DB KPI) + 전역 Per-Client 토큰 버킷 Rate Limiter(`GPU_PLATFORM_RATE_LIMIT_RPM=600`, `BURST=120`) + 내장 무의존 웹 대시보드(`GET /ui`, strict CSP) + CLI `--output table` + CloudNativePG 3-노드 HA Helm 템플릿(`deploy/gpu-platform/templates/cnpg.yaml`, CA 검증 `ServiceMonitor`) + 80-GPU(10노드 × 8-GPU) 100건 동시 부하 테스트(`reserved=80/80, queued=20, 5xx=0, wall=0.87s, p50=129.7ms, p95=210.1ms`) 구현·검증 완료. 신규 `v1.0.0-rc2` 이미지(`127.0.0.1:31547/gpu-platform/pilot-runtime@sha256:e613be5d...`, `release.json` `sha256:46f9d172...`)를 공식 CAS 롤아웃(영수증 `9c730b47...`)으로 실클러스터에 무중단 적용하고 라이브 `/metrics`(`db_scrape_ok 1`, `charged 3398`, `unknown_holds 9/9180`), `/ui`(200 OK), `gpuctl --output table cluster preflight` 검증 완료. | `ruff`/`mypy`(934 파일 0오류)·OpenAPI·Proto·설계 검증 통과. |
| `v1.0.0-rc3` 엔터프라이즈 마감 4종 완료 및 라이브 롤아웃 | ① `/metrics` TTL 캐싱(`CachedDbMetricsScraper`)·선택적 `GPU_PLATFORM_METRICS_TOKEN` 인증·무의존 RESP2 분산 `RedisRateLimiter`(다중 레플리카 공유 제한·로컬 폴백)·인증된 SSE 스트림(`/api/v1/events/stream`) ② `gpuctl login`(OIDC RFC 8628 Device Code + S256 PKCE, `0600` 토큰 저장) 및 인터랙티브 `/ui`(작업 제출/취소, `AccessLease` 요청/승인/폐기, 실시간 SSE 피드) ③ Helm 운영 번들(`PrometheusRule` 비즈니스 경보 4종, Grafana 8-패널 대시보드 ConfigMap, 퇴역 PVC 회수 `CronJob`, CNPG `ScheduledBackup` WAL PITR + PgBouncer `Pooler`, `cert-manager` API/DB TLS 인증서) ④ CI Sigstore Cosign 무키 서명·CycloneDX SBOM·Build Provenance 완성. `v1.0.0-rc3`(`sha256:63a004a4...`, 영수증 `292f1e33...`) 라이브 롤아웃 및 `/metrics` TTL 캐시 히트(`cached 0 -> 1`)·인터랙티브 `/ui`·SSE 401 인증 검증 완료. | `mypy` 935 파일 0오류, `helm lint`, 283/283 테스트 통과. |
| `v1.0.0-rc4` 분산 추적·SIEM 해시체인·브라우저 SSO·안전 선점·멀티클러스터 플릿 완료 | ① W3C `traceparent`/`X-Trace-Id` 전파·`Problem.correlation_id` 1:1 상관·OTLP/HTTP 비동기 익스포트(`tracing.py`) ② SHA-256 변조 방지 감사 해시체인 내보내기(`/api/v1/audit/export`, 운영자 RBAC)·HMAC-SHA256 SIEM 웹훅/NDJSON 전달(`audit_sink.py`) ③ `/ui` 브라우저 네이티브 WebCrypto S256 PKCE SSO(`/ui/auth/config`, 동적 CSP) + 운영자 감사 해시체인 패널 ④ `Complete` 체크포인트 검증 기반 안전 선점 코디네이터(`preemption.py`, 미체크포인트 워크로드 보호) ⑤ 멀티클러스터 용량·준비 상태 집계 CLI(`gpuctl cluster fleet`, `--output table`/`json`) 완성. `v1.0.0-rc4`(`sha256:16067a2f...`, 영수증 `5281a1fb...`) 4회 연속 무중단 CAS 라이브 롤아웃 및 라이브 `traceparent`·`/ui`·`/api/v1/audit/export` 401·`gpuctl cluster fleet` 검증 완료. | `mypy` 938 파일 0오류, 288/288 테스트 통과. |
| **`v1.0.0` GA 공식 릴리스 고정 및 실클러스터 배포 완료** | `GET /version` 릴리스 메타데이터·`/ui` 버전 배지 연동, Helm 차트(`deploy/gpu-platform` `1.0.0`)·CLI·CI 기본 태그 `v1.0.0` 승격, 공식 릴리스 노트([v1.0.0.md](../releases/v1.0.0.md)) 작성 완료. 공식 `v1.0.0` GA 이미지(`127.0.0.1:31547/gpu-platform/pilot-runtime@sha256:5e010e7c...`, `release.json` `sha256:5626b751...`, CAS 롤아웃 영수증 `393237f0...`)를 5회 연속 무중단 롤아웃으로 실클러스터에 배포하고 라이브 `/health/ready`·`/version`·`/metrics` 캐시·`/ui`·인증 경계·DB 무결성(보류 9건/9,180µC·누적 차감 3,398µC 보존) 및 `v1.0.0` 주석 태그 고정 완료. | 공식 GA 릴리스 완료. |
| **`v1.1.0` 3대 마일스톤(Fair-Share·OpenAI 게이트웨이·DCGM 자가 치유) 배포 완료** | ① 계층적 Fair-Share 탄력 쿼터 차용·체크포인트 안전 회수(`GET /api/v1/fair-share`, `reclaim_borrowed_gpus`) + 프로젝트 예산 80%/95% HMAC Webhook 알림 ② OpenAI 호환 추론 게이트웨이(`/v1/models`, `/v1/chat/completions` JSON/SSE 스트리밍, `/v1/embeddings`) + 토큰 계측(`/metrics` `gpu_platform_openai_*`) + Scale-to-Zero 자동 기동/회수 ③ DCGM NVIDIA XID/ECC/온도 감지기(`POST /api/v1/gpu-health/evaluate`) + Zero-SSH 노드 격리·체크포인트 자가 치유 대피(`heal_unhealthy_nodes`) 구현 및 릴리스 노트([v1.1.0.md](../releases/v1.1.0.md)) 작성. `v1.1.0` 이미지(`sha256:d47af3da...`, 영수증 `1dbd4d99...`) 6회 연속 무중단 CAS 라이브 롤아웃 및 라이브 검증 완료. | `mypy` 941 파일 0오류, 292/292 통과, `v1.1.0` 태그 고정. |
| **`v1.2.0` 3대 마일스톤(GPU 워크스페이스·월간 Chargeback·Autopilot 자율 루프) 배포 완료** | ① 원클릭 Zero-SSH GPU 워크스페이스(JupyterLab/VS Code, `/api/v1/workspaces`) + 유휴 GPU 자동 스냅샷·회수(`reconcile_idle`) ② GPU SKU/야간·주말(30%)/스팟(40%) 차등 요금표(`/api/v1/billing/rate-card`) + 월간 Chargeback CSV/JSON 정산 리포트(`/api/v1/billing/report`) ③ 자율 운영 루프 `AutopilotController`(`/api/v1/autopilot/status`, `/tick`, Scale-to-Zero·유휴 워크스페이스·예산 Webhook·DCGM XID 자가 치유 통합) 구현 및 릴리스 노트([v1.2.0.md](../releases/v1.2.0.md)) 작성. `v1.2.0` 이미지(`sha256:0eea391e...`, 영수증 `dd51329f...`) 7회 연속 무중단 CAS 라이브 롤아웃 및 라이브 검증 완료. | `mypy` 944 파일 0오류, 296/296 통과, `v1.2.0` 태그 고정. |
| **`v1.3.0` SOTA 4대 기능(MIG 분할·Prefix-Aware LoRA·토폴로지/캐시 Gang·하이브리드 버스팅) 배포 완료** | ① NVIDIA MIG(`1g.10gb`..`7g.192gb`) & Fractional MPS(`0.25..1.0`) 분할 DRA 클레임·빈패킹·비율 과금(`/api/v1/gpu/profiles`, `/quote-slice`) ② Prefix-Cache 인지 Rendezvous 다중 레플리카 OpenAI 라우터 + 서킷 브레이커 페일오버 + 멀티테넌트 LoRA 과금(`model="base:adapter"`) ③ NVLink/InfiniBand/랙 토폴로지 인지 Gang 배치(`/api/v1/placement/plan`) + 공유 모델 캐시 프리워밍(`/api/v1/cache/warm`, `/status`) ④ 온프렘 우선→정책 준수 클라우드 버스팅 브로커(`/api/v1/fleet/route`) 구현 및 릴리스 노트([v1.3.0.md](../releases/v1.3.0.md)) 작성. `v1.3.0` 이미지(`sha256:341a305c...`, 영수증 `81ef9433...`) 8회 연속 무중단 CAS 라이브 롤아웃 및 라이브 검증 완료. | `mypy` 947 파일 0오류, 300/300 통과, `v1.3.0` 태그 고정. |
| **`v1.4.0` 5대 축 완성(Scoped API Key·공급망/PII 가드레일·FinOps/SLO·유지보수/Webhook·블루프린트/All-in-One `/ui`) 배포 완료** | ① 인증: SHA-256 해시 저장 Scoped API Key(`gp_sk_...`, 회전/폐기, OpenAI 연동) + 운영자 CIDR IP Allowlist ② 보안: 컨테이너 이미지 공급망 정책 게이트(허용 레지스트리·`:latest` 차단·`@sha256` 검증) + OpenAI PII/시크릿 가드레일(`redact`/`block`/`off`, `gpu_platform_guardrail_redactions_total`) ③ 모니터링/FinOps: GPU 효율·MIG 적정 크기 어드바이저(`/api/v1/finops/efficiency`) + 실시간 API SLO/에러 버짓(`/api/v1/monitoring/slo`) ④ 운영: 유지보수 창·체크포인트 안전 드레인 플래너(`/api/v1/ops/maintenance-windows`) + HMAC-SHA256 이벤트 Webhook 허브(`/api/v1/ops/webhooks`) ⑤ 사용성: 검증된 워크로드 블루프린트 앱스토어(`/api/v1/blueprints`) + All-in-One 업그레이드 `/ui` 콘솔(`35.5 KB`) 구현 및 릴리스 노트([v1.4.0.md](../releases/v1.4.0.md)) 작성. `v1.4.0` 이미지(`sha256:ceda9f90...`, 영수증 `f3f9b197...`) 9회 연속 무중단 CAS 라이브 롤아웃 및 라이브 검증 완료. | `mypy` 952 파일 0오류, 305/305 통과, `v1.4.0` 태그 고정. |
| **`v1.5.0` 실전 내실화(PostgreSQL 영속화·강제 보안 미들웨어·Webhook DLQ·선택형 헤드리스 `/ui` & CLI 패리티) 배포 완료** | ① 선택형 브라우저 UI(`GPU_PLATFORM_UI_ENABLED=false` / Helm `controlPlane.api.ui.enabled=false`로 `/ui` 완전 비활성화 가능한 헤드리스 API/CLI 모드) + `gpuctl --api-key` 및 전 확장 CLI 명령(`keys`/`blueprints`/`slo`/`webhooks`/`maintenance`/`workspaces`/`billing`) 완성 ② 통합 영속 저장소 `PlatformStateStore`(PostgreSQL `platform_ext.kv_records` 다중 레플리카 공유·SQLite WAL·메모리 폴백, 코어 `001..068` 및 `verify_pilot_role` 100% 무변경 보존)로 API Key·Workspace·유지보수 창·Webhook/DLQ·모델 캐시·OpenAI 사용량 완전 영속화 ③ `PolicyEnforcementMiddleware`(운영자 CIDR IP Allowlist 전역 강제·워크로드/워크스페이스 이미지 공급망 게이트 강제·통합 `gp_sk_...` 스코프 인증·유지보수 창 노드 Gang 배치 자동 제외) ④ Webhook 지수 백오프 재시도 + DLQ 조회/재전송(`/api/v1/ops/webhooks/dlq`, `gpu_platform_webhook_dlq_pending`) 구현 및 릴리스 노트([v1.5.0.md](../releases/v1.5.0.md)) 작성. 실클러스터 `platform_ext` 초기화 + `v1.5.0` 이미지(`sha256:df2d06ee...`, 영수증 `4697692a...`) 10회 연속 무중단 CAS 롤아웃 및 라이브 PostgreSQL 인증 HTTPS E2E 검증 완료. | `mypy` 955 파일 0오류, 353/353 통과, `v1.5.0` 태그 고정. |
| **`v2.0.0` 엔터프라이즈 AI 인프라 확장(Org/Team OIDC RBAC·GPU 예약 캘린더·공유 모델/데이터셋 레지스트리·실시간 텔레메트리/로그/비용·좀비 이상 탐지) 배포 완료** | ① 계층적 멀티테넌시(Org→Team→Project) 및 OIDC 그룹 클레임 자동 역할 매핑(`/api/v1/orgs`, `/oidc-mappings`, `/oidc-resolve`) ② 스위프라인 중첩 용량 검증 기반 GPU 사전 예약 캘린더(`/api/v1/reservations/calendar`, 과예약 `409 ReservationConflict`, `gpu_platform_calendar_reservations_active`) ③ SHA-256 검증·중복 제거·원클릭 노드 캐시 동기화 공유 모델/데이터셋 레지스트리(`/api/v1/artifacts`, `/sync-nodes`, `gpu_platform_registered_artifacts_total`) ④ 워크로드 GPU 텔레메트리·JSON/SSE 로그 스트림·비용 급증 이상 탐지 & 좀비 GPU 자동 서킷 브레이커(`/api/v1/telemetry/*`, Webhook 자동 발송, `gpu_platform_anomalies_detected_total`) ⑤ `gpuctl` 풀 헤드리스 CLI 패리티(`orgs`/`calendar`/`artifacts`/`telemetry`) 및 선택형 `/ui` 패널 통합, 릴리스 노트([v2.0.0.md](../releases/v2.0.0.md)) 작성. `v2.0.0` 이미지(`sha256:a842d5c9...`, 영수증 `e171c538...`) 11회 연속 무중단 CAS 라이브 롤아웃 및 라이브 PostgreSQL 인증 HTTPS E2E 전 항목 검증 완료. | `mypy` 959 파일 0오류, 358/358 통과, `v2.0.0` 태그 고정. |
| **`v2.1.0` 6대 축 완성판(OpenAI 캐시/폴백/TPM·스윕/Backfill/Elastic·동적 NetPol/SOC2 번들·GitOps CRDs/카오스 훈련·탄소 FinOps·`GpuCloud` SDK/`gpuctl doctor`/영문 문서) 배포 완료** | ① OpenAI 0원 프롬프트 캐시(`gpu_platform_openai_cache_hits_total`)·모델 폴백 체인·키별 RPM/TPM 쿼터(`429 KeyQuotaExceeded`) ② 하이퍼파라미터 스윕 중앙값 조기 종료·유휴 GPU Backfill·Elastic Scaling 플래너(`/api/v1/sweeps/*`, `/api/v1/elastic/plan`) ③ 외부 유출 차단 동적 `NetworkPolicy` + Confidential GPU(`nvidia-cc`) + 1-클릭 서명 SOC2/ISO27001 감사 번들(`/api/v1/compliance/bundle`) ④ Kubernetes GitOps CRDs(`platform.keti-nlp.io/v1alpha1`: `GpuWorkspace`/`GpuReservation`/`ModelArtifact`) + 비파괴 4-프로브 카오스 훈련(`/api/v1/ops/chaos/drill`) ⑤ 탄소 인지 FinOps(`/api/v1/finops/carbon-report`) ⑥ `GpuCloud` 5줄 Python SDK·`gpuctl doctor`·`README_EN.md` 완성 및 릴리스 노트([v2.1.0.md](../releases/v2.1.0.md)) 작성. `v2.1.0` 이미지(`sha256:647cc6fe...`, 영수증 `c156836f...`) 12회 연속 무중단 CAS 라이브 롤아웃 및 라이브 `GpuCloud` SDK PostgreSQL HTTPS E2E 전 항목 검증 완료. | `mypy` 963 파일 0오류, 362/362 통과, `v2.1.0` 태그 및 GitHub Release 게시. |
| **`v2.2.0` Autonomous AI Cloud 에디션(GitOps CRD Reconciler·Redis 분산 캐시/RPM·OpenAI Batch 50% 할인 & Canary·GPU 병목 프로파일러·네이티브 MCP 서버·Workspace 인증 프록시·3분 Zero-GPU 데모·CI 품질 게이트) 배포 완료** | ① 선언형 GitOps CRD 조정기(`POST /api/v1/gitops/reconcile`, `gpuctl gitops apply`) ② 무의존 RESP2 Redis 분산 OpenAI 프롬프트 캐시 및 키별 RPM/TPM 쿼터(로컬 폴백 포함) ③ 50% 할인 비동기 OpenAI Batch API(`/v1/batches`) + Canary/Shadow A-B 모델 라우팅(`/api/v1/openai/canary/*`) ④ GPU 마이크로 프로파일링 병목 자동 진단(`/api/v1/telemetry/diagnose-bottleneck`, DataLoader I/O vs NCCL vs VRAM) ⑤ AI 에이전트용 무의존 JSON-RPC 2.0 MCP 서버(`GpuCloudMcpServer`, `gpuctl mcp-serve`) ⑥ 워크스페이스 Pod 프로비저너 훅 & 인증 리버스 프록시(`/workspaces/{id}/proxy/`) ⑦ LangChain/ExperimentTracker 어댑터·3분 Zero-GPU 샌드박스(`docker-compose.demo.yml`)·GitHub Actions 품질 CI(`.github/workflows/ci-quality.yml`) 완성 및 릴리스 노트([v2.2.0.md](../releases/v2.2.0.md)) 작성. `v2.2.0` 이미지(`sha256:9975e2ea...`, 영수증 `94adb080...`) **13회 연속 무중단 CAS 라이브 롤아웃** 및 라이브 `GpuCloud` SDK·MCP PostgreSQL HTTPS E2E 전 항목 검증 완료(잔여 행 0, 보류 9건/9,180µC·차감 3,398µC 보존). | `mypy` 969 파일 0오류, 326/326 통과, `v2.2.0` 태그 및 GitHub Release 게시. |
| **`v2.3.0` Intelligent Scheduler & Workflow Engine 에디션(선택형 스케줄링 알고리즘·긴급 큐 점프·선점-자동재개·에이징/ETA 설명기·승인 게이트/Replay·DAG/OOM 자동 복구/Job Array·디프래그·쿼터 대여·노드 번인/스트래글러 검증) 배포 완료** | ① 선택형 스케줄러 정책 엔진(`fifo`/`priority`/`drf`/`fair_share_decay`/`sjf_fast_lane`, `bin_pack` vs `spread`), 긴급 큐 점프(`expedite`, 월간 패스 한도 `429`), 최우선 선점→체크포인트 일시정지(`PausedByPreemption`)→자동 재개(+ 면역 시간, `gpu_platform_preemptions_total`), 기아 방지 에이징, Queue ETA 설명기(`explain`), 대형 작업 승인 게이트 및 불변 `replay_manifest` 재현 ② Kahn 사이클 검증 DAG 파이프라인(`after_ok`/`after_fail`/`after_any`)·CUDA OOM 자동 배치 반감/SKU 승격(`gpu_platform_oom_retries_total`)·Slurm 스타일 Job Array(`0-99%8`) ③ GPU 단편화/디프래그 플래너·기간 한정 팀 간 쿼터 대여·GEMM/NCCL/HBM 노드 번인 및 피어 중앙값 스트래글러(>15%) 격리 ④ `gpuctl`/`GpuCloud` SDK/MCP 도구 3종 확장 및 릴리스 노트([v2.3.0.md](../releases/v2.3.0.md)) 작성. `v2.3.0` 이미지(`sha256:6ba77cdf...`, 영수증 `a1225d44...`) **14회 연속 무중단 CAS 라이브 롤아웃** 및 라이브 PostgreSQL HTTPS E2E 전 항목 검증 완료(잔여 행 0, 보류 9건/9,180µC·차감 3,398µC 보존). | `mypy` 972 파일 0오류, 280/280(전체 331/331) 통과, `v2.3.0` 태그 및 GitHub Release 게시. |
| **`v2.4.0` Advanced Partition Scheduler & Hybrid IAM 에디션(7 프리셋 역할 + AWS 스타일 커스텀 IAM/Permission Boundary/4-Eyes·Slurm 스타일 Partition·단계적 선점·EASY Backfill/Tiresias/Deadline EDF/Gavel/Multifactor + What-If 시뮬레이터) 배포 완료** | ① 하이브리드 IAM 엔진(`iam_policy.py`: 7개 프리셋 Managed Role + AWS 스타일 `Explicit Deny > Allow > Default Deny`, ABAC 조건, Permission Boundary, 권한 상승 방지 위임 검사, `POST /api/v1/iam/evaluate`, `gpu_platform_iam_denials_total`) ② Slurm 스타일 Partition(큐: `debug-fast`, `train-shared`, `h100-vip`, `spot-backfill`), 4-Eyes 자가 승인 차단(`403 SelfApprovalForbidden`), 단계적 선점(`spot→borrowed→own_team→cross_team`) + 피해 소유자 알림 ③ SOTA 스케줄링 알고리즘 5종(`easy_backfill` 무지연 백필 + `gpu_platform_backfill_dispatches_total`, `tiresias_las`, `deadline_edf`, `heterogeneity_affinity`, `multifactor`) + 비파괴 What-If 시뮬레이터(`POST /api/v1/scheduler/simulate`) ④ `gpuctl iam`/`scheduler partitions|simulate`, `GpuCloud` SDK, MCP 도구 2종 및 가이드([iam-and-scheduler.md](../guide/iam-and-scheduler.md))·릴리스 노트([v2.4.0.md](../releases/v2.4.0.md)) 작성. `v2.4.0` 이미지(`sha256:783ecb07...`, 영수증 `386257a1...`) **15회 연속 무중단 CAS 라이브 롤아웃** 및 라이브 PostgreSQL HTTPS E2E 전 항목 검증 완료(잔여 행 0, 보류 9건/9,180µC·차감 3,398µC 보존). | `mypy` 974 파일 0오류, 280/280(전체 335/335) 통과, `v2.4.0` 태그 및 GitHub Release 게시. |
| **`v2.5.0` AI Systems Algorithms 에디션(P/D 분리·KV-Cache 라우팅·시맨틱 캐시·Holt SLO 오토스케일러·자동 3D 병렬화·Pollux Goodput·Young-Daly 체크포인트·시계열 탄소/요금 시프팅·스팟 차익거래·CUSUM/MAD 사전 장애 탐지) 배포 완료** | ① 추론 지능화(`serving_intelligence.py`: DistServe P/D 분리·KV-Cache 압력 라우팅, 한/영 시맨틱 유사도 캐시 `gpu_platform_semantic_cache_hits_total`, Holt TTFT/TPOT 예측형 오토스케일러) ② 분산 학습 알고리즘(`training_algorithms.py`: NVLink 경계 3D 병렬화 `TP×PP×DP+ZeRO` VRAM/MFU 플래너, Pollux Goodput 탄력 스케일러, Young-Daly 최적 체크포인트 주기) ③ FinOps & 사전 장애 탐지(`finops_and_drift.py`: 24h 전기요금·탄소 Temporal Shifting, SkyPilot 기대 비용 스팟 차익거래, CUSUM/MAD Z-Score 사전 장애·Loss Spike 탐지 `gpu_platform_drift_alerts_total`) ④ `gpuctl`/`GpuCloud` SDK/MCP 도구 4종 확장 및 릴리스 노트([v2.5.0.md](../releases/v2.5.0.md)) 작성. `v2.5.0` 이미지(`sha256:407a24d9...`, 영수증 `666c2466...`) **16회 연속 무중단 CAS 라이브 롤아웃** 및 라이브 PostgreSQL HTTPS E2E 전 항목 검증 완료(잔여 행 0, 보류 9건/9,180µC·차감 3,398µC 보존). | `mypy` 977 파일 0오류, 278/278(전체 339/339) 통과, `v2.5.0` 태그 및 GitHub Release 게시. |
| **`v3.0.0` Autonomous AI Operating System 에디션(라이브 DCGM→K8s Node Taint 액추에이션·GRPO/RLHF 배치·Model Factory 자동 Canary 승격·Warm Agent Sandbox·선택형 `/ui` v3 Control Center·양방향 ChatOps·멀티클러스터 페더레이션·Helm OCI 자동 배포) 배포 완료** | ① 실 Kubernetes 액추에이션 & 라이브 NVIDIA DCGM 브리지(`k8s_actuation.py`: Prometheus `dcgm-exporter` 텍스트 파서 + XID/ECC/CUSUM 드리프트 감지기 → K8s `Node` Cordon/Taint 패치 생성·실행 훅·영속 저널) ② 차세대 AI 워크로드(`nextgen_workloads.py`: GRPO/PPO-RLHF 멀티롤 배치 플래너, Model Factory 벤치마크 게이트→자동 Canary 승격 `gpu_platform_model_promotions_total`, Egress 차단 Warm Agent Sandbox 풀 `gpu_platform_sandbox_leases_total`) ③ 선택형 `/ui` v3 Control Center(파티션 히트맵·3D/GRPO 계산기·What-If·하이브리드 IAM 시뮬레이터·4-Eyes 승인함, 헤드리스 `GPU_PLATFORM_UI_ENABLED=false` 100% 보존) ④ 양방향 ChatOps(`/api/v1/chatops/interact` 슬래시 명령 + 4-Eyes 승인 버튼)·멀티클러스터 페더레이션 글로벌 라우터(`chatops_federation.py`, `gpu_platform_federation_routes_total`)·Helm OCI/Wheel 자동 배포(`.github/workflows/publish-packages.yml`)·CLI/SDK/MCP 도구 확장 및 릴리스 노트([v3.0.0.md](../releases/v3.0.0.md)) 작성. `v3.0.0` 이미지(`sha256:12fb33dd...`, 영수증 `ecc180b0...`) **17회 연속 무중단 CAS 라이브 롤아웃** 및 라이브 PostgreSQL HTTPS E2E 전 항목 검증 완료(잔여 행 0, 보류 9건/9,180µC·차감 3,398µC 보존). | `mypy` 980 파일 0오류, 287/287 통과, `v3.0.0` 태그 및 GitHub Release 게시. |
| **`v3.1.0` Commercial DX & Developer Ergonomics 에디션(원커맨드 `run`/`deploy hf://...`/`context`/`top`·공유 볼륨·암호화 시크릿 금고·실패 원인 자동 진단·Anthropic `/v1/messages` & `/v1/rerank`·키별 하드 예산 캡·폐쇄망 실험 추적/Diff·개인 알림·4-Eyes 임시 쿼터·145개 확장 API 탐색기) 배포 완료** | ① 상용급 DX & 스토리지/시크릿(`dx_volumes_secrets.py`: RWX/ROX/RWO 공유 볼륨+스냅샷+PVC 매니페스트, HKDF+HMAC 암호화 시크릿 금고+로그 자동 마스킹, `.gpignore`/환경캐시 1-Click `run`/`clone`, `hf://...` VRAM·FP8/AWQ·TP 자동 산정+`/v1` 즉시 등록 `gpu_platform_hf_deployments_total`, CUDA OOM/XID/NCCL/HF인증/NaN 실패 원인 자동 진단기) ② LLM Gateway v3 & 폐쇄망 실험 추적(`gateway_and_experiments.py`: Anthropic `/v1/messages` `gpu_platform_anthropic_messages_total`, 한/영 RAG `/v1/rerank` `gpu_platform_rerank_requests_total`, API Key 하드 예산 캡 `402 KeyBudgetExceeded` `gpu_platform_key_budget_blocks_total`, 폐쇄망 실험 Run 메트릭·Best Checkpoint·Diff) ③ 셀프서비스 & 확장 API 문서(`self_service_and_docs.py`: 개인 알림 구독, 4-Eyes 임시 쿼터 요청/승인/자동 만료, 경영진 MD/HTML 요약 리포트, 145개 확장 API 전용 OpenAPI/Explorer `/api/v1/extensions/docs`, 선택형 `/ui` v3.1 LLM Playground) ④ `gpuctl`(`context`/`top`/`run`/`deploy`/`volumes`/`secrets`/`diagnose`/`experiments`/`quota-requests`), `GpuCloud` SDK(`3.1.0`), MCP 도구 4종 확장 및 릴리스 노트([v3.1.0.md](../releases/v3.1.0.md)) 작성. `v3.1.0` 이미지(`sha256:7cb3bb46...`, 영수증 `7c33a0f1...`) **18회 연속 무중단 CAS 라이브 롤아웃** 및 라이브 PostgreSQL HTTPS E2E 전 항목 검증 완료(잔여 행 0, 보류 9건/9,180µC·차감 3,398µC 보존). | `mypy` 983 파일 0오류, 286/286 통과, `v3.1.0` 태그 및 GitHub Release 게시. |
| **`v3.2.0` LLMOps Flywheel, AI Governance & Capacity OS 에디션(프롬프트 레지스트리·트레이스/피드백·1-Click SFT/DPO 데이터 플라이휠·에이전트 Tool 가드레일·JSON Schema 검증·상태 저장형 `/v1/responses`·데이터셋 PII/중복 감사·Model-Data 계보 그래프·GPU CronJobs·Buy-vs-Burst ROI·서명된 테넌트 DR·공개 `/status`·TypeScript SDK) 배포 완료** | ① LLMOps & 에이전트 가드레일(`llmops_flywheel.py`: 버전형 프롬프트 레지스트리, 트레이스/피드백 → SFT/DPO/GRPO JSONL 추출 `gpu_platform_flywheel_exports_total`, Tool-Call Allow/Deny/HITL 보안 정책 `gpu_platform_tool_guardrail_blocks_total`, JSON Schema 검증/복구, 상태 저장형 다중 턴 `/v1/responses` `gpu_platform_responses_api_total`) ② AI 거버넌스 & 용량·DR(`governance_and_capacity.py`: Exact/Near-Dup + PII 사전 감사, End-to-End 계보 그래프, 저탄소 GPU CronJobs `gpu_platform_cronjob_triggers_total`, Buy-vs-Burst 손익분기 ROI 플래너, HMAC 서명 테넌트 DR 백업/변조 차단/복원, 무인증 공개 `/status`, 165개 확장 API 탐색기, 선택형 `/ui` `v32Governance`) ③ 무의존 TypeScript SDK(`sdks/typescript/`), `gpuctl`(`llmops`/`guardrails`/`lineage`/`cronjobs`/`capacity`/`dr`), Python SDK(`3.2.0`), MCP 도구 4종 확장 및 릴리스 노트([v3.2.0.md](../releases/v3.2.0.md)) 작성. `v3.2.0` 이미지(`sha256:48e52918...`, 영수증 `c644a5c9...`) **19회 연속 무중단 CAS 라이브 롤아웃** 및 라이브 PostgreSQL HTTPS E2E 전 항목 검증 완료(잔여 행 0, 보류 9건/9,180µC·차감 3,398µC 보존). | `mypy` 985 파일 0오류, 285/285 통과, `v3.2.0` 태그 및 GitHub Release 게시. |
| **`v3.3.0` Multimodal Streaming, Live Reconciler & Enterprise Hardening 에디션(Anthropic SSE 스트리밍·Whisper/Flux 멀티모달·통합 백그라운드 자율 리컨사일러·Helm 14-패널 Grafana v3.3 대시보드·크로스-테넌트 보안 침투·전 버전 `v1.1`~`v3.3` 346/346 통합 인증) 배포 완료** | ① Anthropic `/v1/messages` 네이티브 SSE 스트리밍(`event: content_block_delta`) + Whisper 음성(`/v1/audio/transcriptions`)·Flux/SDXL 이미지(`/v1/images/generations`, `gpu_platform_multimodal_requests_total`) + API Key 하드 예산 캡/시크릿 자동 마스킹 ② 통합 백그라운드 자율 조정 데몬(`multimodal_and_reconciler.py`: 만료 쿼터 자동 원복 + 5-field GPU CronJob 자동 실행 + Autopilot, `/api/v1/reconciler/status|run-once`, `gpu_platform_reconciler_cycles_total`) ③ Helm `ha-observability.yaml` 14-패널 Grafana v3.3 대시보드 & PrometheusRule 경보 3종 추가, CLI/API 레퍼런스(`v2.3`~`v3.3`, 169 확장 API) 최신화 및 릴리스 노트([v3.3.0.md](../releases/v3.3.0.md)) 작성 ④ 크로스-테넌트 보안 침투 스위트·80 동시 부하 벤치마크 포함 **전 버전(`v1.1`~`v3.3`) 18개 통합 스위트 346/346(100%) 통과**, `v3.3.0` 이미지(`sha256:deb9e831...`, 영수증 `7336d711...`) **20회 연속 무중단 CAS 라이브 롤아웃** 및 라이브 크로스-테넌트 격리 포함 PostgreSQL HTTPS E2E 전 항목 검증 완료(잔여 행 0, 보류 9건/9,180µC·차감 3,398µC 보존). | `mypy` 986 파일 0오류, 전 버전 346/346 통과, `v3.3.0` 태그 및 GitHub Release 게시. |
| **`v3.4.0` Live Cluster Monitoring & Observability Console 에디션(노드·GPU 히트맵/스파크라인·인클러스터 K8s 폴러·좀비 GPU 레이더·내장 경보 센터·시계열 이력·Prometheus 5대 게이지·레거시 `v1.1`~`v1.3` API Key 통합) 배포 완료** | ① 라이브 클러스터 모니터링 엔진(`cluster_monitor.py`, 11개 엔드포인트): 노드·GPU 텔레메트리 수집 & DCGM Prometheus 병합, 인클러스터 읽기 전용 K8s 노드 라이브 폴러(`/api/v1/cluster-monitor/poll-k8s`), 할당-유휴 좀비 GPU 레이더(`/idle-radar` + 시간당 낭비 µC 추정), 내장 경보 센터(`/alerts`, `/{id}/ack`, `/{id}/resolve`, 알림 연동), 120-포인트 시계열 링 버퍼(`/history`), Prometheus 5대 게이지(`gpu_platform_cluster_monitor_*`) ② 선택형 `/ui` v3.4 콘솔(`#v34ClusterMonitor`: Node×GPU 색상 히트맵·인라인 SVG 스파크라인·좀비 레이더·경보 조회, `GPU_PLATFORM_UI_ENABLED=false` 헤드리스 `404` 100% 보존) ③ 레거시 `v1.1`~`v1.3` 6개 모듈(`fair_share`/`gpu_health`/`autopilot`/`mig_fractional`/`topology_cache`/`fleet_broker`)에 Scoped API Key(`gp_sk_...`) 전면 통합 ④ `gpuctl monitor`, Python/TypeScript SDK(`3.4.0`), MCP 도구 3종(`gpu_cluster_monitor_overview`/`gpu_idle_gpu_radar`/`gpu_cluster_alerts`), 릴리스 노트([v3.4.0.md](../releases/v3.4.0.md)) 완성. **전 버전(`v1.1`~`v3.4`) 19개 스위트 + CAS 롤아웃 350/350(100%) 통과**, `v3.4.0` 이미지(`sha256:f176b610...`, 영수증 `814e24e6...`) **21회 연속 무중단 CAS 라이브 롤아웃** 및 라이브 PostgreSQL HTTPS E2E(180 확장 API·레거시 6모듈 API Key·Prometheus 5게이지·MCP·`schema=68`·`role=68`·보류 9건/9,180µC·차감 3,398µC·잔여 행 0) 검증 완료. | `mypy` 987 파일 0오류, 전 버전 350/350 통과, `v3.4.0` 태그 및 GitHub Release 게시. |
| **`v3.5.0` Autonomous Telemetry Ops, Researcher Migration & Eval Harness 에디션(라이브 텔레메트리 수집기·SSE NOC 스트림·Idle-GPU Auto-Reaper·팀 월간 하드 예산 캡·일간 다이제스트·Slurm 1-Click 마이그레이션·커스텀 환경 레시피/Kaniko·모델 A/B Eval 하네스·Helm `values.schema.json` & 올그린 CI) 배포 완료** | ① 자율 텔레메트리 운영(`telemetry_ops.py`, `telemetry_collector.py`, Helm `telemetry-collector.yaml` CronJob): Zero-SSH 라이브 수집기, 실시간 NOC SSE 스트림(`/api/v1/cluster-monitor/stream` + `/ui` Auto-Refresh), 정책 기반 Idle-GPU Auto-Reaper(`BackgroundReconcilerDaemon` 통합, `gpu_platform_idle_gpus_reaped_total`), 팀 월간 하드 예산 캡(`402` 차단/Spot 강등, `gpu_platform_team_budget_blocks_total`), 일간 클러스터 다이제스트 ② 연구자 마이그레이션 & Eval 하네스(`migration_and_evals.py`): Slurm `#SBATCH` 1-Click 변환·Volcano/QuickRun 자동 제출(`gpu_platform_slurm_migrations_total`), SHA-256 캐시 커스텀 환경 레시피(Dockerfile + Rootless Kaniko), 모델/프롬프트 A/B Eval 하네스 & Canary 승격 게이트(`gpu_platform_eval_runs_total`) ③ Helm `values.schema.json` 도입, `/ui` `#v35OpsMigration`, `gpuctl`(`import-slurm`/`env`/`evals`/`budgets`/`monitor reap-idle|digest`), Python/TS SDK(`3.5.0`), MCP 도구 4종, `.github/workflows/checks.yml`·`release-images.yml` 올그린 수정 및 릴리스 노트([v3.5.0.md](../releases/v3.5.0.md)) 완성. `v3.5.0` 이미지(`sha256:1fe1462d...`, 영수증 `80ecb6f1...`) **22회 연속 무중단 CAS 라이브 롤아웃** 및 라이브 PostgreSQL HTTPS E2E(193 확장 API·SSE·Reaper·402 예산 캡·Slurm·Env 캐시·Eval·MCP 4종·`schema=68`·`role=68`·보류 9건/9,180µC·차감 3,398µC·잔여 행 0) 검증 완료. | `mypy` 990 파일 0오류, 276/276 통과, `v3.5.0` 태그 및 올그린 CI 검증. |
| **`v3.6.0` Everyday UX & Zero-Friction Developer Suite 에디션(`/ui` 역할별 5탭·`Ctrl+K` 팔레트·한/영 전환·폐쇄망 자연어 코파일럿·스마트 제출 어드바이저·Zero-SSH IDE 연결 프로파일·체크포인트 카탈로그/보존 정리/1-Click 재개·1-Click 팀 온보딩 부트스트래퍼) 배포 완료** | ① 일상 UX 백엔드(`ux_and_developer_suite.py`): 폐쇄망 한/영 자연어 코파일럿(`/api/v1/copilot/query`, `gpu_platform_copilot_queries_total`), 스마트 제출 비용·탄소 어드바이저(`/api/v1/advisor/submit-plan`, Fastest vs Off-Peak 30% vs Spot 40% + 팀 예산 연동), Zero-SSH IDE 연결 프로파일(`/api/v1/workspaces/{id}/connect-profile`, VS Code/Cursor/`.devcontainer`/`kubectl port-forward`), 체크포인트 카탈로그·자동 보존 Prune·1-Click 재개/모델 승격(`/api/v1/checkpoints/catalog/*`, `gpu_platform_checkpoints_pruned_total`), 6단계 일괄 1-Click 팀 온보딩(`/api/v1/onboarding/bootstrap-team`, `gpu_platform_teams_bootstrapped_total`) ② 선택형 `/ui` 상용급 개편(`dashboard.py`: 역할별 5대 탭 `#roleTabBar`, `Ctrl+K` Command Palette `#cmdPaletteOverlay`, 한/영 전환 `#langToggleBtn`, `#v36EverydayUx`, 헤드리스 `404` 100% 유지) ③ `gpuctl`(`ask`/`estimate`/`connect`/`init-team`/`checkpoints`), Python/TS SDK(`3.6.0`), MCP 도구 5종, `release-images.yml` `contents: write` 보완 및 릴리스 노트([v3.6.0.md](../releases/v3.6.0.md)) 완성. `v3.6.0` 이미지(`sha256:48b584e9...`, 영수증 `e10510f0...`) **23회 연속 무중단 CAS 라이브 롤아웃** 및 라이브 PostgreSQL HTTPS E2E(201 확장 API·코파일럿·어드바이저·IDE·체크포인트·6종 팀 온보딩·MCP·`schema=68`·`role=68`·보류 9건/9,180µC·차감 3,398µC·잔여 행 0) 검증 완료. | `mypy` 991 파일 0오류, 275/275 통과, `v3.6.0` 태그 및 6/6 올그린 CI 검증. |
| **`v3.7.0` Freedom, Versatility & Everyday Power 에디션(No-Code IF-THEN 자동화 룰·커스텀 블루프린트 마켓·사내 AI 데모 앱 호스팅·분산 GPU 배치 Map-Reduce·멀티모델 VRAM Bin-Packing & LoRA 핫스왑·공유 스냅샷/Fork·캘린더 스마트 슬롯·과제별 공식 인보이스/4-Eyes Top-Up) 배포 완료** | ① 자유도·앱·배치 엔진(`freedom_and_apps.py`): No-Code `IF-THEN` 자동화 룰(`/api/v1/automations/*`, `gpu_platform_automation_triggers_total`), 커스텀 블루프린트 마켓(`/api/v1/blueprints/custom/*`), 사내 AI 데모 앱 호스팅(Gradio/Streamlit/ComfyUI/FastAPI + Scale-to-Zero, `/api/v1/apps/*`, `gpu_platform_hosted_apps_total`), 분산 GPU 배치 Map-Reduce(`/api/v1/batch-jobs/*`, `gpu_platform_batch_chunks_completed_total`) ② 패킹·편의·정산 엔진(`fleet_packing_and_convenience.py`): FFD 멀티모델 VRAM Bin-Packing(최대 75% GPU 절감) & LoRA 핫스왑 LRU 풀(`/api/v1/serving-fleet/*`), TTL 공유 스냅샷 & 1-Click Fork(`/api/v1/shares/*`), 캘린더 스마트 빈 슬롯 추천(`/api/v1/reservations/calendar/find-slots`), SHA-256 과제별 공식 인보이스 & 4-Eyes 크레딧 Top-Up 승인(`/api/v1/billing/invoices/*`, `/topup-requests`, `gpu_platform_invoices_issued_total`) ③ `/ui` `#v37FreedomSuite`, `gpuctl`(`apps`/`automations`/`invoices`/`calendar find-slots`), Python/TS SDK(`3.7.0`), MCP 도구 5종 및 릴리스 노트([v3.7.0.md](../releases/v3.7.0.md)) 완성. `v3.7.0` 이미지(`sha256:3dcb98b0...`, 영수증 `6f4a9006...`) **24회 연속 무중단 CAS 라이브 롤아웃** 및 라이브 PostgreSQL HTTPS E2E(**223 확장 API**·8대 모듈·MCP 5종·`schema=68`·`role=68`·보류 9건/9,180µC·차감 3,398µC·잔여 행 0) 검증 완료. | `mypy` 993 파일 0오류, 274/274 통과, `v3.7.0` 태그 및 6/6 올그린 CI 검증. |
| **`v4.0.0` Intelligent Auto-Allocator & Real Execution Engine 에디션(워크로드 물리 기반 VRAM·TFLOPS 자동 GPU 매칭/원자적 할당·Zero-SSH 실 K8s 액추에이터·실 업스트림 추론 프록시 브리지·`platform_ext` 복합 인덱스/보존 GC) 배포 완료** | ① 지능형 자동 GPU 할당기(`smart_gpu_allocator.py`): 명시적 요구 자원 또는 ML 워크로드 물리 사양(`training`/`finetuning_lora`/`inference`/`embedding`/`batch_vision`)에서 VRAM 세부 내역·TFLOPS·HBM 대역폭을 자동 계산하고 라이브 `ClusterMonitorManager` 인벤토리에서 XID/ECC/고온/코든/할당 중 GPU를 자동 제외한 뒤 5차원 가중치로 최적 MIG 슬라이스·단일 GPU·NVLink 멀티 GPU 갱을 선정·원자적 할당/반납(`/api/v1/allocator/match|allocate|release|allocations`, `gpu_platform_smart_allocations_total`, 폐쇄망 코파일럿 연동) ② 실 실행 엔진(`real_execution_engine.py`): Zero-SSH 인클러스터 ServiceAccount HTTPS Kubernetes 액추에이터(`apply` 409-Patch 멱등·`evict-pod`·영속 저널, `gpu_platform_k8s_actuations_total`), 실 업스트림 추론 프록시 브리지(`/v1/messages`·`/v1/rerank`·`/v1/audio/transcriptions`·`/v1/images/generations`·`/api/v1/evals/runs` 실 HTTP 포워딩, `gpu_platform_upstream_proxy_calls_total`), `platform_ext.kv_records` 복합 인덱스 `(namespace, updated_at)` 및 보존 기간 GC(`/api/v1/ops/storage/stats|gc`, 리컨사일러 통합, `gpu_platform_storage_gc_pruned_total`) ③ `/ui` `#v40SmartAllocator`, `gpuctl`(`allocate`/`execution`/`storage`), Python/TS SDK(`4.0.0`), MCP 도구 4종(`gpu_smart_allocate_gpu` 등) 및 릴리스 노트([v4.0.0.md](../releases/v4.0.0.md)) 완성. `v4.0.0` 이미지(`sha256:b54b728c...`) **25회 연속 무중단 CAS 라이브 롤아웃** 및 라이브 PostgreSQL HTTPS E2E(**234 확장 API**·Smart Allocator·K8s 액추에이터·Storage GC·Copilot·150-동시 부하·`schema=68`·`role=68`·보류 9건/9,180µC·차감 3,398µC·잔여 행 0) 검증 완료. | `mypy` 995 파일 0오류, 전 버전 362/362 통과, `v4.0.0` 태그 및 올그린 CI 검증. |
| **`v4.0.1` UI/UX 전수 검사 결함 5종 수정(모바일 반응형·Scoped Key `/api/v1/api-keys` 통합·블루프린트 자동 로드·버튼 높이/역할 탭/인라인 Favicon 정렬) 배포 완료** | 13개 영역 57개 Chrome UI/UX 전수 검사에서 발견된 결함 5건 전량 수정: ① `#previewBpBtn` 클릭 시 `/api/v1/blueprints` 자동 로드 ② `/api/v1/api-keys`에 `ops:admin` Scoped API Key 통합(비관리자 키 `403` 차단) ③ `@media (max-width: 768px)` 모바일 반응형 레이아웃·테이블 가로 스크롤·인라인 SVG Favicon & `img-src 'self' data:` CSP ④ `.row-form button.okbtn` 툴바 버튼 높이 통일 ⑤ 초기 제목(`Kube GPU Cloud Console`) 및 `#v35OpsMigration`의 `noc`+`researcher` 탭 노출 정렬. `v4.0.1` 이미지(`sha256:30acfafa...`, 영수증 `d57bbe04...`) **26회 연속 무중단 CAS 라이브 롤아웃** 및 라이브 HTTPS 검증(`schema=68`·`role=68`·보류 9건/9,180µC·차감 3,398µC·잔여 행 0) 완료. | `mypy` 995 파일 0오류, 273/273 통과, `v4.0.1` 태그 게시. |
| **`v4.1.0` Enterprise 3-Pane Console(라이트/다크 테마·좌/우 사이드바) & 로컬 사용자/로그인/IAM 관리 허브 배포 완료** | ① 상용급 3-Pane 웹 콘솔 전면 개편(`dashboard.py`): GCP/Azure/Notion 스타일 라이트·다크 테마(`localStorage` 영속), 상단 슬림 바(`⌘K` 검색·한/영·테마·로그인), 버전 번호를 제거한 좌측 8대 도메인 네비게이션 사이드바(`Overview`, `Smart GPU & Jobs`, `Workspaces & Apps`, `LLM & Eval Lab`, `Scheduler & Calendar`, `Cluster NOC & Ops`, `FinOps & Billing`, `Users, Teams & IAM`), 우측 접이식 유틸리티 사이드바(AI 코파일럿 채팅·Live SSE 피드·JSON 인스펙터), 전용 로그인 모달(로컬 계정/최초 관리자 설정·OIDC SSO·API 키), 5차원 시각화 Smart Allocator 카드 및 헤드리스 `404` 100% 보존 ② 로컬 사용자 계정 & PBKDF2 인증 백엔드(`user_accounts.py`): 솔트 적용 PBKDF2-SHA256 해시, 7대 프리셋 역할→최소권한 스코프 세션 발급 및 로그아웃/정지 즉시 폐기, IAM 바인딩 자동 동기화(`/api/v1/auth/*`, `/api/v1/users/*`, `gpu_platform_user_logins_total`, SDK, `gpuctl users`) ③ `v4.1.0` 이미지(`sha256:669f32a5...`, 영수증 `2ac92243...`) **27회 연속 무중단 CAS 라이브 롤아웃** 및 라이브 PostgreSQL HTTPS E2E(**242 확장 API**·로컬 로그인/권한차단 `403`/로그아웃 폐기·`schema=68`·`role=68`·보류 9건/9,180µC·차감 3,398µC·잔여 행 0) 검증 완료. | `mypy` 996 파일 0오류, 325/325 통과, `v4.1.0` 태그 및 올그린 CI 검증. |
| **`v4.2.0` 자동 최초 관리자 온보딩·로그인 게이트, 인터랙티브 클러스터 구성도 & 실시간 4대 시계열 모니터링 허브 배포 완료** | ① 자동 온보딩 & 로그인 게이트(`dashboard.py`): `/ui` 접속 즉시 `/api/v1/auth/status`를 확인하여 최초 관리자 미등록(`has_users: false`) 시 즉시 **"Initial Setup — Create Admin"**(비밀번호 확인·8자 검증·Enter 제출·생성 즉시 자동 로그인) 화면을 자동 오픈하고, 미로그인 시 깔끔한 로그인 게이트를 자동 표시 ② 인터랙티브 클러스터 구성도(`cluster_monitor.py`, `/api/v1/cluster-monitor/topology|sync`): `Cluster → Zone/Rack → Node(K8s 상태·CPU/RAM·IP·NVSwitch/NVLink 패브릭) → GPU 슬롯(SM%·VRAM·온도·전력·MIG 슬라이스) → 실행 Pod/워크로드` 계층 시각화, 인클러스터 K8s 노드·Pod 라이브 폴링 및 `SmartGpuAllocatorManager` 활성 할당 실시간 병합, 노드/GPU 클릭 상세 인스펙터 & `Overview` 요약 미니맵 ③ Zero-CDN 실시간 4대 시계열 SVG 모니터링 차트(SM%·VRAM%·온도/전력·할당/경고/큐 + `Off/5s/15s/30s` 자동 갱신) 및 Python SDK·`gpuctl monitor topology` 완성 ④ `v4.2.0` 이미지(`sha256:d2270da2...`, 영수증 `83fdf243...`) **28회 연속 무중단 CAS 라이브 롤아웃** 및 라이브 클러스터 검증(**244 확장 API**·보류 9건/9,180µC·차감 3,398µC 보존) 완료. | `mypy` 996 파일 0오류, `ruff`/`check_design` 통과, `v4.2.0` 태그 및 라이브 배포 완료. |
| **`v4.3.0` 라이브 SSE 자동 스트리밍(Grafana UX), 인터랙티브 SVG 패브릭 토폴로지(IB/Ethernet·NVLink/PCIe·`topo -m`) & 그룹형 아코디언 멀티페이지 콘솔 배포 완료** | ① Grafana/Prometheus 스타일 무클릭 실시간 스트리밍(`cluster_monitor.py`, `/api/v1/cluster-monitor/clusters`, `/stream/telemetry`): 상단 클러스터 선택기·시간창(`5m/15m/1h`)·스트리밍 주기(`2s/3s/5s/10s`)로 접속 즉시 12-포인트 초기 이력 + 연속 SSE 스트리밍 연결, 균형 2×2 + IB/NVLink 대역폭 차트(`#chartNetSvg`) 및 실시간 노드 테이블 ② 인터랙티브 SVG 패브릭 토폴로지(`#fabricSvgWrap`): 상단 Spine 스위치(`InfiniBand NDR 400G RDMA` vs `Ethernet 100G`)→노드 대역폭·실시간 TX/RX 링크 배선 + 노드 내부 `NVSwitch 4.0 900GB/s` 풀메시·페어 `NVLink 600GB/s` 브리지·듀얼 소켓 `PCIe Gen5` 배선 + `nvidia-smi topo -m` 매트릭스(`NV18/NV4/PIX/PXB/SYS`) + 스위치/링크/노드/GPU 클릭 인스펙터 ③ 좌측 아코디언 그룹 4개(`Observability`/`Compute & AI`/`Scheduling & FinOps`/`Administration`) 및 11개 전용 서브페이지 분리, Python SDK·`gpuctl monitor clusters` 추가 ④ `v4.3.0` 이미지(`sha256:bbbc613a...`, 영수증 `e581e2a4...`) **29회 연속 무중단 CAS 라이브 롤아웃** 및 라이브 검증(**246 확장 API**·보류 9건/9,180µC·차감 3,398µC 보존) 완료. | `mypy` 996 파일 0오류, `ruff`/`check_design`·16/16 통과, `v4.3.0` 태그 및 라이브 배포 완료. |
| **`v4.4.0` 실제 K8s+NVIDIA DRA+DCGM 실시간 하드웨어 텔레메트리 연동 & 상용급 UX/UI 대개편(호버 크로스헤어·원클릭 액션 테이블·온보딩·영속 i18n·방향키 `⌘K`) 배포 완료** | ① 실제 라이브 하드웨어 연동(`cluster_monitor.py`, `deploy/gpu-platform/templates/telemetry-rbac.yaml`): 강화 런타임 토큰(`/runtime/route.token` + `/runtime/cluster-ca.pem`) 자동 감지 및 6개 K8s 라이브 소스(`v1/nodes`, DRA `ResourceSlices`/`ResourceClaims`, `metrics.k8s.io/v1beta1/nodes`, `v1/pods`, `gpu-operator` `nvidia-dcgm-exporter` K8s API 파드 프록시) 통합 수집으로 실물 노드 **`spark-6bd6`(`NVIDIA-GB10` Blackwell·RDMA·121.7GiB·35°C·5.0W)**, **`workstation1`(`NVIDIA-TITAN-RTX` 24GB·36°C·12.4W)**, **`workstation2`(Control Plane)** 실시간 연동 및 녹색 `● LIVE K8S + DRA + DCGM` vs 호박색 `⚠ SIMULATED DEMO` 투명 배너 표시 ② 상용급 UX/UI 5대 기둥(`dashboard.py`): 5대 차트 Grafana 호버 크로스헤어·플로팅 툴팁(`#chartTooltip`), JSON 출력 대체 원클릭 액션 테이블(경보 `Ack`/`Resolve` · 좀비 GPU 레이더 · Smart Allocator 5종 프리셋 칩/상위 후보 비교/할당 `Release GPU` · 캘린더 `Cancel` · LLM/스케줄러/FinOps/IAM 시각 카드), Overview 5단계 온보딩 체크리스트, 영속 KO/EN i18n·사이드바 상태 저장, 비밀번호 눈 아이콘(`👁`)·1-Click API 키 복사·방향키(`↑/↓/Enter`) `⌘K` 커맨드 팔레트 ③ `v4.4.0` 이미지(`sha256:7a40d969...`, 영수증 `72169034...`) **30회 연속 무중단 CAS 라이브 롤아웃** 및 실물 하드웨어(`dcgm_live: true`)·보류 9건/9,180µC·차감 3,398µC 보존 검증 완료. | `mypy` 996 파일 0오류, `ruff`/`check_design`/`node --check`·80/80 통과, `v4.4.0` 태그 및 라이브 배포 완료. |
| **`v4.5.0` 실측 토폴로지(`nvidia-smi topo -m`·DRA PCIe/NUMA) 스케줄러 직결 & 프로메테우스+그라파나식 서버/GPU 클릭 드릴다운 배포 완료** | ① 실측 토폴로지 & 서버/GPU별 시계열(`cluster_monitor.py`, `telemetry_collector.py`): `parse_nvidia_smi_topo_matrix()`·`probe_local_gpu_topology()`(sysfs IB/Eth NIC 실측)·DRA `pcieRoot`/`numaNode`/`cudaComputeCapability`/`addressingMode` 자동 추출, 노드별·GPU별 240-샘플 시계열 영속 저장 및 조회 API(`GET /api/v1/cluster-monitor/nodes/{node}/history?window=15m|1h|6h|24h`) ② 토폴로지-인식 스케줄러 직결(`smart_gpu_allocator.py`): `NVIDIA-GB10`·`NVIDIA-TITAN-RTX`·`B200`·`RTX 5090` 실물 성능 프로파일 등록, `_select_topology_optimal_gang()`(`NV18>NV4>PIX>PXB>PHB>SYS`)·RDMA 인터노드 가중치 및 `topology_evidence` UI 직결 ③ 차분한 그라파나 모니터링 UX(`dashboard.py`): 기본 `30s` 폴링(`Manual/15s/30s/1m/5m/Live 3s` + `15m/1h/6h/24h`)·서버별 컴팩트 GPU 카드(`#serverCardsGrid`)·클릭 드릴다운 패널(`#gpuDrilldownPanel`: 개별 GPU SM%·VRAM%·온도·전력 차트 + TFLOPS/Mem BW/PCIe/NUMA 스펙) ④ `v4.5.0` 이미지(`sha256:d47766c2...`, 영수증 `f106de20...`) **31회 연속 무중단 CAS 라이브 롤아웃** 및 실물 `spark-6bd6`(32B→GB10)/`workstation1`(7B→TITAN RTX) 매칭·보류 9건/9,180µC·차감 3,398µC 보존 검증 완료. | `mypy` 996 파일 0오류, `ruff`/`check_design`/`node --check`·`v4.0`–`v4.5` 11/11 통과, `v4.5.0` 태그 및 라이브 배포 완료. |
| **`v4.5.1` 추측 0% 100% 실측 네트워크 토폴로지 & 멀티아키텍처 노드 프로브 데몬셋(`gpu-platform-node-probe`) 배포 완료** | ① NFD `rdma.available` 기반 가짜 IB/200G 추정 및 `10G`/`100G` 하드코딩 기본값 전면 삭제(`cluster_monitor.py`, `dashboard.py`) — 미실측 노드는 `Ethernet (Unprobed)` 정직 표기 ② `telemetry_collector.py` 및 경량 읽기 전용 `hostNetwork: true` 멀티아키텍처(`arm64`/`amd64`) 데몬셋(`deploy/gpu-platform/templates/node-probe-daemonset.yaml`)으로 IB `state=ACTIVE + phys_state=LinkUp` 및 이더넷 `operstate=up + carrier=1 + speed` 엄격 실측 ③ 3개 실물 노드(`spark-6bd6` `enP7s7` `1.0 Gbps`, `workstation1` `eno2` `1.0 Gbps`, `workstation2` `eno2` `1.0 Gbps`, `rdma_nodes: 0`) 단일 **`Ethernet LAN (10.1.92.0/24)`** 스위치 실측 검증 및 1GbE 멀티노드 스케줄러 페널티(`smart_gpu_allocator.py`) 적용 ④ `v4.5.1` 이미지(`sha256:17320f15...`, 영수증 `559bbd69...`) **32회 연속 무중단 CAS 라이브 롤아웃** 및 보류 9건/9,180µC·차감 3,398µC 보존 완료. | `mypy` 996 파일 0오류, `ruff`/`check_design`/`node --check`·`v4.3`–`v4.5.1` 통과, `v4.5.1` 태그 및 라이브 배포 완료. |
| **`v4.6.0` 클러스터 서비스 배치 맵 · 실측 Longhorn 스토리지(`DiskPressure`/PVC/미회수 PV) 관제 · 스토리지/CPU/RAM 통합 스케줄링 배포 완료** | ① 실시간 서비스 배치 맵(`cluster_services_storage.py`, `GET /api/v1/cluster-monitor/services`): 100% 읽기 전용 K8s 수집으로 3개 노드(`spark-6bd6` 16개·`workstation1` 48개·`workstation2` 40개, 총 83개 활성 워크로드)의 레지스트리(7)·스토리지/DB(16)·모니터링(4)·GPU/스케줄러(38)·네트워크/제어(17)·워크로드(1) 배치 보드 및 검색/클릭 인스펙터 제공 ② 실측 스토리지 관제(`GET /api/v1/cluster-monitor/storage`): `nodes.longhorn.io` 실측 물리 디스크(`4,252.9 GiB` 총합 / `3,552.8 GiB` 스케줄 가용 / `DiskPressure` 2개 디스크 자동 경보 `NodeDiskPressure`), Bound PVC 110건(`275.0 GiB`), Released/미회수 PV 2건(`20.0 GiB`) 탐지 ③ 통합 리소스 스케줄링(`smart_gpu_allocator.py`, `/ui` `🧩 Services & Storage` & `#v40StorageGib`): 작업당 GPU·VRAM·TFLOPS·토폴로지·CPU·RAM·**스토리지(GiB)** 통합 검증(라이브 250 GiB 작업 요청 시 `DiskPressure`/99.4 GiB `workstation1` 자동 제외 후 `spark-6bd6` 3,453.4 GiB 선정 검증) ④ `v4.6.0` 이미지(`sha256:4fa2f44e...`, 영수증 `4e9c4dee...`) **33회 연속 무중단 CAS 라이브 롤아웃** 및 보류 9건/9,180µC·차감 3,398µC 보존 완료. | `mypy` 997 파일 0오류, `ruff`/`check_design`/`node --check`·`v4.5`–`v4.6` 6/6 통과, `v4.6.0` 태그 및 라이브 배포 완료. |
| **`v4.7.0` 비주얼 GPU 예약 캘린더 · 실시간 큐/1-Click 승인 보드 · Zero-SSH 파드 로그 뷰어 · 전 콘솔 UX 고도화 배포 완료** | ① 3-View 비주얼 GPU 예약 캘린더(`dashboard.py` `#gpuCalendarPanel`): **주간 리소스 타임라인(`#calWeekGrid`, 오프피크 30% 야간/주말 음영·빈 슬롯 클릭 즉시 시작시간 채우기)** · **월간 그리드(`#calMonthGrid`)** · **리스트 뷰(`#calTableBody`)** 전환, 실제 날짜/시간(`datetime-local`)·기간(`1/2/4/8/24h`)·실측 GPU SKU 선택 및 1-Click 예약 가능한 **`✨ Find Smart Free Slots`** 통합 ② 실시간 스케줄러 큐 & 1-Click 승인/반려/긴급 점프(`Expedite`) 보드(`scheduling_policy.py` `GET /api/v1/scheduler/queue` `pending_approvals` 통합 + `#schedQueuePanel` 빠른 작업 등록·원클릭 승인/반려/점프) ③ Zero-SSH 읽기 전용 파드 로그 뷰어(`telemetry-rbac.yaml` `pods/log` get/list + `cluster_services_storage.py` `validate_k8s_resource_name`/`poll_in_cluster_pod_logs` + `GET /api/v1/cluster-monitor/pods/{ns}/{pod}/logs` + SDK `get_pod_logs()` + `#podLogModal` tail/검색 필터/복사): 라이브 파드 `gpu-platform-api-696786ffb7-hvg99` 실로그 조회(`ok: True`) 검증 완료 ④ 전 콘솔 Raw JSON 시각 카드화(`#v36VisualArea`/`#v37VisualArea`/`#v35VisualArea`), FinOps 인보이스 버튼(`#finopsInvoiceBtn`), 실측 클러스터 SKU(`NVIDIA-GB10`/`NVIDIA-TITAN-RTX`) 자동 동기화(`syncClusterSkusToSelects`), Overview 실시간 인프라 KPI 바(`#ovInfraStrip`) 완성 ⑤ `v4.7.0` 이미지(`sha256:70f2bd7a...`, 영수증 `ff62647e...`) **34회 연속 무중단 CAS 라이브 롤아웃** 및 `/health/ready`·`/version == 4.7.0`·보류 9건/9,180µC·차감 3,398µC 보존 검증 완료. | `mypy` 997 파일 0오류, `ruff`/`check_design`/`node --check`(0 중복 ID)·`v3.6`–`v4.7` 25/25 통과, `v4.7.0` 태그 및 라이브 배포 완료. |
| **`v4.8.0` 멀티클러스터 `kubeconfig` 등록 · 일반 유저 셀프서비스 API 키 · 원격 Streamable HTTP MCP (`POST /mcp`) & AI 에이전트 연결 허브 배포 완료** | ① 멀티클러스터 `kubeconfig` 레지스트리(`cluster_registry.py`): 무의존 YAML/JSON 파서 + HKDF-CTR/HMAC-SHA256 암호화 저장(시크릿 재노출 0) + 등록 전 라이브 K8s 연결 테스트(`/version`, `/api/v1/nodes`, DRA GPU 수, 지연 ms) + `GET/POST/DELETE /api/v1/clusters/*` · `gpuctl clusters list\|test\|add\|delete` · UI `☸️ Clusters (Kubeconfig)`(`#page-clusters`) ② 일반 유저 셀프서비스 개인 API 키(`api_keys.py`): `Researcher` 등 비관리자 로그인 유저가 본인 역할 스코프 범위(`requested ⊆ caller_scopes`) 내에서 개인 키 발급·조회·폐기 가능 + 권한 상승 시도(`*`, `ops:admin`) `403 PrivilegeEscalationDenied` 차단 및 비관리자 머신 키 서브키 발급 차단 유지 ③ 서버 내장 원격 Streamable HTTP MCP(`mcp_http.py`, `GET /mcp/info`, `POST /mcp`): 별도 CLI 설치 없이 `MCP URL + Bearer API Key`만으로 AI 에이전트 즉시 연결, ASGI 인프로세스 RBAC/테넌트 100% 상속, 41개 원격 도구(신규 `gpu_list_clusters`/`gpu_cluster_topology`/`gpu_cluster_services`/`gpu_cluster_storage`/`gpu_get_pod_logs`/`gpu_smart_match_gpu`/`gpu_release_gpu_allocation`/`gpu_submit_scheduler_job` + 워크플로 `instructions` + MCP 리소스 4종) ④ UI `🔌 Connect AI Agent (MCP)` 허브(`#page-connect`): 1-Click 개인 키 발급→Antigravity/Cursor/Claude/Gemini CLI/`gpuctl` 설정 JSON 자동 주입·복사·다운로드·라이브 `POST /mcp` 테스트 + 5단계 온보딩 정렬 ⑤ `v4.8.0` 이미지(`sha256:0df1320e...`, 영수증 `2ae8f342...`) **35회 연속 무중단 CAS 라이브 롤아웃** 및 `/version == 4.8.0`·`/mcp/info`(41 tools)·`POST /mcp` `401`·보류 9건/9,180µC·차감 3,398µC 보존 검증 완료. | `mypy` 999 파일 0오류, `ruff`/`check_design`/`node --check`(0 경고·0 중복 ID)·`v4.0`/`v4.6`–`v4.8` 13/13 통과, `v4.8.0` 태그 및 라이브 배포 완료. |
| **`v4.9.0` 역할 맞춤형 Admin/User 생애주기 UX · 셀프 비밀번호 변경 · 1-Click 유저 웰컴 초대장 & 내 MCP 키 관리 배포 완료** | ① 셀프서비스 비밀번호 변경(`user_accounts.py` `POST /api/v1/auth/change-password` + SDK `change_password()`): 일반 유저가 관리자로부터 받은 임시 비밀번호를 직접 검증 후 변경(`401` 오입력/`422` 약한·동일 비밀번호 차단) ② 내 계정 & 보안 모달(`#accountModal`, 좌측 하단 프로필 클릭/`⌘K`): 역할·팀·허용 스코프 칩 확인 + 비밀번호 변경 + 내 MCP 키 바로가기 ③ 역할 인식 UI(`applyRoleAwareUi`): `Researcher` 등 일반 유저 로그인 시 `Administration` 그룹 자동 숨김(`403` 막다른 화면 제거) + Admin Day-0 vs Researcher Day-1 맞춤 배너(`#personaBanner`)·체크리스트 자동 전환 ④ 관리자 온보딩 편의: `🎲 Gen PW` 임시 비밀번호 자동 생성(`#genUserPwBtn`) + 유저 생성 직후 콘솔 URL/ID/임시 비밀번호/역할/Remote MCP URL이 담긴 **1-Click 웰컴 초대장 복사 카드(`#userWelcomeInviteCard`)** ⑤ `Connect AI Agent (MCP)` 내 본인 개인 API 키 목록·회전·폐기 테이블(`#myMcpKeysBody`) + 전 메뉴 한/영 `I18N` 및 `⌘K` 정렬 ⑥ `v4.9.0` 이미지(`sha256:8af9b6ea...`, 영수증 `9ee425e2...`) **36회 연속 무중단 CAS 라이브 롤아웃** 및 `/version == 4.9.0`·`/mcp/info`(41 tools)·보류 9건/9,180µC·차감 3,398µC 보존 검증 완료. | `mypy` 999 파일 0오류, `ruff`/`check_design`/`node --check`(0 경고·450 ID 0중복)·`v4.7`–`v4.9` 9/9 통과, `v4.9.0` 태그 및 라이브 배포 완료. |
| **`v4.10.0` 3계층 통합 거버넌스(팀 예산 · OpenRouter 스타일 가드레일 · 모달 기반 유저 관리) & 무모킹 실클러스터 Day-0→Day-1 Full E2E 인증 완료** | ① OpenRouter 스타일 재사용 가드레일 & 팀 예산 거버넌스(`guardrail_profiles.py`): 기본 3종 프리셋(`Standard Researcher`/`Intern Strict`/`Heavy Training`) 자동 시드 + 커스텀 CRUD(`/api/v1/guardrails/profiles`, `/effective`) + 팀 월간 예산/초과 정책(`/api/v1/teams/governance`), `SmartGpuAllocator`·`Scheduler`·원격 HTTP `POST /mcp` 실시간 강제 적용(`403 GuardrailViolation` / `402 BudgetCapExceeded`) ② 모달 기반 3-탭 허브(`dashboard.py` `Users, Teams & Guardrails`): 인라인 8칸 폼 제거 → `+ Create User`(`#createUserModal`, 역할 권한 미리보기·팀/가드레일·개인 예산·`🎲 Gen PW`·1-Click 웰컴 초대장), `#editUserModal`, `#teamModal`(팀 예산 진행률 바), `#guardrailModal`(가드레일 카드 보드) ③ **실전 무모킹 E2E 중 발견된 프로덕션 버그 2건 즉시 해결**: 강화 읽기 전용 컨테이너(`readOnlyRootFilesystem: true`)용 **100% 인메모리 `ssl.create_default_context(cadata=...)` 로딩** + Rancher/Go YAML **여러 줄 역슬래시(`\`) 연결 base64 `kubeconfig` 파싱 지원**(`cluster_registry.py`) ④ **모킹 0% 실클러스터 Full E2E 완주(`v1.35.5+rke2r2`, `3 nodes`, `2 GPUs`, `42.6ms`)**: 실 `kubeconfig` 테스트/등록 → 팀+엄격 가드레일 생성 → `Researcher` 생성/로그인/비밀번호 변경/권한상승 `403`/개인 MCP 키 발급 → 라이브 `POST /mcp`(41도구·`gpu_list_clusters`·`gpu_cluster_topology` 실 `NVIDIA-GB10` 확인·차단 도구 `gpu_k8s_apply_manifest` `GuardrailViolation` 차단) → 스케줄러 `2 GPU`/`NVIDIA-GB10` `403` 차단 vs `1×TITAN-RTX` `201` 허용 → 테스트 데이터 100% 정리 및 보류 9건/9,180µC·차감 3,398µC 보존 ⑤ `v4.10.0` 최종 이미지(`sha256:c47326f7...`, 영수증 `af8e2b01...`) **39회 연속 무중단 CAS 라이브 롤아웃** 완료. | `mypy` 1,000 파일 0오류, `ruff`/`check_design`/`node --check`(0 경고·506 ID 0중복)·`v4.8`–`v4.10` 6/6 + 무모킹 라이브 E2E 전 항목 통과, `v4.10.0` 태그 및 라이브 배포 완료. |
| **`v4.11.0` 멀티클러스터 원격 `kubeconfig` 실시간 폴링 · 엄격 가드레일 우회 차단 · 전 버전 회귀 & 헤드리스 브라우저 전수 검증 완료** | ① 진정한 멀티클러스터 원격 `kubeconfig` 실시간 폴링(`cluster_registry.py`, `cluster_monitor.py`, `mcp_http.py`, `dashboard.py`): `#globalClusterSelect` 전환(`?cluster_id=...`) 및 원격 HTTP `/mcp` 도구 4종(`gpu_cluster_topology`/`services`/`storage`/`get_pod_logs`)에서 암호화 저장된 외부 `kubeconfig` 클러스터의 토폴로지(`source: "kubeconfig_remote_live"`), 서비스 배치, Longhorn 스토리지, Zero-SSH 파드 로그를 실시간 직접 폴링 ② 엄격 가드레일 우회 경로 전면 봉쇄(`guardrail_profiles.py`, `smart_gpu_allocator.py`, `scheduling_policy.py`, `user_accounts.py`): `compute_active_gpus()`로 할당기+스케줄러 합산 `max_concurrent_gpus` 교차 차단(`403 GuardrailViolation`) + `personal_budget_microcredits` 개인 월간 예산 상한 및 자동 지출 집계(`v4_11_user_budget_spend`, 예산 소진 시 `0 µC` 우회까지 `402 BudgetCapExceeded` 차단) + `/api/v1/guardrails/effective` 실시간 `active_gpus`/`personal_spent_microcredits` 노출 ③ **무모킹 라이브 E2E & 인증 헤드리스 Chromium 검증 중 발견한 실전 버그 2건 즉시 수정**: 실 K8s `kube-apiserver` 멀티 컨테이너 파드 로그 `HTTP 406` 수정(`Accept: text/plain, */*` + 첫 번째 컨테이너 자동 선택) + 비-UUID 로컬 계정(`default`/`org-...`)의 `GET /api/v1/fair-share`·`GET /api/v1/billing/report` `HTTP 500` 수정(`control.tenants` 기본 폴백) ④ **`v1.0`–`v4.11` 전체 35개 회귀 스위트 `120/120` 통과** + **무모킹 실클러스터 E2E**(`kubeconfig_remote_live` 3노드/2GPU·Longhorn `4,252.9 GiB`·원격 파드 로그·`max_concurrent_gpus` 403·개인 예산 402·보류 9건/9,180µC·차감 3,398µC 보존·잔여 0) + **인증 헤드리스 Chromium 라이브 `/ui` 15/15 전 페이지·캘린더 3-View·모달 3종·테마/언어 전환(`JS 예외 0`·`콘솔 에러 0`·`HTTP 5xx 0`)** 검증 완료 ⑤ `v4.11.0` 최종 이미지(`sha256:8c220958...`, 영수증 `6145738d...`) **42회 연속 무중단 CAS 라이브 롤아웃** 완료. | `mypy` 1,000 파일 0오류, `ruff`/`check_design`/`node --check` 0오류, 전 버전 `v1.0`–`v4.11` 120/120 + 무모킹 E2E + 브라우저 0에러 통과, `v4.11.0` 태그 및 라이브 배포 완료. |
| **`v4.12.0` 멀티클러스터별 접근 권한·역할 오버라이드 · 전역 토스트/스피너 UX · 원격 Fail-Fast & Helm 외부 Egress 배포 완료** | ① 멀티클러스터별 접근 권한 & 역할 오버라이드(`user_accounts.py`, `guardrail_profiles.py`, `cluster_registry.py`, `cluster_monitor.py`, `smart_gpu_allocator.py`, `scheduling_policy.py`, `mcp_http.py`): `Viewer` 읽기 전용 역할 정식 추가, 사용자·가드레일 `allowed_clusters` 및 클러스터별 역할 `cluster_roles`(`Viewer`/`Researcher`/`Deny` 등)를 `/api/v1/clusters` 자동 필터링(`effective_role` 주석)·모니터링·할당기·스케줄러·원격 HTTP `/mcp` 전 구간에 실시간 강제(`403 ClusterAccessDenied`) ② 비동기 피드백 UX & Fail-Fast(`dashboard.py`, `cluster_registry.py`): 전역 우측 상단 토스트 알림 센터(`#toastContainer`, `z-index: 999`, 아이콘/닫기/로딩 토스트)·인라인 로딩 스피너(`withBusyButton`, `.gp-spinner`)를 클러스터 테스트/등록·유저/팀/가드레일/MCP 키 발급·클러스터 전환 버튼 전반에 적용 + `#createUserClustersBox`/`#editUserClustersBox`/`#grAllowedClustersBox` 멀티클러스터 권한 UI 탑재 + 원격 `Unreachable` 클러스터 `3.5s` 1차 실패 즉시 Fail-Fast(`30s` 대기 해소) + Helm `networkPolicy.externalClustersEgressCidrs` 지원 ③ **43회 연속 무중단 CAS 라이브 롤아웃**(`sha256:25bfc635...`, 영수증 `ce58565e...`) 후 무모킹 라이브 E2E(사용자 등록 `cls-kube_config_storage-fa0892` 토폴로지 `3.53s`/서비스 `3.53s` Fail-Fast + 멀티클러스터 `Viewer` 읽기 `200`/제출 `403`/MCP 차단/`Researcher` 승격 후 `201`·보류 9건/9,180µC·차감 3,398µC 보존) 및 인증 헤드리스 Chromium 15/15 전 페이지·멀티클러스터 권한 UI·토스트 검증(`JS 예외 0`·`콘솔 에러 0`·`HTTP 5xx 0`) 통과. | `mypy` 1,000 파일 0오류, `ruff`/`check_design`/`node --check`(509 ID 0중복)·`v4.10`–`v4.12` 3/3 + 무모킹 E2E + 브라우저 0에러 통과, `v4.12.0` 태그 및 라이브 배포 완료. |
| **`v4.13.0` 사람 중심 UI/UX 전면 정밀 개선(1440×900 실화면 스크린샷 감사 기반 7대 시각·인지 UX 대수술) 배포 완료** | ① 실제 운영 중인 `/ui` 10개 화면(Admin 9화면 + Researcher Day-1 1화면, 한국어 모드)을 헤드리스 Chromium 1440×900 실스크린샷으로 촬영·전수 시각 감사 후 7대 결함 일괄 수정(`dashboard.py`): 상단 검색바 1줄 고정(`height: 34px`, 잘림·줄바꿈 0)·노이즈 배지 제거, 우측 Copilot 사이드바 기본 접힘(`+320px` 넓은 작업 캔버스), 5-KPI 1행 균형 그리드(`minmax(165px, 1fr)`), 패브릭 토폴로지 SVG 텍스트 겹침·가로 스크롤 완전 제거(`shortZone`/`shortArch`), `Connect AI Agent (MCP)` Step 2 JSON 상단 배치 & 폐기/내부 세션 키 기본 숨김(`#showAllMcpKeysChk`), `Smart GPU Allocator` 명시적 라벨 폼 그리드(`.alloc-form-grid`), `Services & Storage` 3열 스크롤 노드 카드(`minmax(295px, 1fr)`, `max-height: 360px`), `Users` 멀티클러스터 `Clusters` 배지 칼럼 & 가로 1줄 액션 버튼, 전 페이지 주요 제목/라벨 한/영 `I18N` 확장 및 깨진 이모지 정리 ② **45회 연속 무중단 CAS 라이브 롤아웃**(`sha256:a840ffe2...`, 매니페스트 `c1ac2b35...`, 영수증 `14aad5f1...`, 보류 9건/9,180µC·차감 3,398µC·`cls-kube_config_storage-fa0892` 무손상 보존) 후 10개 After 스크린샷 재촬영·육안 전수 검증(`Services` 높이 `4,034px→842px` -79.1%, `Connect` 높이 `4,323px→2,798px` -35.3%, 토폴로지 겹침 0) 및 15/15 페이지 헤드리스 Chromium 검증(`JS 예외 0`·`콘솔 에러 0`·`HTTP 5xx 0`) 완료. | `mypy` 1,000 파일 0오류, `ruff`/`check_design`/`node --check`(510 ID 0중복)·`v4.11`–`v4.13` 3/3 + Before/After 실스크린샷 시각 검증 통과, `v4.13.0` 태그 및 GitHub Release 게시. |
| **`v4.13.1` 멀티-페르소나 RBAC · 소유권 격리 · 가드레일/예산/AWS IAM 실시간 하드닝 배포 완료** | ① 실환경 8대 역할 적대적 컴퓨팅 테스트에서 발견한 **6대 권한·거버넌스 결함 전면 봉쇄**: `TeamLead` 글로벌 `ops:admin` 제거 및 전용 `approvals:manage` 분리 + 비-슈퍼관리자(`TeamLead`/`ClusterOpsAdmin`) 권한 상승 차단(`403 PrivilegeEscalationDenied`)·4-Eyes 자가 승인 상시 차단(`403 SelfApprovalForbidden`), 타인 GPU 할당 해제/스케줄러 작업 취소/워크스페이스 중지 소유권 검증(`403 OwnershipViolation`), 워크스페이스 본문 검증 전 인증 선행(`403`), `SmartGpuAllocator` `allowed_skus` 후보 필터링(`preferred_sku` 미지정 우회 차단 `403`), 스케줄러 자동 비용 추정(팀 월간 예산 `0 µC` 우회 차단 `402`), **AWS 스타일 커스텀 IAM `Explicit Deny` 전 API 실시간 강제(`403 ExplicitDenyByIamPolicy`)**, OpenAI Gateway 스코프 부족 `403 Forbidden` 정렬 ② **47회 연속 무중단 CAS 라이브 롤아웃**(`sha256:32635807...`, 매니페스트 `ded5112e...`, 영수증 `8155913e...`) 후 **4-Suite 실환경 무모킹 멀티-페르소나 가운틀릿 `64/64 PASSED (0 FAILED)`** 달성(7대 역할 경계·가드레일/팀예산/멀티클러스터·실물 2-GPU `workstation1`/`spark-6bd6` 경합·타인 자원 격리·AWS `Explicit Deny`·실제 `workstation1` PyTorch Pod 연산 `matmul_sum=64` + Zero-SSH 로그 권한 검증, 보류 9건/9,180µC·차감 3,398µC·`cls-kube_config_storage-fa0892` 100% 보존). | `mypy` 1,000 파일 0오류, `ruff`/`check_design`/`v2.3`·`v2.4`·`v4.13`·`v4.13.1` 11/11 + 실환경 64/64 전수 통과, `v4.13.1` 태그 및 GitHub Release 게시. |
| **`v4.14.0` 진짜 멀티클러스터 플릿 스케줄러 · 크로스-클러스터 자동 배치/페일오버 · 전 도메인 RBAC & 플릿 UI 배포 완료** | ① 클러스터별 독립 인벤토리(`cluster_monitor.py`) & `SmartGpuAllocator` `cluster_id="auto"` 크로스-클러스터 최적 배치/장애 클러스터(`Unreachable`) 자동 우회(단일 원자 락·미허용 클러스터 Spillover 0) ② `PluggableSchedulerEngine` `cluster_id`별 독립 큐·선점(`PausedByPreemption`)·미체크포인트 작업 보호·체크포인트 자동 재개·EASY Backfill·RBAC 검증 페일오버(`POST /api/v1/scheduler/failover`) & `BackgroundReconcilerDaemon` 주기 자동 디스패치 연동 ③ `Workspaces`·`Calendar`·`K8s Execution` 전 도메인 멀티클러스터 RBAC(`check_cluster_access`) 100% 통일 ④ `GET /api/v1/clusters/fleet-summary` & `/ui` **멀티클러스터 통합 플릿 현황 카드 그리드(`#fleetOverviewPanel`)** · `Smart GPU Allocator` 대상 클러스터(`✨ Auto — Best Eligible Cluster`) · 전 페이지 `#globalClusterSelect` 동기화 ⑤ **48회 연속 무중단 CAS 라이브 롤아웃**(`sha256:7c654122...`, 매니페스트 `2e633088...`, 영수증 `2c38bb55...`, 보류 9건/9,180µC·차감 3,398µC·`cls-kube_config_storage-fa0892` 100% 보존) + 이기종 4-클러스터 시뮬레이션 & **20-스레드 동시 Race Condition(2/2 정확 할당·18건 `409`·이중 할당 0건)** + 라이브 1440×900 실스크린샷 육안 검증(`JS 예외 0`·`콘솔 에러 0`·`HTTP 5xx 0`) 완료. | `mypy` 1,000 파일 0오류, `ruff`/`check_design`/`node --check`(515 ID 0중복)·`v4.11`–`v4.14` 5/5 + 20-스레드 스트레스 + 실스크린샷 통과, `v4.14.0` 태그 및 GitHub Release 게시. |

## 2026-12-01 첫 배포판 진행 상황

| 단계 | 확인한 결과 | 남은 수용 기준 |
|---|---|---|
| 사고 복구 | 원래 사고를 공식 종결하고 GPU 예약 2개와 보류 예산 180µC를 해제했다. 이후 사고 `c1f0e275`도 공식 종결했다. | 같은 GPU의 정상 재사용과 실사용량 차감은 P1에서 확인한다. |
| P1 실제 GPU 실행·반환·정산 | Spark와 workstation1에서 노드별 준비 요청을 검증했다. 이전 파일럿에서는 양쪽 S1과 같은 LWS의 두 멤버 연결까지 관측했다. | 현재 권한 분리 경로에서 예약 전 S1 두 건, 동일 실행의 GPU 계산·사용량 관측·종료·장치 반환·비영 정산, 지원 다중 노드 학습·추론과 장애 시험이 남았다. |
| P2 같은 설치의 사용자 여정 | API·CLI와 사용자·운영자 역할이 있다. | 다른 운영자가 배포물과 문서로 초기 구성, 사용자 등록, 제출, 조회, 중지, 정산까지 재현해야 한다. |
| P3 출시 후보 검증 | 파일럿 복구 기록과 부분 회귀 결과가 있다. | 고정 후보로 업그레이드와 장애 복구, 실사용 원장 백업·복원, 전체 회귀를 통과해야 한다. |

`db5774bb`에서는 승인된 준비 요청을 원래 S1 저널에 연결하는 함수를 구현했다. 로컬에서는 다른 작업 구역이나 Pod의 요청을 저널 생성 전에 거절하고, 같은 소유자가 재요청하면 동일한 S1 바이트를 돌려주며, 승인이 만료되면 재전달을 거절하는 것을 검증했다. 커널 핸들은 로컬 시험용 입력을 사용했다. 관련 회귀 208건이 통과했다.

12월 1일 18:28 KST 기준 중앙 컨트롤러 Helm 리비전 58이 workstation2의 설치 시험을 통과했다. Spark와 workstation1에서 비특권 준비 프로세스가 살아 있는 동안 같은 Pod의 두 번째 컨테이너가 준비 요청을 전달했다. Kubernetes API에서 두 Pod의 UID와 준비 프로세스 실행 상태, 전달 컨테이너의 종료 코드 0을 대조했다. 두 Job 모두 종료됐다. 이 시험은 짧은 시험 승인과 CPU 이미지 검사를 사용했다.

12월 1일 19:03 KST에 실제 배치 `db5774bb`의 새 작업 구역 `207bfeaf`에서 컨트롤러가 `NodeStartRequestsReceived`를 기록했다. 배치 위치는 세대 5다. Spark와 workstation1에서 각각 원래 준비 프로세스가 살아 있는 동안 두 요청을 재조회했고, Pod UID와 이미지 측정값이 모두 일치했다. Helm 리비전 61의 운영자 코드는 dispatch Job의 이름과 UID로 두 원래 Pod를 찾아 응답을 대조한다. 관련 회귀 109건과 workstation2의 Helm 설치 테스트가 통과했다.

19:08 KST에 두 준비 Pod는 설정된 시간 제한으로 종료됐고 재시작은 0회였다. 구역은 `Ready`, 배치는 `Draft`, 예약은 0건이다. 중앙 S1 요청에는 `request.json`만 있었고 LWS는 0개였다. 현재 네이티브 실행기는 최초 S1 생성 전에 별도의 bootstrap·운영자·작업 자격을 사용한다. 다음 구현 대상은 노드가 자기 자격으로 승인된 시도 하나를 설치된 실행기에 전달하고, 그 실행기가 원래 런타임 핸들을 보유한 채 S1을 생성하는 경로다. 동일 LWS의 GPU 실행·종료·반환·실사용량 정산은 미검증이다.

19:28 KST에 Spark와 workstation1의 비특권 Helm Job이 각각 실제 자식 프로세스에서 OCI 이미지를 검사하고 원래 프로세스 핸들을 보유한 채 준비 요청을 전달한 뒤 정상 종료했다. 검증은 짧은 시험 승인으로 수행했다. 로컬 회귀 70건에는 같은 자식에 대한 반복 조회, 자식이 종료된 뒤의 응답 거절, 시도 재사용 거절이 포함된다. 제품 배치의 최초 S1을 생성하려면 설치된 호스트 실행기가 해당 시도에서 kubelet과 CRI 피어의 원래 핸들을 확보하고, 권한이 분리된 컨트롤러가 그 세션을 이어받아 실행을 제어해야 한다.

19:47 KST에 중앙 컨트롤러(Helm 리비전 62)와 두 노드의 호스트 실행기(리비전 20) 배포를 확인했다. 중앙 Helm 테스트가 통과했고, 두 설치 Job이 보고한 실행기 SHA-256이 각 노드의 배포값과 일치했다. 두 노드 모두 같은 boot ID로 Ready였고 kubelet의 CRI 주소는 `unix:///run/k3s/containerd/containerd.sock`이었다. 새 경로는 사전 조사에서 얻은 소켓 inode를 최초 S1과 재조회에서 대조한다. 관련 로컬 회귀 165건이 통과했다.

제품 API에서 배치는 `Draft`, 예약은 0건, 작업 구역은 `Ready`였다. 중앙 S1 원본은 0/2건이고 구역의 LWS는 0개였다. 이전 두 노드의 승인 입력은 만료됐다. 노드 준비 요청을 최초 호스트 세션 생성으로 연결하고, 컨트롤러가 그 두 세션을 유지한 채 예약과 실행을 시작하는 부분이 남아 있다.

[원래 사고의 공식 종결](../evidence/development-incident-disposition-2026-11-06.json) · [이전 LWS와 kubelet 교체 시험](../evidence/kubernetes-host-relay-2026-11-18.json)

## 2026-11-30 노드 준비 계정 분리

Spark와 workstation1에서 Helm 준비 Job을 각각 자기 Pod에 연결된 ServiceAccount로 실행했다.
중앙 검증 함수는 두 Job의 원래 소유자·종료 결과, 노드의 현재 boot ID, 지정 RuntimeClass의
UID와 handler, 각 노드의 GPU allocatable 1개를 확인했다. 별도 실행 계정은 지정된 S1 요청을
읽을 수 있었고 해당 요청의 patch/update 및 시스템 Pod 생성은 거절됐다. 시험용 릴리스와
네임스페이스는 회수했다. workstation2에서 대기 중인 컨트롤러를 Helm 리비전 10으로 배포했고
설치 시험과 관련 로컬 회귀 196개가 통과했다.

준비 Job은 GPU를 할당받지 않는다. 실제 제품 배치로 진행하려면 원래 노드 세션이 S1을 생성해
예약 전에 전달해야 한다. 기존 릴레이의 공용 토큰 대체 경로는 제거했다.
11월 27일 배치는 만료됐고 중앙 API의 사용자·운영자 인증 조회는 각각 HTTP 401을 반환했다.
새 LWS의 실행·종료·반환·실사용량 정산은 아직 검증되지 않았다.

## 2026-11-27 개발 클러스터 검증

사고 `c1f0e275`의 공식 상태는 `ResolvedOperatorBorneUnmeasured`이며 예약과 Credit 보류가 해제됐다.
workstation2에서 중앙 검증 컨트롤러 Helm 리비전 9의 설치 시험이 통과했다.
두 노드의 조회 릴리스 리비전은 4다. 배치 `0fede9c1`의 실행 계정으로 실제 API에서
자기 S1 요청을 읽었고, 다른 요청 읽기·자기 요청 쓰기·시스템 Pod 생성 권한은 모두 거절됐다.
배치 상태 조회 결과는 `PendingOriginal`이며 해당 네임스페이스의 LWS는 0개였다.

현재 Helm 릴레이가 하나의 계정을 노드 준비와 사용자 실행 양쪽에 전달한다.
전자는 시스템 Pod 생성 권한을 요구하고 후자는 동일 권한을 거부하도록 검증한다.
다음 구현 대상은 설치된 서비스가 자체 신원으로 배치별 준비 요청을 처리하고,
원래 두 세션의 S1 영수증을 중앙에 전달하는 경로다.
새 LWS의 실제 GPU 실행·종료·반환·사용량 정산 및 후속 P2/P3 수용은 남아 있다.
관련 회귀 184개가 통과했다.

## 2026-11-18 Helm 호스트 설치와 kubelet 교체 검증

`gp-runtime-host`로 Spark와 workstation1에 systemd 소켓을 설치했다. GPU 없이 한 노드씩
kubelet을 교체했고, 양쪽에서 같은 소켓과 원래 자식 PID가 유지됐다. 두 노드의 Ready와
heartbeat도 확인했다. `gp-runtime-relay`의 mTLS 연결에서 양쪽 원래 종료 코드를 받았고,
틀린 서버 인증서 지문은 거절됐다.

새 검증 Draft `918bc4e7`와 placement `3e981165`를 사전 확인했다. 처음 두 bootstrap은
원래 cgroup 환경을 확인하는 단계에서 S1을 만들기 전에 종료됐다. 호스트 종료 기록을 보존하고,
이번 시도가 만든 임시 자격 파일을 내용 조회 없이 정리했다.

새 세션의 두 S1을 확인한 뒤 LWS `d04ab21e` 하나를 생성하고 두 멤버를 원래 노드에 연결했다.
Spark의 실행 경로 전환 후 S1 journal의 현재성 콜백이 이미 종료된 kubelet을 다시 검사했다.
중앙 중지 뒤 배치는 `ExecutionUnknown`, 보류는 `Unknown`이다. kubelet API가 응답하지 않아
운영자가 Spark에서 원래 설정을 보존·철회했다. Spark의 Ready, heartbeat, kubelet API 응답이
복구됐으며 LWS와 두 작업 Pod의 삭제를 확인했다. 사용자 GPU 호출, 반환, 정산은 미검증이다.
[실제 kubelet 교체와 LWS 기록](../evidence/kubernetes-host-relay-2026-11-18.json)
[호스트 설치와 검증 범위](kubernetes-runtime-installation.md)

## 직전 — 2026-11-18 사고 종결과 Kubernetes 설치 사전 검사

사고 `95c2780a`는 원래 S1 두 개의 쓰기 차단과 양쪽 장치의 서명 검증을 거쳐
공식 결정 `13b6721d`로 종결했다. 해당 예약과 Credit 1,020μC 보류를 해제했다.
이번 시도의 관측기 14개·발행기 8개와 Job 소유 종료 Pod 2개의 원래 UID를 확인해 정리했다.
[사고와 복구 기록](../evidence/native-member-bind-2026-11-18.json)

새 Helm 사전 검사는 kubeconfig 또는 설치된 읽기 전용 ServiceAccount로 지정된 RuntimeClass와
노드의 UID·Ready·스케줄 가능 상태·GPU 가용 용량을 조회한다. 클러스터에서 서버 dry-run과
두 노드 읽기를 검증했다. 원래 실행기 bootstrap은 신뢰한 launcher에 고정된 네 코드 해시를
실행 전에 확인한다. 노드별 worker와 root 전용 systemd 소켓·서비스 파일을 생성할 수 있다.
Helm을 통한 서비스 설치, Kubernetes 요청을 원래 노드 실행에 연결하는 컨트롤러와
실제 GPU 실행·반환·정산 검증은 남아 있다.
[Kubernetes 설치와 노드 제어](kubernetes-runtime-installation.md)

## 직전 — 2026-11-18 실제 관측기 준비와 실행 설정 보정

배치 `306b2dfc`의 `start`가 양쪽 예약 전 S1, LWS `923a0983`의 두 Pod 배치와 양쪽
관측기·발행기 준비를 같은 세션에서 마쳤다. 첫 노드의 사전 bind에서 실행 설정 검사가 거절됐다.
노드 실행 경로 전환과 사용자 GPU 호출 전에 멈췄으며 두 원래 SSH 종료 코드는 0이다.
중앙 사고 `95c2780a`의 원문 참조 `4ca3ff45`를 보존했다. 이 시점에 해당 예약과 Credit 1,020μC가 보류됐다.

새 실행 템플릿은 기존 LWS·Volcano 메타데이터 프로필을 사용한다. 원래 승인 해시와 일치하는
manifest 및 같은 두 실제 Pod를 로컬로 다시 대조했다. 이전 sandbox 정책의 거절을 재현했고,
수정한 sandbox 정책과 기존 Create 정책이 모두 통과했다. 관련 회귀 134개가 통과했다.
[실제 실행 및 재현 기록](../evidence/native-member-bind-2026-11-18.json)

## 직전 — 2026-11-18 사고 c9204add 종결과 관측 계정 충돌 해소

배치 `997571b5`에서 예약 전 S1 두 개를 받고, LWS `54356dbd`의 같은 멤버 두 개가 배치됐다.
중앙 source 등록 두 개는 성공했다. 11월 8일 관측기가 노드별 고정 ServiceAccount 이름을 점유해
새 Kubernetes 관측기 생성 전에 멈췄다. 중앙의 시작 기한이 지난 뒤 LWS는 `ApiAbsent`가 됐다.
두 원래 SSH 종료를 exit 0과 원문으로 검증하고 새 사고 `c9204add`에 원본 참조 `752bbfc1`를 보존했다.
두 원래 S1의 실행과 쓰기를 차단했고 기존 CUDA 4KiB 검사에서 양쪽 장치의 서명 기록을 확보했다.
별도 관리자의 공식 결정 `2b537e48`이 해당 GPU 예약과 Credit 1,020μC 보류를 해제했다.

새 운영자 사전 검사에서 고정 계정의 점유를 예약 전에 보고한다. 예전 실행 구역이 사라진 뒤에도
원래 관측 Pod UID와 종료 로그를 대조하는 기존 정리 경로를 연결했다. 두 종료 로그와 소켓 복구
영수증을 보존한 뒤 예전 객체 14개와, 그중 Job 두 개가 소유한 종료 Pod 2개를 정리했다.
후속 Draft `0061f605`와 배치 `306b2dfc`는 미예약 상태로 실제 사전 검사를 통과했다.
새 `start` 명령은 두 노드 인증 뒤 S1·예약·시작 준비를 같은 운영자 세션에서 진행한다.
관련 회귀 255개가 통과했고 전체 37,362개를 수집했다.
같은 LWS의 GPU 실행·반환·비영 정산 검증은 다음 실제 실행에 남아 있다.
[설계](native-pair-input-preparation.md) · [검증](../evidence/native-observer-name-conflict-2026-11-18.json)

## 직전 — 2026-11-18 사고 765a42e9 종결과 새 LWS 배치 준비

기존 읽기 전용 helper와 별도 운영자 sudo에서 가져온 자료는 노드별 6개 파일의 전체 바이트가 일치했다.
승인된 두 원래 S1에 공식 실행 차단 표식과 immutable을 적용하고 `EPERM`과 원문 보존을 확인했다.
양쪽 실제 4KiB CUDA 검증의 서명 원문 4개씩을 기존 중앙 증거 `15a9148c`에 연결했다.
고정 제품 계정의 사고 namespace GET을 이름 한정 권한으로 보완했다.
별도 개발 관리자 계정의 결정 `1b0f690d`가 사고 `765a42e9`만 종결해 해당 예약·Credit 1,020μC 보류와 두 노드의 격리를 해제했다.
원래 시도의 영구 retirement와 미측정 이력 `Unknown`은 유지한다. [실제 복구 증거](../evidence/incident-765a42e9-originals-2026-11-18.json)

현재 구역 `215eb83f/Ready3`의 동일 정책·네트워크 객체를 재사용해 새 Draft `ea38a3ea`와 승인 배치 `997571b5`를 준비했다.
새 배치의 운영자 CLI와 budget 사전 검사를 통과했다. 보존된 운영 요청과 응답을 원래 SSH로 이어 주는 `operating`과
`observe-operating`을 추가했다. 양쪽 원래 S1과 같은 LWS의 실제 GPU 실행·공식 반환·비영 정산 검증이 다음이다.
관련 6개 파일 **212개 수집·212개 통과**, 저장소 전체 **37,355개 수집**을 확인했다. 전수 실행은 미실시다.
[운영 입력과 종료 제어](native-pair-input-preparation.md)

## 직전 — 2026-11-18 사고 765a42e9의 원래 S1과 종료 원문 확보

Spark와 workstation1의 기존 읽기 전용 helper에서 원래 SSH 내구 기록을 가져왔다. S1 SQLite 2개 총 24,576바이트,
bootstrap 응답 두 개, 원래 종료 응답과 wrapper exit0 두 개를 비공개로 보존했다. 예약 전 해시와 종료 응답 해시 일치,
같은 boot와 등록 GPU UUID를 확인했다. 공식 API가 원문 참조 `99a39cd2/ForensicReferencesRetained`를 보존했다.
운영자 sudo로 별도 읽은 사본은 노드별 6개 파일의 전체 바이트와 현재 boot·GPU 식별이 기존 사본과 일치했다.
양쪽 기존 release source의 등록 핀이 현재 공식 입력과 일치한다. 사고 `AwaitingFencing`, 원래 시도 retirement,
두 노드 격리, 예약과 Credit 1,020μC `Unknown`을 유지한다. [실제 증거](../evidence/incident-765a42e9-originals-2026-11-18.json)

관련 로컬 회귀 **88개 수집·88개 통과**다. 전체 저장소 수집·실행은 이번 증분에서 수행하지 않았다.
자동 승인 검토에서 두 호스트의 원본 S1에 대한 immutable 설정을 차단했다. 원본 쓰기와 장치 검증 호출은 0회다.
다음은 승인된 원본 두 파일의 공식 실행 차단·쓰기 봉인, 같은 source의 실제 장치 검증, 별도 관리자의 원자 결정이다.
그 뒤 새 배치에서 같은 LWS GPU 실행·반환·비영 정산을 검증한다. [복구 경계](native-pair-input-preparation.md)

## 직전 — 2026-11-18 예약 전 S1 실제 확인과 LWS 멤버 조회 수정

Spark와 workstation1의 같은 운영자 세션에서 모두 예약 전 S1 응답을 확인했다.
새 구역 `215eb83f`와 배치 `df2ed691`에서 같은 Draft를 예약했고, LWS `67ce8e1a`의
두 Pod가 각 노드에 배치됐다. Pod 목록 응답에는 항목별 타입이 없어 CLI가 멤버 검사에서 멈췄다.
당시 원본 응답을 로컬에서 다시 읽어 이전 검사의 `KeyError`와 수정 후 두 멤버 식별을 확인했다.
CLI의 중지 키 형식도 실행 전에 검증하고, 두 원래 종료 응답과 exit0을 확인한 시점에 비공개 영수증을 저장한다.

공식 API로 배치 `2324685a`를 중지했다. 운영자 터미널에서 두 원래 종료 응답을 받았고
결과 해시를 exit0 두 개와 대조했다. 중앙은 `ExecutionUnknown6`과 `ApiAbsent`를 반환했다.
사고 `765a42e9/AwaitingFencing1`을 접수했고 원래 시도의 retirement와 두 노드 실행 격리를 확인했다.
GPU 예약과 Credit 1,020μC는 `Unknown`이다. 사용자 컨테이너·GPU 호출·할당 종료·물리 반환·정산은 미수용이다.
공식 복구 조회에는 원래 원문 보존 기록과 현재 적격 probe가 아직 없다.

새 `/tmp` PostgreSQL에서 관련 11개 파일의 **446개 수집·446개 통과**를 확인했다.
저장소 전체 **37,352개는 수집만** 완료했다.
다음은 이 사고의 원래 S1 원문·종료 자료와 현재 호스트 근거로 기존 공식 복구를 진행하는 것이다.
재실행 차단과 장치 재수용을 확인한 후 새 배치에서 같은 LWS의 두 멤버·관측기·GPU 실행·반환·비영 정산을 검증한다.
P2 사용자 여정과 P3 복원·고정 RC·전체 회귀가 남아 있다.
[설계](native-pair-input-preparation.md) · [검증](../evidence/native-s1-live-2026-11-18.json)

## 직전 — 2026-11-18 새 실행 구역과 두 노드 입력

두 노드에서 현재 kubelet·설치 파일·GPU 시스템 프로세스·캐시 이미지·기존 source와
read-only NRI 소켓 및 저널 경로를 대조했다. workstation1은 현재 kubelet PID로 다시 수집했고,
관측기에는 보존된 빌드 manifest와 일치하는 완전한 이미지 이름을 선택했다.
실제 새 구역 `215eb83f/Ready3`의 11개 객체와 정책 rev8을 확인했다.
유효 기한은 **2026-11-19 14:42:39 KST**다. 기존 scope worker는 원래 UID·spec으로 복귀해 Ready1이다.
새 실행 ServiceAccount의 GET-only 객체 8개를 설치하고 실제 권한 검토 25개를 대조했다.
gateway API·worker가 기존 Deployment UID를 유지한 채 Ready2·재시작0으로 돌아왔다.
새 배치 `df2ed691/Approved1`, 실행 namespace의 비활성 정책 슬롯 2개와 webhook 적용 범위를 확인했다.
사용자 Draft `01dd10f8/Draft1`은 미예약 상태다. 실제 입력으로 운영자 CLI 사전 검사를 통과했다.

운영자 CLI의 admission에 기존 Kubernetes HTTPS 클라이언트를 연결했다.
자격 기한은 기존 실측 준비 계획의 1,800초를 사용한다.
관련 2개 파일에서 **125개 수집·125개 통과**했다. 전체 저장소 회귀는 미실시다.
다음은 개발 호스트의 운영자 터미널에서 두 노드를 인증하고 예약 전 실제 S1을 읽는 것이다.
이어 같은 LWS GPU 실행·반환·중앙 정산을 확인한다.
[설계](native-pair-input-preparation.md) · [검증](../evidence/native-live-preparation-2026-11-18.json)

## 직전 — 2026-11-18 관측기·실행 자격·운영자 CLI 연결

운영자 CLI가 원래 SSH 두 연결을 유지하며 기존 Kubernetes TokenRequest, 새 kubelet 신원 조회,
두 노드의 관측 준비와 기존 admission·실행·종료 경로를 호출한다. 발급 전후 구역·배치·실행 계정과
CA를 재검사한다. 발급 또는 전송 응답이 불확실하면 자동 재전송하지 않는다.
관련 9개 파일에서 고유 **339개 수집·339개 통과**했다. 전체 저장소 회귀는 미실시다.
실제 클러스터에서는 Ready인 Kubernetes API 주소와 Spark·workstation1의 기존 helper 신원을 읽었다.
공식 GET 7개에서 이전 구역 `4ebe7670/Absent104`, 정책 rev7 만료, 기존 Draft1 미예약을 확인했다.
실제 TokenRequest·관측기 기동·새 구역/배치·S1·GPU·반환·정산은 미실행이다.
다음은 infrastructure·source·image와 두 host impact 입력을 채워 CLI 사전 검사를 실행하고,
sudo를 입력할 운영자 터미널의 실행 창에서 새 구역·정책 CAS·배치를 준비하는 것이다.
그 창에서 예약 전 두 S1과 동일 LWS의 GPU·원문/headACK·반환·중앙 비영 정산까지 확인해야 P1-O3를 닫을 수 있다.
이후 같은 설치의 P2 사용자 여정과 P3 복원·고정 RC 검증이 남아 있다.
[설계](native-pair-input-preparation.md) · [검증](../evidence/original-native-operator-2026-11-18.json)

## 직전 — 2026-11-18 운영자 세션과 두 노드 입력 확인

개발 호스트에서 root 소유 원격 선언을 검사할 수 있다. 같은 운영자 프로세스가 두 SSH 인증,
단회 자격 발급·노드별 TLS, 양쪽 packet 검증과 S1 응답을 처리하는 경로를 구현했다.
기존 admission에 같은 driver를 전달하기 전에 실제 승인·실행 계정의 현재성을 조회한다.
Spark·workstation1에서 GPU 매핑과 각 드라이버 라이브러리 5개, 레이아웃 pin 29개,
runc·kubelet 설정을 읽기 전용으로 대조했다.
관련 23개 파일의 고유 **1,022개 수집·1,022개 통과**를 확인했다.
첫 실행의 Go 캐시 설정 오류 17개는 기존 오프라인 캐시로 해당 파일을 다시 실행해 해결했다.
다음은 해당 설치의 관측기·source·image asset·자격 발급 및 터미널 진입점 연결,
실행 직전 새 유효 구역·정책·배치 준비와 실제 두 노드 S1이다.
같은 LWS GPU·raw/headACK·안전한 반환·중앙 비영 정산 P1-O3와 P2/P3가 남아 있다.
[설계](native-pair-input-preparation.md) · [검증](../evidence/operator-native-session-2026-11-18.json)

## 직전 — 2026-11-18 독립 template 작성·메모리 operating TLS

[구현 계약·남은 연결](native-pair-input-preparation.md) · [검증](../evidence/native-template-authoring-2026-11-18.json).
기반 `00f1aad6`. 개인 시험 코드에 남았던 독립 template 작성과 새 loopback mTLS 생성을 공식 Python 경로로 옮겼다.
준비 CLI의 `--author`는 사용자 spec/project/pool·이미지·배치·독립 resource/kubelet/GPU mount/source 사실을 기존 compiler로 검증한다.
기존 template/packet을 retarget하지 않고 미래 Group/Pod·source/key·예약·회계기를 만들지 않는다. 원래 owner 검사도 유지했다.
TLS는 노드별 새 키·별도 EKU/SAN/DER pin·기한과 생성 전중후 현재 검사를 쓰며 비밀을 파일/공개 receipt에 저장하지 않는다.
관련19전체 **768수집/768실행/768통과**·신규41부분집합·실패/오류/skip/중복0·경고2·pytest328.10초/runner329.13초다.
새 `/tmp` PG 종료·제거·2,393 source pin 동일·Ruff/format5/mypy3를 확인했다. 초기28오류/중간28중7실패·40중1실패와 직전642는 미합산이다.
SQL68/lock·원본11/동결45/내구92·보존35 비기동·직전50/새39 감사참조를 확인했다.
전체 저장소 수집/실행은 미실시다. 합성 template와 실제 로컬 TLS의 성공은 root native/S1/GPU 수용이 아니다.
실제 공식 GET7은 기존 `4ebe7670/Absent104`·만료 정책rev7·같은 Draft1 미예약을 확인했다. 실제 쓰기/SSH/sudo/GPU는0이다.
만료 구역을 Ready renew하지 않았고 Unknown도 해제하지 않았다. 실제 입력/명령 연결 후 실행 직전에 새 유효 구역·정책 CAS·배치를 준비한다.
**현재 실제 root-owner 조건의 입력 수집/검증·운영자 실행 명령은 아직 미완료**다. 원래 caller 연결→예약 전 S1→같은 LWS GPU/raw/headACK/end/fence·기존 중앙 비영 정산/반환이 다음 P1-O3다.
같은 P2 사용자 여정→P3 비영 복원/고정RC·전체 회귀·첫 배포판은 미완료다. 완료한 GPU-free 수명·사고 종결/변경 없는 설치는 반복하지 않는다.

## 직전 — 2026-11-17 공식 입력 조립·준비 CLI와 현재 두 FIRST

[계약·명령·미완료 조건](native-pair-input-preparation.md) · [검증](../evidence/native-input-assembly-2026-11-17.json).
기반 `61e1afcc`. 별도 FIRST/placement/template/asset 입력을 기존 검증기로 결합하는 공식 Python/준비 전용 CLI를 구현했다.
기존 pair 검사를 `bind_rows`로 공유하고 두 입력 전부 검사 뒤 배타 출력/fsync한다. 비밀 필드·부정합·만료·경쟁/부분 출력의 재시작 채택을 거절한다.
현재 실제 사용자 계정 `workload`와 native `agent-execution`은 다르므로 실행 SA 이름/UID를 별도 명시 입력으로 받는다. 현재 자격/권한 검사를 대신하지 않는다.
관련17전체 **642수집/642실행/642통과**·신규44부분집합·실패/오류/skip/중복0·경고2·pytest91.45초/runner92.38초다.
중간18/38/636과 직전517 미합산·전체 저장소 수집/실행은 미실시다. 새 `/tmp` PG 종료·제거·2,389 source pin 동일·Ruff/format3/mypy2를 확인했다.
실제 공식 GET7은 같은 scope `4ebe7670/Ready3`·정책rev7·미예약 Draft1·배치 `544fe580/Approved1`·spec을 확인했다.
승인된 기존 helper의 공개 FIRST를 각1회 실행해 같은 boot·설치987/manifest·빈 독립 native root를 확인했다. 실행 NS/SA UID 추가 metadata1조회도 수용했다.
현재 kubelet PID는 workstation1 `1623817`·Spark `2215394`다. 과거 PID/FD는 채택하지 않는다. 임시 read FD는 닫혔으며 원래 실행 custody/물리 반환 증거가 아니다.
SSH/sudo·native/S1/GPU·자격 발급·실제 DB/서비스/host 설정·RBAC 변경0이다. 원래 CA/issuer/subject·메모리 token/자기 터널2개 종료·SQL68/lock/원본11/동결45/내구92/보존35 비기동·이전33/새50 감사참조를 보존했다.
**전체 현재 template/관측·operating TLS 입력과 실제 운영자 실행 명령은 아직 미완료**다. 준비 전용 CLI를 S1/GPU 실행 명령으로 보고하지 않는다.
다음은 현재 독립 template/resource/kubelet/infrastructure·source/asset/관측 입력과 메모리 자격/TLS의 원래 caller 연결→예약 전 S1→같은 LWS GPU/비영 중앙 정산·지원P1이다.
기한은 **2026-11-18 12:23:32 KST**이며 실제 실행 전 다시 확인한다. 완료한 gateway/GPU-free 수명·사고 종결은 반복하지 않는다. 같은 P2/P3·전체 회귀·첫 배포판은 미완료다.

## 직전 — 2026-11-17 관리/native 신원 연결 보완·전체 완료 범위 재확인

[연결 수정·남은 세 종료 조건](native-pair-input-preparation.md) · [검증](../evidence/native-management-binding-2026-11-17.json).
기반 `f5a8ba3d`의 gateway 인계는 완료 상태다. 원래 `Current`에 native 행을 직접 넘기면 관리 신원과 달라 거절되는 공백을 재현·수정했다.
`native_current`는 같은 host/SSH/설치·cluster/node/boot를 대조한 뒤 원래 관리 행으로 기존 현재성 검사를 호출한다.
새 attempt와 실행 신원을 분리하되 native 인증·인가/원래 owner·CAS·회계 검사를 대신하거나 완화하지 않는다.
관련15전체 **517수집/517실행/517통과**·신규24부분집합·실패/오류/skip/중복0·경고2·pytest89.69초다.
집중61/초기 sandbox61수집·23통과·38실패는 미합산이다. root 파일 소유자 매핑 밖의 원래 검사로 최종 통과했고 제품 검사를 완화하지 않았다.
새 `/tmp` PG 종료·제거·2,387 source pin 동일·Ruff/format3/mypy1·SQL68/lock/원본11/동결45/내구92/보존35 비기동을 확인했다.
실제 공식 GET5/metadata13은 scope `4ebe7670/Ready3`·정책rev7·기존 Draft1 미예약·실행 NS/SA/Queue UID와 두 관리 연결을 확인했다.
기한은 **2026-11-18 12:23:32 KST**다. 실행 계정 인증/자격 발급·SSH/sudo/native/S1/GPU/실제 DB 쓰기는0이다. 이전 감사469와 새33참조를 보존했다.
**첫 배포판은 미완료이며 “거의 완료/시험만 잔여”로 판정하지 않는다.** 완료율·완성 날짜를 뒷받침할 근거도 아직 없다.
남은 종료 조건은 **P1 같은 실행의 GPU→독립 관측/반환→비영 중앙 정산·지원 다중노드/장애**, **P2 같은 설치의 공식 사용자 여정**, **P3 비영 복원·고정RC/전체 회귀**다.
바로 다음은 현재 native/관측·operating TLS 입력/운영자 명령 완성→같은 원래 pair의 예약 전S1이다. 완료한 gateway/GPU-free 수명·사고 종결은 반복하지 않는다.
기존 기반 API/CLI·정책/회계·설치 코드와 통합 실제 수용을 구분한다. 환경 복구 외 연결 코드 오류/반복 준비도 지연에 포함하며 선택 기능은 추가하지 않는다.

## 직전 — 2026-11-17 gateway 실제 인계·설치 CLI/배치 수용

[실제 인계·복구·보존·다음](current-gateway-handoff-acceptance.md) · [검증](../evidence/current-gateway-handoff-acceptance-2026-11-17.json).
기존4구역 Absent를 확인하고 새 `4ebe7670/Ready3`11객체·정책CAS6→7·기존 `01dd10f8/Draft1`을 준비했다. 새 Draft/예약0이다.
기한은 **2026-11-18 12:23:32 KST**다. 실제 활성 선행 owner348e에서 gateway를 인계·중지·복귀·seal했다.
원래 Deployment2 UID/동일 TLS·현재 중앙 캐시 runtime을 유지하고 새 Pod2 Ready/restart0·설치된 CLI TLS GET5 exit0을 확인했다.
현재 배치 `544fe580/Approved1`·사용자 preflight·새10접근/재생0·옛8 UID/RV 조건 철회/재생0·철회 후 검사도 수용했다.
총 새33객체·gateway CAS7·scope worker CAS2/원래 spec Ready1 복귀다. 중앙4 UID/spec·Secret hash와 기존13실행/quota/사용자 노출은 같다.
삭제됐던 과거 `/tmp`10파일은 기존 보존 bytes/원래 SHA로 복원·선행32 pin 검증했다. 과거 FD/프로세스나 현재 권한을 채택하지 않았다.
출력 경로 충돌·CA 필드 오류는 효과 전, 중앙 endpoint 배치 ApiError는 최초 상태/code 미보존으로 구분·원본 보존했다. gateway GET 뒤 같은 body/key/CAS로 수용했다.
관련12전체 **367수집/367실행/367통과**·신규0·실패/오류/skip/중복0·경고2다. 직전361/688 미합산·전체 전수는 아직이다.
새 `/tmp` PG 종료·제거·2,386 source pin 동일·SQL68/lock/원본11/동결45/내구92/보존35 비기동·감사469참조를 확인했다.
제품/시험 Python·SQL·lock 변경0·이미지 build/import/host/driver/Rancher/BPF/reset/reboot·source 회전0이다.
다음은 **현재 native·관측/TLS 입력 완성→원래 pair의 예약 전S1→같은 LWS GPU/raw/headACK/end/fence·비영 중앙 정산/지원P1→같은P2/P3·고정RC/전체 회귀**다.
완료한 gateway 인계·GPU-free 수명·사고 종결을 반복하지 않는다. 새 native/S1/GPU/정산·첫 배포판은 아직 미완료다. 아래는 이전 이력이다.

## 직전 — 2026-11-15 새 실행 구역·미예약 사용자 Draft 실제 준비

[실제 범위·실패/복귀·다음](fresh-user-scope-acceptance.md) · [검증](../evidence/fresh-user-scope-acceptance-2026-11-15.json).
같은 개발 설치에 새 scope `ae62a1b8/Ready5`의11객체를 설치·UID 대조했고 정책CAS5→6·새 `01dd10f8/Draft1`을 공식 API로 생성했다.
새 scope/정책 기한은 **2026-11-16 00:13:15 KST**이며 예약·GPU 실행은 요청하지 않았다. 과거 Unknown을 다시 Draft로 바꾸지 않았다.
최초 namespace CreateRejected/Failed3을 보존·공식 CAS Reconcile과 기존 one-shot worker로 같은 계획을 수용했다. 최초 HTTP 상태/처리 프로세스는 미확정이다.
scope worker만 원래 UID/spec의1→0→1 CAS·Ready1로 복귀했고 named GET/DELETE 권한4객체를 설치·재생POST0을 확인했다.
기존 gateway 인계용 TLS Secret/Role/Binding3개도 생성·재생0·독립 UID/body/TLS 대조했다. 총 새18객체이며 기존 gateway2개 UID/spec은 같다.
최종 기존12개 실행·quota·사용자 Credit 노출은 전후 동일하다. 전체 금융 DB snapshot이나 GPU 물리 반환 검증으로 해석하지 않는다.
관련13전체 **361수집/361실행/361통과**(295+66·신규0)·실패/오류/skip/중복0·각 프로세스 경고2다. 직전688 미합산·전체 저장소 전수는 아직이다.
두 새 `/tmp` PG 종료·제거·2,386 source pin·SQL68/lock/원본11/동결45/내구92/보존35 비기동·감사191참조를 확인했다.
제품 코드/SQL·기존 이미지·노드/source·Rancher·GPU/Unknown/Credit 종결 변경0이다. gateway 실제 인계/새 배치·route와 native/S1/GPU/비영 정산은 아직이다.
다음은 **현재 기한 안의 gateway 실제 인계→새 배치/route·원래 native/관측 수명→같은 LWS GPU/비영 정산 P1→같은P2/P3·고정RC/전체 회귀**다.
완료한 구역 설치·GPU-free SSH 수명은 반복하지 않으며, 만료 뒤 아래 Ready snapshot을 현재 권한으로 쓰지 않는다. 첫 배포판은 미완료다.

## 직전 — 2026-11-13 현재 API 상태 확인·native 입력의 연결 전 검사

[수정·현재 상태·다음 실행](native-pair-input-preparation.md) · [검증](../evidence/native-pair-input-preparation-2026-11-13.json).
기존 packet 검사기를 준비/송신에 공유하고 양쪽 선언의 prefix/manifest/단회 stage·typed 입력을 SSH/sudo 전에 대조하도록 연결했다.
새 검사기/회계기나 경로 자동 치환 없이 현재 권한·같은 owner·단회 송신을 유지하며 token/packet은 pair에 저장하지 않는다.
관련20전체파일 **688수집/688실행/688통과**·신규20부분집합·실패/오류/skip/중복0·경고2·pytest74.17초/runner75.02초다.
초기 fixture import20오류와 중간 TEST prefix4실패는 보존·미합산이다. 새 `/tmp` PG 종료·제거·Ruff/format4/mypy2·보호자료를 확인했다.
실제 공식 API GET9성공/1NotFound·Kubernetes metadata24조회를 수행했다. 기존 CA/issuer/key/subject를 쓰고 token은 메모리만 사용했다.
현재 목록의 기존12개는 모두 ExecutionUnknown·활성 engine profile0·scope3개 Absent이며 사용자 정책rev5도11월8일 만료다.
목록을 GPU/예약/Credit 상태로 해석하지 않는다. NotFound는 과거 배치 profile ID를 engine GET에 사용한 조사 코드 오류다.
그 전 CA 경로/Client 메서드명 오류2건은 HTTP 전 실패로 별도 보존했다. 새 상위 kubeconfig나 권한 부족 문제는 아니다.
실제 scope/정책/Draft·SSH/sudo/native/S1/GPU/정산·DB 쓰기는0이고 완료한 GPU-free 수명을 반복하지 않았다.
다음은 **새 유효 scope·정책 CAS·미예약 Draft·현재 gateway/배치/route·TLS/노드 선언→같은 원래 S1/LWS GPU·비영 중앙 정산**이다.
Absent scope의 Ready 전용 renew·과거 Unknown 재실행·기존 token/FD 채택은 하지 않는다. 지원P1→같은P2→P3/고정RC·전체 회귀/첫 배포판은 미완료다.
아래는 이전 이력이며 당시 Draft/Ready scope를 현재 착수점으로 재사용하지 않는다.

## 직전 — 2026-11-12 정상 native SSH 권한 축소·원래 pair 연결 구현

[구현·관리/실행 신원 구분·다음 실제 실행](native-ssh-pair-handoff.md) · [검증](../evidence/native-ssh-pair-handoff-2026-11-12.json).
GPU 없는 양 노드 실제 수명 수용은 완료 상태다. 이를 반복하지 않고 정상 실행 연결의 코드 공백을 수정했다.
기존 제한 Pod와 달리 sudo SSH child에는 native의 정확 capability/NNP 구성을 맞추는 단계가 없었다.
새 native child만 private 입력 전에 기존 제품 mask로 축소·실제 `/proc` 대조하도록 연결했다. 정책/원래 검사 완화·권한 획득은 없다.
기존 SSH 두 개/같은 caller PID·thread·pending gate를 보유하고 기존 FirstPilotDriver 한 개에 연결하는 공식 어댑터를 구현했다.
현재 native 선언에서 namespace/실행 subject를 바인딩하며 관리자 kubeconfig 신원을 native 실행 신원으로 재사용하지 않는다. token/packet은 보관하지 않는다.
관련19전체파일 **668수집/668실행/668통과**·신규44부분집합·실패/오류/skip/중복0·경고2·pytest78.77초/runner79.71초다.
초기38/37의1실패는 기존 output 거절의 TEST 예외형 단언이었다. 수정 뒤 중간662와 직전624는 최종에 미합산이다.
새 `/tmp` PG 종료·제거·Ruff/format5/mypy3·SQL68/lock/원본11/동결45/내구92·보존35DB 비기동·직전 실제 audit53을 확인했다.
실제 metadata-only6조회는 같은 관리자 신원·지정 UID/boot/namespace·양 노드 Ready를 확인했고 새 고정 명령 compile을 통과했다.
이는 접속 기준점일 뿐 완성 native packet이 아니다. 실제 root 권한 축소/native/S1/GPU/비영 정산·실제DB 쓰기0이며 과거 실패 원인을 소급 확정하지 않는다.
다음은 **현재 Draft/profile/route·observer/operating TLS·노드 선언을 위 어댑터로 묶어 예약 전 S1→정상 같은-ID LWS GPU/raw/headACK/end/fence·비영 중앙 정산**이다.
지원 P1→같은 설치 P2→P3/비영 복원·고정RC/최종 전체 회귀·첫 배포판은 미완료다. 아래는 이전 이력이다.

## 직전 — 2026-11-12 양 노드 kubelet 한정 SSH 수명 실제 수용

[실제 결과·범위·정상 실행으로의 전환](kubelet-ssh-actual-acceptance.md) · [검증](../evidence/kubelet-ssh-actual-acceptance-2026-11-12.json).
운영자가 실행한 Spark→workstation1 두 결과/보존14파일에서 `ReplacementObserved`·같은 peer/SSH exit0·내구 terminal을 확인했다.
이는 **GPU 없는 kubelet 한정 실제 수명 시험 통과**다. 새 인증/수명 시험을 현재 선행조건으로 반복하지 않는다.
후속 일반 SSH 각1회·현재 GET에서 같은 boot/agent/containerd·정확 새 kubelet을 확인했고3노드 Ready·제품7 Ready·Longhorn10 healthy다.
Ready는 metadata 관측이며 `node_ready_verified=false`나 물리/정산 false는 실패 표기가 아니라 권한 경계다.
기존 진단 session/과거 GPU FD를 native 수명으로 채택하지 않는다. 기존 설치/키를 쓰는 새 native transport 매개변수2개만 로컬 준비했다.
실행 가능한 native packet/운영자 명령·실제 GPU/비영 정산은 아직이다. 실제 새 sudo/신호·DB 쓰기0이며 이전 원문/사고 종결을 보존했다.
새 CPU 시험7개로 터미널 인증→기존 paired native startup/driver·same pending·잘못된 두 번째 packet의 첫 송신 차단·진단 owner 채택 거절을 검증했다.
관련17전체파일 **624수집/624실행/624통과**·신규7부분집합·실패/오류/skip/중복0·경고2·pytest70.75초/runner71.70초다.
집중7/직전617은 미합산이다. 새 `/tmp` PG 종료·제거·Ruff/format·SQL68/lock/원본11/동결45/내구92·보존35DB 비기동을 확인했다.
다음은 **현재 새 native 입력/원래 SSH·예약 전 S1→정상 같은-ID GPU/raw/headACK/end/fence·비영 중앙 정산 P1→같은 설치 P2→P3/RC·최종 전체 회귀**다.
첫 배포판/전체 저장소 회귀는 미완료다. 아래는 이전 이력이며 당시의 미수용 표기를 현재 상태로 반복하지 않는다.

## 직전 — 2026-11-12 단회 실행 중단·실패 단계/비밀 없는 진단 보완

[실제 확인·원인 구분·수정·새 단회 명령](kubelet-ssh-failure-diagnostics.md) · [검증](../evidence/kubelet-ssh-failure-diagnostics-2026-11-12.json).
운영자 명령이 `RejectedOrUncertain`으로 끝났고 기존 기록은 Spark launch intent까지다. **당시 정확한 실패 원인은 기록 부족으로 미확정**이다.
노드/권한 문제나 신호 미전달·GPU 반환을 기록 부재로 단정하지 않는다. 소비한 기존 output/attempt는 재생하지 않았다.
현재 Spark 일반 SSH/동길이 무동작 전달 exit0·sudo true/EOF prompt·같은 고정 명령의 reader 도달/입력 전 의도 중단을 확인했다.
실제 비밀번호/control 대상/재시작 frame·서비스/GPU/DB 변경0이며 root READY나 실제 재시작 수용으로 표시하지 않는다.
양 노드의 같은 boot/agent/containerd/kubelet PID/start도 다시 확인했다. 상위 kubeconfig/root SSH/NOPASSWD를 요구하지 않는다.
기존 CLI에 닫힌 phase/error/errno·원래 Popen/관측 종료·인증 checkpoint/허용 태그와 배타 failure 기록을 추가했다.
예외/argv/인증 stderr/비밀번호는 기록하지 않으며 신원·current·단회 신호/응답 검사·회계 규칙은 완화하지 않았다.
다음은 새 단회 운영자 명령의 실제 결과·원문/종료 수용→정상 P1/비영 정산→같은P2→P3/RC·최종 전체 회귀다.
관련16전체파일 **617수집/617실행/617통과**·신규22부분집합·실패/오류/skip/중복0·경고2·pytest67.91초/runner68.80초다.
집중70/검토 전617·직전595는 미합산이다. 새 `/tmp` PG 종료·제거·Ruff/format3/mypy2·SQL68/lock/원본11/동결45/내구92·보존35DB 비기동을 확인했다.
이전 audit58·원래 실패3파일과 이번 audit53을 보존했다. 첫 배포판과 실제 독립 수명·전체 저장소 회귀는 **미완료**다. 아래는 이전 이력이다.

## 직전 — 2026-11-12 양 노드 sudo 인증 확인·GPU 없는 kubelet 한정 수명 진단

[구현·정확 대상·영향·복구·명령](kubelet-ssh-survival-probe.md) · [검증](../evidence/kubelet-ssh-survival-probe-2026-11-12.json).
운영자 실행 결과 파일에서 두 노드 `AuthenticatedNoBootstrap`/예상 SSH exit1을 확인했다. **기존 터미널 sudo 경로는 실제 확인됐다.**
native/GPU/서비스 동작과 원래 child terminal 검증은0이다. 이전 root SSH/비밀번호 경로 확인을 현재 차단으로 반복하지 않는다.
같은 일반 계정 읽기 전용 SSH2회로 agent/containerd/kubelet PID/start·부모·boot를 고정했다. 별도 system containerd는 제외했다.
현재 metadata에서3노드 Ready/Longhorn10볼륨 healthy·제품 workstation1/Rancher Spark+workstation2 배치를 확인했다. 이동·DB/권한 변경0이다.
기존 transport/TTY/root wrapper/내구 응답·검사기를 재사용하는 별도 GPU-free session/공식 CLI를 구현했다.
닫힌 두 요청·원래3pidfd/current·배타 fsync intent 뒤 kubelet SIGTERM1회·같은 agent/containerd/새 kubelet·같은 SSH/peer·종료 inventory를 대조한다.
timeout/불명확은 같은 pending만 관측하고 재전송/전체 RKE2 재시작/owner adoption/회계 효과는 없다.
현재 새 단회 plan의 metadata-only 검증도 통과했다. **실제 kubelet 재시작은 아직 실행하지 않았다.**
다음은 준비한 Spark→workstation1 순차 운영자 명령 결과/원문·종료·전후 현재 상태 수용→정상 P1/비영 정산→같은P2→P3/RC·최종 전체 회귀다.
관련15전체파일 **595수집/595실행/595통과**·신규41부분집합·실패/오류/skip/중복0·경고2·pytest75.53초/runner76.40초다.
집중26/직전590·595/594 두 후보·595/584 복구 호환 후보는 보존·미합산이다. 새 `/tmp` PG는 종료·제거했다.
Ruff/format6/mypy5·SQL68/lock/원본11/동결45/내구92·보존35DB 비기동·이전 audit39를 확인했다.
전체 저장소 회귀와 첫 배포판은 **미완료**다. 아래는 이전 이력이다.

## 직전 — 2026-11-12 운영자 SSH 인계 CLI·현재 클러스터 계획 대조

[명령·영향·판정 경계](operator-ssh-control-handoff.md) · [검증](../evidence/operator-ssh-control-handoff-2026-11-12.json).
공식 `python -m scripts.check_original_ssh_control`로 기존 SSH/sudo/root READY를 확인하되 native bootstrap 없이 자기 입력을 닫도록 연결했다.
plan SHA/현재 사용자·지정 UID/boot·기존 자격/host key/current pin을 검사한다. 인증/종료 지연은 같은 handle을 관측하고 재기동/재전송/다른 계정 fallback은 없다.
원격 stage/응답 intent는 보존하며 SSH exit를 원래 child terminal/GPU 반환/정산 증거로 쓰지 않는다. RKE2/서비스/GPU 동작은 없다.
READY를 남은 길이까지만 묶어 읽어 다음 byte 미소비를 유지하면서 글자별 API 조회 반복을 제거했다. kubectl cache는 private plan 부모 아래로 한정했다.
관련14전체파일 **554수집/554실행/554통과**·신규38부분집합·실패/오류/skip/중복0·경고2·pytest74.33초/runner75.18초다.
초기180/178(예외 예상형),551/533/18오류(개발 Python 파일 보호),554/553(umask TEST 준비)는 보존·미합산이며 제품 검사를 완화하지 않았다.
새 `/tmp` PG 종료·제거·Ruff/format4/mypy2·SQL68/lock/원본11/동결45/내구92·보존35DB 비기동·이전 audit14를 확인했다.
현재 클러스터 validate-only 2회/metadata8조회가 통과했고 같은 UID/boot/subject·사용자 namespace를 확인했다. SSH/sudo·Secret/exec·서비스/GPU/실제DB 변경0이다.
기존 설정의 키 경로 metadata만 읽어 두 노드의 private 단회 plan/운영자 명령을 준비했다. **실제 password 입력·root wrapper 수용은 운영자 명령 결과 대기**다.
다음은 그 결과→정확 kubelet/DB/Rancher/스토리지 영향·원복 고정→GPU 없는 같은 원래 SSH의 실제 재시작 수명이다.
그 뒤 정상 P1/비영 정산→같은P2→P3/RC·최종 전체 회귀이며 첫 배포판은 **미완료**다. 아래는 이전 이력이다.

## 직전 — 2026-11-12 기존 sudo 관리 방식 확인·터미널 인증 연결 구현

[계약·원인·다음 실제 시험](operator-terminal-sudo.md) · [검증](../evidence/operator-terminal-sudo-2026-11-12.json).
운영자가 양 노드의 sudo UID0·기존 boot·active rke2-agent/PID1226·2212를 확인했다. rke2-server inactive는 고장 근거가 아니다.
agent의 같은 일반 계정 sudo-n id 각1회는 모두 exit1/비밀번호 필요였다. **관리 방식은 확인됐으며 상위 kubeconfig/root SSH가 필요한 문제가 아니다.**
기존 원래 SSH에 명시적 터미널 sudo 인증을 연결했다. challenge 뒤 단1회 입력·root/boot/host/prefix/manifest READY 뒤에만 기존 startup을 허용한다.
기본 sudo-n·host key/실행 파일/current pin은 유지한다. 비밀번호 없는 sudo/새 계정·키·RBAC·회계기를 만들지 않는다.
timeout은 같은 gate/child를 이어 읽고 중복 prompt·입력 취소/오류·철회·신원/gate 교체를 거절한다. 비밀번호·인증 stderr는 저장하지 않는다.
관련13전체파일 **516수집/516실행/516통과**·신규47부분집합·실패/오류/skip/중복0·경고2·pytest63.43초/runner64.39초다.
초기124/107통과/5실패/12오류는 sandbox의 root 소유자 매핑과 TEST argv 단언 문제였고 검사를 완화하지 않았다.
중간124/509(실행 중 소스 변경으로 후보 수용 제외)/검토 전513은 최종516과 합산하지 않는다. 새 `/tmp` PG 종료·제거·정적 검사/보호자료를 확인했다.
이는 로컬 구현/시험이다. 실제 터미널 인증/원격 wrapper 공급·kubelet 재시작/GPU·비영 정산 수용은 아직이며 서비스/키/정책/실제DB 변경0이다.
다음은 **운영자 터미널 실행 인계→현재 kubelet/영향/원복 고정→GPU 없는 같은 원래 SSH의 실제 수명 수용**이다.
RKE2 전체 서비스 재시작을 kubelet 한정 시험으로 대신하지 않는다. 이후 정상 P1→같은 설치 P2→P3/RC·최종 전체 회귀이며 첫 배포판은 **미완료**다.
아래는 이전 이력이며 root SSH/관리 방식 승인 대기를 현재 작업으로 반복하지 않는다.

## 직전 확인 — 2026-11-12 승인된 root SSH 조회의 인증 거절

[실제 결과·보존 근거](../evidence/approved-root-id-2026-11-12.json).
사용자가 명시 승인한 기존 root SSH의 `/usr/bin/id -u`만 workstation1(10.1.92.11)·Spark(10.1.92.13)에 각1회 시도했다.
두 SSH 모두 **exit255/Permission denied (publickey,password)**로 인증이 거절됐다. 원격 id 실행0·UID 확인0이다.
승인 대기는 해소됐으며 현재 확인된 조건은 root SSH 인증 불가다. root 로그인 정책/키 등록/선택 중 무엇이 원인인지는 조사하지 않았다.
다른 키/계정·sudo·helper로 재탐색하지 않았고 키/권한/설치/서비스 재시작·GPU/DB 변경0이다.
다음은 **이미 사용 중인 허용된 관리 접속 방식 또는 기존 키 파일 경로 확인**이다. 비밀값을 채팅으로 받거나 root SSH를 자동으로 열지 않는다.
그 뒤 현재 환경/대상/영향/원복을 확인하고 별도 범위의 GPU 없는 SSH/kubelet 수명→정상 P1→동일P2/P3를 진행한다.
이번 새 pytest 수집/실행/통과0·직전421/469/250 미합산이며 SQL68/lock/원본11/동결45/내구92·보존35DB 비기동을 확인했다.
비공개 audit12참조를 보존했다. 첫 배포판은 **미완료**다. 아래 미승인 표기는 11월8일 당시 이력이다.

## 직전 차단 — 2026-11-08 실제 관리 실행 경로 확인 필요

[차단 감사·근거](../evidence/management-execution-blocker-2026-11-08.json) · [기존 접근 확인](kubelet-independent-installer-control.md).
직전 증분은 진전이다. 같은 관리 실행 선행조건이 f589212f/e3784d9d/83c00f55 세 증분 동안 미확정인 것을 확인했다.
독립 SSH 제어·내구 응답/재시작 검사·기존 두 조회 계획의 공식 설치 준비와 현재 배치 읽기는 완료했다.
기존 두 SSH 계정 UID1000은 성공했으나 `sudo -n -- id -u`는 비밀번호가 필요했다. 별도 root SSH 조회는 안전 검토로 실행 전에 거절됐다.
더 높은 kubeconfig 문제가 아니다. 같은 거절을 재탐색하거나 privileged helper로 우회하지 않는다.
필요한 외부 입력은 **기존 workstation1/Spark root SSH에서 id-u만 확인할 명시적 승인 또는 이미 허용된 비대화형 관리 실행 경로**다.
새 계정/키·sudo 정책·서비스·노드 변경은 요구하지 않고 비밀값을 채팅으로 받지 않는다.
그 뒤 대상/영향/원복을 재확인하고 GPU 없는 같은 원래 SSH/kubelet 수명→정상 GPU/비영 정산 P1→동일P2/P3로 진행한다.
이번 새 pytest 수집/실행/통과0·원격/host/DB/GPU 동작0이다. 이전421/469/250을 합산·재실행하지 않았다.
현재 소스 pin·이전 audit57/28/34·SQL68/lock/원본11/동결45/내구92·보존35DB 비기동을 재확인했다. 첫 배포판은 **미완료**다.
진행 조건이 확인될 때까지 선택 기능·반복 조회로 실제 수용을 대신하지 않는다. 아래는 완료한 직전 증분이다.

## 직전 — 2026-11-08 필수 실행 계정 조회 계획 공식화·실제 영향 읽기

[기존 두 계획·공식 운영 명령](executor-read-install-plans.md) · [검증](../evidence/executor-read-install-plans-2026-11-08.json).
실제 누락 이력의 member v3/infrastructure v4를 기존 renderer의 단일 옵션으로 생성하도록 연결했다.
같은 입력 snapshot의 두 기존4객체 계획이며 GET 범위는 그대로다. 자기 namespace StatefulSet GET 외에는 이름 한정이다.
기존 비공개 directory helper로 durable 비-/tmp 출력·배타 생성/부분 실패·재사용 거절을 연결했다.
설치/현재 권한/재개/UID 철회는 기존 owner 원장을 재사용한다. 새 RBAC 정책·회계기·실제 설치는 없다.
관련10전체파일 **250수집/250실행/250통과**·신규23부분집합·실패/오류/skip/중복0·경고2·pytest404.54초/runner405.98초다.
초기23/22통과/1실패는 위 StatefulSet GET 단언 오류였고 정책 변경 없이 수정했다. 집중23/직전469 미합산·전체 회귀는 아직이다.
새 `/tmp` PG 종료·제거·Ruff/format2/mypy1·SQL68/lock/원본11/동결45/내구92·보존35DB 비기동·이전 audit와 이번34참조를 확인했다.
실제 metadata-only CLI6회 중5 exit0/출력 형식 오류1은 실패 suffix만 수정했다. 두 노드 UID/boot·Ready와 Pod metadata132행을 확인했다.
Spark에 Rancher2/Longhorn14, 현재 제품 API/worker2/OIDC/DB5개는 workstation1에 있다. 배치/Ready는 스토리지 건강이나 재시작 안전 증명이 아니다.
Secret/exec/sudo/root·RBAC/host/서비스/DB/GPU 변경0이다. Rancher 이동이나 노드/RKE2 재시작을 실행하지 않았다.
다음은 **명시된 관리 실행 수단·kubelet 한정 영향/원복 확인→같은 원래 SSH의 GPU 없는 실제 재시작 수용**이다.
접근 거절을 우회하지 않으며 그 전 새 사용자 GPU는 실행하지 않는다. 정상 P1→같은 설치 P2(이 절차 실제 수용 포함)→P3/비영 복원·RC·전체 회귀는 남는다.
첫 배포판은 **미완료**다. 아래는 이전 증분이다.

## 직전 — 2026-11-08 보존 응답 재시작 검사·제어 연결 재사용 차단

[계약·운영 방법](retained-installer-stream-inspection.md) · [검증](../evidence/retained-installer-stream-inspection-2026-11-08.json).
입력 전달 전 내구 stream intent와 원래 응답 목록/terminal 결합을 추가하고 소비한 store의 다른 child 재사용을 막았다.
새 공식 읽기 전용 CLI는 호출자 재시작 후에도 hash·개수·기록된 종료 메타데이터만 검사한다.
누락/부분/변조·파일 교체 경쟁·악성 JSON을 거절하며 원문/자격/stderr를 출력·수리하지 않는다.
TerminalRecorded/Unterminated/Unbound는 과거 메타데이터 상태다. 생존·종료·물리 반환·정산·실행 권한은 모두 false다.
최종 관련12전체파일 **469수집/469실행/469통과**·신규48부분집합, 집중98과 이전94/465·직전421은 미합산이다.
경고2·pytest49.86초/runner50.74초이며 비공개 audit28참조와 이전 사고/제어 audit를 보존했다.
실패/오류/skip/중복0·새 `/tmp` PG 종료·제거·Ruff/format4/mypy2와 보호자료/보존35DB 비기동을 확인했다.
이번 실제 네트워크/원격/DB 변경0이며 root 접근·kubelet 재시작·정상 GPU/비영 정산 수용은 아직이다. 전체 회귀도 아직이다.
다음은 **명시된 관리 실행 수단에서 같은 새 원래 SSH 연결의 GPU 없는 실제 kubelet 재시작/응답·종료 수용**이다.
기존 sudo/root 조회 경로의 미수용을 우회하지 않는다. 그 전 새 사용자 GPU 없이 정상 P1→같은 설치 P2→P3/RC·전체 회귀를 따른다.
첫 배포판은 **미완료**이며 완료한 사고·공급/source/driver 회전을 반복하지 않는다. 아래는 이전 증분이다.

## 직전 — 2026-11-08 kubelet 독립 제어·응답 선보존 로컬 구현

[구현·영향·남은 실제 조건](kubelet-independent-installer-control.md) · [검증](../evidence/kubelet-independent-installer-control-2026-11-08.json).
기존 SSH의 원래 Popen/pipe를 기존 startup/port/paired driver에 연결하고 원래 응답의 전달 전 내구 보존을 구현했다.
대상/host key/실행 파일/manifest/boot·현재 권한·같은 객체를 pin하며 새 listener/상주 daemon/회계기는 없다.
기동 의도 뒤 자동 재시도/재결합 없이, 출력 유실/저장 실패·부분 송신·thread 종료·변조/철회를 처리한다.
통합에서 발견한 wrapper 입력 thread 종료 시 exit-6을 FD poll/중단 가능 write/join으로 수정했다.
관련11전체파일 **421수집/421실행/421통과**·신규50(부분집합)·실패/오류/skip/중복0·경고2·pytest47.97초/runner48.82초다.
새 `/tmp` PG 종료·제거·Ruff/format4/mypy2와 SQL68/lock/원본11/동결45/내구92·보존35DB 비기동·직전 audit173을 확인했다.
초기37/36·통합48/46·초기전체419/417과 중간/직전369를 합산하지 않는다. 전체 저장소 회귀는 아직이다.
실제 읽기에서 기존 SSH 두 계정은 UID1000으로 성공했지만 `sudo -n -- id -u`는 두 곳 모두 비밀번호가 필요했다.
root SSH id 확인 요청은 안전 검토에서 별도 자격 경로로 거절되어 실행되지 않았다. 승인/관리 실행 수단 확인 전 우회하지 않는다.
새 키/권한·wrapper/stage·service 변경·실제 kubelet 재시작/GPU는0이다. 더 높은 kubeconfig를 요구하는 문제가 아니다.
첫 배포판과 실제 독립 제어 수용은 **미완료**다. 직전 c9fd 결정0f4366dc/과거 Unknown/영구 retirement·설치는 그대로다.

다음은 **명시된 관리 실행 수단 확인→같은 새 원래 SSH 수명의 실제 GPU 없는 kubelet 재시작/응답·종료 수용**이다.
그 전 새 사용자 GPU는 실행하지 않는다. 이후 정상 GPU/비영 정산 P1→지원 P1→같은 설치 P2/필수 glue→P3/비영 복원·RC·전체 회귀다.
아래는 이전 증분이다.

## 직전 — 2026-11-08 종료 응답 유실 사고의 실제 원자 종결

[실제 범위·원인·다음](incident-original-terminal-loss-disposition.md) · [검증](../evidence/incident-original-terminal-loss-disposition-2026-11-08.json).
같은 c9fd를 기존 별도 계정의 공식 결정 **0f4366dc**로 종결했다. 첫 배포판은 **미완료**다.
원래 S1 두 파일의 시작 차단·read lease/immutable/쓰기 EPERM·정확 재생을 확인했고24,576바이트/이력은 같다.
기존 source 각4기록/자기4KiB 생성·검사·free/destroy와 metadata-only status/재생을 실제 수용했다.
Spark는 OriginalTerminalLost 그대로이며 유실 전용 최종 cut이다. source119·원래 root/Failed holder2·제품/설치는 보존했다.
최초 cut의 ServingScopeUnavailable은 중앙 계정의 현재 사용자 namespace 신원 GET403이었다.
기존 공식 renderer의 이름 한정 GET-only Role/Binding2개로 보완했다. Secret/exec/실행 권한은 추가하지 않았다.
성공한 retain/GPU/조회는 반복하지 않고 실패한 reviewer GET suffix만 이어갔다.
이번 예약GPU2/Credit보류1,020μC·quota6만 원자 반환하고 금액0 IncidentDisposition1개를 기록했다.
과거 Unknown·영구 attempt retirement는 유지하고 현재 사고 node 격리만 해제했다. 물리 반환/정상 정산/실행 허용은 false다.
결정 전후 중앙35 중 정확7테이블만 변경·28동일, 기존 이력 보존·같은-key 재생/최종35 추가 변경0이다.
중앙 공식CLI23 중22 exit0/최초 cut GET 거절1, 노드 공식CLI20 exit0이다. 별도 계정은 독립된 사람이 아니다.
새 pytest 수집/실행/통과0·직전 설치본369 미합산·전체 회귀는 아직이다. SQL68/lock/보호자료/보존35DB 비기동·audit173참조를 확인했다.

다음은 **kubelet 재시작 독립 제어 수명·응답 보존의 구현/로컬 실패·경쟁·재시작 및 실제 GPU 없는 수용**이다.
그 전 새 사용자 GPU는 실행하지 않는다. 이후 정상 GPU/비영 정산 P1→지원 P1→같은 설치 P2/필수 glue→P3/비영 복원·RC·전체 회귀다.
완료한 사고/공급/source/driver 회전은 반복하지 않는다. 아래는 이전 증분이다.

## 직전 — 2026-11-08 유실 경로 실제 공급·같은 사고 참조 보존

[공급·실제 범위·다음](incident-original-terminal-loss-installed-supply.md) · [검증](../evidence/incident-original-terminal-loss-installed-supply-2026-11-08.json).
첫 배포판은 **미완료**다. 제품8b005b68을 offline wheel7/의존31·native3×2arch로 공급했다.
두 노드 새67e6b327 prefix의987파일/45자료·entrypoint27·독립 import7과 비활성 FIRST 준비를 확인했다.
기존986/source119·이번 S1 24,576바이트/빈 root·원래 Failed holder2개를 보존했다. 자체 설치4객체는 UID/RV 조건으로 정리했다.
TLS18766 전달·containerd ref/content·CPU smoke/exit0·자체5객체 정리를 수용했고 중앙4 Deployment UID/Secret material을 보존한 CAS를 완료했다.
새 이미지3 Ready/사용자 worker0·schema068·분리 DB 역할은 같고 gateway2는3e2de0ec다. P2 전체 수용은 아니다.
설치본 관련14전체파일 **369수집/369실행/369통과**·신규0·실패/오류/skip/중복0·경고2·786.52초다.
직전 소스369/신규48과 합산하지 않는다. source bridge 없이 고정987/import 위치·새 `/tmp` PG 종료·보존35DB 비기동을 확인했다. 전체 회귀는 아직이다.

같은 c9fd의 실제 mixed custody `e530a2c6`를 공식 설치 CLI/revision6으로 보존·동일-key 재생했다.
W1 원래 수신 row/exit0는 동일 값으로 보존하고 Spark는 **OriginalTerminalLost**로 명시했다. 원래 종료를 꾸미지 않았다.
참조 POST/재생 뒤 중앙35 중 event/audit/idempotency 각1행만 추가되고 다른32테이블과 모든 기존 행은 같다.
AwaitingFencing·GPU2/Credit1,020μC Unknown·영구 retirement/현재 node 격리는 유지한다. 원문 검증/봉인·장치 재수용·최종 결정과 정상 GPU/비영 정산은 아직이다.
SQL68/lock/원본11/동결45/내구92·원래 audit를 보존했다. 공개 `/tmp` 조립물만 정리했고 복구 가능한 배포물은 backup에 있다.

다음은 **같은 custody/S1의 실제 FIRST 차단·불변 봉인→기존 source 현재 4기록→기존 원자 사고 결정**이다.
그 뒤 kubelet 독립 제어 수명을 GPU 없는 실제 시험까지 수용한다. 그 전 새 사용자 GPU를 실행하지 않는다.
이어 정상 GPU/비영 정산 P1→지원 P1→같은 설치 P2→P3/RC·비영 복원·전체 회귀다. 아래는 이전 증분이다.

## 직전 — 2026-11-08 종료 응답 유실의 별도 공식 복구 경로

[계약·적용 경계·다음](incident-original-terminal-loss.md) · [검증](../evidence/incident-original-terminal-loss-2026-11-08.json).
첫 배포판은 **미완료**다. 같은 cafe3/c9fd 사고의 Spark 원래 종료 응답은 여전히 유실 상태다.
이번 읽기에서 양 원래 holder는 Failed/DeadlineExceeded였고 Spark exec는 코드 실행 전에 거절됐다.
이를 kernel 종료/반환으로 해석하지 않았다. 현재 공식 GET/읽기 전용 DB 대조에서 중앙35는 접수 뒤와 같고
GPU2/Credit1,020μC Unknown·영구 attempt retirement·현재 node 격리는 유지된다.

유실 전용 custody/불변 event·agent/검증기·기존 최종 소비자까지 로컬 구현했다.
기존 v1 종료 조건은 유지하며 transport exit0을 terminal로 승격하지 않는다.
완전한 원래 pre-FIRST S1/Ready·원래 root pin·현재 launch 차단/read lease/immutable/EPERM과
기존 source의 자기 context 검증을 모두 요구한다. HostIntent·runtime/청구 행·호출 slot이 있으면 이 분기는 거절한다.
기존 중앙 CAS·독립 계정 심사·멱등·원자 quota/Credit·감사를 재사용하며 migration/중복 회계기는 없다.
로컬 합성의 원자 사고 결정을 실제 c9fd 종결이나 GPU·비영 정상 정산으로 표시하지 않는다.
노드a9bb9961/03531b09/986·중앙/gateway3e2de0ec·schema068은 같고 이 변경 공급·이 사고의 봉인/장치 검증·결정은 아직이다.
관련14전체파일 **369수집/369실행/369통과**·신규48·실패/오류/skip/중복0·경고2·790.40초다.
초기48/45통과/3실패·중간369·초기적격95/94통과/1실패와 직전477은 합산하지 않는다.
고정 소스·새 `/tmp` PG 종료·Ruff/format12·mypy10·SQL68/lock/원본11/동결45/내구92·보존35DB 비기동을 확인했다.
전체 저장소 회귀와 실제 설치본 수용은 아직이다.

다음은 **이 변경 공급→같은 사고의 공식 유실 복구·기존 source 재수용·원자 결정**과
**kubelet 재시작 독립 제어 통신의 GPU 없는 수용**이다. 그 전 새 사용자 GPU 실행은 하지 않는다.
그 뒤 정상 GPU/비영 정산 P1→지원 P1→같은 설치 P2→P3/고정RC·비영 복원·전체 회귀다.
시험 수·실제/로컬 증거와 초기 실패는 연결된 검증 자료를 따른다. 아래는 이전 증분이다.

## 직전 — 2026-11-08 원복 중 kubelet 종속 통신 유실

[계약·실제 원인·다음](route-interruption-control.md) · [검증](../evidence/route-interruption-control-2026-11-08.json).
첫 배포판은 **미완료**다. 같은 cafe3/c9fd 사고의 원래 body inode/네 이력을 보존하고 기존 restore를 한 번 요청했다.
정확한 kubelet의 signal intent/returned 뒤 같은 kubelet을 경유하던 원래 exec와 witness 통신이 EOF/exit0으로 끝났다.
새 호환 kubelet·현재 Ready/기본 endpoint는 확인했지만 Spark original terminal/kernel exit receipt는 **미확인**이다.
transport exit0·`/proc` 부재를 원래 종료/반환으로 바꾸지 않았다. workstation1만 같은 원래 terminal/exit0·FD/namespace/자격 정리를 확인했다.
사고는 AwaitingFencing·GPU2/Credit1,020μC Unknown 보류·영구 retirement/현재 node 격리 상태다. 중앙35는 접수 뒤와 같다.
S1 24,576바이트/source119·이전 봉인 이력을 보존했고 사용자 frontend start/정상 GPU·비영 정산은0이다.

같은 inode 보존·같은 rejected pipe의 cleanup-only view·읽기 전용 kubelet pidfd witness를 구현했다.
새 port는 argv도 pin하며 알려진 kubectl/oc exec를 private bootstrap/예약/activation 전에 거절한다.
이 음성 검사는 새 transport의 재시작 독립성이나 실행 권한을 수용한 것이 아니다. 기존 살아 있는 코드는 hotpatch하지 않았다.
관련12전체파일 **477수집/477실행/477통과**·신규44·오류/실패/skip/중복0·경고2·206.39초다.
추가 installer 전송 전체파일은 별도 **39수집/실행/통과**·1.25초이며 합산하지 않는다. 초기414/33 setup 오류·중간449/451·직전536도 미합산이다.
새 `/tmp` PG 종료·Ruff/format6·mypy4·SQL68/lock/원본11/동결45/내구92·보존35DB 비기동을 확인했다. 전체 회귀는 아직이다.

다음은 **같은 사고의 terminal 유실을 다루는 공식 복구와 kubelet 재시작 독립 제어 통신**이다.
현재 권한/원래 신원·긍정적 kernel/cgroup 범위·불변 봉인/기존 source 재수용·기존 원자 사고 결정을 연결한다.
제어 수명은 로컬 실패/경쟁/재시작→실제 GPU 없는 재시작으로 먼저 검증한다. 그 전 새 GPU 실행은 하지 않는다.
그 뒤 정상 GPU/비영 정산 P1→지원 P1→같은 설치 P2→P3/고정RC·비영 복원·전체 회귀다. 아래는 이전 증분 이력이다.

## 직전 — 2026-11-08 route mount 경계·실패 응답

[현재 계약·실제/로컬·다음](route-mount-activation.md) · [검증](../evidence/route-mount-activation-2026-11-08.json).
첫 배포판은 **미완료**다. 새cafe3acd는 올바른 upstream으로 양 bind/전체 Ready3회를 통과했지만 첫 activate가 실패했다.
같은 holder에서 다른 bind mount 사이의 hard link는 실제 EXDEV18, 같은 mount 안은 원래 inode 보존으로 재현했다.
새 frame은 기존 정확한 config RW mount 안의 비활성 metadata 디렉터리를 사용하고, 비영 activate 종료를 정상 FAILED 응답으로 처리한다.
관련14전체파일 **536수집/실행/통과**·신규31·실패/오류/skip/중복0·경고2·148.76초·새 `/tmp` PG 종료다.
Ruff/format2·mypy1·SQL68/lock/원본11/동결45/내구92·보존35DB 비기동을 확인했다. 이전488 등은 미합산·전체 회귀는 아직이다.

**이번 사고c9fd7a63은 AwaitingFencing이며 미종결이다.** 중앙 stop1회·공식 접수/영구 retirement·현재 node 격리·재전송 쓰기0을 확인했다.
원래 PID3585160/3585285·IO/원문/S1 24,576바이트/source119를 보존했다. Spark port는 activate 응답 거절 상태 그대로다.
frontend start/사용자 GPU·비영 정상 정산0, 이번 GPU2/Credit1,020μC 보류 유지다. route/신호 부재를 반환/복구 권한으로 해석하지 않는다.
원래 프로세스 종료·namespace/자격/route 원복·terminal custody·장치 재수용/최종 종결은 아직이다. 새 수정은 살아 있는 원래 코드에 주입하지 않았다.
노드a9bb9961/03531b09/986·중앙/gateway3e2de0ec·schema068은 같고 재공급/source/driver/reset/RBAC 변경0이다.

다음은 **이번 같은 원래 실행의 미확정 발행/거절된 pipe에 대한 제한된 공식 원복·종결**이다.
port flag 초기화·재전송/adoption·pre-native 계약 억지 적용·임의 SQL/timeout 해제 없이 처리하며 그 전 새 GPU 실행은 하지 않는다.
그 뒤 새 same-mount frame의 실제 활성화→같은 정상 사용자 GPU/비영 정산 P1 → 지원 P1 → 같은 설치 P2 → P3/고정RC·전체 회귀다.

## 직전 — runtime 경로 사전검사

[계약·실제 원인](runtime-path-preflight.md) · [검증](../evidence/runtime-path-preflight-2026-11-08.json).
첫 배포판은 **미완료**다. 새6bb61cc1은 publisher/전체 Ready 뒤 첫 bind의 upstream 소켓 불일치로 거절됐다.
activation/start·사용자 GPU·비영 정상 정산0이다. 잘못된 개인 author 선언과 예약 전 교차 검사 누락을 확인했다.
host frame의 prefix/RPC/netns/static·유효 원문 교차 검사를 추가했다. 자동 경로 수정·실패 packet 재전송은 없다.
관련13전체파일 **488수집/488실행/488통과**·신규42·실패/오류/skip/중복0·경고2·76.62초다.
새 `/tmp` PG 종료·Ruff/format3·mypy1·SQL68/lock/원본11/동결45/내구92·보존35DB 비기동을 확인했다.
초기467통과/21 setup 오류·직전551/947은 합산하지 않는다. 전체 저장소 회귀는 아직이다.
원래 frame/관측2개씩 exit0·26UID 정리·자기 caller 종료·S1 24,576바이트/source119 보존을 확인했다.
이번 사고a0ecec30만 원래 차단/불변 봉인·기존 source 각4기록·자기4KiB 검증과 별도 계정의 공식 결정dacc5023으로 종결했다.
해당GPU2/hold1,020μC·quota6만 반환했고 결정35테이블7변경/28동일·금액0 사고 표지1·재전송 추가 쓰기0이다.
과거 Unknown/영구 retirement·물리 반환/정상 정산 false는 유지한다. 계정 분리는 독립된 사람이 아니다.
노드a9bb9961/03531b09/986·중앙/gateway3e2de0ec·schema068은 같고 재공급/source/driver/reset/RBAC 변경0이다.

다음 개발·시험은 새 독립 author의 올바른 upstream 소켓 선언과 양 packet의 예약 전 검사 → 같은 정상 사용자
GPU·독립 raw/headACK·긍정적 종료/차단·비영 정산/예약·claim CAS P1-O2/O3다.
이어 지원 P1 → 같은 설치 P2(필수 개인 glue 공식화) → 비영 복원/고정RC·전체 회귀 P3를 끝낸다.

## 직전 publisher Pending — 이전 증분

2026-11-08 · 실제 중앙/gateway `3e2de0ec` / 노드 새 설치 제품 `a9bb9961`·986파일 / DB schema068.
첫 팀 사용 배포판은 **미완료**다. publisher 준비의 일시적 NotReady를 보완하고 이번 실행만 공식 종결했다.
[남은 필수 티켓](../handoff/sol-development/04-remaining-work.md) · [현재 계약·실제 범위](publisher-ready-pending.md) ·
[최신 검증](../evidence/publisher-ready-pending-2026-11-08.json).

## 이번 구현·실제 복구

새 group4d051c61은 publisher 생성 전 관측 Ready 경쟁에서 중단했고 native bind/activate/start·정상 사용자 GPU/정산은0이다.
host 도구2개의 typed Pending만 보완했다. 효과 없는 같은 journal만 대기하며 권한/신원·graph·deadline·불명확한 효과의 거절은 유지한다.
원래 frame/관측2개씩 exit0·S1 24,576바이트·source119·23UID 정리/자기 caller 종료를 확인했다.
이번 사고bfb57321만 원래 종료/S1·신규 실행 차단·불변 봉인·기존 source의 자기4KiB 생성/해제/종료로 검증했다.
별도 플랫폼 계정의 공식 원자 결정2924f1ab로 예약GPU2/hold1,020μC·quota6개만 반환했다.
결정35테이블은7변경/28동일·금액0의 사고 표지1개이며 같은 키 재전송의 추가 쓰기는0이다.
과거 Unknown·원래 attempt 영구 retirement·물리 반환/정상 정산 false는 유지한다. 별도 계정은 독립된 사람이 아니다.

관련12전체파일은 **551수집/551실행/551통과**·신규24·실패/오류/skip/중복0·경고4·581.82초다.
새 `/tmp` PG 종료·고정 소스·Ruff/format3·mypy2·SQL68/lock/원본11/동결45/내구92·보존35DB 비기동을 확인했다.
집중24·초기 fixture 오류/중단 보고83건 중59통과·직전947은 최종 회귀 수에 합산하지 않는다. 전체 저장소 회귀는 아직이다.
노드03531b09/986·중앙/gateway·source119·기존 S1/설치/보호자료를 유지했다. host 도구만 바뀌어 노드 재설치는 없다.
driver/reset/RBAC/서비스/source 회전은0이며 이번 사고 종결을 정상 GPU/비영 정산 성공으로 바꾸지 않는다.

## 다음 개발·시험

1. 이번 Pending 보완을 쓰는 새 원래 paired 수명에서 정상 사용자 GPU·비영 정산 P1-O2/O3를 수용한다.
   같은 새 실행의 모든 bind/activate/start·실제 GPU·독립 rawACK·긍정적 종료/차단·비영 usage/release/원장/Credit/claim CAS P1-O2/O3를 수용한다.
   현재420초 기동/60초 사용·drain/자격/관측 예산을 대조한다. 실패 packet이나 과거 시각은 바꾸지 않는다.
2. 지원 다중노드 학습/LWS/ETA·실패/경쟁/재시작 P1 → 같은 설치 offline/TLS/분리DB/API·CLI·worker P2 →
   비영 복원/RPO·RTO/고정RC/전체 회귀/runbook P3를 끝낸다. 선택 기능·source/driver/reset을 추가하지 않는다.
   필수 개인 glue의 공식 도구 통합은 P2에 남는다. 완료한 사고·공급은 반복하지 않는다.

## 직전 공급·metadata 전송 — 이전 증분

[제품a9bb9961의 offline 공급](member-policy-runtime-supply.md)은 양 노드03531b09/986·설치본947통과를 수용했다.
이번 host 도구 수정은 이 agent 공급을 반복하지 않는다. 당시 group63ad 사고와 이번 group4d05는 별개다.

[원래 UDS 전송](publisher-metadata-read-transport.md)은 관련467통과와 실제 metadata3회2.365→0.468초를 수용했다.
당시 중앙35/노드986은 같았고 읽기 표본을 GPU/정산 수용으로 바꾸지 않았다. 이번 설치본947과 합산하지 않는다.
그 뒤 agent2모듈에 필요한 공급은 완료했다. 이번 host 도구2개만의 변경에는 노드 재공급이 필요하지 않다.

Unknown/retirement·현재 권한/CAS/멱등/불변 이력/원자 회계를 유지한다. 404·Pod 종료·누락·timeout·서명/ACK·
합성 증거만으로 반환/차단을 추정하지 않는다. 종결 사고·공급·source 회전·driver/reset과 선택 기능을 추가/반복하지 않는다.

## 이전 증분

[6ff338b3까지 상태 원문](status-history-through-6ff338b3.md) · [두 노드 공급·설치본365](pod-defaults-runtime-supply.md) ·
[Pod false 생략 수정](pod-namespace-default-projection.md). 이력의 당시 다음 작업을 현재 티켓으로 반복하지 않는다.
