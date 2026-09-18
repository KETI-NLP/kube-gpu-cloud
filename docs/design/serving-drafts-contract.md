# v0.38 추론 배포 초안·quota/Credit 사전 점검

후속 v0.40: [내부 예약 계약](serving-reservations-contract.md)이 schema029와 Reserved/ReservationUnknown 조회·미전송 중지/만료를 추가했다. 이 문서의 예약 없음/schema028 설명은 v0.38 당시 범위다. 공개 create는 계속 Draft만 만들고 공개 reserve/activate는 없다.

2026-09-18. 기반 `e9ab589`. R-04c를 실제 실행 전 제어 계층과 실행/정산 계층으로 나눠 진행한다. Volcano/LWS의 설치·두 노드 CPU gang/복구는 [v0.37](volcano-lws-integration.md)에서 통과했다. workstation1 저장소 준비와 실제 GPU 모델 검증은 아직 남아 있다. 이번 코드는 클러스터에 요청하거나 자원을 예약하지 않는다.

## 제품 경계와 API

API/CLI만으로 고정 모델 배포 의도를 저장하고 여러 세션에서 이어갈 수 있다. 초안은 자원·예산 부족 상태에서도 작성할 수 있다. `Draft`는 수용 대기열이나 실행 승인이 아니며 worker/outbox에 들어가지 않는다. 실행 가능한 `Active` 요청은 받지 않는다. `serving=false`를 유지하고 `serving_draft_management=experimental-intent-preflight-v1`을 별도로 노출한다.

| API | Python client / CLI | 계약 |
|---|---|---|
| POST /api/v1/serving-deployments | create_serving_draft / serving create-draft | Idempotency-Key 필수, 201·ETag, Draft 저장 |
| GET /api/v1/serving-deployments | serving_deployments / serving list | project_id 필수, position 기반 1..200 페이지 |
| GET /api/v1/serving-deployments/{id} | serving_deployment / serving get | 현재 프로젝트 권한, ETag |
| POST /api/v1/serving-deployments/{id}:preflight | preflight_serving / serving preflight | owner 또는 manager, 현재 owner 권한·quota·Credit의 읽기 전용 점검 |
| POST /api/v1/serving-deployments/{id}:stop | stop_serving / serving stop | owner 또는 manager, If-Match와 Idempotency-Key 필수 |

입력은 name, project_id, pool_id, 기존 고정 profile와 max_allocated_seconds(60..1800)다. 임의 image/command/model/replica/desired는 거절한다. pool_id는 등록된 **정책 점검 대상**이며 실제 Volcano Queue/namespace/node 바인딩이나 물리 용량 발견이 아니다. 로컬 예제의 fake pool을 실제 GPU pool로 해석하지 않는다. profile 모델 revision·architecture별 image digest·자원 형태를 생성 시 plan JSON으로 고정한다.

`Draft(revision=1) → Stopped(revision=2)`만 구현했다. Draft와 Stopped 모두 execution_enabled=false, reservation_created=false, endpoint=null이다. Stopped는 실행 전 의도 철회다. 아직 실행되는 그룹의 종료나 GPU 반환을 증명하는 상태가 아니다. 실행된 서비스의 Draining/Unknown/ReleaseUnverified/정산은 후속 상태 모델로 분리한다.

## 데이터·모듈·동시성

새 migration028은 serving_deployments만 추가하고 Credit 가격 kind에 serving-lws를 추가한다. 기존001..027은 변경하지 않는다. tenant/project/owner 복합 FK, 등록 pool FK, 상태/시간/범위 CHECK, 프로젝트별 position index를 적용했다. trigger는 고정 의도·모델·자원·소유자 변경과 잘못된 상태 전이를 거절한다. 이름은 식별자가 아니며 UUID가 식별자다.

transport는 strict 입력·응답·ETag를, application은 현재 인증·권한·멱등·transaction과 사전 점검을, serving repository는 SQL·저장을 담당한다. UnitOfWork에 별도 serving port를 추가했다. 도메인 profile, quota 계산, 정수/Fraction 가격 계산, 기존 예산·미확정 노출 판정을 재사용한다. 신규 실행 스케줄러·회계 원장을 복제하지 않는다.

생성/중지는 의도 변경·idempotency 응답·audit를 한 transaction에 기록한다. 같은 key/입력은 동일 응답, 다른 입력은409다. 중지는 현재 권한을 확인한 후 row lock·revision 비교를 수행한다. 같은 key의 동시 중지는 한 번만 변경하며 다른 key의 낡은 revision은412다. 응답 유실 시 원래 key/revision으로 재시도한다. 감사 기록 실패는 전체 rollback한다. 재시도에도 현재 credential/membership을 먼저 확인하므로 철회된 권한이 과거 응답을 가져갈 수 없다.

## 사전 점검과 내부 Credit

