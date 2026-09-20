# 사용자 멀티노드 학습 API·회계 연결 — v0.77

v0.78 후속: [rank별 저장소·Secret](user-training-references.md)을 연결했다. 아래 참조 없음 제한은 v0.77 당시 이력이며 현재 SDK/checkpoint 경계는 [후속 계약](user-training-reporting-plan.md)을 따른다.

2026-09-20 KST, 기반 `bf1e178`. UW-TRAIN-API와 UW-TRAIN-ACCOUNT를 [v0.76 실행 커널](user-training-kernel.md)에 연결했다. 사용자의 image/argv를 유지하고 Volcano Queue/PodGroup으로 두 노드의 학습을 배치한다. Python API/CLI만으로 등록·제출·시작·조회·취소할 수 있다. 이번 수용은 임시 PostgreSQL·로컬 HTTP·SQLite·주입 Kubernetes API이며 실제 torchrun/GPU 수용은 후속이다.

## 공개 범위

`torchrun-v1`, 정확히 2개 노드, rank별 GPU 0~4·process 1~4·CPU≤32000m·RAM≤128GiB, 실행≤60초다. CPU 학습과 NVIDIA GPU 학습은 각각 별도의 training route를 요구한다. storage/Secret·SDK reporting·checkpoint는 이 capability에서 거절한다. 임의 노드 수, 장시간 학습, 자동 재시도/다른 agent 이전은 후속 capability다.

| 경계 | 구현·입출력 |
|---|---|
| 공용 계약 | [training_routes.py](../../packages/contracts/src/gpu_platform_contracts/training_routes.py): `user-training-route-v1`, `user-training-group-v1`; 서버와 agent가 공유 |
| 운영자 초안 | [user_training_route.py](../../packages/agent/src/gpu_platform_agent/user_training_route.py): 검증한 config의 hash·Queue·rank·GPU capability·기한을 새0600 파일로 출력; credentials 읽기/접속 없음 |
| 등록 | `POST /api/v1/agents`, `gpuctl agent register --routing FILE`; runtime=`kubernetes-user-training-experimental`, training route 필수 |
| 사용자 시작 | 기존 `POST /api/v1/user-workloads/{id}:start`, Python client의 기존 start, `gpuctl user-workload start`; If-Match와 Idempotency-Key 필수 |
| 중앙 실행 | [user_execution.py](../../packages/server/src/gpu_platform/application/user_execution.py): 현재 권한·정책·route 선택, quota/Credit·불변 실행 연결·outbox를 같은 트랜잭션으로 확정 |
| agent 실행 | 기존 agent CLI backend 선택과 [UserTrainingJobs](../../packages/agent/src/gpu_platform_agent/user_training_jobs.py); route/config/Queue/nodes 재대조 후 커널 실행 |
| 관측/정산 | [user_training_evidence.py](../../packages/server/src/gpu_platform/adapters/postgres/user_training_evidence.py): group 신원·rank 자원·반환 증거 검사 후 기존 observation/usage/ledger/Credit 경로 |
| DB | [migration046](../../packages/server/src/gpu_platform/adapters/postgres/migrations/046_user_training_execution.sql): coordinator·runtime·route 제약 및 `control.user_training_pins` |

`GET /api/v1/usage`도 사용자 학습/CPU·예약/추론 coordinator의 execution_mode를 표현한다. API/OpenAPI와 CLI는 기존 사용 방식을 확장한다. 별도 학습용 결제 API나 웹 UI를 요구하지 않는다. Credit은 운영자가 배정하는 내부 사용 예산이며 현금 결제와 연결하지 않는다.

## 선택·권한·불변 데이터

운영자는 project별 agent에 pool/scope/namespace UID, config SHA256, Queue 이름/UID, rank0·1의 서로 다른 node 이름/UID/architecture, GPU class/resource, 자원 상한과 valid_until을 등록한다. 유효한 후보가 정확히 하나여야 한다. 후보 없음·중복·비활성·만료는409, 잘못된 계약/runtime은422다. 일반 CPU route와 legacy Volcano 시험 agent는 사용자 학습 후보가 아니다.

