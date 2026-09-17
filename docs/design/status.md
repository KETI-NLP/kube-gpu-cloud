# 다음 세션 인계 상태 — v0.9 Credit 설계·관측 격리·조사 API

2026-09-17. 사용자는 개발·지정 test cluster의 후속 진행을 승인했고, 이번에 자원별 Credit 차등 사용량 제한 설계를 요청했다. 질문에 **실제 결제 없이 내부 사용 예산**으로 설계한다고 확정했다. 과거 handoff의 구현 금지 문구를 현재 지시로 해석하지 않는다.

## 원본·재개 순서

제품 저장소 `/home/san/backup/gpu_platform/platform`, branch main. 기반 commit `5944dde`(v0.8), 이번 commit은 `git log -1`로 확인한다. 상위 docs는 과거 이력이고 이 제품 저장소가 현재 원본이다. 원본 handoff11개 checksum을 보존했다. 요구사항267행에 UR-02를 추가하여 현재268행이다.

[README](../../README.md) → [Credit 상세 설계](credit-budget.md) → [v0.9 관측 격리·조사 계약](observation-investigation.md) → [개발 증거](development-evidence.md) → [v0.8 실제 시험](cpu-cluster-validation.md) → [CPU Job 계약](cpu-job-contract.md). 공통 규칙은 [구현](implementation-contract.md), [quota·회계](quota-accounting-contract.md), [권한·진단](identity-diagnostics-contract.md), [agent 전송](agent-transport-contract.md), [ADR-008](../adr/008-internal-credit-and-investigations.md)에 있다.

## 이번 설계와 구현

Credit은 **설계만 완료**했다. 자원 class별 불변 rate version, μC 정수/유리수 계산, 사용자·team·project·tenant 기간 budget, 단일 payer wallet과 계층 roll-up, quota+Credit 원자 hold, 실제 사용 정산·반올림 불변·Unknown 보존·월 경계·권한/API/CLI·CR-01~05를 정의했다. 실제 단가/배정량/기간 운영 정책은 미정이며 문서 예시는 설명용이다. Credit 지급·차감/가격 API는 아직 없다. 결제 연동은 범위 밖이다.

T-08d-1과 T-08d-2의 조사 기반을 구현했다.

- 잘못된 시각/수량/중복/불일치 allocation/예약 범위 초과/반환 뒤 새 allocation의 회계 transaction을 rollback한다. 별도 UoW에서 해당 attempt만 Unknown·원인·조사/감사를 기록한다. worker는 다른 명령을 계속 처리하고, 소유 lease를 잃은 worker는 격리 기록을 쓰지 못한다. DB/프로그래밍 오류를 모두 삼키는 catch를 추가하지 않았다.
- agent snapshot decode 실패를 InvalidRuntimeObservation으로 정규화했다. raw credential·payload·예외 문자열은 조사 기록에 넣지 않는다. 가능한 경우 상태 변경에 대응하는 result digest를 남긴다.
- **006 migration**: attempt당 조사 사건, append-only revision별 이력, tenant/project/workload/attempt 복합 FK. 기존 ReleaseUnknown 사건은 LegacyReleaseUnknown으로 backfill하며 자원·원장을 변경하지 않는다. 같은 Open/error_code 반복은 event/audit를 늘리지 않는다.
- GET 조사 list/show/events, POST Unknown 사건 open/review, Python client/CLI `investigation list/show/open/events/review`. project member는 자기 범위를 읽고 local policy_admin은 tenant 내 자료를 기록한다. 현재 권한을 idempotency cache 반환 전에도 검사하며 review는 reason·If-Match·key를 요구한다.
- RecordEvidence는 reference+SHA-256, EvidenceUnavailable은 누락 사유를 기록한다. 서버는 reference를 읽거나 fetch하지 않는다. **수동 review는 quota 반환·종료 시각 확정·원장 정정이 아니다.** Open→Recovered는 기존 runtime full release proof·원장·예약 반환 transaction에서만 자동 처리한다.
- diagnostics에 조사 사건을 표시하고 CPU execution_mode가 fake로 나오던 것을 수정했다.

