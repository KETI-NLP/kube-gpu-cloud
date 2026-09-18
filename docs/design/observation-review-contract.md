# 관측 현재 판정·실행 연결·조사 보존 — v0.59

v0.60 후속: [archive·guarded byte 제거·수집기 호환성](observation-archive-contract.md)을 구현했다. 아래 “원문 삭제 비활성/C-OBS-03b 후속”은 v0.59 이력이다. 현재도 전역 삭제/object GC는 없으며, 검증된 배치만 새 API의 현재 gate를 통과해 hot bytes를 비울 수 있다.

검증: 관련 고유323시험 통과(신규41), 전체2,052개 수집. ruff/format373파일·mypy236소스·6wheel283자료·기존35migration/고정45파일·기존 OpenAPI path/schema 보존을 확인했다. 전체 suite 재실행은 아니다.

2026-09-19, 기반 `9dfa405`. C-OBS-03a를 구현한다. [v0.58 보존 계약](observation-retention-contract.md)의 immutable 원본/receipt와 source 전용 전송을 유지한다. 테스트는 개발 호스트 임시 PostgreSQL·HTTP에서 수행하며 실제 node/클러스터/GPU는 변경하지 않는다.

## 판정과 연결

session decision은 현재 source 등록/epoch, Conflict, 누락 구간/Closed, 미완료 sync, 서버 수신 후 경과 시간 순서로 판정한다. `RecentReceipt`는 중앙 수신의 최근성일 뿐 callback 발생 시점이나 실제 node 생존/현재 boot를 증명하지 않는다. 중복 replay는 수신 시간을 갱신하지 않는다. 실제 node currentness와 allocation generation은 Unknown/null이며 관측 ACK로 실행·반환·과금을 승인하지 않는다.

관리자가 선택한 session/sequence의 보존된 projection 하나를 기존 execution_objects의 Pod UID·cluster UID·namespace·rank 및 tenant/project/attempt와 대조하여 불변 binding을 등록한다. 컨테이너 ID·sandbox·이름은 서명 projection에서 얻는다. 등록된 source allowlist만으로 연결하지 않는다. binding은 운영자 승인 관측 문맥이며 node 배치/boot 또는 GPU allocation의 독립 증거가 아니다. v2 runtime identity에 필요한 generation/allocation_hash는 생성하지 않는다. Synchronize에서만 본 컨테이너는 RecoveredUnproven으로 남는다.

읽을 때 source 철회/회전·session 판정·binding 철회·승인자의 현재 관리자 권한·attempt 종료/epoch와 현재 agent 등록을 다시 확인한다. 과거 binding 및 receipt는 변경하지 않고 current decision을 별도로 반환한다. binding별 event 조회는 정확한 Pod/sandbox/container ID/name을 대조하고 원래 session sequence를 유지하며 per-container sequence를 새로 만들지 않는다.

## 조사·보존 정책

현재 tenant 정책 관리자만 서명 원본을 export하고, 철회/회전된 등록의 유효 envelope를 독립 조사 경로로 보존한다. 철회된 source credential로 업로드할 수 없다. 원래 등록 public key/digest로 검증하고 별도 immutable RetainedUntrusted 저장소/receipt를 사용한다. live session/head를 생성하거나 전진시키지 않는다. 같은 envelope는 같은 조사 receipt이며 다른 내용은 덮어쓰지 않는다. source 전체64MiB 한도에 포함한다. 임의 authority raw는 profile/서명 검증기가 없어 거절하며 별도 후속이다.

source별 정책 revision0 기본: 중앙 수신 최근성60초, 최소 보존30일, hold=false. 관리자는 revision/멱등키/감사로 최근성1..3600초, 보존1..365일, 조사 hold를 설정한다. source 행 잠금으로 ingest/철회/정책/조사 수용을 직렬화한다. hold는 기간 경과와 무관하게 모든 원문을 보호한다. 정책 변경이나 조사 수용은 quota/Credit/원장을 갱신하지 않는다.

GC plan은 현재 등록, 열린 session, Conflict/누락, 보존기한, hold를 현재 DB에서 계산한다. **v0.59는 원문을 삭제하지 않는다.** v0.58 outbox는 ACK 후 중앙 원본/receipt 소실을 rollback으로 격리하므로, tombstone·archive 조회·수집기 버전 협상 없이 삭제를 허용하면 복구 계약을 깨뜨린다. plan의 `retention_elapsed`와 `delete_allowed=false`를 구분하며 `ArchiveProtocolUnavailable`을 명시한다. 기존 SQL immutable trigger를 약화하지 않는다. 실제 GC는 C-OBS-03b에서 archive/tombstone 계약·수집기 호환성·hold 경합·restore 시험을 먼저 구현한다.

## API와 완료 기준

사용자 current project ACL: session decision, binding 목록/일치 event 조회, retention plan. 현재 관리자: binding 생성/철회, 원문 export, 정책/hold 갱신, RetainedUntrusted 등록/조회. 원문·판정 응답은 no-store다. Python client와 gpuctl observation 명령에서 동일 API를 사용한다.

