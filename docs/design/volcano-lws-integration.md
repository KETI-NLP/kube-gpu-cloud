# v0.37 Volcano·LWS·vLLM 통합 계약

v0.38에서 [배포 초안·quota/Credit 사전 점검](serving-drafts-contract.md)을 추가했다. 아래 v0.37의 지속 API 미구현 표기는 당시 상태다. 현재는 Draft/Stopped 저장과 preflight만 구현했으며 실제 Active 그룹·예약·정산·endpoint는 여전히 후속이다.
2026-09-18. 사용자 요청으로 실제 멀티노드 추론을 우선 구현한다. 기존 엔진/스케줄러를 재사용하며, 플랫폼은 권한·정책·Credit·지속 의도·감사와 API/CLI를 담당한다. 기반 `c735f1d`.

Volcano는 학습·추론 공통 scheduler다. 이 문서는 추론에 먼저 연결한 범위를 다룬다. 기존 학습은 rank별 Job 기반이며 [학습 Volcano 통합 티켓](volcano-training-integration.md)은 별도 미완료다.

## 선택과 책임

| 계층 | 선택·소유 범위 | 이번 단계 |
|---|---|---|
| 사용자 제어 | Python API/client/CLI, 현재 project 제출 권한 | `POST /api/v1/serving-plans:validate`, `gpuctl serving validate spec.json` 구현 |
| 정책·회계 | 플랫폼 DB의 quota/Credit·시간·확정/미확정 원장 | 기존 구현 보존. 새 serving 원자 admission/정산 연결은 후속 |
| 배치 | Volcano1.15.2, 전용 Queue, PodGroup gang | SHA 고정 설치 완료, 실제 CPU gang 용량 대기·해제 검증 |
| 그룹 수명 | LWS0.10.0, leader+worker, replicas1/size2 | manifest compiler·UID 관측기·실제 worker 손실 후 전체 그룹 복구 통과 |
| 모델 추론 | vLLM0.29.0-cu129, TP1/PP2, mp | 이미지/모델 digest·revision 및 명령 고정. 아직 실행 미완료 |

Kueue와 Volcano를 같은 Pod의 이중 admission 경로로 연결하지 않는다. 이번 serving 경로는 플랫폼 승인→Volcano 배치→LWS 수명→vLLM 추론이다. 기존 Job/DDP adapter는 회귀 기준으로 유지한다. Kthena·KServe·Ray는 이번 최소 통합에 추가하지 않으며 필요 기능이 생기면 각각 채택 근거를 검토한다. 상시 inference가 유한 학습 작업의 ETA를 재사용하지 않게 한다.

