# CPU 자원 모델·Kubernetes Job adapter 계약 — v0.8 보완

2026-09-17. v0.7의 CPU adapter를 v0.8에서 실제 지정 클러스터로 검증하고 관측 시각·Pod 증거 보존을 수정했다. [실제 결과·실패 이력·후속 gate](cpu-cluster-validation.md)가 최신 검증 기록이다. `cpu_job_adapter=experimental-cpu-smoke-tested`, `kubernetes/gpu_execution/offline_deadline=false`다.

## 입력·정책·회계

`kind=cpu-smoke`, template `22222222-2222-4222-8222-222222222224` version 1, CPU pool `33333333-3333-4333-8333-333333333336`을 추가했다. 등록 agent의 runtime이 `kubernetes-cpu-experimental`이어야 한다. GPU 학습 profile과 CPU runtime의 교차 사용을 거절한다. 기존 `training`/fake 입력은 GPU>=1 규칙과 기존 의미를 유지한다.

첫 CPU envelope는 nodes=1, gpu_per_node=0, CPU=250 millicores, RAM=268435456 bytes, max_allocated_ms<=60000이다. CPU/RAM requests와 limits를 같게 하여 중앙 예약·회계 수량과 Job 상한을 일치시켰다. 이는 이전 CPU 준비안의 requests 100m/128Mi를 대체한다. 컨테이너는 고정 Python 명령으로 시작 메시지 후 20초 sleep하며 임의 command/Pod spec을 사용자 API로 받지 않는다. 이미지 digest는 운영자가 agent 설정에 고정한다.

새 CPU pool/physical 개발 cap은 GPU0/500m/512Mi/60초다. 기존 6계층 tenant/principal/team/project/pool/physical 예약을 그대로 적용한다. GPU 합계가 0이어도 CPU/RAM bucket을 잠그고 차감한다. 이 cap은 시험 설정이며 실제 잔여 CPU 용량의 자동 조사 결과가 아니다. 두 250m 예약 뒤 세 번째 요청은 기다린다.

관측 시각은 원격 I/O 완료 후 로컬 clock으로 기록한다. 원격 시각으로 관측 시각을 보정하거나 시각 검증을 완화하지 않는다. Pod UID를 allocation ID로 사용한다. 시작은 `PodScheduled=True`의 lastTransitionTime, 종료는 단일 컨테이너의 실제 terminated.finishedAt 증거다. GPU-ms는 0이며 CPU·메모리 시간과 workload 합집합 시간은 기존 정수 원장 규칙을 적용한다. PodScheduled/컨테이너 종료 시각이 없으면 추측하여 정산·반환하지 않는다. 이미지 pull 대기 중에도 관측한 scheduled 구간은 할당 시간에 포함한다.

workload의 execution_mode를 생성 시 저장한다. API 제출/취소/조회·감사와 quota/usage에서 fake와 experimental CPU를 구분한다. 프로젝트 usage의 mode가 혼합이면 `mixed`다. 집계와 mode는 한 SQL snapshot으로 조회한다. CPU evidence는 `kubernetes_api_observation`이며 실제 하드웨어 사용률 계측이나 클러스터 수용 시험 완료 표시가 아니다.

## 자연 완료와 취소 경합

runtime 관측에 선택형 outcome `Succeeded`/`Failed`를 추가했다. 최신 generation·desired=Run·모든 할당 종료와 반환 증거가 확인된 경우 workload lock 아래 ledger/예약 해제/Finished/outcome/감사를 commit한다. 빠른 작업이 Authorize ACK 전에 완료되어도 terminal 결과를 처리한다. cancel이 먼저 commit돼 desired=Cancel이면 취소가 우선하며 Stop 명령의 반환 증거까지 기다린다. 이미 Finished인 작업의 새 cancel은 409다.

Job의 DeadlineExceeded는 TimedOut으로 연결한다. 늦게 관측했더라도 실제 종료가 deadline 이전인 Complete는 Succeeded를 유지한다. deadline은 최초 Authorize에서 durable 저장하고 재전송/재시작으로 연장하지 않는다. Job activeDeadlineSeconds도 설정하지만 agent 단절/시계 역행/노드 단절에서 플랫폼 절대 deadline의 독립 집행을 보장한다고 선언하지 않는다.

## 모듈과 명령·효과 복구

- 중앙 application은 기존 Runtime/UoW port를 사용한다. Kubernetes 라이브러리나 원격 인증서가 server/client/CLI/SDK에 들어가지 않는다.
- `CpuJournal`은 command/effect hash, intent, deadline, Job UID, 관측한 Pod UID/구간, Stop tombstone과 spool을 관리한다. 기존 Journal의 신원·단일 writer·ACK·spool을 재사용하되 backend 식별이 다르면 실행을 거절한다.
- `CpuJobs`는 고정 manifest·신원 preflight·Job/Pod reconcile·UID cleanup을 담당하고 `KubernetesAPI` port를 주입받는다. `KubernetesHTTPS`는 stdlib HTTPS/JSON 구현이다. 테스트에서는 같은 port에 장애 주입 API를 연결한다.

