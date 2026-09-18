# v0.28 — 개발용 단기 발급자와 현재 권한 gate (R-07b1)

2026-09-18. [AccessLease 관리](access-lease-contract.md)에 **개발용 credential 발급·현재 권한 검사·발급 세대 관리**를 연결했다. 이번 audience는 `gpu-platform:access-probe:v1`이고 유일한 소비 API는 `/api/v1/access-probe`다. 이 경로는 검증된 본인 lease의 범위만 반환한다. Kubernetes 조회/쓰기·upstream proxy·watch/log·kubeconfig/ExecCredential는 아직 제공하지 않으며 `cluster_access=false`다. Approved metadata와 실제 cluster Active 상태를 구분한다.

## 구성과 모듈 경계

Identity의 AccessCredentialService가 발급/세대 활성화와 인가를 맡는다. AccessSigner·AccessCredentialRepository port, 별도 local signer·PostgreSQL adapter, HTTP transport, Python client·CLI를 분리한다. API만 opt-in 서명 키를 읽으며 worker/openapi 명령은 읽지 않는다. 로컬 API의 기존 loopback bind·local profile 제한을 유지한다. 추가 의존성/설치가 없다.

API config에 `access_issuer`가 없으면 기능은 비활성이다. 설정은 issuer_id(UUID), epoch(UUID), key_file 경로만 받는다. 키는 별도 owner-private 일반 파일의 정확히32bytes이며 다른 사용자 권한·symlink·짧거나 긴 값은 시작 시 거절한다. API 프로세스는 키를 메모리에 읽고 repr에 노출하지 않는다. key_id는 키의 SHA256 fingerprint다. 키 원문과 token은 설정 JSON·DB·감사·명령 재시도 cache에 저장하지 않는다. 관리자는 신뢰할 수 있는 난수로 별도 키와 epoch를 준비해야 하며 고정 샘플 키나 첨부 관리자 kubeconfig를 재사용하지 않는다.

서명 형식은 JWT/Kubernetes token이 아닌 로컬 opaque MAC token이다. `gpa1.key_id.nonce.mac`으로 nonce는256bit 난수, MAC은 고정 SHA256 HMAC이다. domain/issuer_id/epoch/audience/key_id/nonce를 함께 결합하며 알고리즘·권한 claims는 클라이언트 입력으로 선택할 수 없다. 길이/문자 집합/고정 key_id/constant-time MAC 검증 뒤 **발급 DB에 token_hash가 실제 존재하는지**도 검사한다. MAC만 올바른 임의 미등록 token도 사용할 수 없다. 발급자와 gate가 대칭 키를 공유하는 단일 local trust domain이다. 분리 운영 gateway의 공개키 검증·KMS/secret store·OIDC 연동을 구현했다고 주장하지 않는다.

## 데이터·활성화·키 회전

schema023은 다음 자료를 추가한다. schema001~022는 수정하지 않는다.

| 자료 | 역할 |
|---|---|
| access_issuers | tenant/issuer 복합 식별자, 현재 audience/epoch/key_id/revision |
| access_issuer_epochs | 사용한 epoch·키 fingerprint·활성화 actor/time, append-only |
| access_credentials | 전체 token의 SHA256만, lease/tenant/issuer/epoch/key_id/audience, lease revision/generation, issued_at/expires_at; append-only |

credential의 tenant/lease와 tenant/issuer/epoch는 FK로 결합한다. tenant/project 단위 credential 목록 API는 이번에 추가하지 않는다. 감사에는 token_hash·binding·lease revision/generation만 넣는다. 발급 이력 보관·만료 자료 retention은 후속이다.

설정이 존재해도 발급은 자동으로 열리지 않는다. 현재 tenant의 local policy_admin이 `issuer-show`로 설정과 DB revision을 확인하고 `issuer-activate`로 If-Match와 Idempotency-Key·reason을 제출해야 한다. 최초 revision0, 이후 정확한 revision이 필요하다. 활성화는 issuer/epoch 이력/감사/멱등 결과를 한 transaction으로 기록한다. 동일 key는 효과1회이며 현재 설정의 DB binding이 일치하는지 다시 확인한다. 서로 다른 활성화에서 이미 사용한 epoch는409다. 키 교체 시에도 새 epoch를 사용하며 안정 식별자인 issuer_id는 유지한다. 다른 issuer_id의 활성화는 별도 발급자 등록이며 기존 ID를 자동 폐기하지 않는다. 구 프로세스 차단 보장은 같은 tenant/issuer 범위다.