사용자는 agent ID·Kubernetes UID·정책을 start 요청으로 지정하지 않는다. 소유자/manager 권한과 제출자의 현재 submit 권한, 제출 이후 철회 기록, 현재 정책을 검사한다. grant 시작 창 전체가 policy/route 유효기간에 포함돼야 한다. worker의 Authorize 전 재검사도 같은 선택 agent에 한정한다. Stop은 신규 실행 허용 여부와 분리해 원래 agent에 전달한다.

`user_workload_executions`는 submission·policy revision·workload·attempt·agent를 결합한다. coordinator=`user-training`, execution_mode=`kubernetes-user-training-experimental`, 회계 kind=`user-torchrun`이다. agent route와 attempt의 agent_id는 DB에서 불변이다. 등록 변경 대신 별도 route를 등록할 수 있지만 기존 실행을 이전하지 않는다.

`user_training_pins`는 attempt별 config/compiled/revision/policy hash, namespace UID, PodGroup/Service/NetworkPolicy UID, rank별 Job UID·최대1 Pod UID를 고정한다. 알려진 UID의 교체·삭제와 이력 삭제를 DB에서도 거절한다. 아직 관측되지 않은 UID는 뒤에 채울 수 있다. compiled hash는 인증된 agent의 compiler 산출물 주장과 이후 일관성을 검증하며 중앙 서버가 독립 재컴파일하거나 실제 장치를 측정했다는 뜻이 아니다.

## 상태·quota·내부 Credit

1. AwaitingAdmission 또는 유효한 Reserved에서 start한다. 기존 미전송 준비 예약은 반환하고 실행 예약으로 **원자 전환**한다. 어느 단계든 실패하면 이전 예약·예산 상태를 유지한다.
2. 양 rank 전체 자원을 quota에 예약하고 `user-torchrun` 요율·내부 예산으로 Credit hold를 만든다. 멱등 재시작 요청은 같은 영수증을 반환한다. 모호한 agent나 부족한 예산 때문에 부분 실행/outbox가 남지 않는다.
3. submission의 state는 ExecutionRequested를 유지하고, 실행은 `execution.phase`의 실행/중지 상태를 거쳐 Finished로 진행한다. 취소 의도는 `execution.desired=Cancel`이다. 양 rank의 suspended 생성·조건부 활성화·공통 deadline·peer Stop은 기존 커널을 따른다. 두 Job 활성화는 원자 트랜잭션이 아니다.
4. rank별 Pod UID를 allocation ID로 사용한다. 각 구간의 GPU/CPU/memory는 승인된 **rank당 요청량**과 정확히 같아야 한다. 실제 관측된 시작·종료 구간을 합산하고 기존 정수 원장/요율로 정산한다. GPU 이용률 기반 측정이나 제품 성능 측정으로 해석하지 않는다.
5. 한 rank만 종료했거나 다른 rank의 신원·종료가 Unknown이면 예약과 Credit hold를 유지한다. 전체 release는 양 rank의 명시 반환과 고정 Pod별 종료 구간 또는 미실행 증명을 요구한다. Pod가 없으면 never_started를 명시해야 한다. 객체 부재만으로 반환하지 않는다.
6. Pending 상태로 한 번도 할당되지 않은 Pod의 미실행 증명은 기존 Volcano 판정에 따른다. 회계 worker가 아직 처리하지 않았더라도 이미 수신한 실행 관측의 Pod를 미실행으로 바꾸지 못한다. 수신된 동일 allocation의 시작·확정 종료 시각도 바꾸지 못한다. 이 경우 GPU 사용시간을 만들어 청구하지 않는다.
7. 모든 반환 증거가 수용되면 quota/Credit을 해제하고 정산한다. 통합 fixture의 rank0 1초+rank1 3초, 각 GPU1은 GPU4,000ms·4,000μC로 정확히 한 번 정산한다. 이 값은 시험 요율이며 실제 청구 결과가 아니다.

## 관측·장애 복구

