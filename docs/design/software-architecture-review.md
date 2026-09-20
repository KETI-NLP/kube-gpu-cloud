# 프로그래밍·확장성 관점 설계 검토

v0.82: **[사용자 학습의 종료 판정·실제 CPU 장애/재시작](user-training-fault-validation.md)을 보완했다.** 취소·기한 초과·rank1 예외·시작 확인 후 agent 재시작을 전체 반환/보고/Credit까지 검증했다. 조기 재시작의 StartWindowExpired는 별도 실패 경계로 보존했다. GPU·CSI checkpoint·운영 장애/HA 수용은 남으며 [현재 상태](status.md)를 따른다.

아래는 이전 단계 기록이다.

v0.81: **[일반 사용자 CPU 멀티노드 학습 수용](user-training-live-validation.md)을 완료했다.** 실제 Volcano·torchrun/DDP/Gloo로 두 사용자 입력의 수치 결과, SDK 보고 ACK·retirement, 전체 반환과 CPU Credit 정산을 검증했다. 초기 실패를 포함한 전용 scope4개를 정리했다. 실제 GPU·CSI checkpoint·장애 조합·실행 중 ETA 수용은 남으며 [현재 상태](status.md)를 따른다.

아래는 이전 단계의 기록이다.

v0.80: **[사용자 checkpoint·명시 복원](user-checkpoints.md)을 SDK/agent/API/Python/CLI에 연결했다.** 양 rank manifest·진척·종료 증거를 결합하고, 새 자식 작업에 남은 시간·현재 정책·quota/Credit을 다시 적용한다. 중앙은 artifact bytes를 직접 읽지 않으며 복원 SDK가 재검증한다. 실제 CSI·torchrun/GPU 수용은 남는다. [검증 JSON](../evidence/user-checkpoints-2026-09-21.json)과 [현재 상태](status.md)를 따른다.

아래 버전 설명은 당시 이력이다.

v0.79: **[사용자 학습 SDK·collector·ETA](user-training-reporting.md)를 API/Python/CLI에 연결했다.** 명시적 reporting route, rank 신원 고정, 내구 ACK·종료 watermark·만료/보존을 지원하며 보고는 quota/Credit/실행 기한을 바꾸지 않는다. 실제 torchrun/CSI/GPU와 checkpoint/restore는 후속이다. [검증 JSON](../evidence/user-training-reporting-2026-09-21.json)과 [현재 상태](status.md)를 따른다.

v0.78: **[사용자 학습의 rank별 저장소·Secret](user-training-references.md)을 API/CLI·route 선택·실행·취소·회계에 연결했다.** 공유 mode와 양 rank 권한·UID를 검증하고 참조/출력은 삭제하지 않는다. 초기 실패의 양 rank 미실행 반환도 보완했다. SDK/checkpoint는 [후속 계약](user-training-reporting-plan.md)이며 legacy 보고 우회 등록을 차단한다. 실제 CSI/GPU 수용은 남는다. [검증 JSON](../evidence/user-training-references-2026-09-20.json)을 따른다.

v0.77: **[사용자 멀티노드 학습 API·quota/Credit 연결](user-training-execution.md)을 구현했다.** 전용 training route·공개 API/Python/CLI·불변 attempt/rank 신원·양 rank 사용 구간/전체 반환·내부 Credit 정산과 migration046을 연결했다. 제한된2노드·60초·참조/report/checkpoint 없는 범위이며 실제 torchrun/GPU 수용은 남는다. [검증 JSON](../evidence/user-training-execution-2026-09-20.json)과 [현재 상태](status.md)를 따른다.

v0.76: **[사용자 torchrun 학습 실행 커널](user-training-kernel.md)을 구현했다.** Volcano Queue/PodGroup·두 rank의 suspended 생성 barrier·조건부 활성화·전체 중지·자원 구간 집계·재시작/UID 정리를 연결했다. 공개 runtime 등록/start 및 중앙 quota/Credit 정산은 아직 연결하지 않았고422 차단을 검증한다. 다음은 UW-TRAIN-API/ACCOUNT를 함께 연결하는 작업이다. 실제 클러스터/GPU 실행0이며 [검증 JSON](../evidence/user-training-kernel-2026-09-20.json)을 따른다.

