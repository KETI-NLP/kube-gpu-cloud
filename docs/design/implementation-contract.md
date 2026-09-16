# v0.3 구현 계약 — 첫 로컬 수직 기능

2026-09-16. 사용자가 설계 보완 후 별도 디렉토리·Git 초기화·개발 진행을 승인했다. `platform/`가 제품 저장소이며 그 안의 docs가 이후 설계의 작성 원본이다. 상위 docs는 v0.2 인계 이력이다. 이 문서는 해당 범위에서 v0.2의 모호한 계약을 대체한다. 실제 cluster/GPU capability는 검증 전 false다.

## 1. 구현 경계와 패키지

첫 결과는 로컬 개발 인증→제출/조회/취소 API→PostgreSQL outbox→독립 worker→내구 fake execution→사용량 조회의 headless 경로다. fake는 실제 K8s/GPU 지원을 의미하지 않는다. 사용자 namespace·운영 OIDC·Kueue·GPU 시간 범위 미확정은 이 로컬 개발을 막지 않는다.

패키지는 server, agent, client, cli, training-sdk로 분리한다. server에는 `domain`(순수 값·규칙), `modules/<name>`(소유 모델·port), `application`(교차 모듈 use case/UoW), `adapters`(DB·fake/runtime), `transport`(FastAPI DTO/route), `entrypoints`를 둔다. 같은 규칙을 modules와 root domain에 이중 구현하지 않는다. 첫 슬라이스의 modules는 identity/workloads/operations/accounting이며 policy admission은 후속 확장한다.

의존성은 transport→application→module port/domain, adapter→module port/domain이다. application은 adapter를 import하지 않는다. composition root가 UoW와 adapter를 주입한다. domain/modules는 FastAPI/Pydantic/psycopg/Kubernetes를 import하지 않는다. client/CLI/SDK/agent는 server를 import하지 않는다. CI에서 AST import 규칙과 독립 설치를 검사한다. 공용 server ORM/Session을 클라이언트에 공유하지 않는다.

교차 쓰기 소유권은 기존 엔터티 표를 따른다. UoW 안에 identity/workloads/operations/accounting repository port를 노출한다. application이 최종 commit/rollback을 소유하고 repository는 commit하지 않는다. 조회 join은 ACL 적용 query method로 한정한다. runtime 호출은 DB transaction 밖에서 수행한다.

첫 구현은 psycopg 3의 매개변수 SQL repository와 checksum이 고정된 forward SQL migration을 사용한다. ORM 도입은 필수가 아니다. migration은 전용 연결의 advisory lock 아래 transaction으로 실행하며 변경된 기존 migration은 실패한다. down migration으로 원장을 삭제하지 않는다. 이 결정은 SQLAlchemy/Alembic 후보를 첫 슬라이스에서 대체한다. DB 종류는 PostgreSQL이며 SQLite로 중앙 DB 시험을 대체하지 않는다.

API의 짧은 동기 DB use case는 FastAPI의 동기 route 실행 경계에 둔다. blocking DB를 async route에 직접 호출하지 않는다. DB pool 상한·연결 대기 timeout을 지정하고 API/worker pool을 분리한다. 대형 I/O/장기 실행은 worker/agent 경계다. 초기 구조는 동기 route 기반이며 전체 async driver 전환은 성능 측정 후 결정한다.

## 2. 명령 식별 — SA-01

전송 key는 `(cluster_id, command_id)`와 불변 canonical payload hash다. 같은 command ID의 내용 변경은 Conflict다. 논리 효과 key는 다음 표를 적용한다. 재전송은 command_id·issued_at을 바꾸지 않는다.

| action | 논리 key의 추가 값 (공통: cluster/attempt/epoch/generation/action) |
|---|---|
| Prepare / Stop | 없음 |
| Authorize | grant_revision, 양의 정수 필수 |
| Checkpoint / Snapshot | request_id, UUID 필수 |

