# 서명 관측 원본·세션·중앙 receipt·내구 outbox — v0.58

v0.60 후속: [archive 계약](observation-archive-contract.md)에 verified archive 기반 hot bytes 제거·투명 조회·수집기 witness를 추가했다. 불변 receipt와 local 원문/ACK는 유지한다. 아래 v0.58의 GC 미구현 표시는 당시 이력이다.

v0.59 후속: [현재 판정·실행 문맥·독립 조사 보존](observation-review-contract.md)을 추가했다. 아래 C-OBS-03 미구현 표기는 v0.58 당시 이력이다. 실제 원문 삭제·authority raw/할당 identity 연결은 계속 후속이며 기존 ACK/outbox 계약은 유지한다.

검증 결과: 관련 고유299시험 통과(신규44), 전체2,011개 수집. 기존 OpenAPI path/schema 정의와 고정45파일을 보존했다. [검증 JSON](../evidence/observation-retention-2026-09-19.json)에 재검증·패키징·초기 실패 이력을 기록한다.

2026-09-19 KST, 기반 `f6cc091`. [M-04 설계](observation-ingest-contract.md)의 C-OBS-01/02를 구현한다. **실제 node authority/NRI 배포·물리 반환·회계 승인 기능은 아니다.** 기존 NRI socket/codec, v1/v2 allocation 모델, 고정45파일은 유지한다. 이번에는 테스트 클러스터/GPU/기존23DB를 변경하지 않고 임시 PostgreSQL과 모의 NRI peer·실제 loopback HTTP로 검증한다.

## 등록과 권한

기존 `SourceRegistration`의 source ID/epoch/revision, node UID/boot, Ed25519 public key, build/authority digest·GPU device 범위를 재사용한다. 승인된 Pod UID 목록(최대64)과 고정 runtime name/version을 더한 binding 전체를 registration_digest로 고정한다. 현재 등록의 capability는 `nri-observation-v2/runtime_events`만 허용한다. allocation/fence/release/accounting capability를 추가할 수 없다. Pod allowlist는 관리자가 배정하는 조사 범위다. 실제 workload/할당과의 독립 대조는 C-OBS-03이며 이 목록만으로 사용량 증거를 만들지 않는다.

정책 관리자만 등록/회전/철회할 수 있고 tenant/project·현재 관리자 권한·If-Match·멱등키를 검사한다. 회전은 새 epoch/key/별도 token을 요구한다. source ID의 project/tenant 소유권은 바뀌지 않는다. source credential은 SHA256만 저장하며 사용자/agent credential과 중복 등록할 수 없다. 등록 변경·감사·멱등 결과는 한 transaction이다. source의 현재 행 잠금은 ingest와 철회를 직렬화한다. 새 source 이름/credential 등록은 별도 advisory lock으로 tenant 간 충돌까지 직렬화한다.

source 전용 인증은 사용자 인증에 fallback하지 않는다. 철회되거나 회전된 token으로 upload/receipt를 계속 읽을 수 없다. 일반 사용자는 현재 project ACL에 따른 session/receipt 요약만 조회하며 다른 tenant/project의 정보를 볼 수 없다. 원문 export와 철회 후 독립 조사자에 의한 RetainedUntrusted 수용은 C-OBS-03으로 남긴다.

## 데이터와 상태

migration035는 기존 테이블을 변경하지 않고 `observation_sources`, `observation_registrations`, `observation_sessions`, `observation_batches`, `observation_conflicts`를 추가한다. 등록 이력·배치·충돌은 UPDATE/DELETE를 DB trigger로 거절한다. source별 누적 원본64MiB/최대256session, sequence1..10,000, envelope32KiB를 제한한다. quota/Credit/ledger 테이블을 갱신하지 않는다.

원본은 **canonical sanitised projection 본문 bytes와 서명 envelope bytes**다. NRI protobuf 원문이 아니며 `wire_preserved=false`를 강제한다. env/args/annotation/status message/임의 metadata를 허용하지 않는다. projection은 kind별 정확한 필드·정수/UUID/hash·Pod allowlist·sandbox 관계를 검증한다. Ed25519 domain은 `gpu-platform:observation-projection:v1\0`이며 기존 release evidence와 다르다. 모든 batch/receipt의 execution_enabled/accounting_eligible는 false다.

| 사건 | 저장·상태·ACK |
|---|---|
| 순서가 맞는 Configure→Synchronize→callback | immutable receipt와 contiguous head를 원자 저장, Accepted |
| 역순 배치 | 원본·Gap receipt 보존, 빠진 순서를 만들지 않고 head 유지 |
| 앞 구간 도착 | 보존된 후속 raw/hash 연결과 kind 순서를 확인해 head 전진, 과거 Gap receipt는 변경하지 않음 |
| 같은 sequence/동일 envelope 재전달 | 같은 receipt ID/body 반환, bytes/head/원장 추가 효과0 |
| 같은 sequence/다른 유효 서명 본문 | 첫 원문 보존 + 별도 immutable Conflict receipt, session 격리 |
| 잘못된 이전 hash/Configure·sync 순서/Gap 뒤 재사용 | Conflict로 보존, 유효했던 head까지만 유지 |
| 종료/단절 Gap | 원문에 실제 reason을 보존하고 세션 종료, 누락 callback/세대를 합성하지 않음 |
| 철회/회전 | 과거 receipt는 보존, 사용자 current state는 RevokedOrSuperseded |

