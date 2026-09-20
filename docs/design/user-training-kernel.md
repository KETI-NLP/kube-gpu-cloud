# 사용자 torchrun 학습 실행 커널 — v0.76

v0.77 후속: 공개 등록/start·전용 route·중앙 quota/Credit·`user-training-group-v1` 연결은 [실행 계약](user-training-execution.md)에 구현됐다. 아래는 v0.76 당시 커널 범위/검증 이력이다.

2026-09-20 KST. 기반 `3382b34`. UW-02b/03b3-training의 **agent 실행 커널** 구현이며 공개 API/CLI 연결은 다음 티켓이다. Volcano는 멀티노드 학습과 추론의 gang scheduling에 사용한다. LWS는 별도 추론 그룹 수명 관리 경로다.

## 구현 경계와 모듈

기존 `torchrun-v1` compiler의 사용자 image/argv/환경 변수 계획을 Queue·PodGroup·Service·NetworkPolicy와 두 rank Job의 내구 실행으로 연결했다. 시험용 고정 학습 프로그램을 사용자 프로그램 대신 실행하지 않는다.

| 책임 | 파일 | 계약 |
|---|---|---|
| 제한 capability | [user_training.py](../../packages/contracts/src/gpu_platform_contracts/user_training.py) | 정확히 2node, rank별 GPU0~4·process≤4·CPU≤32000m·RAM≤128GiB, 실행≤60초 |
| 운영자 설정 | [user_training_config.py](../../packages/agent/src/gpu_platform_agent/user_training_config.py) | 구별되는 node 이름/UID·순서·architecture, Queue 이름/UID, cluster/namespace/scope/SA UID, config hash |
| 그룹 실행 | [user_training_jobs.py](../../packages/agent/src/gpu_platform_agent/user_training_jobs.py) | compiler, shared object intent/UID, 전체 생성 barrier, 활성화/중지/집계/정리 |
| rank 실행 | [user_training_rank.py](../../packages/agent/src/gpu_platform_agent/user_training_rank.py) | 기존 UserCpuJobs의 suspended Job 처리·조건부 활성화, 엄격한 Job/Pod 소유권·종료 증거 |
| journal | [cpu_journal.py](../../packages/agent/src/gpu_platform_agent/cpu_journal.py) | 기존 SQLite 단일 writer·FULL/WAL·command 멱등·Stop tombstone·관측 spool 재사용 |

기존 DdpJobs의 집계 함수를 재사용한다. CPU adapter에는 기본값 true인 `activation_allowed` 확장점만 추가했다. legacy Volcano smoke/checkpoint compiler·기존 고정 manifest·중앙 회계 계약을 일반 사용자 명세로 느슨하게 바꾸지 않았다.

새 runtime은 `kubernetes-user-training-experimental`, 로컬 group 관측은 `user-training-group-kernel-v1`이다. `initialize()`/Python 커널 시험에서만 사용한다. **공개 AgentRegistration·agent CLI backend 선택·user-workloads:start·중앙 GroupReference에 이 runtime을 추가하지 않았다.** 등록과 시작은422로 거절하고 회계/outbox를 만들지 않는 시험을 포함한다. DB migration·OpenAPI 변경 없음. config hash는 운영자 설정과 명령의 일치 증거이지, 사용자에게 실행 권한을 부여하는 서명은 아니다.

## 권한·입력과 데이터 모델

WorkloadSpec·PolicySnapshot 검증/정규화는 공용 계약과 기존 compiler를 그대로 사용한다. 현재 커널은 storage/Secret 참조·SDK reporting·checkpoint를 거절한다. CPU용 route를 GPU 권한으로 재사용하지 않는다. 지정 GPU class는 현재 `nvidia-full`/`nvidia.com/gpu`만 허용하며 CPU 설정은 두 값 모두 null이다. GPU0 실행은 CUDA image의 NVIDIA 기본 노출을 비활성화한다.

로컬 grant의 `user_workload`는 `spec`, `policy`, `configuration_sha256`를 담는다. 자원·project/pool·config hash가 일치해야 intent를 기록한다. compiler가 정책·image digest/architecture·네트워크·명령 인수·기한을 검사한다. grant의 resource_hash·remaining_ms≤60000·start_before는 기존 journal이 검사한다. 문자열의 `$`는 기존 compiler 규칙으로 처리하며 shell을 자동 삽입하지 않는다.

저장 state는 `manifest.ranks/service/podgroup`, `network_policy`, `binding`, `compiled_sha256`, `user_spec`, shared `*_attempted/*_uid`, rank별 `create_attempted/job_uid/pod_uids/activation_attempted/allocations`, 공통 `deadline_ms/start_before_ms`, `all_ranks_staged/group_failed`를 포함한다. compiled hash는 owner UID 결합 전 결정적 compiler 산출물의 hash다. 실제 Job/Service는 PodGroup UID ownerReference를 결합한 뒤 별도 manifest hash를 갖는다. 둘을 동일 hash로 해석하지 않는다.