검증: 현재 ACL/관리자 철회·타 tenant/project 차단, TTL 경계/중복 수신시간 불변, 기존 receipt 불변, Gap/Conflict/Closed/reconcile-only, 중앙 Pod/rank 불일치 거절, binding별 sequence와 runtime ID 정확성, 조사 replay/철회 경쟁/rollback/64MiB, hold·기한·GC 거절, 실제 Credit hold/예약 불변, 기존 schema035 데이터 보존·API 명세 호환성을 확인한다. 기존268 요구 중 FR-02/03/05/07/14/15/16/26·NFR-01/03·UR-02의 부분 증거이며 전체 운영 수용으로 올리지 않는다.

## 실제 API·CLI 계약

| API | 권한 | CLI (`gpuctl observation`) |
|---|---|---|
| GET `/api/v1/observation-sessions/{sid}/decision` | 현재 project view | `session decision SID` |
| GET `/api/v1/observation-sessions/{sid}/batches/{sequence}` | 현재 tenant 관리자 | `session export SID SEQUENCE` |
| PUT `/api/v1/observation-sources/{id}/policy` | 관리자, 정책 If-Match·멱등키 | `source policy SOURCE FILE --revision N --key KEY` |
| GET `/api/v1/observation-sources/{id}/retention-plan` | 현재 project view | `source retention-plan SOURCE` |
| POST `/api/v1/observation-sources/{id}/bindings` | 관리자, 멱등키 | `binding create SOURCE FILE --key KEY` |
| POST `/api/v1/observation-sources/{id}/bindings:revoke` | 관리자, 멱등키 | `binding revoke SOURCE BINDING --reason TEXT --key KEY` |
| GET `/api/v1/observation-sessions/{sid}/bindings` | 현재 project view | `binding list SID --after UUID --limit N` |
| GET `/api/v1/observation-sources/{id}/bindings/{binding}/events` | 현재 project view | `binding events SOURCE BINDING --after SEQUENCE --limit N` |
| POST `/api/v1/observation-sources/{id}/retained` | 현재 tenant 관리자, 멱등키 | `source retain SOURCE ENVELOPE_FILE --reason TEXT --key KEY` |
| GET `/api/v1/observation-sources/{id}/retained/{evidence}` | 현재 tenant 관리자 | `source retained SOURCE EVIDENCE` |

Python `ObservationClient`에는 decision/raw/retention_plan/policy/bind/revoke_binding/bindings/events/retain/retained가 추가된다. 기존 source 전송 client와 outbox는 그대로다. export는 stdout JSON이므로 보존 파일 권한은 운영자가 관리한다. 서버는 private key/token을 반환하지 않는다. 등록/서명 projection·receipt만 포함하며 원래 런타임 env/args/secret은 없다.

정책 FILE은 `freshness_seconds`, `retention_days`, `hold`, `reason`을 가진다. binding FILE은 `session_id`, `sequence`, `attempt_id`, `rank`, `container_id`, `reason`이며 container ID는 projection의64자리 hex다. node/boot/namespace/Pod/name을 호출자가 덮어쓸 수 없다. sequence는1..10,000, rank0..1(현재 execution_objects profile), session별 binding256개, binding 목록 최대50개, event 페이지는 최대100개 원래 배치를 스캔한다. 일치하지 않는 배치도 cursor를 전진시키므로 빈 items/다음 cursor가 정상이다. `within_contiguous_head=false`인 배치는 보존됐지만 누락 구간을 넘어선 자료다. 이 API는 v2 할당 세대/효과를 발행하지 않는다.

migration036은 정책·불변 binding·불변 binding 철회·별도 불변 조사 원본의4개 테이블과 조회 index를 추가한다. migration001..035와 기존 observation receipt를 변경하지 않는다. 관리 변경·감사·멱등 결과는 같은 transaction이며 mutation replay도 현재 관리자 권한을 먼저 검사한다. 정책 revision과 source 등록 revision은 별개다.

## 요구 추적과 다음 수용

| 요구 묶음 | 부분 구현과 시험 | 남은 수용 |
|---|---|---|
| FR-02/03/05·NFR-01 | 현재 ACL/승인자·agent 철회, 관리자 서명 원문/조사 경로, 정책 감사·멱등 | 운영 OIDC·독립 investigator 역할 세분화 |
| FR-07/14/15/16·UR-02 | 실제 Credit hold가 있는 상태에서 조사 수용 전후 예약·원장 불변 | 물리 authority에 의한 시간/반환·과금 증거 |
| FR-26·NFR-03 | source 회전·늦은 원본 보존, Gap/최근성/boot Unknown, 원래 sequence·정확한 Pod/rank 문맥 | 실제 node currentness·v2 allocation binding·독립 fence |
| FR-05·NFR-03 | hold/보존기한·삭제 거절과 원본 export, populated035 upgrade | archive/tombstone·운영 백업복구·실제 GC |

C-OBS-03b는 `ArchiveIntent → ArchiveVerified → RawPurged` 상태 및 hash/등록/원본 위치/보존 receipt를 갖는 삭제 기록을 설계하고 구현한다. 서버 원본이 없어도 구형 outbox가 rollback으로 오인하지 않게 버전/기능 협상과 archive GET을 먼저 마련한다. hold와 purge는 같은 source 잠금 아래 최종 재검사하고, archive 쓰기 응답 유실·중앙 DB restore·로컬 snapshot·철회/회전 경합에서 원문을 잃지 않아야 한다. v0.59 DB trigger를 우회하는 임의 DELETE 경로를 만들지 않는다. 실제 authority raw의 지원 profile·검증키/독립 역할과 v2 allocation 증거는 별도 계약 후 추가한다.
