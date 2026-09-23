# 02 — 데이터·API·상태·권한·정책·회계의 상세 계약

[시작점](README.md) · [구현 위치](03-code-map.md). 이 문서는 변경 시 지켜야 할 현재 불변 조건을 설명한다.
필드 전체는 공용 DTO·OpenAPI·SQL이 기준이다. 후속 API 제안은 [04](04-remaining-work.md)에 있다.

## 1. 식별자와 시간/수량

| 값 | 표현/의미 | 혼동하면 안 되는 값 |
| --- | --- | --- |
| tenant/project/principal/workload/attempt/group ID | UUID | Kubernetes 이름·Pod UID·같은 이름으로 재생성된 자원 |
| Kubernetes UID | cluster/namespace/node/Pod/controller의 현재 객체 신원 | 이름, IP, labels만으로 대체 불가 |
| revision | CAS용 aggregate 변경 번호 | workload generation·agent seq·registry generation |
| workload generation | 실행 의도 변경 번호 | 관측 도착 횟수 |
| epoch/boot/session | 복원·재기동·source session의 구분 | TTL 갱신만으로 같은 신뢰를 유지하지 않음 |
| UTC timestamp | timezone-aware, DB는 timestamptz | 로컬 timezone 없는 문자열 |
| duration | 정수 milliseconds | float 초 누적 |
| GPU / CPU / memory | GPU unit / millicore / byte | GPU 사용률·CPU 코어 float·문자열 GiB를 원장에 그대로 저장 |
| 내부 Credit | 정수 microcredit, 1 Credit = 1,000,000 microcredits | 실제 통화·외부 결제 |

수량 정수 검사에서 `bool`은 허용하지 않는다. Python에서는 bool이 int subclass이므로 `type(v) is int`와
공용 strict DTO를 활용한다. 사용량·금액의 미확인을 0으로 저장하지 않는다.

## 2. 현재 데이터 묶음

아래는 전체 테이블 DDL의 대체물이 아닌 관계 지도다. [08 migration 목록](08-baseline-index.md)에서
정확한 파일을 찾아 최초 생성뿐 아니라 후속 ALTER/trigger까지 읽는다.

| 묶음 | 핵심 데이터 | 쓰기/읽기 연결 |
| --- | --- | --- |
| Identity | tenants, principals, projects, teams, memberships, external_identities | tenant/principal 현재 상태·project role·billing team·OIDC 매핑 |
| 실행 공통 | workloads, attempts, operations, idempotency, outbox, audit | 공개 사용자 의도와 실행/회계 결과 연결 |
| 정책 | pools, quota_buckets, reservations, reservation_buckets, grants | 6scope 자원 cap·실행시간·원자 예약 |
| 회계 | usage_intervals, ledger, credit 관련 tables | 관측 구간→UTC 월 분할 원장→가격 snapshot→Credit postings/hold |
| Agent | agents, agent_commands, agent_observations | 승인 runtime/route·내구 명령·연속 ACK·관측 중복 방지 |
| 일반 사용자 작업 | user_workload 정책/submission/reservation/execution tables | 원본 spec와 별도 회계 workload/attempt 매핑 |
| 학습/보고 | user_training_pins, user training/report/checkpoint tables | 양 rank·config/UID 신원·진척·종료 watermark·복원 계보 |
| 추론 | serving_deployments, serving_groups, serving_commands, serving_group_events | 배포 의도·한 그룹 실행·한 번 발행된 명령·UID graph |
| 사용자 추론 승인 | user_serving_intents, user_serving_routes, user_serving_starts, placement tables | 사용자 spec와 운영자 승인·사용자 start 분리 |
| 추론 호출 | serving_backends, serving_invocations, serving_invocation_slots, serving_invocation_terminations | 한 번 호출·불확실 결과·독립 종료 검토 |
| 추론 회계 | serving_meter_sources, serving_usage_reports, serving_settlements, serving_release_evidence, serving_settlement_decisions | source 서명·누적 보고·최신 challenge·독립 승인 |
| allocation authority | allocation_authority_sources/registrations/sessions/snapshots/conflicts | 서명 raw·current session head·ACK/Gap/Conflict와 사용 후보 입력; 물리 반환·회계 권한은 아님 |
| release authority | release_authority_sources/registrations/sessions/facts/conflicts, serving_release_candidate_provenance | 독립 fence/deadline/physical-release raw와 current head·불변 review 후보; 자체로 반환/정산 권한 없음 |
| 접근 | access lease/credential, reader provider, cluster session, execution_objects | 대상 attempt/UID·audience·만료·회수·restricted gateway |
| 노드 관측 | observation source/session/receipt/review/archive 계열 | 출처·원문·hash·연속 head·보존·조사·철회 |

