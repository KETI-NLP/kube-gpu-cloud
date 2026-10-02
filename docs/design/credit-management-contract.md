# v0.11 CR-02 — 내부 Credit 관리 API/CLI

2026-10-03 v0.271 시험 보강: [월 구분 검증](../evidence/credit-month-regression-v0271-2026-10-03.json)은 고정된
2026년9월 사용량을 현재 월 wallet과 비교하던 fixture 오류를 수정했다. 사용량 기간은 내구 Grant의 `valid_from`에
맞추고, 이전 월 사례는 현재 월 시작 직전1ms의 Charge를 기록한다. 두 경우 모두 기존 가격화가1microcredit를
불변 이력에 남기지만 현재 월의 `charged_microcredits`는 각각1과0이다. 38자리 잔액과 writer commit 전 reader의
동일 snapshot·본인/타 사용자 이력 권한을 함께 검사한다. 최종 관련3파일46/46·261.42초·exit0이며 새 `/tmp` DB의
합성 회계 시험이다. 제품 집계/인가·SQL·원장·Credit 경로는 변경하지 않았고 actual GPU 정산을 뜻하지 않는다.
아래 capabilities와 CR-03 제안은 v0.11 당시 기록이며 최신 구현 상태는 [현재 상태](status.md)를 우선한다.

2026-09-17. [CR-01](credit-foundation-contract.md)에 가격 게시/선택, 내부 지급, 네 scope의 UTC 월 예산 설정, 견적·내역 조회를 추가했다. `credit_management=true`지만 **credit_budget/period_budget=false**다. 현재 실행 worker는 Credit을 예약/차감하지 않는다. UI 없이 API/CLI로 관리하며 실제 결제는 없다.

## API와 권한

모든 쓰기는 현재 local policy_admin, reason, Idempotency-Key, If-Match를 요구한다. 신규 자원은`"0"`, 수정은 조회한 revision이다. 현재 신원·대상 scope를 멱등 cache 반환보다 먼저 검사한다. tenant guard의 배타 lock 아래 설정/원장/멱등 응답/감사를 함께 commit한다. 실패하면 계정·기간 생성까지 rollback한다. 이 직렬화는 초기 구현이며 대규모 관리 처리량을 보장하지 않는다. 운영 OIDC의 세분화한 credit.publish/grant 권한과 팀 관리자 위임은 후속이다.

| API(`/api/v1` 아래) | CLI | 의미 |
|---|---|---|
| POST /credit/rates/{version}:publish | credit rates publish VERSION FILE --revision 0 --key KEY | 최대100 row의 새 불변 version 직접 게시; 금액/분모는 정수 문자열 |
| PUT /credit/rate-bindings/{project}/{kind} | credit rates bind PROJECT KIND FILE --revision N --key KEY | project와 training/cpu-smoke별 version/tier/class/cleanup margin 선택 |
| GET /credit/rates?project_id&kind | credit rates show PROJECT --kind KIND | 해당 project의 현재 binding, 선택된3 meter 가격, revision·적용 시각 |
| POST /credit/grants | credit grant PROJECT --amount MICRO --source SOURCE --reason REASON --revision N --key KEY | 현재 UTC 월의 내부 allowance 지급 |
| GET/PUT /credit/budgets/{scope}/{id} | credit budget show/set SCOPE ID | tenant/principal/team/project 한도; set에 --limit MICRO --reason/--revision/--key |
| POST /credit/quotes | credit quote SPEC_FILE | 기존 Submit DTO/권한/정적 quota 검증, 최대 실행+cleanup 가격 추정 |
| GET /credit/balances?project_id | credit balance PROJECT | 가격화한 사용량과 조회자에게 허용한 지급 정보 |
| GET /credit/entries?project_id&limit&cursor | credit entries PROJECT --limit N --cursor CURSOR | Grant/Charge 원장, actor/project/endpoint/만료에 묶인 signed cursor |

Project member는 해당 project의 가격과 본인 제출 견적을 조회한다. balance/entries는 기본 **self**로 다른 사용자의 Charge와 project Grant를 숨긴다. project manager 또는 tenant policy_admin은 허용 project의 전체 wallet/entries를 읽는다. budget GET은 관리자 또는 본인의 principal scope만 허용한다. 다른 개인/팀/tenant 전체 budget을 연구자에게 노출하지 않는다. project manager에게 지급·가격 게시·budget 수정 권한을 자동 부여하지 않는다. 다른 project/tenant·허용되지 않은 scope는404다. cursor로 권한을 대신하지 않으며 다음 페이지마다 현재 권한을 다시 확인한다. live pagination이며 역사적 고정 export는 아니다.

## 가격 선택과 견적

사용자 Submit에는 tier/class/payer override 필드가 없다. 서버의 project+kind binding을 사용하며 pool alias는 같은 training binding에 연결된다. 기존 validation이 고정 fake/CPU template와 pool/자원 조합을 확인한다. 따라서 이 mapping은 **현재 두 개발 profile용**이고 실제 GPU inventory·heterogeneous class 지원을 뜻하지 않는다. 실제 단가/배정량을 seed하지 않는다.

