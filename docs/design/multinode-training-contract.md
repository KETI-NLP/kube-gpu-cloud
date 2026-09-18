# 2노드 CUDA DDP 개발 계약 — v0.16

2026-09-17. G-02 첫 고정 profile. 사용자 지정 test cluster에서 서로 다른 아키텍처의 GPU를 함께 검증한다. 전체 학습 플랫폼, elastic/FSDP, checkpoint, 운영 gang scheduling의 수용 완료와 구분한다. 실제 실행 결과는 별도 증거와 인계 상태에 기록한다.

v0.48 정정: 현재 DDP 실측은 rank별 Job 경로이며 Volcano gang 학습 검증이 아니다. 학습도 Volcano를 사용하는 목표와 T-VOL-01~03은 [공통 scheduler·학습 통합 계약](volcano-training-integration.md)을 따른다. 아래 Trainer/Kueue 언급은 초기 후보 이력이며 확정 설치 지시가 아니다.

## 환경·이미지 선택

개발 호스트와 실행 cluster는 별개다. 실행 cluster의 kube-system UID는 `6ed4093c-ef08-4bab-947c-d60283ac91d1`, 직접 API는 `https://10.1.92.12:6443`다. 관리 kubeconfig를 agent나 학습 Pod에 제공하지 않는다.

| rank | 노드 | CPU 아키텍처 | GPU / compute capability | 실제 driver |
|---|---|---|---|---|
| 0 | workstation1 | AMD64 | TITAN RTX / 7.5 | 610.43.02 |
| 1 | spark-6bd6 | ARM64 | NVIDIA GB10 / 12.1 | 580.95.05 |

조회 당시 두 노드는 Ready·schedulable·taint 없음·각 GPU1이었다. 두 device-plugin Pod에서 읽기 전용 nvidia-smi로 모델/driver/compute capability/사용률0을 확인했다. GPU 요청 중인 일반 Pod는 없었다. 단순 label을 실제 CUDA 성공 증거로 쓰지 않는다. Trainer/Kueue/JobSet CRD는 없고 StorageClass는 Longhorn/Longhorn-static이었다. RDMA end-to-end와 공유 checkpoint 저장소의 동작은 미확인이다.

