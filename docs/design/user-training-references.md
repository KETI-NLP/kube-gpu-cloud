# 사용자 멀티노드 학습의 저장소·Secret — v0.78

v0.80 갱신: 사용자 CP-1/2의 로컬 구현과 정확한 제한은 [checkpoint 계약](user-checkpoints.md)을 따른다. 아래 checkpoint=none/후속 문구는 해당 버전 당시 상태다. 실제 CSI/GPU 수용은 남는다.

v0.79 갱신: 선택형 사용자 SDK는 [보고 계약](user-training-reporting.md)을 따른다. 아래 reporting=none 제한은 v0.78 당시이며 checkpoint는 계속 후속이다.

2026-09-20 KST, 기반 `ef3d8f0`. UW-TRAIN-REF를 [학습 API·회계 경로](user-training-execution.md)에 연결했다. 사용자는 기존 논리 storage_id/secret_id와 mount/key를 요청하고, 운영자가 등록한 두 rank의 물리 참조와 현재 정책·route가 실행 범위를 결정한다. 실제 CSI mount나 GPU 학습 성공을 이번 로컬 검증으로 대신하지 않는다.

## 구현 및 모듈

| 책임 | 구현 |
|---|---|
| 운영자 물리 매핑·권한 | [training_references.py](../../packages/contracts/src/gpu_platform_contracts/training_references.py): `UserTrainingReferences`, rank별 ApprovedStorage, 그룹 공용 ApprovedSecret |
| 중앙 후보 선택 | [TrainingAgentRoute](../../packages/contracts/src/gpu_platform_contracts/training_routes.py)의 선택형 storage_grants/secret_grants. 두 rank 모두 필요한 읽기/쓰기·key 권한이 있는 후보만 시작 |
| 운영자 route 초안 | [user_training_route.py](../../packages/agent/src/gpu_platform_agent/user_training_route.py): config hash와 논리 권한만 출력; 물리 PVC/PV/Secret 이름·UID나 Secret 값은 route에 출력하지 않음 |
| 실행 설정 | [user_training_config.py](../../packages/agent/src/gpu_platform_agent/user_training_config.py): 선택형 references를 검증하고 원본 설정 hash에 포함. 개별 CPU rank 설정으로 권한을 복사해 재해석하지 않음 |
| binding/compiler | [UserTrainingJobs](../../packages/agent/src/gpu_platform_agent/user_training_jobs.py)가 요청된 논리 참조만 resolve해 기존 compiler에 전달 |
| 의존성 검증 | 기존 [workload_dependencies.py](../../packages/agent/src/gpu_platform_agent/workload_dependencies.py)의 UID·Bound·mode·claimRef·immutable Secret/version/key 검사 재사용. 공유 객체 GET은 한 검사 안에서 중복 제거 |
| 미실행 반환 | rank state 생성 이전 실패도 두 rank의 명시적 never_started 관측으로 전달. 확인된 미실행은 0 사용량으로 종료; 관측 불명은 계속 보류 |
| 보고 경계 | 사용자 training runtime의 legacy producer 등록은422. 전용 SDK/checkpoint capability는 [후속 계약](user-training-reporting-plan.md)으로 분리 |

실행 한도는 여전히 정확히2노드, rank별GPU0~4/process≤4·CPU≤32000m/RAM≤128GiB, 최대60초다. 보고·checkpoint 자동 전달은 아직 지원하지 않는다. 사용자가 output 경로에 파일을 쓰는 기능과 플랫폼이 checkpoint/복원으로 검증하는 기능은 구분한다.

## 데이터·권한 모델

운영자 config의 `references.storage`는 각 논리 storage_id마다 rank0과1의 매핑을 모두 요구한다. 각 항목은 storage_id, rank, claim{name,uid}, volume{name,uid}, access_mode, writable이다. 누락·중복·rank2·동일 이름/UID의 상충 매핑·다른 논리 ID로의 물리 객체 별칭은 거절한다. Secret 매핑은 그룹 공용이며 secret_id, object{name,uid}, resource_version, keys를 가진다. Secret 값은 설정에 넣지 않는다.

