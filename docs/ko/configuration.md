# 환경 변수 & Helm 설정 레퍼런스 (`v4.36.0`)

> [English](../reference/configuration.md) · **한국어**

Control Plane API(`gpu-platform-server api` / `deploy/prod/start_prod.py`)와 통합 Helm 차트(`deploy/gpu-platform/values.yaml`)의 전체 설정 키 목록입니다.

---

## 1. UI, 인증 및 영속 저장소 설정

| 환경 변수 | Helm `values.yaml` 경로 | 기본값 | 설명 |
|---|---|---|---|
| `GPU_PLATFORM_UI_ENABLED` | `controlPlane.api.ui.enabled` | `true` | `false` 설정 시 `/ui` 및 `/ui/auth/config` 비활성화 (헤드리스 API/CLI/MCP 전용 모드) |
| `GPU_PLATFORM_UI_OIDC_ISSUER` | `controlPlane.api.uiOidc.issuer` | `""` | 브라우저 `/ui` PKCE SSO용 OIDC Issuer URL |
| `GPU_PLATFORM_UI_OIDC_CLIENT_ID` | `controlPlane.api.uiOidc.clientId` | `""` | 브라우저 `/ui` PKCE SSO용 Public Client ID |
| `GPU_PLATFORM_UI_OIDC_SCOPE` | `controlPlane.api.uiOidc.scope` | `openid profile email` | 브라우저 OIDC 요청 스코프 |
| `GPU_PLATFORM_DATABASE_URL` | `database.externalDsnSecret` | `""` | PostgreSQL 16 코어 DSN (`control.*` 68개 마이그레이션 스키마) |
| `GPU_PLATFORM_STATE_STORE_URL` | `controlPlane.api.stateStore.url` | `""` | 비어 있으면 PostgreSQL `platform_ext.kv_records` 자동 감지; `sqlite:///path/state.db` 지정 시 SQLite WAL 사용 |
| `GPU_PLATFORM_AUTO_INIT_EXTENSIONS` | `controlPlane.api.stateStore.autoInitPostgres` | `false` | `true` 시 기동 중 `platform_ext` 자동 생성 시도 (DB 소유자 권한일 때만 권장) |
| `GPU_PLATFORM_STORAGE_GC_RETENTION_DAYS` | `maintenance.storageGcRetentionDays` | `30` | 확장 상태 저장소 아카이브 보존 기간(일) |

---

## 2. 보안, TLS, 암호화 금고 & 정책 강제 설정

| 환경 변수 | Helm `values.yaml` 경로 | 기본값 | 설명 |
|---|---|---|---|
| `GPU_PLATFORM_SECRETS_KEY` | `controlPlane.api.security.secretsKey` | *(필수 권장)* | 시크릿 금고(Fernet/AES-256) 및 저장된 멀티클러스터 kubeconfig 암호화 마스터 키 |
| `GPU_PLATFORM_DR_SIGNING_SECRET` | `controlPlane.api.security.drSigningSecret` | *(자동 생성)* | DR 스냅샷(`/api/v1/ops/backup/snapshot`) HMAC-SHA256 무결성 서명 키 |
| `GPU_PLATFORM_TLS_CERTFILE` | `tls.certFile` | `""` | 프로덕션 HTTPS 서버 TLS 인증서 경로 (`start_prod.py` 사용) |
| `GPU_PLATFORM_TLS_KEYFILE` | `tls.keyFile` | `""` | 프로덕션 HTTPS 서버 TLS 개인키 경로 |
| `GPU_PLATFORM_ADMIN_ALLOWED_CIDRS` | `controlPlane.api.security.adminAllowedCidrs` | `""` | 운영자 API 경로 허용 CIDR 쉼표 구분 목록 (예: `10.0.0.0/8,192.168.1.0/24`). 비어 있으면 모든 IP 허용 |
| `GPU_PLATFORM_TRUST_PROXY_HEADERS` | `controlPlane.api.security.trustProxyHeaders` | `false` | 신뢰할 수 있는 Ingress/리버스 프록시 뒤에서 `X-Forwarded-For` 헤더 해석 여부 |
| `GPU_PLATFORM_ALLOWED_REGISTRIES` | `controlPlane.api.security.allowedRegistries` | `ghcr.io/gpu-platform/,nvcr.io/nvidia/,127.0.0.1:31547/` | 허용 컨테이너 이미지 레지스트리 접두사 목록 |
| `GPU_PLATFORM_ENFORCE_IMAGE_POLICY` | `controlPlane.api.security.enforceImagePolicy` | `false` | `true` 시 워크로드·워크스페이스 제출 단계에서 공급망 위반 이미지 자동 차단 (`403 ImagePolicyViolation`) |
| `GPU_PLATFORM_PII_GUARDRAIL_MODE` | `controlPlane.api.security.piiGuardrailMode` | `redact` | OpenAI 게이트웨이 PII/시크릿 보호 모드 (`redact` / `block` / `off`) |

---

## 3. 자율 리컨사일러(Autonomous Reconciler), K8s 액추에이션 & 알림 (`v4.36.0`)

