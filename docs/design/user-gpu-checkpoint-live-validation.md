# 일반 사용자 두 GPU 학습·checkpoint 실제 수용 — v0.84

2026-09-21 KST, 기반 `1e64d3c`. [시험 검토](user-gpu-checkpoint-live-review.md)와
[증거 JSON](../evidence/user-gpu-checkpoint-2026-09-21.json)을 따른다.
**사용자가 제출한 CUDA/NCCL 프로그램의 baseline/save/restore를 실제 두 GPU에서 수용했다.**
기존 고정 GPU smoke profile의 결과와 별도다.

## 완료한 경로

사용자는 image/argv/environment/storage와 자원을 제출하고 기존 중앙 start가 현재
권한·정책·quota·시간·Credit을 검사한다. 전용 user-torchrun route와 Volcano
Queue/PodGroup으로 두 rank를 배치했다. workload Pod는 개발 호스트에서 실행하지 않는다.

| 단계 | 실제 계산 | 결과·보고 |
|---|---|---|
| baseline | TITAN RTX/GB10에서 CUDA/NCCL DDP4step | 양 rank1.875, rank당5report Complete/Retired |
| save | 같은 두 GPU에서2step 후 각 RWO에 사용자 JSON 저장 | 양 rank1.5, rank당3report, checkpoint Restorable |
| restore | 중앙 명시 자식 생성·별도 start, 새 Pod에서 승인된 동일 PVC 읽기 |2→4step, 양 rank1.875,3report 및 새 checkpoint Restorable |

세 실행은 모두 Succeeded/ReleaseVerified다. 복원 자식은 원본과 다른 attempt/Pod UID이며
남은41,000ms를 적용했다. 코드가 CUDA 장치1개를 확인하고 CUDA tensor/model과
NCCL DDP/all_gather를 사용한다. 메모리값이 N/A인 GB10 용량을 추정하지 않았다.
작은 선형 모델은 수용용 예제이며 제품이 사용자의 학습 모델을 이 모델로 제한하지 않는다.

GPU89,000ms·CPU178,000,000millicore-ms, 내부 Credit267,000μC를 확인했다.
시험 가격은 `GPU-ms + CPU-millicore-ms/1000`, memory0이며 최종 charge와 원장이
정확히 일치했다.3hold Released·미사용/보류0, 예약 반환을 확인했다. 실제 결제는 없다.

먼저 실행한 RWO CPU write/read/new-Pod remount4건도 통과했다. namespace·전용
StorageClass/PVC2·RBAC·Queue를 포함한21bootstrap, GPU rank Job6개, CPU probe4개를
모두 소유 UID 기준으로 회수했다. PV/Longhorn volume 부재·SA401을 확인했다.
기존 Volcano/LWS controller·호스트·기존34DB를 변경하지 않았고 새 DB도 정지·보존했다.

## 구현과 검증 범위

CUDA/NCCL 예제와 해시 기반 GPU 실행 계획, 현재 GPU 점유 보호, GPU/CPU 복합 가격
검증기를 추가했다. 공통 checkpoint 실행기에 workload/result/가격/회계의 확장 지점을
두어 CPU 경로와 동일한 admission/report/checkpoint/cleanup 흐름을 재사용한다.
새 계획은 GPU2개·3attempt·6rank Job·실행당60초를 제한하며 새 DB/agent만 허용한다.

관련63시험(신규11)을 통과했다. 첫 sandbox 시험의1개 DB fixture socket 제약은 새 임시
DB 권한으로 재실행해 해결했다. Ruff/format531파일, mypy330제품 소스·신규/공통 harness3,
OpenAPI·268요구/원본11hash를 검증한다. 전체3,440개는 수집만 했다.
이 단계는 제품 package/schema/dependency 변경이 없으며 v0.83의 schema049·registry49개·
7wheel/390source/data를 유지한다. v0.83과 합해 이번 작업의 고유 관련 시험은517개다.

원시 자료는 `.local/workloads-v084/live/`, GPU 사전·사후 점검과 테스트 로그는
`.local/workloads-v084/`다. 새 보존 DB를 포함한35개 목록은 증거 JSON에 기록한다.

## 다음 큰 구현 단위

1. **사용자 LWS 추론**: 사용자 image/argv의 실행·중지와 기존 ServingDeployment,
   실제 모델 호출·준비 상태·장애 복구·quota/Credit을 연결하고 CPU→GPU 수용한다.
2. **운영 인증·초기 구성**: fixture와 분리한 tenant/admin/principal provisioning,
   제공자 선정 후 실제 OIDC·CLI 로그인/갱신·TLS 배포와 제한 kubeconfig를 검증한다.
3. **운영 규모**:2노드/60초 실험 제한 확장에 앞서 장기 보고/ETA·기한·장애 복구·
   CSI/node loss·독립 측정/fence·배포/upgrade/backup/restore·다중 API/worker를 수용한다.

일반 사용자 GPU 학습의 이 제한된 실측이 모든 모델/규모나 운영 SLA의 완료를 뜻하지 않는다.
복잡한 optimizer/RNG·장기 학습·자동 선점 복원·실제 추론 수용은 남아 있다.
선택형 웹 UI는 API/CLI 기반 운영 경로와 분리된 후속 선택 사항이다.
