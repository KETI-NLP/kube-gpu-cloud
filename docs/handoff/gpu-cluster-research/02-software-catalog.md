# GPU 클러스터 소프트웨어 기능 카탈로그

현재 제품 요구사항은 [통합 명세 v0.6](05-integrated-requirements.md)다. 아래는 제품의 공식 기능 조사이며, 통합 명세의 자체 제안을 해당 제품의 기본 기능으로 해석하지 않는다. 추가 보강의 DCGM·MLflow·Pod Security Standards·Triton 공식 참고와 적용 한계는 통합본 18.9절에 있다. 0.5의 Kubeflow Pipelines·vLLM·Kubernetes quota 참고와 적용 한계는 19.9절에 있다. 0.6의 PyTorch DCP·vLLM LoRA·ServiceAccount·Prometheus 참고와 적용 한계는 20.9절에 있다. 이들을 기존 6개 관리 제품과 동등한 통합 관리 제품으로 분류하지 않는다.

조사일: 2026-09-15  
조사 범위: 공용 GPU 운영, 멀티노드 학습, 인퍼런스, 사용자·운영 편의와 관련된 공식 기능. 설치 검증이나 전체 API 명세가 아니다.

## 0. 근거와 판정 방법

- 지원: 공식 사용 문서 또는 공식 기능 목록에 기재.
- 조건부: 특정 에디션·컨트롤러·하드웨어·feature gate·설정에 의존.
- 미확인: 이 조사에서 정확한 요구를 만족하는 공개 근거를 확인하지 못함.
- 개발·연동: 기존 기능을 활용할 수 있으나 우리 정책을 구현할 계층이 추가로 필요.
- latest/main과 버전 문서가 혼재한다. 참조 버전이 다른 기능을 하나의 검증된 배포 조합으로 간주하지 않는다.
- 기능별 출처 링크를 남겼다. GitHub README는 공식 기능 설명이며 실제 설치 환경의 동작 증거는 아니다.

## 1. NVIDIA Run:ai

성격: Kubernetes 기반 상용 GPU 자원·워크로드 통합 관리. 이 문서는 Self-hosted 문서를 중심으로 조사했다. 상세 라이선스와 계약 가격은 미검증.

| ID | 공식 기능 | 의미·유용성 | 조건·주의 | 근거 |
|---|---|---|---|---|
| RUN-01 | 프로젝트·부서 | 조직 단위 자원·권한 관리 | 개인 quota는 개인 프로젝트로 구성 가능 | [R1] |
| RUN-02 | quota·over-quota·상한 | 기본 몫을 유지하며 남는 GPU 추가 사용 | 초과 사용 자원은 회수 가능 | [R1] |
| RUN-03 | 노드풀별 자원 배분 | 하드웨어 그룹별 배분 정책 | 물리 노드 구성과 프로젝트 정책 연결 필요 | [R1] |
| RUN-04 | 작업 실행시간 제한 | 학습·개발 세션의 장시간 점유 관리 | 문서상 학습·워크스페이스 유형. 적용 시점·계측 확인 | [R2] |
| RUN-05 | GPU 유휴시간 제한 | 유휴 학습·개발 자원 회수 | 운영 인퍼런스에 그대로 확대 적용하지 않음 | [R2] |
| RUN-06 | Node Type affinity | 특정 특성의 노드 그룹 선택·제한 | 노드 label·프로젝트 규칙 필요 | [R2] |
| RUN-07 | 분산 학습 제출 | 여러 노드의 PyTorch 학습 구성 | 코드·컨테이너·통신 환경 준비 필요 | [R3] |
| RUN-08 | network topology-aware 배치 | 랙·블록·NVLink 영역을 고려한 분산 작업 배치 | 참조 문서 v2.23. native 제출과 외부 YAML의 적용 방식 차이 | [R4] |
| RUN-09 | Dynamic GPU Fractions | 요청 메모리와 burst 상한을 나눠 GPU 공유 | 상한까지의 추가 메모리는 비보장. 회수·OOM 동작 검증 | [R5] |
| RUN-10 | Workload Templates | 개발·단일·분산 학습 설정 재사용 | 참조 문서 v2.22, flexible template 활성화 조건 있음 | [R6] |
| RUN-11 | Environment assets | 이미지·컨테이너·접속 도구 설정을 자산으로 관리 | 참조 문서 v2.20. 템플릿 전체와 환경 자산은 별개 | [R7] |
| RUN-12 | Credentials assets | 레지스트리·Git·데이터 접근정보 재사용 | 프로젝트·부서·클러스터 scope와 역할 설정 | [R8] |
| RUN-13 | SSO·역할·서비스 계정 | 사람과 자동화의 접근 권한 구분 | 인증 연동과 역할 정책 구성 필요 | [R9] |
| RUN-14 | 분산 인퍼런스 gang·topology 연동 | Dynamo 등의 여러 컴포넌트 배치 | serving 프레임워크와 배포 구성 필요 | [R10] |

