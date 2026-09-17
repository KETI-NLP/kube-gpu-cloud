# 다음 세션 인계 상태 — v0.15 실제 GPU·Credit·독립 복구

2026-09-17. 사용자는 지정 test cluster 개발을 승인했고 **연결되는 구현·테스트·문서를 크게 묶어 진행**하도록 요청했다. Credit은 내부 사용 예산이다. 이번에는 실제 CUDA·취소·Pod 실패·agent 프로세스 장애·독립 서명 복구와 정리까지 진행했다. 멀티노드 학습/추론·운영 완료는 아니다.

## 재개 위치와 읽기 순서

제품 repo `/home/san/backup/gpu_platform/platform`, main. 기반6dfadbe(v0.14), 이번 commit은 `git log -1`. 원본 handoff11 checksum·요구268행 보존. 상위 docs보다 이 repo의 현재 문서를 따른다.

[README](../../README.md) → [전체 진척](development-progress.md) → [실제 GPU 검증](gpu-cluster-validation.md) → [복구/GPU 계약](release-recovery-and-gpu-contract.md) → [실행 설계](execution-contract.md) → [Credit 집행](credit-execution-contract.md) → [개발 증거](development-evidence.md).

## 이번에 구현·검증한 것

- 실제 API 응답의 `1000m/2048Mi`와 `1/2Gi`를 같은 자원량으로 비교하도록 agent에 정확한 유리수 Quantity 비교기를 추가했다. requests/limits에만 적용하고 추가 장치·누락/초과 자원·다른 security 설정은 거절한다. 기존 manifest hash/저널을 바꾸지 않았다.
- 실제 취소를 관측하도록 operator config에 `gpu_smoke_hold_seconds=0|20`을 추가했다. 기본0 명령은 그대로이며20은 CUDA 결과 출력 뒤 할당을 유지하는 고정 대기다. CPU에는 허용하지 않고 기존 config hash를 덮어쓸 수 없다. 최대60초는 그대로다.
- [실제 검증 도구](../../scripts/validate_gpu_live.py): 별도 DB/API/worker/CLI/agent 프로세스, 제출 재전송, Job POST 뒤 agent os._exit(73), UID조건 Pod 실패 주입, 독립 observer 서명·별도 관리자 승인, 원시 ledger/Credit/hold/대조, terminal cleanup. 명시적 run directory와 준비 namespace UID/run annotation을 검사한다.
- 기존 v0.14 GPU 실행/서명 복구 코드를 실제 클러스터에서 검증했다. API `gpu_job_adapter=experimental-single-gpu-smoke-tested`. 범용 `gpu_execution/kubernetes/multi_node_training/serving/cluster_access/offline_deadline/physical_spending_ceiling=false`는 유지한다.

전체 회귀 **239 passed,2 dependency deprecation warnings,287.49초**. 새23개 시험, ruff116파일, mypy87 source, OpenAPI·문서 검사·6개 wheel build 통과. 의존성/uv.lock·DB migration 변경은 없다. migration001~011을 수정하지 않는다.

## 실제 실행 결과

[증거 JSON](../evidence/gpu-cluster-2026-09-17.json)에8 GPU Job과 두 namespace 정리를 기록했다. job당1GPU/1000m/2Gi/최대60초, 순차 실행. 실제 할당 합계53,000GPU-ms=시험 가격53,000μC. 이 시간은 utilization이 아닌 scheduled→finished 구간이며 CPU/준비/대기를 포함한다.

- 기본 정상 CUDA: TITAN RTX, torch2.5.1+cu124/CUDA12.4, 결과 sum8575959040.0. pinned imageID 확인.
- 최초 실행의 Quantity 결함은 기존 Job/관측 증거를 보존해 정산했다. 시작 확인창 만료로 플랫폼 Cancelled였으므로 새 정상 시험을 별도로 통과했다.
- 빠른 취소는 자연 완료와 경합했다. 별도20초 대기 profile에서 실제 exit137 취소를 확인하고10초만 정산했다.
- 실제 생성 직후 agent process exit73·worker 재시작 후 동일 Job UID로 Succeeded 복구.
- 독립 관측: agent 미전송/비활성화→Open/Unknown·available=null을 확인, 별도 SA/키→별도 관리자 승인으로3초 정산·조사Recovered·quota/hold 반환. 이 신원들은 한 세션에서 운영한 시험 신원이며 다른 조직 사람의 검토를 의미하지 않는다.
- 첫 Pod 실패 주입 시도는 실제 PodPending 조건에서 중단됐다. 원래 Job은 정상 정산한 뒤 새 Running Pod만 UID/resourceVersion DELETE하여 실제 Failed·6초 정산을 확인했다.

두 새 DB에 각각1,000,000μC를 내부 시험용으로 지급하고1μC/GPU-ms(CPU/RAM0) 가격·계층 예산·집행을 API/CLI로 설정했다. `gpu-live-v015`의 잔여986,000μC, `gpu-hold-v015`의 잔여961,000μC. 각 작업의 hold/물리 예약은 모두Released이며 조회 대조consistent였다. 임의 금액 정정이나 quota SQL0 처리 없이 실제 구간을 정산했다.

## 환경과 정리

개발 호스트 `san-Precision-5820-Tower`/Python3.12.10를 재확인했다. 실행 cluster는 첨부 `/home/san/.codex/attachments/2f28e0cb-c19f-4be8-a57b-7e2cf3aeeb32/test_cluster.yaml`의 **local** context다. 대상 cluster를 다시 묻지 않는다. 관리자 kubeconfig/token을 출력하거나 Git에 저장하지 않는다.

