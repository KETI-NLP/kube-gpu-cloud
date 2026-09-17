# v0.12 CR-03 — Credit·quota 원자 승인과 정산

2026-09-17. [내부 Credit 설계](credit-budget.md)·[관리 API](credit-management-contract.md)에 실제 worker의 예산 예약/정산을 연결했다. **tenant가 명시적으로 집행을 켠 뒤 제출하는 작업에 적용**한다. GPU 계산 지원이나 node 단절 중 물리 소비 상한을 보장하는 기능은 아니다. `physical_spending_ceiling=false`를 유지한다.

## 전환과 기존 데이터

`GET /api/v1/credit/enforcement`(`gpuctl credit enforcement`)는 자기 tenant의 enabled/revision/시각을 반환한다. local policy_admin은 reason·Idempotency-Key·If-Match `"0"`으로 `POST /api/v1/credit/enforcement:enable`(`gpuctl credit enable --reason ... --revision 0 --key ...`)을 호출한다. 현재 인가를 cached replay보다 먼저 검사하고 설정/멱등 응답/감사는 원자 commit한다. 일반 사용자는 가격·집행 모드를 제출 spec으로 지정할 수 없다.

tenant 단위로만 전환하며 비활성화 API가 없다. 일부 project만 예산을 끄고 동일 사용자가 우회하는 경로를 만들지 않는다. 전환 전 미종료 attempt·ReleaseUnknown·미반환 reservation·open interval·미처리 outbox가 하나라도 있으면 LegacyWorkPending409로 거절한다. 기존 `.local/cpu-live`의 실패1건 때문에 해당 tenant는 현재 활성화할 수 없다. 이를 풀기 위해 종료 시각이나 원장을 조작하지 않는다.

[009 migration](../../packages/server/src/gpu_platform/adapters/postgres/migrations/009_credit_execution.sql)은 tenant enforcement, attempt당 credit_holds와 hold_budget 연결을 추가한다. 기존 workload에는 `credit_enforced=false`만 추가한다. 이전 가격/원장·예약은 그대로다. 새 제출은 인가 tenant guard를 보유한 같은 transaction에서 활성 여부를 snapshot으로 저장한다. 전환 writer의 tenant 배타 guard와 직렬화돼 경계에 빠지는 제출이 없다. 과거 미가격화 사용량은 legacy 상태로 남고 임의 가격으로 소급 정산하지 않는다. 과거 이미 가격화된 posting은 삭제하지 않는다.

가격이나 allowance는 자동 설정하지 않는다. 전환 자체는 빈 tenant에서도 가능하지만 가격 binding·유효 지급·tenant/principal/team/project 네 budget이 없으면 실행 승인이 보류된다. workload는 제출/Prepare까지 가능하며 wait_reason으로 미승인 이유를 표시한다. 기존 미활성 tenant의 fake/CPU 개발 경로는 유지한다.

## 승인 원자성과 잠금

[Scheduler](../../packages/server/src/gpu_platform/application/scheduler.py)는 현재 인가/철회·workload 상태·잔여시간을 확인한다. [CreditExecution](../../packages/server/src/gpu_platform/adapters/postgres/credit_execution.py)이 가격/tier/class·payer/submitter/team snapshot·네 budget revision을 준비한다. 기존 quota reservation+immutable execution grant, Credit hold+budget 연결, Authorize outbox, 감사는 **같은 UoW**에서 commit한다.

가격 pin을 포함한 준비 후 quota가 부족하거나 Credit/한 budget이 부족하면 transaction 전체가 rollback한다. 별도 짧은 transaction에서 여전히 미승인 상태인 작업에 wait_reason만 기록한다. 일부 scope의 quota/잔액만 점유하거나 실패한 첫 견적의 가격을 영구 고정하지 않는다. 같은 attempt의 재승인은 phase/release state와 unique attempt hold로 중복 효과를 막는다.

공통 순서는 tenant guard→tenant Credit 집행 row의 배타 lock→workload→budget policy(정렬 ID)/quota bucket(정렬 ID)→account/period/hold·원장→outbox/audit다. 관측/Stop/오류 격리도 같은 tenant Credit gate를 workload보다 먼저 획득한다. 신원이 철회돼도 cleanup은 인증을 다시 요구하지 않고 tenant guard만 얻는다. 관리 API writer는 tenant 배타 guard를 사용한다.

이번에는 **활성 tenant의 금융 쓰기를 하나의 gate로 직렬화**해 admission과 정산 간 deadlock/합계 경합을 제한한다. 서로 다른 tenant는 각자 gate를 쓰며 공유 physical quota는 기존 bucket 잠금으로 보호한다. 계정/기간별 병렬 금융 쓰기나 대규모 SLO를 검증한 것은 아니다. 향후 gate를 분할할 때 모든 진입점의 잠금 순서를 함께 재검증한다.

최대 hold는 승인된 전체 자원×(남은 할당시간+관리자가 정한 cleanup margin)을 가격화한 μC 올림이다. 시작 window30초는 비용에 더하지 않고, 실제 execution grant의 start_before+실행/cleanup 상한이 현재 UTC 월 끝 전인지 검사한다. 월 경계면 PeriodBoundary다. 예산 bucket이 다음 월에 아직 없으면 이 승인 transaction에서 policy 값을 물질화한다.

단일 project wallet에서는 한 번만 예약/차감하고 네 budget은 동일 사건의 사용 한도를 대조한다. principal은 여러 project 사용을 합산하고 team은 workload의 기존 billing team snapshot을 사용한다. pool alias로 가격이나 principal budget을 바꿀 수 없다. cap/가격 binding 변경은 기존 hold/snapshot을 바꾸지 않는다.