테이블명을 추측해 SQL을 쓰지 않는다. ‘묶음’으로 적은 부분의 정확한 이름은 migration 인덱스를 사용한다.
공개 사용자 submission ID, 내부 workload ID, attempt ID, LWS group ID는 각각 별도다.
한 ID로 모든 행을 찾는 우회 SQL을 만들지 말고 repository의 연결을 이용한다.

schema060 release candidate는 최신 pinned usage provenance의 current NRI source와 current allocation
head를 다시 대조하고 capability별 여섯 source를 조립한 검토 입력이다. attest만으로 reservation/Credit/
quota를 풀지 않으며 decide의 독립 reviewer와 현재성 재검사를 통과한 경우에만 기존 settlement UoW가
해제한다. `serving_release_candidate_provenance`를 직접 수정하거나 별도 release SQL로 우회하지 않는다.

schema061 private authority transport는 source를 등록 tenant/project custody에 고정한다. 관리 API의
등록·회전·철회는 현재 admin/project 권한, If-Match, idempotency와 audit를 같은 transaction에서 요구한다.
source ingest/session/receipt API는 별도 opaque credential의 현재 token hash와 철회를 매 요청 재검사한다.
pilot `postgres-current-head-v1` 설정만 서버 provider를 기존 metering UoW에 주입하며 request body나 source가
profile을 선택할 수 없다. source ACK/receipt는 계속 accounting/release/settlement/execution 권한이 아니다.
GPU0 allocation은 빈 device 목록을 사용하고 가짜 GPU UUID를 만들지 않는다.

v0.185 authority acceptance receipt는 schema나 회계 상태가 아니다. exact 두 node의 allocation2와
release6 source가 기존 outbox raw/ACK를 central current head에 대조하고 keyless reopen 뒤 delivery0을
확인했다는 transport evidence다. source ID/epoch/principal과 local directory/registration/token custody는
서로 달라야 한다. receipt가 있어도 `accounting_eligible`, `release_verified`, `settlement_authorized`,
`physical_gpu_release_claimed`는 false이며, user LWS의 실제 group/attempt/rank·usage candidate·현재 reviewer
결정을 별도로 통과하기 전 Unknown/Credit/slot을 해제하지 않는다.

## 3. 현재 상태 모델

### 공통 실행

현재 workload desired는 Run/Cancel이다. 초기 설계에 있는 Suspend 등 전체 장래 상태를 현재 입력에
추가하지 않는다. attempt phase는 Queued/Preparing/Running/Stopping/Finished, outcome은 실행 결과,
health와 release_state는 독립 축이다. 정확한 허용 값/전이는 migration과 repository를 확인한다.

`ReleaseUnknown`은 자원이 없다는 뜻이 아니다. `Finished`라는 문자열만 보고 quota나 hold를 해제하면 안 된다.
실행 결과, 산출물/checkpoint 완전성, 물리 반환, 원장 정산을 분리한다.

### 사용자 submission

