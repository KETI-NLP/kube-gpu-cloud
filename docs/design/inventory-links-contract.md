# v0.26 — scope·attempt 조사 연결과 양방향 조회

2026-09-18. G-02d를 [중앙 inventory](inventory-control-contract.md)와 [attempt 조사](observation-investigation.md) 사이의 명시적 참고 관계로 구현한다. [v0.25 실제 CPU 여정](inventory-live-contract.md)의 제어·회계 경계를 유지한다. 이번 검증은 임시 PostgreSQL·Kubernetes fixture·실제 loopback HTTP/CLI이며 원격 cluster/GPU 작업은 없다.

## 관계의 의미

운영자는 scope 목록과 실행 진단을 검토한 뒤 `OperatorContextOnly` 연결을 만든다. 중앙에 등록된 attempt→agent binding과 불변 중앙 명령의 source/cluster/namespace를 검사하고, 요청의 source·namespace UID를 중앙 scope pin과 대조한다. 당시 scope revision·scan seq/digest·전체 목록·실행 상태·기존 조사 사건을 보존한다.

이 증거는 **같은 실행 대상으로 등록된 작업을 scope 조사에서 참고한다**는 의미다. 기존 중앙 명령에는 namespace UID와 Job/Pod 소유권 증명이 없으므로, 이 기능만으로 과거 attempt의 물리 namespace 소속을 확인했다고 주장하지 않는다. Job 이름이나 label로 orphan을 특정 attempt에 자동 귀속하지 않는다. orphan에는 가짜 attempt/조사 사건을 생성하지 않는다. 자동 물리 소유권 연결에는 별도의 agent journal·UID 증명이 필요하다.

목록의 `current_*` 필드는 조회 당시 상태다. 상세의 `context`와 최상위 `investigation_id/revision`은 연결 당시 상태다. 연결 당시 사건이 없어도 나중에 같은 attempt의 사건이 생기면 목록에서 현재 사건을 추적할 수 있고 원본 context는 바뀌지 않는다. 새로운 사건을 만들거나 Open/Recovered 상태를 전환하지 않는다.

## 모듈·데이터

application `inventory_links.py`, inventory port, PostgreSQL adapter, transport/DTO를 분리했다. 기존 agent/SDK/학습 프로그램·회계·Credit 계산은 변경하지 않는다. diagnostics는 같은 repository의 작은 목록만 읽는다.

migration021은 `inventory_attempt_links`를 추가한다.

| 데이터 | 역할 |
|---|---|
| id/position | UUID 링크 식별자와 단조 증가 bigint 페이지 순번 |
| tenant/project/agent/workload/attempt | 복합 FK로 테넌트·프로젝트·등록 agent 교차 연결 방지 |
| actor/source/namespace UID | 생성자와 검증한 scope 신원 |
| scope_revision/scan_seq/digest | 연결 당시 사건 timeline과 scan 증거; scope event 복합 FK |
| investigation_id/revision | 당시 사건이 있을 때 저장; 같은 tenant/project/workload/attempt 사건의 복합 FK |
| reason/context/created_at | 이유·scope/명령 hash/실행 상태/조사 snapshot·중앙 기록 시각 |

`agent_commands(agent_id,attempt_id,created_at,id)` 인덱스로 특정 실행의 중앙 명령을 찾을 때 agent 전체 이력을 순회하지 않게 한다.

`(agent,attempt,scan_seq)`는 유일하다. 같은 scan에 다른 key로 같은 연결을 만들면409다. 새 scan에는 새로운 참고 기록을 남길 수 있다. UPDATE/DELETE trigger가 기존 기록 변경을 거절한다. 별도의 삭제·정정 API는 이번 범위에 없다. 장기 retention과 정정 이력은 후속이다.

namespace/source는 client 입력만 저장하지 않고 검사한 중앙 값을 저장한다. 원격 credential, token, 임의 외부 URL이나 shell command는 연결 입력에 없다. scan은 기존 중앙 inventory의 크기 한도를 따르며 목록 응답에는 큰 context를 싣지 않는다.

## 생성·권한·동시성

1. 현재 개발 principal을 인증하고 tenant 배타 guard 아래 policy_admin을 확인한다. 해당 tenant의 agent·attempt와 같은 project/agent binding을 확인한다. 다른 범위/없는 대상404, 일반 member403, agent credential401이다. 비활성 agent의 새 생성과 쓰기 재시도는409다. 기존 이력 읽기는 허용한다.
2. `Idempotency-Key`와 body/revision fingerprint를 검사한다. 현재 권한을 잃으면 같은 key의 과거 응답도 쓰기 경로로 재생하지 않는다. 같은 요청은 원본 응답을 재생하고 변경된 요청의 같은 key는409다.
3. workload lock→scope lock 순으로 잠근다. 현재 attempt만 신규 연결할 수 있다. 저장된 이력 조회는 과거 attempt도 유지한다.
4. source/namespace UID와 If-Match scope revision·scan digest를 확인한다. 다른 신원/변경된 검토는409, If-Match 누락428, 범위를 벗어난 형식400이다. 기록할 scan이 없으면409다.
5. attempt의 불변 중앙 명령 중 source/cluster/namespace가 일치하는 명령을 확인하고 ID/hash를 보존한다. 일치하는 명령이 없으면 InventoryBindingUnverified409다.
6. 링크·scope AttemptLinked event·관리자 감사·멱등 응답을 한 transaction으로 저장한다. 감사/commit 실패는 전부 rollback한다. 동일 key 경합은 효과1회, 같은 revision의 다른 key 경합은 하나만 성공한다.

