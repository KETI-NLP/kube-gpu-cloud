# 다음 세션 인계 상태 — v0.12 CR-03 Credit 원자 승인·정산

2026-09-17. 사용자는 후속 개발을 승인했고 Credit은 **실제 결제 없는 내부 사용 예산**으로 확정했다. 이번에 CR-03 quota+Credit 원자 승인/hold·실행 정산을 구현·검증했다. 전체 진척은 [기능별 현황](development-progress.md)을 따른다. 실제 GPU 제품 통합 전 단계이며 테스트 수를 전체 완료율로 환산하지 않는다.

## 원본과 재개 순서

제품 저장소 `/home/san/backup/gpu_platform/platform`, branch main. 기반 commit `bb7aa34`(v0.11), 이번 commit은 `git log -1`로 확인한다. 상위 docs는 과거 이력이며 제품 repo의 docs가 현재 원본이다. 요구268행과 원본 handoff11 checksum을 보존했다.

[README](../../README.md) → [전체 현황](development-progress.md) → [Credit 설계](credit-budget.md) → [CR-03 계약](credit-execution-contract.md) → [CR-02 계약](credit-management-contract.md) → [CR-01 계약](credit-foundation-contract.md) → [개발 증거](development-evidence.md). 공통 구현/quota/신원/agent 계약과 v0.9 관측 조사도 따른다.

## 이번 구현과 경계

- **009 migration**: tenant 영구 opt-in, workload의 credit_enforced snapshot, attempt별 hold·네 budget 연결.001~008은 그대로다. 기존 workload는 false이며 과거 사용량을 임의 가격으로 소급 차감하지 않는다.
- `credit enforcement/enable` API·CLI·client. local policy_admin의 현재 권한·revision/key/reason·원자 감사. tenant 전체를 전환하며 비활성화 API는 없다. 기존 미종료/미확정 작업·예약·open interval·미처리 outbox가 남아 있으면 거절한다.
- 활성화 후 새 workload는 현재 가격 binding·지급과 tenant/principal/team/project 네 budget을 확인한다. quota reservation+execution grant+Credit hold+Authorize outbox+감사가 같은 transaction이다. 실패하면 가격 snapshot까지 rollback하고 wait_reason만 별도 보존한다.
- 사용자 다중 project 사용 합계·alias 우회 차단, 단일 project wallet 차감, 기존 가격/소속/예산 revision snapshot 보존. 최대 비용은 남은 시간+명시 cleanup margin이며 UTC 월 경계를 넘는 신규 승인은 보류한다.
- 기존 자원시간 ledger를 정확한 분수 누적으로 가격화한다. 확정/잠정/미사용 hold를 중복 계산하지 않고 완전 반환 증거 뒤에만 미사용분을 반환한다. 정산 DB 오류 시 quota·원시 ledger·hold도 함께 rollback한다.
- Unknown/valid_until 경과/해결 전 과거 월 채무는 tenant 신규 승인을 보류한다. 시간 경과나 월 변경만으로 환급·채무 소멸하지 않는다. 현재 금융 쓰기는 tenant gate로 직렬화하며 대규모 처리량 검증은 남았다.
- capabilities의 `credit_admission_supported=true`; `credit_budget/period_budget`은 해당 tenant 활성 여부다. `physical_spending_ceiling=false`, `manual_accounting_adjustments=false`다. 비활성 tenant는 available/held/provisional=null. 활성 tenant는 held/provisional 및 권한에 따른 available/debt를 표시하며 불확실 노출 시 available=null이다.

실제 가격/allowance는 fixture 외에 설정하지 않았고 두 실제 로컬 DB의 집행도 **비활성**이다. `.local/cpu-live` tenant는 기존 Unknown 때문에 현재 전환이 거절된다. CR-04 만료·기간 채무 해결·누락 사용량/상쇄 정정·승인자 분리는 아직 없다. 상세 부족 scope/needed/available 대기 DTO도 후속이다.

## 검증·업그레이드

최종 전체 **156 passed,2경고,187.65초**. CR-03 새 실행 시험14개와 기존 독립 HTTP/CLI 시험 확장을 포함한다. 50동시 승인→1 hold/예약, 같은 attempt 재시도, 다중 project 개인 예산, cap/team 변경, 정산 DB 실패/lease 재시도, Unknown/기한 경과, 월 경계·과거 월 채무, 전환 시 legacy/현재 권한을 검증했다. 독립 API/CLI/worker가 모의 실행·취소·Charge·예약 반환을 처리했다. 기존 Starlette TestClient의 httpx/AnyIO 경고2개는 그대로다.

ruff96파일·mypy74 source(check_untyped_defs)·OpenAPI 일치·문서 검사를 통과했다. 의존성/uv.lock 변경은 없다. 상세 재현/범위는 [개발 검증 기록](development-evidence.md)에 기록했다.

두 실제 로컬 개발 DB를 **008→009 upgrade하고 migration을 재실행**했다. 기존 control/fake_runtime41개 테이블의 행 수·내용 hash와001~008 checksum을 보존했다. workload의 새 credit_enforced=false 필드만 이전 내용 hash 비교에서 제외했다. 신규3개 테이블은 비어 있고 두 DB는 종료했다. [upgrade 증거](../evidence/credit-execution-upgrade-2026-09-17.json)를 확인한다.