### 우리에게 좋은 설계

재사용 가능한 환경·자원·인증정보를 조합해 제출하도록 만드는 사용자 흐름을 참고할 만하다. 기본 quota와 추가 사용 한도를 화면에서 분리하는 방식도 유용하다. [R1] [R6] [R7] [R8]

### 남는 요구와 확인 사항

- 월간 GPU·시간 예산 소진 후 신규 실행 차단·실행 중 회수의 정확한 기능은 미확인. 동시 quota와 구분한다.
- ETA callback과 보고 누락 제재는 우리 실행 규약·수집기와 연동하는 영역으로 본다.
- 임의 학습 코드를 무수정으로 checkpoint·복구한다고 가정하지 않는다.
- 문서의 self-hosted 제공과 모든 GPU 모델·폐쇄망·드라이버 조합 지원은 별개다.
- Dynamic Fractions를 MIG와 동일한 하드웨어 격리로 설명하지 않는다.

[R1]: https://run-ai-docs.nvidia.com/self-hosted/platform-management/aiinitiatives/organization/projects
[R2]: https://run-ai-docs.nvidia.com/self-hosted/platform-management/policies/scheduling-rules
[R3]: https://run-ai-docs.nvidia.com/self-hosted/workloads-in-nvidia-run-ai/using-training/distributed-training/quick-starts/distributed-training-quickstart
[R4]: https://run-ai-docs.nvidia.com/self-hosted/2.23/platform-management/aiinitiatives/resources/topology-aware-scheduling
[R5]: https://run-ai-docs.nvidia.com/self-hosted/platform-management/runai-scheduler/resource-optimization/dynamic-fractions
[R6]: https://run-ai-docs.nvidia.com/self-hosted/2.22/workloads-in-nvidia-run-ai/workload-templates
[R7]: https://run-ai-docs.nvidia.com/self-hosted/2.20/workloads-in-nvidia-run-ai/assets/environments
[R8]: https://run-ai-docs.nvidia.com/self-hosted/workloads-in-nvidia-run-ai/assets/credentials
[R9]: https://run-ai-docs.nvidia.com/self-hosted/infrastructure-setup/authentication
[R10]: https://developer.nvidia.com/blog/smart-multi-node-scheduling-for-fast-and-efficient-llm-inference-with-nvidia-runai-and-nvidia-dynamo/

## 2. Kueue

성격: Kubernetes 작업의 대기·실행 허용·quota·회수 관리. 학습 실행 컨트롤러나 완성된 사용자 포털을 대체하지 않는다. Kubeflow Trainer·JobSet·KubeRay 등과 함께 구성한다. [Q1]

