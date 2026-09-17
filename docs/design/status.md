# 다음 세션 인계 상태 — v0.11 CR-02 Credit 관리 API/CLI

2026-09-17. 사용자는 후속 개발을 승인했고 전체 개발/시험 진척도도 요청했다. Credit은 **실제 결제 없이 내부 사용 예산**으로 확정했다. 이번에 CR-02를 구현·검증하고 [전체 기능별 진행 현황](development-progress.md)을 작성했다. 실제 GPU 제품 통합 전 단계이며 문서/시험 수로 전체 완료율을 임의 환산하지 않는다.

## 원본과 재개 순서

제품 저장소 `/home/san/backup/gpu_platform/platform`, branch main. 기반 commit `86d2fed`(v0.10), 이번 commit은 `git log -1`로 확인한다. 상위 docs는 과거 이력이며 제품 repo의 docs가 현재 원본이다. 요구268행과 원본 handoff11 checksum을 보존했다.

[README](../../README.md) → [전체 현황](development-progress.md) → [Credit 설계](credit-budget.md) → [CR-02 계약](credit-management-contract.md) → [CR-01 계약](credit-foundation-contract.md) → [개발 증거](development-evidence.md). 공통 구현/quota/신원/agent 계약과 v0.9 관측 조사도 따른다.

## 이번 구현과 경계

- **008 migration**: project+kind 가격 binding, 지급 revision, append-only credit_grants, tenant/principal/team/project budget policy·UTC 월 bucket. 기존 Charge 원장을 유지하면서 Grant posting을 추가했다.001~007은 그대로다.
- 새 version 직접 게시·불변 가격, 명시적 project training/cpu-smoke별 version/tier/class 선택. 사용자 Submit/quote에서 가격·payer를 지정하지 못한다. 실제 GPU inventory 매핑은 아직 없다.
- 현재 UTC 월 내부 allowance 지급, 네 scope budget GET/PUT, 가격/견적/잔액·내역 API. public Draft 편집/retire·운영 세분화 권한/팀 위임·회수는 후속이다.
- 모든 관리 쓰기는 현재 local policy_admin·scope 검사→멱등 key/If-Match/reason→원자 데이터+감사다. tenant 배타 guard로 관리 변경을 직렬화한다. 감사 실패는 계정/기간/원장·멱등 기록까지 rollback한다.
- 연구자는 자기 Charge, project manager/운영자는 허용 project의 wallet/entries를 읽는다. budget은 연구자 본인 principal 또는 운영자만 읽는다. signed entries cursor는 actor/project/endpoint/만료를 고정하며 매 페이지 현재 권한을 검사한다.
- 조회는 REPEATABLE READ다. quote는 기존 Submit/정적 quota 계약을 검사하고 실행 최대시간+명시 cleanup margin의 가격을 계산한다. 시작 window30초와 UTC 월 경계도 표시한다. quote는 DB 자원을 만들지 않는다.
- 별도 CLI 모듈과 Python client의 `credit rates show/publish/bind`, `grant`, `budget show/set`, `balance`, `quote`, `entries`를 구현했다.

**Credit 실제 admission/hold/소비 예산 집행은 미구현이다.** `credit_management=true`, `credit_budget/period_budget/manual_accounting_adjustments=false`다. 실제 소비 가능한 available/held/provisional 금액은0이 아니라 null이다. unreserved_net은 유효 월 grant에서 가격화된 월 Charge만 뺀 값이며 실행 보장이 아니다. 미가격화 segment와 open interval 수를 따로 보여준다. 실제 가격/allowance는 시험 fixture 외에 seed하지 않았다.

## 검증·업그레이드

전체 회귀 **141 passed,2경고,142.20초** 후, 기존007 Charge 원장 보존/008 Grant 호환 추가 시험 **1 passed,1.82초**. 현재 총 **142개**를 검증했다(최종 추가 시험은 별도 실행). CR-02 추가24개는 API/DB22개·독립 HTTP/CLI1개·구버전 원장 upgrade1개다.20동시 지급의1회 효과/서로 다른 key의 revision 경합, 네 쓰기 감사 rollback, scope/현재 role 철회/cursor,38자리 정수 정확성, read snapshot 격리, 월 경계/만료, 가격 snapshot 보존을 포함한다. 경고2개는 기존 Starlette TestClient의 httpx/AnyIO deprecated 경로다.

ruff94파일·mypy73 source(check_untyped_defs)·OpenAPI 생성/일치·문서 검사를 통과했다. 의존성/uv.lock을 변경하지 않았다. source API에 Credit9개 동작를 추가했고 `api/openapi.json`을 갱신했다.

실제 두 로컬 개발 DB를 **007→008 upgrade하고 migration을 재실행**했다. 기존 control/fake_runtime36개 테이블의 행 수·내용 hash와001~007 checksum을 보존하고 새 관리5개 테이블은 비어 있음을 확인했다. [upgrade 증거](../evidence/credit-management-upgrade-2026-09-17.json)를 보존했다. 두 DB는 종료했다. 실제 환경에 가격 게시/binding/allowance 지급을 하지 않았다.