공식 연동은 LWS의 gangSchedulingManagement.schedulerProvider=volcano와 PodGroup RBAC를 요구한다. workload는 LeaderCreated와 두 template 모두 schedulerName=volcano를 사용한다. nodeName으로 scheduler를 우회하지 않으며 서로 다른 고정 hostname/architecture selector를 둔다. [LWS 고정 릴리스 연동](https://github.com/kubernetes-sigs/lws/blob/v0.10.0/docs/examples/sample/gang-scheduling/README.md), [vLLM 고정 릴리스 예제](https://github.com/vllm-project/vllm/blob/v0.29.0/docs/deployment/frameworks/lws.md).

## 현재 실행 환경과 준비 판정

개발 호스트 san-Precision-5820-Tower/Python3.12.10. 실행 cluster는 local/RKE2 1.35.5, kube-system UID는 기존 pin과 일치한다. 2026-09-18 새 조회에서 workstation1(amd64/TITAN RTX), spark-6bd6(arm64/GB10)가 Ready·schedulable/GPU1씩이었다. workstation2는 Ready지만 cordoned·GPU 미광고이므로 대상에서 제외한다. 설치 전 Volcano/LWS/관련 serving CRD·controller 없음, 활성 GPU 요청 Pod 없음이었다. 이후 사용자 명시 승인으로 Volcano/LWS를 설치했다.

device-plugin의 읽기 전용 nvidia-smi 결과: TITAN RTX driver610.43.02,24576MiB 중33MiB 사용, GPU utilization0%; GB10 driver580.95.05·utilization0%, 메모리 값은N/A다. 이 순간 관측은 이후 GPU 예약이나 지속 점유 없음의 보장이 아니다.

공식 vLLM tag의 OCI index와 amd64/arm64 child digest를 조회했다. 두 architecture 이미지가 존재한다는 것과 실제 두 GPU에서 엔진이 동작한다는 것은 별도 검증이다. engine minimum compute capability와 실제 kernel/model/통신 조합은 [GPU 설치 문서](https://docs.vllm.ai/en/stable/getting_started/installation/gpu/)를 참고하며 실측 전 지원 완료로 표시하지 않는다.

workstation1 디스크 여유 약36.19GiB가 보수적 준비 기준 약39.42GiB보다 작아 GPU image pull을 보류했다. 실제 확장량은 미측정이며 기준 산식과 cluster 설치 영향은 [설치 검토서](volcano-lws-install-review.md)에 있다. 다른 노드의 여유 공간을 workstation1의 공간으로 합산하지 않는다. 기존 캐시는 삭제하지 않았다.

## API·데이터·상태

현재 계획 요청은 project_id, profile=qwen25-05b-lws-v1, max_allocated_seconds=60..1800(기본300)만 받는다. 임의 image/command/model URL/replica 수는 거절한다. 현재 인증과 project submit 권한을 매번 검사한다. 계획은 저장하지 않으며 quota 예약·Credit hold·outbox·operation·서비스·endpoint를 만들지 않는다. 동일 요청 재시도에도 DB 상태가 변하지 않는다. `state=PlannedNotAdmitted`, execution_enabled=false, reservation_created=false, credit_quote=null, endpoint=null을 반환한다. capability serving=false를 유지하고 serving_plan_validation만 별도로 표시한다.

고정 계획: 공개 Qwen/Qwen2.5-0.5B-Instruct revision `7ae557604adf67be50417f59c2c2f167def9a775`, groups1×nodes2×GPU1, CPU2core/메모리8GiB씩, TP1/PP2, float16, max-model-len512, max-num-seqs2, eager, GPU memory utilization0.25. 요청한 실행시간의 GPU-seconds 상한은2×seconds이며 실제 사용량이나 Credit 견적이 아니다. 이미지 architecture별 digest는 [도메인 profile](../../packages/server/src/gpu_platform/domain/serving.py), [릴리스 lock](../../deploy/serving-stack-lock.json)을 따른다.

후속 지속 모델은 기존 workload와 다음처럼 경계를 둔다. **아래 테이블과 API는 설계이며 이번 migration에 추가되지 않았다.**

| 데이터 | 주요 필드·불변 조건 |
|---|---|
| ServingDeployment | tenant/project/owner, immutable model revision/profile version, desired Active/Stopped, generation/revision, min/max groups, grant 만료 |
| ServingGroupAttempt | deployment/generation, cluster/source/namespace UID, LWS UID, group index/template revision, epoch, state, deadline, release_state, settlement |
| ServingExecutionObject | group attempt, parent UID graph(LWS→StatefulSet→Pod), node UID, rank/worker index, imageID, containerID; 이름·label만으로 소유권 부여 금지 |
| ServingEndpoint | group attempt/model revision, routing state, invocation audience/key revision, readiness probe evidence, withdrawal time |
| 기존 allocation/Credit 원장 | group/rank interval과 scope별 hold의 연결; 자원 실제 반환 증거 전 hold 해제 금지 |

후속 상태: Pending→Allocating→Loading→Warming→Ready→Draining→Stopped/Failed. Unknown/ReleaseUnverified는 별도 축으로 유지한다. LWS spec replicas는 모델 **그룹 수**, size는 그룹 내부 Pod 수다. 두 단일 노드 복제본을 모델 분할 추론으로 집계하지 않는다. `POST /serving-deployments`, 조회/목록, `:stop` 및 invocation은 R-04c 후속이며 현재 API에 가짜 실행 경로를 추가하지 않았다.

## compiler·관측·호환 경계

compiler는 고정 operator binding을 받아 JSON LWS를 만든다. inference 이미지/명령은 고정 profile에서 나오며 user shell 문자열을 실행하지 않는다. model/tokenizer revision은 동일하게 고정하고 trust_remote_code를 켜지 않는다. leader API key는 별도 Kubernetes Secret의 환경 변수 참조이며 token을 manifest에 넣지 않는다. automountServiceAccountToken=false, capabilities drop ALL, no privilege escalation, RuntimeDefault seccomp를 사용한다. 이 Secret은 후속 GPU 시험 bootstrap에서 생성해야 하며 계획 API가 발급하지 않는다.

관측기는 현재 LWS UID와 generation, 두 Pod의 UID 소유 관계, 동일 namespace, 실제 parent kind/apiVersion/name, group0/worker0·1, 동일 template revision, 서로 다른 nodeName, termination 여부, 각 Pod Ready 및 LWS readyReplicas를 대조한다. label 일치만으로 타인의 Pod를 가져오지 않는다. cycle/깨진 parent·동일 rank·부분 Ready·old generation은 Pending이다. `GroupReady`는 구조상 준비이며 **endpoint_ready=false**다. 실제 model revision 확인·인증된 생성 요청 성공과 모든 rank 증거를 결합해야 inference Ready가 된다. namespace/node UID의 현재 일치는 호출자의 preflight 책임이며 관측기만으로 전체 권한/신원 검증을 완료하지 않는다.

## 권한·정책·회계·복구 후속 규칙

- 실행 admission은 기존 project/사용자 정책을 현재 상태로 재확인하고 물리 pool 용량과 quota/Credit hold를 한 DB transaction으로 예약한다. Volcano Queue는 배치 상한이며 사용자 Credit 원장의 대체물이 아니다. 큐 이름은 operator mapping으로 결정한다.
- Pod가 한 개만 배치되거나 모델 loading 중이어도 실제 할당 interval을 보존한다. startup 시간과 Ready 서비스 시간의 요금 구분은 불변 가격표로 정한다. API 호출 토큰 수 기반 요금은 현재 요구에 없는 별도 확장이다.
- budget/시간 만료 시 새 inference 요청 차단→진행 요청 drain→LWS desired 종료→전체 Pod UID 반환 확인→정산 순서다. 중앙/노드 단절에서 종료 시각을 추정해 정상 종료나 환급으로 만들지 않는다.
- worker 장애 후 LWS가 그룹을 다시 만들 수 있으므로 Pod UID 교체를 새로운 execution observation으로 기록한다. 기존 interval 종료가 미확정이면 신규 자원 사용을 덮어쓰지 않는다. 자동 재생성의 quota/Credit/deadline fencing 연결이 완료되기 전에는 일반 사용자 실행을 열지 않는다.
- 모델 invocation credential은 플랫폼 관리 API credential과 분리한다. 인증 gateway와 backend NetworkPolicy, readiness·withdrawal·drain·stream 실패 의미를 함께 검증한다. 이미 전송한 생성 응답에 다른 attempt의 출력을 이어 붙이지 않는다.
- 공개 model/이미지 다운로드는 고정 revision/digest, 별도 캐시 용량·egress 범위로 관리한다. 승인 없는 cache 삭제·드라이버 업그레이드로 호환 문제를 해결하지 않는다.

## 요구사항 추적과 다음 티켓

| 티켓·요구 | 이번 결과 / 다음 검증 기준 |
|---|---|
| R-04a / FR-49·50·87, UR-01 | Volcano/LWS/vLLM 재사용 결정, 권한 있는 side-effect-free 계획 API/client/CLI, 고정 compiler·UID 관측기. 계획과 실행 admission을 구분 |
| R-04b-CPU / AT-45 준비 | 설치 검토·38개 서버 dry-run·승인 후 설치 완료. 전용 Queue 부족에서 부분 시작0→상한 확장 후 실제2노드→worker 삭제/전체 UID교체→자원 정리를 통과. GPU 추론 증거로 계산하지 않음 |
| R-04b-GPU / FR-87·AT-45 | 저장소/엔진 호환 확인 후 실제 TP1/PP2 모델 요청 성공, rank별 model/revision/imageID, worker loss·partial readiness·인증 실패·전체 정리. 모델 출력이 나온 단일 leader만으로 통과 처리 금지 |
| R-04c / FR-07·14·15·46·49·50, UR-02 | 지속 deployment/group/endpoint, 현재 권한·원자 quota/Credit admission, deadline·stop·Unknown 보존, API/CLI 여정·오류 복구. 성공해야 serving capability 활성화 |

기존 R-07b4-c GPU/DDP 로그 및 mandatory report/ETA는 삭제하지 않고 뒤로 이동한다. 분산 추론을 초기 중요 기능으로 진행하겠다는 사용자의 결정을 반영했다. 원본268요구·11hash와 보존18DB를 유지한다.


실제 CPU 시험은 설치 bootstrap 진단이며 중앙 serving admission/Credit 경로의 시험이 아니다. 기존 DB를 열거나 새 CPU 진단 사용량을 과거 원장에 합산하지 않았다. [최종 증거](../evidence/volcano-lws-2026-09-18.json)를 따른다.
