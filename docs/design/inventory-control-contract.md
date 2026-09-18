# v0.24 — 중앙 scope 조사·검토·agent 적용 계약

2026-09-18. G-02c의 [local inventory](failure-boundaries-contract.md)를 중앙 권한·검토 revision·내구 명령/receipt·API/CLI와 연결한다. 별도 scope 사건을 사용하며 기존 [attempt 조사](observation-investigation.md)의 Recovered나 자원 반환을 대신하지 않는다. 이번 실행 증거는 임시 PostgreSQL·Kubernetes fixture·실제 loopback HTTP/CLI다. 원격 클러스터, 실제 GPU, 물리 partition을 시험한 것은 아니다.

## 경계와 상태 모델

scope의 키는 agent UUID다. 현재 agent 등록이 프로젝트당1개·cluster/namespace당1개인 제약을 따른다. tenant/project/agent/source/cluster UID/namespace와 관리자가 명시적으로 고정한 namespace UID를 함께 검사한다. namespace 이름 재사용은 같은 scope로 인정하지 않는다. orphan에 가짜 attempt를 만들지 않는다. 알려진 attempt의 기존 조사 기록도 변경하지 않는다. scope와 attempt 사건의 명시적인 연결 테이블/통합 화면은 후속이다.

| 중앙 상태 | 의미 |
|---|---|
| Quarantined | 신규 Authorize 전달 차단. 완전하고 문제가 없는 최신 목록을 검토해야 함 |
| ClearRequested | 관리자 검토를 기록했지만 agent가 아직 적용 권한을 확정하지 않음 |
| Clear | 중앙 ACK transaction에서 해제 권한을 확정함. agent가 실제로 적용했다는 물리 증명이 아님 |

agent의 local quarantine과 중앙 권한은 별도 조건이다. 새 생성은 local scan complete·문제0·local quarantine=false·같은 poll에서 받은 중앙 permit·로컬에 적용한 request ID가 모두 맞을 때 허용한다. 수신한 명령 intent와 Stop을 inventory·중앙 제어 요청 전에 처리한다. 그 동안 신규 create의 permit은 false이고 허가 뒤 refresh에서 재평가한다. 기존 refresh·반환 증거 전송은 scope 제어 실패와 독립적으로 계속한다. 중앙 scope가 등록돼 있으면 신규 Authorize의 중앙 enqueue도 Clear/현재 관리자 권한/60초 내 scan을 검사한다. 이미 생성한 Kubernetes 자원의 생존을 바꾸거나 다른 actor의 생성을 막지는 않는다.

권한은 개발용 policy_admin이다. 별도의 운영 `inventory.review` 권한·OIDC 위임은 아직 없다. 프로젝트 member는 해당 scope 목록/상세/이력을 볼 수 있고 다른 프로젝트는404다. 일반 member는 bind/review403, agent credential은 사용자 관리 API401이다. agent API는 현재 활성 credential과 자기 source·scope만 허용한다.

## 모듈과 데이터

서버의 inventory application/port/PostgreSQL adapter/transport를 분리했다. agent `inventory_control.py`는 내구 scan·검토 응답·local 적용을 담당한다. CpuJournal은 create gate와 local 모드 전환만 연결한다. 기존 SDK·학습 template·회계·Credit 알고리즘은 변경하지 않는다.

migration020의 추가 테이블:

| 테이블 | 역할 |
|---|---|
| inventory_scopes | tenant/project/agent FK, namespace UID, state/revision, 최신 scan_seq/hash/digest/body/scanned_at, 현재 request ID |
| inventory_clear_requests | immutable request UUID, tenant/agent/actor 복합 FK, actor revision, 검토 scan digest·이유·created_at |
| inventory_decisions | request당 immutable Accepted/Rejected receipt, 생성 시각 |
| inventory_events | scope/revision 유일키, immutable kind/body/시각. bind·의미 있는 scan 변화·검토·해제/거절·재격리 이력 |