기존 실패 workload `be7a9e87-a61e-49ae-a622-d96917cd53a2`, attempt `4148fac1-7f80-4ace-90aa-ef34338e09a3`는 **Unknown250m CPU·256Mi** 예약/open interval을 유지한다. 조사 사건 `8fe0e082-b569-405f-ab75-210c03e258e9`는 **Open/revision2**다. 종료 시각을 추측하거나 Credit 관리/검토 메모/namespace 삭제로 반환하지 않는다. 확정 원장4행(alice CPU12,250,000/bob7,750,000 millicore-ms,GPU0)과 과거 CPU/조사/Credit upgrade 증거는 그대로다.

## 환경·운영 경계

개발 호스트 `san-Precision-5820-Tower`, Python3.12.10, 격리 로컬 PostgreSQL16.2. 기존 Conda/시스템 환경은 보존했다. 이번에는 로컬 API/CLI/DB 시험·upgrade만 실행했고 **클러스터 조회·설치·CPU/GPU 실행은 하지 않았다**. 테스트 fixture용 실제 loopback API/agent 프로세스는 시험 뒤 종료됐다. 실제 개발 API/worker/agent를 기동하지 않았다.

지정 cluster는 첨부 `/home/san/.codex/attachments/2f28e0cb-c19f-4be8-a57b-7e2cf3aeeb32/test_cluster.yaml`의 **local** context다. v0.8에서 workstation1의 CPU Job5개를 실행했고 시험 namespace2개/RBAC/SA token을 정리했다. 이는 [과거 CPU 검증 보고서](cpu-cluster-validation.md)의 사실이며 현재 환경을 새로 조사한 것은 아니다. 기존 단기 credential을 재사용하지 않는다. cluster 대상 자체는 이미 확정했으므로 다시 묻지 않는다.

`.local/cpu-live`의 DB/journal/실패 증거를 보존한다. `.local/credit-v011/probe.py`는007→008 보존 검증용 일회성 helper이며 재실행하지 않는다. 두 DB가008까지 적용됐으므로 **원본001~008 migration을 수정하지 말고 새 파일을 추가**한다.

## 다음 구현: CR-03

1. 현재 권한/quota/가격 binding/budget/wallet을 admission 때 다시 평가한다. guard→workload→정렬 bucket/account→reservation/hold→원장/outbox/감사의 순서를 통일한다. 현재 tenant·계정 직렬화에 임의 역순 lock을 추가하지 않는다.
2. 계층 budget과 단일 project wallet을 동시에 검사해 bounded 최대 할당시간+cleanup 비용을 예약한다. 필요한 모든 현재 period bucket을 같은 UoW에서 물질화하고 snapshot의 정책/가격/소속 revision을 고정한다. CPU 전용의 명시 GPU0 class도 가격 row가 필요하다.
3. quota reservation+Credit hold+실행 grant+Authorize outbox를 한 transaction으로 commit한다. 한 scope라도 부족하면 일부만 예약하지 않는다.50동시 승인, 사용자 다중 project 합계, team 이동, pool alias, 재전송/재시작과 중간 실패 rollback을 검증한다.
4. 기존 가격화 원장의 idempotency와 fraction 누적을 보존하며 finalized/provisional/unconsumed hold를 중복 계산하지 않는다. Unknown hold는 물리 반환 증거 없이 풀지 않는다. 신규 집행 시작 전 기존 Unpriced 사용·과거 snapshot 없는 작업의 명시적 호환 정책을 정한다. 기존 작업을 임의 무료 처리/소급 차감하지 않는다.
5. API/CLI 잔액/차단 사유와 capabilities는 실제 연결·시험을 통과한 범위만 켠다. 이어 CR-04 만료/debt/월 경계/정정, CR-05 독립 물리 deadline·운영 권한/복구 gate를 진행한다.

실제 GPU→멀티노드 학습→report/ETA/checkpoint→추론·제한 kubeconfig 발급·선택 UI는 원래 목표다. 전체 진척은 [현황](development-progress.md)을 따른다. OIDC·remote TLS·CSI/HA·복원/버전 공존·agent 장애/독립 deadline·금액 정정 requester/approver 분리는 아직 미완료다.

## 다음 세션 프롬프트

```text
/home/san/backup/gpu_platform/platform에서 이어가라.
저장소 지침과 docs/design/status.md → development-progress.md →
credit-budget.md → credit-management-contract.md → credit-foundation-contract.md를 읽어라.
사용자는 개발과 지정 test cluster 사용을 승인했고 Credit은 내부 사용 예산이다.
v0.11 CR-02 관리 API/CLI·142개 검증(전체141+추가upgrade1)을 유지하라.
다음 CR-03 quota+Credit 원자 hold/admission/정산을 구현하라.
현재 credit_management=true지만 credit_budget/period_budget=false이며
available/held/provisional 금액은 null이다. 실제 집행 연결 전 켜지 마라.
실제 가격/배정량이나 과거 사용량의 가격을 추정하지 마라.
원본001~008 checksum을 보존하고 새 migration을 추가하라.
두 로컬 DB는008 적용 후 중지했고 실제가격/예산은 설정하지 않았다.
실제 실패의 Unknown250m/256Mi·open interval·조사Open/revision2를 보존하라.
클러스터는 지정 첨부/local context이고 기존 시험 SA/namespace는 정리됐다.
GPU/멀티노드/추론/kubeconfig/운영 gate는 아직 미완료다.
코드·실행 증거·전체 현황·구현 경계·다음 티켓을 함께 갱신하라.
```