| 상황 | 동작/검증 |
|---|---|
| 중복 start·예약 전환 동시 요청 | 하나의 실행 연결/hold/outbox; 같은 키는 같은 결과, 오래된 revision은412 |
| 권한/정책 철회·route 비활성/만료 | 신규 Authorize 차단, 원래 attempt 중지; 다른 후보에게 전송하지 않음 |
| 관측 ACK 응답 유실·journal 재시작 | 같은 source/seq/body는 기존 ACK; 다른 body는409. 기존 Job 재생성 및 중복 ledger 없음 |
| seq2가 seq1보다 먼저 도착 | 신원 pin을 유지하면서 오래된 빈 초기 관측 수용, 연속 ACK gap 해소 |
| rank/공유 객체 UID·hash·자원 위조 |409/422; pin·execution_objects·관측·예약·Credit·원장 변경 전체 rollback |
| 부분 종료·Pod/Job/shared UID 불명 | 종료된 peer와 별개로 전체 hold 유지; 자동 반환/이전 금지 |
| global release와 rank 증거 불일치 | release 거절; 음성 증명과 기존 사용 구간의 충돌도 거절 |
| 정리 | 전체 release 이후 rank Job/Pod → Service → PodGroup → NetworkPolicy의 UID 조건 정리 |

중앙 관측은 인증된 agent의 Kubernetes API 관측을 신뢰한다. root/agent credential 탈취까지 독립 검증하는 장치 측정 시스템은 아니다. 수신 구간 일관성 검사는 현재 attempt의 관측 이력을 조회하므로 장시간·고빈도 capability를 열기 전에 사실 요약/색인과 부하 수용을 검토한다. 현재 로컬 agent transport의 loopback 범위도 유지한다. OIDC/원격 운영 transport·HA·독립 GPU 측정 수용을 이번 결과로 대체하지 않는다.

## 검증·환경·이어가기

[통합 시험](../../tests/test_user_training_execution.py), [증거/DB 불변 시험](../../tests/test_user_training_evidence.py), [route/초안 CLI 시험](../../tests/test_training_routes.py), [실제 HTTP CLI 시험](../../tests/test_user_training_cli.py), [044/045 업그레이드 시험](../../tests/test_agent_routes_upgrade.py), [검증 JSON](../evidence/user-training-execution-2026-09-20.json)을 따른다. 기존 CPU·Volcano·quota/Credit·장애 경계를 함께 회귀 검증한다. 전체 suite는 수집과 관련 시험 실행을 구분해 기록한다.

이번 실제 클러스터 접속/변경·GPU/torchrun 실행0이다. 개발 호스트에서 새 `/tmp/gputest-*`만 사용하며 과거 DB26개를 시작하거나 migrate하지 않는다. workstation1/Longhorn은 [v0.75 관측](../evidence/storage-readiness-2026-09-20-v075.json) 이후 재관측하지 않았다. 디스크 복구·스토리지 건강·실제 GPU 통신은 미확인이다.

| 다음 티켓 | 구현 및 수용 기준 |
|---|---|
| UW-TRAIN-REF | 승인된 rank별 PVC/PV·Secret, RWO/RWX·mount/key·UID 경계. CPU 참조 처리 재사용 전 다중 노드 제약을 검토하고 권한·취소·정산을 함께 검증 |
| UW-TRAIN-REPORT | 사용자 SDK/report·checkpoint 전달, producer/attempt/rank ACK와 복원 lineage·잔여시간·예산 검증; 지원 없는 사용자 프로그램에도 기본 실행 가능 |
| UW-TRAIN-LIVE | host/storage/네트워크·node/GPU 준비 상태 재확인 → 범위가 정해진 실제 CPU torchrun/gloo → GPU all-reduce; 두 프로그램·취소/timeout/rank 손실·정산/정리 증거 |
| UW-04b/R-04 | 사용자 LWS 추론, 독립 측정/fence와 실제 멀티노드 GPU 추론 수용 |
| 운영 | OIDC/HA·ETA 신뢰도·보존/부하 및 운영 배포 수용 |

## 요구사항 추적

| 기존 항목 | 이번 부분 증거 | 남은 수용 |
|---|---|---|
| UW-TRAIN-API/ACCOUNT | 전용 route·공개 API/CLI·불변 바인딩·전체 quota/Credit·취소/기한/회계·DB046 | 실제 사용자 torchrun/GPU 및 운영 배포 |
| FR-02/03/05/07/14/15/16/26/49/50/87 | UI 독립·권한/자원/시간·사용 구간·원장과 재전송 검증 | 참조/보고/복원·실제 격리/성능·운영 |
| NFR-01/03·UR-02 | 실패 원자성·Unknown 보존·재시작·DB 이력·계층 경계 | 부하/HA·다중 사용자 운영 |

원본268행과 동결 handoff의 완료 판정은 바꾸지 않는다. 현재 결과는 제한된 사용자 학습 경로의 로컬 통합 완료다.