새 version 게시 후 binding revision을 변경해 이후 견적의 가격을 선택한다. 기존 workload snapshot은 바뀌지 않는다. 미래 effective_at의 binding은 조회 가능하지만 견적은 Unpriced로 거절한다. 미설정 binding의 GET은 configured=false/revision0, 견적은409다. tier/class 누락·중복 rate·0분모·bool/float/비정규 정수 문자열을 거절한다. 공개 Draft 편집/retire API는 제공하지 않고 새 불변 version과 명시적 binding 교체만 제공한다.

견적 금액은 자원수×(max_allocated_ms+cleanup_margin_ms)이며 시작 대기30초는 계산 비용에 넣지 않는다. 시작 window30초까지 포함한 전체 종료 상한이 현재 월 안에 들어오는지도 표시한다. `binding=false`, `enforced=false`, 명시적인 미집행 사유와 as_of/최대30초 expires_at을 반환한다. quote는 계정/기간/hold/작업/멱등 이력을 만들지 않는다. 실제 현재 quota 가용성·예산으로 실행 승인을 보장하지 않는다. 실제 hold/admission 재판정은 CR-03이다.

## 지급·예산·잔액

[008 migration](../../packages/server/src/gpu_platform/adapters/postgres/migrations/008_credit_management.sql)은 rate_bindings, account_controls, append-only credit_grants, budget_policies/periods를 추가한다. 기존 credit_postings를 Charge 또는 Grant의 상호 배타적인 근거 FK로 확장한다. Charge의 기존 priced_usage·group FK/append-only는 그대로 유지한다. Grant는 같은 tenant/project/account/period, actor, source, reason과 원장 posting을 함께 기록한다. DB trigger는 valid_from이 실제 period 안이며 expires_at이 UTC 월 끝임을 확인한다.

지급은 현재 월만 허용하고 시작은 서버 transaction 시각, 만료는 다음 UTC 월 시작이다. 사용자 입력으로 과거/다음 월·임의 만료를 지정하지 않는다. account revision은 **지급 요청의 수정 버전**이며 Grant 때만 증가한다. 같은 key 재전송은 같은 grant, 같은 revision/다른 key의 경합은1건만 성공한다. 회수·이월·grant별 사용량 배분·hold 뒤 만료와 잔여 반환은 CR-03/04에서 구현한다.

budget policy의 scope는 tenant/principal/team/project다. 복합 FK와 scope column 배타 조건으로 타 tenant 연결을 막는다. 수정은 현재 UTC 월 bucket과 다음 월의 기본 policy를 갱신하며 과거 bucket은 바꾸지 않는다. 조회 시 다음 월 bucket이 없으면 policy의 virtual bucket(materialized=false)을 반환하고 쓰지 않는다. 실제 admission에서 현재 bucket을 물질화하는 것은 CR-03이다. cap 축소는 현재 자원 예약이나 실행을 변경하지 않는다. 이번 API의 budget은 설정 값이며 아직 집행하지 않는다.

balance의 period는 현재 UTC 월이다. `granted_microcredits`는 현재 유효 grant 합, `charged_microcredits`는 해당 월의 가격화된 확정 Charge, `unreserved_net_microcredits`는 그 차이며 큰 정수 문자열로 반환한다. 연구자의 self view에는 wallet 정보가 null이다. **available/held/provisional_microcredits는 현재 null**이다. 미구현 hold를0으로 가정해 소비 가능한 잔액을 제공하지 않는다. unpriced_segments/open_intervals는 허용 범위의 전체 이력 중 미가격화 원장/미종료 할당 수이므로 월별 금액과 범위가 다르다. 미가격화 사용을 무료로 표시하지 않는다. 실제 원시 사용량은 기존 usage API에서 조회한다.

조회는 PostgreSQL REPEATABLE READ에서 인가와 여러 읽기를 수행한다. 인가 변경에 따른 serialization failure는 기존 Database.run의 bounded retry로 처리한다. 계정·원장 조회 중 다른 정산이 commit돼도 한 응답은 동일 snapshot을 사용한다. 총액 연산은 SQL NUMERIC/Python int이며 Decimal의 기본28자리 연산 context로 반올림하지 않는다.

## 검증·후속

[관리 시험](../../tests/test_credit_management.py)과 [독립 API/CLI](../../tests/test_credit_cli.py)는 실제 PostgreSQL/loopback HTTP를 사용한다. 권한/현재 role 철회·scope/cursor,20동시 지급·replay/conflict/stale/missing revision, 네 관리 쓰기의 감사 실패 rollback, 큰 정수 문자열·38자리 잔액, 이전 snapshot의 가격 보존, 월 경계/만료·virtual bucket 무쓰기, append-only/FK·grant 기간 trigger, 반복 가능한 조회 snapshot을 확인한다. [007 Charge upgrade 시험](../../tests/test_credit_upgrade.py)도 추가했다. 전체141개+추가upgrade1개가 통과했고 [개발 기록](development-evidence.md)에 결과를 기록했다.

다음 **CR-03**은 기존 quota와 Credit wallet·principal/team/project/tenant budget을 같은 정렬 lock/UoW로 검사해 hold/grant/Authorize/outbox를 원자화한다. 사용자 여러 project 합계,50동시승인, source 중복, 실패 rollback, 계층 roll-up의 단일 debit, known/provisional/hold 중복 방지를 검증한다. CR-04는 Unknown·grant expiry/debt/월 경계·정정, CR-05는 독립 물리 deadline·운영 권한/복원/지속 부하다. 현재 capabilities를 집행 완료로 변경하지 않는다.