현재 stored state에는 AwaitingAdmission/Reserved/ReservationUnknown/ExecutionRequested/Cancelled가 있다.
ExecutionRequested는 실행 연결이 생성되었다는 의미이며, 실제 실행 상태는 내부 workload/attempt의 관측과 함께 조회한다.
취소 요청과 실제 정산 완료를 동일 이벤트로 처리하지 않는다.

### ServingDeployment와 Group

| Deployment | 일반적인 Group 대응 | 해석 |
| --- | --- | --- |
| Draft | 없음 | 사용자 의도만 보존 |
| Reserved | 없음 | 아직 미전송인 예약이 있음 |
| ExecutionPending | Pending | immutable binding/manifest와 Create 의도 준비 |
| Submitted | Submitted | 생성 결과/UID를 확인한 실행 그룹 |
| Stopping | Stopping 등 | 중지 의도, 외부 반환은 별도 |
| ExecutionUnknown | Unknown 또는 ApiAbsent 등 | 생성/삭제/반환 중 미확정 상태 |
| Stopped | 미전송 Stopped 또는 검증 후 Settled | 같은 표시라도 실행 전 반환과 실행 후 검증 정산은 구분 |

Group의 전체 현재 값: Pending, CreateIssued, Submitted, Stopping, Unknown, ApiAbsent, Stopped, Settled.
Serving command: Create/Delete, state Ready/Issued/Done/Unknown/Cancelled. `Issued`를 내구화한 뒤 외부 I/O를 한다.
응답이 유실되었다고 Create를 다시 보내지 않는다. 다른 UID로 존재하는 같은 이름 객체를 삭제하지 않는다.

`ApiAbsent`는 API 객체의 부재만 뜻한다. 독립 반환 검증 뒤만 `Settled`이며 settlement 승인 행 없이 이 상태로
변경하는 것을 DB trigger도 막는다. Settled group을 뒤늦은 worker가 다시 Unknown으로 바꿀 수 없다.

### 호출과 drain

- invocation state: Issued / Succeeded / Unknown / Withheld.
- slot은 group별 unresolved 요청 제한이다. 성공 또는 인정된 독립 termination 없이 삭제하지 않는다.
- response를 받았어도 현재 권한/UID가 바뀌면 Withheld이며 사용자에게 결과를 돌려주지 않는다.
- drain은 `user_serving_drains`에 한 번 기록한다. deadline은 group deadline 이내, grace는 정수0..30초다.
- Draining/DeadlineElapsed/Stopping/ApiAbsent/Stopped 등 drain 조회 값은 현재 배포/요청을 조합한 view다.
  이 문자열을 새 DB enum으로 착각하지 않는다.

## 4. 권한과 인증

- tenant를 요청 JSON으로 선택하게 하지 않는다. 인증 문맥에서 결정한다.
- 현재 코드의 project role은 researcher/manager, policy_admin은 별도 principal 속성이다.
  이미 구현된 `Identity.authorize`와 service의 owner/admin 규칙을 사용한다.
- 타 프로젝트 자원은 존재 유출을 줄이기 위해 404가 사용될 수 있다. 시험 기대값을 무조건403으로 바꾸지 않는다.
- replay에도 현재 인증/권한·source 철회 검사가 먼저 적용되는 경로를 유지한다.
- OIDC는 명시된 `(issuer, subject)`→기존 tenant/principal 매핑이다. email·IdP group/admin claim으로 권한을 자동 생성하지 않는다.
- 사용자 JWT, agent credential, SDK report credential, node observer source, gateway credential은 서로 대체할 수 없다.
- 기존 관리 kubeconfig는 bootstrap/조사 도구의 자격이다. 사용자 발급물은 제한 gateway·단기 exec credential 경로다.
- 관측자 registration은 누가 서명했는지를 검증할 근거이지, 그 사람이 물리 반환을 실제 확인했다는 자동 보증이 아니다.