사전 점검은 REPEATABLE READ의 일관된 DB snapshot에서 수행한다. 요청자뿐 아니라 원래 owner의 현재 활성 상태와 project 제출 권한도 검사한다. 다른 일반 project 구성원은 초안을 조회할 수 있지만 owner의 예산 적합성 조회나 중지는 할 수 없다. manager는 owner 예산을 기준으로 점검하며 자기 예산으로 대신 평가하지 않는다. owner가 비활성화되어도 manager의 초안 중지는 가능하다.

Quota는 tenant/principal/team/project/pool/physical의6 scope에 대해 GPU·CPU·메모리·시간 상한과 현재 예약량을 확인한다. 실제 inventory freshness/두 노드 배치 가능성은 후속 점검이다. Credit은 serving-lws 전용 프로젝트 가격 binding을 기존 운영자 API로 설정한다. training 가격을 암묵적으로 상속하지 않는다.

예상 hold = ceil(Σ meter별 가격 × 두 노드의 총 요청량 × (max_allocated_ms + cleanup_margin_ms)). 부동소수점은 사용하지 않는다. 예를 들어 GPU당 ms당1μC, CPU/메모리 명시적0 요금,300초+30초 정리 여유면2GPU의 견적은660,000μC다. 이는 결제가 아닌 내부 사용 예산이며 확정 차감이 아니다. 모델 loading부터 자원이 할당될 수 있으므로 준비 시간도 실행 상한 안에 포함한다.

프로젝트 계정의 현재 부여액−정산액−활성 hold와 tenant/principal/team/project의4 scope별 사용·hold를 확인한다. 미설정 가격·향후 적용 가격·비활성 집행·누락 예산·잔액/예산 부족·기존 Unknown/만료 hold 또는 이전 기간 부채는 통과로 표시하지 않는다. 준비30초+실행/정리 상한이 UTC 월 경계에 닿으면 PeriodBoundary다. 만료는 최대30초 또는 월말로 표시한다. 가격 version/binding revision을 반환하지만 가격을 pin하거나 예산을 예약하지 않는다.

다른 사용자의 예산 금액은 반환하지 않고 scope별 configured/fits만 제공한다. quote의 binding=false, admission_ready=false는 정책 점검 성공과 무관하게 유지한다. known_policy_checks_pass=true는 그 snapshot에서 구현된 정책 항목이 통과했다는 뜻이다. 이후 실제 admission은 현재 권한·가격·quota/Credit를 원자적으로 재검사해야 한다. 예산 bucket/기간/계정/hold/할당/정산/작업/operation/outbox/endpoint는 사전 점검으로 생성하지 않는다.

## 장애·운영·검증 경계

DB 재시작 또는 API 인스턴스 교체 후 저장된 초안과 감사 이력으로 재개한다. CPU/GPU 작업과 공유 quota/Credit를 조회하지만 값을 변경하지 않는다. partial readiness나 worker 재생성은 이 초안의 Ready/사용량을 만들지 않는다. 실행 없는 Draft를 정리하는 데 fake 반환 증거를 생성하지 않는다.

현재 일반 실행 API/GroupAttempt/Endpoint·인증 gateway·원자 reservation·독립 deadline·실제 usage 정산은 미구현이다. 완료한 초안 기능과 구별한다. 기존18개 보존 DB는 업그레이드하거나 열지 않는다. schema028은 새 임시 테스트 DB에만 적용한다. 설치된 Volcano/LWS와 기존 cluster workload를 변경하지 않는다.

## 요구사항 추적과 다음 구현

| 작업 | 관련 요구 | 통과 기준 / 상태 |
|---|---|---|
| R-04c1 지속 의도 | FR-49·50, UR-01 | API/client/실제 HTTP CLI create/list/get/preflight/stop, 재시도/동시성/권한/rollback 검증 |
| R-04c1 정책 사전 점검 | FR-07·14·15·46, UR-02 |6quota·4Credit scope, 기존 학습 hold/Unknown, 월 경계, 읽기 불변, 일반 구성원 예산 조회 제한 |
| R-04b-GPU | FR-87·AT-45 | 디스크 준비 후 실제2노드 모델 분할 요청·rank 증거·인증 실패·worker loss·정리. 아직 미완료 |
| R-04c2 실행·원장 | FR-49·50·46 | 검증된 engine/profile/cluster binding, group attempt와 UID graph, grant fencing·quota/Credit 원자 예약·재시도·Unknown 정산. 미완료 |
| R-04c3 endpoint | FR-49·50 | invocation audience 분리, gateway/NetworkPolicy, readiness·withdrawal/drain·stop·독립 deadline. 미완료 |

R-04c2는 기존 workload/attempt 기반 reservation·Credit FK와 어떻게 연결할지 별도 migration/port 계약으로 확정한다. 초안 UUID를 기존 workload ID로 가장하거나 비활성 backend에 실행 outbox를 넣지 않는다. 실제 그룹 수명과 반환 증거 검증까지 통과하기 전 serving capability를 활성화하지 않는다.