새 command ID도 같은 논리 효과를 중복 실행하지 못한다. epoch/generation/grant stale 검사는 별도이며 취소 tombstone이 최우선이다. Checkpoint request A와 B는 같은 generation에서 모두 가능하다. 낮은 generation·grant는 새 request ID로 우회할 수 없다. protocol major 미지원은 실행 거절이다.

## 3. 잠금·인가·멱등성 — SA-02

기본 isolation은 READ COMMITTED다. 공통 순서 tenant guard→principal guard→team/project guards(ID 정렬)→workload→attempt→resource buckets(scope/id/resource 정렬)→reservation/interval을 따른다. 없는 단계는 생략하되 거꾸로 재획득하지 않는다.

정책/인가 guard 확인은 FOR SHARE, 해당 정책·membership 변경은 같은 guard에 FOR UPDATE다. 조회용 guard revision을 admission마다 갱신하지 않는다. lock을 얻은 뒤 현재 membership·정책을 다시 읽는다. 모든 writer는 이 경로를 따라야 한다. 실제 소비 bucket·workload 변경은 FOR UPDATE다. 같은 cap의 직렬화는 의도한 정확성 경계다. 계층 cap은 T-09에서 추가한다.

사용자 mutation은 인가 guard→idempotency claim→workload 순서를 사용한다. idempotency scope는 tenant/actor/project/action/key, 입력 hash에는 If-Match도 포함한다. **같은 key 재시도는 현재 인가 확인 후 저장된 응답을 반환하며, 이미 반영된 revision 때문에 412로 실패하지 않는다.** 새 key의 stale If-Match는 412, 누락은 428이다. 동일 key 다른 hash는 409. 다른 프로젝트 자원은 404다. 키·대상은 초기 자동 만료/삭제하지 않는다.

deadlock/serialization 실패는 전체 UoW를 최대 3회 jitter와 함께 재시도한다. 외부 효과가 있는 transaction은 없다. lock_timeout=2초, statement_timeout=5초는 로컬 개발 기본값이며 운영 SLO가 아니다. exhaustion은 503+retryable이다. DB 유일키 충돌은 도메인 멱등/Conflict 의미로 분류한다.

## 4. 초기 실행과 회계

submit은 Workload/Attempt/Operation/Audit/Prepare outbox를 한 commit에 만든다. 202는 DB 저장 완료다. worker는 짧은 SKIP LOCKED claim, lease_epoch 증가 뒤 commit한다. 외부 효과 후 동일 lease_epoch와 현재 desired generation으로 완료 CAS한다. crash 후 재claim은 동일 command와 효과 key를 사용한다. 최대 5회 오류 후 DeadLetter, 관리자 재처리/주기 reconcile 대상으로 남고 success로 바꾸지 않는다.

fake runtime은 별도 PostgreSQL schema의 execution 상태를 지속하고 server 업무 테이블을 직접 쓰지 않는다. 이는 테스트용 외부 효과 저장소로, 실제 agent 저장 방식의 대체가 아니다. Prepare는 suspended 의도만 지속하고 Applied ACK 뒤 submit operation이 Succeeded다. fake 실행 시작은 별도의 Start/할당 단계가 필요하다. 첫 슬라이스에서 자동 GPU admission/실제 시간 소비를 가장하지 않는다. 취소는 높은 generation의 tombstone을 먼저 저장하고, 미할당 또는 검증된 fake release 후 Cancel operation을 완료한다. 이전 Prepare가 늦게 와도 resurrect되지 않는다.

Usage API는 실제 저장된 allocation/ledger와 reservation만 합산한다. 첫 슬라이스가 미할당 fake prepare/cancel만 지원하면 수량 0, evidence=not_allocated로 명시한다. 할당을 구현하기 전 실행중/정산완료를 꾸며내지 않는다. 누적시간·계층 quota·GPU 원장은 T-09의 실제 DB 검증 대상이다.

## 5. spool·ACK·부하 — SA-04/05

