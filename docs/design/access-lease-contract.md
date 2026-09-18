# v0.27 — AccessLease 관리 기반 (R-07a)

2026-09-18. [사용자 클러스터 접근 설계](cluster-access.md)의 첫 구현 계약이다. Python API/client/CLI만으로 요청·승인·거절·갱신·회수·이력 조회를 수행한다. **승인은 접근 의도의 승인이다. 현재 gateway·issuer는 없으며 Active 전환, token/kubeconfig 발급과 실제 Kubernetes 접근은 지원하지 않는다.** capabilities는 `access_lease_management=experimental-metadata-v1`, `cluster_access=false`, `oidc=false`다.

## 모듈과 대상 신원

Identity가 소유한 별도 application service·repository port·PostgreSQL adapter·HTTP DTO·CLI 모듈을 둔다. worker/runtime/회계에 lease 로직을 넣지 않는다. 향후 gateway는 현재 권한을 확인하는 별도 인증·인가 경로와 Kubernetes 호환 DTO를 구현해야 하며, 이번 GET 응답을 접근 허가로 사용해서는 안 된다.

현재 cluster registry를 새로 추정하지 않는다. 기존 중앙 등록 agent와 inventory scope에서 tenant/project/agent/source/cluster UID/namespace 이름·UID를 확인한다. 요청자는 `project_id, agent_id, source_id, cluster_uid, namespace_uid`를 제출한다. 등록된 project와 신원이 다르면 거절하고 DB에 검증한 값을 저장한다. namespace가 다시 만들어지거나 agent/source가 바뀌면 새 lease가 필요하다. agent 비활성화·revision 변경은 이전 lease를 영구 무효화한다. 이 pin은 중앙 등록 기록이며 실제 cluster 연결/인증서 검증 완료를 뜻하지 않는다.

lease 하나는 principal 하나와 namespace 하나에 한정한다. 임의 principal 대리 발급·사용자 입력 upstream URL/인증서·Secret·admin token을 받지 않는다. `workload-observer@1`은 향후 자기 작업 요약만, `project-observer@1`은 향후 project 내 다른 사용자 작업의 승인된 요약을 포함한다. 두 profile 모두 명시적인 관리자 승인이 필요하다. logs/exec/attach/port-forward/raw proxy/Secret/RBAC/Pod 생성 권한을 암묵적으로 포함하지 않는다. project-operator/infra-admin 및 임의 권한 목록은 입력 단계에서 거절한다. 실제 resource/action allowlist는 gateway 구현에서 별도로 검증한다.

## 데이터와 수명주기

schema022의 `access_leases`는 UUID·단조 position, tenant/project/principal, 대상 pin, principal/membership/agent revision, profile/version·policy_version=1, state/revision/revocation_generation, requested_ttl_seconds, created_at/expires_at/max_expires_at, approved_by/approver_revision, 최초 reason을 보존한다. tenant 복합 FK로 principal·agent·approver 교차 연결을 막는다. `access_lease_events(lease_id,revision)`는 actor/kind/body/created_at 이력이며 UPDATE/DELETE가 금지된다. 모든 변경 이유는 event·감사에 남는다.

| 명령 | 전제 | 저장 결과 |
|---|---|---|
| request | 활성 project member, 활성 agent, 일치하는 대상 pin | Requested/revision1/generation0 |
| approve | 현재 local policy_admin, 유효한 Requested | Approved, approver와 현재 revision 고정 |
| deny | 현재 local policy_admin, 유효한 Requested | Denied |
| renew | 소유자, 유효한 Requested/Approved | Requested, 승인 제거, revision+1/generation+1, 새 TTL |
| revoke | 소유자 또는 현재 local policy_admin; Requested/Approved/Expired/Invalidated | Revoked, 승인 제거, revision+1/generation+1 |

