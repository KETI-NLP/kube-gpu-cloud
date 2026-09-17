# Credit 기반 차등 사용량·기간 예산 설계

2026-09-17 / UR-02·FR-07/14/15/16·T-09/X-02. **CR-01 가격 기반·CR-02 관리 API/CLI·CR-03 명시적으로 활성화한 tenant의 원자 승인/hold/정산을 구현했다.** 현재 실행 경계는 [v0.12 집행 계약](credit-execution-contract.md), 관리/기반은 [v0.11](credit-management-contract.md)·[v0.10](credit-foundation-contract.md)을 따른다. [CR-04a 기간/승인 기반 금액 정정](credit-corrections-contract.md)을 연결했다. CR-04b 미확정 원시 사용량/독립 반환 증거와 CR-05 물리 소비/운영 gate는 후속이다. 기존 동시 자원 quota와 정수 자원시간 원장을 보존하며 이 위에 가격·예산 계층을 추가한다. 사용자 요청에 따라 기간 예산을 필수 후속 구현 대상으로 올린다. 실제 단가·사용자별 배정량·기간·이월 정책은 미정이다.

## 목적과 기본값

사용자가 이번 세션에서 확정한 대로 Credit은 운영자가 배정하는 내부 사용 예산이다. 통화 환율이나 실제 결제액을 암묵적으로 뜻하지 않는다. API/CLI만으로 배정·잔액·사용 내역·차단 사유를 확인할 수 있고 웹 UI는 선택이다. 결제·환불·세금·외부 payment provider는 별도 연동 경계로 둔다.

서로 다른 세 제한을 동시에 적용한다.

| 제한 | 의미 | 예시(설명용, 실제 정책 아님) |
|---|---|---|
| 동시 quota | 지금 잡을 수 있는 GPU/CPU/RAM | 사용자2GPU, 프로젝트4GPU |
| 실행시간 | 한 workload의 모든 attempt/rank 할당 구간 합집합 | 최대2시간 |
| Credit 예산 | 기간 동안 가격을 적용한 자원시간 합 | 사용자 월100Credit, 프로젝트 월1000Credit |

quota가 남아도 Credit이 부족하면 새 승인을 보류한다. Credit이 많아도 quota·권한·시간·물리 용량 제한을 넘지 못한다. 실패/취소/재시도/clone/프로젝트 변경으로 사용량을 초기화하지 않는다. 예약만 한 queue 대기는 차감하지 않고 실제 자원 할당부터 차감한다. 추론은 replica별 할당 자원시간으로 시작하며 요청/token당 과금은 별도 meter 버전 없이는 섞지 않는다.

## 가격 모델과 계산

`1 Credit = 1,000,000 microcredit(μC)`. API의 큰 정수는 문자열, 내부는 정수 또는 충분한 크기의 NUMERIC이며 float를 사용하지 않는다. 최초 제품의 UI 표시 소수점과 내부 정밀도는 별개다.

RateCardVersion은 publish 후 불변이며 `resource_class`, `meter`, `basis_quantity`, `basis_ms`, `price_microcredits`를 가진다. 각 allocation의 GPU 모델/공유 프로파일·CPU·RAM을 승인된 서버 inventory/template에 연결한다. GPU 개수만 저장한 기존 원장에 실제 GPU 모델이나 임의 가격을 추정해서 소급 적용하지 않는다. resource class가 없으면 `Unpriced`로 표시하고 Credit 집행 대상의 새 승인을 거절한다.

각 segment의 정확한 유리수 금액은 `quantity × duration_ms × price_microcredits / (basis_quantity × basis_ms)`다. GPU는 device수, CPU는 millicores, 메모리는 bytes를 사용한다. 예: GPU-A 10Credit/device-hour, GPU-B 25Credit/device-hour, CPU1Credit/core-hour, RAM0.1Credit/GiB-hour. A2개를30분 점유하면 GPU분10Credit, B1개를30분 점유하면12.5Credit이다. CPU/RAM 단가는 선택적으로0일 수 있다. 이 수치는 시장가격이나 실제 cluster 성능 비율이 아니다.

수량·기간·단가는 음수를 허용하지 않는다. 가중치나 할인도 정수 비율로 정의하고 승인 시 고정한다. 정책 선택은 명시한 과금 tier→resource class의 유일한 row로 결정하며 중복/누락/0 denominator를 거절한다. 사용자가 임의 tier·가격을 제출할 수 없다.