기존 실패 workload `be7a9e87-a61e-49ae-a622-d96917cd53a2`, attempt `4148fac1-7f80-4ace-90aa-ef34338e09a3`는 **Unknown250m CPU·256Mi** 예약/open interval을 유지한다. 조사 사건 `8fe0e082-b569-405f-ab75-210c03e258e9`는 **Open/revision2**다. 종료 시각을 추측하거나 Credit/검토 메모/namespace 삭제로 반환하지 않는다. 확정 원장4행(alice CPU12,250,000/bob7,750,000 millicore-ms,GPU0)과 과거 CPU/조사/Credit 증거는 그대로다.

## 환경·운영 경계

기존 개발 환경은 `san-Precision-5820-Tower`, Python3.12.10, 격리 로컬 PostgreSQL16.2다. 이번에는 로컬 DB/API/CLI 시험·upgrade만 실행했고 **클러스터 조회·설치·CPU/GPU 실행은 하지 않았다**. 시험용 임시 DB/loopback API/worker는 종료됐다. 실제 개발 API/worker/agent를 상주 실행하지 않는다.

지정 cluster는 첨부 `/home/san/.codex/attachments/2f28e0cb-c19f-4be8-a57b-7e2cf3aeeb32/test_cluster.yaml`의 **local** context다. v0.8에서 workstation1의 CPU Job5개를 실행했고 시험 namespace2개/RBAC/SA token을 정리했다. 이는 [과거 CPU 검증](cpu-cluster-validation.md)의 사실이며 현재 연결/노드 상태를 새로 확인한 것은 아니다. 기존 단기 credential을 재사용하지 않는다. cluster 대상 자체는 확정했으므로 다시 묻지 않는다.

`.local/cpu-live` DB/journal/실패 증거를 보존한다. `.local/credit-v012/probe.py`는008→009 일회성 보존 검증 helper이며 재실행하지 않는다. 두 DB가009까지 적용됐으므로 **원본001~009 migration을 수정하지 말고 새 파일을 추가**한다.

## 다음 구현: CR-04

1. grant별 사용 배분·만료·재시작·UTC 기간 경계를 명시하고 승인된 채무 해결 계약을 먼저 작성한다. 현재 과거 월 채무 gate는 새 현재 월 grant만으로 해제되지 않는다. 가격/사용량을 추측하거나 원장을 덮어쓰지 않는다.
2. 누락 사용량/상쇄 금액 정정을 append-only 사건으로 설계하고 requester/approver를 분리한다. 현재 권한·scope·revision·멱등성·감사 원자성을 검증한다. 금액 정정과 물리 quota 반환 권한을 분리한다.
3. Unknown hold는 독립 반환 증거 없이는 보존한다. 승인 전/후 장애와 중복 요청·재시작·월 변경에도 이중 차감/환급이 없음을 검증한다. 과거 DB와 원본 migration checksum 보존을 반복 확인한다.
4. BudgetExceeded의 scope/needed/available 대기 상세 및 과거 채무 진단을 API/CLI에 보강한다. 현재 최소 wait_reason·balance exposure_blocked 표시를 유지한다.
5. 공통 잠금 순서 tenant guard→tenant Credit gate→workload→정렬 policy/quota→계정/hold/원장→outbox/audit를 지킨다. 관측/정산/격리까지 포함하며 임의 역순 lock을 추가하지 않는다.

CR-05는 독립 물리 deadline·node partition·운영 권한/복구·지속 부하다. 실제 GPU→멀티노드 학습→report/ETA/checkpoint→추론·제한 kubeconfig 발급·선택 UI도 원래 목표로 유지한다. OIDC·remote TLS·CSI/HA·복원/버전 공존은 미완료다.

## 다음 세션 프롬프트

```text
/home/san/backup/gpu_platform/platform에서 이어가라.
저장소 지침과 docs/design/status.md → development-progress.md →
credit-budget.md → credit-execution-contract.md → credit-management-contract.md를 읽어라.
사용자는 개발과 지정 test cluster 사용을 승인했고 Credit은 내부 사용 예산이다.
v0.12 CR-03 원자 승인/hold/정산과 전체156개 회귀를 유지하라.
다음 CR-04 만료·기간 채무 해결·누락 사용량/상쇄 정정·승인자 분리를 구현하라.
credit_budget/period_budget은 tenant opt-in이며 physical_spending_ceiling=false다.
두 실제 로컬 DB는009 적용 후 중지했고 가격/배정량/집행을 설정하지 않았다.
원본001~009 checksum과 과거 증거를 보존하고 새 migration을 추가하라.
실제 실패의 Unknown250m/256Mi·open interval·조사Open/revision2를 보존하라.
기존 미확정 작업 때문에 해당 tenant는 지금 집행 활성화가 거절된다.
cluster는 지정 첨부/local context이고 기존 시험 SA/namespace는 정리됐다.
GPU/멀티노드/ETA/추론/kubeconfig/운영 gate는 아직 미완료다.
코드·실행 증거·전체 현황·구현 경계·다음 티켓을 함께 갱신하라.
```