관리자 bind/review는 기존 admin idempotency·audit와 같은 transaction이다. 현재 신원/역할/agent 활성 여부를 멱등 응답 전에도 다시 검사한다. 다른 내용의 같은 key는409다. scope event/request/decision은 UPDATE/DELETE trigger로 보호한다. agent의 전송/해제 이력은 scope event/receipt로 남기고 자동 처리를 관리자 audit로 위장하지 않는다.

잠금은 관리자 변경의 tenant 배타 guard, agent 처리의 tenant 공유 guard → agent → scope 순서다. principal 권한 조회도 guard 안에서 수행한다. 기존 worker enqueue의 agent 공유 lock과 scan/ACK의 agent 배타 lock이 경합을 직렬화한다. quota·reservation·usage·Credit 테이블은 이 모듈에서 갱신하지 않는다.

SQLite schema는 기존 meta key를 확장한다. `inventory_control:managed/seq/pending/decision/accepted/receipt:<id>/error`와 기존 scope_inventory를 사용한다. 로컬 intent는 원격 요청 전에 저장하고 receipt/local clear를 같은 transaction으로 저장한다. 기존 journal을 열었다는 이유만으로 중앙 관리로 전환하지 않는다.

## Scan·검토·적용 프로토콜

1. agent가 scope 검사 전에 scan_complete=false를 내구 저장한다. 목록 실패도 생성 gate를 닫는다. 기존 local inventory의 Job/Pod/Service 소유권·UID/spec·누락/늦은 Pod 검사를 재사용한다.
2. scan payload는 source_id, namespace_uid, 연속 seq, scan_complete, quarantined, counts, issues, objects_digest다. 로컬 pending을 먼저 기록하고 같은 seq/동일 body를 ACK까지 재전송한다. 중앙은 현재 seq의 동일 재전송만 인정하며 seq 건너뛰기/이전 seq/내용 충돌을409로 거절한다. 중복 ACK는 freshness를 늘리지 않는다.
3. scan digest는 seq/source를 제외한 증거의 SHA256이다. observed_ms처럼 poll마다 달라지는 시각은 포함하지 않는다. 의미가 같은 scan은 최신 수신 시각/seq만 바꾸고 revision/event를 늘리지 않아 관리자가 검토할 수 있게 한다. 의미가 바뀌면 revision/event를 기록한다. 대기 중 검토는 digest 변경 시 거절된다.
4. 관리자는 최신 scope의 revision과 scan_digest·이유·Idempotency-Key를 제출한다. 문제0/완전 scan/중앙 기준60초 freshness와 Quarantined를 확인한 뒤 ClearRequested로 바꾼다. 검토 요청 자체도 생성 뒤60초 동안만 확정 가능하며 새 heartbeat로 이 기한을 늘리지 않는다.
5. agent는 명령을 받아 다시 inventory를 검사하고 그 결과를 중앙에 전송한다. 검토 digest와 다르면 Reject다. 일치하면 ACK intent를 내구 저장하고 Accept를 보낸다.
6. ACK transaction에서 중앙은 현재 request, scan seq/digest, scan freshness, 검토의60초 기한, 관리자 활성·policy_admin·principal revision을 재검사한다. 그 뒤 Accepted/Clear 또는 Rejected/Quarantined를 원자 기록한다.
7. agent는 중앙 scope 응답의 cluster/namespace UID·이름/source/agent를 로컬 설정과 대조하고 receipt의 request/agent/namespace/digest와 현재 permit을 검증한다. 같은 증거가 여전히 유효할 때만 local quarantine을 해제하고 accepted request ID를 저장한다. 중앙 Accepted만으로 local gate를 즉시 열린 것으로 표시하지 않는다.

ACK 응답을 잃으면 같은 내구 intent로 재시도한다. 기존 receipt는 바뀌지 않지만 현재 permit은 다시 계산한다. 이전 Accepted 이후 관리자 권한이 철회되었다면 재전송 응답에 Accepted 이력이 있어도 permit=false이며 local gate를 열지 않는다. 재활성화나 역할 복원 때 principal revision이 달라진 과거 승인은 되살리지 않는다. 이미 적용된 Clear도 매 poll/신규 Authorize에서 현재 권한과 scan freshness를 재검사한다.