workstation1은AMD64/TITAN RTX24GiB, driver610.43.02, v1.35.5+rke2r2, UIDcc37d04e-4cc6-4613-b278-7b1f5ee6bea2다. kube-system UID6ed4093c-ef08-4bab-947c-d60283ac91d1. Runtime은 직접 API `https://10.1.92.12:6443`와 CA SHA256 `9ec55674a2fd95cd13d891b6d19679e6f9dcc80c136076fbc8ab192297b44a86`를 사용했다. 다음 실행 때 재검증한다.

GPU image는 `docker.io/pytorch/pytorch@sha256:c8268a92a69bd500f8be0e665b2630ee006dadaf7bfbc24249141b15ff622755`(2.5.1-cuda12.4-cudnn9-runtime/linux-amd64)다. 첫 CPU-only 준비 Job1개는 NVIDIA_VISIBLE_DEVICES=void/GPU0이었다. 이미지 cache만 workstation1에 남는다.

두 시험 namespace `gpu-platform-dev-p-gpu-v015`, `gpu-platform-dev-p-gpu-v015-hold`와26개 bootstrap 자원, 모든 Job/Pod를 정리했다. 네 SA token의200→401을 확인하고 해당 로컬 token·observer 개인키를 삭제했다. 첫 namespace의 RBAC24검사와 GPU2 quota/privileged PSA dry-run403이 통과했다. NetworkPolicy data plane·node partition은 미검증이다.

`.local/gpu-live-v015`, `.local/gpu-hold-v015`의 새 PostgreSQL DB·journal·evidence는 보존하고 API/worker/agent/DB는 모두 중지했다. 두 DB는011이다. 각 디렉토리의 일회성 bootstrap/run/cleanup helper는 정리한 namespace/token으로 다시 실행하지 않는다. 재현에는 새 scope/UID/단기 credential을 준비한다. `validate_gpu_live.py --resume`은 미완료 run의 기존 intent/멱등 key를 보존하는 용도다.

## 반드시 보존할 과거 상태

기존 `.local/postgres`, `.local/cpu-live/postgres`는011/중지 상태이며 이번 작업에서는 접속·seed·권한 변경을 하지 않았다. 과거 workload `be7a9e87-a61e-49ae-a622-d96917cd53a2`, attempt `4148fac1-7f80-4ace-90aa-ef34338e09a3`의 **Unknown250m/256Mi/open interval**, 조사 `8fe0e082-b569-405f-ab75-210c03e258e9`의 **Open/revision2**를 그대로 보존한다. 과거 확정 원장4행(alice CPU12,250,000/bob7,750,000 millicore-ms/GPU0)도 그대로다.

새 GPU 성공 증거를 과거 CPU 실패의 종료 시각으로 사용하지 않는다. 과거001~011 upgrade helper는 일회성이며 재실행하지 않는다. 다음 schema 변경은012부터 추가한다.

## 다음 개발 묶음: G-02 실제 멀티노드 학습

1. 지정 두 GPU 노드의 현재 GPU·driver·compute capability·아키텍처/이미지 호환성, Pod 통신·collective·저장소를 조사한다. 현재 알려진 workstation1=AMD64/Turing, spark-6bd6=ARM64/GPU1은 동일 image가 동작한다는 뜻이 아니다. 미확인 값을 추측하지 않는다.
2. 조사 결과를 반영한2노드 Python 학습 adapter/템플릿·API 자원/상태 모델·실행 grant/fencing·전체 종료 증거·Credit 가격/hold 연결을 함께 구현한다. 1GPU smoke의 불변 manifest/과거 DB를 보존한다.
3. rank0/1·world_size2, 서로 다른 node UID/GPU, 실제 forward/backward와 gradient 동기화/모델 결과를 증거로 남긴다. 한쪽 rank 실패/agent 단절·취소 시 양쪽의 실제 종료 증거 이전에는 quota/hold를 반환하지 않는다. GPU-time은rank별합, 경과시간은합집합으로 대조한다.
4. 실제 설치/CRD/framework 선택은 환경 조사 후 결정한다. 필요한 준비가 없으면 조사·계약·로컬 검증을 먼저 완성하고 정확한 미확인/차단 항목을 남긴다. 모의 실행을 멀티노드 GPU 성공으로 표시하지 않는다.

이후 report/ETA/checkpoint, 추론, 제한 kubeconfig 발급을 진행한다. CR-04b 일반 구간 정정·CR-05 독립 deadline/node partition/restore·운영 역할/부하도 남는다. 사용자 재확인은 실제 미확인 필수 입력이 있을 때만 하며 작은 구현 단계마다 멈추지 않는다.

## 재개 프롬프트

```text
/home/san/backup/gpu_platform/platform에서 이어가라.
status.md → development-progress.md → gpu-cluster-validation.md → release-recovery-and-gpu-contract.md를 읽어라.
사용자는 지정 test cluster 개발과 연결 기능을 크게 묶는 진행을 승인했다. Credit은 내부 예산이다.
v0.15 실제 GPU8 Job·Credit/독립복구·정리와239개 회귀를 보존하라.
다음 G-02는 아키텍처가 다른2GPU 노드의 호환성 조사→Python adapter/API/Credit→실제 학습/부분실패 시험이다.
workstation1 AMD64/TITAN RTX와 spark-6bd6 ARM64의 현재 상태를 재검증하고 framework/image/network를 추측하지 마라.
과거 CPU Unknown250m/256Mi를 보존하고 새 시험은 별도 상태로 진행하라.
이번 GPU namespace/SA는 모두 정리됐고 token도 삭제됐다. 다음 실행에 새 제한 credential을 준비하라.
기존4개 로컬DB는011/중지 상태다. 원본001~011 migration·요구268행·handoff11checksum을 보존하라.
실제 테스트 결과와 구현/미검증 경계를 구분하고 진행 현황·다음 인계까지 함께 갱신하라.
```