정산 분리: workload submitter, source 등록 관리자, usage source owner, release source owner,
challenge requester, reviewer의 관계를 기존 service/DB trigger대로 검사한다. 두 source는 소유자와 키가 달라야 한다.
최종 승인자는 requester·submitter·두 source owner와 달라야 한다. 현재 source/owner/requester 비활성화를 다시 검사한다.

## 5. 원자성·잠금·외부 I/O

`PgUnitOfWork`는 명시적 `commit()`만 commit한다. 읽기 또는 중간 종료 시 rollback이 기본이다.
현재 local lock timeout2초, statement timeout5초, pool connect timeout3초다. 임의로 늘려 lock 문제를 덮지 않는다.
`Database.run`은 deadlock/serialization failure만 제한 재시도한다. 외부 Create/invoke를 callback 재시도에 넣지 않는다.

수정할 service의 기존 lock 순서를 먼저 읽는다. 특히 Credit 경로는 tenant guard 이후 aggregate와 workload,
정렬된 reservation/quota bucket을 잡는 순서를 따른다. 신원 guard를 포함한 여러 service의 순서를 거꾸로 만들지 않는다.
모든 기능에 단일 추상 lock 순서를 강제로 덮는 변경 대신 실제 lock graph와 경쟁 시험을 작성한다.

외부 현재 신원 조회가 필요한 권장 패턴:

1. 짧은 UoW에서 인증·권한·의도·revision·고정 context를 읽는다.
2. UoW를 닫는다. 승인된 transport로 제한 시간/크기의 외부 조회를 한다.
3. 새 UoW에서 현재 actor/owner/승인자·revision·기한·context/event position을 다시 검사한다.
4. 모든 예약·group·journal·감사·멱등 응답을 함께 저장하고 commit한다.
5. 외부 효과가 필요한 worker는 발행 의도를 먼저 commit하고 효과를 한 번 요청한 뒤 결과를 별도 저장한다.

감사 저장 실패도 mutation 실패다. 실패 시 ledger만 남거나 hold만 해제되면 안 된다.
새 로직은 application에서 조정하고 repository 내부의 몰래 commit을 추가하지 않는다.

## 6. quota와 시간 예산

quota scope는 tenant/principal/team/project/pool/physical의 여섯 묶음이다. 하나라도 필수 정책이 없으면 승인하지 않는다.
공유 physical bucket이 같은 실제 GPU의 여러 논리 pool 중복 예약을 막는다. cap을 서로 더해 가상 용량을 만들지 않는다.
Credit budget은 tenant/principal/team/project의 예산과 지갑/기간 잔액을 별도로 검사한다.

preflight와 quote는 예약이 아니다. 실제 admission은 `reserve_resources`의 quota+Credit 원자 처리를 통과해야 한다.
상한 초과 요청과 순간적으로 자원이 부족한 경우는 오류/대기 이유가 다르므로 기존 Problem code를 유지한다.

시간 계산은 자원별 청구량과 다르다. 병렬 rank가 같은4초 실행했다면 사용자 경과 예산은 구간 합집합으로4초이고,
GPU2개 자원시간은8 GPU-seconds다. 전체 사용시간·복원 잔여 예산은 이 구분을 유지한다.
확실한 초과 사용량을 max duration으로 잘라 Credit 차감을 줄이지 않는다. 실제 기한 집행/fence는 별도 검증한다.

## 7. 회계와 내부 Credit 수식

닫힌 할당 구간마다 다음을 계산한다. 모든 계산은 정수/분수이고 UTC 월 경계로 분할한다.

```text
elapsed_ms = floor((ended_at - started_at) / 1ms)
gpu_ms = gpu_units * elapsed_ms
cpu_millicore_ms = cpu_millicores * elapsed_ms
memory_byte_ms = memory_bytes * elapsed_ms
cost_exact(meter) = resource_ms * price_microcredits / (basis_quantity * basis_ms)
```