| ID | 공식 기능 | 의미·유용성 | 조건·주의 | 근거 |
|---|---|---|---|---|
| KUE-01 | ClusterQueue·LocalQueue | 공유 자원과 사용자·팀 제출 queue 분리 | 개인 신원·queue 접근은 별도 권한 구성 | [Q2] |
| KUE-02 | Cohort·대여·대여 상한 | 팀 간 남는 자원을 공유 | 물리 자원 수와 일치하는 quota 설계 필요 | [Q2] |
| KUE-03 | ResourceFlavor·대체 flavor 선택 | 허용된 GPU 종류·노드 그룹 중 자원 선택 | 모델 호환성·메모리·성능 조건은 별도 검증 | [Q2] |
| KUE-04 | StrictFIFO·BestEffortFIFO | 앞 작업이 못 들어갈 때 뒤 작업 검토 여부 선택 | Slurm의 시간 예약 기반 backfill과 동일하지 않음 | [Q1] |
| KUE-05 | Fair Sharing·preemption | 공유 quota의 공정 배분·회수 | checkpoint 저장·복원은 자동 보장되지 않음 | [Q2] [Q3] |
| KUE-06 | Admission Fair Sharing | LocalQueue의 과거 사용량을 반영한 실행 순서 | 참조 문서 v0.17, API·feature 상태 확인 | [Q4] |
| KUE-07 | AdmissionChecks | 외부 조건이 충족될 때 작업 실행 허용 | 데이터 준비·예산 검사 등은 별도 controller 구현 | [Q5] |
| KUE-08 | all-or-nothing 실행 관리 | 전체 quota 확보·준비상태 확인 등 조합 | quota만으로 모든 Pod의 실제 배치가 보장되지는 않음 | [Q6] |
| KUE-09 | Topology-Aware Scheduling | 노드 용량·랙 등 topology를 고려 | topology 정의 및 지원 workload 연동 필요 | [Q7] |
| KUE-10 | 최대 실행시간 | admission 누적 시간 기준 비활성화 | deactivation 후 누적값 재설정. 예산 영구 차감과 다름 | [Q8] |
| KUE-11 | MultiKueue | 여러 클러스터에 작업 dispatch | 멀티노드 학습의 단일 작업을 WAN에 걸쳐 분할하는 기능 아님 | [Q1] |
| KUE-12 | Prometheus·대기 작업 visibility | 관리 지표와 사용자 대기 화면의 기반 | 실제 제품 화면·알림은 별도 구현 | [Q1] [Q9] |
| KUE-13 | Elastic Workloads | 지원 작업의 replica 증감에 quota 대응 | workload·TAS·MultiKueue 조합 제약. 상세 주의 참조 | [Q10] |
| KUE-14 | autoscaler provisioning 연동 | 필요한 외부 용량 확보를 admission과 연결 | 고정 온프레미스 서버가 저절로 늘어나는 것은 아님 | [Q1] |
| KUE-15 | Kubeflow Trainer 연동 | TrainJob 기반 분산 학습 실행 허용·quota 관리 | Trainer·JobSet 등의 별도 구성요소 필요 | [Q11] |

### 새로 주목할 기능

- 사용량 이력 기반 실행 순서와 외부 AdmissionCheck를 우리 정책 확장 지점으로 활용할 수 있다. [Q4] [Q5]
- GPU 모델을 사용자가 반드시 하나만 지정하도록 하기보다 허용 가능한 flavor 범위를 제공하는 UX를 검토한다. [Q2]

### 버전·조합 주의

Elastic Workloads 공식 개념 문서는 beta 기능과 함께 지원 workload 제한, partial admission·TAS·MultiKueue 조합의 제약을 명시한다. 반면 main 설계 문서에는 추가 연동 설계가 존재한다. 이 문서는 전자를 보수적으로 적용하며, 설계가 있다는 이유로 배포 버전에서 지원한다고 판정하지 않는다. 실제로 사용할 버전의 feature gate와 조합 테스트가 필요하다. [Q10]

공식 저장소의 로드맵에는 budget support와 cooperative checkpoint preemption 같은 항목도 있다. 로드맵 항목은 현재 기본 기능에 포함시키지 않았다. [Q12]

