# v0.23 — 수집기 만료·격리·credential 회수·보존 계약

2026-09-18. G-03e를 중앙 PostgreSQL, 로컬 SQLite, API/CLI, 복구·업그레이드 시험까지 연결한다. [Pod 보고 계약](pod-reporting-contract.md)의 완료 후 철회를 확장한다. 이번 검증은 임시 DB·fixture Pod 로그·실제 로컬 HTTP/CLI이며 실제 GPU 실행이나 node partition 시험은 아니다.

## 모듈과 상태 모델

중앙 `report_retirement.py`는 보고자 소유권·만료·연속 저장 증거·불변 receipt를 담당한다. agent `collector_lifecycle.py`는 로컬 intent, receipt 대조, spool ACK, credential 제거, 파일 GC를 담당한다. 기존 Collector가 이를 호출하며 SDK wire와 학습 프로그램은 그대로 유지한다. 일반 SDK/local-spool producer의 retirement는 이번 범위 밖이다. 고정 Pod template v2/v4/v5만 지원한다.

| 축 | 상태와 의미 |
|---|---|
| 로컬 lifecycle | Active → Retiring → Retired → Purging → Purged |
| retirement 결과 | Complete: 중앙 모든 예상 보고와 수집 완료 확인. Expired: 중앙 기준 원래 만료 시각 경과. Quarantined: 소유 agent가 이유와 함께 추가 수집·전송을 중단 |
| 실행 상태 | 별도 workload/attempt 상태. 보고자 retirement로 실행 종료·반환을 추론하지 않음 |
| backlog | 중앙 hash가 확인된 연속 prefix만 ACK. 미확인 보고는 Expired/Quarantined 이후에도 보존 |

Retiring 전에 요청을 SQLite에 내구 기록하고 수집을 동결한다. 같은 요청의 재시도는 같은 receipt를 받으며 결과/이유 변경은 거절한다. 중앙 확정 뒤 로컬 spool ACK를 먼저 기록하고 registry의 token을 NULL로 바꾼다. 이 두 로컬 commit 사이의 crash는 원래 요청과 receipt로 복구한다. Retired/GC 이후에도 identity·intent·receipt·watermark를 남긴다. 이는 논리적 credential 제거이며 저장 장치의 포렌식 삭제는 아니다.

Expired/Quarantined는 complete=false다. rank retirement를 progress 응답에 노출하며 ETA는 null/`collector-retired`다. Complete의 정상 credential 회수와 구분한다. 과거 미완료 producer를 자동으로 Complete로 바꾸지 않는다.

## 데이터와 원자성

migration019는 `control.report_retirements`만 추가한다. producer FK/PK, state, 원본 request JSON, SHA256 request_hash, receipt JSON, created_at을 저장하고 UPDATE/DELETE를 trigger로 거절한다. agent 신원은 기존 producer 소유권으로 연결된다. 이유와 요청은 이 불변 기록에서 감사할 수 있으며 별도의 중앙 audit_events 이벤트는 만들지 않는다. 001~018 migration과 기존 데이터는 수정하지 않는다.

retirement는 현재 agent credential·활성 상태를 검사하고 agent/producer 잠금을 취한다. 보고 저장·collection 변경·철회와 직렬화하며 revocation과 receipt를 같은 transaction으로 commit한다. 중간 실패 시 둘 다 rollback한다. 중앙 seq는 1부터 연속이어야 하고 local ACK ≤ 중앙 저장 head ≤ local head여야 한다. 미확인 seq 목록은 local ACK+1부터 head까지 정확히 일치해야 한다. 중앙에 이미 저장된 pending 보고의 body hash가 다르면 거절한다.

Pydantic 전송에서 UTC `+00:00`/`Z` 및 소수 초 표기가 바뀔 수 있다. retirement hash 계산에만 observed_at을 중앙 JSON 형식으로 정규화한다. 실제 spool의 raw body, SDK와 embedded 프로그램 bytes는 변경하지 않는다. 고정 profile의 최대 보고 수는 v2=4, v4/v5≤7이다.

SQLite는 lifecycle, retirement_request/receipt, retired_ms, spool_digest 열을 열별로 추가한다. 일부 ALTER 뒤 중단돼도 다시 시작할 수 있다. 기존 identity/token/seq/ACK/complete를 유지하며 열 추가만으로 과거 행을 retirement 처리하지 않는다. 새 서버 schema019로 전환 후 새 collector를 사용한다. API/worker 중지 후 DB migration을 적용하며 mixed-version 운영/다운그레이드는 지원하지 않는다. 과거 보존 DB에는 자동 적용하지 않는다.

## API·권한·멱등성

| API | 계약 |
|---|---|
| GET `/api/v1/agents/{agent}/report-producers/{producer}` | 원래 expires_at, 중앙 expired 판정, 기존 retirement receipt |
| POST `/api/v1/agents/{agent}/report-producers/{producer}:retire` | state, reason, collected_seq, acknowledged_seq, pending[{seq,body_hash}] → 불변 receipt |
| POST `/api/v1/agents/{agent}/report-producers:retire-expired` | 원래 producer 등록 payload + Expired retirement. 중앙에서 이미 만료된 원래 grant만 허용하며 만료 producer·revocation·receipt를 원자 기록 |