원장은 `(interval_id, segment_start)` 등의 고유 키로 중복을 막는다.
가격 계산은 `Fraction`과 기존 누적 rounding group을 사용한다. 각 보고마다 임의 반올림해 청구하지 않는다.
최종 delta는 `ceil(cumulative_exact) - already_posted`이며, 적용하는 account/period/가격 snapshot 묶음은 기존 Credit 코드 기준이다.
누락 단가를 무료로 처리하지 않는다. 무료 meter도 명시적0단가가 필요하다.

open allocation은 잠정량이다. end가 확인된 구간만 원장에 반영한다. 이미 닫힌 구간을 reopen하거나 종료 시각을
바꾸지 못한다. 수정은 기존 Credit correction/독립 증거 검토 절차로 남기고 원본을 UPDATE/DELETE하지 않는다.

hold의 Unknown은 미확정 노출을 보존한다. 단순 TTL·새 월·노드 NotReady·API404로 해제하지 않는다.
기존 tenant의 불확실한 Credit 노출은 다음 admission을 막을 수 있다. 이를 불편하다는 이유로 우회하면 안 된다.
실제 반환을 입증하거나 승인된 조사/정정 절차를 완료해야 한다.

v0.93 시험 가격 예: GPU-ms당1μC, CPU-millicore-ms당1/1000μC,
메모리256MiB-second당1μC. 두 rank가 각4초 실행하면 CPU375m/512MiB/GPU0은3,016μC,
CPU250m/256MiB/GPU1은10,008μC다. 이는 시험 단가이며 운영 가격이 아니다.

## 8. 사용자 추론 사용량/반환 계약

기존 API family를 재사용한다. user-serving ID라도 metering은 `/serving-deployments/{id}` 아래다.
wire는 `serving-node-journal-v1`, usage/release 서명 domain은 서로 다르다.

| usage 필드 | 규칙 |
| --- | --- |
| schema_version, kind | 정수1, `serving-usage` |
| group_id/source_id/source_revision | 현재 group과 등록된 활성 usage source |
| sequence/previous_hash | 1부터 연속, 첫 hash는0 64개, 이후 직전 body digest |
| context_hash | group/workload/attempt/LWS UID·binding·manifest hash를 묶음 |
| observed_at | UTC, source 생성 이후·서버 now+1초 이내·역행 금지 |
| ranks | 누적1~2개, rank0/1·node UID·Pod UID·containerd ID·정수 자원·start/end |

자원량은 immutable admitted plan과 compiler의 양 rank requests/limits에 맞아야 한다.
시작은 grant/Create 발행 이후다. 최초 수용한 rank identity/resource/start는 바꾸지 않고,
새 snapshot에서 이전 rank를 빠뜨리지 않는다. open 뒤 closed end는 이전 긍정 관측보다 이르면 안 된다.
전체 관측 graph에 세 번째 Pod가 있으면 기존 2-Pod 계약으로 보고/정산하지 않는다.

정산 순서:

1. stop→Create/Delete Done→group ApiAbsent, workload Cancel/ReleaseUnknown.
2. 전체2rank의 닫힌 usage 보고와 현재 전체 graph를 대조한다.
3. 독립 관리자가 현재 deployment revision으로10분 challenge를 연다.
4. release source가 challenge hash와 cluster/namespace/LWS, 각 rank/node/Pod/container,
   동일 ended/released 시각·journal epoch/sequence/hash·새 확인 시각에 서명한다.
5. allocation/process absence, future launch fenced, all allocations enumerated가 실제 독립 확인에 근거해야 한다.
6. evidence 첨부는 반환 승인이 아니다. 별도 reviewer가 현재 source/requester·만료·최신 report snapshot·자원량을 재검사한다.
7. 승인 transaction에서 공통 원장 대조→Credit sync→quota/hold 반환→attempt/group/배포 종료·감사/승인 이력을 함께 commit한다.

