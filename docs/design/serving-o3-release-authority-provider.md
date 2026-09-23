# v0.183 P1-O3 독립 release authority와 기존 settlement 결합

2026-09-23 KST. [현재 상태](status.md),
[검증 기록](../evidence/serving-o3-release-authority-provider-2026-09-23.json),
[남은 티켓](../handoff/sol-development/04-remaining-work.md)을 함께 본다.

## 완료한 로컬 계약

`release-authority-v1` wire는 한 source가 정확히 한 capability만 갖도록
`launch-fence-v1`, `independent-deadline-v1`, `physical-release-v1` profile을 분리한다.
각 source는 Ed25519 domain-separated canonical JSON으로 source/epoch/revision,
cluster/node/boot/device scope, authority binding과 exact allocation identity를 서명한다.
두 rank 각각에 fence·deadline·physical-release 한 건이 필요하며 여섯 source와 기존 두 runtime
source·두 allocation source·release publisher의 source ID/principal/public key가 모두 달라야 한다.

fence는 immutable group deadline까지 future launch가 차단됐음을, deadline source는 같은 중앙
deadline을 별도로 확인했음을, physical witness는 allocation/process 부재와 전체 열거를 보고한다.
Pod/API 부재나 runtime 종료만으로 이 사실을 합성하지 않는다. 모든 입력과 receipt는
`accounting_eligible=false`, `release_verified=false`, `settlement_authorized=false`,
`execution_enabled=false`이며 source가 이를 올릴 수 없다.

agent의 owner-private SQLite outbox는 canonical raw/envelope와 ACK를 append-only로 보존한다.
중앙 receipt lookup-before-retry, 재시작, 응답 유실, local gap/conflict, remote head divergence와
receipt rollback을 allocation outbox와 같은 실패 폐쇄 규칙으로 처리한다. schema060 중앙 저장소는
source registration/rotation/revoke, raw/envelope, session contiguous head, Gap/Conflict와 불변 receipt를
보존하고 current epoch의 conflict/gap 없는 Accepted head만 provider로 내보낸다.

## 기존 정산 경로만 사용

`ServingReleaseCandidateAdapter`는 사용자 body가 아니라 server-injected current providers만 읽는다.
그룹이 이미 멈춘 뒤에는 runtime link를 다시 “실행 중”으로 판정하지 않는다. 대신 schema058에 이미
수용된 최신 usage candidate의 NRI raw provenance를 current link/source/epoch/revision/registration
digest와 다시 잠금 대조하고, current allocation head와 여섯 release fact를 exact rank/allocation/
device/boot/Pod/container/start/end에 맞춘다.

적격 결과도 `EligibleForSettlementReview`일 뿐이다. attest transaction에서만
`serving_release_candidate_provenance`에 전체 snapshot/body/provenance digest를 불변 고정하고 기존
서명 release evidence와 감사를 함께 commit한다. decide는 source와 후보를 다시 조립하여 같은 digest를
요구한다. 그 뒤에만 기존 `ServingMeteringService.settle`이 기존 원장 기록, Credit Unknown sync,
reservation/quota release, audit를 한 UoW로 처리한다. 새 회계기·Credit 계산기·release SQL은 없다.

source 철회/회전, newer head, rank 누락, deadline drift, physical journal 불일치, identity 재사용,
audit 실패는 후보/결정 또는 전체 transaction을 닫는다. attest 성공만으로 group은 `ApiAbsent`, hold는
`Unknown`에 남고 `release_verified=false`다. 독립 reviewer의 현재 권한 승인만 기존 Settled 전이를 만든다.

## 검증과 비수용 범위

focused wire/outbox/provider/settlement **9/9**, allocation/NRI/serving 연관 12파일 **201/201**,
schema053→060·deployment/restore 4파일 **68/68**을 새 `/tmp` PostgreSQL/SQLite에서 통과했다.
전체 **4,681건은 수집만** 했고 전체 suite 실행은 아니다. ruff/format 735파일, mypy 425 source와
compileall을 통과했다. 보존35DB, live cluster/host/managed DB/GPU/production accounting은 접촉하지
않았다. OpenAPI current, design check(`requirement_rows=268`, 원본 hash11, local links2672),
offline lock57 package와 7 wheel 및 wheel 내부 schema060/new modules도 확인했다.

공개 ingest/registration endpoint, 배포 credential, 기본 live provider는 아직 없다. 시험 source와
로컬 receipt는 실제 allocation/fence/physical GPU 반환 권한이 아니다. 다음은 이 private source
transport와 service 조립을 pilot 배포 계약에 고정하고, 허용된 격리 cluster에서 exact user LWS의
source→usage→challenge/attest/decide→기존 원장/Credit 수용을 실행하는 P1-O3 live/P1-V1 단계다.