receipt는 producer_id/state/revoked/request_digest/collected_seq/confirmed_seq/retained_count/retired_at이다. 동일 request digest 재전송은 같은 응답, 다른 요청은409다. 조기 Expired·불완전 Complete·ACK 위조·hash/seq 충돌도409다. 사용자/report token은401, 다른 유효 agent는404, 비활성 agent는401이다. 이유는 공백만 허용하지 않는1~256자이며 pending은 최대7개다.

등록 ACK 유실 뒤 재시도는 기존 expires_at을 돌려주며 기한을 늘리지 않는다. 등록 전에 기한이 지났다면 expired 전용 route로 이미 만료·철회된 역사만 저장한다. 살아 있는 보고 credential을 만들거나 grant를 연장하지 않는다. 네트워크 오류를 만료로 추정하지 않는다. 중앙 시각을 확인할 수 없으면 token/backlog/intent를 보존하고 재시도한다.

로컬 intent 없이 중앙에 다른 retirement가 있는 경우 자동 채택하지 않는다. daemon과 관리 CLI는 같은 single-writer lock을 사용한다. 로컬 OS 파일 권한과 agent credential에 의존하며 운영 OIDC/위임/전용 collector SA는 후속이다.

## 장애 복구·용량·GC

| 경계 | 처리 |
|---|---|
| Kubernetes API/로그 실패 | 수집 오류를 기록하고 기존 spool 전달·중앙 만료/retirement는 독립 진행 |
| 중앙 report/등록/retirement commit 후 ACK 유실 | 원래 seq/hash/등록 pin/request 재전송; 효과1회, 기존 expiry 보존 |
| 중앙 retirement transaction 실패 | revocation과 receipt 모두 rollback, 로컬 token/backlog 보존 |
| spool ACK 이후 registry commit 실패 | 고정 intent로 receipt 재조회·남은 spool 대조 후 registry commit |
| 늦은 보고/collection | revocation 뒤 ingest 거절, retirement 뒤 새 collection 변경 거절. 동일/이전 ACK는 무변경 재생하되 불완전 retirement를 Complete로 인정하지 않음 |
| 저장 압박 | 신규 producer를 거절해도 기존 producer의 retirement는 진행. Active/Retiring 최대100개, 논리 디렉토리 상한32MiB |
| GC unlink 전/후 crash | Purging intent+spool hash를 먼저 저장. 동일 파일만 unlink하고 directory fsync 후 Purged. 재시작 반복 가능 |

GC는 수동 CLI로만 실행한다. 중앙 receipt 확인·local token 제거·로컬 retirement 시각부터 최소24시간·미확인 pending=0·head/ACK 일치가 필수다. 시간 기준은 개발 호스트 wall clock이며 clock jump에 대한 운영 보장은 없다. 파일 교체·symlink·watermark 변경은 거절한다. Purged 뒤 같은 위치에 파일이 생겨도 자동 삭제하지 않는다. 미확인 backlog는 기간이 지나도 지우지 않는다. 중앙 보고/retirement 역사와 로컬 registry tombstone은 삭제하지 않는다.

32MiB는 신규 수집 억제를 위한 논리 예산이며 SQLite overhead나 retirement 기록을 포함한 엄격한 디스크 hard quota가 아니다. 오래된 tombstone 누적·전체 status의 크기·중앙 역사 retention/pagination·운영 부하는 후속이다. 불확실한 자료 삭제로 공간을 확보하지 않는다.

## API/CLI 사용

같은 journal의 daemon을 정지한 뒤 수행한다. `DIR`는 기존 agent directory, `CONFIG`는 그 실행 config, `PRODUCER`는 status에서 확인한 UUID다. `status`, `prepare-retirement`, `gc`는 Kubernetes 통신/agent token을 사용하지 않지만 기존 config는 읽는다.

```bash
.venv/bin/gpu-platform-pod-reports --directory DIR --kubernetes-config CONFIG --action status
.venv/bin/gpu-platform-pod-reports --directory DIR --kubernetes-config CONFIG \
  --action prepare-retirement --producer PRODUCER --retire-state Quarantined \
  --reason '운영 조사 중 추가 보고 중단' > retirement.json
.venv/bin/gpuctl --token-file DIR/agent.token agent report-producer-show AGENT PRODUCER
.venv/bin/gpuctl --token-file DIR/agent.token agent report-producer-retire AGENT PRODUCER retirement.json
.venv/bin/gpu-platform-pod-reports --directory DIR --kubernetes-config CONFIG \
  --action retire --producer PRODUCER --retire-state Quarantined \
  --reason '운영 조사 중 추가 보고 중단'
# 최소24시간 경과 및 pending=0인 경우만
.venv/bin/gpu-platform-pod-reports --directory DIR --kubernetes-config CONFIG --action gc --producer PRODUCER
```