Denied/Revoked는 최종 상태다. 동일 명령의 재시도만 효과 없이 현재 결과를 돌려준다. 새 명령으로 재승인/갱신할 수 없다. 거절 후에는 새 request를 만든다. 모든 새 mutation은 revision을 증가시킨다. approved를 Active로 오인하지 않도록 응답마다 `credentials_available=false`, `provisioning_state=Unavailable`을 명시한다. Provisioning/Active/Revoking/물리 cleanup 확인은 발급자가 생기는 후속 schema에서 추가한다. 이번 Revoked는 외부 발급이 전혀 없는 metadata의 회수 완료이며 실제 credential 차단 SLO를 주장하지 않는다.

TTL은 DB clock 기준 60..3600초, 생성 시점부터 계산한다. 승인 대기 시간도 포함하며 승인이 TTL을 연장하지 않는다. 갱신은 현재 시각+요청 TTL과 최초 max_expires_at(생성+24시간) 중 이른 값이다. 반환된 expires_at이 실제 기한이며 갱신은 항상 재승인 대상이다. 만료·권한 변화 후에는 갱신 대신 새 request가 필요하다. 이 기본 한도는 운영 환경에서 확인한 수치가 아니라 **local policy v1의 명시적인 개발 결정**이다. 조직별 운영 정책 편집은 후속이다.

GET/list/멱등 재시도는 저장 `state`와 매 요청의 `effective_state`, `evaluated_at`, `eligibility_reason`을 분리한다. Denied/Revoked 외에는 기한 도달 시 Expired, principal/membership revision·활성 상태 변경 시 Invalidated/AuthorityChanged, agent 또는 pin 변경 시 Invalidated/TargetChanged, 승인자 revision/관리 권한 변경 시 Invalidated/ApproverChanged다. 만료를 우선 표시한다. 일반 역할 변경도 보수적으로 재요청을 요구한다. disable→restore 후 revision이 되돌아가지 않으므로 옛 승인이 살아나지 않는다. 권한 복원 후에도 오래된 lease를 다시 쓸 수 없으며 DB 복원/세대 rollback 안전성은 별도 운영 gate다.

Expiry는 worker/sweeper 없이 DB 시각으로 계산하며 저장 상태나 event를 조회만으로 바꾸지 않는다. 따라서 Expired/Invalidated가 되어도 revision은 그대로일 수 있다. ETag는 metadata CAS 용도이며 권한 유효성 캐시 키가 아니다. 모든 성공 응답은 `Cache-Control: no-store`다. 실제 gateway는 매 요청/stream 재검사·authority/DB 장애 시 거절·buffer purge·bounded reauth를 구현해야 한다.

## 현재 권한·동시성·회계

요청은 본인의 활성 project membership을 요구한다. policy_admin도 대리 발급이나 membership 우회를 하지 않는다. 조회/이력/회수는 소유자와 같은 tenant의 현재 policy_admin만 허용한다. project manager나 같은 project의 다른 member는 소유자가 아니면 상세404다. membership을 잃은 소유자는 자신의 lease metadata·이력 확인과 회수만 계속할 수 있다. 계정 자체가 disabled이면 인증401이다. 목록은 tenant/project 조건 아래 본인 행만 반환하며 admin은 project 전체를 볼 수 있다. local policy_admin의 자기 요청 승인 자체는 금지하지 않지만 운영 위임·직무 분리는 아직 구현하지 않았다.

현재 인증/인가를 멱등 재시도보다 먼저 확인한다. 요청 재시도도 현재 membership과 대상 pin을 검사한다. `admin_commands`의 tenant/actor/action/key 저장소를 재사용하되 이름이 관리자 권한 부여를 뜻하지 않는다. fingerprint는 body와 변경 시 If-Match를 포함한다. 저장 응답에는 lease ID만 넣고 같은 요청 재시도는 **현재 lease projection**을 돌려준다. 시간이 지나거나 회수된 후 과거 Approved 응답을 재생하지 않는다. TTL/승인/이력을 재시도로 늘리지 않는다. 같은 key·다른 payload409, If-Match 누락428/잘못된 형식400/변경된 revision412다.

