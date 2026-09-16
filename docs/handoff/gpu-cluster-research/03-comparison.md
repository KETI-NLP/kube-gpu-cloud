# 요구사항 충족 비교

이 표는 최초 핵심 요구를 대상으로 한 제품 비교 이력이다. 현재 기준은 [통합 요구사항 v0.6](05-integrated-requirements.md)다. 추가된 FR-59~92와 EX-01~60의 심화 수용 기준은 이 표에서 지원 여부를 판정하지 않았으며, 제품별 매핑은 설계·선정 단계에서 확인한다.

조사일: 2026-09-15  
근거: [제품별 기능 카탈로그](02-software-catalog.md). 이 표는 문서 조사 결과이며 설치 검증 결과가 아니다.

## 1. 표기

- 지원: 공식 기능으로 제공, 설정 필요.
- 연동: 외부 구성요소 또는 별도 권한·정책 구성이 필요.
- 개발: 요구에 맞는 controller·SDK·회계·포털 등을 추가 구현.
- 확인: 정확한 요구를 만족하는 공개 근거가 부족. 미지원 단정 아님.
- 표의 Kueue·KAI는 각 프로젝트를 기준으로 한다. 멀티노드 학습에는 실행 controller를 포함해 평가해야 한다.

## 2. 사용자·자원·시간 관리

| 요구 | Run:ai | Kueue | KAI Scheduler | Volcano | ClearML Enterprise |
|---|---|---|---|---|---|
| 온프레미스 Kubernetes | 지원 | 지원 | 지원 | 지원 | 지원 |
| 팀별 동시 GPU quota | 지원: 프로젝트 | 지원: queue | 지원: queue | 지원: queue | 지원: 그룹 정책 |
| 개인별 quota | 개인 프로젝트 | 개인 queue·권한 연동 | 개인 queue·권한 연동 | 개인 queue·권한 연동 | 개인 그룹·정책 구성 |
| 허용 노드·GPU 종류 강제 | 지원: 노드풀·정책 | Flavor + 접근 정책 | 노드 배치 + 접근 정책 | 노드 배치 + 접근 정책 | Profile·Queue + 접근 정책 |
| 유휴 자원 대여 | 지원: over-quota | 지원: cohort | 지원: 초과 사용 | 지원: 공유 몫 초과 사용 | 연동: 자원 정책 구성 검증 |
| 우선순위 회수 | 지원 | 지원 | 지원 | 지원 | 확인: workload·정책별 |
| 작업별 최대시간 | 지원: 학습·workspace | 지원: admission 누적 | 실행 controller 연동 | 실행 controller 연동 | 일부 기능 지원: HPO·Pipeline |
| GPU 유휴 자동 종료 | 지원: 학습·workspace | 개발 | 개발 | 개발 | 일부 세션 앱, 일반 학습 확인 |
| 월 GPU·시간 hard limit | 확인 | 개발 | 개발 | 개발 | 확인 |
| ETA 필수 보고·제재 | 개발·연동 | 개발 | 개발 | 개발 | SDK + 개발 |
| 사용자 제출·관리 UI | 지원 | 별도 | 별도 | 별도 | 지원 |
| 인증·팀·역할 통합 | 지원·설정 | 별도 연동 | 별도 연동 | 별도 연동 | 배포·계약 범위 확인 |

