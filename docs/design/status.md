# 다음 세션 인계 상태 — v0.13 CR-04a 기간·승인 기반 금액 정정

2026-09-17. 사용자는 다음 개발 단계를 승인했다. Credit은 **내부 사용 예산**이다. 이번에는 기간별 지급/만료·채무 대조와 서로 다른 관리자의 승인 기반 금액 정정(CR-04a)을 구현했다. **CR-04 전체 완료는 아니다.** CR-04b 미확정 원시 사용량 복원·독립 반환 증거 검증은 남아 있다. 제품 전체 진척은 [현황](development-progress.md)을 따른다.

## 원본과 재개 순서

제품 저장소 `/home/san/backup/gpu_platform/platform`, branch main. 기반 commit `0f21003`(v0.12), 이번 commit은 `git log -1`로 확인한다. 상위 docs는 과거 이력이며 제품 repo의 docs가 현재 원본이다. 원본 요구268행과 handoff11 checksum을 보존한다.

[README](../../README.md) → [전체 현황](development-progress.md) → [Credit 설계](credit-budget.md) → [CR-04a 계약](credit-corrections-contract.md) → [CR-03 계약](credit-execution-contract.md) → [개발 증거](development-evidence.md). 기존 관리/가격 기반, quota/신원/agent와 관측 조사 계약도 따른다.

## 이번 구현과 경계

- **010 migration**: append-only 정정 요청/결정, posting의 DebitAdjustment/CreditAdjustment, 순비용 view, attempts의 admin 전용 부족 예산 상세.001~009와 원시 ledger·기존 Charge/가격 snapshot·hold/물리 예약을 보존한다.
- `credit correction request/show/list/decide`, client/API. request는 group·direction·양의 정수 μC·증빙 참조/hash·사유를 고정한다. 현재 policy_admin·If-Match·멱등성·감사를 검사하고 다른 현재 관리자만 결정할 수 있다. Approved/revision2는 posting1개, Rejected/revision2는0개다.
- 요청/승인 시 전체 workload의 종료·반환/정산을 검사한다. 승인 때 requester의 현재 활성 관리자 권한과 원본 Charge/순비용/정정 건수 snapshot을 다시 대조한다. source 변경·과다 환급은 거절한다. 결정·posting·감사·멱등 응답은 원자 commit/rollback한다.
- 승인된 금액은 원래 UTC 기간·wallet·principal/team/project/tenant 예산에 반영한다. 현재 월 grant로 과거 채무를 없애지 않고 과거 기간 상쇄로 현재 잔액을 늘리지 않는다. 원시 사용량·물리 예약/hold finalized는 바꾸지 않는다.
- `credit period/allocations`와 API가 FIFO 지급별 소비/예약·만료/잔여 projection, 순비용·debt·미충당 예약을 제공한다. 원장/hold에서 재구축하며 만료 작업 프로세스가 중단돼도 만료 지급은 사용 불가다. Unknown hold는 계속 보존한다.
- reads는 REPEATABLE READ, writes는 tenant exclusive guard로 CR-03 금융/실행 writer와 직렬화한다. 목록은 bounded signed cursor·현재 manager/admin 권한을 검사한다. 실측 처리량/HA·전용 finance role/OIDC는 아직 없다.
- BudgetExceeded/CreditInsufficient의 scope/needed/available/as_of를 admin diagnostics에만 표시한다. 일반 workload 응답은 기존 wait_reason이며 승인·취소·상태 관측 시 오래된 상세를 지운다.
- `credit_corrections=true`는 확정 금액 정정이다. `manual_accounting_adjustments=false`는 미확정 원시 자원시간 정정까지의 미지원 경계다. `credit_budget/period_budget`은 tenant opt-in, `physical_spending_ceiling=false`다.

증빙 참조/hash는 기록이며 자동 진위 검증이 아니다. 실제 GPU·멀티노드·ETA·추론·kubeconfig 발급은 아직 없다. 실제 개발 DB의 가격/allowance/집행 활성화·추가 관리자 권한·금액 정정은 실행하지 않았다. 테스트의 두 관리자와 지급액은 임시 fixture다.

## 검증과 DB 보존

최종 전체 **169 passed, 2 dependency deprecation warnings, 220.55초**. CR-04a 새 시험13개와 API 재시작을 포함한 독립 API/CLI/worker 여정 확장을 검증했다. 이후 표현 불가능한 기간 종료 입력의422 처리 보완 후 관련13개를 재검증해 모두 통과했다(20.55초).

새 정정 시험13개는 동시20승인1효과·경쟁 환급·원본 변경·자기 승인 거절·현재 권한 철회·감사/정정 posting 실패 rollback·38자리 정수·기간 채무/현재 잔액 분리·FIFO/만료·Unknown 보존·권한/cursor·append-only·admin 상세를 검증한다. 독립 API/CLI/worker 여정은 Pending 요청 후 API 프로세스 재시작과 다른 관리자 승인/재전송·기간 조회까지 확장했다.

ruff101파일·mypy78 source(check_untyped_defs)·고정 OpenAPI·문서 검사를 수행했다. 기존 Starlette TestClient의 httpx/AnyIO 경고2개는 그대로이며 의존성/uv.lock 변경은 없다.

