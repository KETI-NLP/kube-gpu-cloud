# 다음 세션 인계 상태 — v0.14 복구·회계 대조·GPU 실행 기반

2026-09-17. 사용자는 개발을 계속 승인했고 **작은 티켓마다 멈추지 말고 연결되는 기능을 크게 묶어 개발**하도록 요청했다. Credit은 내부 사용 예산이다. 이번에 CR-04b의 제한된 서명 복구 경로, 읽기 전용 회계 대조, 단일 GPU smoke adapter/API/Credit 연결을 함께 구현했다. 실제 GPU·멀티노드·추론 완료는 아니다.

## 현재 원본과 재개 순서

제품 repo `/home/san/backup/gpu_platform/platform`, branch main, 기반174e7be(v0.13). 이번 commit은 `git log -1`로 확인한다. 상위 docs는 과거 이력이며 제품 repo 문서가 현재 원본이다. 원본 handoff11 checksum·요구268행을 보존한다.

[README](../../README.md) → [전체 현황](development-progress.md) → [v0.14 연결 계약](release-recovery-and-gpu-contract.md) → [Credit 원자 집행](credit-execution-contract.md) → [금액 정정](credit-corrections-contract.md) → [CPU 실제 이력](cpu-cluster-validation.md) → [개발 증거](development-evidence.md).

## 이번 구현

- 011: append-only recovery challenge/evidence/decision, 범위 고정·철회 전용 issuer registry. 기존001~010은 변경하지 않았다. GPU runtime/kind CHECK를 확장했다.
- 독립 evidence 패키지의 Ed25519/domain separation/canonical JSON, agent/server 공동 사용. cryptography50.0.1을 uv.lock에 추가했다. agent는 이제 crypto 의존성이 있다.
- requester/observer owner/approver 분리, 활성 권한 재확인, If-Match/멱등성/감사. 10분 challenge의 attempt/generation/epoch/grant/known allocations·원본 snapshot을 고정한다.
- 서명된 전체 종료 증거 승인 시 열린/누락 구간→원시 원장→Credit 가격화→quota/hold 반환→Finished/조사 Recovered→Stop operation/outbox fence를 원자 처리한다. 기존 닫힌 구간 재작성·모순 증거·증거 없는 반환은 거절한다.
- `gpu-platform-observer`는 별도 `recovery-observer` SA로 GET/자기 신원 조회만 수행한다. terminal retained Job/알려진 모든 Pod/Ready node·UID·manifest를 검증하고 원시 snapshot과 증거를0600에 저장한다. 실제 실행 agent를 stop/cleanup하는 도구는 아니다.
- `gpuctl recovery`의 키 등록/철회, challenge/show/list, evidence/decide, reconcile과 client/API/OpenAPI를 제공한다. 회계 대조는 quota 합계·rounding/Charge·hold 반환의 불일치를 제한된 목록으로 보고하고 데이터를 바꾸지 않는다.
- `GpuJobs`는 CPU reconcile/journal/fencing/cleanup을 공유한다. 고정1node/1GPU/1000m/2Gi/최대60초 CUDA 행렬 smoke. 별도 pool…338/template…225. GPU runtime등록·가격 binding·원시 사용량·Credit hold/정산을 연결했다.
- GPU 예제와 최소 namespace/RBAC/SA/quota/default-deny bootstrap 초안을 추가했다. 실제 cluster에 적용하지 않았다. 기존 두 DB에는 seed 없이 migration만 적용해 새GPU pool도 아직 없다.

`gpu_job_adapter=experimental-fixture-tested`, `signed_release_recovery=true`, `accounting_reconciliation=true`. `manual_accounting_adjustments`, `physical_spending_ceiling`, `offline_deadline`은 false다. 서명은 신뢰하는 관측자의 주장 검증이며 악의적 cluster/관측자나 node partition에서 물리 종료를 절대 보장하지 않는다. 실제 실행 프로세스·자격 증명 격리 및 별도 운영 검증이 남는다.

## 검증과 보존

최종 전체 회귀 **216 passed, 2 dependency deprecation warnings, 281.64초**. ruff113파일·mypy86 source·고정 OpenAPI·문서 검사와6개 wheel 빌드가 통과했다. 별도 venv에 agent/evidence+고정 crypto 의존성을 설치해 서버 부재와 서명 왕복도 검증했다. 새 시험47개: 서명 복구19, GPU6, 독립 관측21, 별도 API/CLI 재시작1. 기존169개와 함께 전체216개다. GPU fixture는 물리 GPU를 사용하지 않는다. CPU/GPU observer→API 원자 복구 통합에서 PostgreSQL `+00:00`와 agent `Z` 시각 표기 불일치를 발견해 수정했고 두 경로를 재검증했다.

두 실제 로컬 DB `.local/postgres`, `.local/cpu-live/postgres`를 **010→011**로 올리고 migration을 재실행했다. 각 기존46테이블의 모든 행수·내용 hash와001~010 checksum이 동일하고 새4테이블은 비어 있다. 가격·지급·집행·관리자·실제 issuer/승인은 설정하지 않았다. 두 DB는 종료했다. [DB 보존 증거](../evidence/recovery-gpu-upgrade-2026-09-17.json).