중앙으로 전송할 차기 wire 계약은 아직 확정/공개하지 않았다. 이번 로컬 spool에는 사용자 argv/env 원문 없이 config/compiled hash와 group/rank UID·자원 구간·종료 증거 요약을 담는다. 로컬 journal에는 명령/spec 원문이 필요하며 기존0600·단일 writer 보호를 따른다.

## 생성·활성화·시간 규칙

1. 현재 agent SA·cluster/namespace/scope·workload SA·양 node UID/architecture/Ready/pressure/taint 및 Queue UID/Open을 확인한다. GPU 작업은 양 node의 allocatable 수량도 확인한다. 이 GET은 용량 예약이나 실제 장치 건강 증명이 아니다.
2. NetworkPolicy → PodGroup → Service를 생성한다. 각 POST 전에 intent를 fsync하며 UID를 journal에 고정한다. 무관한 기존 객체를 adoption하지 않는다. PodGroup UID가 Job/Service의 비-controller ownerReference가 된다.
3. 양 rank Job을 **suspend=true**로 생성한다. 어느 rank도 이 단계에서 활성화하지 않는다. 모든 rank를 확인한 뒤 barrier를 저장한다. 그다음 rank0, rank1 순으로 활성화한다.
4. 활성화 직전에 양 node/Queue/SA와 shared 객체 UID/spec를 재검사한다. JSON Patch는 Job UID·resourceVersion·suspend=true를 test하고, 공통 절대기한에서 남은 초를 floor한 activeDeadlineSeconds와 suspend=false를 원자 적용한다. 새 활성화/재시도 때 기한을 늘리지 않는다.
5. 두 Job의 활성화는 Kubernetes 다중 객체 원자 트랜잭션이 아니다. Volcano PodGroup minMember=2가 scheduling을 묶으며, 일부 활성화 뒤 오류가 나면 전체 그룹의 실패를 내구 기록하고 정상 peer에도 같은 cycle에 Stop을 시도한다. 이후 group_failed는 되돌리지 않는다.
6. 실행 중 시작 창30초 등이 끝났다는 이유만으로 정상 실행을 취소하지 않는다. 실행 제한의 절대 deadline으로 전체를 중지한다. 시작 창이 끝날 때까지 활성화가 확인되지 않은 rank는 시작하지 않는다.

생성/활성화 오류를 받은 경우 group 실패를 고정한다. 단일 CPU 경로의 명시적409/422 활성화 거절 재시도와 달리 **이 그룹 경로는 해당 rank를 다시 활성화하지 않는다**. 409/422는 미활성 증거에 사용할 수 있지만 timeout/5xx 뒤 suspended 상태만 보이는 경우는 늦은 PATCH 가능성 때문에 Unknown을 유지한다. 프로세스가 응답 수신 직후 죽은 경우에는 실패를 추정하지 않고 저장 intent와 GET 결과를 대조해 원래 기한 안에서 복구한다.

## 회계와 장애 복구

rank별 PodScheduled~container finishedAt 구간의 실제 요청 자원(GPU/CPU/RAM)을 수집해 합친다. 양 rank 모두 terminal Job/Pod 수와 종료 구간을 확인하거나, 활성화하지 않은 suspended Job의 미실행 증거를 확인해야 release_verified=true다. 취소·기한 초과·한 rank 종료 자체는 반환 증거가 아니다. generation/command/attempt 멱등은 기존 journal을 따른다.

**이번 커널 집계는 중앙 quota/Credit 정산 완료를 의미하지 않는다.** 사용량 구간은 구현했으나 새 runtime의 서버 수신·reservation/hold·원장 연결은 차기 티켓이다. 기존 CPU/Volcano 경로의 회계 회귀를 별도로 검증한다.

| 상황 | 처리·검증 기준 |
|---|---|
| POST 전 사망 | intent가 없으면 후속 생성 가능; 기존 객체를 발견하면 거절 |
| POST/활성화 응답 뒤 프로세스 사망 | journal 다시 열기·GET·UID/hash 확인, 중복 POST/활성화·deadline 갱신 없음 |
| 응답 유실 후 객체 없음 | 재생성/임의 반환 금지, Unknown 유지 |
| 일부 활성화 후 rank 오류 | group_failed 저장, 다른 rank Stop, 전체 terminal 전 보류 |
| node/Job/Pod/shared UID 또는 spec 충돌 | peer 중지를 시도하고 반환 불명 유지; 다른 node/agent로 이전 없음 |
| rank1 종료 증거 부족 | rank0 종료가 확인되어도 group 반환 불가 |
| 정리 지연/객체 교체 | UID 조건 삭제, Job/Pod 부재 확인 전 shared 객체 유지, 새 UID 삭제 금지 |
| journal spool 가득 참 | 초기 durable 관측 예약 실패 → 외부 생성 이전 rollback |