공식 [Spark 의존성 안내](https://docs.nvidia.com/dgx/dgx-spark-porting-guide/porting/dependencies.html)는 Deep Learning Frameworks의 Spark 지원 최소 버전을25.09로 제시한다. [NVIDIA PyTorch25.09 release](https://docs.nvidia.com/deeplearning/frameworks/pytorch-release-notes/rel-25-09.html)의 PyTorch2.9 개발 빌드/CUDA13 조합을 후보로 조사했다. 레지스트리 index와 각 플랫폼 manifest의 SHA256을 직접 검증했다. 문서의 지원 설명과 실제 각 GPU에서의 실행 성공은 별개 gate다.

- 후보 index: `nvcr.io/nvidia/pytorch@sha256:f3b4a33fd60d5e0358287bb44d57e91eda45e8f1681fef1bfd6c969371417130`.
- AMD64: `sha256:4bf906c628d572681a977681765a44a3c1d7e34b39633b7160a84de707608139`, 압축8,568,640,777 bytes.
- ARM64: `sha256:89172d8ef9c4641aacdcddf02c085bf7a736501b443ce2c4e0a660754f67106b`, 압축8,764,595,849 bytes.

이미지 준비는 GPU0·NVIDIA_VISIBLE_DEVICES=void의 별도 Job이다. 첫 ARM64 import는 read-only root에서 tempfile을 만들 수 없어 실패했다. 학습 profile과 동일한 제한된128Mi Memory emptyDir를 `/tmp`에 추가한 준비 재시험은 성공했다. 시험 실패와 재시도 기록을 남기고 이미지 tag를 덮어쓰지 않는다.

## API·데이터 모델

`POST /api/v1/workloads`, validation/조회/취소·operation·agent protocol·Credit 기존 API에 `kind=ddp-smoke`, `execution_mode/runtime=kubernetes-ddp-experimental`을 추가한다. [요청 예제](../../examples/ddp-workload.json)는 template `…226`/version1, pool `…340`, nodes2, node당 GPU1/2000m/4Gi, 최대60,000ms다. parameters.epochs는 기본1만 받으며 다른 값을 조용히 무시하지 않고 거부한다. 사용자 이미지·명령·elastic scale은 받지 않는다.

서버의 [profile catalog](../../packages/server/src/gpu_platform/domain/profiles.py)를 admission/검증/응답의 공통 원본으로 사용한다. 등록 agent runtime과 kind·template·자원량·pool을 모두 대조한다. migration012는 enum CHECK만 확장하며001~011·원장·예약을 변경하지 않는다. 새 개발 seed의 DDP pool과 기존 single GPU pool은 같은 physical bucket `…339`를 공유한다. GPU2/CPU4000m/RAM8Gi 물리 총량을 DDP와 single-GPU가 중복 소비하지 못한다. 기존 설치의 bucket은 ON CONFLICT로 보존하므로 cap1이 남은 경우 DDP를 허용하지 않는다. physical cap 관리 API는 아직 없으므로 별도 검토된 환경 전환 절차가 필요하며, 기존 DB를 자동 확장하지 않는다.

agent의 DdpConfig는 cluster/namespace UID·CA hash·전용 token 파일과 **순서가 고정된2개 rank(node name/UID, architecture, image digest)**를 요구한다. 같은 노드명/UID, mutable tag, 추가 rank/필드, 알 수 없는 architecture를 거부한다. 선택형 `hold_seconds=0|20`은 테스트 관측용이며 user API parameter가 아니다. SQLite journal은 전체 config hash를 고정하므로 기존 journal을 다른 이미지/노드로 재결합할 수 없다.

중앙 workload/attempt/reservation/grant/usage_interval 모델은 그대로다. 원시 allocation ID는 각 rank의 Pod UID다. agent journal에 `manifest={ranks[2],service}`, `ranks[2]`의 create_attempted/Job UID/known Pod UID/allocations/release_verified, `service_attempted/service_uid`, `group_failed`를 추가한다. 단일 GPU manifest·기존 journal hash는 바꾸지 않는다.

## 실행·장애 상태

1. Prepare는 내구 로컬 intent만 만든다. 중앙에서 계층 quota와 전체2GPU Credit hold를 하나의 transaction으로 승인한 뒤 Authorize를 보낸다.
2. 두 노드 UID/architecture/Ready·schedulable·taint 없음·GPU allocatable을 검사한다. 이는 scheduler의 현재 free GPU 수를 보장하는 검사는 아니다. 제한된 test namespace quota가 최대2GPU를 추가 제한한다.
3. 결정적 이름의 headless Service와 rank별 Job을 생성한다. 각 POST 전에 intent를 내구화한다. rank별 중간 저장은 항상 group release=false이고 모든 rank 검사를 끝낸 최종 저장만 반환을 확정한다. 응답 유실/프로세스 재시작은 GET으로 같은 UID를 복원하고 재POST하지 않는다. 두 Kubernetes CREATE의 원자성이나 실제 동시 스케줄링은 보장하지 않는다.
4. rank0/1은 각각 CUDA1장·world_size2로 NCCL/TCP rendezvous와 DDP를 수행한다. 최종 profile은 `NCCL_NET=Socket`을 명시하고 실제 로그의 `Using network Socket`을 검사한다. [공식 NCCL 설정](https://docs.nvidia.com/deeplearning/nccl/user-guide/docs/env.html#nccl-net)을 따른다. RDMA는 수용 범위에 포함하지 않는다. 중앙 Running은 자원 할당 관측이며 별도 rank readiness/report API는 아직 없다. 실제 collective barrier와 고정 프로그램의 assertion으로 학습 준비를 검증한다. 서로 다른 입력x=1/2로3 optimizer step을 수행하고 평균 gradient=-10/-5/-2.5, weight=1/1.5/1.75를 검증한다. all_gather로 두 모델의1.75를 확인하고 JSON 증거를 출력한다. 오류는 nonzero exit이며 GPU 연산/collective를 CPU 모의로 대체하지 않는다.
5. 한 rank 실패 또는 관측 오류를 지속하면 group_failed를 기록하고 관측 가능한 다른 rank에도 같은 cycle에서 deadline 단축 Stop을 전달한다. user Cancel·전체 deadline도 두 Job을 중지한다. 생성되지 않은 rank는 새로 실행하지 않는다.
6. 각 노드가 Ready이고, 불변 Job/Pod envelope·UID·모든 known Pod·모든 terminated finishedAt·terminal Job counter가 맞아야 전체 ReleaseVerified가 된다. 한쪽 완료/삭제 요청 성공은 전체 반환 근거가 아니다. missing/replacement Job/Pod, unready node, spec 위반은 Unknown을 유지한다. Job/Pod 증거 finalizer를 조기 제거하지 않는다.
7. 두 rank의 terminal 증거를 journal/중앙에 남기고 회계/hold가 확정된 후 각 Job/Pod를 정리한다. rendezvous Service도 UID 조건으로 삭제한다. 시험 bootstrap 정리는 생성 기록의 UID/run annotation/resourceVersion에 한정한다.

내부 일시 API 오류도 보수적으로 group 실패·peer Stop으로 전환한다. retry로 학습을 계속하는 정책은 아직 없다. 중앙 관측 결과의 `Succeeded/Failed`는 전체 terminal일 때만 낸다. platform Cancel/TimedOut 결정은 기존 worker 규칙을 따른다. node 단절에서 물리 프로세스 종료를 가정하지 않는다.

v0.14의 독립 서명 observer는 **single-node Job 증거** 계약이다. DDP에는 `UnsupportedRecoveryProfile`로 challenge를 거부한다. 한 노드의 서명으로2GPU 예약을 반환할 수 없다. DDP 독립 복구를 위해서는 issuer의 전체 node UID 범위와 모든 rank/Service·Pod·grant를 묶는 별도 signed-group 계약·교차 관리자 검증이 필요하다. 일상 agent journal 재시작 복구는 이번 범위다.

## 권한·정책·회계

[bootstrap](../../deploy/ddp-smoke-bootstrap.json)은 restricted PSA, token automount 없는 workload SA, agent의 namespace 한정 Job CRUD·Pod 관측/finalizer patch·Service get/create/delete, 선택한2개 Node 및 지정 namespace의 GET을 제공한다. Secret·RBAC·TokenRequest·다른 namespace·직접 Pod 생성 권한은 제공하지 않는다. 이 제한 SA도 Job 내용을 바꿔 생성할 수 있으므로 악의적 agent에 대한 완전한 admission 경계는 별도 운영 gate다.

Job은 nonroot65532, read-only root, dropALL, no privilege escalation, RuntimeDefault, 단일 컨테이너, CPU/RAM requests=limits, GPU1, no host namespace/mount, bounded scratch128Mi다. 실제 Pod에 추가 hostPath/volume/env/device가 들어오면 거절한다. pod 네트워크는 이 전용 namespace 안의 rank 통신과 kube-system DNS만 허용한다. 한 namespace에 한 시험 group만 두며 attempt별 cross-group 격리는 아직 구현하지 않는다. NetworkPolicy 존재를 전체 data-plane 차단 성공으로 표시하지 않는다.

GPU-time은 각 Pod의 scheduled→finished **합**, elapsed는 해당 구간의 **합집합**이다. image 준비 GPU0는 작업 Credit에서 제외하고, 승인 후 image pull/준비/collective 대기는 실제 할당에 포함한다. CPU/RAM도 동일 구간 자원량을 곱한다. 가격은 opt-in 내부 budget이며 결제가 아니다. 이번 혼합 GPU 시험의 가격은 공통 GPU class1μC/GPU-ms, CPU/RAM0이다. 장치별 다른 가격은 아직 rank별 계량 class에 연결하지 않았다.

초기 hold=(2GPU×60초+2GPU×cleanup margin30초)×1μC/ms=180,000μC. 실제 종료 구간만 raw ledger→불변 Charge posting으로 정산하고 미사용분을 반환한다. 일부만 종료되면 전체 물리 예약/hold를 유지하고, 반환 불명 상태에서 available을 확정 숫자로 광고하지 않는다. 계층 사용자·팀·프로젝트 예산·현재 권한 검사는 기존 경로를 그대로 적용한다.

## 검증·후속 티켓

[로컬 회귀](../../tests/test_ddp_jobs.py)는 양쪽 성공/부분 실패/취소·생성 직후 process death·missing/replacement 증거·node down·mount 위반·config 변경·단일 노드 복구 거부·공유 physical scope·GPU합/elapsed합집합/원장·Credit을 검증한다. 이는 실제 CUDA 시험을 대신하지 않는다. [실제 실행 도구](../../scripts/validate_ddp_live.py)는 새 DB/API/worker/CLI/agent 프로세스와 namespace를 사용하며 정상/취소/한 rank Pod 장애/두 번째 POST 직후 agent crash의 증거를 보존한다.

- G-02a: 고정 heterogenous2-node DDP, 취소·부분 실패·restart·Credit 대조. 실제 결과와 정리 증거가 gate다.
- G-02b: [v0.17 전체 rank 보존 증거 서명 복구](group-recovery-reporting-contract.md)를 실제 검증했다. 나머지 범위: 미전송·단절/복구용 전체 rank 서명 evidence, orphan/late create fencing, node partition quarantine. Unknown을 강제로 풀지 않는 시험 필요.
- G-03: v0.17에서 로컬 SDK 전달·순서·조회·phase ETA를 구현했다. 남은 범위는 실제 Pod 전송과 checkpoint이며 초기 전체 목표: SDK 보고 transport·순서·ETA, checkpoint staging/모든 shard 검증/완전 manifest·다음 attempt restore. 단순 모델 weight 일치로 checkpoint를 대체하지 않는다.
- G-04: 사용자 template/runtime catalog·데이터·저장소·Trainer/Kueue 버전 고정 및 gang admission. 임의 user code와 운영 installation은 별도 검증 후 확장한다.

요구268행은 [추적표](traceability.md)를 유지한다. 이번 변경은 학습/자원/안전 반환 요구의 제한 구현을 추가하며 모든 기능을 완료로 올리지 않는다.

현재 DDP 복구는 v0.17 계약을 따른다. 단일 노드 증거 거절은 유지하며 전체 rank version2만 허용한다.
