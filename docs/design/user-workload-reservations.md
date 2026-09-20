# UW-03b1 — 일반 작업의 quota·내부 Credit 예약과 회수

2026-09-20, v0.72. [제출 계약](user-workload-submissions.md)의 불변 WorkloadSpec에 현재 정책과 기존 공통 회계를 연결한다. 내부 Credit은 운영자가 배정한 사용 예산이다. **이번 상태는 AccountingReservedNotExecutable이다.** 예약 성공은 실행 허가, 클러스터 자원 확보 또는 GPU 사용 증거가 아니다.

## API와 사용 방법

`POST /api/v1/user-workloads/{id}:reserve`는 Bearer, `If-Match: "1"`, `Idempotency-Key`를 요구한다. Python client는 `reserve_user_workload(id, revision, key)`, CLI는 다음과 같다.

```sh
gpuctl user-workload reserve SUBMISSION_ID --revision 1 --key durable-reservation-key
gpuctl user-workload status SUBMISSION_ID
gpuctl user-workload cancel SUBMISSION_ID --revision 2 --reason finished-review --key durable-cancel-key
```

reserve는 요청 본문에서 정책·요율·실행 바인딩을 받지 않는다. 현재 운영자 정책과 서버의 quota/요율/예산을 다시 읽는다. 응답은 기존 요약에 `reservation_created`, `reservation_active`, nullable `reservation`을 추가한다. reservation은 workload/attempt UUID, 예약 당시 policy revision, expires_at만 담는다. 원문 argv/environment는 회계 subject·감사·요약에 복사하지 않는다. `execution_enabled=false`이며 activate/dispatch API는 없다.

`policy_revision`은 제출 당시 정책이고 `reservation.policy_revision`은 예약 당시 정책이다. v0.71 receipt에 새 필드가 없으면 reservation=null/reservation_active=false로 응답한다. 기존 Cancelled 상태의 AlreadyCancelled 오류 코드도 유지한다. 이전 멱등 키의 응답은 과거 receipt이므로 취소 후에도 Reserved receipt을 재전달할 수 있다. 현재 상태는 GET으로 확인한다. 재전달로 예약이나 30초 기한을 갱신하지 않는다. 취소·만료 후 다시 실행하려는 의도는 새 submission으로 제출한다.

## 데이터와 상태

migration043은 기존001~042를 수정하지 않는다. `user_workload_reservations`는 submission별 하나의 불변 회계 연결이며 workload/attempt는 각각 unique다. tenant/project 복합 FK, pool/current policy FK, 제출 digest·정책 digest·전체 자원·시간·adapter→가격 kind 대응·grant 기한 일치를 DB trigger로 검사한다.

`control.workloads`의 `user-reservation` coordinator와 `user-reservation-only` execution mode는 실행 가능한 coordinator로 전환할 수 없다. kind는 user-container/user-torchrun/user-lws이며 Credit 집행이 필수다. 현재 호출은 **실제 참조 UID 실행 바인딩을 만들지 않는다.** 이 회계 연결을 offline compiler binding이나 live 권한 증거로 사용하면 안 된다. 새 runtime coordinator/UID journal은 후속 구현이다.

| 시작 상태 | 이벤트 | 결과 | 예약 |
|---|---|---|---|
| AwaitingAdmission | 유효한 reserve | Reserved / revision+1 | quota 6범위·Credit 4범위 원자 보류 |
| AwaitingAdmission | cancel | Cancelled / revision+1 | 없음 |
| Reserved | cancel·만료·권한 철회·현재 정책 부적합, 미전송 증명 성공 | Cancelled / revision+1 | 정확히 한 번 반환 |
| Reserved | 같은 이벤트, 미전송 증명 실패 | ReservationUnknown / revision+1 | quota·Credit 유지 |
| Cancelled / ReservationUnknown | 새 reserve/cancel | 409 또는 stale revision 412 | 변화 없음 |

DB 상태 trigger는 허용 전이와 revision+1을 검사하며 과거 행 삭제를 금지한다. `reservation_active=true`는 Reserved/ReservationUnknown에서 예산이 보류됨을 뜻하고 GPU 점유를 의미하지 않는다. Cancelled의 cancelled_at은 회계 준비 취소 시각이다.

## 권한·원자성·요율

