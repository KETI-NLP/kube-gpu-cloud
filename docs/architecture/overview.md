# 시스템 아키텍처 개요 (Architecture Overview)

이 문서는 **Kube GPU Cloud**의 내부 구성 요소, 요청 처리 흐름, 저장소 이중 구조, 그리고 핵심 보안·신뢰성 설계 원칙을 설명합니다.

---

## 1. 전체 계층 아키텍처

Kube GPU Cloud는 **제어면(Control Plane)**, **데이터면(Kubernetes GPU Data Plane)**, **영속 저장소(Ledger + Extension Store)**, **관측성/보안 계층**의 4계층으로 분리되어 있습니다.

```mermaid
flowchart TB
    subgraph Entry["1. 진입 계층 (선택형 UI + 헤드리스 API/CLI)"]
        CLI["gpuctl CLI / SDK"]
        OPENAI["OpenAI 호환 클라이언트"]
        WEB["선택형 /ui 콘솔 (GPU_PLATFORM_UI_ENABLED)"]
    end

    subgraph Middleware["2. 공통 미들웨어 파이프라인 (ASGI)"]
        TR["TracingMiddleware (W3C traceparent / OTLP)"]
        OBS["ObservabilityMiddleware (/metrics + Token/Redis Rate Limit)"]
        POL["PolicyEnforcementMiddleware (CIDR Allowlist + Image Supply-Chain Gate)"]
        AUTH["인증 계층 (OIDC Bearer / Scoped API Key gp_sk_...)"]
    end

    subgraph Domain["3. 도메인 서비스 & 자율 운영"]
        SCHED["스케줄러 · Fair-Share · 체크포인트 안전 선점"]
        CAP["GPU 예약 캘린더 · MIG 분할 · 토폴로지 Gang 배치 · 하이브리드 버스팅"]
        AI["OpenAI Gateway (Prefix-Cache · LoRA · Scale-to-Zero · PII 가드레일)"]
        FIN["요금표 · 월간 Chargeback · MIG 적정 크기 · 텔레메트리/이상 탐지"]
        OPS["Autopilot · DCGM XID 자가 치유 · 유지보수 드레인 · Webhook DLQ"]
    end

    subgraph Data["4. 저장소 & Kubernetes 실행 계층"]
        CORE_DB["PostgreSQL control.* (001..068)<br/>워크로드 · 예약 · Append-Only 원장 · 감사"]
        EXT_DB["PostgreSQL platform_ext.kv_records<br/>(또는 SQLite WAL)<br/>API Key · Org/Team · Calendar · Registry · DLQ"]
        K8S["Kubernetes >= 1.34<br/>NVIDIA DRA · Volcano · LeaderWorkerSet · Workspaces"]
    end

    CLI & OPENAI & WEB --> TR --> OBS --> POL --> AUTH
    AUTH --> SCHED & CAP & AI & FIN & OPS
    SCHED & FIN --> CORE_DB
    CAP & AI & FIN & OPS --> EXT_DB
    SCHED & CAP & OPS --> K8S
```

---

## 2. 요청과 GPU 수명주기 (End-to-End Flow)

워크로드 또는 추론 작업이 제출되어 정산·반환되기까지의 표준 흐름입니다.

```mermaid
sequenceDiagram
    participant U as 사용자 (gpuctl / API / /ui)
    participant MW as 미들웨어 (Trace · RateLimit · Policy)
    participant API as Control Plane API
    participant DB as PostgreSQL (control + platform_ext)
    participant K8S as Kubernetes (DRA · Volcano · LWS)

    U->>MW: 요청 (Bearer OIDC 또는 gp_sk_...)
    MW->>MW: W3C traceparent 발급 · Rate Limit · CIDR/이미지 정책 검사
    MW->>API: 검증 통과 요청 전달
    API->>DB: 권한(RBAC/Scope) · 예산 보류(CreditHold) · 쿼터 확인
    API->>K8S: DRA ResourceClaim / Volcano Job / LWS 배치
    K8S-->>API: 실행 텔레메트리 · 체크포인트 · DRA 반환 서명 보고
    API->>DB: Append-Only 원장 차감(Charge) · 보류 해제(Released) · 감사 기록
    API-->>U: 결과 반환 + W3C Trace-Id + (이상 시 HMAC Webhook 발송)
```