tenant 권한 guard를 쓰기는 배타, 읽기는 공유로 잡고 같은 transaction에서 lease/event/감사/멱등 결과를 commit한다. 기존 관리 API의 principal·membership·agent 변경과 직렬화된다. 동시 같은 key는 효과1회, 다른 key로 같은 revision 변경은 하나만 성공한다. commit/감사 실패는 전부 rollback하고 클라이언트는 같은 key로 확인한다. 쓰기 직렬화 범위는 tenant 단위이며 현재 규모에서의 정확성을 우선한다. 다중 tenant는 별개지만 같은 tenant의 대규모 처리량·N+1 bounded projection 개선/부하는 후속이다.

quota/reservation/usage interval/ledger/Credit hold·잔액, workload desired/phase, agent command, inventory scope 해제는 수정하지 않는다. 접근 회수는 GPU 작업 취소가 아니며 Credit 부족도 기존 lease TTL을 자동 늘리거나 줄이지 않는다. 제품 제출 API의 quota·Credit·시간 검사는 계속 독립이다.

## API·CLI

| API(`/api/v1/cluster-access-leases`) | 계약 |
|---|---|
| POST 기본 경로 | AccessRequest + Idempotency-Key →201 lease; 외부 operation 없음 |
| GET 기본 경로 | project_id/after_position/limit →본인 또는 admin 목록 |
| GET /{id} | 현재 상태·고정 pin·TTL·revision |
| GET /{id}/events | after_revision/limit →불변 이력 |
| POST /{id}:approve, :deny, :revoke | reason + If-Match + Idempotency-Key →200 |
| POST /{id}:renew | reason/ttl_seconds + If-Match + Idempotency-Key →200 |

limit=1..200, after=0..2^63-1이며 next_after_position/next_after_revision으로 진행한다. position은 삭제/rollback에 따른 빈틈을 허용한다. 페이지별 현재 상태는 달라질 수 있다. 최초 광의 설계의202 operation은 향후 외부 provisioning용이며 이번 transaction 내 metadata 생성은201이다. :credential/:kubeconfig는 구현하지 않았고 유효한 API가 아니다.

```bash
# JSON 파일에는 project_id/agent_id/source_id/cluster_uid/namespace_uid,
# profile, ttl_seconds, reason을 넣는다. 예제 ID로 실제 대상 신원을 추정하지 않는다.
.venv/bin/gpuctl cluster access request lease-request.json --key ACCESS_REQUEST_KEY
.venv/bin/gpuctl cluster access show LEASE
.venv/bin/gpuctl --token-file OPERATOR_TOKEN cluster access approve LEASE \
  --revision 1 --reason '관찰 범위 승인' --key APPROVE_KEY
.venv/bin/gpuctl cluster access renew LEASE \
  --revision 2 --ttl-seconds 600 --reason '재검토 요청' --key RENEW_KEY
.venv/bin/gpuctl cluster access revoke LEASE \
  --revision 3 --reason '요청 종료' --key REVOKE_KEY
.venv/bin/gpuctl cluster access list PROJECT --limit 50
.venv/bin/gpuctl cluster access events LEASE --after-revision 0
```

## 검증·요구 추적·후속 구현

| 요구/설계 수용 | 이번 검증 범위 | 남은 검증 |
|---|---|---|
| UR-01, FR-01~03/70, AR-01/10/15, AC-07 | API/CLI lifecycle·profile·pin·현재 권한 | OIDC, restricted kubeconfig·exec auth 실제 여정 |
| NFR-03/13/14, AC-03/04 | CAS/key 경합·감사 rollback·만료·권한 복원 부정·재시작 | issuer 부분 실패·실제 stream 회수/timeout SLO |
| AC-01/02/05 | 타인/타 tenant metadata 격리·privileged profile 거절·발급 없음 | Kubernetes 객체 필터·raw proxy/Secret/selector 변조 부정 |
| AC-06/08 | monotonic 권한 revision으로 재활성화 방지 | DB restore epoch·키 회전·native 모드 실제 권한 |
| UR-02, FR-07/14/15 | quota/Credit와 접근 lease 독립 | 실제 gateway+GPU 실행 동시성·물리 소비 상한 |
| SA-03/04/06, NFR-15 | port/UoW·append-only event·022 업그레이드 | 운영 부하·HA·retention·권한 위임 |

