# 다음 세션 인계 상태 — v0.10 CR-01 Credit 가격·저장 기반

2026-09-17. 사용자는 후속 개발을 승인했고 Credit은 **실제 결제 없이 운영자가 배정하는 내부 사용 예산**으로 확정했다. 현재 작업 범위는 CR-01이며 구현·검증을 완료했다. 과거 첨부 문서의 미착수/구현 금지 상태를 현재 지시로 적용하지 않는다.

## 원본과 재개 순서

제품 저장소 `/home/san/backup/gpu_platform/platform`, branch main. 기반 commit `4574a5e`(v0.9), 이번 commit은 `git log -1`로 확인한다. 상위 docs는 과거 인계 이력이며 제품 repo의 docs가 현재 원본이다. 요구사항268행/원본 handoff11개의 checksum을 보존한다.

[README](../../README.md) → [Credit 전체 설계](credit-budget.md) → [v0.10 CR-01 계약](credit-foundation-contract.md) → [개발 증거](development-evidence.md) → [v0.9 관측 조사](observation-investigation.md). 공통 [구현 계약](implementation-contract.md), [quota·회계](quota-accounting-contract.md), [권한](identity-diagnostics-contract.md), [agent](agent-transport-contract.md)도 따른다.

## 이번 구현

- `domain/credits.py`: GPU/CPU/RAM rate, bounded integer 입력, 정수/Fraction 계산, 누적 μC 올림, UTC 월. float·bool·음수·분모0·누락 class를 거절한다. 가격 hash는 row 순서와 무관하다.
- **007 migration**: rate_versions/rows, project billing_accounts, UTC credit_periods, workload credit_snapshots, rounding groups, append-only priced_usage/credit_postings.001~006 checksum은 그대로다. 새 계정/가격/지급 데이터를 seed하지 않는다.
- 내부 Credit repository/port를 UoW에 연결했다. 동일 가격 publish 재전송, 게시 후 불변, workload의 단일 payer·submitter/team·가격 고정, legacy/future/missing price 거절, 확정 ledger segment 가격 계산, 중복 posting 방지와 누적 fraction 저장을 구현했다.
- workload→account→rounding group lock과 단일 transaction으로 동시 처리/실패 rollback을 검증했다. 같은 workload의 여러 attempt는 같은 반올림 기준을 쓴다. 계정별 직렬화이며 대규모 성능 보장은 아니다.
- 기존 실제 사용량에 단가를 추정해 소급 적용하지 않는다. 기존 grant/할당/원장 뒤 처음 가격을 pin하는 것도 거절한다. 열린 interval은 가격 정산 입력이 아니며 Unknown 예약/조사 상태를 바꾸지 않는다.

**공개 Credit API/CLI·지급/budget/잔액·admission/hold 연결은 미구현이다.** 내부 저장 기반의 Charge는 사용자 예산을 집행한다는 뜻이 아니다. 현재 capability는 `credit_budget/period_budget/manual_accounting_adjustments=false`, `observation_investigations=true`를 유지한다. 실제 GPU·멀티노드·독립 deadline도 아직 지원하지 않는다.

가격 snapshot은 workload당 단일 tier와 meter별 class다. 혼합 GPU class workload·할인 자동 선택·inventory 매핑은 후속 검증 전 활성화하지 않는다. rate retirement/계정 차단/Grant·Expiry·Reversal·Adjustment kind와 budget bucket/hold는 다음 migration으로 추가한다. CR-01의 UTC account period를 계층 budget 구현으로 오해하지 않는다.

## 검증과 보존된 DB

전체 **118 passed, 경고2개,121.88초**. 계산9개/실제 PostgreSQL9개를 추가했다.12 segment×4번/8동시 worker→12 posting/총4μC,20동시 publish→version1개, multi-attempt 누적 올림, 재연결, 월 경계·윤년·UTC offset,0단가/큰 정수, 소속 변경 snapshot, Unknown 보존, 게시 후 불변·tenant/FK/numeric 제약, projection 불일치 거절, posting 실패 전체 rollback을 포함한다. 기존 HTTP/CLI/agent/CPU118개 전체 회귀도 통과했다. 경고는 기존 Starlette TestClient의 httpx/AnyIO deprecated 경로다.

ruff86파일·mypy68 source(check_untyped_defs)·OpenAPI snapshot 일치·요구268행/원본11 checksum 검사를 수행했다. OpenAPI/uv.lock/의존성은 변경하지 않았다. import 경계도 기존 시험으로 검증했다.

원래 `.local/postgres`와 `.local/cpu-live/postgres`를 **006→007 upgrade하고 migration 재실행**으로 검증했다. 기존 control/fake_runtime 모든 테이블의 행 수·내용 hash 및001~006 checksum을 대조했다. 새 Credit8개 테이블은 비어 있고 기존 원장/자원/credential/조사 사건은 보존됐다. [upgrade 증거](../evidence/credit-foundation-upgrade-2026-09-17.json)를 확인한다. 두 DB는 종료했다.

