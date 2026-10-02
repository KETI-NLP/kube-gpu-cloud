# 관측 archive·삭제 기록·수집기 호환성 — v0.60

2026-10-02 후속 [v0.248 영속 archive 설치 준비](release-pilot-archive-storage-v0248.md)는 기존 filesystem/중앙 계약을
재사용하는 단일 API의 전용 PVC·private 설치 CAS와 marker 유실 거절을 구현한다. 현재 실제 owner/custody/readback은
미수용이며 아래 local profile 결과를 운영 수용으로 표시하지 않는다. 원문 purge/삭제 계약을 확대하지 않는다.

검증: 관련 고유335시험의 최종 결과 통과(신규48), 전체2,100개 수집. 초기 migration 개수 검사2실패는 수정 후 두 경로 재검증으로 대체했다. ruff/format381파일·mypy241소스·6wheel289자료·기존36migration/고정45파일·기존 OpenAPI 계약 보존을 확인했다. 전체 suite 재실행은 아니다.

2026-09-19, 기반 `4ce6276`. [C-OBS-03b](observation-review-contract.md)의 제한된 local archive profile을 구현한다. 개발 호스트의 임시 PostgreSQL·전용 파일·실제 loopback HTTP에서 검증하며 test_cluster·GPU·과거 보존DB23개는 변경하지 않는다.

## 저장·전이·권한

`ArchiveIntent → ArchiveVerified → RawPurged`를 별도 불변 테이블3개로 기록한다. Intent는 기존 session/sequence·object SHA256·byte 수·hot byte 수·store UUID를 고정한다. bundle은 canonical JSON의 schema/원래 registration/서명 envelope/sanitised projection raw/불변 receipt다. 검증은 archive의 실제 bytes를 다시 읽어 길이/hash·원래 public key 서명·등록·session/sequence·batch hash·receipt 전체를 대조한다. 원문 wire가 새로 생기는 것은 아니며 관측 profile의 false authority 한도는 그대로다.

관리자만 intent/verify/purge를 호출한다. 현재 tenant 관리자 권한과 source 소유권, 멱등키·감사 기록을 같은 transaction으로 처리한다. source 행 잠금은 ingest/철회·정책/hold·조사 수용·purge를 직렬화한다. PostgreSQL 안에서 file I/O를 수행하는 이 구현은 최대128KiB의 local object만 지원한다. 원격 storage adapter는 느린 I/O를 잠금 밖으로 옮기는 별도 상태/lease 계약이 필요하다.

검증 완료 후에도 purge 직전에 보관본을 **다시 읽는다**. source 철회, 모든 source session의 Closed·연속 head·Conflict 없음, 마지막 session/조사 수신 이후 보존기간 경과, hold=false, 현재 정책 revision 일치가 모두 필요하다. 현재 등록은 그대로 유지하면서 영수증 내용만 바꾸거나 오래된 검증 결과만으로 삭제할 수 없다.

purge는 batch의 raw/envelope 두 BYTEA만 NULL로 만들고 session/head·배치 hash·원래 receipt·등록·binding을 남긴다. tombstone과 byte 제거·감사·멱등 결과는 한 DB commit이다. source `retained_bytes`는 archive까지 포함하는 보수적 논리 보존량으로 유지하며 quota/Credit/예약/원장을 변경하지 않는다. 실제 PostgreSQL 파일 공간 회수 시점은 vacuum/저장소 동작에 따르며 즉각적인 디스크 여유 증가로 보고하지 않는다.

migration037은 과거001..036 파일을 변경하지 않는다. 기존 batch 불변 trigger를 **정확히 이 전이만 허용하는 guard**로 교체한다. guard는 source/hold/기한/미완결 상태와 원래 byte 수·현재 source/policy revision의 검증/tombstone을 재검사한다. 행 DELETE, hash/receipt/identity 변경, 두 원문 중 하나만 비우기, NULL 이후 재기입은 거절한다. archive intent/검증/삭제 기록과 다른 기존 증거는 UPDATE/DELETE 금지다. 이는 DB 일관성 규칙이며 DB owner에 의한 trigger 제거까지 방어한다는 뜻은 아니다.

## 보관 adapter와 설정

`ObservationArchiveStore` port의 put/get/store_id를 `LocalObservationArchive`가 구현한다. 명시한 owner-private0700 root·0600 파일만 사용하며 symlink·비정규 파일·과대 파일·잘못된 digest를 거절한다. 임시 파일 fsync→덮어쓰지 않는 atomic link→directory fsync→독립 read-back으로 완료한다. 같은 object hash 재시도는 파일을 덮어쓰지 않는다. crash 뒤 남은 object는 보존하며 이번 버전에 orphan/object 삭제 API는 없다.

서버 설정에 다음 항목을 **명시할 때만** 활성화한다. 실제 경로와 store UUID는 운영자가 배정한다.

```json
{
  "observation_archive": {
    "root": "/absolute/private/observation-archive",
    "store_id": "11111111-1111-4111-8111-111111111111"
  }
}
```

store ID marker가 다른 경로/저장소는 거절한다. 설정이 없으면 archive 변경은503이고 source protocol의 enabled=false다. 이번 개발에서 운영 설정 파일에 이 항목을 추가하거나 실제 보존DB를 migrate하지 않았다. 이 adapter는 개발용 local filesystem 보존이며 다중 API host 공유 storage·원격 object lock·독립 디스크 장애/HA/운영 백업 검증은 아니다.

## API·CLI·보관본 조회

