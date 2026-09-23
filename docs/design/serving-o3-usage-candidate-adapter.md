# v0.181 P1-O3 current-source adapter와 provenance CAS

2026-09-23 KST, 기반 `4f71596`, schema058.
[v0.180 순수 validator](serving-o3-usage-candidate-validator.md)를 실제 중앙 source row와
기존 `ServingMeteringService.report` UoW에 연결하는 로컬 구현이다. 새 공개 endpoint나
별도 회계·Credit 계산기는 추가하지 않았다.

## 현재 source 조립

`ServingUsageCandidateAdapter`는 사용자 request body가 아니라 서버에 주입된
`AllocationSnapshotProvider`만 호출한다. 중앙 adapter는 두 active serving observation
link, observation source/epoch/revision/registration time, session head/current decision을
DB에서 다시 읽고 잠근다. usage publisher는 기존 `serving_meter_sources`의 usage kind,
owner, public key, contract, revision, disabled 상태를 사용한다. publisher에 존재하지 않는
epoch·node scope·authority binding을 합성하지 않는다.

schema058은 새 observation epoch부터만 append-only
`observation_source_registration_times`를 기록한다. schema057 이전 source에는 이 row를
backfill하지 않으므로 과거 자료가 소급해 current-source 적격이 되지 않는다. source 회전,
철회, link 철회는 group/source lock과 validator 현재성 검사 중 경쟁할 수 없다.

allocation provider는 아직 제품 live 구현이 없다. 기본 `ServingMeteringService`에는
provider가 주입되지 않으며 기존 서명 report 경로만 유지된다. 시험의
`fixture-authority-v2`는 합성 provider일 뿐 live allocation/fence 권한이 아니다.

## 불변 provenance와 기존 회계 UoW

적격 assessment만 `serving_usage_candidate_provenance`에 저장한다. row는 group/report
sequence, 실제 usage source revision, body hash, provenance digest, 이전 candidate digest,
candidate digest와 전체 snapshot을 포함한다. insert trigger는 현재 usage source/owner,
sequence/head CAS와 snapshot의 body/source/revision을 재검사한다. UPDATE/DELETE는 기존
append-only trigger로 거절하며 application read도 body/provenance/candidate digest를 다시
계산해 변조 시 닫힌다.

candidate insert 뒤 기존 `usage()` 검증, reservation lock, `accounting.record`, Credit
Unknown sync, usage report, group event, operation idempotency와 audit가 한 transaction에서
실행된다. audit나 회계가 실패하면 candidate도 함께 rollback된다. 종료 시각은 allocation
자료의 nullable 값을 그대로 비교하며 추정하지 않고 release projection은 계속 null이다.

## 검증과 남은 조건

candidate 집중 **5/5**, schema053→058·배포 gate **30/30**, observation/metering/schema
관련 8파일 **160/160 통과**(경고2)했다. 전체 **4,661건은 수집만** 했다. 시험 DB는 새
`/tmp` PostgreSQL이고 보존35DB, live cluster/host/managed DB/GPU/중앙 회계 접촉은 0이다.

다음은 실제 allocation authority의 서명 wire parser, 내구 raw/session head·ACK·재전송과
current snapshot CAS를 이 provider port에 구현하는 것이다. 이어 launch fence·독립
deadline·physical release 후보를 기존 settlement challenge/attest/decide에 연결하고
격리 pilot에서 검증한다. 현재 결과는 P1-O3 중앙 usage adapter의 로컬 부분 완료이며
release/live authority·P1-V1/V2·P2·P3 수용은 아니다.