receipt는 수용 당시 head를 포함한 불변 사실이다. 과거 Gap receipt가 있어도 현재 head는 이후 완결될 수 있다. 현재 상태는 별도 session GET으로 읽는다. receipt는 인증된 HTTP의 commit 확인이며 중앙 서명 증명이 아니다. source가 서명한 원문은 별도 보존한다. freshness 판정·current allocation binding·조사 hold/GC는 다음 단계다.

## API·client·CLI

| 경로 | 기능 |
|---|---|
| `POST /api/v1/observation-sources` | 관리자 등록/새 epoch 회전, If-Match·Idempotency-Key |
| `POST /api/v1/observation-sources/{id}:revoke` | 관리자 철회, revision·감사·멱등 |
| `POST /internal/v1/observation-batches` | 현재 source token + 서명·registration 대조 후 receipt |
| `GET /internal/v1/observation-sessions` | 동일 source/current epoch의 bounded session 목록, 로컬 전체 snapshot rollback 감지용 |
| `GET /internal/v1/observation-sessions/{id}` | 동일 source의 현재 head/state |
| `GET /internal/v1/observation-sessions/{id}/receipts/{sequence}` | 응답 유실 조회; 소유권·현재 token 재검사 |
| `GET /api/v1/observation-sessions/{id}` | 현재 project 권한의 요약 조회 |
| `GET /api/v1/observation-sessions/{id}/receipts/{sequence}` | 현재 project 권한의 receipt 요약 |

`ObservationSourceClient`와 사용자 `ObservationClient`를 분리했다. SourceClient의 소유 session/receipt GET404는 명시적으로 None이며 401/403/전송 오류를 누락으로 취급하지 않는다. CLI는 `gpuctl observation source register FILE --revision N --key KEY`, `source revoke ID --revision N --reason TEXT --key KEY`, `observation session show ID` 및 `session receipt ID SEQ`를 제공한다. 등록 파일에는 public 등록/body와 token_hash만 둔다. private key/token plaintext를 서버 등록 body에 넣지 않는다.

## 로컬 저장·복구

`ObservationOutbox(directory, registration, private_key)`를 기존 `NriObserverSession(..., sink=outbox)`에 주입한다. directory0700/SQLite0600·symlink 거절, SQLite synchronous FULL/크기 제한을 적용한다. ACK 전에 batch+signature를 commit하고 같은 sequence/동일 body 재호출은 멱등하다. commit 응답 유실은 `lookup(session,seq,batch_hash)`로 확인하며 NRI session은 불확정 sink에서 성공 ACK나 대체 Gap을 보내지 않는다. 닫힌 통신을 복원한 것으로 표시하지 않고 다음 연결은 새 session을 사용한다.

flush는 먼저 중앙의 전체 current-epoch session과 head를 대조한다. 중앙에만 있는 session/더 긴 tail/다른 hash는 로컬 snapshot rollback으로 격리한다. 매 배치의 receipt를 먼저 조회하고 없을 때만 같은 immutable envelope를 POST한다. 중앙 commit 후 응답 유실/로컬 ACK 이전 종료는 재시작 후 receipt 조회로 끝난다. source/epoch/revision/digest/session/sequence/batch/envelope hash·false authority flag를 대조한 뒤 로컬 ACK를 commit한다. 로컬 ACK가 있는데 중앙 receipt가 없거나 달라졌다면 중앙 rollback으로 격리하고 재업로드하지 않는다.

중앙 ACK 후에도 원문/receipt는 자동 삭제하지 않는다. token/private key는 SQLite에 저장하지 않고 새 key/등록은 새 outbox를 요구한다. `python -m gpu_platform_agent.observation_outbox status|flush --directory DIR --registration FILE`로 운영하며 flush에는 `--url`·0600 `--token-file`을 지정한다. 원격은 HTTPS, 개발 loopback만 HTTP를 허용하고 redirect/proxy를 사용하지 않는다. CLI flush는 보존된 envelope를 전송하므로 signing key 없이 재시작할 수 있다. 디스크 한도나 source 보존 한도에 도달하면 새 ACK를 멈추며 GC/보존 정책은 C-OBS-03이다.

## 검증과 후속

실제 임시 PostgreSQL의20동시 중복 전송·현재 Credit hold/예약 불변, 역순 보완·충돌·철회/회전·권한·원본 불변·transaction rollback, 모의 NRI callback ACK 이전 내구 commit, commit 응답 유실·전체/부분 snapshot rollback, 실제 HTTP/client/CLI 재시작을 검증한다. 최초 시험의 잘못된 회계 테이블 이름을 수정한 이력과 최종 집계는 증거 문서에 남긴다.

다음 C-OBS-03은 현재 freshness/Gap/철회 결정, 승인된 v2 workload/rank/container binding projection, 관리자 조사·보존기간/hold/GC를 묶는다. 미확인 세대·node boot 변화·reconcile-only에서 allocation/사용량을 합성하지 않고 과거 ACK로 실행 권한을 회복하지 않는 것이 수용 기준이다. RetainedAuthorityRaw와 철회 후 독립 조사자의 RetainedUntrusted 수용도 별도 kind/권한으로 추가한다. 실제 node authority 설치/독립 fencing·물리 반환과 terminal 로그 내구 보존은 아직 수용하지 않았다.