v0.75: **[명시적 CPU agent route와 기존 Volcano agent 공존](agent-routing.md)을 구현했다.** pool·아키텍처·참조 권한·기한으로 유일 후보를 선택하고 agent/config 신원을 attempt·grant에 고정한다. 중복 후보/비활성·만료·설정 불일치를 거절하고 임의 재전송을 막는다. 운영자 route 초안/등록 CLI와 migration045를 추가했다. 실제 storage 수용은 Longhorn 전제 확인 후 진행하며 일반 torchrun 연결은 다음 단계다. [검증 JSON](../evidence/agent-routing-2026-09-20.json)을 따른다.

v0.74: **[공용 계약 분리·사용자 CPU 저장소/Secret 실행](user-cpu-references.md)을 구현했다.** 기존 domain Pydantic 의존7개를 제거하고 모델31개의 호환 경로/Schema를 보존했다. 운영자 PVC/PV UID·Secret UID/버전/key 매핑, 생성·활성화 전 검사와 비파괴 정리를 연결했다. 실제 mount/Secret 수용과 일반 Volcano 학습·다중 agent 선택은 후속이다. [검증 JSON](../evidence/user-cpu-references-2026-09-20.json)을 따른다.

v0.73: **[일반 사용자 CPU 실행](user-cpu-execution.md)을 실제 테스트 클러스터까지 연결했다.** API/CLI 시작·현재 권한/정책·quota/Credit·suspended Job 활성화/복구·취소/기한/정산을 구현했다. 실제 사용자 프로그램2개와 취소/시간 초과를 수용했고 최종4건의 보류0·Credit6,250μC·GPU0·자원 정리를 확인했다. 범위는 single-node CPU≤60초·참조 없는 container-v1이며 일반 Volcano/스토리지/추론 연결은 후속이다. 기존 도메인 Pydantic 의존성 경계 실패1건(변경 전과 동일)은 ARCH-01로 별도 보완한다. [검증 JSON](../evidence/user-cpu-execution-2026-09-20.json)을 따른다.

v0.72 추가: [일반 예약/회수](user-workload-reservations.md)는 별도 application·repository port와 전용 coordinator를 사용하며 기존 reserve_resources·가격/Credit/quota 계산을 재사용한다. serving/일반 예약의 미전송 증명을 공통 SQL 모듈로 추출했다. 조회 모델에 불변 회계 link를 추가하고 worker는 bounded keyset 순회한다. runtime 실행 binding을 회계 준비와 구분하여 후속 실행 coordinator가 임의 mode 전환으로 회계를 우회하지 못하게 한다.

v0.71 추가: [일반 작업 제출](user-workload-submissions.md)을 repository port·Postgres·application·transport·client/CLI로 나누었다. server가 공용 contracts를 재사용하고 기존 trial coordinator와 별도 테이블/경로를 사용한다. Credit 견적을 공통 application과 CreditManagement.capacity로 추출하여 serving/일반 작업의 계산 중복을 제거했다. 공용 transport 모델명만 구분해 기존 OpenAPI component를 보존했다.

v0.70 추가: agent가 공용 contracts의 WorkloadBinding을 재사용한다. [컴파일러·snapshot 대조·CLI](user-workload-compiler.md)를 모듈로 나누고 server/DB/Kubernetes API 호출 없는 결정적 core를 유지했다. client/CLI에 agent 의존성을 역으로 추가하지 않았다. 권한 있는 참조 해석/admission·UID journal·활성화/전체 rank 수명은 다음 통합 경계다.

v0.69 추가: 공용 `gpu-platform-contracts`(Pydantic/stdlib) 패키지를 추가하여 전체7패키지로 확장했다. [사용자 WorkloadSpec·정책/계획](user-workload-contract.md)을 client/CLI에서 공유하며 server/DB/Kubernetes를 import하지 않는다. 후속 compiler/server가 동일 계약을 재사용한다. 기존 registry dependency 버전은 유지하고 CI 타입 검사에 포함했다.

