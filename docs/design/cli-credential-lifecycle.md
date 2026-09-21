# v0.98 provider-independent CLI credential 수명 계약

2026-09-21. P2-A2의 로컬 구현 계약이다. 기준은 v0.97/schema057이며 결과는
[검증 기록](../evidence/cli-credential-lifecycle-2026-09-21.json)과 [현재 상태](status.md)를 따른다.
DB schema와 플랫폼의 OIDC 검증기는 변경하지 않는다.

## 신뢰 경계와 결정

`gpuctl`은 특정 OIDC 공급자의 device flow, PKCE, browser callback 또는 token endpoint를 내장하지 않는다.
운영자가 선택·검토한 외부 credential helper가 공급자 login과 refresh credential을 소유한다. CLI는 helper에서
짧은 수명의 API **access token만** 받고 owner-private cache에 보관한다. refresh token, client secret, authorization
code는 helper 응답 계약에 들어갈 수 없고 플랫폼 API에도 전송하지 않는다.

CLI의 JWT 해석은 cache의 issuer/audience/expiry를 context와 묶고 명백한 ID token·다른 audience를 일찍 거부하기
위한 비서명 검사다. 인증 권한은 아니다. 모든 API 요청은 기존 서버 `OidcVerifier`가 RS256, `typ=at+jwt`, 서명,
고정 issuer/audience/JWKS, lifetime을 다시 검증하고 OIDC issuer+subject mapping 뒤 현재 principal/membership/quota를
DB에서 재검사한다. IdP의 role/admin claim은 계속 무시한다. cache 성공이나 helper 신뢰를 DB 권한으로 승격하지 않는다.

## context와 helper wire

credential context는 symlink/hardlink가 아닌 현재 사용자 소유 0600 regular file이다. cache의 바로 위 디렉터리는
현재 사용자 소유 0700이어야 한다. context의 helper executable은 절대 경로, root 또는 현재 사용자 소유,
group/other 비쓰기, 실행 가능 regular file이어야 하며 설정의 SHA-256과 매 호출마다 일치해야 한다.

```json
{
  "contract": "gpu-platform-credential-context/v1",
  "context_id": "team-a-alice",
  "issuer": "https://identity.example/realm/gpu",
  "audience": "gpu-platform-api",
  "helper": {
    "executable": "/opt/gpu-platform/bin/credential-helper",
    "arguments": ["--profile", "team-a-alice"],
    "sha256": "<64 lowercase hex>"
  },
  "cache_file": "/home/alice/.config/gpu-platform/private/team-a-alice.cache",
  "refresh_before_seconds": 60,
  "helper_timeout_seconds": 10
}
```

CLI는 shell을 사용하지 않고 helper에 bounded JSON을 stdin으로 보낸다. 입력은 contract, operation
(`acquire|refresh|logout`), context ID, issuer, audience, 이전 opaque session ID뿐이다. access/refresh token을
argv나 환경에 넣지 않는다. acquire/refresh 응답은 정확히 `contract`, `access_token`, `session_id`만 허용하고,
logout은 `contract`, `logged_out=true`만 허용한다. stdout/stderr는 임시 파일로 제한해 읽고 helper stderr는 사용자
오류나 로그에 복사하지 않는다. 실제 provider adapter는 선택된 IdP가 확정된 뒤 이 wire를 구현하며, helper가
refresh token rotation을 응답 전에 자체 내구 저장해야 한다.

## 원자 갱신·경합·실패

context마다 cache 옆 owner-private lock을 잡고 검사와 갱신을 직렬화한다. cache는 context 전체 canonical hash,
issuer, audience, access token expiry, generation, opaque helper session을 묶는다. 다른 context/cache의 token이나
설정 변경 뒤 남은 cache는 사용하지 않는다. 갱신 성공은 같은 디렉터리의 0600 임시 파일을 fsync한 뒤 rename하고
디렉터리도 fsync한다. API 요청 동안 lock을 보유하지 않는다.

동시 CLI가 만료 임계에 도달하면 최초 프로세스 하나만 refresh하고 나머지는 새 generation을 사용한다. helper
timeout/실패, 잘못된 JWT shape, 다른 issuer/audience, 즉시 만료 token, cache permission/hash 불일치는 fail closed다.
refresh 실패 때 아직 몇 초 남은 이전 token을 임의 사용하지 않고 cache도 덮어쓰지 않는다. logout은 helper 실패와
무관하게 로컬 bearer cache를 삭제·directory fsync하고, 원격 helper session 정리가 실패했음을 비밀 없이 알린다.

명령은 다음과 같다. `GPU_PLATFORM_CREDENTIAL_CONTEXT`도 같은 path 입력을 제공한다.

```bash
gpuctl --credential-context /absolute/private/context.json auth login
gpuctl --credential-context /absolute/private/context.json auth status
gpuctl --url https://api.example --ca-file /path/ca.pem \
  --credential-context /absolute/private/context.json whoami
gpuctl --credential-context /absolute/private/context.json auth logout
```

제한 kubeconfig의 exec credential도 token 파일 대신 같은 `--credential-context`를 보존할 수 있다. 실제
Kubernetes gateway는 기존 HTTPS loopback/CA/lease/attempt binding을 그대로 다시 검사한다.

## 검증 범위와 미완료

로컬 helper에서 private file/symlink/hardlink/hash pin, cache context 격리, access-token-only 응답,
acquire/status, 8개 동시 refresh의 단일 helper 호출, refresh 실패, logout 성공/실패, 비밀 출력0을 시험했다.
시험 issuer로 서명한 token과 loopback 제품 HTTP API/실제 CLI process에서 login→whoami→위조 admin claim 거부→
DB principal disable 즉시 반영→logout을 확인했다. 기존 OIDC 시험은 membership 철회 replay, JWKS 회전/장애,
서명·typ·issuer·audience 제한을 담당한다.

이는 실제 SSO 수용이 아니다. 실제 issuer/audience, 공급자 helper, browser/device 정책, OS keyring 또는 공급자
logout/revocation은 제공자가 정해진 뒤 별도 live gate에서 확인한다. 로컬 cache 파일은 OS 사용자의 권한 경계이며
disk encryption/keyring을 대신하지 않는다. P2-D1은 context/helper 설치 주체·파일 배포·API CA와 운영 process를
새 환경 설치 여정에 연결해야 한다. 실제 cluster/GPU/host/원장·Credit·Unknown 상태는 이번 변경과 무관하다.