새 키/epoch로 API 프로세스를 시작하면 DB binding이 일치할 때까지 발급과 gate가503으로 닫힌다. 활성화 후 이전 프로세스는 DB binding 불일치 때문에 발급/검증할 수 없다. 신규 프로세스는 이전 key/epoch token을401로 거절한다. 이전 epoch 재활성화는 append-only 이력으로 차단한다. lease 승인 자체는 변경하지 않으며 새 발급 시 현재 권한을 다시 확인한다.

**DB 복원 안전성은 외부 epoch 운영 절차를 전제로 한다.** 복원 전 모든 이전 API/gate를 중지하고 DB backup과 별도로 보존하는 키/설정에서 새 epoch를 준비한 후 새 프로세스로 시작해야 한다. 복원 DB의 old binding과 현재 외부 epoch가 다르면503이며 관리자가 새로운 epoch를 활성화하기 전에는 발급이 열리지 않는다. DB와 키/epoch 설정을 함께 과거로 되돌리고 오래된 프로세스를 살리면 이 구현은 rollback을 자동 감지할 수 없다. 외부 monotonic anchor·운영 restore 자동화·HA key propagation은 미구현이다. 시험은 현재 외부 epoch를 유지한 DB binding rollback 거절을 검증하며 완전한 운영 backup/restore 수용을 뜻하지 않는다.

## 발급·현재 권한·회수

발급은 현재 활성 사용자 로그인과 **해당 lease 소유자**만 가능하다. local policy_admin도 타인 credential을 대리 발급하지 않는다. Requested/Denied/Revoked/Expired/Invalidated lease는 발급할 수 없다. TTL은 DB 시각 기준 최대60초와 lease expires_at 중 이른 값이다. 현재 개발 결정이며 운영 TTL/SLO 측정값은 아니다. lease별 최근60초간10건 상한을 tenant 배타 guard 아래 확인하여 동시 요청도 초과하지 못한다.

발급 응답은 재생하지 않는다. 매 요청마다 새 nonce/token을 만들고 Idempotency-Key를 보내면400이다. 감사/DB commit 실패는 발급 metadata까지 rollback하고 token을 반환하지 않는다. commit 후 응답이 유실되면 사용하지 못한 token 기록이 남고 다음 요청은 새 token을 발급하며 횟수 상한에 포함된다. 원문 token은 서버가 복원해서 재전송할 수 없다.

`authorize(credential, consume)`는 public GET projection을 인가로 쓰지 않는다. 다음 조건을 독립 SQL 경로로 확인한 뒤 tenant 공유 guard를 유지한 상태에서 제한된 내부 consumer에 immutable AccessGrant를 전달한다.

1. 고정 MAC/domain과 DB 발급 hash, 현재 issuer binding·audience/epoch/key_id.
2. DB 시각의 issued_at≤현재<credential expires_at와 lease expires_at.
3. lease Approved, 지원 policy/profile version, 발급 당시 lease revision/generation과 현재 값의 일치.
4. 현재 principal 활성·revision, project membership 활성·revision, 승인자의 활성/policy_admin/revision.
5. 현재 agent 활성/revision·tenant/project/source/cluster/namespace, inventory namespace UID와 lease pin의 일치.

principal/membership/agent/승인자 변경 후 복구해도 revision이 증가했으므로 이전 credential은 다시 살아나지 않는다. 갱신 후 재승인을 받아도 이전 token의 revision/generation은 다르다. 회수 commit 이후 시작하는 검사에는 새 권한이 반영된다. 이미 권한 검사를 통과해 응답 전송 중인 요청의 네트워크 지연이나 stream 회수 SLO를 보장하지 않는다. consumer는 별도 비동기 권한 cache가 아니며 향후 느린 upstream 응답/stream은 전송 직전·재인가 규칙이 필요하다. DB/issuer/현재 권한 확인 실패는 허가로 fallback하지 않는다.

probe는 query/Impersonate-* 헤더를 거절하며 임의 URL·namespace/selector·verb·object를 받지 않는다. 검증한 grant만 반환하고 Kubernetes에 요청하지 않는다. 사람의 기존 플랫폼 token과 probe bearer는 서로의 인증 경로에서 사용할 수 없다. 발급/상태/probe의 성공·처리된 API 오류 응답은 no-store/no-cache다. bearer는 짧은 기간의 소지자 credential이므로 원문이 유출되면 만료/회수까지 해당 승인 범위에 사용될 수 있다.

