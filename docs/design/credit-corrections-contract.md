# v0.13 CR-04a — 기간 대조·승인 기반 Credit 금액 정정

2026-09-17. 구현 계약. [CR-03](credit-execution-contract.md)의 예약/정산과 물리 반환 규칙을 유지한다. Credit은 내부 사용 예산이며 실제 결제는 없다. 이번 범위는 기간별 지급/만료·채무 진단과 확정 비용의 승인 기반 금액 정정이다. 누락된 물리 사용 구간이나 종료 시각을 자동 생성하지 않는다.

## 기간·지급과 만료

지급은 현재 UTC 월에만 가능하며 모든 지급은 그 월 말에 만료된다. 임의 만료일/이월/기간 간 이동은 지원하지 않는다. 같은 월의 지급은 공용 project wallet의 대체 가능한 allowance다. 후속 지급은 같은 월의 기존 비용도 충당할 수 있지만 과거 월의 채무를 현재 월 지급으로 없애지 않는다.

기간 대조는 원래 Charge와 승인된 DebitAdjustment를 더하고 CreditAdjustment를 뺀 순비용을 사용한다. 지급별 사용 배분은 valid_from,id 순서의 FIFO로 재계산한다. 먼저 순확정 비용을 배분하고 남은 지급에 unconsumed+provisional hold를 배분한다. 이를 원장과 hold에서 재구축 가능한 projection으로 제공한다. 배분 조회가 새로운 차감/환급 posting을 만들지 않는다. 비용보다 지급이 적으면 나머지는 기간 debt, 예약보다 잔여 지급이 적으면 unfunded exposure로 따로 표시한다.

기간 종료 뒤 미사용 지급은 spendable=0, expired_unused로 표시한다. 만료 이벤트 worker의 실행 여부에 의존하지 않는다. 늦은 확정 비용/승인된 정정으로 과거 projection은 달라질 수 있으므로 as_of를 반환한다. Unknown/기한 지난 hold는 여전히 예약 상태이며 만료로 반환되지 않는다. 재시작도 원장·hold·요청/결정 데이터를 재사용한다. 다중 페이지는 live 조회이며 immutable export가 아니다.

## 정정 요청과 결정

기존 가격 snapshot/UTC 기간/소속이 있는 rounding group에 양의 정수 μC 금액과 direction Debit 또는 Credit을 요청한다. Debit은 증빙으로 확인한 추가 비용, Credit은 비용 상쇄다. 가격 없는 과거 작업을 자동 가격화하지 않는다. 요청은 현재 local policy_admin만 생성하며 reason·evidence_ref·SHA256·If-Match0·멱등 key가 필요하다. 증빙 참조는 외부 다운로드 없이 보존하며 hash만으로 증거 진위를 검증했다고 보지 않는다.

대상 workload의 모든 attempt가 종료되고 모든 reservation/hold가 Released이며 열린 사용 구간이 없어야 한다. 요청 당시 원래 누적 Charge와 승인된 순정정액/정정 건수를 snapshot으로 저장한다. Pending/revision1 요청에 별도의 현재 policy_admin이 approve 또는 reject(reason/If-Match1/key)한다. requester=approver는 거절하고 승인 시 요청자의 현재 활성 관리자 권한도 다시 확인한다. 요청 뒤 원본 비용 또는 선행 정정이 바뀌면 SourceChanged로 거절하며 새 요청이 필요하다.

request와 decision은 append-only이고 결정은 요청당 한 개다. Approved/revision2만 하나의 Credit 또는 Debit posting을 만든다. Credit은 대상 group의 현재 순비용을 넘을 수 없다. 두 요청이 동시에 전체 환급을 요청해도 하나의 승인 뒤 다른 요청은 source 변경으로 차단된다. Rejected/revision2는 posting을 만들지 않는다. 재전송은 현재 권한 확인 후 저장된 응답을 반환한다. 결정·posting·감사·멱등 응답은 같은 transaction이며 어느 쓰기 실패라도 전체 rollback한다.

