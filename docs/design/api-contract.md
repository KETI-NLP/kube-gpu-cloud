# API·CLI 계약

2026-09-16 / v0.3 구현 착수. 실행 가능한 부분의 계약은 [생성 OpenAPI](../../api/openapi.json), 범위 차이는 [구현 계약](implementation-contract.md)과 [개발 증거](development-evidence.md)에 있다. 아래 표는 전체 목표 API이며 모두 구현됐다는 뜻은 아니다. [ADR-002](../adr/002-python-api-and-durable-queue.md)에서 07 문서의 OpenAPI 원본 위치 충돌을 해소했다.

## 공통 wire 규칙

HTTPS JSON `/api/v1`. agent는 `/agent/v1`, 실행 보고는 agent 내부의 `/report/v1`로 audience·rate limit·schema를 분리한다. timestamp는 RFC3339 UTC, duration은 `_ms`, CPU는 millicores, memory는 bytes. UUID는 opaque string. missing과 null을 구분하며 ETA null은 0초가 아니다. 입력 unknown field는 422, 출력 additive field는 client가 무시하고 unknown enum은 `Unknown(raw)`로 보존한다. secret 원문을 요청 로그/응답/감사에 넣지 않는다.

사용자 업무 변경 요청은 `Idempotency-Key` 필수(없으면 400). agent/report는 command ID·producer/sequence의 고유키로 중복을 처리한다. credential 교환은 아래 UR-01 예외를 따른다. canonical JSON hash에 route/action·인증 principal·project 범위를 묶는다. 같은 key/같은 입력은 같은 operation/resource를 반환하고 다른 입력은 409 `IdempotencyConflict`. 업무 권한을 **재검사한 뒤** 기존 응답을 반환해 철회된 권한이 응답 cache로 우회하지 않게 한다. workload 보존 기간에는 key tombstone을 유지한다. 기타 key의 retention은 운영 정책으로 고정하고 만료 의미를 capabilities로 공지한다.

기존 자원 변경은 `If-Match: "revision"` 필수(누락 428, 불일치 412). 생성은 201(동기 관리 자원) 또는 202(비동기 workload/command), GET 200, 내부 보고의 내구 저장은 200/202+ack cursor다. `202`는 완료가 아니다. operation URL은 Location 헤더에도 반환한다. 401 미인증, 403 권한, 404 타 프로젝트 자원 비노출, 409 상태/소유 충돌, 422 정책/능력/입력 불가, 429 제한+Retry-After, 503 의존 불가를 사용한다. 일시 quota 부족은 valid workload를 Queued로 두고 reason을 표시하며 허용 cap을 영구 초과한 명세는 422다.

오류 예:

```json
{"error":{"code":"PolicyDenied","reason":"NodePoolNotAllowed","message":"허용된 자원풀을 선택하세요.","field_errors":[{"path":"resources.pool_id","code":"not_allowed"}],"correlation_id":"opaque-id","retryable":false,"policy_revision":7}}
```

목록은 `limit`(기본 50, 상한 200: API 설계값), opaque 서명 cursor, 안정된 `(created_at,id)` 정렬. cursor는 tenant/filter/sort에 결합하고 만료/변조는 400. 현재 권한을 페이지마다 재검사한다. 응답은 `{items,next_cursor,observed_at}`. SSE는 선택 `/events:stream`, event ID cursor와 at-least-once; Last-Event-ID로 재접속, 보존 밖 cursor는 410→snapshot 재조회. polling만으로 모든 운영이 가능하다. 이벤트는 aggregate revision을 포함하며 전역 인과 순서를 약속하지 않는다. 느린 client는 제한된 buffer 후 disconnect+cursor 복구한다.

## 사용자 API와 CLI 대응

표에서 `P`는 project 객체 권한, `A`는 플랫폼 정책 관리, `O`는 위임 운영이다. POST/PATCH는 공통 멱등·동시 수정 규칙을 적용한다. 첫 구현 범위 외 endpoint는 아래 단계에서 추가하며 미구현 기능은 capability=false로 노출한다.

