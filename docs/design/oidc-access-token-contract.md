# OIDC 제공자 독립적인 API 인증 — v0.83

사용자는 OIDC 제공자가 아직 미정이므로 제공자 독립 구현을 선택했다. 이 구현은
**외부 access JWT → 명시적 외부 신원 매핑 → 기존 DB 사용자·권한·정책** 경로다.
실제 SSO 연결, 로그인/refresh/device authorization, 신규 조직 provisioning,
운영 HTTPS ingress 및 production 배포 수용은 아직 아니다. `profile=local`의
실험 환경에서 인증 모드만 명시적으로 바꾸며 production profile gate는 유지한다.

## 신뢰 경계와 모듈

`RequestCredential` ASGI middleware는 요청 credential을 ContextVar로 보관하고 반드시
finally에서 되돌린다. application의 기존 hash 기반 identity port와 호환하기 위한
bridge이며 verifier는 전달받은 hash와 현재 요청 credential hash가 일치할 때만 검증한다.
단순히 bearer 문자열이 존재한다고 신뢰하지 않는다. sync handler의 요청 context를
사용하며 동시 요청32개의 사용자 혼합 및 요청 밖 재사용 거절을 시험한다.

`OidcVerifier`는 PyJWT/cryptography를 사용한다. issuer와 JWKS URL은 운영자 설정의
HTTPS 주소만 사용한다. token header의 `jku`/`x5u`나 unverified issuer로 URL을
발견하거나 redirect를 따라가지 않는다. 환경 proxy를 사용하지 않고 CA 검증을 유지한다.
현재 사설 CA는 프로세스 기본 trust store에 등록해야 하며 insecure 옵션은 없다.