### 남는 요구

사용자 포털·인증 연결, ETA 수집·강제, 유휴 회수, 월간 예산 원장, serving 계층, 데이터·secret 관리가 필요하다. 최대 실행시간은 실제 GPU 연산시간 계측과 다르다.

[Q1]: https://kueue.sigs.k8s.io/docs/overview/
[Q2]: https://kueue.sigs.k8s.io/docs/concepts/cluster_queue/
[Q3]: https://github.com/kubernetes-sigs/kueue/blob/main/site/content/en/docs/concepts/preemption.md
[Q4]: https://kueue.sigs.k8s.io/v0.17/docs/concepts/admission_fair_sharing/
[Q5]: https://kueue.sigs.k8s.io/v0.19/docs/concepts/admission/
[Q6]: https://kueue.sigs.k8s.io/docs/concepts/all_or_nothing/
[Q7]: https://kueue.sigs.k8s.io/docs/concepts/topology_aware_scheduling/
[Q8]: https://kueue.sigs.k8s.io/docs/concepts/workload/
[Q9]: https://kueue.sigs.k8s.io/docs/tasks/manage/monitor_pending_workloads/pending_workloads_on_demand/
[Q10]: https://kueue.sigs.k8s.io/docs/concepts/elastic_workload/
[Q11]: https://kueue.sigs.k8s.io/docs/tasks/run/trainjobs/
[Q12]: https://github.com/kubernetes-sigs/kueue

## 3. KAI Scheduler

성격: AI workload를 위한 Kubernetes 스케줄러. 완성된 상용 Run:ai 플랫폼 전체와 같은 범위가 아니다. 사용자 관리·제출·학습 실행·serving 계층은 따로 구성한다.

| ID | 공식 기능 | 의미·유용성 | 조건·주의 | 근거 |
|---|---|---|---|---|
| KAI-01 | 계층형 queue·quota·상한 | 조직별 기본 몫과 초과 자원 배분 | 개인·queue 신원 연결은 별도 | [K2] |
| KAI-02 | Time-based Fairshare | 과거 사용량을 고려한 공유 자원 분배 | 월 예산 소진 후 차단과 다름 | [K1] |
| KAI-03 | gang scheduling | PodGroup의 최소 실행 집합 확보 | 학습 컨트롤러 연동 필요 | [K2] |
| KAI-04 | 계층형 PodGroup·topology | 역할·그룹별 자원과 topology 제약 | 다단계 분산 워크로드 구성 필요 | [K4] |
| KAI-05 | 최소 실행 보장시간 | 시작 직후 반복 회수를 줄임 | 관리자 긴급 종료·장애까지 막는 보장은 아님 | [K5] |
| KAI-06 | bin packing·spread | 자원 집중 배치와 분산 배치 선택 | 큰 작업 수용성과 서비스 장애 영향을 함께 고려 | [K1] |
| KAI-07 | Workload Consolidation | 재배치를 통해 단편화 완화 | 무중단 live migration으로 해석하지 않음 | [K1] |
| KAI-08 | Elastic Workloads | 최소 worker 집합 외 자원의 증감 | 탄력적 실행을 지원하는 workload·controller 필요 | [K3] |
| KAI-09 | GPU Sharing | 작은 작업의 GPU 공유 | 실제 격리·메모리 제한·runtime 조합 검증 | [K1] |
| KAI-10 | DRA 지원 | ResourceClaim 기반 장치 연동 | 장치 driver와 Kubernetes 호환성 확인 | [K1] |
| KAI-11 | Scheduling Events | 주요 스케줄링 판단을 이벤트로 기록 | 사용자 친화적 원인 설명은 별도 화면 필요 | [K1] |
| KAI-12 | 우선순위·preempt·reclaim | queue 안과 사이에서 자원 회수 | 운영 서비스와 학습의 회수 가능성 구분 | [K2] |

### 우리에게 좋은 설계

