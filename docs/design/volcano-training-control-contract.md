# v0.50 Volcano 학습 API·worker·내구 제어 계약

v0.52 추가: [실제 agent·2GPU 정상/취소 수용](volcano-agent-live-validation.md)을 통과했고 native Job tracking finalizer와 core ServiceList 타입 생략에 대한 검증을 수정했다. 최초 미배치 취소는 여전히 terminal/반환 증거 미충족으로 보존한다. 아래 v0.50의 실제 미수용 문구는 당시 이력이다.

2026-09-18 / T-VOL-02. [compiler](training-volcano-compiler-contract.md)를 중앙 승인/agent 실행에 연결한 **실험용 smoke profile의 로컬 구현**이다. 실제 클러스터 설치·GPU 실행·Volcano gang 학습 수용은 이번에 수행하지 않았다. 기존 Job 기반 DDP v1~v5를 자동 전환하지 않는다.

## 사용자 API·CLI와 데이터

기존 `POST /api/v1/workloads`, validate·조회·cancel·진단 및 `gpu-platform workload submit/status/cancel`을 재사용한다. 새 kind=`ddp-volcano-smoke`, runtime=`kubernetes-ddp-volcano-experimental`, template=`22222222-2222-4222-8222-222222222227`/version1, pool=`33333333-3333-4333-8333-333333333342`다. 사용자 지정 Queue/명령·이미지·추가 파라미터는 허용하지 않는다. 2개 노드×GPU1/CPU2000m/RAM4Gi, 최대60초, epochs1, 공유 방식 exclusive로 고정한다. checkpoint/restore·Pod 보고·mandatory ETA는 아직 이 profile에 연결하지 않았다.

```json
{"project_id":"PROJECT_UUID","kind":"ddp-volcano-smoke","template":{"id":"22222222-2222-4222-8222-222222222227","version":1},"resources":{"pool_id":"33333333-3333-4333-8333-333333333342","nodes":2,"gpu_per_node":1,"cpu_millicores_per_node":2000,"memory_bytes_per_node":4294967296,"sharing":"exclusive"},"limits":{"max_allocated_ms":60000}}
```

[제출 예시](../../examples/ddp-volcano-workload.json)는 기존 CLI가 읽는 JSON 형식이다.

새 agent는 `python -m gpu_platform_agent.main init --backend kubernetes-ddp-volcano-experimental`로 별도 디렉터리에 초기화한다. 기존 CLI agent register가 runtime을 읽어 등록한다. 개발 설정은 기존 DdpConfig에 운영자가 확인한 `volcano_queue: {name, uid}`를 추가한다. cluster/namespace/node/image/Queue identity를 journal config hash에 고정한다. 기존 journal을 다른 Queue/이미지/backend로 재사용하지 못한다. 실제 UID를 예시 값에서 만들거나 추측하지 않는다.

새 [migration032](../../packages/server/src/gpu_platform/adapters/postgres/migrations/032_volcano_training.sql)는 agents.runtime/workloads.execution_mode/Credit rate kind 허용값을 추가한다. 기존001~031 migration·원장·실행 기록은 변경하지 않는다. 개발 bootstrap은 새 pool을 기존 GPU/DDP pool과 같은 physical quota bucket에 연결한다. 실제 보존 DB에 migration을 실행한 것이 아니다.

agent의 기존 group reference에 `scope.volcano={profile:ddp-volcano-smoke-v1,queue_name,queue_uid}`와 `podgroup_uid`를 추가했다. 중앙 `attempt_group_pins`는 scope 불변과 PodGroup UID의 최초 고정을 검사한다. GPU allocation은 해당 그룹의 Pod UID에 연결되어야 한다. 중복 UID, 루트 누락, Queue/PodGroup 교체, 다른 runtime의 Volcano 증거를 거절한다. 부분 rank 관측은 저장할 수 있으나 전체 반환으로 처리하지 않는다.

## 승인·quota·Credit

기존 submit 권한과 admission 시 현재 principal/membership·철회 검사를 사용한다. 별도 agent runtime 등록을 요구하며 기존 agent로 새 kind를 제출할 수 없다. tenant→principal→team→project→pool→physical quota와 공통 Credit transaction을 재사용한다. 기존 Credit enforcement opt-in 정책을 유지하며 새 kind의 rate binding이 필요하다. Credit 활성 tenant의 가격·기간 예산이 없거나 부족하면 grant/hold/quota를 함께 rollback한다.

8개 동시 승인과 같은 요청 재시도, wallet/principal budget 부족·가격 부재·physical cap 축소·권한 철회 시험을 수행한다. 새 pool이 별도 physical capacity를 만들지 않도록 기존 GPU/DDP alias와 공유한다. Queue Open은 추가 생성 조건이며 중앙 quota/Credit 허가를 대체하지 않는다.

사용량·반환은 기존 **실험용 Kubernetes API 관측** 규칙을 따른다. 각 rank의 실제 관측된 PodScheduled 시각과 terminal container 시각을 합산하고, 두 rank 모두 검증되어야 사용하지 않은 예약을 반환한다. PodGroup phase/gang 대기·단순404·NRI 관측을 GPU 물리 할당/반환 증거로 승격하지 않는다. 이 profile의 로컬 Credit 시험 통과는 독립 물리 사용량 계측·강제 deadline·partition 상황의 운영 수용을 뜻하지 않는다.

## 상태와 장애 처리

[VolcanoJobs](../../packages/agent/src/gpu_platform_agent/volcano_jobs.py)는 기존 CpuJournal/DdpJobs의 durable command, rank reconcile, outbox/ACK를 재사용한다. 별도 controller나 공유 임시 상태 서버를 추가하지 않았다.