2026-09-16 / 상세 설계 v0.2 대상 추가 자체 검토 / 제품 코드·부하 시험 없음.

## v0.3 후속 처리

사용자가 보완 후 개발 진행을 승인했다. [구현 계약](implementation-contract.md)과 [ADR-007](../adr/007-first-implementation-contract.md)에 SA-01~03의 선택을 반영하고 초기 코드/시험을 추가했다. SA-04~08은 단계별 구현 범위·후속 수치/검증을 정했고 SA-09는 실제 통합 gate다. 아래 본문은 발견 당시 v0.2 검토 기록이다. 현재 해결/미검증 범위는 [개발 증거](development-evidence.md)가 우선하며 전체 항목의 운영 검증 완료를 의미하지 않는다.

## 1. 판단과 검토 범위

**초기 제품의 구조적 방향은 타당하지만, 확장성과 모듈화가 보장된 구현 설계로 판정하기에는 보완이 필요하다.** Python 모듈형 백엔드, 분리된 API/worker/agent, PostgreSQL 원장/outbox, 독립 CLI/SDK, 선택 UI는 유지한다. 현재 발견 사항만으로 언어 교체·마이크로서비스 전환·추가 broker 도입을 정당화하지 않는다.

검토 대상은 [원본 07의 계층·패키지·확장 원칙](../handoff/gpu-cluster-research/07-architecture-and-development-plan.md), [ADR-002](../adr/002-python-api-and-durable-queue.md), 현재 API/데이터/transaction/실행/보고/접근/복구/구현 계획이다. 원본에 이미 모듈 소유권·port·bounded I/O·독립 SDK 원칙이 있다. 이를 ‘설계에 없다’고 평가하지 않고, 구현자가 서로 다르게 해석할 여지가 남은 계약을 구분했다. 기존 [DR-01~11 검토](design-review.md)는 유효하다.

이 문서의 보완안은 **검토 제안이며 아직 기존 계약을 대체하지 않는다**. SA 항목은 요구사항 우선순위 P0/P1과 다른 검토 ID다. 발견 사항은 모두 열려 있고, 문서 수정과 실제 검증을 각각 충족해야 닫는다. 사용자와 설계 검토를 진행 중이며 구현 착수 지시는 받지 않았다.

## 2. 유지할 강점

| 관점 | 이미 좋은 결정 | 실제 구현에서 지킬 조건 |
|---|---|---|
| 책임 분리 | 제어 계층과 GPU 연산 분리; API/worker/agent 별도 프로세스 | Python API 프로세스에 GPU 연산·파일 전송·장기 학습 대기를 넣지 않음 |
| 모듈화 | 도메인별 테이블 쓰기 소유권, application unit-of-work, 외부 adapter | 패키지 이름 분리를 넘어 import·쓰기 권한 경계 강제 |
| 데이터 정합성 | 의도·감사·outbox 원자 commit, 멱등성, CAS, append-only 원장 | 실제 PostgreSQL 동시성/장애 시험으로 확인 |
| 상태 표현 | desired/관측/반환/결과물/정산 분리 | 과도하게 넓은 단일 status enum으로 다시 합치지 않음 |
| 실행 확장 | 학습과 serving 수명 분리, 명시적인 runtime capability | 미지원 기능을 묵시적으로 축소하거나 성공으로 처리하지 않음 |
| 클라이언트 | UI 없이 같은 API/CLI로 운영, 학습 SDK의 선택형 framework 의존성 | 독립 패키지 설치와 wire 호환 시험 |
| 복구 | Unknown에서 예약 유지, 반환 증거와 restore 격리 | ‘timeout/Pod 삭제=GPU 반환’ 같은 지름길 금지 |

이들은 설계의 장점이며, 현재 코드 품질·처리량·보안 검증의 증거는 아니다.

## 3. 발견 사항과 우선순위