가장 유용한 추가 후보는 최소 실행 보장시간이다. 재개한 작업을 곧바로 다시 회수하면 초기화만 반복할 수 있어, checkpoint 비용과 함께 보호시간을 설계할 가치가 있다. [K5]

### 남는 요구

사용자 포털, 권한 관리, 일관된 시간 제한, 누적 예산, ETA, checkpoint 규약, 실험·데이터·모델 관리는 별도 계층이다. Consolidation·elasticity·GPU sharing을 함께 켠 환경의 품질은 별도 시험한다.

[K1]: https://github.com/kai-scheduler/KAI-Scheduler
[K2]: https://github.com/kai-scheduler/KAI-Scheduler/blob/main/docs/scheduling-deep-dive/README.md
[K3]: https://github.com/kai-scheduler/KAI-Scheduler/blob/main/docs/elastic/README.md
[K4]: https://github.com/kai-scheduler/KAI-Scheduler/blob/main/docs/topology/multilevel.md
[K5]: https://github.com/kai-scheduler/KAI-Scheduler/blob/main/CHANGELOG.md

## 4. Volcano

성격: Kubernetes의 분산·배치·고성능 workload를 위한 스케줄러와 Job 관리 구성요소. AI 외 MPI·빅데이터 작업도 다룬다. [V1]

| ID | 공식 기능 | 의미·유용성 | 조건·주의 | 근거 |
|---|---|---|---|---|
| VOL-01 | VolcanoJob·프레임워크 지원 | 여러 task·worker로 구성된 작업 실행 | 학습 코드와 통신·저장소 구성 필요 | [V1] |
| VOL-02 | gang scheduling | 최소 필요 worker 자원 확보 | minAvailable 등 실제 학습 진행 조건과 일치 필요 | [V3] |
| VOL-03 | 계층형 queue | 부서·팀 자원 계층 | 상위·하위 자원 정책 설계 | [V2] |
| VOL-04 | guarantee·deserved·capability | 전용 예약·공유 기본 몫·상한 구분 | guarantee는 타 queue에 대여되지 않는 의미. 무조건 크게 잡지 않음 | [V2] |
| VOL-05 | reclaim·preempt | queue 간 초과 자원 회수와 우선순위 처리 | plugin·action 조합에 따른 동작 확인 | [V2] |
| VOL-06 | HyperNode topology | 네트워크 영역 내 hard/soft 배치 | topology 데이터·plugin 설정 필요 | [V4] |
| VOL-07 | NUMA·nodegroup 등 배치 plugin | CPU·메모리 위치, 노드 그룹 제약 | 각 plugin의 버전·설정 검증 필요 | [V5] |
| VOL-08 | PyTorch·MPI·SSH·SVC·Env plugin | 분산 실행 준비를 표준화 | plugin 제공과 임의 코드 무설정 실행은 다름 | [V5] |
| VOL-09 | Cooldown Protection | 실행 직후 반복 preempt를 완화 | cdp plugin과 해당 workload 설정 필요 | [V6] |
| VOL-10 | 확장 가능한 action·plugin | 스케줄링 동작과 평가 로직 구성 | 사용자 정의 plugin은 개발·운영 책임 증가 | [V3] |
| VOL-11 | Job policy·TTL | 작업 수명주기와 완료 객체 정리 구성 | TTL은 완료 후 정리이며 실행시간 제한과 다름 | [V5] |
| VOL-12 | GPU sharing·DRA 연동 | 이기종 장치와 공유 구성 선택 | runtime·장치 지원에 의존 | [V5] |

### 우리에게 좋은 설계

전용 예약과 공유 가능한 기본 몫을 구분하고, topology를 hard 조건과 선호 조건으로 나누는 방식이 유용하다. Cooldown은 KAI의 최소 실행시간과 비슷한 목적의 별도 구현으로 참고한다. [V2] [V4] [V6]

### 남는 요구

