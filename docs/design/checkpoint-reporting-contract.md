# v0.20 — checkpoint 실행의 실제 보고·복원 진행률·계보 조회

2026-09-17. G-03d를 보고 확장→API/CLI 조회→장애 복구→실제 통합 검증의 연속 구현으로 진행한다. [v0.19 checkpoint](checkpoint-restore-contract.md)의 파일/시간/Credit 보장을 유지한다. 기존 templatev1~v3의 프로그램과 migration001~016은 변경하지 않는다.

## 실행·보고 계약

새 template **version4**는 v3의 고정 model/optimizer/scheduler/RNG checkpoint에 stdlib SDK 보고를 추가한다. 각 step 뒤2초의 고정 관측 간격이 있고 이 GPU 할당 시간도 과금한다. 최대60초·GPU2·CPU4000m·RAM8Gi·같은 두 아키텍처의 제한은 유지한다. API는 일반 모델·자동 선점·mandatory 보고를 지원한다고 표시하지 않는다.

| mode | 첫 보고 기준점 | 마지막 보고 step | 전체 학습 total | rank별 보고 수 | 이번 실행의 수행량 |
|---|---:|---:|---:|---:|---:|
| baseline | 0 | 6 | 6 | 7 | 6 |
| save | 0 | 2 | 6 | 3 | 2 |
| restore | 2 | 6 | 6 | 5 | 4 |

최초 보고는 모델/optimizer/RNG 복구가 끝난 뒤 발생한다. seq는 실행마다1부터 시작하고 `completed=baseline+seq-1`이다. restore의 baseline2를 새 실행에서 수행한2step으로 계산하지 않는다. 기존 v2의4frame/total3 계약은 그대로다.

새 agent identity는 `report_profile=pod-log-v2`를 광고하며 v2와v4를 지원한다. 기존 identity 파일/등록을 자동 승격하지 않는다. v4에는 checkpoint profile도 필요하다. Authorize·agent journal·group pin·독립 observer 모두 새 report profile과 checkpoint context를 함께 고정한다. v2 report와 checkpoint context의 임의 조합은 거절한다.

Pod에는 인증정보 없이 Pod UID만 주입한다. 별도 collector는 checkpoint 프로그램의 `GPU_PLATFORM_REPORT_V4` frame을 수집한다. 기존 크기/용량/수명 상한, UID/spec 전후검사, seq/body/hash spool, ACK 후 상태, credential 철회를 재사용한다. SQLite registry에는 source profile과 progress contract를 추가하고 기존 v1 행을 보존한다.

## 중앙 등록·복구·ETA

migration017은 agent/source 종류와 불변 producer의 `progress_contract`를 추가한다. contract는 사용자 입력을 받지 않고 중앙 group pin의 checkpoint mode에서 계산한다. 이후 변경/삭제를 DB trigger로 막는다. 새 source는 `kubernetes-checkpoint-log-v1`이다. 중앙은 각 mode의 seq 범위·baseline/total·phase·unit을 다시 검사한다.

Complete의 의미는 **해당 실행 단계의 모든 보고가 중앙에 저장됐음**이다. save는3건 ACK/step2로 Complete지만 전체 학습은2/6이다. 중앙 Complete와 local token 제거는 ACK·철회가 확인된 뒤에만 가능하다. API 단절·중앙 commit 직후 collector 종료 시 같은 body/seq를 재전송한다. 누락/교체/불완전 terminal frame은 InvalidEvidence이고 Complete로 숨기지 않는다.

`GET workload progress`에 `execution_progress`를 추가한다: baseline_step, stage_end_step, total_steps, completed_this_attempt, remaining_steps, stage_complete. 아직 보고가 없으면 수행량·잔여 step은 null이다. 최신 raw 보고 자체를 수정하거나 checkpoint의 step을 보고로 합성하지 않는다.

