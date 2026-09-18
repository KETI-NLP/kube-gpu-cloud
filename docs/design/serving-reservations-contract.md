# 추론 예약·공통 Credit 회계 경계 — v0.40

2026-09-18. R-04c2a를 구현했다. [초안 계약](serving-drafts-contract.md)과 [실제 추론 시험](inference-trial-contract.md)의 후속이다. **내부 예약은 quota·Credit을 실제 DB transaction으로 보류하지만 클러스터에 실행 권한을 전달하지 않는다.** 공개 reserve/activate API, serving runtime adapter, 실제 모델 요청은 아직 없다. `serving=false`를 유지한다. 이 문서의 예약 검증은 모두 새 임시 PostgreSQL에서 수행하며 기존 운영/시험 DB를 업그레이드하지 않는다.

## 왜 기존 회계를 재사용하는가

`reservation`, `grant`, `CreditSnapshot`, `CreditHold`, 사용량 원장은 기존 workload/attempt를 회계 주체로 참조한다. 추론에 별도 잔액·원장을 만들면 학습과 추론이 같은 예산을 각각 통과할 수 있다. 따라서 배포와 회계 주체 사이에 불변 `serving_reservations` 연결을 둔다. 배포 UUID를 workload UUID로 가장하지 않는다.

공통 `application.admission.reserve_resources`는 가격 snapshot → quota 예약/grant → Credit hold → attempt Held를 수행한다. 정책/가격 계산은 기존 port를 재사용한다. 트랜잭션과 권한은 각 coordinator가 소유하며 공유 함수는 commit하거나 runtime을 호출하지 않는다.

## 데이터와 소유권

추가 migration은029다.001~028은 수정하지 않는다.

| 모델 | 이번 계약 |
|---|---|
| `workloads.coordinator` | 기존 행은 `batch`; 새 내부 추론 회계는 `serving-reservation`. 생성 이후 변경 금지 |
| `execution_mode` | 추론 회계는 `serving-reservation-only`. `fake` 또는 기존 Job 실행 모드로 바꾸지 못함 |
| workload spec | `kind=serving-lws`, 원래 고정 serving plan,2node×GPU1/CPU2000m/RAM8GiB, pool, 시간 상한. 실제 cluster/Queue binding을 의미하지 않음 |
| attempt | 새 UUID, Preparing/Held. batch agent를 상속하지 않고 `agent_id=NULL` |
| `serving_reservations` | deployment·tenant·project·workload·attempt·expires_at. 배포당1개, workload/attempt UNIQUE, 복합 FK·연결 신원 trigger·UPDATE/DELETE 금지 |
| grant | 기존 불변 grant. 시작 창30초. 외부 발급/agent 전송 없이 DB에만 보존 |
| quota | tenant/principal/team/project/pool/physical의6bucket 공유 |
| Credit | project 계정과 tenant/principal/team/project4scope 예산 공유. `serving-lws` 가격 binding 필수, 학습 가격 fallback 없음 |

DB CHECK가 coordinator·실행 모드·kind·Credit enforcement 일치를 강제한다. outbox INSERT/UPDATE trigger는 batch만 허용한다. 따라서 내부 메서드가 실수로 일반 Authorize/Stop을 만들더라도 transaction은 실패한다. 일반 scheduler의 대기/활성/권한 철회 scan, outbox claim/retry scan은 batch로 제한한다. 직접 scheduler admit/observe/stop 및 worker ACK, 기존 workload 취소·복구 경로도 coordinator를 재검사한다. 이 경계는 기본값이나 이름 규칙에 의존하지 않는다.

## 상태와 API

```mermaid
stateDiagram-v2
    Draft --> Stopped: 사용자 초안 중지
    Draft --> Reserved: 내부 원자 예약
    Reserved --> Stopped: 미전송 증명 + 중지/만료/철회
    Reserved --> ReservationUnknown: 예상 밖 실행·사용량·미확정 상태
```

모든 전이는 revision+1이다. 이번 Reserved는 Allocating/Running/Ready가 아니다. 같은 배포의 재예약이나 Unknown 자동 복구는 허용하지 않는다. 새로운 실행 coordinator로 전환하려면 후속 migration과 명시적인 전송/증거 계약이 필요하다.

- 내부 `ServingReservations.reserve(credential, deployment_id, revision, key)`만 예약을 만든다. owner 또는 현재 project manager가 요청하되 원래 owner의 현재 권한·과금 주체·예산을 검사한다. 일반 구성원이 타인의 예산으로 예약할 수 없다.
- 공개 create/list/get/preflight/stop과 기존 Python client/CLI를 유지한다. 조회 상태 enum에 Reserved/ReservationUnknown을 추가했다. `reservation_created`는 불변 예약 이력 존재, `reservation_active`는 아직 보류 또는 미확정인 상태를 뜻한다. 중지 후 이력은 남고 active만 false다.
- preflight는 Draft에만 허용한다. stop은 Draft를 바로 중지하거나 Reserved의 미전송 증명을 검사한다. Reserved에서는 If-Match2, 성공 중지 후3이다. 예상 밖 증거가 있으면200 응답의 상태가 ReservationUnknown이고 예약은 반환되지 않는다. 동일 key replay는 원래 결과를 반환하며 현재 상태는 GET으로 확인한다.
- `execution_enabled=false`, `endpoint=null`이다. 공개 `:reserve`/`:activate`나 CLI 예약 명령은 없다. 내부 reserve 성공만으로 모델 서비스를 사용할 수 없다.
- 일반 workload 목록에는 추론 회계 주체를 섞지 않는다. 그 UUID로 batch 조회/취소를 요청하면 CoordinatorMismatch409다. 감사/관리 진단의 회계 연결은 보존한다.