새 문제가 생기거나 불완전 scan을 수신하면 Clear도 Quarantined가 된다. 중앙과 통신하지 못하는 동안 local gate는 닫고 기존 실행의 정지/관측을 계속한다. 중앙 승인 직후 실제 namespace가 바뀌는 시차를 제거하는 물리 fencing/admission은 이번 구현이 아니다.

## API와 CLI

| 경로(`/api/v1`) | 인증·의미 |
|---|---|
| GET /inventory-scopes?project_id=… | member/admin, limit1~200·after_id, agent ID 정렬 live pagination |
| GET /inventory-scopes/{agent} | member/admin, scope·최신 scan·revision/ETag |
| POST /inventory-scopes/{agent} | policy_admin, namespace_uid/reason·멱등 key, 최초 binding. 기존 binding 변경/삭제 미지원 |
| GET /inventory-scopes/{agent}/events | member/admin, after_revision·limit1~200 |
| POST /inventory-scopes/{agent}/reviews | policy_admin, If-Match·scan_digest/reason·멱등 key. stale revision/digest409 |
| POST /agents/{agent}/inventory/scans | agent, 연속 scan/동일 재전송 → ack_seq/scan_digest |
| GET /agents/{agent}/inventory/control | agent, scope·대기 명령·현재 permit. 권한/기한 상실 시 재격리를 commit하므로 단순 cache 조회가 아님 |
| POST /agents/{agent}/inventory/clear-requests/{id}:ack | agent, Accept/Reject·scan seq/digest → 불변 receipt와 현재 control |

agent가 받은 중앙명령에는 request/agent/namespace UID와 검토 digest만 넣는다. 원격 객체 삭제·adopt·임의 shell 명령은 없다. reason은1~256자/공백만 금지다. namespace UID와 source ID는 UUID로 검증한다.

운영 전환은 기존 agent daemon을 정지하고 현재 directory/config를 유지한 채 다음 순서로 진행한다. local 전환부터 gate를 닫기 때문에 중앙 bind가 실패해도 신규 생성을 허용하지 않는다. 실제 명령에서 대문자 값은 조회한 고정 식별자로 대체한다.

```bash
.venv/bin/python -m gpu_platform_agent.main manage-inventory --directory DIR --kubernetes-config CONFIG
.venv/bin/gpuctl --token-file OPERATOR_TOKEN agent inventory-bind AGENT NAMESPACE_UID \
  --reason '이 scope의 중앙 관리 시작' --key BIND_KEY
# 같은 directory/config의 기존 agent run을 재개하여 scan을 전송
.venv/bin/gpuctl --token-file USER_TOKEN agent inventory-list PROJECT
.venv/bin/gpuctl --token-file OPERATOR_TOKEN agent inventory-show AGENT
.venv/bin/gpuctl --token-file OPERATOR_TOKEN agent inventory-review AGENT SCAN_DIGEST \
  --revision REVISION --reason '최신 전체 목록과 문제 해결 확인' --key REVIEW_KEY
.venv/bin/gpuctl --token-file USER_TOKEN agent inventory-events AGENT --limit 50
.venv/bin/python -m gpu_platform_agent.main status --directory DIR --kubernetes-config CONFIG
```

중앙 관리 모드에서는 local `clear-quarantine`이 거절된다. local status는 management, pending scan/decision, last_error, accepted request를 보여준다. 관리 오류가 있으면 `run --once`는2로 끝나지만 수신한 Stop과 refresh는 먼저 처리한다. 모드 해제/identity 재발급/namespace 교체는 자동화하지 않았다. OS 소유자가 journal·credential을 임의 편집하는 행위까지 차단하는 보안 경계는 아니다.

## 장애·한도·호환