실제 agent 초기 배치는 cluster당 단일 active writer와 고유 PVC journal이다. HA capability=false. Execution은 desired의 사실 원천, SQLite WAL+FULL synchronous journal은 미전송 관측/중복 key의 로컬 내구 저장 후보다. journal은 ephemeral volume에 두지 않는다. PostgreSQL을 대체하는 것이 아니라 agent 내부 기록이며 filesystem fsync/locking을 실제 CSI에서 시험해야 한다. 동일 PVC의 writer fencing 없이 두 replica를 병행하지 않는다. leader HA는 별도 검증 후 제공한다.

ACK는 source/boot별 contiguous seq와 항목별 결과를 분리한다. 10,12가 내구 저장되어도 11이 없으면 watermark는 10이다. 중앙 durable ACK가 확인된 segment만 정리한다. 재배치 시 같은 journal을 복구하며 journal 상실/손상은 Unknown/Provisional·신규 admission 중지다. 수동으로 watermark를 점프시키지 않는다.

로컬 기본 처리 예산: API DB pool max=8, worker max=4, worker batch=1, retry cap=5, lease=30초. 취소 우선 선택과 oldest-event aging을 함께 사용한다. 다중 worker당 별도 connection 상한을 계산하며 server 수에 무관한 무제한 pool을 허용하지 않는다. command max 64KiB, 목록 max 200, HTTP 요청 크기 제한을 둔다. 운영 stream/spool byte 상한은 실제 agent/gateway 설치 전에 설정값으로 검증하고 미설정이면 해당 capability 시작을 거절한다.

초기 자동 보관/삭제 작업은 없다. outbox runnable index와 tenant/project 조회 index를 둔다. 처리 완료 outbox·ObservedEvent 보관은 재전송 horizon과 tombstone retention이 결정된 뒤 도입한다. ledger/audit는 업무 삭제 cascade 대상이 아니다.

## 6. 버전·gateway·성능 — SA-06/07/08

초기 protocol은 major 1/minor 0, server/agent/SDK 모두 0.1 개발 릴리스다. 아직 존재하지 않는 직전 minor 호환을 주장하지 않는다. 첫 schema fixture를 보존하고 이후 additive 변화/old command replay/unknown security field 거절을 시험한다. public OpenAPI는 Pydantic/route metadata에서 생성한다. DB 확장은 구버전 읽기/쓰기 공존을 확인한 뒤 활성화하고 contract는 구버전 worker 제거 뒤 수행한다.

AccessLease 발급·권한 판정은 Identity, kube-compatible DTO/list/watch/log는 별도 gateway adapter/process의 책임이다. R-07을 lease/token→조회→watch/log→회수/복원으로 구현하며 raw proxy fallback 금지를 유지한다. 현재 gateway capability=false이며 빈 kubeconfig나 관리자 token 복제로 흉내내지 않는다.

성능 초기 회귀 fixture는 사용자 20명·프로젝트 2개·동시 API 요청 20개, fake pending workload 1,000개, worker 1/2개 비교다. 제품 지원 규모/SLO가 아닌 재현 가능한 개발 입력이다. elapsed·p95·queue drain·오류·중복을 기록하고 운영 목표는 별도 합의한다. 실 GPU 2개의 개수로 제어 계층 지원 규모를 추정하지 않는다.

## 7. 검증·착수 판정

SA-01~03은 이 계약으로 설계 반영, SA-04~08은 단계별 구현 계약/출시 입력을 구분했다. SA-09 독립 deadline/실제 device 반환은 실제 GPU 통합 gate로 유지한다. 로컬 T-01~06 착수에 필요한 선택은 완료됐다. 전 기능·전체 운영 P0 설계 검증이 완료됐다는 뜻은 아니다.

필수 첫 시험: PostgreSQL migration 재실행/변조·transaction rollback, 20개 동시 중복 제출, 다른 payload/인가 철회, 타 프로젝트 operation/usage 조회 거절, cancel 재시도/If-Match, 외부 효과 뒤 worker crash/lease 재claim·late ACK, cancel-before-prepare, 명령 key checkpoint/grant 충돌, package import 경계, CLI HTTP 왕복. 코드 없이 문서 사례만으로 통과 처리하지 않는다.