v4 ETA scope는 **execution-stage**다. 현재 attempt의 실제 양의 진행률 표본만 사용하고 save는step2까지, restore는step6까지의 남은 단계 시간을 추정한다. 최소3표본·30초 창을 유지한다. 부족·stale·peer 누락·수집 장애·비활성 실행은 null과 이유를 제공한다. ETA가 deadline·할당·Credit을 변경하지 않는다. 짧은 고정 데이터 실측은 일반 ETA 정확도 수용 시험이 아니다.

## 부모/자식 작업 조회

`GET /api/v1/workloads/{id}/lineage`, Python `client.lineage(id)`, CLI `gpuctl workload lineage ID`를 추가한다. 부모/자식 어느 ID로 조회해도 같은 root와 ordered items를 반환한다. 현재 버전은 원본과 자식 하나, **최대2개**의 명시적 완전 조회다. 범용 재시도 체인/무제한 그래프/페이지 조회를 가장하지 않는다.

- 신원·현재 project ACL을 먼저 검사하고 tenant/project 범위 안의 관계만 읽는다. 기존 view 권한과 동일하며 타 project는404다.
- 부모/자식·attempt/checkpoint ID, phase/outcome/release, baseline, 시간 한도/소비/잔여/provisional, 확정/미확정 GPU·CPU·RAM 사용량, Credit 원장 차감/hold, 최신 rank0 보고를 제공한다.
- PostgreSQL **단일 statement snapshot**으로 관계·시각·할당·원장·hold·보고를 읽는다. 인덱스로 원본/자식 조회를 제한하고 attempt별64개 구간 상한을 초과하면 오류로 표시한다.
- 전체 시간 예산은 부모의 원래 한도다. 자식에게 넘긴 잔여 한도를 더해 예산을 부풀리지 않는다. 실제 할당 구간 합집합으로 소비 시간을 계산하고 GPU 시간/Credit은 원장 합계로 집계한다.
- ReleaseUnknown 또는 열린 구간이 있으면 provisional을 유지한다. 정산·정정·예산 승인·복구 쓰기를 수행하지 않는다. Credit 합계는 원시 Charge posting이며 별도 운영 adjustment의 배분 조회는 후속이다.

## 검증 순서와 미완료 경계

1. 기존 v1~v3 보고/복구 회귀 → v4 세 mode와 중앙 profile 거절 → restore baseline/시간·계보/ACL·회계 불변 → populated016 checkpoint/history 보존을 검증한다.
2. 지정 두 node의 새namespace/새DB/새PVC에서 baseline→save→restore의 실제 model/RNG 동일성과 Pod 보고를 함께 확인한다. restore에서 API/worker 단절·중앙 commit 뒤 collector exit73·재시작을 검증한다.
3. CLI progress/history/lineage, 한도 이월·Credit 정산, artifact 보관·전용 자원/단기 token 제거, GPUprocess0·모든 DB 중지를 기록한다.

최종 결과와 실패·한계는 [개발 증거](development-evidence.md), [인계](status.md)에 기록한다. node/API 네트워크 partition·독립 deadline·on-demand checkpoint/자동 선점·임의 모델·serving·OIDC/사용자 kubeconfig는 별도 미완료 gate다.

## 2026-09-17 판정

코드/자동 회귀 통과, 실제 통합 수용 미완료다. baseline/save 성공과 실제보고55건·초기restore 수치일치는 확인했지만 플랫폼 TimedOut 및 이후 DNS 지연을 성공으로 바꾸지 않는다. `checkpoint_reporting=experimental-ddp-template-v4-live-acceptance-pending`이다. [실제 증거](../evidence/checkpoint-reports-cluster-2026-09-17.json)에 실패와591,000GPU-ms/μC 정산·완전 정리를 보존했다. 다음은 GPU0 DNS/Endpoint 시점 진단과 새scope에서의 통합 재검증이며 기존v4 program·migration017은 고정한다.