## hold·잠정 비용·원장

| 상태 | 의미 |
|---|---|
| Held | 실행 grant와 함께 최대 비용 예약, 아직 allocation 없음 |
| Consuming | allocation 관측으로 잠정 비용을 계산, 잔여 예약 감소 |
| Unknown | 관측/반환 불확실 또는 예약한 시간 상한 경과. 예약을 유지 |
| Released | 전체 runtime 반환 증거에 따라 미사용 예약 반환. 확정 Charge 보존 |

각 hold는 initial/unconsumed/provisional/finalized μC, 가격 binding revision, budget revision snapshot, valid_until, as_of를 저장한다. 같은 자원시간을 final/provisional/잔여 예약에 중복 넣지 않는다. closed interval의 원시 ledger를 기존 exact fraction 누적 가격 계산으로 정산한다. 열린 interval은 `max(DB now, observed_until)`까지 UTC 월별로 나누고 해당 workload/가격/월의 기존 exact+open exact를 올린 값에서 이미 기록한 Charge를 빼 잠정액을 구한다.

`unconsumed = max(0, initial - finalized - provisional)`이다. overrun이면 잠정/확정 합이 initial을 넘을 수 있으며 초과를 잘라 숨기지 않는다. 원장/hold projection/물리 quota 반환은 같은 transaction이다. Charge insert 실패 시 원시 ledger와 quota 반환도 rollback하고 worker retry가 동일 source를 한 번만 정산한다.

Stop ACK·404·namespace 삭제·token/grant 만료는 hold 반환 근거가 아니다. 기존 accounting의 complete release proof와 적용 generation/desired 확인 뒤에만 release한다. 준비 후 즉시 취소돼 실제 allocation이 없더라도 runtime의 실행 불가 fence가 확인돼야0사용량 반환한다. 이미 Released인 hold는 늦은 관측/재전송으로 다시 열지 않는다.

Unknown은 이후 Running 관측만으로 해제하지 않는다. 완전한 반환 증거가 확인될 때까지 신규 tenant 승인을 보류한다. valid_until 경과도 같은 보수적 보류이며 TTL 환급이 아니다. 뜻밖의 과거 월 확정 Charge가 그 월 grant를 초과하면 월 변경으로 채무를 지우지 않고 tenant 승인/가용 잔액 표시를 보류한다. CR-04의 승인된 기간 정정/해결 절차가 필요하다. 이는 높은 가용성보다 불확실한 비용의 추가 승인을 막는 초기 정책이다.

## API 표시와 capability

활성 tenant의 capabilities는 `credit_budget=true`, `period_budget=true`, 공통 `credit_admission_supported=true`다. 비활성 tenant의 앞 두 값은false다. 의미는 **새 승인의 예산/hold 집행**이며 물리 지출 hard ceiling을 의미하지 않는다. execution mode·GPU/멀티노드 capability는 이전과 같다.

workload 응답에 credit_enforced를 추가하고 diagnostics에 credit_hold의 상태/정수 금액/as_of를 표시한다. wait_reason은 Unpriced, CreditConfigurationMissing, CreditInsufficient, BudgetExceeded, PeriodBoundary, CreditExposureUncertain을 구분한다. BudgetExceeded는 내부 오류 메시지에서 부족 scope를 구분하지만 현재 workload 대기 조회는 code만 보존한다. 상세 scope/needed/available 대기 DTO는 후속 보강이다.

활성 상태의 balance는 held/provisional(현재 보존된 관측 projection)을 반환한다. project manager/운영자의 `available=max(0, 유효 grant-월 확정 Charge-held-provisional)`와 current debt를 보여준다. 연구자는 기존 self 범위이며 shared wallet available은 계속null이다. Unknown/시간 상한 경과/해결 전 과거 월 채무가 있으면 exposure_blocked=true, available=null이다. 전체 response의 as_of와 별도로 exposure_as_of가 마지막 hold 측정 시각이다. 새 관측 전에도 initial hold가 남아 있어 단순히 마지막 관측 이후 시간을 무료로 보지 않는다. 종료 상한이 지나면 측정 갱신 여부와 무관하게 보류한다.

집행 전 tenant는 CR-02대로 available/held/provisional=null이다. quote는 계속 nonbinding이며 활성 상태에서도 실제 승인과 reservation을 만들지 않는다. 관리 지급/예산 API만으로 새 workload의 admission을 우회할 수 없다.

## 검증과 다음 작업

[Credit 집행 시험](../../tests/test_credit_execution.py)은50동시 승인·같은 attempt 재시도, 실패 시 snapshot/quota/hold 전체 rollback, 사용자 다중 project·alias·네 scope 연결, cap/team 변경 중 snapshot, 실행/취소/0사용량 반환, Unknown/기한 경과 보존, 정산 DB 실패/lease 재시도, 월 경계·과거 월 채무, legacy 전환 거절/현재 관리자 권한을 검증한다. [실제 API/CLI/worker 프로세스](../../tests/test_credit_cli.py)는 가격·지급·네 budget→enable→submit→모의 실행→cancel→Charge/예약 반환을 검증한다. cluster/GPU 작업을 실행한 결과가 아니다.

다음 **CR-04**: grant별 사용 배분/만료/재시작·기간 초과 채무의 승인된 해결, 독립 반환 attestation·누락 사용량/상쇄 정정, requester/approver 분리·중복 환급 차단. 과거 월 채무가 있으면 현재 새 grant 지급만으로 보류를 풀지 않는다. API/CLI에 조사/해결 절차와 부족 scope 상세를 보강한다. CR-05의 node partition·독립 deadline·실제GPU·운영 복구/지속 부하 gate는 그대로 남는다.