처리 순서는 **SQLite intent commit → 외부 Kubernetes I/O → 관측 commit**이다. 외부 I/O 동안 SQLite transaction을 잡지 않는다. POST 전에 create_attempted를 내구 저장하고 Job UID는 응답/조회 직후, Pod UID는 관측 직후 별도 commit한다. list 실패가 이미 확인한 소유권을 지우지 않는다.

create 응답 유실 뒤 같은 이름/내용의 Job이 있으면 GET으로 복구한다. POST 시도 기록 뒤 404라면 재POST하거나 미할당 반환으로 처리하지 않는다. 첫 Job이 이미 실행되고 삭제됐거나 원래 요청이 뒤늦게 도착할 가능성이 있기 때문이다. 이는 가용성보다 중복 실행·조기 quota 반환 방지를 우선한 첫 구현이다. 실제 POST 전 crash도 모호성으로 남을 수 있으며 현재 자동 해제/운영자 강제 해제 API는 없다.

Stop은 외부 호출 전에 tombstone을 저장한다. 아직 POST를 시도하지 않은 작업은 미할당 반환이 가능하다. 이미 POST한 작업은 저장한 UID를 대조하고 JSON Patch의 UID/resourceVersion test 뒤 activeDeadlineSeconds를 1로 낮춰 controller 종료를 요청한다. suspend/resume으로 시작 시각을 재설정하지 않는다. Stop 뒤 늦은 Authorize는 새 Job을 만들지 않는다.

watch stream 대신 namespace 전체 Pod의 bounded relist를 수행한다(페이지 100, 최대 10페이지). label만으로 조회를 누락하지 않도록 owner UID를 대조하며, 알려진 UID 집합을 유지한다. 410/통신 단절/초과 목록은 성공으로 처리하지 않는다. watch resourceVersion 저장·stream 효율화는 후속이다.

## 반환 증거와 cleanup

첫 CPU 반환은 다음을 모두 요구한다: 등록한 Job UID/spec, Complete/Failed terminal condition, active/terminating=0, controller의 succeeded+failed 수와 관측 Pod UID 집합 수 일치, 이전에 관측한 모든 Pod의 존재·단일 컨테이너 종료 시각, 고정 resource/security envelope, 선택 node의 UID/Ready/schedulable 확인. Job 404·DELETE 응답·빈 Pod 목록은 반환 증거가 아니다. 예상 밖 재시작/컨테이너/Pod 변경은 거절한다.

이것은 신뢰하는 Kubernetes API의 증거다. 강제 삭제·오래된 node Ready 정보·노드 고립 상황의 물리 프로세스 종료를 독립 계측한 것은 아니다. 증거가 없거나 Job/Pod가 먼저 삭제되면 Unknown/예약 보류 또는 미완료 상태로 남으며 조기 해제하지 않는다. terminal Pod의 시작/종료 증거가 없는 이미지 pull 실패·미스케줄 취소는 자동 반환을 완료하지 못할 수 있다. 노드 agent/독립 종료 증거와 조사·회계 정정 절차는 후속 gate다.

v0.8 새 Job은 Pod template에 `gpu-platform.dev/terminal-evidence` finalizer를 넣고 관측 시 존재를 확인한다. 실제 취소 시 controller가 Pod 객체를 먼저 삭제하던 결함을 수정했다. 기존 v0.7 Job의 유실 증거를 소급 복원하지 않는다.

`agent cleanup --attempt`는 journal에 전체 반환 증거가 저장된 Job만 처리한다. 먼저 owner Job UID·관측한 Pod UID·현재 terminal 상태를 확인하고 UID/resourceVersion/finalizer 값 test 뒤 자기 finalizer만 제거한다. 전체 증거를 이미 저장했다면 부모가 없는 경우에도 알려진 terminal Pod를 정리할 수 있다. 다른 finalizer는 보존한다. 현재 UID 확인 후 DeleteOptions UID precondition + Foreground 삭제를 요청한다. cleanup은 API의 자원 삭제 요청이며 GC 완료를 기다리는 기능은 아니다. 최종 시험 보고서에서 잔여 Job/Pod를 별도로 재조회해야 한다. namespace/SA/ClusterRole 등 bootstrap 자원은 이 명령이 삭제하지 않는다.

## 인증·배치 경계

[설정 예제](../../examples/cpu-agent-config.example.json)는 명시 HTTPS endpoint/CA 파일과 SHA-256, owner-only SA token 파일, kube-system/실행 namespace/node UID, immutable image digest를 요구한다. 기본 kubeconfig·exec plugin·환경 proxy·redirect·TLS 검증 우회를 사용하지 않는다. token 파일은 요청마다 읽어 같은 파일 경로의 credential 교체를 허용하되 신원·배치 설정 변경은 journal의 config hash로 거절한다.