v0.8에서 Pod 종료 시각을 잃은 workload `be7a9e87-a61e-49ae-a622-d96917cd53a2`, attempt `4148fac1-7f80-4ace-90aa-ef34338e09a3`는 **Unknown250m CPU·256Mi** 예약/open interval을 유지한다. 조사 사건 `8fe0e082-b569-405f-ab75-210c03e258e9`는 **Open/revision2**다. 종료 시각을 추측하거나 Credit migration/검토 메모/namespace 삭제로 반환하지 않는다. 이 DB의 확정 원장4행은 alice CPU12,250,000/bob7,750,000 millicore-ms, GPU0이다. 과거 [CPU 증거](../evidence/cpu-cluster-2026-09-17.json)와 [v0.9 조사 upgrade](../evidence/investigations-upgrade-2026-09-17.json)를 변경하지 않았다.

## 환경·운영 경계

개발 호스트 `san-Precision-5820-Tower`, Python3.12.10, 격리 로컬 PostgreSQL16.2. 기존 Conda/시스템 환경은 보존했다. 이번에는 로컬 시험/DB upgrade만 실행했고 **클러스터 조회·설치·CPU/GPU 실행은 하지 않았다**. 테스트 fixture용 실제 loopback API/agent 프로세스는 시험 뒤 종료됐다. 실제 개발 API/worker/agent를 기동하지 않았다.

지정 cluster는 첨부 `/home/san/.codex/attachments/2f28e0cb-c19f-4be8-a57b-7e2cf3aeeb32/test_cluster.yaml`의 **local** context다. v0.8에서 workstation1의 CPU Job5개를 실행했고 시험 namespace2개/RBAC/SA token을 정리했다. 이는 [과거 CPU 검증 보고서](cpu-cluster-validation.md)의 사실이며 현재 환경을 새로 조사한 것은 아니다. 기존 단기 credential을 재사용하지 않는다. cluster 대상 자체는 이미 확정했으므로 다시 묻지 않는다.

`.local/cpu-live`의 DB/journal/실패 증거를 보존한다. `.local/credit-v010/probe.py`는006→007 보존 검증용 일회성 helper이며 재실행하지 않는다. 두 DB가007까지 적용됐으므로 **원본001~007 migration을 수정하지 말고 새 파일을 추가**한다.

## 다음 구현: CR-02

1. Credit 가격 관리·현재 version 선택과 내부 allowance grant, tenant/principal/team/project budget policy 및 기간 bucket을 추가한다. 실제 단가/배정량은 미정이며 테스트 예시를 운영 기본값으로 넣지 않는다.
2. 가격/quote/잔액·내역 조회와 grant/budget 관리 API, Python client/CLI를 만든다. UI 없이 전 과정을 수행한다. quote는 읽기이며 hold를 만들지 않는다.
3. 현재 권한을 멱등 cache 반환 전에도 확인하고, 다른 scope404, role 철회, If-Match/reason/key, 감사 실패 시 전체 rollback, 큰 정수 문자열, 일관된 조회 snapshot을 시험한다. 권한 없는 사용자 입력으로 payer/tier/class를 고르게 하지 않는다.
4. 예산 API만 완료해 capability를 켜지 않는다. **CR-03**에서 quota+budget+wallet의 원자 hold와 실제 정산을 admission/worker에 연결한다. 이어 CR-04 Unknown/debt·만료/월 경계·상쇄 정정, CR-05 물리 deadline·운영 gate를 검증한다.

T-08d-2 전체 회계 정정/독립 자원 반환 attestation/운영 requester-approver 분리는 미완료다. 현재 investigation review는 자료 기록이며 quota나 금액 정정 권한이 아니다. actual agent/API crash·ACK 유실·clock skew·token 교체·node 단절·NetworkPolicy·독립 deadline·restore/HA·지속 부하도 남는다.

원래 목표인 단일 GPU→실제 멀티노드 학습→report/ETA/checkpoint→추론·AccessLease/kubeconfig·선택 UI를 유지한다. 운영 OIDC/remote TLS·CSI HA·조직 CRUD와 전체 P0 gate를 완료로 표시하지 않는다.

## 다음 세션 프롬프트

```text
/home/san/backup/gpu_platform/platform에서 이어가라.
저장소 지침과 docs/design/status.md → credit-budget.md →
credit-foundation-contract.md → development-evidence.md와 공통 계약을 읽어라.
사용자는 개발과 지정 test cluster 사용을 승인했고 Credit은 내부 사용 예산이다.
v0.10의 CR-01 가격/원장 기반·118 tests와 기존 Unknown 보존을 유지하라.
다음 CR-02 가격/지급/budget·quote/조회 API와 Python client/CLI를 구현하라.
Credit 예산 집행은 CR-03 admission/hold 연결 뒤에만 capability로 표시하라.
실제 가격/배정량을 추정하거나 과거 사용량에 임의 가격을 붙이지 마라.
원본001~007 checksum을 보존하고 새 migration을 추가하라.
두 로컬 DB는007 적용 뒤 중지했다. 실제 실패 workload의
Unknown250m/256Mi·open interval·조사 사건Open/revision2를 보존하라.
클러스터는 지정 첨부/local context이며 기존 시험 SA/namespace는 정리됐다.
GPU/멀티노드 실행·운영 권한·독립 deadline gate는 아직 미완료다.
구현·검증 증거·설계와 코드 경계·다음 티켓을 함께 갱신하라.
```