반올림은 `(billing_account,workload,rate_version,period)`의 누적 정확 금액을 합한 뒤 μC 단위 올림한다. 이벤트/재시도마다 올림하지 않는다. checkpoint/resume의 여러 attempt도 같은 workload 누적 기준을 쓴다. 새 확정 posting은 `ceil(new cumulative exact) - previously posted`이고 원본 allocation/segment와 가격 version을 참조한다. 부분량/반올림 잔여도 영속화해 관측 빈도에 따라 가격이 달라지지 않게 한다. 서로 다른 workload로 분할하면 μC 미만 올림이 각각 적용됨을 명시한다.

## 계정과 계층별 제한

지급 가능한 Credit wallet과 사용 제한 budget을 분리한다. 첫 wallet 소유자는 billing project이며 한 사용 사건은 **하나의 wallet에서 한 번만 차감**한다. 사용자(tenant 전체)·billing team·project·tenant의 기간 budget은 같은 사건을 각각 자신의 제한에 대조하는 roll-up이다. 이를 중복 청구로 합산하지 않는다. 개인 wallet과 외부 비용 센터는 후속 선택형이다.

사용자의 여러 프로젝트 사용은 principal budget에 합산한다. 팀/프로젝트 소속·payer·가격·budget revision은 admission snapshot에 고정한다. 이후 소속 변경이 기존 사용량을 옮기지 않는다. pool alias는 기존 physical quota를 공유하고 가격 class도 실제 allocation과 연결하므로 alias 선택으로 싼 가격을 지정할 수 없다.

운영자는 project에 allowance를 지급하고 사용자/팀별 기간 cap을 서로 다르게 설정할 수 있다. team 관리자 위임은 상위 한도 안의 하위 배분만 가능하다. 상위 wallet에서 하위 wallet으로 실제 잔액을 이전하는 기능을 추가할 때는 양쪽 posting을 같은 transaction으로 기록하며 새 Credit을 복제하지 않는다. 내부 allowance 지급/회수 권한과 비용 정정 권한을 분리한다.

## 데이터 모델

| 객체 | 핵심 필드·불변식 |
|---|---|
| rate_cards / rate_versions / rate_rows | tenant,version,state Draft/Published/Retired,effective_at,hash,integer ratio. publish된 값 수정 금지 |
| billing_accounts | tenant,owner project,status,revision. 사용자 입력으로 payer override 금지 |
| budget_policies | scope tenant/principal/team/project,period_kind,timezone_revision,limit_microcredits,hard_admission,revision. 기간별 bucket으로 물질화 |
| budget_periods | policy,실제 UTC start/end,allowance,revision. 반개구간, 겹침 금지 |
| credit_grants | account,amount,valid_from/expires_at,source,actor,reason,idempotency key. 지급 이력 append-only |
| credit_holds | attempt/admission_epoch,account,price snapshot,bucket별 금액,status Held/Consuming/Unknown/Released. 같은 실행의 중복 예약 금지 |
| priced_usage / credit_postings | source segment,exact numerator/denominator,rounding group,period,rate version,amount,kind Charge/Reversal/Adjustment/Grant/Expiry. unique source·version·event key, UPDATE/DELETE 금지 |
| credit_adjustments | original posting,delta,reason,evidence digest,requester/approver,approval revision. 원본 참조·과도한 중복 환급 방지 |
| balance projections | account/period의 posted·provisional allocation·unconsumed hold·available·debt·as_of. 원장으로 재구축 가능 |

원시 GPU/CPU/RAM 자원시간 원장은 가격과 독립한다. 가격 변경이나 Credit 정정이 물리 사용량·실행 결과를 고쳐 쓰지 않는다. 기존 quota와 Credit이 각각 다른 API 응답에서 임의 snapshot을 조합하지 않도록 admission은 같은 UoW, 잔액 조회는 같은 MVCC snapshot을 사용한다.

## 예약·정산·동시성

v0.12 공통 잠금 순서는 authorization/tenant guard→tenant Credit 집행 gate→workload/attempt→정렬 budget policy/quota bucket→account/period/hold·원장→outbox·audit다. 금융 writer는 tenant gate로 직렬화하며 관측/반환/오류 격리도 이를 따른다. 상세 순서와 향후 분할 검증은 [CR-03 계약](credit-execution-contract.md)을 따른다. 서로 다른 사용자50명이 같은 project 잔액을 보는 상황에서도 DB lock 아래 합계로 승인한다.

