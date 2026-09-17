# v0.22 — agent 장애 격리·재연결·namespace inventory

2026-09-17 / G-02c 일부, T-07·08, AT-16·17·48·54. 이 계약은 고정 CPU/GPU/DDP 실행자의 장애 경계를 다룬다. node partition·물리 fencing·일반 gang scheduler·독립 deadline을 완성한 계약이 아니다. 기존 [실행 목표](execution-contract.md)와 [복구 목표](recovery.md)는 유지한다.

## 명령·시간·반환

`apply_batch`는 검증된 명령의 intent를 SQLite FULL/WAL에 먼저 기록한 뒤 attempt마다 reconcile한다. 같은 poll에 Authorize와 높은 generation Stop이 함께 있으면 Stop tombstone을 먼저 반영하고 Job을 새로 만들지 않는다. 중복 command/effect의 hash와 소유자 검증은 그대로이며, 검증 실패·SQLite 실패·SpoolFull을 성공으로 숨기지 않는다. Direct `apply`/`refresh`는 장애 시험과 도구를 위한 strict 경로이고 daemon의 batch/refresh는 attempt별 관측 실패를 격리한다.

Job GET·POST·Pod relist가 오래 걸리면 현재 시간을 다시 읽어 원래 `start_before_ms`/`deadline_ms`와 비교한다. create를 시도하기 전에 intent가 내구화된다. POST 응답 유실 이후에는 동일 이름 GET만 허용하고 POST를 재시도하지 않는다. Job UID를 처음 확보할 때 시작 허용 시각이 지났으면 `late_create=true`, `StartWindowExpired`를 보존하고 지원하는 deadline 축소를 요청한다. 이미 일찍 생성됐으나 늦게 관측된 Job도 보수적으로 정지 대상으로 삼는다. grant·마감·Credit hold를 연장하지 않는다.

중앙 접속의 URLError·timeout·connection reset은 daemon 종료 대신 local refresh로 이어진다. 이때 신규 생성 gate는 닫는다. 재접속 후 중앙 ACK replay→명령 조회→inventory→intent→reconcile→관측 전송 순이다. 실제 종료 시각과 할당은 runtime 증거만 사용한다. 모호한 create/종료는 release=false이며 중앙의 기존 Unknown/stale·조사·provisional 예약/hold 경로를 유지한다. 로컬 fault code가 별도 중앙 장애 이벤트로 전송되는 것은 아니다.

DDP Service POST를 시도했지만 UID를 얻지 못했으면 취소/시작 창 만료만으로 반환 완료를 만들지 않는다. 동일 Service를 다시 관측해 UID를 회수하고 모든 rank 반환을 확인한 뒤 UID 조건부 정리한다. 이미 보낸 Service POST를 다시 보내지 않는다.

## inventory와 격리

실제 Kubernetes daemon은 매 중앙 poll에서 inventory를 실행한다. library `CpuJournal(..., inventory=True)`도 같은 경로이며, 기본 false는 기존 직접 adapter/fixture 호환이다. 실제 daemon에는 inventory를 끄는 CLI 옵션이 없다.

1. 기존 namespace quarantine을 보존하면서 `scan_complete=false`를 먼저 SQLite에 저장한다.
2. scoped 실행 SA·cluster/namespace/node UID와 node 상태를 확인한다.
3. namespace Job·Pod, DDP의 Service를 label selector 없이 읽는다. 리소스 종류마다 100개×최대10page, 최대1000개로 제한한다. 중간 실패/초과/불완전 목록은 clear로 취급하지 않는다.
4. journal의 내구화된 create 시도·명세·UID 및 Pod controller owner UID와 대조한다. label이나 이름만 일치한다고 채택하지 않는다. 알려진 미반환 Job/Service의 부재도 MissingEvidence다.
5. 미등록 Job·Pod owner·Service, UID/spec 충돌, 반환 후 새 Pod를 발견하면 namespace의 **이 agent 신규 Job/Service 생성**을 차단한다. 기존 작업의 GET/종료 요청/반환 관측은 계속한다.

이 격리는 Kubernetes taint, NetworkPolicy, 다른 agent, 관리자 또는 scheduler의 물리 재배치를 제어하지 않는다. namespace 내 다른 controller/standalone Pod를 허용하는 공유 배치용 inventory가 아니며 전용 개발 namespace가 전제다. CPU/GPU profile은 Service를 소유하지 않으므로 Service inventory는 DDP에 한정한다. 서로 다른 종류의 목록은 원자 snapshot이 아니며, API list 이후 무기한 지연된 요청을 차단하는 admission fencing도 아니다. 모호한 대조는 보수적 격리로 처리한다.

실패 정보는 local meta의 attempt별 고정 code(`EvidenceConflict`, `KubernetesUnavailable`, `TransportUnavailable`)로 저장한다. exception 문자열/토큰/원격 response body는 저장하지 않는다. 재관측 성공 시 code를 해제한다. 하나의 오류로 다른 attempt의 refresh를 중단하지 않는다. 스토리지 오류와 spool 용량 문제는 여전히 전체 agent의 명시적 실패다. 오류 격리가 임의 오류를 무시하는 것은 아니다.