schema001~021 bytes를 보존한다. API/worker 정지→022 migrate→새 API/worker 순으로 업그레이드하며 기존11개 보존 DB를 열거나 변경하지 않는다. 기존 agent wire·SDK·고정 학습 프로그램은 바꾸지 않는다. 테스트는 별도 임시 DB와 Kubernetes fixture에서 수행하며 이번 구현을 실제 cluster 접근 성공으로 기록하지 않는다. 최종 수치와 실패 이력은 [개발 증거](development-evidence.md), 다음 세션은 [인계](status.md)에서 확인한다.

다음 연속 묶음 R-07b는 gateway 경계·제한 credential 설계/구현이다. 실제 gateway endpoint/TLS CA·issuer/키 저장/회전·OIDC audience/provider는 현재 미확인이다. 먼저 개발용 별도 issuer·current lease gate·짧은 credential·DB restore epoch·반드시 deny할 경로와 객체 sanitize를 명확히 설계하고 임시 환경에서 검증한다. 승인자/owner 권한 변동과 expiry/revoke가 반영되지 않는 cached GET이나 admin kubeconfig 복사는 발급 경로로 사용하지 않는다. 테스트 클러스터 연결은 알려진 pin을 재검증한 후 필요한 실제 자원/권한만 준비한다.

| 후속 티켓 | 구현 산출물 | 통과 기준/선행 정보 |
|---|---|---|
| R-07b1 issuer와 현재 권한 gate | credential 세대·audience·배포 epoch/키 ID, 별도 authorization port, Provisioning/Active 증거 | 원문 token DB/감사/멱등 cache 저장0; 위조/다른 audience/이전 세대/만료·권한 제거/DB 불가 전부 거절; restore 시 옛 epoch 무효화; 운영 key 저장·OIDC 값은 별도 확인 |
| R-07b2 gateway 조회 | 고정 upstream 대상과 allowlist·최소 DTO, owner/project profile의 객체 권한 | 타 project/타 owner·namespace 재생성·변조 selector/continuation·redirect/raw proxy·Secret/exec/write 거절; labels만으로 소유권 허가 금지; provider timeout 시 권한 확대0 |
| R-07b3 CLI exec·제한 kubeconfig | 현재 로그인→issuer 호출, gateway endpoint/CA/exec 설정 파일 | mode0600·기본 overwrite 거절·KUBECONFIG/current-context 불변·공유 admin token 포함0; API/CLI만으로 요청→승인→사용→만료/회수 여정; 실제 gateway TLS 정보 필요 |
| R-07b4 stream·실제 클러스터 수용 | bounded watch/log 재인증·buffer purge·최소 upstream RBAC·정리 절차 | 새 요청/연결 중 회수·권한 변경과 token/key 회전 시험; resource UID 연결과 sanitize·selector/cursor 격리; test cluster UID/CA 재확인; 회수 SLO를 실제 측정하고 quota/Credit 불변 확인 |

b1~b3의 개발용 검증과 b4의 실제 환경 수용을 구분한다. upstream은 사용자 요청 URL을 따라가거나 관리자 kubeconfig를 사용자에게 전달하지 않는다. 모든 최종 발급/접근 판정은 현재 authority와 발급 세대를 같은 일관성 경계에서 확인해야 한다. v0.27 metadata의 `approved_by`나 GET 응답만으로 그 판정을 대체하지 않는다.