사용자 셀프서비스 포털·SSO, 누적 예산 원장, ETA 수집, 일관된 작업 시간 제한, 모델 registry·serving 관리는 별도 구성이다. Volcano의 backfill action 이름만으로 Slurm식 시간 예측·예약 backfill과 동일하다고 판단하지 않는다.

[V1]: https://volcano.sh/docs/v1.15.0/home/introduction/
[V2]: https://volcano.sh/docs/keyfeatures/queueresourcemanagement/
[V3]: https://volcano.sh/docs/scheduler/overview/
[V4]: https://volcano.sh/docs/keyfeatures/networktopologyaware/
[V5]: https://volcano.sh/docs/userguide/user_guide/
[V6]: https://volcano.sh/zh-hans/docs/userguide/user_guide_how_to_use_cdp_plugin/

## 5. ClearML 및 ClearML Enterprise

성격: 실험·데이터·모델·실행·배포를 다루는 플랫폼. OSS 구성요소와 Enterprise 관리 기능을 구분해야 한다. 이 문서의 비교 대상은 Enterprise이며, 관련 OSS 기능도 참고하기 위해 함께 기록했다.

| ID | 기능 | 범위·유용성 | 에디션·주의 | 근거 |
|---|---|---|---|---|
| CLR-01 | Task·실험 추적 | 코드 실행을 로그·지표·artifact와 연결 | 일반 SDK/플랫폼 기능. 전체 상용 배포 범위는 별도 | [C1] |
| CLR-02 | Task 복제·재실행 | 파라미터 변경 후 같은 작업 재실행 | Agent가 실행. 기록되지 않은 외부 상태는 재현 불가 | [C2] |
| CLR-03 | 파라미터 자동 추적 | argparse·Hydra 등 설정 수집 | 지원 연동과 명시적 SDK 초기화 조건 | [C3] |
| CLR-04 | Pipeline | 전처리·학습·평가 등 단계 연결 | 단계별 실행 환경·시간 제한 구성 | [C4] |
| CLR-05 | HPO | 탐색 작업 수·동시성·시간 제한 | 일반 작업 전체에 대한 관리자 hard limit과 다름 | [C5] |
| CLR-06 | Resource Policies | 사용자 그룹별 예약·동시 상한 | Enterprise | [C6] |
| CLR-07 | Resource Pools·Profiles | 실제 자원과 사용자에게 보일 실행 queue 연결 | Enterprise | [C7] |
| CLR-08 | Kubernetes Multi-Node Scheduling | 하나의 Task를 여러 물리 노드에서 실행 | Enterprise Server 요구 | [C8] |
| CLR-09 | Hyper-Datasets·Dataviews | 데이터·메타데이터 버전과 조회 조건 추적 | Enterprise. OSS clearml-data와 구분 | [C9] |
| CLR-10 | Model Registry | 모델을 학습·실험과 연결해 관리 | registry와 배포 운영은 별도 계층 | [C10] |
| CLR-11 | 모델 배포 UI·Serving CLI | 모델을 서비스로 배포 | 배포 UI 앱은 Enterprise, serving CLI는 별도 구성요소 | [C11] |
| CLR-12 | Remote Desktop 세션 유휴 종료 | 개발 세션의 미사용 자원 정리 | 해당 앱 범위. 일반 학습 GPU 유휴 정책으로 확대하지 않음 | [C12] |
| CLR-13 | 사용량·비용 관리 화면 | tenant 사용량과 비용 귀속 파악 | 월간 예산 소진 강제 차단 근거로 사용하지 않음 | [C13] |
| CLR-14 | Agent 캐시·환경 구성 | 패키지·실행 환경 재사용 | 캐시·credential·container 정책 설정 필요 | [C14] |

### 우리에게 좋은 설계

실험을 복제하고 모델·데이터와 연결하는 흐름을 우선 참고한다. 데이터 준비→학습→평가를 파이프라인으로 표현하면 GPU가 필요 없는 단계의 자원 분리도 설계하기 쉽다. 후자는 우리 플랫폼 적용 제안이다. [C2] [C4] [C9] [C10]