| Method / 경로 | 입력 → 출력 | 권한 / 단계 | CLI 계약 |
|---|---|---|---|
| GET /me, /capabilities | 신원 → effective roles, limits, runtime support/version/evidence | 인증 / M1 | auth whoami; capabilities |
| POST /bootstrap:claim | nonce, issuer/subject → admin binding | 1회 bootstrap / M3 | admin bootstrap |
| GET/POST /projects | filter 또는 name/billing_team → Project | 조회 범위/A / M1 | project list/create |
| GET/POST /teams; GET/POST /memberships | principal/team/validity → binding | 위임 관리 / M3 | team; membership |
| GET/POST /role-bindings; PATCH /role-bindings/{id} | role/scope/expiry, revision → binding | 위임 상한 내 / M1~3 | role grant/revoke |
| GET /resource-pools, /clusters, /nodes | scope → 허용 자원/last_seen/Unknown | P/O / M1~3 | pool list; cluster status |
| GET/POST /policies; PATCH /policies/{id} | limits/apply_scope/revision → 새 PolicyRevision+operation | A / M1~3 | policy show/apply |
| GET/POST /templates; GET /templates/{id}/versions | version/digest/input schema → TemplateVersion | P/A / M1~3 | template list/show/create |
| POST /workloads:validate | WorkloadSubmit → effective spec/policy/warnings/reasons | P.submit / M1 | workload validate |
| POST /workloads | WorkloadSubmit → Accepted envelope | P.submit + asset.use / M1 | workload submit |
| GET /workloads; GET /workloads/{id} | filter/id → WorkloadView | P.view / M1 | workload list/status |
| GET /workloads/{id}/attempts, /events | cursor → rank/phase/reason/evidence | P.view / M1~2 | workload attempts/events |
| GET /workloads/{id}/logs | attempt/rank/cursor/byte_limit → chunk+cursor | P.logs / M3 | workload logs |
| POST /workloads/{id}:cancel | reason/checkpoint_mode → Operation | own.cancel/P.cancel_any / M1 | workload cancel |
| POST /workloads/{id}:resume | checkpoint_id → Operation/new attempt | P.submit + asset.use / M2 | workload resume |
| POST /workloads/{id}:clone | allowed overrides → new Workload | P.submit / M3 | workload clone |
| GET /operations/{id} | id → status/result/reason/target_generation | 대상 객체 권한 / M1 | operation wait/show |
| GET /usage; GET /budgets | scope/period/resource → settled/provisional/reserved | scope.usage / M1, budgets M6 | usage; budget show |
| POST /usage-adjustments | entry/reason/evidence/amount → adjustment operation | accounting.adjust / M6 | usage adjust |
| GET /audit-events | cursor/filters → redacted events | audit.read / M3 | audit list |
| GET/POST /subscriptions | events/channel/settings → Subscription | self / M3 | notification subscribe |
| GET /artifacts; POST /artifacts:authorize-access | reference/purpose → short-lived scoped access | asset.read/use / M3 | artifact list/download |
| GET/POST /deployments; PATCH /deployments/{id} | ServingSpec/revision → Operation | P.serve/O / M4 | service create/update/status |
| POST /deployments/{id}:stop | drain deadline/reason → Operation | P.serve/O / M4 | service stop |
| POST /nodes/{id}:drain, :validate-return | reason → Operation | O / M3 | node drain/return |
| GET /diagnostics; POST /reconciliations | target → checks/findings/operation | O / M3 | doctor; reconcile |

운영/복구 CLI의 설치 preflight는 로컬 파일/도구 검사도 수행할 수 있지만 런타임 업무 권한 변경은 DB 직접 접근 없이 API를 사용한다. secret 전달은 환경 출력 대신 안전한 파일/secret 참조를 사용한다. CLI는 `--output json`, 비대화형 사용, `--wait`, 안정된 exit code(0 성공, 2 입력, 3 인증/권한, 4 conflict, 5 서버/네트워크, 6 timeout)를 제공한다. wait timeout은 작업 취소가 아니다.

## 첫 제출과 조회의 필수 schema

다음은 검토용 예시이며 GPU 수·시간은 사용자 환경의 실제 기본값이 아니다. ID는 예시 UUID로 치환해 구현 fixture를 만든다.

```json
{
  "project_id":"11111111-1111-4111-8111-111111111111",
  "kind":"training",
  "template":{"id":"22222222-2222-4222-8222-222222222222","version":1},
  "resources":{"pool_id":"33333333-3333-4333-8333-333333333333","nodes":2,"gpu_per_node":1,"cpu_millicores_per_node":4000,"memory_bytes_per_node":8589934592,"sharing":"exclusive"},
  "limits":{"max_allocated_ms":600000},
  "inputs":{"dataset_version_id":"44444444-4444-4444-8444-444444444444"},
  "parameters":{"epochs":2},
  "reporting":{"schema_version":"1","required":true},
  "preemption":{"mode":"cooperative","checkpoint_required":true}
}
```

제출 schema는 nodes/gpu 양의 정수, limits 양수, template 허용 parameter만 받는다. pool/model/VRAM/topology, image digest, dataset/credential 접근, report/checkpoint capability, namespace quota를 검사한다. 이미지/명령 선택은 승인 template의 제한 안에서만 허용한다. backend 특화 옵션은 이름·버전 있는 whitelist schema로 받고 raw YAML 전달은 거절한다.

Accepted: `{operation_id,workload_id,revision,links:{operation,workload},execution_mode:"fake|kubernetes"}`. WorkloadView는 desired/generation/phase/outcome/health/release_state/artifact_state/settlement, applied_policy_revision, wait_reason, active_attempt, last_observed_at, reporting(heartbeat_at,progress_at,eta_ms|null,unknown_reason), time(consumed_ms,remaining_ms,overrun_ms), resources(reserved,allocated,released), usage(settled,provisional,unit)를 포함한다. 개인/팀/프로젝트 cap과 물리 가용량은 다른 필드다.