| 환경 변수 | Helm `values.yaml` 경로 | 기본값 | 설명 |
|---|---|---|---|
| `GPU_PLATFORM_RECONCILER_ENABLED` | `controlPlane.api.reconciler.enabled` | `true` | FastAPI `lifespan` 내장 자율 리컨사일러 활성화 (좀비 GPU 2단계 회수, K8s Pod 드리프트 복구, X.509 인증서 만료 알림) |
| `GPU_PLATFORM_RECONCILER_INTERVAL_SEC` | `controlPlane.api.reconciler.intervalSeconds` | `60` | 자율 리컨사일러 실행 주기(초) |
| `GPU_PLATFORM_K8S_ACTUATION_LIVE` | `controlPlane.api.actuation.live` | `false` | `true` 시 실제 Kubernetes 클러스터에 Pod/Job/PyTorchJob/NetworkPolicy 액추에이션 수행 |
| `GPU_PLATFORM_AUTOPILOT_ENABLED` | `controlPlane.api.autopilot.enabled` | `false` | 추가 Autopilot 루프(Scale-to-Zero, 예산 알림, DCGM 스크래프) 활성 여부 |
| `GPU_PLATFORM_DCGM_URL` | `controlPlane.api.autopilot.dcgmUrl` | `""` | NVIDIA DCGM Exporter `/metrics` 스크래프 주소 |
| `GPU_PLATFORM_BUDGET_WEBHOOK_URL` | `controlPlane.api.budgetAlerts.webhookUrl` | `""` | 프로젝트/과제 예산 80%/95% 도달 시 알림 발송 URL |
| `GPU_PLATFORM_BUDGET_WEBHOOK_SECRET` | `controlPlane.api.budgetAlerts.webhookSecret` | `""` | 예산 웹훅 HMAC-SHA256 서명 시크릿 |
| `GPU_PLATFORM_AUDIT_SINK_URL` | `controlPlane.api.auditSink.url` | `""` | 외부 SIEM 감사 로그 스트리밍 엔드포인트 |
| `GPU_PLATFORM_AUDIT_SINK_HMAC_SECRET` | `controlPlane.api.auditSink.hmacSecret` | `""` | SIEM 감사 페이로드 HMAC-SHA256 서명 시크릿 |

---

## 4. 속도 제한 · 관측성 · AI 게이트웨이

| 환경 변수 | Helm `values.yaml` 경로 | 기본값 | 설명 |
|---|---|---|---|
| `GPU_PLATFORM_RATE_LIMIT_RPM` | `controlPlane.api.rateLimit.rpm` | `600` | 클라이언트당 분당 요청 한도 |
| `GPU_PLATFORM_RATE_LIMIT_BURST` | `controlPlane.api.rateLimit.burst` | `120` | 순간 버스트 허용치 |
| `GPU_PLATFORM_RATE_LIMIT_REDIS_URL` | `controlPlane.api.rateLimit.redisUrl` | `""` | 지정 시 무의존 RESP2 Redis로 다중 레플리카 공유 제한 (장애 시 로컬 자동 폴백) |
| `GPU_PLATFORM_METRICS_CACHE_TTL_S` | `controlPlane.api.metrics.cacheTtlSeconds` | `5` | `/metrics` Primary DB 집계 쿼리 캐시 TTL(초) |
| `GPU_PLATFORM_METRICS_TOKEN` | `controlPlane.api.metrics.bearerTokenSecret` | `""` | 설정 시 `/metrics` 엔드포인트에 Bearer 토큰 인증 강제 |
| `GPU_PLATFORM_STRUCTURED_LOGS` | `controlPlane.api.tracing.structuredLogs` | `true` | JSON 구조화 로그 출력 여부 |
| `OTEL_EXPORTER_OTLP_ENDPOINT` | `controlPlane.api.tracing.otlpEndpoint` | `""` | 비동기 OTLP/HTTP JSON 분산 추적 스팬 전송 엔드포인트 |
| `GPU_PLATFORM_OPENAI_BACKENDS_JSON` | `controlPlane.api.openaiGateway.backendsJson` | `""` | OpenAI 게이트웨이 업스트림 모델 배열 JSON (`model_id`, `upstream_urls`, `lora_adapters`, 단가 등) |
| `GPU_PLATFORM_OPENAI_CACHE_TTL_S` | `controlPlane.api.openaiGateway.cacheTtlSeconds` | `300` | 저온(`temperature <= 0.2`) 동일 프롬프트 0원 응답 캐시 TTL(초) |
| `GPU_PLATFORM_SCALE_TO_ZERO_IDLE_S` | `controlPlane.api.openaiGateway.scaleToZeroIdleSeconds` | `900` | 추론 모델 Scale-to-Zero 유휴 판정 시간(초) |
| `GPU_PLATFORM_RATE_CARD_JSON` | `controlPlane.api.billing.rateCardJson` | `""` | GPU SKU별 시간당 마이크로크레딧 요금표 JSON 오버라이드 |
| `GPU_PLATFORM_CLUSTER_CAPACITY_JSON` | - | *(기본 SKU 맵)* | GPU 캘린더 예약용 SKU별 클러스터 총 GPU 수 JSON (예: `{"NVIDIA-H100-80GB": 32}`) |
