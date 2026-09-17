# v0.10 CR-01 — 내부 Credit 가격·저장 계약

2026-09-17. [Credit 전체 설계](credit-budget.md)의 CR-01을 구현했다. 내부 Python port와 PostgreSQL 저장 기반이며 이 문서는 v0.10 기반 계약이다. v0.11에서 [관리 API/CLI](credit-management-contract.md)를 추가했고 사용자 예산 집행/실행 admission 연결은 아직 없다. 실제 운영 단가나 allowance를 seed하지 않는다. `credit_budget=false`, `period_budget=false`를 유지한다.

## 계산과 가격

[순수 계산](../../packages/server/src/gpu_platform/domain/credits.py)은 표준 라이브러리의 정수와 `Fraction`을 사용한다. 1Credit=1,000,000μC이며 GPU device-ms, CPU millicore-ms, RAM byte-ms를 가격의 basis_quantity×basis_ms로 나눈다. float/Decimal 반올림 context에 의존하지 않는다. 입력 정수는0~10^38-1, 분모는1 이상이다. bool·문자열·실수·음수·범위 초과를 거절한다. 내부 곱과 누적 분자는 입력보다 커질 수 있으며 PostgreSQL unconstrained NUMERIC에 정확하게 저장한다. DB domain은 소수·NaN·±Infinity를 거절한다. `numeric(p,0)` 변환으로 소수를 조용히 반올림하지 않는다.

가격 row는 `(tier,resource_class,meter)`가 유일하다. GPU0 또는0단가도 명시적 class/rate를 요구하며 누락을 무료로 처리하지 않는다. CPU 전용 profile에는 명시적인 미사용 GPU class를 등록하는 방식으로 후속 inventory와 연결해야 한다. 현재 class는 신뢰된 내부 port 입력이며 사용자 API 입력이 아니다. heterogeneous GPU 모델을 한 workload 안에 혼합하는 profile은 이 snapshot으로 지원하지 않는다. 그런 profile은 allocation별 class 모델을 확장한 뒤 활성화한다.

Rate version은 단일 transaction 안에서 Draft 생성→row 삽입→Published/hash 고정한다. row 순서를 정렬한 canonical JSON의 SHA-256을 저장하고 읽을 때 검증한다. 같은 version/시각/내용의 재요청은 동일 결과, 다른 내용은409다. 게시 후 header UPDATE/DELETE와 row INSERT/UPDATE/DELETE를 trigger로 막는다. 가격 row 변경과 publish는 같은 parent row lock으로 직렬화한다. CR-02에서 새 version 직접 게시·binding 선택·publish 권한/감사를 제공한다. 공개 Draft 편집/retire는 후속이다. 저장 port를 운영자의 직접 SQL 절차로 쓰지 않는다.

## 데이터·소속 snapshot

[007 migration](../../packages/server/src/gpu_platform/adapters/postgres/migrations/007_credit_foundation.sql)은001~006을 변경하지 않고 다음을 추가한다.

| 테이블 | 현재 불변식 |
|---|---|
| rate_versions/rate_rows | tenant FK, bounded integer 가격, 유일한 tier/class/meter, 게시 후 불변 |
| billing_accounts | project당 단일 계정; 계정/소유 project 불변. 활성/차단 상태는 후속 |
| credit_periods | 계정별 UTC 월의 반개구간. 정확한 월 시작/다음 월 시작만 허용하고 `(account,start)` 유일키로 중복·겹침 방지 |
| credit_snapshots | workload당 계정/가격/tier/class/submitter/billing team 고정. 동일 tenant/project 복합 FK |
| credit_rounding_groups | `(account,workload,rate_version,period)` 유일; exact fraction·기록 금액의 재구축 가능한 projection |
| priced_usage | 확정 원시 ledger segment당 한 번. 원장/rounding group 복합 FK, 정확한 분자/분모, append-only |
| credit_postings | priced_usage당 Charge 한 번, μC 정수, append-only. 0μC posting도 segment 처리 근거로 남김 |

UTC period는 **가격 계산용 계정 기간**이다. 계층 budget policy/bucket/allowance·grant·hold를 이미 구현했다는 뜻이 아니다. CR-02/03의 새 migration으로 연결한다. Reversal/Adjustment/Grant/Expiry kind도 권한·상쇄 규칙과 함께 후속 확장하며 현재는 Charge만 허용한다.