검증 계약은 [RFC 9068 §2·§4](https://www.rfc-editor.org/rfc/rfc9068.html)와
[PyJWT 공식 사용법](https://pyjwt.readthedocs.io/en/stable/usage.html)을 따른다.

- `alg=RS256`, RSA2048bit 이상, public signing key만 허용한다. `none`/HS256 및 ID token을 거절한다.
- `typ=at+jwt` 또는 `application/at+jwt`; issuer exact match, API audience 포함을 확인한다.
- iss/sub/aud/exp/iat/jti/client_id 필수. exp/iat/선택 nbf는 정수, 최대 lifetime 기본3600초,
  clock leeway5초다. sub/client_id/jti는 비어 있지 않은 제한 문자열이다.
- JWT는 기존 Authorization4096bytes 범위, JWKS 최대64KiB/32key다. private JWK 및 중복 kid를 거절한다.
- JWKS cache 기본60초, 설정5~300초. 현재 cache의 검증된 key는 TTL까지만 사용한다.
  unknown kid는 최대5초당1회 갱신한다. TTL 만료 후 조회 실패는503이며 stale key로 인증하지 않는다.
  유효 cache에 없는 key와 잘못된 token은401이다. 네트워크 connect/read/write/pool timeout3초다.

provider가 기본 `typ=JWT` ID token만 주는 경우 설정을 느슨하게 하지 않는다.
API용 RFC9068 access token 발급 계약을 구성하거나 별도 검토된 provider adapter가 필요하다.

## 데이터·권한·회계

추가 migration049의 `control.external_identities`는 `(issuer,subject)`를 전역 유일하게
`(tenant_id,principal_id)`에 연결한다. 기존001..048 bytes/checksum은 유지한다.
매핑은 append-only이며 reassignment와 삭제를 거절한다. token·token hash·email·group은
이 테이블에 저장하지 않는다. email/표시이름으로 자동 매칭하지 않는다.

`Identity.authenticate()`는 외부 매핑을 찾은 뒤 **기존 tenant/principal transaction lock과
현재 disabled·policy_admin 검사**를 그대로 사용한다. 프로젝트 membership·quota·시간·Credit
검사는 기존 application 경로에 남아 있다. IdP의 roles/group/policy_admin 주장은 권한을
부여하지 않는다. 중앙 계정 비활성화는 다음 요청부터401, 멤버십 회수는 해당 자원404이며
idempotency replay에도 먼저 적용된다. 기존 실행의 철회 fence와 회계 규칙은 유지한다.

agent poll/observation, SDK report, kubeconfig gateway와 serving invocation의 전용 인증은
각각 기존 repository/audience에서 검사한다. OIDC access token으로 이 credential을
대신할 수 없으며 agent token으로 사용자 API를 호출할 수도 없다. OIDC 장애 시에도
이미 발급한 machine credential 경로를 IdP 가용성에 종속시키지 않는다.

IdP에서 개별 JWT를 회수한 사실은 introspection/backchannel 없이 즉시 알 수 없다.
JWT 만료·JWKS TTL·중앙 principal 비활성화가 현재 경계다. 운영 요구가 더 엄격하면
session revocation/introspection adapter를 추가해야 한다.

## API/CLI와 설정

기존 `/api/v1/me`, `/api/v1/capabilities`에 실제 인증 모드를 반영한다.
OIDC 모드의 `oidc=true`는 이 인증 경로의 활성화이며 production 인증/운영 수용 표시가 아니다.
기존 Python Client 및 `gpu-platform --token-file <owner-only access.token> ...`는 동일한
bearer 경로를 사용한다. refresh token을 플랫폼에 전달하지 않는다.

설정 예시(예시 주소이며 실제 제공자는 미정):

```json
{
  "profile": "local",
  "database_url": "<fresh migrated database DSN>",
  "cursor_secret": "<private random key at least 32 characters>",
  "auth_mode": "oidc-access-token",
  "oidc": {
    "issuer": "https://identity.example.test/realm/gpu",
    "audience": "gpu-platform-api",
    "jwks_url": "https://identity.example.test/realm/gpu/keys",
    "cache_seconds": 60,
    "max_lifetime_seconds": 3600
  }
}
```

OIDC 설정 누락/잘못된 mode/설정과 mode 불일치는 시작 시 실패한다. OIDC mode에서
`server init`은 개발 fixture 생성을 거절한다. 검증은 새 임시 DB에 schema와 기존 로컬
fixture를 준비한 후 외부 신원을 연결했으며 운영 bootstrap 완료로 계산하지 않는다.

새 `gpu-platform-identity bind --config <file> --subject <external-sub> --principal <uuid>
--operator <existing-admin-uuid> --reason <reason>`은 **DB 소유자의 offline 운영 명령**이다.
기존 활성 same-tenant principal과 admin을 확인해 mapping+audit를 원자 생성한다.
동일 연결은 idempotent, 다른 principal 재연결은 거절한다. actor UUID는 DB 운영자의
변경 기록용 식별자이며 이 명령이 API 인증을 수행했다는 뜻은 아니다. 감사 action은
`identity.external.bind.offline`, authority는 `database-owner-offline`으로 구분한다.

계정 회수는 기존 관리자 API의 principal disable을 사용한다. 기존 이력 매핑은 보존한다.
재활성화는 기존 정책과 같이 동일 외부 신원의 접근을 다시 허용한다.

## 검증 기준과 후속 티켓

| 항목 | 현재 검증 | 남은 수용 |
|---|---|---|
| 인증 검증기 | 실제 RSA 서명, issuer/audience/typ/expiry/alg/key rotation·outage·JWKS 제한 | 선정한 IdP의 실제 access token/JWKS/CA |
| 사용자 권한 | DB mapping·membership·disable·replay·IdP admin claim 무시 | 운영 조직/사용자 provisioning |
| API/CLI | 실제 CLI 프로세스→loopback HTTP→DB, token-file 인증·즉시 회수 | 운영 TLS ingress·SSO login/refresh |
| machine 분리 | 기존 agent poll 성공, agent↔OIDC 교차 사용 거절 | 실제 배포에서 모든 audience 부정 시험 |
| DB | migration049·재실행 checksum, append-only·원자 audit | 운영 backup/restore·배포/upgrade 리허설 |

- AUTH-02: provider 선정 후 issuer/audience/CA 및 access token 계약을 실제 검증한다.
- AUTH-03: fixture와 분리된 운영 tenant/admin/principal 초기 생성·일반 사용자 등록을 구현한다.
- AUTH-04: CLI device flow/refresh 또는 외부 credential command 계약을 provider 요구에 맞게 구현한다.
- OPS-01: 운영 설정/HTTPS ingress, readiness, migration job, backup/restore와 다중 API/worker 장애 시험.

이들 미완료 항목을 OIDC core 통과로 덮지 않는다. 실제 GPU 학습/추론·CSI HA·장기 ETA는 별도 트랙이다.
