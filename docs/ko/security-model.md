# 보안 모델 & 위협 대응 상세서

> [English](../architecture/security-model.md) · **한국어**

보안 심사팀·컴플라이언스 감사자·플랫폼 운영자를 위해 **Kube GPU Cloud `v4.36.0`**의 신뢰 경계(Trust Boundaries), 하드 멀티테넌시, 최소 권한 DB/Kubernetes 역할 분리, 암호화 및 감사 무결성 모델을 상세히 설명합니다.

---

## 1. 신뢰 경계 및 Zero-SSH 원칙

Kube GPU Cloud는 **호스트 SSH 접근, `sudo`, 노드 재부팅을 정상 운영 경로에서 완전히 배제**합니다.
- 모든 제어면·워커·스케줄링·노드 격리·워크스페이스 WebSocket 프록시·정산·복구는 **TLS로 보호된 Kubernetes API 및 HTTPS Control Plane API**로만 수행됩니다.
- 컨테이너 워크로드·워크스페이스 Pod는 비루트(`runAsNonRoot: true`), 권한 상승 차단(`allowPrivilegeEscalation: false`), Linux Capabilities 전체 제거(`drop: ["ALL"]`), ServiceAccount 토큰 자동 마운트 비활성화(`automountServiceAccountToken: false`)를 기본 적용합니다.

---

## 2. 인증 & 인가 아키텍처 (Defense-in-Depth)

| 계층 | 메커니즘 | 위협 완화 |
|---|---|---|
| **사용자 대화형 인증** | OIDC RFC 8628 Device Flow (`gpuctl login`), 브라우저 WebCrypto S256 PKCE (`/ui`), 워크스페이스 `HttpOnly` 세션 쿠키 | 패스워드 평문 노출 차단, `0600` 토큰 파일 권한 강제 |
| **서비스/자동화/MCP 인증** | Scoped API Keys (`gp_sk_...`) — 원문 1회 반환, 서버에는 **SHA-256 해시만 저장**, 최소 권한 스코프 + 프로젝트 고정 + 만료 TTL + 1-Step 회전/즉시 폐기 | 키 유출 시 피해 범위 최소화 및 즉시 무효화 |
| **하드 멀티테넌시 (`v4.36.0`)** | 팀별 전용 `Namespace` + 기본 차단 `NetworkPolicy` + `ResourceQuota` + `LimitRange` 4종 번들 자동 프로비저닝 | 팀 간 측면 이동(Lateral Movement) 및 자원 독점 원천 차단 |
| **암호화 시크릿 금고** | Fernet(AES-128-CBC + HMAC-SHA256) 기반 멀티클러스터 kubeconfig 및 사용자 시크릿 암호화 (`GPU_PLATFORM_SECRETS_KEY`) | DB 덤프 탈취 시에도 클러스터 자격증명 보호 |
| **단기 클러스터 세션 (`AccessLease`)** | 60초–3,600초 TTL, 최소 프로필, 취소 시 `revocation_generation` 증가로 즉시 차단 | 장기 kubeconfig 공유·유출 위험 제거 |
| **운영자 네트워크 경계** | `PolicyEnforcementMiddleware`의 IPv4/IPv6 CIDR Allowlist (`GPU_PLATFORM_ADMIN_ALLOWED_CIDRS`) | 외부 인터넷에서의 운영/감사/정산 API 접근 원천 차단 (`403 IpNotAllowed`) |

---

## 3. PostgreSQL 최소 권한 5역할 분리

프로덕션 Helm 배포는 단일 DB 계정을 공유하지 않고 **5개의 비슈퍼유저 로그인 역할**을 엄격히 분리합니다(`verify_pilot_role()`로 기동 시 자동 검사).

| DB 역할 | 소유/DDL 권한 | `control.*` 권한 | `platform_ext.kv_records` 권한 | `public.schema_migrations` |
|---|---|---|---|---|
| `gp_migration` | DB/스키마 소유자 (마이그레이션 전용) | 소유자 | 소유자 | 쓰기 가능 |
| `gp_api` | 없음 (`CREATE`/`TRUNCATE` 금지) | `SELECT, INSERT, UPDATE, DELETE` | `USAGE`, `SELECT, INSERT, UPDATE, DELETE` | `SELECT` 전용 |
| `gp_worker` | 없음 | `SELECT, INSERT, UPDATE, DELETE` | `USAGE`, `SELECT, INSERT, UPDATE, DELETE` | `SELECT` 전용 |
| `gp_serving_scope_worker` | 없음 | `SELECT, INSERT, UPDATE, DELETE` | `USAGE`, `SELECT, INSERT, UPDATE, DELETE` | `SELECT` 전용 |
| `gp_user_serving_worker` | 없음 | `SELECT, INSERT, UPDATE, DELETE` | `USAGE`, `SELECT, INSERT, UPDATE, DELETE` | `SELECT` 전용 |

- `PUBLIC` 스키마·테이블·함수 권한은 전면 `REVOKE`되며, 런타임 역할 간 `SET ROLE` 상속은 원천 금지됩니다.

---

## 4. 컨테이너 공급망 & AI 추론 보안

1. **컨테이너 이미지 공급망 정책 게이트 (`GPU_PLATFORM_ENFORCE_IMAGE_POLICY=true`)**: 허용 레지스트리 접두사 외 차단, `:latest` 금지, `@sha256:<64hex>` 불변 다이제스트 검증 + CI **Sigstore Cosign 무키 서명 · CycloneDX SBOM · Build Provenance**.
2. **OpenAI 게이트웨이 PII / 시크릿 가드레일 (`GPU_PLATFORM_PII_GUARDRAIL_MODE`)**: AWS 키, `sk-...`, PEM 개인키, JWT, 이메일, 주민등록번호, 전화번호를 업스트림 LLM 전송 전 `redact` 또는 `block`.
3. **Kubernetes Admission 경계**: `ValidatingAdmissionPolicy` (`failurePolicy: Fail`, `parameterNotFoundAction: Deny`)로 비인가 Pod/Job 생성을 API 서버 레벨에서 차단.

---

## 5. 변조 방지 감사 해시체인, 원장 무결성 & DR 서명

- **Append-Only 원장 (`control.credit_postings`)**: SQL 트리거와 CHECK 제약으로 임의 수정·중복 차감을 원천 차단합니다.
- **SHA-256 감사 해시체인 (`GET /api/v1/audit/export`)**: `SHA-256(prev_sha256 || canonical_json(record))` 체인 연결 + `X-Audit-Chain-Head` 헤더 + 외부 SIEM HMAC-SHA256 서명 전송.
- **DR 스냅샷 무결성 (`v4.36.0`)**: `POST /api/v1/ops/backup/snapshot`으로 추출되는 전체 상태 백업은 `GPU_PLATFORM_DR_SIGNING_SECRET` HMAC-SHA256 서명이 첨부됩니다.