두 실제 로컬 DB를 **009→010 upgrade하고 migration을 재실행**했다. 기존 control/fake_runtime44개 테이블의 행 수·내용 hash와001~009 checksum을 보존했다. attempts.credit_wait_detail 및 credit_postings.correction_id의 새 NULL 필드만 이전 내용 hash 비교에서 제외했다. 신규 정정2개 테이블은 비어 있고 두 DB는 종료했다. 실제 가격/지급/집행/권한/정정은 바꾸지 않았다. [보존 증거](../evidence/credit-corrections-upgrade-2026-09-17.json)를 확인한다.

기존 실패 workload `be7a9e87-a61e-49ae-a622-d96917cd53a2`, attempt `4148fac1-7f80-4ace-90aa-ef34338e09a3`의 **Unknown250m CPU·256Mi** 예약/open interval과 조사 `8fe0e082-b569-405f-ab75-210c03e258e9`의 **Open/revision2**를 보존한다. 확정 원장4행(alice CPU12,250,000/bob7,750,000 millicore-ms,GPU0)과 과거 증거도 그대로다. 해당 tenant의 Credit 집행은 legacy Unknown 때문에 활성화할 수 없다.

## 환경·운영 경계

기존 개발 환경은 `san-Precision-5820-Tower`, Python3.12.10, 격리 로컬 PostgreSQL16.2다. 이번에는 로컬 API/CLI/DB 시험이며 **클러스터 조회·설치·CPU/GPU 작업을 하지 않았다**. 실제 개발 API/worker/agent 상주 실행도 없다.

지정 cluster는 첨부 `/home/san/.codex/attachments/2f28e0cb-c19f-4be8-a57b-7e2cf3aeeb32/test_cluster.yaml`의 **local** context다. v0.8 workstation1 CPU Job5개와 시험 namespace2개/RBAC/SA token 정리는 [과거 검증](cpu-cluster-validation.md)의 사실이며 현재 연결 상태를 재확인한 것은 아니다. 대상 cluster를 다시 묻지 않고 재검증 때 명시 context/새 제한 credential을 사용한다.

`.local/cpu-live` DB/journal/실패 증거를 보존한다. `.local/credit-v013/probe.py`는009→010 일회성 검증 helper다. 두 DB에010까지 적용했고 helper를 재실행하지 않는다. **원본001~010 migration을 수정하지 말고 새 파일로 전진한다.**

## 다음 구현: CR-04b

1. 미확정 원시 사용량과 금액 정정을 분리한 증거 계약을 작성한다. 독립 반환 attestation의 신뢰 주체·서명·cluster/namespace/attempt UID·epoch·할당 집합·종료 시각을 검증한다. 증빙 참조 문자열이나 관리자 메모만으로 반환하지 않는다.
2. 누락된 원시 구간의 복원/정정은 원본 관측과 변경 이력을 보존하는 별도 사건으로 설계한다. 불완전/모순/다른 attempt·stale epoch 증거는 거절하고 Unknown/quota/hold를 유지한다. 데이터가 없으면 시각/자원/가격을 추정하지 않는다.
3. 실제 증거가 충분할 때만 사용량→가격화→원장/hold/physical quota의 원자 반영과 재시작·중복/역순을 검증한다. 승인/검증 주체의 현재 권한과 감사, 금융 정정과 물리 반환의 권한 분리를 유지한다.
4. 기존 실제 CPU 실패는 종료 시각이 없는 상태다. 증거를 확보하지 못하면 사건을 Open으로 보존한다. 해당 사건을 해결한 것처럼 표시하지 않는다. fixture 검증과 실제 cluster 검증을 구분한다.

CR-05의 독립 deadline·node partition·운영 역할/restore/대조·부하, 단일 GPU→멀티노드 학습→report/ETA/checkpoint→추론·제한 kubeconfig·선택 UI도 원래 목표다. 전체 제품/CR-04 완료율을 임의 환산하지 않는다.

## 다음 세션 프롬프트

```text
/home/san/backup/gpu_platform/platform에서 이어가라.
저장소 지침과 docs/design/status.md → development-progress.md →
credit-budget.md → credit-corrections-contract.md → credit-execution-contract.md를 읽어라.
사용자는 개발과 지정 test cluster 사용을 승인했고 Credit은 내부 사용 예산이다.
v0.13 CR-04a 기간/승인 기반 금액 정정과 회귀 증거를 유지하라.
다음 CR-04b는 미확정 원시 사용량 복원/정정과 독립 반환 증거 검증이다.
credit_corrections=true지만 manual_accounting_adjustments/physical_spending_ceiling=false다.
실제 DB에 가격/allowance/집행 활성화/정정/관리자 추가를 하지 않았다.
원본001~010 migration과 과거 증거를 보존하고 새 migration을 추가하라.
실제 실패의 Unknown250m/256Mi·open interval·조사Open/revision2를 보존하라.
금액 정정이나 승인 메모만으로 물리 quota를 반환하지 마라.
cluster는 지정 첨부/local context이며 과거 시험 SA/namespace는 정리됐다.
GPU/멀티노드/ETA/추론/kubeconfig/운영 gate는 미완료다.
실행 증거·전체 현황·구현 경계·다음 티켓을 함께 갱신하라.
```