| 볼륨 배치 | 허용 조건 |
|---|---|
| rank별 별도 PVC/PV | ReadWriteOnce 또는 ReadWriteOncePod 등 매핑의 mode; 두 물리 객체를 서로 다른 논리 별칭으로 숨길 수 없음 |
| 두 rank 공용 읽기 | 같은 PVC/PV/UID/mode, ReadOnlyMany 또는 ReadWriteMany; 각 mount는 read_only=true |
| 두 rank 공용 쓰기 | ReadWriteMany이며 양 rank writable=true |
| 공유 ReadWriteOnce/ReadWriteOncePod | 읽기 요청이어도 두 노드 공유 매핑 자체를 거절 |
| ReadOnlyMany의 writable 권한 | config 단계에서 거절 |

동일 논리 storage_id가 rank별 별도 PVC에 매핑될 때 파일 내용까지 같다고 보장하지 않는다. 데이터 복제·분할 의미는 운영자와 사용자 프로그램의 계약이다. accessMode만으로 동시 writer 정합성, 사용자 파일 소유권, 실제 볼륨 접근 가능성 또는 데이터 내용 동일성을 증명하지 않는다.

route의 writable은 양 rank 권한의 교집합이다. 한 rank만 쓰기 가능해도 전체 작업의 쓰기 요청은 후보에서 제외된다. Secret key도 route와 config 양쪽에서 검사한다. policy에서 허용돼도 route가 허용하지 않으면 시작409이며 quota/Credit/outbox를 부분 생성하지 않는다. route에서 광고했지만 실제 config에 없으면 agent가 외부 생성 이전에 거절한다. 사용자가 start 요청에 물리 UID나 운영자 권한을 넣어 승격하는 API는 없다.

[참조 예제](../../examples/user-workloads/training-references.json)는 가상 이름/UID다. 실제 config의 `references`에 넣기 전에 인증된 cluster 조회로 관측한 값과 권한으로 바꿔야 한다. 기존 사용자 [training.json](../../examples/user-workloads/training.json)은 일반 설계 예제라600초/sdk-v1을 요청한다. 현재 실행 시험에는60초 이하·reporting=none·checkpoint=none을 명시해야 한다.

## 생성·활성화·회계

1. 현재 사용자/프로젝트 정책과 학습 route의 논리 참조 권한으로 유일 agent를 선택하고 기존 quota·내부 Credit 예약을 원자 확정한다.
2. agent가 route/config hash·spec·policy를 확인하고 모든 요청 참조를 고정 UID로 resolve한다. 사용하지 않은 운영자 참조는 compiler binding에 포함하지 않는다.
3. 공유 NetworkPolicy/PodGroup/Service 및 양 rank Job 생성 전, 양 rank 활성화 전에 참조를 다시 GET한다. PVC/PV의 Bound·Filesystem·mode·양방향 claimRef, Secret UID/resourceVersion/immutable/key를 확인한다. 하나의 검사에서 같은 공유 참조는 한 번만 GET한다.
4. 두 Job의 suspended 생성 barrier와 UID/RV 조건부 활성화를 유지한다. rank0 활성화 후 참조가 바뀌면 rank1 활성화를 막고 rank0에도 Stop을 시도한다. 두 Job 활성화는 다중 객체 원자 트랜잭션이 아니다.
5. 참조 오류 자체로 실행된 자원을 환급하지 않는다. 두 rank가 미실행임을 증명하거나 모든 실제 allocation이 종료돼야 반환한다. 실행 후 rank Pod 증거가 사라지면 quota와 Credit을 유지한다.
6. 설정·참조가 없거나 잘못돼도 기존 Stop/terminal 증거 처리에 그 참조의 정상화를 요구하지 않는다. 실행 이후 mount 변화의 지속 감시·즉시 fencing을 구현한 것은 아니다.
7. cleanup은 attempt의 Job/Pod·Service·PodGroup·NetworkPolicy만 정리한다. PVC/PV/Secret과 사용자 출력 파일은 삭제하지 않는다. 저장소 용량 요금은 추가하지 않았고, 기존 GPU/CPU/RAM allocation 구간·내부 Credit 규칙을 유지한다.

## 초기 실패·복구

기존 커널은 공유 객체/Job 생성 전 오류가 난 뒤 미실행 반환을 판단할 수 있었지만, rank state가 없으면 wire group이 없어서 중앙이 Run 상태의 반환을 거절했다. 이번에는 compiler binding은 존재하고 실제 rank state가 아직 생성되지 않은 반환에 대해 두 rank의 명시적 never_started를 보낸다. `bind_group`이 양 rank state를 내구 저장하기 전에는 Job을 생성할 수 없다는 커널 불변식에 근거한다. 초기 group_failed는 Failed로 종료하며 사용량을 만들지 않는다.