capability: `observation_investigations=true`, `credit_budget/period_budget/manual_accounting_adjustments=false`. CPU adapter는 `experimental-cpu-smoke-tested`이며 `kubernetes/gpu_execution/offline_deadline=false`를 유지한다.

## 검증과 실제 실패 DB

전체 **100 passed, 경고2개,101.91초**. 새 조사 시험10개에 worker 격리/복구/부분 원장 rollback·stale lease·다른 project·중복 오류·권한/ETag/멱등성·감사 rollback·append-only/FK·독립 API/CLI 프로세스 여정을 포함했다. CPU diagnostics 두 variant도 별도 확인했고, 마지막 진단 원인 초기화 수정 후 관련36개를 다시 실행해 통과했다(26.82초). ruff80파일·mypy64 source·OpenAPI snapshot·원본11 checksum/요구268행·문서 검사. 의존성/uv.lock 변경 없음.

03:50:32Z~03:50:41Z에 원래 `.local/postgres`와 실제 CPU 실패 DB `.local/cpu-live/postgres`를 **005→006 upgrade하고 migration을 두 번 실행**했다. 기존 workload/attempt/reservation/usage interval/ledger/principal/agent/audit의 행 수·내용 hash와001~005 checksum이 보존됐다. [기계 판독 upgrade 증거](../evidence/investigations-upgrade-2026-09-17.json)를 참고한다.

실제 실패의 사건은 `8fe0e082-b569-405f-ab75-210c03e258e9`, workload `be7a9e87-a61e-49ae-a622-d96917cd53a2`, attempt `4148fac1-7f80-4ace-90aa-ef34338e09a3`다. API/CLI로 v0.8 증거 JSON의 reference·SHA-256과 EvidenceUnavailable 검토를 기록해 **Open/revision2, Unknown250m CPU·256Mi 예약**을 유지했다. 리뷰 전후 workload·예약·할당·원장·credential hash가 같고 검토 감사1행을 추가했다. 종료 시각을 추측하거나 SQL로 예약을0으로 바꾸지 않았다. 기록된 잠정 시간은 실제 실행 시간이나 확정 청구가 아니다.

이 DB의 확정 원장4행은 alice CPU12,250,000/bob7,750,000 millicore-ms, GPU0이다. 미확정 open interval은 별도로 남는다. 조사 사건이 만들어졌다고 누락된 종료 증거가 복원된 것은 아니다.

## 환경과 종료 상태

개발 호스트 `san-Precision-5820-Tower`, Python3.12.10, 격리 개발 PostgreSQL16.2. 기존 Conda/시스템 환경은 보존했다. 두 DB와 임시 API 프로세스는 중지했고 worker/agent를 실행하지 않았다. **이번에는 cluster 조회·설치·CPU/GPU 실행을 하지 않았다.**

지정 cluster는 첨부 `/home/san/.codex/attachments/2f28e0cb-c19f-4be8-a57b-7e2cf3aeeb32/test_cluster.yaml`의 **local** context다. v0.8에서 workstation1의 실제 CPU5개를 실행하고 시험 namespace2개/권한/SA token을 모두 정리했다. 해당 시점 환경/UID/실패·성공·정리 근거는 [v0.8 보고서](cpu-cluster-validation.md)이며 현재 상태 재조회 결과로 오해하지 않는다.

`.local/cpu-live`의 두 journal/시험 DB/조사 자료는 Git 제외로 보존했다. 단기 cluster SA token은 앞서 삭제되어 기존 config를 실행에 재사용할 수 없다. `.local/investigation-v09/probe.py`는 이번 upgrade/CLI 조사 기록용 일회성 helper다. 이미 review key를 사용했으므로 동일 스크립트를 무심코 다시 실행하지 않는다. 원본001~006 migration을 수정하지 않는다.