## API·CLI와 기존 동작

| API | 권한·응답 |
|---|---|
| GET /api/v1/access-issuer | 현재 local policy_admin, configured binding·DB revision·active 여부 |
| POST /api/v1/access-issuer:activate | admin, If-Match(최초0 허용)·Idempotency-Key·reason,200 |
| POST /api/v1/cluster-access-leases/{id}:credential | 현재 owner, body audience, 새 token/expires_at/audience/lease_id,200; 재시도 cache 없음 |
| GET /api/v1/access-probe | 발급된 probe bearer, 현재 grant만 반환 |

capabilities의 `access_credential_issuer`는 설정 존재 시 `experimental-local-probe-v1`, 없으면false다. 실제 활성화는 issuer-show의 active로 확인한다. 기존 lease의 `credentials_available=false`/`provisioning_state=Unavailable`은 cluster credential/외부 provisioning 상태로 유지한다. 개발 probe 발급은 cluster Active 전환을 만들지 않는다. kubeconfig를 빈 파일이나 admin token 복사로 제공하지 않는다.

```bash
.venv/bin/gpuctl --token-file OPERATOR_TOKEN cluster access issuer-show
.venv/bin/gpuctl --token-file OPERATOR_TOKEN cluster access issuer-activate \
  --revision 0 --reason '개발용 발급 세대 확인' --key ACTIVATE_KEY
.venv/bin/gpuctl cluster access probe LEASE_ID
```

probe CLI는 로그인→단기 발급→gate 확인을 메모리에서 수행하고 검증된 grant JSON만 출력한다. token 파일/원문 token 출력 명령이나 kubectl exec 인증은 이번에 추가하지 않는다. Python client의 발급 메서드 사용자는 token 원문을 로그에 남기지 않아야 한다. 제품 서버의 기본 access log는 계속 꺼져 있다. 외부 프록시/관측 도구의 header/body 수집 방지는 운영 배포에서 별도 확인해야 한다.

issuer 활성화·발급·probe·회수는 workload/agent command·inventory scope·quota·사용 구간·원장·Credit 잔액/hold를 수정하지 않는다. API/worker 중지→schema023→새 코드 순으로 전환한다. 관리하던11개의 과거 DB는 열거나 migrate하지 않는다.

## 검증·요구 추적과 다음 묶음

| 요구/수용 | 이번 부분 검증 | 남은 수용 |
|---|---|---|
| UR-01, FR-01~03/70, AC-05/07 | 본인 발급·전용 audience·원문 미저장·API/CLI gate | kubeconfig/ExecCredential·Kubernetes 제한 조회 실제 여정 |
| NFR-03/13/14, AC-03/04 | MAC/미등록 거절·현재 권한·동시 발급 상한·감사 rollback·DB 장애·회수 | 실제 stream 재인가/회수 SLO·upstream 단절 |
| AC-06 | key/epoch 교체·이전 프로세스 차단·현재 외부 epoch와 복원 DB 불일치 거절 | 외부 anchor·전체 restore/key 운영 절차·HA 동기화 |
| UR-02, FR-07/14/15 | 실행 중 DDP fixture GPU2/180,000μC hold·잔액·회계·scope 불변 | 실제 gateway+GPU 병행·물리 소비 상한 |
| SA-03/04/06, NFR-15 | signer/repository port·분리된 SQL gate·schema022 이력 보존 | 운영 부하·credential retention·OIDC/권한 위임 |

[검증 기록](development-evidence.md)과 [인계](status.md)에 최종 수치·실패·패키지/보존 증거를 기록한다. 이번은 임시 PostgreSQL·Kubernetes fixture·실제 loopback API/CLI이며 실제 test cluster/GPU 호출은 없다.

다음 R-07b2는 **Kubernetes 객체 신원 증거와 고정 upstream 조회 adapter**다. 먼저 중앙 명령·agent journal/Job/Pod UID와 owner/project 관계의 증명 경로를 구현하고, label만으로 권한을 추정하지 않는다. probe audience를 실제 upstream 접근에 그대로 사용하지 말고 cluster credential audience·provisioning 확인/Active·객체 allowlist·sanitize·현재 권한 재검사를 연결한다. 실제 gateway endpoint/TLS CA·OIDC·upstream 전용 최소권한 신원은 미확인이다. R-07b3의 제한 kubeconfig/exec 인증과 b4의 stream/실제 클러스터 수용은 이 검증 이후로 남긴다.
