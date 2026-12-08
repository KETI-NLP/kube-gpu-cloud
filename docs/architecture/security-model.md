# 보안 모델 & 위협 대응 상세서 (Security Model)

이 문서는 보안 심사팀·컴플라이언스 감사자·플랫폼 운영자를 위해 **Kube GPU Cloud**의 신뢰 경계(Trust Boundaries), 최소 권한 DB/Kubernetes 역할 분리, 암호화·감사 무결성 모델을 상세히 설명합니다.

---

## 1. 신뢰 경계 및 Zero-SSH 원칙

Kube GPU Cloud는 **호스트 SSH 접근, `sudo`, 노드 재부팅을 정상 운영 경로에서 완전히 배제**합니다.
- 모든 제어면·워커·스케줄링·노드 격리·워크스페이스 접속·정산·복구는 **TLS로 보호된 Kubernetes API 및 HTTPS Control Plane API**로만 수행됩니다.
- 컨테이너 워크로드·워크스페이스 Pod는 기본적으로 비루트(`runAsNonRoot: true`), 권한 상승 차단(`allowPrivilegeEscalation: false`), Linux Capabilities 전체 제거(`drop: ["ALL"]`), ServiceAccount 토큰 자동 마운트 비활성화(`automountServiceAccountToken: false`)로 생성됩니다.

---

## 2. 인증 & 인가 아키텍처 (Defense-in-Depth)

| 계층 | 메커니즘 | 위협 완화 |
|---|---|---|
| **사용자 대화형 인증** | OIDC RFC 8628 Device Flow (`gpuctl login`) 및 브라우저 WebCrypto S256 PKCE (`/ui`) | 패스워드 평문 저장 차단, `0600` 토큰 파일 권한 강제 |
| **서비스/자동화 인증** | Scoped API Keys (`gp_sk_...`) — 원문 1회 반환, 서버에는 **SHA-256 해시만 저장**, 최소 권한 스코프 + 프로젝트 고정 + 만료 TTL + 1-Step 회전/즉시 폐기 | 키 유출 시 피해 범위 최소화 및 즉시 무효화 |
| **조직/팀 RBAC** | Org → Team → Project 계층 + OIDC `groups` 클레임 자동 해석 (`org_admin > team_lead > researcher > viewer`) | 퇴사·부서 이동 시 IdP 그룹 변경만으로 즉시 권한 회수 |
| **단기 클러스터 세션 (`AccessLease`)** | 60초–3,600초 TTL, `workload-observer` / `project-observer` 최소 프로필, 취소 시 `revocation_generation` 증가로 즉시 차단 | 장기 kubeconfig 공유·유출 위험 제거 |
| **운영자 네트워크 경계** | `PolicyEnforcementMiddleware`의 IPv4/IPv6 CIDR Allowlist (`GPU_PLATFORM_ADMIN_ALLOWED_CIDRS`) | 외부 인터넷에서의 운영/감사/정산 API 접근 원천 차단 (`403 IpNotAllowed`) |

---

## 3. PostgreSQL 최소 권한 5역할 분리

프로덕션 파일럿 및 Helm 배포는 단일 DB 계정을 공유하지 않고 **5개의 비슈퍼유저 로그인 역할**을 엄격히 분리합니다(`verify_pilot_role()`로 기동·검증 시 자동 검사).

| DB 역할 | 소유/DDL 권한 | `control.*` 권한 | `platform_ext.kv_records` 권한 | `public.schema_migrations` |
|---|---|---|---|---|
| `gp_migration` | DB/스키마 소유자 (마이그레이션 전용) | 소유자 | 소유자 | 쓰기 가능 |
| `gp_api` | 없음 (`CREATE`/`TRUNCATE` 금지) | `SELECT, INSERT, UPDATE, DELETE` | `USAGE`, `SELECT, INSERT, UPDATE, DELETE` | `SELECT` 전용 |
| `gp_worker` | 없음 | `SELECT, INSERT, UPDATE, DELETE` | `USAGE`, `SELECT, INSERT, UPDATE, DELETE` | `SELECT` 전용 |
| `gp_serving_scope_worker` | 없음 | `SELECT, INSERT, UPDATE, DELETE` | `USAGE`, `SELECT, INSERT, UPDATE, DELETE` | `SELECT` 전용 |
| `gp_user_serving_worker` | 없음 | `SELECT, INSERT, UPDATE, DELETE` | `USAGE`, `SELECT, INSERT, UPDATE, DELETE` | `SELECT` 전용 |

- `PUBLIC` 스키마·테이블·함수 권한은 전면 `REVOKE`됩니다.
- 런타임 역할 간 `MEMBER` 상속(`SET ROLE` 권한 상승)은 `pg_has_role` 검사로 원천 금지됩니다.

---

## 4. 컨테이너 공급망 & AI 추론 보안

1. **컨테이너 이미지 공급망 정책 게이트 (`GPU_PLATFORM_ENFORCE_IMAGE_POLICY=true`)**
   - 허용된 레지스트리 접두사(`GPU_PLATFORM_ALLOWED_REGISTRIES`) 외 이미지 차단.
   - 변경 가능한 `:latest` 태그 차단 및 불변 `@sha256:<64hex>` 다이제스트 고정 검증.
   - CI/CD(`.github/workflows/release-images.yml`)에서 **Sigstore Cosign 무키 서명**, **CycloneDX SBOM**, **Build Provenance**를 자동 첨부합니다.
2. **OpenAI 게이트웨이 PII / 시크릿 가드레일 (`GPU_PLATFORM_PII_GUARDRAIL_MODE`)**
   - AWS Access Key(`AKIA...`), API 시크릿(`sk-...`), PEM Private Key, JWT, 이메일, 주민등록번호, 전화번호 패턴을 업스트림 LLM 전송 전 탐지해 `redact`(마스킹) 또는 `block`(400 차단)합니다.
3. **Kubernetes Admission 경계**
   - `ValidatingAdmissionPolicy` (`failurePolicy: Fail`, `parameterNotFoundAction: Deny`)와 최소 범위 `NetworkPolicy`로 비인가 Pod/Job 생성과 제어면 통신을 커널·API 서버 레벨에서 차단합니다.

---

## 5. 변조 방지 감사 해시체인 & 원장 무결성

- **Append-Only 원장 (`control.credit_postings`)**: 과금 차감(`Charge`), 부여(`Grant`), 조정(`DebitAdjustment`/`CreditAdjustment`), 사고 처분(`IncidentDisposition`)은 SQL 트리거와 CHECK 제약으로 보호되어 임의 수정·중복 차감이 불가능합니다.
- **SHA-256 감사 해시체인 (`GET /api/v1/audit/export`)**:
  - 각 감사 레코드는 `SHA-256(prev_sha256 || canonical_json(record))`로 체인 연결되며, 응답 헤더 `X-Audit-Chain-Head`로 최종 헤드 해시를 반환합니다.
  - `audit_sink.py`는 HMAC-SHA256 서명(`X-GPU-Platform-Audit-Signature`)으로 외부 SIEM/WORM 스토리지에 안전하게 전달합니다.