### 남는 요구와 확인 사항

- 멀티노드 실행 지원은 확인했지만 전체 worker gang 확보·네트워크 topology 보장 범위는 별도 확인.
- HPO와 Pipeline 시간 제한은 확인했으나, 모든 제출 경로의 관리자 강제 실행시간 정책은 확인 필요.
- ETA SDK 연동은 가능성의 기반이지, 미보고 강제 차단의 기본 제공 근거는 아니다.
- 자원 회수 시 checkpoint·재개, 월간 예산 차단은 실제 계약·데모로 확인한다.

[C1]: https://www.clear.ml/docs/latest/docs/fundamentals/task/
[C2]: https://www.clear.ml/docs/latest/docs/getting_started/reproduce_tasks/
[C3]: https://www.clear.ml/docs/latest/docs/fundamentals/hyperparameters/
[C4]: https://www.clear.ml/docs/latest/docs/pipelines/
[C5]: https://www.clear.ml/docs/latest/docs/apps/clearml_param_search/
[C6]: https://www.clear.ml/docs/latest/docs/webapp/resource_policies/
[C7]: https://www.clear.ml/docs/latest/docs/webapp/settings/webapp_settings_resource_configs/
[C8]: https://www.clear.ml/docs/latest/docs/clearml_agent/multi_node_training/
[C9]: https://clear.ml/docs/latest/docs/hyperdatasets/overview/
[C10]: https://clear.ml/docs/latest/docs/model_registry/
[C11]: https://clear.ml/docs/latest/docs/deploying_models/
[C12]: https://clear.ml/docs/latest/docs/webapp/applications/apps_vm_desktop/
[C13]: https://clear.ml/blog/clearml-launches-platform-management-center-to-bring-financial-clarity-to-enterprise-ai-infrastructure
[C14]: https://clear.ml/docs/latest/docs/configs/clearml_conf/

## 6. Slurm

성격: HPC·배치 자원 관리자. Kubernetes 네이티브 포털·serving 제품이 아니므로 직접 대체재라기보다 시간·예약·회계 기능의 비교 대상으로 포함한다.

| ID | 공식 기능 | 의미·유용성 | 조건·주의 | 근거 |
|---|---|---|---|---|
| SLM-01 | GPU GRES·자원 할당 | GPU 종류·개수와 작업 자원 연결 | GRES·격리 설정 필요 | [S1] |
| SLM-02 | 사용자·계정·QOS 제한 | 조직·서비스 등급별 자원 제한 | accounting·enforcement 설정 필요 | [S2] [S3] |
| SLM-03 | 작업 walltime 제한 | 한 작업의 최대 실행시간 | 요청시간·상위 제한의 관계 설정 | [S2] |
| SLM-04 | TRES-minutes 한도 | 자원 수 × 시간의 누적 제한 | 월별 초기화·감쇠·초과 동작·가중치 별도 정의 | [S2] |
| SLM-05 | Advanced Reservation | 사용자·계정·시각·노드 기반 사전 예약 | quota 예약과 다른 시간 예약 | [S4] |
| SLM-06 | Backfill | 우선 작업의 예상 시작을 늦추지 않고 작은 작업 실행 | 합리적인 실행시간 요청이 중요 | [S5] |
| SLM-07 | Multifactor Priority | 대기시간·fair-share·QOS 등 가중치 조합 | fair-share 자체는 예산 차단 기능 아님 | [S6] |
| SLM-08 | Job Arrays·의존성 | 대량 유사 작업과 실행 순서 관리 | 동시성·실패 전파·예산 관리 필요 | [S7] |
| SLM-09 | Preemption·Requeue | 낮은 우선순위 작업 회수·다시 실행 | 재실행은 학습 상태 복원을 자동 보장하지 않음 | [S8] |
| SLM-10 | REST API | 외부 제출·관리 서비스 연결 기반 | 사용자 UI·인증·정책 계층 별도 구축 | [S9] |

