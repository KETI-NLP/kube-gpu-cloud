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