| ID | 중요도·종류 | 발견 사항 | 보완 시점 / 기존 티켓 |
|---|---|---|---|
| SA-01 | 높음 / 계약 충돌 | 명령 중복 키가 반복 checkpoint·grant 재승인을 구분하지 못함 | command schema 고정 전 / T-02·05·07·11 |
| SA-02 | 높음 / 확장성 계약 공백 | 공통 guard의 lock mode·isolation·재조회 규칙 미정 | DB transaction 구현 전 / T-02·03·09 |
| SA-03 | 높음 / 모듈화 계약 공백 | 원칙은 있으나 허용 import·소유 API·UoW 경계를 강제할 구조 미정 | 패키지 골격 확정 전 / T-01·02 |
| SA-04 | 높음 / 복구 계약 공백 | agent 내구 spool의 저장·failover·연속 ACK 규칙 미정 | 실제 agent 구현/통합 전 / T-05·07, R-03 |
| SA-05 | 중간 / 부하 격리 공백 | 큐 분리 원칙은 있으나 처리 예산·공정성·데이터 증가 관리 미정 | queue/보고 구현 및 성능 gate 전 / T-05·09, R-02·06 |
| SA-06 | 중간 / 변경 용이성 공백 | 버전 호환 원칙을 검증할 command/event/DB 조합표 미정 | 첫 schema/릴리스 기준 확정 전 / T-02·04·07·12b, R-03 |
| SA-07 | 높음 / 접근 계층 복잡도 | 제한 kubeconfig gateway의 구현·격리 비용이 큼 | R-07 상세 설계/출시 전 / R-07 |
| SA-08 | 중간 / 증거 부족 | 목표 규모가 없어 수평 확장·성능 합격 여부를 판정할 수 없음 | 초기 baseline 및 출시 전 / T-05·09, R-06 |
| SA-09 | 높음 / 기존 미해결 사항 | 독립 deadline·실제 반환 증거의 집행 공급자 미확정 | 실제 GPU 안전 검증/운영 전 / T-07·10, DR-08 |

### SA-01 — 반복 가능한 command의 식별자가 충돌한다

근거: [실행 계약 §소유권과 명령](execution-contract.md)은 `(attempt_id, epoch, generation, action)`을 멱등 키로 쓰고 같은 key의 다른 payload를 Conflict로 처리한다. 같은 문서의 checkpoint 계약에는 별도의 `request_id`가 있고, [transaction §3](transaction-contract.md)은 `grant_revision`을 구분한다.

반례: 같은 attempt/epoch/generation에서 step 100의 Checkpoint(request=A) 뒤 step 200의 Checkpoint(request=B)를 보내면 action까지 같고 payload만 달라 두 번째 요청이 Conflict다. 별도의 snapshot 요청과 같은 desired generation의 grant 재승인도 식별 의미를 정하지 않으면 같은 문제가 생긴다. command_id가 envelope에 있다는 사실만으로 현재 명시된 멱등 키와의 충돌이 해소되지는 않는다.

보완안:

- 전송 재시도는 `(cluster_id, command_id)`와 불변 payload hash로 식별한다. 한 논리 요청의 outbox 재전송·재발행은 같은 command_id를 유지한다.
- 논리 효과 중복은 action별로 구분한다. Prepare/Stop은 attempt·epoch·generation·action, Authorize는 여기에 grant_revision, Checkpoint/Snapshot은 명시적 request_id를 사용한다. reconciliation이 새 command_id를 만들더라도 같은 논리 요청을 재실행하지 않게 한다.
- 실행 epoch·desired generation·grant revision의 유효성 검사는 중복 판별과 별도로 수행한다. 새로운 request_id가 과거 generation을 되살릴 수 없다. `issued_at` 갱신을 이유로 같은 command_id의 payload를 바꾸지 않는다.

검증 기준: 같은 command 재전송은 한 효과, 다른 checkpoint request는 각각 한 효과, 동일 request의 변경 payload는 Conflict, 높은 grant_revision 재승인은 최신 정책 검사 뒤만 허용, 늦은 낮은 revision/취소 전 generation은 효과 없음. 이는 설계상의 구체적 충돌이며 단순 성능 우려보다 먼저 수정한다.

### SA-02 — 정확한 직렬화 범위를 정해야 한다

