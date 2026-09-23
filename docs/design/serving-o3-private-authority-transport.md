# v0.184 P1-O3 private authority transport와 pilot provider 조립

2026-09-23 KST. [현재 상태](status.md),
[검증 기록](../evidence/serving-o3-private-authority-transport-2026-09-23.json),
[남은 티켓](../handoff/sol-development/04-remaining-work.md)을 함께 본다.

## 구현한 경계

allocation/release authority에 관리용 등록·회전·철회 API와 source 전용 internal
session/receipt/ingest API를 추가했다. 관리 mutation은 현재 policy admin, 현재 tenant/project,
If-Match CAS, Idempotency-Key, audit를 같은 UoW에서 검사한다. schema061은 source custody를
tenant/project에 고정하며, 기존 schema059/060의 scope 없는 행을 API가 사후 채택하지 못하게 한다.
source credential은 모든 ingest와 조회에서 현재 token hash·철회 상태를 다시 검사한다.

`gpu-platform-authority-relay`는 owner-private token, fixed origin, 명시 CA와 CA SHA-256을 사용한다.
proxy와 redirect를 사용하지 않고 응답 크기를 제한한다. 기존 allocation/release SQLite outbox의
central lookup-before-retry, head/receipt rollback 검증, quarantine을 그대로 호출하므로 별도
전송 queue나 회계 상태를 만들지 않는다. 로컬 HTTP는 loopback에서만 허용한다.

pilot config의 `serving_authority=postgres-current-head-v1`은 build-time profile 집합으로
`PostgresAllocationSnapshotProvider`와 `PostgresReleaseFactProvider`를 기존
`ServingMeteringService`에 주입한다. 설정이 없으면 provider는 비활성이고, 다른 이름은 config
load에서 거부한다. request body로 provider/profile을 선택할 수 없다.

## CPU 무장치 계약

source의 `devices`와 allocation의 `device_uuids`는 GPU=0일 때 빈 배열일 수 있다. GPU>0이면 기존처럼
`gpu == len(device_uuids)`와 source scope의 실제 `GPU-UUID`를 요구한다. CPU 경로가 가짜 GPU UUID를
만들지 않으며, 이 완화는 GPU allocation identity나 물리 반환 증명의 요구를 낮추지 않는다.

## 실패·경쟁 의미

- response loss는 같은 envelope를 재전송하기 전에 receipt를 조회한다. duplicate는 같은 receipt다.
- out-of-order sequence는 Gap이고 앞 sequence 도착 뒤 contiguous head만 전진한다.
- credential 회전은 새 epoch·key·token을 요구하고 구 token은 즉시 401이다.
- 다른 project의 admin mutation과 scope 없는 historical source 채택은 404로 닫힌다.
- source receipt는 계속 accounting/release/settlement/execution 권한이 모두 false다.
- API 404, Pod 종료, 관측 누락, CPU 무장치는 GPU 물리 반환을 의미하지 않는다.

## 검증과 비수용 범위

새 transport/relay focused **11/11**, authority/outbox/usage/release/metering/pilot/restore 관련
10파일 **105/105**, schema/upgrade/deployment 4파일 **58/58**을 새 `/tmp` PostgreSQL/SQLite에서
통과했다. schema053→061 restore는 migration
8개 append와 기존 history·ledger·Credit 보존을 확인한다. 전체 suite 수집 수와 정적/패키지 결과는
검증 JSON의 최종 실행값을 따른다.

실제 cluster/host/managed DB/GPU/production accounting 변경은 하지 않았다. local source/receipt와
loopback transport 시험은 실제 allocation/fence/physical release 권한이 아니다. 다음 gate는 승인된
격리 pilot의 exact API/CA·cluster/node/boot·credential custody를 현재 상태로 다시 확인한 뒤, 실제
source raw→ACK/restart/rotation→기존 usage/challenge/attest/decide→원장/Credit을 한 LWS에 대해
수용하는 P1-O3 live/P1-V1이다.