---

## 3. 저장소 이중 아키텍처 (Core Ledger vs. Extension Store)

Kube GPU Cloud는 **금융급 원장 무결성**과 **빠른 기능 확장성**을 동시에 달성하기 위해 저장소를 두 계층으로 분리합니다.

| 계층 | 스키마 / 백엔드 | 담당 데이터 | 보장 특성 |
|---|---|---|---|
| **Core Accounting & Audit** | PostgreSQL `control.*` (마이그레이션 `001`–`068`) | 워크로드, 시도(Attempt), GPU 예약, 크레딧 보류(`CreditHold`), Append-Only 과금 원장(`credit_postings`), 정산, `AccessLease`, 감사 로그 | 엄격한 SQL 제약·트리거, 중복 과금 0건, 최소 권한 DB 역할(`gp_api`, `gp_worker`, `gp_migration`) 분리, `verify_schema() == 68` 계약 |
| **Platform Extensions (`PlatformStateStore`)** | ① PostgreSQL `platform_ext.kv_records` *(권장)*<br/>② SQLite WAL (`sqlite:///...`)<br/>③ In-Memory *(테스트 전용)* | Scoped API Keys, Org/Team/OIDC 매핑, GPU 캘린더 예약, 공유 아티팩트 레지스트리, 워크스페이스, 유지보수 창, Webhook 구독 & DLQ, 모델 캐시, 텔레메트리 | Pod 재시작 및 HPA 다중 레플리카 간 100% 상태 공유, 코어 원장 스키마 무침습 |

> [!IMPORTANT]
> `platform_ext` 스키마는 코어 `control` 스키마 및 `public.schema_migrations`와 완전히 격리되어 있습니다. `gp_api` 역할에는 `USAGE`와 `SELECT/INSERT/UPDATE/DELETE`만 부여되어 DDL/TRUNCATE 권한이 차단됩니다.

---

## 4. 핵심 설계 원칙 5가지

1. **Zero-SSH 운영**: 모든 배포·스케줄링·노드 격리·워크스페이스 접속·정산·복구는 SSH나 `sudo` 없이 **Kubernetes API와 Helm**으로만 수행합니다.
2. **선택형 브라우저 UI (Headless-First)**: `/ui` 웹 콘솔은 편의 기능이며 필수 의존성이 아닙니다. `GPU_PLATFORM_UI_ENABLED=false`로 UI 라우트를 완전히 제거해도 CLI와 REST/OpenAI API로 100% 동일한 운영이 가능합니다.
3. **체크포인트 안전 선점 (Checkpoint-Safe Preemption)**: Fair-Share 회수, 유지보수 드레인, DCGM XID 장애 대피 시 `Complete` 체크포인트가 확인된 워크로드만 안전하게 펜스·회수하여 연산 손실과 중복 과금을 방지합니다.
4. **멱등성(Idempotency)과 변조 방지 감사**: 모든 상태 변경 API는 `Idempotency-Key`를 지원하며, 감사 로그는 SHA-256 해시체인(`X-Audit-Chain-Head`)으로 연결되어 사후 위변조 여부를 즉시 검증할 수 있습니다.
5. **무중단 CAS 롤아웃**: 런타임 교체 시 이미지 다이제스트(`@sha256:...`), 매니페스트 해시(`release.json`), Deployment UID를 대조하는 CAS(Compare-And-Swap) 절차로 기존 데이터·원장을 보존하며 무중단 업그레이드합니다.