| 단계 | 내구 기록과 외부 효과 | 실패/취소 처리 |
|---|---|---|
| Prepare | 명령/관측을 SQLite에 저장 | 아직 외부 자원을 생성하지 않음 |
| Authorize | 승인 자원/hash·start_before·deadline와 unbound plan 저장 | 새 profile의 고정 envelope만 허용 |
| PodGroup dispatch | 두 노드/namespace/Queue 확인→attempted commit→POST | commit 이전 실패는 미전송; 이후 불확실성은 GET만 허용 |
| PodGroup observed | UID와 compiler manifest 대조 후 bound rank/Service 저장 | UID/spec 변경 시 Unknown·생성 중단 |
| Service→rank0→rank1 | 각 attempted/UID를 기존 journal에 저장 | 매 생성에 현재 Queue/PodGroup·inventory gate 확인 |
| Running/Pending | 두 rank의 namespace/owner/group annotation/scheduler/security/resource 관측 | 대기만으로 allocation을 합성하지 않음 |
| Stop/deadline/한 rank 실패 | 각 고정 Job의 UID/resourceVersion으로 deadline1초 PATCH | Queue Closed여도 기존 Job 중지 경로는 유지 |
| terminal | 모든 rank 검증 후에만 group release=true | 부분 commit/관측 실패/누락/교체는 반환 보류 |
| cleanup | terminal 증거 확인→Pod finalizer→Job→Service→PodGroup | UID precondition, rank/Pod/Service GC 미완료 시 루트 삭제 보류 |

시간이 지난 생성 응답은 새 start window를 받지 않는다. Queue/PodGroup 확인 요청이 지연될 수 있으므로 원격 확인을 마친 뒤 attempted commit/POST 직전에도 원래 start_before/deadline을 재검사한다. 지연 중 승인 만료를 주입한 root/rank 두 시험으로 늦은 생성이 없는지 확인한다. PodGroup/Service 생성 응답 유실로 명시 오류를 관측하면 보수적으로 그룹을 중단하고 남은 GPU Job을 시작하지 않는다. 생성 직후 프로세스 종료로 오류 판정이 없었던 경우, 원래 deadline 안에서 같은 UID를 재조회하여 이어갈 수 있다. 두 경우 모두 POST 중복은 없다. 취소가 먼저 저장되면 늦은 Authorize가 다시 실행을 허용하지 않는다.

PodGroup 손실/교체 시 이미 고정된 정상 Job의 중지는 계속 시도하되 그룹 반환은 보류한다. Queue Closed는 새 생성만 막으며 terminal/Stop에는 Open을 요구하지 않는다. 미스케줄 Pod를 취소해도 종료 근거가 부족하면 Unknown을 유지한다. API 단절·kubelet 단절에서 물리 종료를 보장하는 독립 집행은 후속이다.

기존 단일 Job/기존 DDP 독립 복구 proof를 새 Volcano profile에 사용하면 `UnsupportedRecoveryProfile`로 거절한다. PodGroup/Queue까지 포함한 독립 recovery profile은 아직 없다. 수동으로 Unknown을 완료/환급 처리하는 우회 경로는 만들지 않았다.

## inventory·RBAC·운영 제한

기존 namespace inventory에 PodGroup list·attempted/UID/spec/missing 검사를 추가했다. 원장에 없는 PodGroup은 채택/삭제하지 않고 quarantine한다. 중앙 inventory scan/ACK는 새 podgroups count를 지원하고, 기존 scan의 digest를 유지하기 위해 생략된 필드를 삽입하지 않는다.

[RBAC 생성기](../../packages/agent/src/gpu_platform_agent/volcano_rbac.py)는 `python -m gpu_platform_agent.volcano_rbac --config FILE`로 추가 권한4개를 출력한다. 적용하지 않는다. [설치 검토](volcano-training-rbac-review.md)를 따른다. Queue 이름은 config 고정값이며 Queue 생성/수정/삭제 권한은 없다. 기존 전용 namespace의 Job/Pod/Service/identity 권한이 선행 조건이다.

실제 Kubernetes API는 resource quantity를 정규화할 수 있어 PodGroup의 CPU4000m↔4/RAM8192Mi↔8Gi는 정수·유리수 동등 비교로 검증한다. 자원 key 증가나 양 변경은 거절한다. 이 처리는 서버 dry-run 수용을 대신하지 않는다.

## 검증과 후속

[실행 장애 시험](../../tests/test_volcano_jobs.py), [중앙/CLI 시험](../../tests/test_volcano_control.py), [검증 결과](../evidence/volcano-training-control-2026-09-18.json)를 따른다. 신규와 기존 회귀·전체 수집 개수를 구분한다. 개발 호스트 임시 PostgreSQL/SQLite·loopback HTTP·Kubernetes 모의 API만 사용한다.

T-VOL-02의 smoke 제어 경로를 구현했다. 이후 실제 render/server dry-run·권한 대조→GPU0 CPU gang 대기/해제/취소 수용→환경/예산 조건을 갖춘 실제2GPU DDP를 진행한다. 새 profile의 checkpoint/report 확장·독립 group 복구·운영 deadline은 별도 검증이 필요하다. C-OBS 중앙 수신·내구 sink는 v0.49 설계 상태이며 이번 구현에 포함하지 않았다.

설계 근거: [Volcano gang](https://volcano.sh/docs/scheduler/plugins/gang/), [Kubernetes Job 종료와 deadline](https://kubernetes.io/docs/concepts/workloads/controllers/job/). 설치 버전은 기존 lock의 Volcano1.15.2이며 최신 문서의 기능 전체를 해당 버전에서 검증했다고 주장하지 않는다.