근거: [transaction §1·3](transaction-contract.md)은 tenant→principal→team/project guard→workload/attempt→bucket 순서를 정하지만 guard의 공유/배타 lock과 DB isolation은 정하지 않았다.

위험은 조건부다. 모든 admission이 tenant guard를 `FOR UPDATE`로 잡으면 서로 다른 프로젝트·독립 GPU pool의 요청도 같은 tenant 행에서 직렬화된다. 현재 문서만으로 실제로 그렇게 구현된다고 단정할 수는 없다. 반대로 lock을 제거하고 revision만 읽으면 권한 철회와 승인 경합 문제가 돌아온다.

보완안은 읽기용 guard와 소비량 bucket의 역할을 분리하는 것이다. 변경 없는 guard 확인은 `FOR SHARE`, 정책/권한 변경은 충돌하는 쓰기 lock, 실제 reservation이 바뀌는 bucket은 배타 lock을 후보로 명시한다. 모든 정책/membership writer가 같은 guard를 거쳐야 하고 guard revision을 admission마다 불필요하게 갱신하지 않는다. 잠금 획득 뒤 현재 정책·membership을 읽는 순서와 isolation, deadlock/serialization failure의 **전체 transaction** bounded retry를 함께 정한다. `FOR KEY SHARE`는 일반 비키 UPDATE를 차단하지 않으므로 동등한 대체로 보지 않는다. 이 잠금 충돌 관계는 [PostgreSQL 행 잠금 문서](https://www.postgresql.org/docs/18/explicit-locking.html#LOCKING-ROWS)에 근거하며, 제품에 적용할 조합은 검토 제안이다.

공통 tenant/물리 GPU cap을 실제로 소비하는 transaction끼리의 직렬화는 정확성에 필요할 수 있다. API replica를 늘리거나 broker를 붙이는 것만으로 해당 경합이 해소되지는 않는다.

검증 기준: 독립 bucket 요청의 병행 가능성, 공통 quota 상한 준수, 정책 철회 선후 순서, lock wait/deadlock/retry 횟수를 실제 PostgreSQL에서 함께 확인한다. 확인할 값에는 transaction p95/p99와 pool별 대기 편차를 포함한다. 처리량 목표는 SA-08에서 정한다.

### SA-03 — 공유 DB가 모듈 간 무제한 결합으로 번지지 않게 한다

근거: [원본 07 §5·16](../handoff/gpu-cluster-research/07-architecture-and-development-plan.md)은 port·계층·쓰기 소유권을 명시한다. 다만 root domain/application과 modules 내부의 책임 배치, 다른 모듈이 호출할 공개 interface, 공통 Session에 접근할 수 있는 범위는 구현자가 선택해야 한다. [데이터 소유권 표](domain-and-state.md)는 좋은 출발점이지만 import 규칙 자체는 아니다.

보완안은 모듈별 domain/application/ports를 기본으로 하고 root application은 교차 모듈 use case 조정만 맡는 구조다. 다음은 디렉터리 생성물이 아닌 구현 시 적용할 의존성 제안이다.

| 경계 | 허용 | 금지/검증 |
|---|---|---|
| entrypoints/composition | port와 실제 adapter 조립 | domain의 전역 service locator |
| transport | DTO 검증·인증 문맥·use case 호출·오류 변환 | 직접 quota/ledger 수정, ORM 응답 노출 |
| 교차 모듈 application | 공개 module service/port, UoW 시작·종료 | 타 모듈 내부 repository/ORM import |
| module application/domain | 자기 domain, 공개 port의 typed 입력·결과 | FastAPI/Kubernetes/타 모듈 내부 타입 의존 |
| persistence/runtime adapter | port 구현, ORM/외부 SDK 변환 | 새 업무 정책을 adapter에 숨김 |
| client/CLI/training SDK | 공개 wire 계약, 최소 transport, 선택 framework adapter | server/ORM/Kubernetes 의존성 전파 |

공유 kernel은 ID·단위·오류 분류 같은 작은 타입만 포함한다. 범용 `utils`나 `execute(dict)`에 정책을 모으지 않는다. 순수 domain 값과 transport Pydantic 모델은 구분한다. dependency injection은 composition root에서 수행하고 clock/ID/runtime/storage를 시험 시 교체 가능하게 한다.

교차 모듈 transaction은 application coordinator 하나가 commit/rollback을 소유한다. 각 모듈은 그 UoW 안의 자기 repository를 통해 쓰되 내부 commit을 하지 않는다. 조회용 join은 tenant ACL을 적용한 명시적 read-model/query adapter로 허용하고, 쓰기 경계 때문에 모든 조회를 여러 단계 호출로 만들지 않는다.

검증 기준: 금지 import/cycle을 넣으면 CI 실패, CLI/SDK가 서버 패키지 없이 설치, Policy+Accounting+Outbox 중간 실패 시 전체 rollback, fake runtime을 실제 adapter로 바꿔도 정책 domain 수정 불필요. 아키텍처 검사 도구의 종류는 첫 구현에서 선택한다.

### SA-04 — 내구 spool과 ACK가 저장 토폴로지까지 이어져야 한다

근거: [보고 문서](reporting.md)에는 bounded durable spool, [transaction §4](transaction-contract.md)에는 Received/Applied ACK·watermark가 있다. [실행 문서](execution-contract.md)의 agent는 다중 replica Deployment 후보지만 spool 저장 위치·이전 replica 기록 복구·writer fencing과 PVC 수명은 정하지 않았다.

Pod 로컬 임시 파일에 기록한 뒤 Received ACK를 보내면 재스케줄 시 해당 명령을 잃을 수 있다. 새 leader가 빈 spool로 시작하면 이전 writer의 회계 증거가 남아 있어도 보내지 못할 수 있다. 이는 현재 구현의 버그라는 뜻이 아니라 내구성 주장이 성립할 저장 계약이 아직 없다는 뜻이다.

보완안: 명령 desired는 Execution, 미전송 관측은 별도 내구 journal이라는 소유권을 명시한다. spool 매체의 재스케줄/노드 상실 내구 수준, writer/boot별 segment, leader 승계·기존 segment 재전송, compaction과 ACK의 원자 경계, 디스크 상한·손상 대응을 정한다. Longhorn이라는 이름만으로 공유 쓰기/원자성/복구 성질을 확정하지 않는다. 선택 매체가 보장하지 못하는 장애에서는 증거를 Unknown/Provisional로 유지한다.

watermark는 **연속 내구화된 범위**여야 한다. seq 10,12 수신 후 11이 실패했는데 12까지 ACK하여 11을 버리면 안 된다. 항목별 ACK와 contiguous watermark를 구분하고, command cursor에도 재전송 가능한 hole 처리 규칙을 둔다. backlog를 못 복구했다고 이미 수락한 신규 실행을 몰래 재생성하지 않는다.

검증 기준: ACK 직후 프로세스 종료, Pod 다른 노드 재배치, 이전 leader 복귀, batch 부분 실패·역순 수신, spool full/손상에서 중복 실행·필수 기록의 조용한 유실이 없어야 한다. 지원하지 못하는 장애는 capability와 복구 절차에 표시한다.

### SA-05 — 큐 분리 원칙을 처리 예산과 저장 수명으로 구체화한다

근거: [보고](reporting.md)는 핵심/metrics 큐와 용량 분리·rate limit을 이미 요구하고 [ADR-002](../adr/002-python-api-and-durable-queue.md)는 DB 큐 측정 후 broker 도입을 판단한다. 그러나 claim batch, in-flight 한도, DB connection 배분, retry 공정성, 데이터 증가의 index/보관/정리 계획은 아직 없다.

보완안: stop/revoke/release, admission/prepare, 관측/정산, 선택 metrics/알림의 처리 예산과 backpressure를 구분한다. 제어·정산 경로의 최소 처리 용량, cluster/project별 in-flight와 batch 상한, retry backoff/jitter, oldest-event age를 정한다. 단순 최고 우선순위 영구 우선도 하위 큐를 굶길 수 있으므로 aging/공정 선택을 포함한다. 우선순위가 바뀌어 Stop이 Prepare를 앞질러도 generation/tombstone 계약으로 안전해야 한다.

outbox/ObservedEvent/progress/감사/원장은 각각 보존·index·집계/보관 정책을 정의한다. 업무 원장을 임의 삭제하지 않고 hot 데이터 증가와 보관 저장소를 분리 검토한다. idempotency tombstone과 재전송 가능한 event를 TTL만으로 정리하지 않는다. partition/broker/read replica는 측정한 조회·쓰기 패턴으로 채택한다.

검증 기준: 한 프로젝트의 보고 폭주/장애 cluster 재시도가 다른 프로젝트 취소를 무기한 지연시키지 않음, 중요 기록 미수락 시 명시 오류/승인 보류, backlog가 회복 후 수렴, connection/spool/메모리 상한 유지. 수치와 시험 시간은 부하 profile과 함께 고정한다.

### SA-06 — 공개 API 외의 호환성과 migration도 계약 시험 대상이다

근거: [API](api-contract.md)는 unknown field/enum, OpenAPI snapshot을 다루고 [복구](recovery.md)는 current/직전 minor, expand→contract를 정한다. 이 원칙은 적절하다. 남은 부분은 실제 DB schema·agent command·outbox/report event·runtime capability 간 지원 조합과 오래된 backlog 처리다.

보완안: 같은 protocol major 아래 server/worker/agent/SDK의 지원 조합표와 versioned fixture를 둔다. 새 필드/enum 수신, 이전 outbox replay, 롤링 업그레이드 중 old worker claim, DB migration 중 old binary의 읽기/쓰기 여부를 지정한다. 보안 의미가 바뀐 명령은 unknown 필드를 무시해 실행하지 말고 명시적으로 거절한다. 호환 범위를 넘긴 agent의 새 admission은 막되 기존 실행 관측·stop의 보장 방법을 업그레이드 순서로 정한다. 이미 처리한 원장 의미는 schema upcast로 덮어쓰지 않는다.

검증 기준: 지원 조합별 submit/observe/stop/report 왕복, 오래된 event replay, expand 단계의 구버전 공존, contract 전 구버전 제거 확인, forward recovery. API snapshot diff만 통과했다고 DB/agent 호환 완료로 처리하지 않는다.

### SA-07 — kubeconfig gateway를 별도 보안·호환 경계로 취급한다

근거: [클러스터 접근 계약](cluster-access.md)은 이미 endpoint allowlist·응답 투영·scope cursor·회수를 정했다. ‘발급 파일에 namespace를 적는 기능’보다 큰 작업이며, Kubernetes 조회 프로토콜의 일부를 안전하게 제공하는 계층이다. 범위는 좋지만 R-07 한 행이 구현 비용을 작게 보이게 할 수 있다.

보완안: Identity의 AccessLease/정책 판정과 Kubernetes discovery/list/watch/log transport를 분리하고, gateway의 동시 stream·buffer·upstream 연결·인증 cache 예산을 API와 격리한다. upstream 장애가 제품 제출/취소 API의 thread/connection pool을 소진하지 않게 한다. namespace 전체 native 접근과 개인 객체 gateway 접근은 별도 capability로 유지하며, 구현 편의를 위해 개인 격리를 생략하지 않는다.

Kubernetes는 watch 이력 만료에서 `410 Gone`과 relist 복구를 요구하고, RBAC resourceNames 기반 list/watch에는 이름 selector 제약이 있다. 따라서 자체 scope cursor가 kubectl resourceVersion/continue와 어떻게 대응하는지, scope 변경 시 언제 stream을 끊고 재조회하는지 실제 client로 시험해야 한다. [Kubernetes API 개념](https://kubernetes.io/docs/reference/using-api/api-concepts/), [RBAC resourceNames](https://kubernetes.io/docs/reference/access-authn-authz/rbac/).

검증 기준: AC-01~07에 더해 페이지 경계·빈 결과·watch 이력 만료·scope 변경·객체 이름 재사용·느린 reader·upstream 장애 시험. 구현을 lease/token, 조회 DTO, list/watch/log, 회수/복구의 작은 변경으로 나눈다. kubeconfig 요구는 유지하며 전체 Kubernetes proxy 지원으로 범위를 넓히지 않는다.

### SA-08 — 확장 경로와 확장성 검증은 다르다

근거: [복구 §규모와 운영 통과 입력](recovery.md)은 profile·SLO가 아직 미정임을 명시한다. API/worker replica 증설은 가능한 방향이지만 DB locks·connections, agent watch fan-out, gateway stream, 원장 증가가 실제 상한이 될 수 있다. 현재의 2 GPU 테스트 환경으로 대규모 제어 트래픽 처리량을 추정하지 않는다.

보완안: 현재/성장/상한 profile 각각 사용자·프로젝트·cluster·동시/대기 작업·rank·보고 Hz·stream·payload bytes·보존 기간을 표로 고정한다. 대략 보고량은 `활성 rank 수 × rank당 보고 Hz`, 일일 원본 bytes는 `초당 event 수 × event bytes × 86,400`으로 산정하되 index/복제/재전송·진척 이외 사건 비용을 별도로 측정한다. 팀이 합의한 입력 없는 임의의 사용자 수나 처리량을 지원 한도로 발표하지 않는다.

검증 기준: 실제 PostgreSQL+fake event 생산으로 API p95/p99, lock wait, queue age, 취소 수락 지연, 회복 drain 시간, CPU/RAM/DB I/O를 측정한다. API/worker 1개와 복수 replica를 비교해 병목과 효과를 기록한다. 이 시험은 많은 실제 GPU 없이 가능하지만 GPU 종료·분산 학습 호환을 증명하지 않는다. 필요가 확인된 경계부터 최적화/독립 배포를 검토한다.

### SA-09 — 실제 집행 안전성은 여전히 출시 차단 사항이다

[실행 계약 §v0.2 집행 공급자](execution-contract.md)의 offline deadline·RuntimeReleased 공급자는 아직 검증되지 않았다. 별도 enforcer 프로세스라는 이름만으로 agent/노드/control-plane 공동 장애에서 독립성이 생기지 않는다. 현재 문서는 이 한계를 솔직하게 표시하고 있어 좋은데, 모듈화 검토 통과가 이 gate를 없애지는 않는다.

기존 DR-08/T-07·10을 유지하고 실제 지원 장애 범위·관측 출처·권한·실행 경계의 grant 재검증을 구체화한다. 주 agent 중지·K8s 단절·node 단절·늦은 create에 대한 결과를 구분한다. 로컬 DB/fake 개발을 막지는 않지만 실제 GPU 안전 검증과 운영 완료로 표시할 수 없다.

## 4. 보완 순서와 다음 세션

1. **코드 구조/schema 고정 전:** SA-01 command 식별, SA-02 lock/isolation, SA-03 모듈 public port/UoW/import 표를 본 계약에 반영하고 서로 대조한다. 사용자의 검토 의견을 반영한 뒤 구현한다.
2. **worker/agent 설계 구체화:** SA-04 spool/ACK, SA-05 처리 예산, SA-06 호환 조합을 문서와 기존 티켓 수용 기준에 연결한다. 처음부터 새로운 분산 시스템 여러 개를 도입하지 않는다.
3. **실제 통합·출시:** SA-07 접근 gateway, SA-08 성능 profile, SA-09 집행 공급자를 실제 시험으로 확인한다. 혼합 arm64/amd64 멀티노드 GPU 호환은 별도의 기존 PoC gate다.

핵심 규칙 시험은 예제뿐 아니라 상태 전이 순서/중복/장애 조합으로 검증한다. ‘active attempt는 최대 하나’, ‘반환 증거 전 예약 해제 금지’, ‘같은 논리 효과/원장 중복 없음’, ‘철회 후 새 권한 부여 금지’를 불변 조건으로 둔다. 단순 mock 호출 횟수나 요구사항 267개 행의 존재로 검증을 대체하지 않는다.

이번 산출물은 검토서와 인계·티켓 보완 연결이다. 위 보완안을 원래 계약에 모두 적용하거나 해결했다고 표시하지 않았다. 제품 코드 작성·설치·클러스터 변경·GPU 작업·성능 시험은 수행하지 않았다.