과거 실패 workload `be7a9e87-a61e-49ae-a622-d96917cd53a2`, attempt `4148fac1-7f80-4ace-90aa-ef34338e09a3`의 **Unknown250m CPU·256Mi/open interval**, 조사 `8fe0e082-b569-405f-ab75-210c03e258e9`의 **Open/revision2**를 보존한다. 확정 원장4행(alice CPU12,250,000/bob7,750,000 millicore-ms, GPU0)도 같다. 기존 terminal timestamp가 없는 사건은 새 기능으로 자동 해결되지 않는다. 해당 tenant의 Credit 집행은 legacy Unknown 때문에 활성화할 수 없다.

`.local/recovery-v014/upgrade_probe.py`는010→011 일회성 검증용이며 재실행하지 않는다. `.local/credit-v013/probe.py` 등 과거 probe도 재실행하지 않는다. **001~011을 수정하지 말고 새 migration으로 전진**한다.

## 현재 환경

개발 호스트는 기존 san-Precision-5820-Tower/Python3.12.10/개발용 PostgreSQL16.2다. 실제 실행 cluster는 첨부 `/home/san/.codex/attachments/2f28e0cb-c19f-4be8-a57b-7e2cf3aeeb32/test_cluster.yaml`의 `local` context다. kubeconfig/token을 출력하거나 Git에 저장하지 않는다.

이번에는 **2026-09-17 07:37 UTC** 읽기 전용 재조회했다. workstation1=AMD64/GPU1/Ready, spark-6bd6=ARM64/GPU1/Ready. workstation2=AMD64/Ready이지만 unschedulable/GPU0. [readiness 증거](../evidence/gpu-readiness-2026-09-17.json). allocatable은 여유 GPU 수가 아니며 현재 점유·driver/CUDA/image 호환성은 미확인이다. 새 Job/설치/RBAC 변경은 없었고 개발 API/worker/agent 상주 프로세스도 남기지 않는다.

과거 시험 namespace/SA/RBAC는 정리된 상태이므로 다음 실제 검증에는 새 제한 credential을 발급한다. 기존 admin kubeconfig는 bootstrap/read-only 확인에만 쓰고 agent 실행에 그대로 전달하지 않는다. 대상 test cluster를 다시 묻지 않고 지정 context를 명시한다.

## 다음 개발 묶음

1. G-01: workstation1 GPU 현재 점유·driver·AMD64 PyTorch/CUDA digest를 확인하고 새 제한 시험 환경을 만든다. API/CLI 실제 CUDA 정상·실패·취소·create 응답 유실·Credit 정산·정리까지 묶어서 검증한다. 과거 Unknown을 지우지 않도록 별도 새 개발 상태를 사용한다.
2. R-14: 같은 새 시험에서 terminal evidence를 보존한 agent 관측 유실을 만들고 독립 SA/키·별도 관리자 승인 복구를 실측한다. Missing/모순/만료는 Unknown과 hold를 보존해야 한다. cleanup은 승인 API와 별도다.
3. 이어 G-02 실제 멀티노드 학습: 두 GPU 노드의 아키텍처별 image·통신/NCCL·저장소·rank/world-size 및 gradient 동기화, 부분 실패/복구 수용 시험. 준비되지 않은 구성은 추측하지 않는다.

CR-04b 일반 원시 구간 정정·CR-05 독립 deadline/partition/restore·운영 역할/부하, report/ETA/checkpoint, 추론과 제한 kubeconfig 발급도 원래 핵심 목표다. 위 작업을 작은 단계별 사용자 재확인으로 쪼개지 않고 연결되는 구현/테스트/문서 단위로 수행한다.

## 다음 세션 프롬프트

```text
/home/san/backup/gpu_platform/platform에서 이어가라.
사용자는 지정 test cluster 개발과 연결 기능을 크게 묶는 진행을 승인했다.
status.md → development-progress.md → release-recovery-and-gpu-contract.md를 읽어라.
v0.14는 독립 서명 복구·회계 대조·GPU smoke adapter/API/Credit fixture까지 구현했다.
GPU 물리 실행은 미검증이며 다음 G-01/R-14 실제 CUDA·Credit·독립 복구·정리를 묶어서 진행하라.
cluster local의 workstation1은 AMD64/GPU1, spark-6bd6은 ARM64/GPU1(마지막 조회2026-09-17).
여유량/driver/image는 새로 확인하라. 과거 시험 SA/namespace는 정리됐으므로 새 제한 credential을 써라.
실제 DB 두 개는011, 중지 상태이며 기존46테이블·미해결 CPU Unknown250m/256Mi를 보존했다.
가격/지급/집행/추가 관리자/실제 recovery issuer는 설정하지 않았다.
새 실제 GPU 실험은 별도 상태로 진행하고 과거 Unknown을 허위 증거로 해제하지 마라.
001~011 migration/원본 handoff11 checksum/요구268행을 보존하라.
기능 구현과 실제 실행 증거를 구분하고 다음 인계·전체 현황도 갱신하라.
```