금액은 원래 group의 project wallet·principal·team·tenant 및 원래 UTC 월에 귀속한다. 원시 자원 ledger·exact fraction/원래 Charge·hold finalized·physical reservation은 수정하지 않는다. 따라서 hold finalized는 원래 측정 비용이고 순금액 정정은 별도 원장에서 조회한다. 과거 월 순비용이 그 월 지급 이하가 된 경우에만 과거 debt gate가 해소되며 다른 Unknown gate는 유지된다. 승인된 상쇄로 새 현재 월 Credit을 지급하지 않는다.

## API·인가·잠금

`POST /api/v1/credit/corrections`, `GET /api/v1/credit/corrections/{id}`, `GET /api/v1/credit/corrections?project_id=...`, `POST /api/v1/credit/corrections/{id}:decide`를 제공한다. read는 현재 project manager/tenant policy_admin, write는 서로 다른 policy_admin 신원이다. 타 project/tenant 접근은 기존 ACL/404 규칙을 따른다. 기존 entries는 정정 kind·group_id·correction_id를 추가하고 본인 원장 권한을 유지한다. 증빙 참조는 제한된 correction read에서만 제공한다.

`GET /api/v1/credit/periods?project_id=...&period_start=...`와 `GET /api/v1/credit/grant-allocations?...`는 manager/admin에게 기간 비용·채무·만료와 지급별 projection을 제공한다. 기간 입력은 명시 UTC 월 시작이다. 목록은 bounded signed cursor이며 매 페이지 현재 권한을 확인한다. reads는 REPEATABLE READ, 관리 writes는 tenant exclusive guard이므로 CR-03의 tenant Credit gate/worker와 직렬화된다.

CreditInsufficient/BudgetExceeded는 scope·needed/available μC·측정 시각을 대기 snapshot으로 저장한다. 전체 계층 예산이 다른 사용자에게 노출되지 않도록 상세는 policy_admin의 diagnostics에만 포함하고 일반 사용자는 기존 wait_reason을 사용한다. 승인 또는 상태 변경 시 오래된 상세는 지운다.

## 검증 기준과 운영 경계

같은 요청 병렬 결정의1회 효과, 경쟁 환급/재전송/재시작, requester와 approver 분리/권한 철회, 타 scope/cursor, 정수 정밀도, 감사/정정 posting 실패 rollback, 네 예산의 순비용 반영, 과거 채무 해소와 현재 잔액 미증가, FIFO/월 경계/만료 후 hold 보존, 원본 증거 불변을 검증한다. 독립 API/CLI 프로세스도 요청·검토·승인·조회 여정을 실행한다.

**CR-04b는 아직 남아 있다**: 증빙의 독립 검증/물리 반환 attestation, 미확정 원시 사용 구간의 복원·정정과 가격화까지의 통합이다. 이번 금액 정정 완료를 CR-04 전체 완료로 표시하지 않는다. 운영 역할 분리(OIDC/전용 finance role), node partition/독립 deadline·운영 restore/대조·부하는 CR-05다. 실제 Unknown250m/256Mi를 이 금액 정정 기능으로 해제할 수 없다. 물리 소비 hard ceiling capability는 false다.

## 구현 연결

[010 migration](../../packages/server/src/gpu_platform/adapters/postgres/migrations/010_credit_corrections.sql), [정정 repository](../../packages/server/src/gpu_platform/adapters/postgres/credit_corrections.py), [기간 projection](../../packages/server/src/gpu_platform/adapters/postgres/credit_periods.py), [use case](../../packages/server/src/gpu_platform/application/credit_corrections.py), [API](../../packages/server/src/gpu_platform/transport/credit_corrections.py), [회귀 시험](../../tests/test_credit_corrections.py)이 작성 원본이다. `credit_corrections=true`는 이 계약의 확정 금액 정정을 의미하고 `manual_accounting_adjustments=false`는 미확정 원시 자원시간 정정까지의 미지원 경계를 유지한다.