## API·데이터·운영 CLI

공개 REST/OpenAPI, command/observation wire schema, 중앙 PostgreSQL schema018은 바꾸지 않는다. 변경은 agent local SQLite meta의 `scope_inventory`, `fault:<attempt>` 및 execution JSON의 `late_create`다. 기존 journal table을 파괴·재초기화하지 않는다. 과거 migration001~018, embedded workload 프로그램, SDK 및 template v1~v5의 생성 명세는 보존한다.

```bash
# 같은 journal의 daemon을 정지한 후 single-writer lock을 획득해 사용한다.
python -m gpu_platform_agent.main inventory --directory "$AGENT_DIR" --kubernetes-config "$CONFIG"
python -m gpu_platform_agent.main status --directory "$AGENT_DIR" --kubernetes-config "$CONFIG"
python -m gpu_platform_agent.main clear-quarantine --directory "$AGENT_DIR" --kubernetes-config "$CONFIG" \
  --inventory-digest "$REVIEWED_DIGEST" --reason '소유자가 문제 객체를 해결했고 새 목록을 검토함'
```

`status`는 원격 접근 없이 마지막 inventory·digest·fault code를 보여준다. 조사 중인 문제 객체가 사라져도 quarantine은 자동 해제하지 않는다. `clear-quarantine`는 검토한 local snapshot digest가 현재와 같아야 하며, 새 전체 목록에 문제가 없어야 한다. 이유는 필수·최대256자다. 이 명령은 원격 객체를 삭제/채택하거나 미확정 할당 구간·회계 원장을 닫지 않는다. local journal을 쓸 수 있는 OS 운영자 경로이며 OIDC/중앙 delegated review API로 표현하지 않는다. 중간 relist 실패는 신규 생성 gate를 닫은 채 남긴다.

## 상태와 회계 경계

| 상황 | 로컬 상태/효과 | 중앙 자원·Credit |
|---|---|---|
| 정상 전체 목록 | Complete, quarantine=false | 기존 admission/hold 규칙 |
| 목록 실패·중앙 단절 | scan_complete=false, 신규 생성 차단 | 기존 예약·hold 보존; 새 grant를 로컬 생성하지 않음 |
| orphan/UID/spec/missing | Complete, quarantine=true; 생성 차단 | 임의 정산/반환 없음 |
| 객체 외부 해결 | 다음 scan 문제0이어도 latch 유지 | 종료 증거 없는 할당은 계속 미확정 |
| digest 일치+문제0 새 scan+검토 | gate 해제 | 새 실행에는 기존 grant/정책 검증이 별도로 필요 |
| POST 유실→404 | GET 재관측; 추가 POST0 | release=false, 예약/hold 보존 |
| 늦은 동일 UID 재발견 | 원래 deadline 유지, stop 요청 | 실제 terminal 전까지 반환하지 않음 |
| 모든 기존 rank terminal | 검증된 endtime·한 번 반환 | 기존 원장 멱등 정산; 별도 orphan latch는 유지 |

## 검증과 남은 티켓

[장애 시험](../../tests/test_failure_boundaries.py)은 느린 GET/POST/Pod relist, 만료 전 create 차단, POST 유실→부재→재시작→재발견, 취소/중복 batch, 오류 격리와 spool 실패, 중앙 timeout/reset, orphan latch·재검토, 부분/초과 목록, UID/spec/missing/늦은 Pod, DDP Service 유실, 중앙 Credit/예약 보존을 검사한다. [실제 시험 도구](../../scripts/validate_failure_boundaries_live.py)는 새 전용 namespace에서만 GPU0 CPU Job2개·suspended orphan1개로 agent 요청 경계의 장애를 주입한다. 중앙 DB/실제 Credit 계상/물리 network partition 시험으로 주장하지 않는다. 최종 결과는 [개발 증거](development-evidence.md)에 기록한다.

| 후속 티켓 | 구현·검증 기준 |
|---|---|
| G-02c 운영 fencing | admission 시 writer/generation/grant 재검사, 늦은 commit/독립 writer/실제 node/API partition 시험; 증명 전 offline_deadline=false |
| G-02c inventory 운영화 | 중앙 investigation 연결·승인된 scope 해제 API·pool quarantine·전체 owner graph/리소스/규모 제한; 다른 actor 생성 차단 범위 실측 |
| G-03e collector retirement | Complete와 만료/격리 구분, backlog/ACK 보존, 만료 producer의 credential 폐기·GC/replay; 과거 v0.20 미완료5행 유지 |
| 운영 내구·부하 | bounded cursor inventory·journal/spool 물리 용량, 회수/retention, 백업 복원·다중 replica·장기 단절과 timer starvation 측정 |

요구 연결은 AT-16·17·48·54, NFR-03, UR-02의 부분 증거다. 원본268행 수용 조건을 축소하지 않고, 자동 시험 개수를 전체 제품 완료율로 환산하지 않는다.