`prepare-retirement`는 미리보기만 하는 명령이 아니다. 내구 intent를 기록하며 다음 daemon cycle도 이를 중앙에 commit한다. client의 중앙 retire만 실행해도 로컬 token이 즉시 지워지지는 않는다. 마지막 local retire 또는 daemon이 같은 receipt를 대조해 마무리한다. 일반적인 수동 격리는 local `--action retire` 한 번으로 연결 가능하다. 등록하지 못한 만료 producer는 daemon이 expired 전용 경로로 처리한다.

## 요구 추적과 검증 기준

| 요구 | 이번 부분 증거 | 남은 조건 |
|---|---|---|
| FR-30/31/32/34, AT-07/13 | 만료/격리 상태·ETA null·실제 로컬 HTTP/CLI 조회·관리 | mandatory 보고·범용 SDK·양수 ETA 오차 |
| NFR-01/13/14, AT-16/17 | 8동시 retirement, ACK 유실·rollback·재시작·늦은 보고/collection·업그레이드 | 실제 cluster partition·운영 DB/스토리지 장애 |
| NFR-15, AT-19 | bounded pending/active producer·신규 저장 억제 중 기존 retirement 진행 | 합의된 운영 부하·팀별 fairness·취소 지연 SLO |
| FR-07/14/15, UR-02 | Running GPU2 예약과180,000μC hold·잔액·원장·usage 불변 | 실제 물리 소비 제한·독립 deadline |
| SA-03/04/06 | 모듈 분리·로컬 내구 intent/receipt·schema019·기존001~018/SDK bytes 보존 | 운영 PVC/HA·혼재 버전 |

자동 검사는 `tests/test_collector_retirement.py`와 기존 Pod/checkpoint/progress/upgrade 회귀다. fixture 로그를 실제 학습 보고로, 주입한 만료/24시간 경과를 실제 장시간 관측으로 표현하지 않는다. 전체 결과는 [개발 증거](development-evidence.md)에 기록한다. 원본 요구268행은 보존하며 위 부분 증거로 전체 행을 완료 처리하지 않는다.

## 다음 구현 티켓

G-03e의 고정 Pod 경로는 구현했다. 다음 묶음은 **G-02c 중앙 inventory 조사 연동**이다. local scope/scan digest·문제 목록을 중앙 investigation과 연결하고 scope 격리 상태·현재 권한·감사·검토 revision CAS·해제 명령 ACK를 한 흐름으로 만든다. local clear와 중앙 승인의 권한 차이, 과거 Unknown/hold 보존, 변경된 scan/권한 철회/중복·역순 명령의 해제 거절을 우선 검증한다. 물리 fencing/독립 deadline 없이 중앙 승인만으로 자원 반환을 확정하지 않는다. 실제 후속 시험은 새 scope와 예산을 사용하고 과거10DB 및 v0.20 미완료 producer5개를 열거나 정리하지 않는다.

후속 G-02c 구현 전 확정할 구조는 다음과 같다. 기존 investigation은 attempt당 하나이며 Recovered는 검증된 자원 반환을 뜻한다. orphan은 attempt가 없을 수 있으므로 이 테이블에 가짜 attempt를 만들지 않는다. tenant/project/agent/cluster·namespace UID에 묶인 별도 scope 사건을 만들고, 확인된 attempt 사건만 선택적으로 연결한다. scope 해제는 신규 create gate 변경이며 기존 attempt 사건의 Recovered·회계 정산과 독립이다.

첫 구현 검증 기준:

1. 현재 agent 신원과 중앙 scope binding으로만 inventory를 수신한다. 다른 namespace/agent/tenant 보고와 과거 scan replay가 최신 상태를 덮지 못한다. 누락/불완전 scan은 정상으로 해석하지 않는다.
2. 요청자가 검토한 scope revision·scan digest·이유를 원자 감사한다. 현재 권한을 멱등 응답 전에도 재검사하며 stale revision/digest는409다. attempt 조사에 대한 기존 review API는 scope 해제 권한으로 확대하지 않는다.
3. 중앙 승인과 agent 적용을 분리한다. 승인 뒤 새 문제가 발견되거나 재연결 시 scope가 바뀌면 agent는 해제를 거절한다. 같은 명령 재전달은 같은 결과이며 ACK 유실/재시작에도 새 create가 이중 허용되지 않는다.
4. agent local 해제와 중앙 승인 모드의 전환 규칙을 명시하고 중앙 관리 모드에서 local CLI 우회가 없도록 한다. 전환 전 v0.22 scope는 명시적으로 legacy 상태로 남긴다.
5. scope 격리/해제 모든 경로에서 기존 Stop·관측은 계속하고 Unknown/예약/hold/원장은 불변이다. 독립 회수 증거 경로를 거치지 않고 release하지 않는다.

이 항목들은 다음 티켓의 설계/검증 기준이며 v0.23 구현 완료 주장에 포함하지 않는다. 다음 schema는020부터 사용한다.