불완전하거나 오래된 scan도 장애 조사 자료로 기록할 수 있다. 그 시각과 scan_complete 상태를 그대로 보존하며, 이 행위가 해제 가능한 최신 검토로 취급되지는 않는다. scope 해제 API의 freshness/clean scan/현재 권한 검사는 그대로다.

| 생성 전 상태 | 연결 생성 후 |
|---|---|
| scope Quarantined | 상태 유지, revision+1, AttemptLinked event |
| scope ClearRequested | 상태·request ID·검토 만료 기한 유지, revision+1; scan digest는 바꾸지 않음 |
| scope Clear | 상태 유지, revision+1; 기존 현재 권한/freshness 확인은 계속 필요 |
| investigation Open/Recovered/없음 | 그대로 유지 |
| quota/usage/ledger/Credit hold·잔액 | 변경 없음 |

tenant guard는 기존 관리·agent 권한 변경과 직렬화한다. workload lock은 조사 사건 변경과 snapshot을 직렬화하며 scope lock은 scan/검토/ACK와 CAS를 보호한다. scope revision 증가가 해제 대기 중 request 자체를 새로 만들거나 TTL을 늘리지 않는다.

## API·CLI

| API(`/api/v1`) | 권한/응답 |
|---|---|
| POST /inventory-scopes/{agent}/attempt-links | policy_admin, If-Match + Idempotency-Key, 불변 연결 상세200 |
| GET /inventory-scopes/{agent}/attempt-links | project member/admin, scope→작업 목록 |
| GET /inventory-scopes/{agent}/attempt-links/{link} | project member/admin, 고정 snapshot 상세 |
| GET /workloads/{workload}/inventory-links | project member/admin, 작업→scope 목록 |
| GET /workloads/{workload}/diagnostics | 기존 권한 유지, inventory_links 첫10개와 다음 순번 추가 |

POST body는 attempt_id/source_id/namespace_uid/scan_digest/reason이다. 기존 endpoint 모양은 유지하며 DiagnosticsView에 inventory_links를 추가한다. capabilities의 inventory_attempt_links는 experimental-operator-context-v1이다.

목록은 `limit=1..200`, `after_position=0..2^63-1`과 `next_after_position`을 사용한다. 순번에 빈틈이 있어도 정상이다. scope/workload별 인덱스로 bounded 조회하고 scope 목록에는 context 원문을 반복하지 않는다. 같은 tenant의 생성은 직렬화되므로 같은 목록에서 이전 낮은 순번이 뒤늦게 commit되어 누락되는 것을 피한다. 페이지 전체가 한 시점 snapshot인 것은 아니며 현재 상태 projection은 페이지마다 달라질 수 있다. 각 요청에서 현재 ACL을 다시 확인하고 다른 프로젝트404·철회된 member404를 반환한다.

```bash
# 먼저 agent inventory-show와 workload diagnostics에서 현재 ID/revision/digest를 확인한다.
.venv/bin/gpuctl --token-file OPERATOR_TOKEN agent inventory-link AGENT ATTEMPT \
  --source-id SOURCE --namespace-uid NAMESPACE_UID --scan-digest DIGEST \
  --revision REVISION --reason '장애 조사에서 이 등록 실행을 함께 검토' --key LINK_KEY
.venv/bin/gpuctl agent inventory-links AGENT --limit 50
.venv/bin/gpuctl agent inventory-link-show AGENT LINK
.venv/bin/gpuctl workload inventory-links WORKLOAD --after-position POSITION
.venv/bin/gpuctl workload diagnostics WORKLOAD
```

## 검증·호환·요구 추적

`tests/test_inventory_links.py`는 snapshot/현재 projection 분리·기존/나중 사건·서버 재시작/CLI 재전송·잘못된 binding·권한 철회·동시 key/CAS·감사 rollback·불변 행·페이지/진단 한도를 검사한다. 기존 DDP fixture는 GPU2 예약·180,000μC hold·잔액·원장·사용 구간이 연결/격리 해제 전후 불변임을 검사한다. API/CLI의 실행과 DB는 실제이며 Kubernetes는 fixture다.

schema020에서 scope/event·report/checkpoint가 있는 임시 DB를021로 두 번 migrate하여 보존과 link 자동 생성0을 확인한다. migration001~020의 bytes는 바꾸지 않는다. API/worker 중지→migration021→새 API/worker 순으로 전환한다. agent 프로토콜 변경은 없지만 운영 mixed-version 수용은 별도다. 과거11개 보존 DB를 열거나 migrate하지 않는다.

| 요구 | 이번 부분 증거 | 남은 수용 |
|---|---|---|
| NFR-01/13/14, AT-16/17 | 멱등 링크·서버 재시작·원자 이력·CAS | 실제 partition·물리 fencing·독립 deadline |
| FR-07/14/15, UR-02 | 연결/조사와 회계 반환 분리·DDP quota/Credit 불변 | 실제 물리 소비 상한·일반 자원 운영 gate |
| FR-34, AT-13, SA-07 | 현재 ACL·source/namespace pin·양방향 API/CLI | OIDC·독립 조사 권한·제한 kubeconfig |
| SA-03/04/06, NFR-15 | port/UoW·schema021 보존·bounded pagination | 운영 HA/restore·대규모 부하·장기 보관/정정 |

원본 요구268행의 전체 수용을 선언하지 않는다. 검사 수·패키지·증거는 [개발 증거](development-evidence.md), 재개 지점은 [인계](status.md)에 기록한다. 후속은 운영 권한과 AccessLease의 만료/회수·권한 우회 방지 계약 및 구현이다. 실제 자원 소유권 자동 연결은 agent UID 증명을 갖춘 별도 티켓으로 남긴다.