이 판단은 인증된 agent의 내구 intent 증거를 신뢰한다. Kubernetes에서 객체를 못 찾았다는 이유로 미실행을 선언하지 않는다. 공유 POST/Job 활성화 응답 유실과 UID 충돌은 기존 복구·Unknown 보존 규칙을 따른다. config의 참조 UID·권한·Secret 버전을 바꾼 채 같은 journal을 열면 거절한다. 교체 agent/config는 새 등록과 별도 journal이 필요하며 기존 실행을 임의 이전하지 않는다.

## 운영·보장 한계

추가 읽기 권한은 namespace PVC/Secret과 cluster PV의 `get`, 승인된 `resourceNames`로 제한한다. 참조 객체의 list/watch/create/patch/update/delete는 필요하지 않다. workload ServiceAccount에 API token이나 참조 수정 권한을 주지 않는다. 이번에는 RBAC를 설치하지 않았다.

UID GET과 Kubernetes의 이름 기반 volume/Secret 소비 사이에는 경합이 남는다. 승인 객체와 backing storage를 실행 종료까지 유지하는 운영 신뢰 전제가 필요하며, cluster-admin이나 다른 controller의 교체까지 막는 admission/fence를 제공하지 않는다. PV node affinity·CSI topology·mount 권한·fsGroup·CNI·실제 데이터 접근은 별도 실측 대상이다. 특히 workstation1의 디스크 복구와 Longhorn 정상화는 v0.75 관측 이후 확인하지 않았다.

Secret API 응답의 값은 의존성 검사 메모리에만 들어가고 binding·manifest·route·journal·관측·회계에는 넣지 않는다. 허용된 Secret을 받은 사용자 프로그램이 자체 로그로 출력하는 행위까지 막는 기능은 아니다.

## 호환·검증·다음 작업

신규 migration이나 registry dependency는 없다. 기존46 migration·45동결자료를 유지한다. route의 새 권한 필드는 기본 null이며 등록 시 제외돼 **기존 참조 없는 route와 등록 영수증의 요청 형태를 보존**한다. 기존 route는 자동으로 참조 권한을 얻지 않는다. API/Python/CLI의 제출·시작·취소 경로는 동일하고 OpenAPI에 선택형 권한 필드만 추가했다.

[매핑/실행/변조/복구 시험](../../tests/test_training_references.py), [API·정산·CLI·보고 차단 시험](../../tests/test_training_reference_execution.py), [검증 JSON](../evidence/user-training-references-2026-09-20.json)을 따른다. 실제 클러스터 접속·변경·GPU/torchrun·CSI mount 시험은0이며, 새 임시 DB와 주입 Kubernetes 응답으로 검증했다. 과거 DB26개는 상태만 확인하고 시작/migrate하지 않았다.

| 요구사항/티켓 | 이번 부분 증거 | 남은 수용 |
|---|---|---|
| UW-TRAIN-REF / FR-02/03/07/14/15/16/20/21/24 | rank별 논리/물리 매핑·권한 교집합·공유 모드·UID GET·compiler·API/CLI | 실제 CSI/권한/데이터 접근·운영 격리 |
| FR-29/49/50/87·UR-02 | 양 rank 미실행/종료 기반 반환·Unknown 보류·비파괴 정리·Secret 비보존 | 실제 GPU/partition/장애 수용 |
| UW-TRAIN-REPORT | legacy 보고 우회 차단과 별도 후속 계약 | 사용자 SDK producer/collector·ETA·checkpoint/복원 구현 |
| NFR-01/03 | 공용 contracts 재사용·기존 회계/CPU/SDK 경계 회귀 | 부하·HA·다중 사용자 운영 |

다음 구현은 [UW-TRAIN-REPORT/CHECKPOINT 계획](user-training-reporting-plan.md)의 첫 묶음이다. 실제 클러스터 수용은 [환경 기록](../evidence/storage-readiness-2026-09-20-v075.json)을 현재 상태로 다시 확인한 뒤 전용 비파괴 범위를 정해 진행한다. 원본 요구사항268행의 전체 완료 판정은 바꾸지 않는다.