1. validate/quote는 가격 version·현재 잔액·예상 최대 hold·유효기간을 보여주는 비구속 조회다. 실제 reservation을 만들지 않는다.
2. admission에서 현재 권한·quota·가격·예산을 재평가하고 남은 최대 할당시간×전체 승인 자원+정책으로 정한 cleanup margin을 보수 예약한다. 모든 budget과 wallet에 여유가 있어야 한다. reservation/credit hold/grant/Authorize outbox/audit는 함께 commit한다.
3. 사용 증거가 들어오면 hold의 해당 금액을 provisional, 이어서 finalized로 원자 전환한다. `available = allowance + approved_adjustments - finalized - provisional - unconsumed_hold`. 같은 금액을 finalized/provisional/hold에 중복 넣지 않는다. grant의 실제 소비와 계층 roll-up은 하나의 posting ID로 연결한다.
4. full release proof 뒤 잔여 hold를 반환한다. 명령 재전송/worker 재시작/동일 ledger 재처리는 잔액을 다시 차감하지 않는다. 실제 사용이0이고 실행 불가 fence가 증명된 경우 hold만 반환한다.
5. 종료 시각/물리 반환이 불명확하면 hold와 provisional을 Unknown으로 보존한다. TTL·namespace 삭제·token 만료로 잔액을 복구하지 않는다. v0.8의 실제 실패는 바로 이 경계의 수용 fixture다.

한 기간의 wallet 부족은 `CreditInsufficient`, 특정 계층 cap 부족은 `BudgetExceeded`로 구분한다. API는 부족 scope,needed,available,held,provisional,period_end와 다음 판단 시각을 제공하며 ETA를 꾸며내지 않는다. 제출 자체는 유효하면 대기시킬 수 있지만 admission은 fail-closed다. `require_immediate_budget` 제출 옵션은 명시적으로409를 돌려주는 후속 선택이며 최초 기본이 아니다.

Unknown의 실제 사용 상한을 증명할 수 없으면 신규 grant/갱신을 차단하고 누적 잠정 비용을 별도로 표시한다. 잠정 초과액이 hold를 넘으면 `debt/exposure`로 기록한다. 사용자에게 확정 청구로 표시하지 않으며 운영 조사 없이 한도를 늘려 상쇄하지 않는다.

## 기간 경계·정책 변경·하드 제한

최초 기간은 UTC 월, allowance는 자동 이월하지 않는다. 기간별 allowance/만료와 연속 wallet의 유효 Credit grant를 명확히 연결하며 만료된 grant도 기존 hold를 회수하지 않는다. 기존 hold가 참조한 grant 잔여 반환은 이미 만료됐다면 새 available이 되지 않는다. 이월·상시 wallet·rolling window는 별도 정책 version으로 후속 도입한다.

최초 admission은 시작 window와 실행·cleanup 상한을 포함해 현재 기간 내에 끝나는 grant만 허용한다. 월 경계를 넘어야 하면 다음 기간 budget을 미리 예약하는 기능이 구현될 때까지 거절/대기 사유를 제공한다. 뜻밖의 cleanup 지연이 월을 넘으면 실제 UTC 구간으로 양쪽 기간에 정산하고 다음 기간 debt/Unknown을 기록한다. 과거 월로 몰아 넣거나 무료로 처리하지 않는다. 운영 timezone/DST는 실제 UTC boundary 저장과 회귀 시험을 완료한 다음 허용한다.

RateCard 변경은 이후 admission부터 적용한다. 실행 중 가격을 바꾸거나 이미 승인한 작업의 최대시간을 늘리지 않는다. cap 축소는 기존 hold를 없애지 않으며 새 승인을 막는다. 긴급 실행 중단은 명시적 대상·권한·reason·operation으로 처리한다. 지급/예산 변경과 quote·admission 경합은 revision/row lock으로 직렬화한다.

하드 제한의 첫 보장은 **새 승인·추가 hold가 예산을 초과하지 않는 것**이다. node partition/종료 지연에서 실제 소비를 오차 없이 끊는 보장은 독립 deadline/fencing gate를 통과해야 한다. cleanup margin은 그 물리 보장을 대체하지 않는다. 무한 overrun이 가능한 runtime에서 완전한 실제 지출 상한을 지원한다고 광고하지 않는다. overrun은 관측·정산하고 다음 admission을 막으며, 종료 증거가 없는 상태에서 무료 반환하지 않는다.

## 권한·API·CLI 계약(구현 예정)

연구자는 허용 project 및 본인의 사용 내역/quote만 조회한다. 다른 사용자의 wallet·team 전체 내역은 권한 범위 밖이면404다. manager는 위임된 scope만 관리하고 가격 publish·Credit 생성·정정 승인 권한을 자동 부여받지 않는다. 지급/회수/정정/가격 publish에는 별도 권한·reason·감사, If-Match와 Idempotency-Key를 요구한다. closed period 정정과 금액 조정은 requester와 approver를 분리하는 운영 profile을 제공한다.