### 우리에게 좋은 설계

시간 예약, 누적 자원시간 회계, 대기시간과 과거 사용량을 함께 고려하는 우선순위, 대량 실험 배열을 참고할 만하다. Kubernetes 위에서도 비슷한 사용자 경험을 만들 수 있지만 Slurm 기능이 자동으로 이식되는 것은 아니다.

### 남는 요구

Kubernetes 통합, 사용자 웹 포털, 개발 환경, 상시 인퍼런스의 자동 확장·트래픽 관리, ETA 수집·제재는 별도 설계다. 여러 scheduler가 같은 GPU를 독립적으로 할당하지 않도록 자원 소유권이 필요하다.

[S1]: https://slurm.schedmd.com/gres.html
[S2]: https://slurm.schedmd.com/resource_limits.html
[S3]: https://slurm.schedmd.com/qos.html
[S4]: https://slurm.schedmd.com/reservations.html
[S5]: https://slurm.schedmd.com/sched_config.html
[S6]: https://slurm.schedmd.com/priority_multifactor.html
[S7]: https://slurm.schedmd.com/job_array.html
[S8]: https://slurm.schedmd.com/preempt.html
[S9]: https://slurm.schedmd.com/

## 7. 공통 검증 원칙

1. 멀티노드 지원, gang 확보, topology, checkpoint 복원은 각각 확인한다.
2. 무수정 코드의 elastic scaling·live migration을 가정하지 않는다.
3. quota 보장, 전용 예약, 초과 사용, 누적 예산을 구분한다.
4. 기능 하나의 지원과 여러 기능을 동시에 켠 조합의 지원은 다르다.
5. 상용 제품은 에디션·배포 방식·하드웨어·운영 지원 범위를 데모와 계약에서 확인한다.
6. OSS는 버전·controller·feature gate·운영 책임을 명시한다.

이어 읽기: [요구사항 충족 비교](03-comparison.md), [가져올 기능 후보](04-feature-backlog.md).

## 8. 추가 사용자 경험 조사: v0.3 참고

| 근거 | 확인한 기능·개념 | 통합 명세 반영 |
|---|---|---|
| [ClearML 작업 표](https://www.clear.ml/docs/latest/docs/webapp/webapp_exp_table/), [검색](https://clear.ml/docs/latest/docs/webapp/webapp_overview/) | 작업 필터·표·태그·검색 | FR-59 탐색과 저장된 화면의 참고. 저장·공유의 세부 요구는 자체 설계 |
| [ClearML Reports](https://www.clear.ml/docs/latest/docs/webapp/webapp_reports/), [실험 비교](https://clear.ml/docs/latest/docs/webapp/webapp_exp_comparing/) | 실험 결과를 비교하고 보고서로 공유 | FR-61 협업. 권한·보존·내보내기 규칙은 별도 명세 |
| [Kueue StopPolicy](https://kueue.sigs.k8s.io/docs/concepts/cluster_queue/) | Hold는 새 admission 보류, HoldAndDrain은 기존 workload 회수도 수행 | FR-64에서 사용자 동작을 구분 |
| [Kubernetes CronJob API](https://kubernetes.io/docs/reference/kubernetes-api/batch/cron-job-v1/) | 주기·시간대·중첩·기한과 실행 제어 | FR-63 정기 실행. GPU 예약·조직 예산은 별도 연결 |
| [KServe canary 예제](https://github.com/kserve/kserve/blob/master/docs/samples/v1beta1/rollout/README.md) | 모델 revision 간 트래픽 분배 | FR-76 단계 배포의 참고. 배포 mode·버전별 지원 검증 필요 |

Kubernetes CronJob·KServe는 추가 개념의 참고 자료로 포함했다. 앞의 6개 후보 전체에 이 기능이 동일하게 내장됐다고 주장하지 않는다. 나머지 새 요구는 통합 명세 17.2의 자체 제안으로 구분했다.