서명된 true만으로 물리 진실을 독립 검증했다고 주장하지 않는다. raw 보존·출처 capability·fence의 실제 효과를
P1에서 입증해야 한다. 기존 중앙 서명 계약과 새 live source adapter 사이의 연결 설계를 명시적으로 작성한다.

## 9. API 호출 규약과 주요 경로

전체 목록은 [08](08-baseline-index.md), 요청/응답 schema는 `api/openapi.json`이다.
변경 요청은 해당 transport가 요구하는 `Idempotency-Key`와 인용부호가 있는 `If-Match: "REV"`를 사용한다.
revision0이 필요한 등록과 aggregate의 현재 revision이 필요한 동작을 혼동하지 않는다.
동일 key/동일 fingerprint는 replay, 동일 key/다른 내용은 conflict다.

| 작업 | 현재 경로 |
| --- | --- |
| 사용자 정책 조회/게시 | GET/PUT `/api/v1/user-workload-policies` |
| 일반 작업 생성/목록/상태 | POST/GET `/api/v1/user-workloads`, GET `/{identity}` |
| 계획/예약/실행/취소/복원 | POST `/{identity}:preflight`, `:reserve`, `:start`, `:cancel`, `:restore` |
| 보고/checkpoint | GET `/{identity}/progress`, `/{identity}/checkpoints` |
| 사용자 추론 생성 | POST `/api/v1/user-serving-deployments` |
| 사용자 추론 reserve/prepare/start/drain | POST `/{deployment_id}:reserve`, `:prepare`, `:start`, `:drain` |
| placement/route/backend | `/user-serving-deployments/{deployment_id}/placements`, `/route`, `/backend` 계열 |
| 사용자 호출/내역 | POST `/user-serving-deployments/{deployment_id}/invoke`, GET `/invocations/{invocation_id}` |
| 공통 추론 조회/중지/정산 | `/serving-deployments/{deployment_id}` 계열; 정확한 stop 경로는 OpenAPI 참조 |
| Credit 관리 | `/api/v1/credit/rates`, `/rate-bindings/{project_id}/{kind}`, `/grants`, `/budgets/{scope}/{target_id}` |
| 제한 cluster 접근 | `/api/v1/cluster-access-leases`의 승인·session·gateway·credential·회수 계열 |

사용량 upload If-Match는 직전 sequence, source revoke는 source revision, placement 변경은 generation,
settlement 요청은 deployment revision, evidence/decide는 settlement revision이다.
request_id·target ID가 바뀌는 동작은 같은 key를 무작정 재사용하지 않는다.

## 10. 오류·복구·migration

| 상황 | 올바른 처리 |
| --- | --- |
| 잘못된 입력·미지원 capability | 해당 4xx와 명확한 code, 조용한 축소 실행 금지 |
| 현재 권한/신원/참조 불일치 | 실행/결과 노출 차단, 이미 발행된 실행은 내구 stop/reconcile |
| Create/호출 응답 유실 | journal 유지, 조회/조사, 무조건 재전송 금지 |
| 부분/늦은 관측 | sequence·중복·gap 규칙 적용, 원본 보존, 반환 추정 금지 |
| source 또는 DB 복원 | epoch/head·권한·외부 fence 대조, 과거 자격/실행 자동 부활 금지 |
| 감사/원장/후속 SQL 실패 | 동일 transaction rollback, retry할 외부 효과와 구분 |
| 신규 schema 필요 | 현재 마지막 번호 확인 후 새 SQL 추가, 기존 checksum 수정 금지 |

기존001..053을 수정하거나 보존된35DB에 새 migration을 적용하지 않는다.
새 schema054가 반드시 필요한 것은 아니다. 테이블/제약 변경이 없다면 version 숫자를 올리기 위한 SQL을 만들지 않는다.
업그레이드 시험은 새 임시 DB에 이전 schema와 의미 있는 기존 데이터를 만든 뒤 수행한다.
모든 구버전 프로세스와 신버전 schema의 동시 실행을 자동 지원한다고 가정하지 않는다.