| API | CLI / 의미 |
|---|---|
| GET /credit/rates?project_id=… | credit rates PROJECT; 현재 사용할 가격 version/단위 |
| POST /credit/quotes | credit quote SPEC; 실제 quota/hold 변화 없음 |
| GET /credit/balances?project_id=… | credit balance PROJECT; 확정/잠정/예약/가용/부족·as_of |
| GET /credit/entries?project_id=…&cursor=… | credit entries PROJECT; scope에 서명된 cursor·근거 segment |
| POST /credit/grants | credit grant PROJECT --amount … --expires-at … --reason …; 내부 allowance 지급 |
| PUT /credit/budgets/{id} | credit budget set … --revision … --key …; 사용자/팀/project별 기간 cap |
| POST /credit/rates/{id}:publish | credit rates publish …; 불변 version 생성 |
| POST /credit/adjustments 및 :approve | credit adjustment request/approve …; 원본 참조, 승인 후 상쇄 entry |

모든 경로는 `/api/v1` 아래에 추가할 예정이다. 금액/가격 입력은 정수 문자열로 표현하고 locale 소수점·NaN·과대 정수·음수·통화 문자열을 거절한다. duration/자원 spec은 기존 서버 DTO를 사용한다. 잔액 계산/오류 정책이 API에 있으므로 UI가 없어도 동일하게 집행한다. raw kubeconfig/RBAC 발급이 이 Credit 검사를 우회하지 않도록 실행 제출은 기존 플랫폼 경로를 유지한다.

## 구현 순서와 수용 기준

| 티켓 | 범위 / 필수 검증 |
|---|---|
| CR-01 / X-02a 완료 | [007/내부 가격 port](credit-foundation-contract.md), rate/account/period/posting migration·순수 정수 가격계산. 차등 GPU·CPU/RAM 단위·0단가·분수·큰 정수·분할/재전송 불변·월 경계 검증 |
| CR-02 / X-02b 완료 | grant/budget·조회/quote API/CLI. 현재 권한·타 scope404·ETag/멱등성·관리 권한 철회·감사 rollback |
| CR-03 / X-02c 완료 | [원자 집행 계약](credit-execution-contract.md). tenant 활성화·quota+Credit 원자 hold/정산. shared balance50동시승인·실패 rollback·사용자 다중 project·team 이동·alias 우회·중복 posting 방지 |
| CR-04 / X-02d 부분 | **CR-04a 완료**: [기간·금액 정정](credit-corrections-contract.md), FIFO/만료·채무·서로 다른 관리자 승인·중복 환급 차단. **CR-04b 남음**: 미확정 원시 사용량과 독립 반환 증거 검증/복원. 사라진 Pod의 종료 시각을 만들지 않고 hold 보존 |
| CR-05 / 운영 gate | 독립 deadline·node partition·허용 오차·운영 권한 분리·복원/대조/마감·지속 부하. 검증 전 실제 비용 hard ceiling capability=false |

T-08d의 관측 오류 격리·미확정 조사 기반과 CR-01~03을 구현했다. CR-04a 기간·금액 정정을 추가했으며 다음은 CR-04b다. Unknown/기한 경과/해결 전 과거 월 채무를 tenant 신규 승인 보류로 처리하며, 자동 반환이나 승인된 정정 절차의 완료를 뜻하지 않는다. 수용 예: A 사용자 월100/B 사용자 월300Credit, 같은 project 총350Credit이면 사용자/프로젝트 양쪽 제한이 작동한다. 같은 GPU시간도 GPU-A/B rate에 따라 차감이 달라지고, 두 project를 오가도 한 사용자의 합계 한도는 유지된다. 이 수치는 테스트 fixture용이며 운영 배정안을 확정하지 않는다.

FR-16을 P1이라는 이유로 누락하지 않는다. UR-02를 [요구사항 추적표](traceability.md)에 추가하고 [기존 권한·회계](policy-and-accounting.md), [구현 계획](implementation-plan.md), [미확정 조사 계약](observation-investigation.md)과 연결한다.


## v0.14 구현 연결

CR-04b의 서명된 독립 종료 증거·별도 승인에 따른 열린/누락 구간 복구와 원자 Credit/quota 반환, 읽기 전용 회계 대조를 [v0.14 계약](release-recovery-and-gpu-contract.md)에 구현했다. 원시 구간의 임의 과거 재작성/증거 없는 반환은 지원하지 않는다. 일반 금액 정정은 CR-04a이며 CR-05 물리 소비/운영 gate는 남는다. `gpu-smoke`도 고정 가격 snapshot과 기존 원자 예산 집행에 연결되지만 실제 GPU 검증은 아직 남는다.