| 경계 | 동작 / 검증 기준 |
|---|---|
| 과거 scan·다른 source/namespace | 최신 projection 불변,409 |
| 두 관리자 동시 검토 | CAS에 따라 효과1회, stale 요청409; 감사 실패는 요청/멱등 결과까지 rollback |
| 검토 뒤 목록/권한 변경 | 요청 거절·gate 유지, 기존 실행/회계 불변 |
| 중앙 ACK 유실·로컬 receipt commit 실패 | 내구 intent와 receipt 재생, 이중 적용/과거 승인 부활 없음 |
| scope 제어 API 장애 | 신규 create 금지·진단 기록. 수신한 Stop·관측·spool 전송 계속 |
| 대량 issues | 중앙 DTO≤200개, agent 증거 JSON≤60,000bytes로 줄이면 scan_complete=false. local 원시 목록은 보존; 부정확한 빈 목록으로 해제하지 않음 |
| 과거 데이터 | migration001~019 불변. 기존 scope 자동 등록0. schema019→020 포함 upgrade에서 이전 보고/회계/credential 보존 |

한 poll은 남은 scan 재전송1회+새 scan1회로 제한한다. 해제 요청 처리 때는 새 검증 scan과 ACK가 추가된다. 중앙에는 모든 동일 heartbeat를 append하지 않고 최신 projection과 의미 변화 event를 저장한다. 오래된 event/receipt GC·전체 journal retention·운영 규모 부하/지연 SLO는 남아 있다. namespace 자원은 각 종류 최대1,000개를 읽는 기존 제한을 따른다.

API/worker를 중지하고 schema020 migration을 적용한 뒤 새 agent를 사용한다. old/new writer 혼재와 downgrade는 미지원이다. 과거 보존10DB와 v0.20 실패producer는 이번에 열거나 업그레이드하지 않는다. 원본 SDK·고정 GPU/DDP/체크포인트 프로그램과 dependency/uv.lock도 그대로다.

## 검증·요구 추적·다음 티켓

`tests/test_inventory_control.py`는 scope binding/ACL·scan seq·CAS·권한 철회·검토 만료·동시 검토·감사 rollback·lost ACK·로컬 commit 실패·잘못된 receipt·용량·실제 HTTP/CLI·local 우회 거절·Stop 독립·DDP Credit 불변을 검증한다. Kubernetes는 fixture이며 기한 검사는 임시 DB 시각 증거를 주입한다. [개발 증거](development-evidence.md)에 최종 전체 회귀 결과와 패키지/불변 파일 검사를 기록한다.

| 요구 | 이번 부분 근거 | 남은 수용 조건 |
|---|---|---|
| NFR-01/13/14, AT-16/17 | 내구 scan/ACK·검토 CAS·현재 권한·단절 중 Stop 독립 | 실제 node/API partition·admission/writer fencing |
| FR-07/14/15, UR-02 | scope 조사/해제 전후 GPU2 예약·180,000μC hold·잔액/원장/구간 불변 | 실제 물리 소비 상한·독립 deadline |
| FR-34, AT-13, SA-07 | member/admin/agent API·CLI와 object 범위 검사 | 운영 OIDC·독립 inventory.review 권한 |
| NFR-15, AT-19, SA-05 | bounded lists/body/전송, heartbeat event 폭증 억제 | 합의된 다중 팀 부하·fairness·p95/lag |
| SA-03/04/06 | 모듈·port/UoW·SQLite 내구 intent·schema020 | 운영 HA·restore·혼재 버전 |

원본 요구268행을 유지하며 부분 증거를 전체 수용으로 바꾸지 않는다. 다음 연결 묶음은 **새 CPU 전용 scope에서 중앙 inventory 검토의 실제 여정 검증**이다. 새 임시 중앙 DB와 명시적 GPU0/시간 예산으로 bind→정상 scan→자기 suspended orphan 발견→create 차단→UID-safe 정리→검토/agent ACK→실행/정리·SA 철회를 확인한다. 중앙 검토와 실제 작업 종료·회계/Credit을 별도로 대조한다. 물리 partition 시험을 요청 wrapper 장애 주입으로 대체하지 않는다.

그 다음은 scope/attempt 조사 연결·독립 deadline/fencing 공급자와 운영 권한이다. 일반 학습·자동 선점·mandatory 보고·멀티노드 추론·사용자 제한 kubeconfig/OIDC·배포/운영 복원 gate는 계속 남아 있다.