## 다음 작업과 남은 gate

다음은 **CR-01 불변 가격·계정/기간/원장 모델과 정수 가격 계산**이다. 먼저 Credit 설계의 단위·반올림 group·소속 snapshot·월 경계·Unknown 처리 계약을 구현하고 단가 차이/분할·재전송/큰 정수/0단가/미분류 자원 거절을 시험한다. 이어 CR-02 내부 지급·budget·quote/잔액 API/CLI, CR-03 quota와 원자 hold/정산, CR-04 Unknown/debt·기간/만료·상쇄 정정, CR-05 운영 gate로 진행한다. 가격 수치를 실제 정책으로 추정하지 않는다.

T-08d-2 전체 정정 기능은 미완료다. 독립 자원 반환 attestation, 누락 사용량의 증거 기반 correction 또는 disputed/unbillable 결론, requester/approver 분리·append-only 상쇄·현재 budget 영향을 분리 설계/구현해야 한다. 현재 local policy_admin 검토 권한을 운영의 독립 accounting.adjust 권한으로 오해하지 않는다.

현재 runtime은 관측 불가/오류 후 중앙에서 예약을 보류하지만 agent ProtocolError의 attempt 단위 격리, 실제 agent/API crash·ACK 유실·clock skew·token 만료/회전·노드 단절·finalizer backlog/namespace 삭제·미스케줄/이미지 pull 실패 반환·NetworkPolicy data plane·quota 초과·전체 RBAC·독립 deadline은 여전히 후속 gate다. T-07/08 전체나 P0를 완료로 표시하지 않는다.

원래 목표인 실제 단일 GPU→멀티노드 학습→report/ETA/checkpoint→추론·AccessLease/kubeconfig·선택 UI를 유지한다. 운영 OIDC/remote agent TLS, CSI/PVC HA·restore/dispatch epoch·멀티 replica·신원/agent 교체·조직 CRUD도 남는다. GPU 실제 실행 범위/시간·이미지/통신은 실행 전 확인한다. 이미 확정한 test cluster 대상 자체를 다시 묻지 않는다.

## 다음 세션 프롬프트

```text
/home/san/backup/gpu_platform/platform에서 이어가라.
저장소 지침과 docs/design/status.md → credit-budget.md →
observation-investigation.md → development-evidence.md와 공통 quota/권한/agent 계약을 읽어라.
사용자는 개발과 지정 test cluster 사용을 승인했고 Credit은 내부 사용 예산으로 확정했다.
v0.9의100 tests·attempt 오류 격리·조사 API/CLI·원장 rollback/Unknown 보존을 유지하라.
Credit 지급/차감/period budget과 수동 회계 금액 정정은 아직 미구현이다.
다음은 CR-01 불변 가격·계정/기간/원장 모델과 정수 계산부터이며
CR-02 API/CLI → CR-03 원자 hold/정산 → CR-04 Unknown/상쇄 정정으로 이어가라.
원본001~006 checksum을 보존하고 새 migration을 추가하라.
.local/cpu-live에 실제 실패1건의 Unknown250m/256Mi 예약·open interval과
조사 사건8fe0e082-b569-405f-ab75-210c03e258e9(Open/revision2)를 보존했다.
종료 시각을 추측하거나 review 메모/404/namespace 삭제로 자동 반환하지 마라.
두 로컬 DB는006 적용 후 중지했다. 기존 cluster SA/namespace는 정리되어 있다.
새 cluster 시험은 지정 첨부/local context와 식별값을 재확인하고 필요한 전용 자원만
생성·소유 UID로 정리하라. GPU/멀티노드/독립 deadline gate는 미완료다.
코드/시험/실제 증거/설계와 구현 경계/다음 티켓을 함께 갱신하라.
```