소유자 또는 프로젝트 manager만 reserve/cancel한다. 다른 프로젝트는 404, 같은 프로젝트 연구자의 타인 예약은 403이다. manager가 대신 예약해도 owner의 현재 principal/멤버십, 제출 이후 철회 이력, owner·팀·프로젝트 예산을 적용한다. 권한 재부여가 과거 제출의 철회를 지우지 않는다. 취소는 소유자가 비활성화되어도 현재 권한 있는 manager가 수행할 수 있다.

lock 순서는 authority→tenant Credit guard→idempotency→submission→workload→정렬 quota buckets다. 불변 revision과 현재 서버 정책을 재검증한 뒤 공통 `reserve_resources`가 가격 snapshot, quota 6범위(tenant/principal/team/project/pool/physical), Credit 계정 및 4범위(tenant/principal/team/project) hold를 한 transaction에서 만든다. 작업 link/state/receipt/audit도 같은 transaction이다. 실패하면 모두 롤백한다. 기존 batch/serving과 같은 용량·잔액을 경쟁하므로 예약을 통해 우회할 수 없다.

자원은 node 수×node별 GPU/CPU/memory이며 torchrun process 수를 다시 곱하지 않는다. 요율은 해당 adapter용 별도 kind와 당시 가격 snapshot을 사용한다. 실행 시간·cleanup margin·30초 start window를 공통 Credit 규칙으로 처리하고 UTC 월 경계 조건도 유지한다. quota/계정/어느 budget scope라도 부족하면 부분 보류하지 않는다. 정책 expires_at보다 grant start_before가 늦으면 전체 롤백한다.

## 회수·장애 복구

worker cycle에 전용 reconciler를 포함한다. Reserved만 포함하는 partial index를 사용해 완료 이력의 증가가 순회 비용으로 이어지는 것을 줄인다. 기본50, 최대200개를 position cursor로 순회하므로 앞의 유효 예약이 뒤의 철회 예약을 계속 가리지 않는다. cursor는 worker 메모리에 있고 재시작 시 처음부터 안전하게 재검사한다. 처리 실패 시 해당 행을 건너뛰지 않는다. 동시 worker/취소는 Credit/submission lock으로 직렬화한다. 프로세스가 꺼져 있으면 회수는 다음 정상 cycle까지 지연되지만 실행은 발생하지 않는다.

반환에는 전용 coordinator, generation1/Run, agent 없음, Preparing/Healthy/Held, quota/Credit Held와 outbox·usage interval·ledger·execution object·agent command·fake runtime 이력 부재가 모두 필요하다. 기존 serving reservation과 공통 SQL 증명을 사용한다. 이 증명은 중앙 시스템에서 실행이 발행되지 않았다는 증명이며 물리 GPU 반환 관측이 아니다.

증명이 실패하면 desired Cancel과 ReleaseUnknown을 기록하고 quota/Credit를 Unknown으로 보존한다. 추정 사용량, 임의 원장, 강제 환급을 생성하지 않는다. 현재 자동 Unknown 복구 API는 없다. 만료·취소 경합, 응답 유실 후 같은 키 재시도, 감사 실패 후 재시도를 검증한다.

## 검증과 후속 수용 기준

[증거 JSON](../evidence/user-reservations-2026-09-20.json)에 최종 시험·도구 결과를 기록했다. 신규39개와 기존145개의 고유184개 최신 결과가 통과했고 전체2,851개를 수집했다. 초기 실패 및 수정 후 재실행을 포함한 최신 결과 집계이며 단일184개 green 실행은 아니다. ruff/format458파일·clean mypy295소스·7wheel349자료·기존42migration/45고정자료/registry48개 보존을 확인했다. 임시 PostgreSQL과 localhost API/CLI에서 일반 container/torchrun 회계, 기존 batch/serving/Volcano 회귀를 확인한다. 실행 클러스터 접속·설치·GPU 작업은 이번 범위에 없다.

다음 UW-02b/03b2는 인증된 live 참조 해석 및 immutable revision→execution binding→생성 intent/UID journal을 구현한다. node/namespace/SA/Queue/PVC/PV/Secret UID·신선도·권한·runtime capability가 확인된 경우만 suspended 객체 생성으로 진행해야 한다. 생성/patch 응답 유실을 재조회로 대조하고, activation 직전 남은 절대 기한과 현재 권한·예산을 다시 검증한다. 전체 rank 취소/기한/물리 반환 및 정확히 한 번 정산 수용 후에만 execution_enabled를 변경한다. SDK/checkpoint/LWS 일반 compiler는 별도 capability이며 이번 예약 지원을 실행 지원으로 집계하지 않는다.