| 경로 | 권한·동작 |
|---|---|
| POST `/api/v1/observation-sessions/{sid}/archive/{seq}:intent` | 관리자·Idempotency-Key, 보관 의도 고정 |
| POST `.../{seq}:verify` | 관리자·Idempotency-Key, 쓰기 및 실제 read-back |
| POST `.../{seq}:purge` | 관리자·Idempotency-Key·정책 If-Match, 현재 gate 재검사 후 hot bytes 제거 |
| GET `/api/v1/observation-sessions/{sid}/archive/{seq}` | 현재 project view, 불변 기록에 따른 저장 상태 |
| GET `.../{seq}/plan` | 현재 project view, 현재 보관본/정책과 purge_allowed·blockers |
| GET `/internal/v1/observation-archive-protocol` | 현재 source 전용 token, protocol/enabled/receipt 호환성·local_gc=false |
| GET `/internal/v1/observation-sessions/{sid}/archive/{seq}` | 같은 source/current epoch, descriptor와 실제로 검증한 bundle |

사용자 `ObservationClient.archive_status/archive_plan/archive_change`와 `gpuctl observation archive show|plan SID SEQ`, `archive change SID SEQ intent|verify|purge --reason TEXT --key KEY [--policy-revision N]`를 제공한다. purge의 revision은 source 등록 revision이 아니라 보존 정책 revision이다. operation replay는 과거 성공 응답이며 현재 store 건전성은 새 plan/export로 확인한다.

기존 관리자 batch export와 binding event 조회는 hot bytes가 없으면 지정된 archive에서 원문을 검증하여 읽는다. 기존 사용자/source receipt 조회 결과는 byte 위치와 무관하게 동일하다. 누락/손상/store ID 불일치는503이며404/빈 원문/새 receipt를 만들지 않는다. 철회된 source token은 계속401이다. archive가 있다고 이전 권한을 회복하지 않는다. 전역 retention-plan의 delete_allowed=false는 범용 삭제가 여전히 비활성이라는 뜻이며 새 **배치별 archive plan**만 좁은 byte 제거 가능성을 제공한다.

## 수집기·실패 복구

`ObservationOutbox.flush(..., verify_archives=True)` 및 agent CLI `--verify-archives`는 protocol `observation-archive-v1`·enabled=true·receipt_contract=unchanged-v1·local_gc=false를 먼저 대조한다. 보관된 bundle을 local 원문/서명/등록/receipt/hash와 비교하고 archive/store ID·object hash/길이·단조 상태를 SQLite 불변 witness로 보존한다. witness가 있으면 다음 flush에서도 확인이 필수이며 feature가 없는 서버로 조용히 낮추지 않는다. 구형 수집기의 기본 receipt 조회/재시작 흐름은 그대로이며 local 원문/ACK는 자동 삭제하지 않는다.

| 실패 | 결과 |
|---|---|
| 파일 쓰기 성공 후 응답 유실 | DB는 Intent, 동일 hash put/read-back으로 재개; 기존 파일 덮어쓰기0 |
| 검증 DB commit 실패 | 원문은 hot에 남고 file은 보존; 재시도로 검증 기록 생성 |
| purge DB commit 실패 | tombstone·BYTEA 제거·감사 모두 rollback |
| 검증 이후 파일 손상/누락 | purge 거절, hot bytes 보존 |
| purge 후 보관본 소실 | export/event 조회503; 불변 receipt는 남음, backup 복원 후 읽기 재개 |
| hold와 purge 경합 | 같은 source 잠금/정책 revision으로 순서 결정; hold가 먼저면 제거 불가 |
| 중앙 DB가 과거 ArchiveIntent로 restore | local witness가 역행을 감지하고 격리, receipt가 같아도 재업로드하지 않음 |
| purged DB와 동일 store 복원 | 원문 export와 receipt 유지; 실제 pg_dump/pg_restore 시험 |
| source 철회/회전 | 기존 token 거절 유지; 관리자는 원래 등록의 보관본을 조사 가능 |

archive 기록도 DB backup에 포함하고 object/store ID를 함께 복구해야 한다. 파일만으로 중앙 권한·receipt를 새로 생성하지 않는다. 복원 DB의 schema migration을 먼저 적용하고 모든 API writer/reader를 archive 지원 버전으로 맞춘 후 purge를 사용해야 한다. **구형 서버 binary와의 혼합 배포/다운그레이드는 지원하지 않는다.** 구형 수집기 receipt 호환성과 구분한다.

## 범위·요구 추적·다음 구현

이번 대상은 원래 `observation_batches`의 sanitised projection/envelope다. Conflict 대체 원문과 RetainedUntrusted 원문은 삭제하지 않는다. source의 미해결 Conflict/Gap은 purge를 차단한다. 임의 authority raw·v2 allocation identity/runtime generation·node currentness·물리 반환/과금 증거는 여전히 별도다.

FR-02/03/05·NFR-01: 현재 관리자/tenant/project와 서명·원문 무결성·감사. FR-07/14/15/16·UR-02: 실제 Credit hold 중 원장/예약 불변. FR-26·NFR-03: 응답 유실/commit rollback/DB restore/수집기 역행 감지. 원본268 요구와 전체 운영 수용 판정은 유지한다.

다음 C-OBS-03c는 Conflict/RetainedUntrusted의 보관 범위와 독립 백업/복구·다중 API host archive 운영 계약이다. 별도 archive retention/조사 hold·만료 정책을 정한 뒤 object/local outbox GC를 검토한다. 실제 authority·node 단절 recovery·terminal 로그·GPU 추론/OIDC/HA·운영 ETA 수용도 남아 있다. 현재 local 성공을 독립 저장소 장애 내성으로 확대하지 않는다.
