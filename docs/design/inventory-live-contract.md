# v0.25 — 중앙 inventory의 실제 CPU·Credit 검증

2026-09-18. [중앙 제어 계약](inventory-control-contract.md)의 다음 수용 단계다. API/worker는 개발 호스트에서 새 PostgreSQL schema020을 사용하고, agent는 사용자 지정 test cluster의 별도 namespace에서 실행 SA로만 Kubernetes에 접근한다. GPU 작업과 설치는 없다. 내부 Credit은 결제와 무관한 시험 예산이다.

## 재현 도구와 경계

`scripts/validate_inventory_live.py --directory DIR`는 이미 준비된 전용 scope의 `created.json`, `execution-config.json`을 받는다. cluster/namespace/node UID·namespace 시험 annotation·실행 SA를 검사한다. 기존 postgres/agent/config/result가 있으면 DB를 열기 전에 거절한다. 준비·철거는 별도 운영 작업이며 기존 검증 자료를 새 실행으로 덮지 않는다.

API·worker·사용자 CLI·정상 agent cycle은 별도 프로세스다. 승인 응답 유실 구간만 실제 HTTP Transport를 감싼 한 번의 응답 유실과 SQLite journal 재개를 사용한다. 프로세스 kill이나 실제 node/network partition을 시험했다고 표시하지 않는다. Kubernetes 객체 목록과 중앙 회계는 실제 증거다.

| 항목 | 제한 |
|---|---|
| scope | 신규 namespace 및 고정 namespace UID, 과거 DB/namespace 재사용 금지 |
| 실행 | CPU Job1개, 별도의 suspended orphan Job1개, GPU0, 자동 workload 재시도0 |
| Job 자원 | 250m CPU /256Mi RAM, 고정 CPU smoke 프로그램 |
| namespace quota | CPU500m /512Mi /Pod2 /Job2 /GPU0 |
| 시간 | grant60초, Credit 정리 hold30초 추가, 실행 SA 요청900초 |
| 내부 예산 | 새 DB에200,000μC, tenant/project/team/principal 같은 한도 |
| 가격 | 250m 할당1ms당1μC, GPU·memory 가격0 |

가격0인 자원도 자원 quota와 원장에서는 관리한다. Credit hold의 정리 여유는 물리적 hard deadline을 보장하지 않는다. 이미지 digest·노드 상태·발급 토큰의 실제 만료는 각 실행 preflight에 별도로 기록한다. CPU backend의 inventory 대상은 Job/Pod이며 Service는 DDP backend에서 조회한다. CPU 결과의 services0을 namespace의 모든 Service 부재 증거로 오인하지 않는다. 최종 철거 전에는 운영자 credential로 Service/PVC/Deployment 목록도 별도 확인한다.

## 실제 수용 순서

1. 새 DB·신원·가격·예산을 준비하고 local `manage-inventory`→중앙 bind 순으로 격리를 켠다. 최초 빈 scan도 자동 해제하지 않는다.
2. 시험자가 자기 suspended orphan을 생성하고 UID를 기록한다. agent scan에 UnjournaledObject가 나타나며 Pod는 생기지 않는다.
3. CPU workload를 제출한다. Prepare는 진행하지만 중앙 Authorize가 InventoryQuarantined로 막히고, Kubernetes에는 orphan만 남아야 한다. 사용자의 내부 예산/자원 예약은 보수적으로 유지한다.
4. 문제가 남은 검토 요청은409다. 시험자가 생성한 orphan만 UID precondition으로 삭제한다. 다음 빈 scan도 local/central quarantine은 유지한다.
5. worker를 잠시 정지해 무관한 회계 갱신을 배제한다. 관리자 CLI가 revision/digest로 검토하고 agent ACK를 보낸다. 중앙 commit 직후 응답을 한 번 잃으면 중앙 Clear여도 local gate는 닫혀 있어야 한다.
6. 같은 journal을 다시 열어 내구 ACK intent를 재전송한다. 같은 Accepted receipt와 현재 permit으로만 gate가 열린다. 검토/ACK 전후 reservations·usage_intervals·ledger·credit_holds 전체가 같아야 한다.
7. worker를 재개하고 실제 CPU 할당을 관측한 뒤 사용자 CLI로 취소한다. Cancelled/ReleaseVerified·끝난 할당 원장·예약0·Released hold·잔액을 확인한다. 고정250m에서 CPU millicore-ms/250이 Credit μC와 일치해야 한다.
8. agent의 증거 기반 cleanup으로 Job/Pod를 정리한다. 별도 UID/시험 annotation 검증을 거쳐 준비 자원·namespace·전용 RBAC/SA를 철거한다. SA 인증200→401과 로컬 실행 토큰 제거를 확인한다. 새 DB는 중지·보존한다.

실패하면 DB/journal/원시 결과를 보존한다. 스크립트를 같은 directory로 다시 실행해 과거 결과를 덮거나 원장을 수동 확정하지 않는다. 미완료 실행은 현재 intent와 실제 Kubernetes 종료 증거에 따라 별도로 복구한다. 증거 없는 예약/hold 반환은 금지다.

## 진단 보강

worker의 일반 예외 재시도에서 typed `Problem.code`를 보존한다. 기존에는 중앙 격리 거절도 `Problem`으로만 기록되어 운영자가 차단 원인을 구별하기 어려웠다. 이제 `InventoryQuarantined`를 outbox/기존 진단 경로에서 확인한다. 일반 예외는 기존처럼 class 이름만 남기고 raw exception 문자열은 저장하지 않는다. 스키마와 API 모양은 바꾸지 않는다.

## 요구 추적과 후속

| 요구 | 이번 증거 범위 | 남은 기준 |
|---|---|---|
| NFR-01/13/14, AT-16/17 | 중앙 ACK 응답 유실·journal 재개·scope gate·실제 CPU 반환 | 실제 partition, admission/writer fencing, 독립 deadline |
| FR-07/14/15, UR-02 | 실제 CPU 원장·quota·내부 Credit 정산 및 scope 검토 전후 불변 | 일반 자원/실제 물리 소비 상한 |
| FR-34, AT-13, SA-07 | local policy_admin/member/agent API·CLI 연결 | OIDC·운영 inventory.review 역할·제한 kubeconfig |
| SA-03/04/06 | 전용 검증 도구·기존 DB 미개방·재현 가능한 근거 | HA·restore·혼재 버전·운영 배포 |

원본 요구268행의 전체 수용을 선언하지 않는다. 실행 결과와 테스트 수는 [개발 증거](development-evidence.md), 다음 작업은 [인계](status.md)에 기록한다. 다음 구현은 scope와 기존 attempt 사건의 연결·조회/조사 경로다. 서로 다른 사건의 해제 조건을 합치거나 scope Clear를 attempt Recovered로 처리하지 않는다.