## 원자성·권한·예산 규칙

권한 lock → tenant Credit guard → idempotency → deployment row → workload row → 정렬한 정책/예산 bucket 순서를 따른다. owner/manager의 현재 권한과 owner submit 권한을 replay보다 먼저 검사한다. 정리 경로는 철회된 owner credential이 없어도 진행할 수 있다. 허용된 사용자 중지와 시스템 만료/철회 정리는 같은 미전송 검사 함수를 호출한다.

고정 계획을 다시 비교하고 Credit opt-in을 강제한다. 기존 Credit prepare/reserve가 가격 유효일·4scope 설정·계정 잔액·기존 hold·Unknown/만료 hold·과거 기간 부채·UTC 월 경계를 다시 검사한다. 자원2rank 전체와 cleanup margin을 포함하고 Fraction 연산 후 최종 ceil을 한 번 적용한다. fixture의 GPU-only 단가에서는300초+30초 margin×GPU2=660,000μC다. 실제 운영 단가는 이 fixture 값으로 정하지 않는다.

quota 부족, Credit 부족, 시간 상한, 권한 오류, 연결/감사 실패는 새 workload/attempt/가격 snapshot/6bucket 증가/grant/hold/불변 연결/멱등 응답/배포 전이를 함께 rollback한다. 같은 key의 동시 요청은1회만 적용된다. 학습과 추론이 동시에 같은 project 계정을 예약해도 기존 tenant Credit guard와 계정/bucket lock으로 초과 보류할 수 없다.

## 중지·만료와 장애 복구

Reserved의 시작 창은 grant와 동일한30초다. `ServingReservations.reconcile(limit=50)`는 한 번에 최대200개까지 설정할 수 있고, worker cycle이 이 독립 coordinator를 먼저 호출한다. 시간이 지나거나 현재 권한/철회 세대가 유효하지 않으면 미전송 예약을 정리한다. worker가 멈춘 동안은 예약이 남고, 재시작한 cycle이 처리한다. 이것은 DB 예약 만료 처리이며 물리 GPU deadline 보장이 아니다. 순서가 expires_at 기준이므로 앞선 예약이 만료되며 다음 묶음이 진행한다. 대규모 fairness/SLO는 아직 검증하지 않았다.

반환 조건은 중앙에서 생성한 해당 workload/attempt, generation1/Run/Preparing/Healthy/Held, agent 없음, quota와 Credit 모두 Held, outbox·agent command·사용량 구간·원장·실행 객체·fake runtime 실행 기록 모두 없음이다. 검사 중 workload·quota lock을 유지하고 grant/연결은 불변이며 DB가 명령 생성을 막는다. 조건을 모두 만족하면 quota와 hold를 정확히 한 번 Released로 바꾸고 attempt/배포를 종료한다. 사용량이나 차감/환급 posting을 만들지 않는다. 사용하지 않은 보류를 해제할 뿐이다.

하나라도 맞지 않으면 중지 의도(desired=Cancel)를 보존하고 ReservationUnknown, quota Unknown, Credit Unknown, attempt ReleaseUnknown으로 보존한다. 열린 구간에 종료 시각을 쓰지 않고 reservation을 반환하지 않는다. 이후 자동 재시도나 기존 batch 독립 복구 API가 이 경계를 우회하지 못한다. 실행된 추론의 복구 계약은 후속 R-04c2b에서 구현한다. API404·Pod 부재·LWS CPU 시험을 물리 반환 증거로 바꾸지 않는다.

예약 transaction 도중 프로세스가 죽으면 PostgreSQL rollback을 따른다. commit 후 응답이 유실되면 같은 key를 replay한다. reserve와 stop, stop과 만료, 복수 worker reconcile은 deployment row/tenant guard로 직렬화한다. 감사 실패는 반환을 포함한 transaction 전체를 되돌린다.

## 요구사항·검증·후속 티켓

| 티켓 / 요구 | 이번 검증 기준 | 남은 범위 |
|---|---|---|
| R-04c2a / FR-07·14·16·46, UR-02 | 실제 임시 DB에서6quota·4Credit scope, 가격·잔액·시간 실패 rollback, 학습과 동시 경쟁,660,000μC hold·0사용량 반환 | 운영 예산 설정·부하/SLO |
| R-04c2a / FR-02·03·05 | 현재 owner/manager·원래 owner 귀속, replay 권한 재검사, 감사 실패 rollback, coordinator/DB dispatch 거부 | 운영 OIDC |
| R-04c2a / FR-15·26 | 미전송 만료/철회·중지 경쟁1회 반환, Unknown과 열린 구간 보존, worker 재시작 처리 | 실제 serving 할당·물리 종료/정산 |
| R-04c2b / FR-49·50 | 다음 구현: 검증된 cluster/profile binding과 별도 LWS coordinator/내구 명령·UID graph·할당 관측·grant fencing | 미착수; 예약-only 주체를 단순 모드 변경해 실행하지 않음 |
| R-04c3 / FR-49·50 | invocation audience, gateway, readiness/withdrawal/drain, 독립 deadline | 미완료; serving capability 활성화 조건 |
| R-04b-GPU | 기존 고정 수용 실행기로 실제2GPU 모델·rank/file hash·인증·worker 손실·정리 검증 | workstation1 공간 준비와 혼합 GPU 엔진 호환 미확인 |

[새 통합 테스트](../../tests/test_serving_reservations.py), [기존 초안 회귀](../../tests/test_serving_deployments.py), [업그레이드 시험](../../tests/test_upgrade.py), [검증 기록](../evidence/serving-reservations-2026-09-18.json), [현재 상태](status.md)를 참조한다. 원본11문서 hash·268개 요구사항 행과 기존18개 DB/과거 Unknown 이력은 유지한다.