정리는 전체 반환 증거 이후 Pod finalizer·Job → 실제 Job/Pod 부재 확인 → Service 부재 확인 → PodGroup 부재 확인 → NetworkPolicy 순이다. namespace inventory는 기존 Job/Pod/Service 검사에 PodGroup/NetworkPolicy의 UID/spec/누락/미등록 객체 검사를 추가한다. 전용 namespace의 다른 객체는 자동 채택/삭제하지 않는다.

## 검증 및 실제 환경

[시험](../../tests/test_user_training_jobs.py)은 SQLite 재시작과 주입 Kubernetes API에서 수행한다. 정상·취소·timeout·양쪽 rank 실패, shared/rank 생성 및 활성화7지점의 process-death/timeout/객체 미확인, binding/policy 거절, 동작 중 시작 창 만료, 공개 API 차단, inventory와 정리를 검증한다. [검증 JSON](../evidence/user-training-kernel-2026-09-20.json)에 최종 수치와 원본 자료를 기록한다.

이번 세션에는 실제 클러스터를 조회하거나 변경하지 않았고 GPU/torchrun 프로세스를 실행하지 않았다. workstation1/Longhorn 상태는 [v0.75 읽기 관측](../evidence/storage-readiness-2026-09-20-v075.json) 이후 새로 확인하지 않았다. 과거 디스크 오류·CSI 정상화·실제 PVC mount 성공으로 해석하지 않는다. 기존 개발 DB26개는 상태만 확인하며 시작/마이그레이션하지 않는다.

## 다음 구현 티켓과 수용 기준

| 티켓 | 구현 | 완료 검증 |
|---|---|---|
| UW-TRAIN-API | 별도 training route 계약(Queue/rank/GPU/architecture/config/expiry), 등록·immutable attempt agent, coordinator 및 신규 migration, grant 결합, 공개 client/CLI | CPU route로 GPU 작업 시작 불가, 후보0/중복/만료 거절; 동시 시작·예약 전환·철회/Stop routing·다른 프로젝트 분리 |
| UW-TRAIN-ACCOUNT | typed group 관측·immutable rank/config/compiled binding 대조, 전체 자원 quota/Credit 예약·사용량 정산·진단 | 한 rank Unknown이면 hold 유지; replay/ACK 손실·server/agent 재시작에 중복 청구0; 양 rank 실제 구간 합과 정수 원장 일치 |
| UW-TRAIN-REF | rank별 승인 PVC/PV·Secret 논리 권한·UID 및 SDK/checkpoint capability를 별도 추가 | 다중 rank RWO/RWX 충돌·읽기/쓰기/key 거절, Secret 원문 유출0, 보고 ACK/복원 lineage·잔여시간·quota/Credit 연결 |
| UW-TRAIN-LIVE | 준비 상태 재확인 후 CPU torchrun/gloo와 실제 GPU 학습의 bounded 테스트 계획·전용 범위 | 두 사용자 프로그램·실제 all-reduce 결과, 취소/timeout/rank 손실, 양 노드 증거·회계/정리 확인; 합성 결과로 대체하지 않음 |

다음 세션은 UW-TRAIN-API와 UW-TRAIN-ACCOUNT를 한 묶음으로 진행한다. 커널 fixture의 envelope는 서버가 발행한 운영 권한이 아니므로 public schema의 runtime 문자열만 추가해서 공개하지 않는다. OIDC/HA·managed inference/LWS·독립 측정/fence·보존/ETA는 기존 계획의 별도 남은 항목이다.

## 요구사항 추적

| 기존 항목 | 이번 부분 증거 | 남은 수용 |
|---|---|---|
| UW-02b/03b3-training | 사용자 torchrun 계획→Volcano 그룹/rank 실행 커널·재시작/전체 중지 | 중앙 API/회계 연결, 참조/report/checkpoint, 실제 GPU |
| FR-02/03/05/07/14/15/16/26 | Python 모듈, 고정 신원·시간/자원 경계·durable 사용 구간 | 운영 신뢰/실제 클러스터 및 전체 제품 |
| NFR-01/03·UR-02 | 오류 시 보수적 반환·UID별 복구·CLI/UI 독립 구조 유지 | 부하/HA·운영 수용 |

원본268행 및 동결 handoff는 변경하지 않는다. 이 표는 kernel 부분 증거 연결이며 원본 요구사항 완료 판정을 올리지 않는다.