`pin`은 workload를 잠그고 payer project·principal·billing team을 서버 workload에서 읽는다. 기존 grant/할당/원장 이력이 있으면 새 가격 snapshot을 거절한다. 과거 사용량과 미확정 v0.8 작업은 **Unpriced로 남으며 소급 가격을 만들지 않는다**. 같은 snapshot의 재조회는 가능하지만 가격/tier/class 교체는 불가능하다. 적용 시각이 미래인 version도 거절한다. 이후 project의 team 변경은 기존 snapshot을 바꾸지 않는다. 향후 admission 호출자는 현재 인가·inventory 가격 선택 및 policy revision 고정을 같은 UoW에서 수행해야 한다.

## 영속 가격 계산·복구

[Credit repository](../../packages/server/src/gpu_platform/adapters/postgres/credits.py)의 `price(tenant,ledger_id)`는 신뢰된 내부 정산용이다. 호출자가 권한과 감사 및 commit/rollback을 소유한다. workload→account→rounding group 순으로 잠그며 현재는 account 단위로 직렬화한다. 대규모 처리량을 검증한 것은 아니다. CR-03에서 기존 quota와 budget의 정렬 lock을 함께 구성한다.

1. 같은 tenant의 원시 segment·workload·실행 전 snapshot을 읽는다. 원장 없는 open/provisional interval은 입력으로 받지 않는다. interval 소유권·실제 종료 및 segment 범위를 확인한다.
2. UTC 월을 넘는 segment는 거절한다. 기존 원시 회계 계층에서 월을 나눈 ledger를 입력한다. 같은 월은 동일 period, 연말/다음 달은 별도 group이다.
3. GPU/CPU/RAM 정확 금액을 합산한다. 이전 group의 누적 exact를 더한 뒤 `ceil(total)-previously_posted`만 기록한다. attempt가 달라도 같은 workload group을 사용한다. 같은 workload의 분할/관측 순서 때문에 총액이 늘지 않는다.
4. priced_usage+Charge+누적 projection을 같은 transaction에 쓴다. 이미 처리한 source는 기존 posting을 반환한다. source·version을 바꿔 재청구할 수 없다. 중간 DB 실패는 period 생성까지 함께 rollback한다.
5. projection의 기존 기록 금액이 exact 올림과 다르면 새 posting을 거절한다. 누적 exact는 priced_usage 합, 누적 posted는 posting 합으로 대조/재구축할 수 있다. 운영 repair 명령과 전체 대조 작업은 후속이며 SQL로 원장을 수정하지 않는다.

이 처리는 가격 계산 기록이다. 지급액·잔액 차감·quota 반환·Unknown 해제·실제 실행 승인을 하지 않는다. 유효한 closed segment가 있는 Unknown workload의 가격을 계산해도 예약과 조사 상태는 그대로다. wallet available 계산과 원자 hold 전환은 CR-03의 책임이다.

## 검증과 다음 단계

[계산 시험](../../tests/test_credit_math.py): GPU-A/B 예시 단가, CPU/RAM 단위,0단가, 입력 검증, 큰 정수, 분수/분할/순서 불변, UTC offset/윤년/연말.

[PostgreSQL 시험](../../tests/test_credits.py): 동시 version 게시,12 source×4회 재전송/8 worker→12 posting, 누적4μC, 재연결·migration 재실행, 다중 attempt 누적 올림, project team 이동 snapshot, UTC 월별 분리, Unknown 유지, legacy/future/missing class/open interval 거절, DB numeric/tenant/FK/월 제약, 게시 가격/원장 불변, posting 실패 전체 rollback, 손상 projection 거절. 기존 전체 회귀 및 실행 기록은 [개발 증거](development-evidence.md)를 따른다.

다음 **CR-02**: 관리 가격 게시·현재 version 선택, 사용자/팀/project/tenant budget policy·기간 bucket, 내부 Credit grant, 읽기/quote API·CLI. 실제 가격/배정량은 사용자 입력 또는 명시적 시험 fixture로만 받는다. 현재 권한→멱등 응답, ETag/reason/감사 원자성, 타 scope404, 큰 정수 문자열 계약을 검증한다. API만 만든 상태에서 예산 집행 capability를 켜지 않는다. 이어 CR-03에서 admission+quota+hold/정산을 연결한다.
