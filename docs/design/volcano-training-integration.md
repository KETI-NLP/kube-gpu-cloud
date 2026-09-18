# Volcano의 학습·추론 공통 역할과 학습 통합 후속

v0.57 현재: Volcano 학습의 실제 정상/취소·장애/재시작 수용에 이어 [checkpoint 저장·보고·새 실행 복원](volcano-checkpoint-live-validation.md)도 두 GPU에서 통과했다. 학습·추론 모두 Volcano를 사용하며, 실제 GPU 추론과 독립물리반환·범용 학습은 남는다. 아래 이전 단계의 미구현/미수용 표기는 해당 시점의 이력이다.

v0.52 추가: [실제 학습 agent/GPU 수용](volcano-agent-live-validation.md)에서 전용 SA·API/CLI/worker·고정2GPU 정상 학습과 실행 중 취소·내부 Credit을 통과했다. 최초 미배치 실패는 hold/자원을 보존한다. T-VOL-03의 rank 장애·응답 유실·복구/restore 및 독립 반환은 후속이다.

v0.51 추가: [학습 rank Job CPU 수용](volcano-training-cpu-validation.md)에서 실제 gang 대기/해제·완료·Pending 취소·rank1 손실·정리를 통과했다. T-VOL-03은 **CPU scheduler 부분 수용**이며 제품 agent→GPU DDP·checkpoint/report/회계는 남는다. 아래 표와 티켓 설명은 v0.48 당시 기준이다.

v0.50 추가: T-VOL-02 smoke 제어 구현은 [별도 계약](volcano-training-control-contract.md)을 따른다. 기존 학습 runtime는 그대로이며 새 `ddp-volcano-smoke`만 Volcano 경로를 선택한다. 실제 gang 실측(T-VOL-03)은 후속이다.

2026-09-18 / v0.48. 사용자 질문에 따라 현재 구현과 목표를 구분한다. **Volcano는 멀티노드 학습과 추론에 모두 사용하는 scheduler 후보/선택이다. 추론 전용 도구가 아니다.** [공식1.15 소개](https://volcano.sh/docs/v1.15.0/home/introduction/)는 PyTorch 등 분산 학습과 gang scheduling·queue를 다룬다. [gang 설명](https://volcano.sh/docs/scheduler/plugins/gang/)은 서로 협력하는 프로세스 집합의 자원 확보를 설명한다.

v0.49에서 T-VOL-01의 [rank Job+PodGroup compiler·UID graph](training-volcano-compiler-contract.md)를 구현했다. API/worker 실행 경로 전환과 실제 gang 학습은 T-VOL-02/03으로 남는다.

## 현재 코드와 실제 검증

| 경로 | 현재 코드·컨트롤러 | 검증 범위 | 남은 통합 |
|---|---|---|---|
| 학습 | [DdpJobs](../../packages/agent/src/gpu_platform_agent/ddp_jobs.py) → GpuJobs/CpuJobs의 rank별 batch/v1 Job2개 + rendezvous Service | 고정2노드 CUDA DDP·checkpoint/report·복구의 기존 실제 시험 | 학습 workload에 Volcano scheduler/PodGroup 또는 VolcanoJob 연결 |
| 추론 | [Volcano/LWS 계약](volcano-lws-integration.md)의 Volcano1.15.2 + LWS0.10.0, schedulerName=volcano | 실제2노드 CPU gang 대기·해제·그룹 복구 | 실제 GPU 모델 추론·공개 serving/정산 |

학습 Job 생성은 별도 API 요청2회다. 플랫폼의 quota/Credit 원자 승인은 구현되어 있지만 이것이 Kubernetes의 동시 gang 배치를 보장하지 않는다. 기존 DDP 실측을 Volcano 학습 수용으로 소급 표시하지 않는다. 설치된 Volcano가 모든 기존 Job을 자동으로 처리하는 것도 아니다.

## 공통 책임과 경로

| 책임 | 담당 |
|---|---|
| 사용자 신원·프로젝트 권한·GPU/CPU/RAM quota·내부 Credit·시간 정책·감사 | Python 플랫폼 |
| 승인된 그룹의 배치·gang·queue/fairness·설정된 우선순위 정책 | Volcano |
| 유한 학습 그룹 lifecycle·실패/재시도·checkpoint 복구 | 학습 controller/adapter; 선택을 고정한 뒤 연동 |
| 추론 replica/leader-worker lifecycle | LWS |
| 학습 collective·모델 optimizer, 추론 모델 실행 | PyTorch/NCCL, vLLM 등 엔진 |
| 실제 할당·사용량/반환 증거·독립 시간 집행 | 검증된 node provider와 플랫폼 회계 |

학습도 플랫폼 승인→Volcano 배치→학습 엔진을 목표로 한다. 추론은 플랫폼 승인→Volcano 배치→LWS 수명→추론 엔진이다. LWS를 학습의 필수 의존성으로 만들지 않는다. Volcano의 queue 정책과 플랫폼 budget은 서로 대체하지 않으며 같은 Pod에 Kueue/Volcano 이중 admission을 추가하지 않는다.

## T-VOL-01~03 구현·검증 티켓

| 티켓 | 결과물 | 완료 기준 |
|---|---|---|
| T-VOL-01 계약·compiler | 기존 rank Job+PodGroup 연동과 VolcanoJob 중 현재 lifecycle/복구에 맞는 경로 선택·고정, Python compiler/UID graph | 고정 버전 schema·schedulerName·minMember/자원·Queue·owner/annotation 검증; rank별 nodeSelector와 총량 일치; nodeName 우회 없음; 기존 profile을 조용히 변환하지 않음 |
| T-VOL-02 제어·권한 | shared queue mapping, 플랫폼 admission 이후만 생성, 취소/late create/worker crash·전체 rank 정리·관측 | 전체 GPU quota/Credit hold1회, Pending을 실제 GPU 사용으로 청구하지 않음, 부분 rank 종료로 반환 금지, scope 밖 RBAC/queue 선택 거절 |
| T-VOL-03 실제 수용 | 먼저 GPU0 CPU gang, 이후 고정2GPU DDP·checkpoint/report·취소/장애/정산 | 한 rank만 배치 가능한 상태에서 그룹 시작 차단·자원 확보 후 시작; 한 rank 장애/취소·create 응답 유실·재시작·UID 복구·두 rank GPU 결과/원장 대조 |

기존 Volcano/LWS 설치·CPU 시험의 명시 승인 범위는 유지한다. 학습용 추가 CRD/controller가 필요하다고 가정하지 않으며 T-VOL-01에서 정확한 기존 API/CRD 지원·RBAC diff를 확인한다. CPU 배치 시험은 실제 학습 완료를 대체하지 않는다. GPU 작업은 별도의 실제 환경·시험 예산 조건을 만족한 뒤 수행한다.

T-VOL-01 compiler/계약은 v0.49에서 완료했고 다음은 T-VOL-02 제어·권한 연결이다. [할당 생애주기](allocation-lifecycle-v2-contract.md)는 학습·추론 공통이므로 scheduler 연동과 과금/반환 검증을 분리하여 개발한다. 실제 공용 GPU pool에서 학습·추론 경쟁, queue fairness/기아, 상주 추론의 용량 점유 정책은 운영 수용에 남는다.