## agent·report 경계

| API | 인증·입력 | 응답/규칙 |
|---|---|---|
| POST /agent/v1/registrations:redeem | 만료 1회 enrollment + cluster identity | 회전 가능한 agent credential 참조; cluster ID 임의 변경 금지 |
| GET /agent/v1/commands?cursor= | agent cluster scope | command batch+cursor; poll ACK가 외부 효과 성공 의미 아님 |
| POST /agent/v1/commands/{id}:ack | command_id/epoch/generation/result | Applied/Stale/Retry/Conflict, 관측 UID. 중복 ACK 멱등 |
| POST /agent/v1/admissions:request | attempt/gen/resource hash/Kueue UID | grant 또는 Pending/Denied + reason; DB 승인 후 반환 |
| POST /agent/v1/observations | execution_uid/epoch/boot/seq/events | durable_ack_seq; unique 검증. batch 일부 실패는 항목별 ack |
| POST /agent/v1/snapshots | schema/version/full watermark | 실제 객체/할당 summary; 이전 tombstone도 비교 |
| POST /report/v1/progress | attempt-scoped audience credential + rank/seq/phase/unit | accepted/duplicate/stale, server_received_at |
| POST /report/v1/checkpoints:complete | checkpoint request ID/manifest digest/rank set | 검증 대기 receipt; 완료 보고만으로 Complete 아님 |

report 토큰으로 user API/다른 attempt 보고/agent command를 호출할 수 없다. SDK timeout 재전송은 같은 seq/payload를 쓴다. observation/report ack는 내구 저장 후만 보낸다. 로컬 spool 용량 상한과 핵심 기록 우선순위는 [reporting](reporting.md)에 정의한다.

## UR-01 추가 계약

사용자별 클러스터 접근은 [cluster-access.md](cluster-access.md)의 AccessLease API/CLI를 같은 `/api/v1` 계약에 추가한다. lease request/approve/renew/revoke는 operation+멱등키+ETag를 따르고, credential 교환은 raw token을 idempotency cache/로그에 저장하지 않는 별도 보안 응답이다. kubeconfig 다운로드는 인증 방법만 포함하며 실제 권한은 gateway/RBAC가 강제한다. 제품 작업 제출 API를 raw Kubernetes create로 우회하지 않는다.

## v0.96 scope provisioning 추가 계약

현재 운영자 전용 `/api/v1/projects/{project_id}/serving-scopes`는 list/get, `/{scope_id}/plan`,
`/{scope_id}:apply|:reconcile|:delete`, `/{scope_id}/events`를 제공한다. plan은 임의 Kubernetes YAML이 아니라
고정 [scope 계약](serving-scope-provisioning.md)을 받고 생성 자원/권한/참조/TTL/cleanup과 exact path/hash를
반환한다. apply/reconcile/delete는 `If-Match`와 멱등키로 내구 command만 만들며 API process가 Kubernetes
관리자 자격을 갖지 않는다. worker의 Ready는 전 객체 UID/owner/spec 대조 완료이고 Absent는 UID-precondition
delete 뒤 exact GET 확인이다. 이는 workload allocation/release/정산 operation이 아니다.

## v0.2 operation/ACK 명확화

submit의 202는 DB commit, submit operation Succeeded는 해당 generation이 local Execution에 지속되고 Applied ACK가 수신됐다는 의미다. Received ACK/command cursor만으로 완료하지 않는다. 실행 phase/outcome은 별도 관측이며, 먼저 적용된 취소 때문에 제출이 무효화되면 submit operation은 Superseded다. 자세한 cancel/미할당 종료 조건은 [transaction 계약](transaction-contract.md)을 따른다. UR-01 credential 교환은 매 요청 신원/lease를 검사해 새 단기 token을 반환하며 Idempotency-Key 필수 규칙의 예외다. token을 idempotency response cache에 저장하지 않는다.

## 첫 개발 슬라이스의 명시적 범위

local-only 인증, me/capabilities/projects, workloads:validate·submit·list·get·cancel, operation get, usage get을 구현했다. 입력은 고정 fake template/pool과 제한된 parameters이며 dataset/secret/실제 실행은 미지원이다. 보고·checkpoint 필수 요청을 거절한다. 조회 응답은 첫 슬라이스의 typed DTO를 사용하며 전체 목표의 ETA/time/reservation/자산 필드는 아직 제공하지 않는다. CLI의 실제 명령은 [제품 README](../../README.md)를 따른다. 미구현 API를 성공하는 빈 응답으로 대체하지 않는다. 취소의 동일 key 재시도와 If-Match 순서는 구현 계약 §3을 따른다.

## v0.17 구현 참조

보고자 등록·보고 ACK·진행률/이력 API의 현재 구현과 제한은 [v0.17 계약](group-recovery-reporting-contract.md)을 따른다. 기존 미래 설계를 모두 구현한 것으로 표시하지 않는다.