SelfSubjectReview 응답이 정확히 `system:serviceaccount:<namespace>:agent-execution`인지 확인한다. 첨부 관리자 credential은 이 경로에서 거절한다. 이 검사만으로 SA의 모든 RBAC가 최소 권한임을 증명하지 않으며 실제 allow/deny 시험을 별도로 수행해야 한다. API/worker/agent는 개발 호스트 loopback, 원격에는 CPU workload만 두는 실험 경계다. 운영 OIDC/원격 agent public transport는 아직 없다.

검토용 [bootstrap manifest](../../deploy/cpu-smoke-bootstrap.json)는 namespace/두 SA/Role·RoleBinding/제한 ClusterRole·Binding/ResourceQuota/LimitRange/default-deny NetworkPolicy를 포함한다. ClusterRole은 kube-system·시험 namespace와 workstation1의 **이름 지정 GET**, SelfSubjectReview만 허용한다. 기존 RBAC를 대체하지 않는다. workload SA token automount=false, namespace Pod Security restricted v1.35, Job non-root/읽기 전용 root/권한 상승 금지/capabilities drop ALL이다. v0.8 실제 시험에 적용한 후 정리했다. Role에는 자기 namespace pods/patch가 추가됐다. RBAC가 finalizer 필드로 권한을 제한하지는 않으므로 이 SA는 신뢰하는 전용 agent만 사용한다.

## 재현·다음 실제 시험

기존 agent가 등록되지 않은 로컬 project에서만 CPU agent를 등록한다. 프로젝트별 runtime 변경 API는 아직 없으며 기존 binding을 DB에서 임의 수정하지 않는다. [CPU 작업 예제](../../examples/cpu-workload.json)의 project ID도 해당 project로 맞춘다.

1. README 순서로 DB 005 migration/API/worker를 준비한다. `python -m gpu_platform_agent.main init --backend kubernetes-cpu-experimental --directory .local/cpu-agent`로 별도 journal을 만든다.
2. 실제 cluster/namespace/SA/RBAC·image digest를 검증해 설정 예제의 placeholder를 owner-only `.local/cpu-agent.json`에 채운다. 이미지에는 non-root로 실행 가능한 `python3`가 필요하다. bootstrap manifest의 충돌/권한 범위와 실제 자원 여유를 먼저 확인한다.
3. `gpuctl --token-file .local/operator.token agent register .local/cpu-agent --project PROJECT_ID --cluster-uid CLUSTER_UID --namespace gpu-platform-dev-p-cpu --key cpu-agent-001 --reason "CPU integration"`로 등록한다. CLI가 초기화된 신원의 runtime을 전달한다.
4. `python -m gpu_platform_agent.main run --directory .local/cpu-agent --kubernetes-config .local/cpu-agent.json`을 실행하고 `gpuctl workload submit examples/cpu-workload.json --key cpu-001`로 시험한다. `--once`도 지원한다. 이 명령은 실제 Job을 만들 수 있으므로 fixture 전용 명령으로 오해하지 않는다.
5. 종료/usage/로그·UID를 확인한 뒤 `python -m gpu_platform_agent.main cleanup --directory .local/cpu-agent --kubernetes-config .local/cpu-agent.json --attempt ATTEMPT_ID`와 명시 cluster 조회로 잔여를 확인한다. 단기 credential 만료/회수와 bootstrap 정리도 기록한다.

위 명령의 python/gpuctl은 저장소 `.venv/bin/` 실행 파일을 사용한다. 실제 시험은 순차 1 Job, GPU0, 컨테이너 250m/256Mi, 60초 deadline, 검증 창 10분을 기본으로 한다. namespace quota 2 Pods/500m은 controller 종료 지연을 위한 상한이며 추가 임의 시험 허용량으로 해석하지 않는다.

**현재 미확인/미수행:** NetworkPolicy data plane 강제·실제 token 만료/회전·node partition·독립 물리 반환·offline deadline·운영 HA는 남아 있다. 실제 인증·image pull·namespace/Job/Pod UID·정상 완료·취소·응답 유실 복구·GC 및 실패 시 Unknown 보존은 [v0.8 기록](cpu-cluster-validation.md)을 따른다. T-08c와 T-07 전체는 미완료다.

공식 계약 근거: [Kubernetes v1.35 Job 종료·Pod 교체 정책](https://v1-35.docs.kubernetes.io/docs/concepts/workloads/controllers/job/), [API list/continuation·일관성](https://v1-35.docs.kubernetes.io/docs/reference/using-api/api-concepts/), [SelfSubjectReview](https://kubernetes.io/docs/reference/kubernetes-api/definitions/self-subject-review-v1-authentication/). 공식 계약, fixture 결과, 실제 cluster 검증은 서로 구분한다.