기능 근거: [Run:ai 프로젝트](https://run-ai-docs.nvidia.com/self-hosted/platform-management/aiinitiatives/organization/projects), [시간 정책](https://run-ai-docs.nvidia.com/self-hosted/platform-management/policies/scheduling-rules), [Kueue queue](https://kueue.sigs.k8s.io/docs/concepts/cluster_queue/), [Kueue 시간](https://kueue.sigs.k8s.io/docs/concepts/workload/), [KAI 배분](https://github.com/kai-scheduler/KAI-Scheduler/blob/main/docs/scheduling-deep-dive/README.md), [Volcano queue](https://volcano.sh/docs/keyfeatures/queueresourcemanagement/), [ClearML 정책](https://www.clear.ml/docs/latest/docs/webapp/resource_policies/).

표의 유휴 자원 대여와 유휴 작업 종료는 다르다. GPU가 할당되지 않아 남는 것과 할당된 작업이 GPU를 사용하지 않는 것은 다른 관측·정책이 필요하다.

## 3. 멀티노드 학습과 인퍼런스

| 요구 | Run:ai | Kueue | KAI Scheduler | Volcano | ClearML Enterprise |
|---|---|---|---|---|---|
| 하나의 학습을 여러 노드에서 실행 | 지원 | Trainer·JobSet 등 연동 | 학습 controller 등 연동 | VolcanoJob·Trainer 구성 | 지원: Enterprise |
| worker 자원을 그룹으로 확보 | gang 지원 | 전체 quota + TAS·readiness 조합 | gang 지원 | gang 지원 | 확인 |
| 네트워크 topology 배치 | 지원·설정 | TAS 지원·설정 | 지원·설정 | HyperNode 지원·설정 | 확인 |
| 중단 후 checkpoint 복구 | 코드·저장소 연동 | 코드·controller 연동 | 코드·controller 연동 | 코드·controller 연동 | 코드·프레임워크 연동 |
| 상시 인퍼런스 실행 | 지원·serving 구성 | 별도 serving 구성 | serving 구성 + 배치 | serving 구성 + 배치 | 배포 앱·serving 구성 |
| 인퍼런스 최소 용량 보호 | 정책 구성 | 별도 용량 설계 | queue·우선순위 구성 | queue·우선순위 구성 | 정책·회수 동작 확인 |
| 트래픽 기반 자동 확장 | serving 연동 범위 확인 | 외부 serving | 외부 serving | 외부 serving | 배포 방식별 확인 |

근거: [Run:ai 분산 학습](https://run-ai-docs.nvidia.com/self-hosted/workloads-in-nvidia-run-ai/using-training/distributed-training/quick-starts/distributed-training-quickstart), [Kueue TrainJob](https://kueue.sigs.k8s.io/docs/tasks/run/trainjobs/), [Kueue all-or-nothing](https://kueue.sigs.k8s.io/docs/concepts/all_or_nothing/), [KAI topology](https://github.com/kai-scheduler/KAI-Scheduler/blob/main/docs/topology/multilevel.md), [Volcano topology](https://volcano.sh/docs/keyfeatures/networktopologyaware/), [ClearML 멀티노드](https://www.clear.ml/docs/latest/docs/clearml_agent/multi_node_training/).

상시 인퍼런스 지원은 자동으로 응답시간 목표를 보장한다는 뜻이 아니다. 부하 증가·학습 경쟁·재배치 중 p95/p99 응답시간을 따로 측정해야 한다.

## 4. 새로 발견한 차별화 기능

| 기능 | 확인한 후보 | 도입 가치 | 제약 |
|---|---|---|---|
| 최소 실행 보호시간 | KAI, Volcano CDP | 재개 직후 반복 회수 방지 | 보호 중 긴급 작업의 대기 영향 평가 |
| 과거 사용량 기반 공정 배분 | KAI, Kueue Admission Fair Sharing, Slurm | 하루 종일 점유하는 사용자와 간헐적 사용자 균형 | 예산 차단과 구분 |
| GPU 종류 대체 선택 | Kueue ResourceFlavor | 특정 GPU만 기다리는 현상 완화 | 호환성·VRAM·성능 검증 |
| 재사용 환경·인증정보·템플릿 | Run:ai | 사용자 제출 단순화 | secret scope·템플릿 버전 관리 |
| 탄력적 worker 수 | KAI, Kueue의 지원 workload | 최소 규모로 시작하고 여유 시 확장 | 학습 의미·batch·수렴, 기능 조합 검증 |
| 단편화 완화를 위한 재배치 | KAI | 큰 멀티노드 작업을 받을 여유 확보 | live migration으로 가정하지 않음 |
| 외부 실행 승인 검사 | Kueue | 예산·데이터 준비·사용 승인 연동 | 검사 controller 개발 필요 |
| 시간 예약·예측 기반 backfill | Slurm | 점검·시연·큰 작업의 시작 계획과 유휴 활용 | 시간 요청 정확도·미사용 예약 관리 |
| 실험 복제·파라미터 비교 | ClearML | 재현과 반복 실험 시간 감소 | 기록되지 않은 외부 상태 관리 |
| 데이터 조회 조건 버전 관리 | ClearML Hyper-Datasets | 데이터 선택까지 재현 | Enterprise, 기존 데이터 저장 방식과 연동 |
| 대량 작업 배열·의존성 | Slurm, ClearML Pipeline/HPO의 관련 기능 | 평가·탐색 작업의 반복 제출 감소 | 각각의 의미와 실패 처리 방식이 다름 |

각 행의 상세 기능·에디션·공식 출처는 [기능 카탈로그](02-software-catalog.md)의 동일 제품 항목을 참조한다. 도입 가치와 제약은 그 기능을 우리 환경에 적용하는 설계 판단이다.

## 5. Slurm 별도 비교

| 요구 | 판단 |
|---|---|
| 사용자·계정 자원 제한 | 지원, accounting·enforcement 설정 |
| 멀티노드 학습 | 다중 노드 할당 및 실행 환경 구성 |
| 작업별 최대시간 | 지원 |
| 누적 GPU 자원시간 제한 | TRES-minutes 지원, 월별 정산 정책 별도 |
| 시각 기반 예약 | 지원 |
| ETA 보고 강제 | 개발 |
| Kubernetes 통합 포털 | 별도 통합 |
| 상시 인퍼런스 트래픽·자동 확장 | 별도 serving 체계 |

근거: [Slurm 자원 제한](https://slurm.schedmd.com/resource_limits.html), [예약](https://slurm.schedmd.com/reservations.html), [GPU GRES](https://slurm.schedmd.com/gres.html).

## 6. 후보별 남는 일

| 후보 | 강점 | 우리 쪽에 남는 주요 일 |
|---|---|---|
| Run:ai | 통합 자원·권한·시간·사용자 관리 | ETA 규약, 누적 예산 검증, checkpoint 연동, 계약·하드웨어 확인 |
| Kueue + Trainer | Kubernetes 학습 admission·quota 표준 구성 | 포털·SSO·정책 연결, serving, idle 회수, 예산·ETA |
| KAI + 학습 controller | GPU 배치·공유·최소시간·공정 배분 | 사용자 제품 계층, 시간·예산·ETA, 실험·데이터 관리 |
| Volcano | 멀티노드·HPC·queue·topology | 포털·권한, 예산·시간 정책, ETA, 모델 배포 |
| ClearML Enterprise | 실험·데이터·모델·실행의 연결 | gang/topology·회수 범위 검증, 관리자 시간 정책, 예산·ETA |
| Slurm | 시간·예약·HPC 자원 회계 | Kubernetes·UI·serving 통합, 사용자 실행 규약 |

기능 수로 단순 점수를 매기지 않는다. 멀티노드 작업이 실제로 실행·회수·복구되는지와 운영 인력 요구를 우선 평가한다.

## 7. 구매 또는 PoC에서 반드시 볼 시연

1. 사용자 A가 B의 queue·노드풀을 직접 API로 요청했을 때 거절되는가?
2. 분산 학습의 일부 worker만 생성된 실패 상황에서 자원이 정리되는가?
3. 기존 학습의 checkpoint 저장 확인 후 전체 worker를 회수하고 복원하는가?
4. 12시간 제한의 기준이 생성·admission·Running 중 무엇인가? 재시작하면 초기화되는가?
5. 월간 GPU·시간 예산이 표시만 되는가, 신규 실행·진행 작업까지 통제하는가?
6. GPU 공유·MIG 환경에서 예산·사용량을 어떻게 귀속하는가?
7. ETA 미보고와 정상적인 전처리·평가·저장 단계를 구분하는가?
8. topology와 elastic scaling을 동시에 켠 실제 버전에서 지원되는가?
9. 학습 회수 또는 node drain 중 인퍼런스 응답시간 목표를 지키는가?
10. 상용 계약에 필요한 기능·온프레미스 지원·업그레이드 지원이 포함되는가?

이어 읽기: [가져올 기능 후보와 우선순위](04-feature-backlog.md).
