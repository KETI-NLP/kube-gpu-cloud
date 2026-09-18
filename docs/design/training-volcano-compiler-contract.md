# v0.49 학습 Job·Volcano PodGroup compiler

v0.50 후속: [API·worker 제어 연결](volcano-training-control-contract.md)을 구현했다. 아래는 v0.49 compiler 자체의 범위이며 실제 gang 학습 수용은 계속 후속이다. PodGroup resource quantity의 API 정규화 동등 비교를 추가했다.

2026-09-18 / T-VOL-01. [학습·추론 공통 역할](volcano-training-integration.md)의 첫 구현이다. **manifest 생성·신원/소유 관계 검증만 구현했으며 실제 학습 adapter 전환·gang 실행은 아직 하지 않았다.** 기존 실제 DDP 시험은 계속 기존 Job 경로의 증거다.

## 선택과 이유

Volcano1.15.2의 PodGroup 한 개에 기존 rank별 batch/v1 Job 두 개를 연결한다. 기존 DdpJobs의 이미지·torch/NCCL 명령·보안·rendezvous 규약을 재사용하고 VolcanoJob controller의 별도 retry/lifecycle까지 한 번에 바꾸지 않는다. 기존 profile이 schedulerName만 바뀌어 자동 전환되는 일은 없다. 새 profile은 `ddp-volcano-plan-v1`이며 PlannedNotAdmitted, execution_enabled=false, reservation_created=false다.

공식 [group annotation 상수](https://github.com/volcano-sh/apis/blob/v1.15.2/pkg/apis/scheduling/v1beta1/labels.go)와 [PodGroup controller](https://github.com/volcano-sh/volcano/blob/v1.15.2/pkg/controllers/podgroup/pg_controller.go)를 확인했다. 명시 `scheduling.k8s.io/group-name`이 있는 Pod는 일반 Pod용 자동 그룹 생성 경로를 건너뛴다. 저장소의 설치 lock에 고정된 Volcano YAML hash와 그 PodGroup schema(minMember/queue/minResources)를 대조했다. 이번에 Kubernetes server-side dry-run을 실행한 것은 아니다.

## 생성물·고정 정책

[compiler/validator](../../packages/agent/src/gpu_platform_agent/training_volcano.py)는 Kubernetes API 호출 없이 기존 DdpConfig와 운영자가 고정한 QueueBinding을 입력받는다. 초기 smoke-only profile이며 checkpoint/report/restore·추가 hold는 새 학습 profile에 아직 연결하지 않는다. 기존 학습의 해당 기능은 유지한다.

| 항목 | 결과 |
|---|---|
| PodGroup | `scheduling.volcano.sh/v1beta1`, minMember2, queue 명시, GPU2/CPU4000m/RAM8192Mi 최소 총량 |
| rank별 Job | 기존 GPU1/CPU2000m/RAM4096Mi requests=limits, deadline1..60초, 각기 고정 hostname/architecture nodeSelector |
| Pod template | schedulerName=volcano, 같은 group-name/queue-name annotation, 기존 rank label·보안·scratch·token automount=false 유지 |
| Service | 기존 headless rendezvous selector/port/publishNotReadyAddresses 유지 |
| QueueBinding | cluster UID/namespace UID·Queue 이름/UID. 임의 사용자 queue 선택이 아니라 운영 설정이며 현재 Queue Open/UID 별도 확인 필요 |
| TrainingPlan | canonical 불변 bytes, body 조회는 복사본, compile 재현 대조로 resource/queue/image/권한/annotation 변조 거절 |

nodeName으로 scheduler를 우회하지 않는다. Queue 이름은 제한된 DNS label만 지원한다. PodGroup minResources는 현재 고정 두 rank의 requests 합이며 실제 배치 시작·GPU 할당을 의미하지 않는다. Pending 상태를 GPU 사용량으로 발행하는 코드가 없다.

## 생성 순서·UID graph

T-VOL-02 adapter의 예정 순서는 중앙 quota/Credit 승인→Queue/namespace/node UID 현재 확인→PodGroup 생성 또는 동일 intent 결과 재조회→PodGroup UID pin→Job/Service 소유 관계 결합→생성/관측이다. 이 순서의 실제 I/O/outbox는 이번에 구현하지 않았다.

`validate_plan`은 신뢰된 config/QueueBinding으로 다시 생성한 bytes와 비교한다. `bind_group`도 같은 검사를 거친 뒤 별도 create/read로 얻은 PodGroup UID와 현재 object를 대조한다. 가상 UID를 생성하지 않는다. Service와 두 Job의 ownerReferences는 같은 PodGroup의 정확한 UID를 가리키며 controller=false/blockOwnerDeletion=false다. Pod는 각 Job controller UID를 가리킨다. 원본 plan과 새 bound plan은 별도 bytes다.

`validate_graph`는 trusted config/QueueBinding, PodGroup·Service·Job·Pod의 pin을 대조한다. 모든 두 rank/6개 서로 다른 UID, namespace·owner·rank/group annotation·scheduler·노드·명령/image·보안·자원 envelope를 검사한다. root PodGroup 삭제나 replacement, 한 rank 누락, privileged/capability 추가, GPU 증가를 거절한다. Queue의 현재 Open 검사는 별도 `validate_queue`이고 원격 cluster/namespace/node 실측 및 최종 admission은 후속 adapter가 함께 수행해야 한다.

성공은 GraphObserved다. Pod phase가 Pending/Running/Failed여도 이 함수는 실행 성공·종료·물리 반환·Credit 정산을 승인하지 않는다. 취소 시 deadline 단축, late create·Job/Pod 재생성·finalizer/모든 rank 정리, PodGroup 삭제에 따른 GC는 T-VOL-02의 상태 모델에서 별도로 처리한다. 한 Job을 root owner로 삼아 다른 rank를 조기 삭제하지 않는다.

## 검증·후속

[시험](../../tests/test_training_volcano.py)은 기존 DDP 명령/구성이 바뀌지 않음, 총량·gang·architecture·immutable plan, namespace/Queue/UID/owner 교체, 자원/보안 변조·rank 누락·deadline/이름 검사를 포함한다. [증거](../evidence/nri-training-integration-2026-09-18.json)에서 관련 기존 DDP/checkpoint/rendezvous/serving 계획 회귀와 신규 결과를 구분한다.

다음 T-VOL-02는 명시 backend/profile 등록, 현재 권한/quota/Credit 승인·namespace RBAC·PodGroup/Job/Service durable intent·조회/취소/전체 반환을 연결한다. 추가 CRD/controller 설치가 필요한 경로를 선택하지 않았다. 필요한 PodGroup RBAC는 구체 diff와 scope를 만들고 기존 승인 범위와 대조한다. T-VOL-03은 먼저 실제 GPU0 CPU gang 대기/해제·장애, 이후 승인된 고정2GPU DDP/checkpoint/report 시험이다. 현재 compiler 통과를 Volcano 학습 실측으로 계산하지 않는다.
