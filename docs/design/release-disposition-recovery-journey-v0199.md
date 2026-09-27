# v0.199 installed restore disposition and current-authority gate

2026-09-27 KST. [현재 상태](status.md),
[검증 기록](../evidence/release-disposition-recovery-journey-v0199-2026-09-27.json),
[남은 티켓](../handoff/sol-development/04-remaining-work.md)을 함께 본다.

## 목적과 증거 수준

v0.198은 설치된 API·CLI·worker와 기존 central settlement가 만든 같은 신규 `/tmp` DB를 actual dump/restore하고
populated reconciliation까지 만들었지만 disposition/current-authority gate는 실행하지 않았다. 이번 변경은 상호
배타적인 `--run-disposition-recovery-journey`를 추가한다. 동일 candidate DB가 살아 있는 동안 기존 제품
`restore_disposition_inventory`, signed restore binding/risk disposition, immutable bundle과 process gate를 실행하고
candidate PostgreSQL 재시작 뒤 같은 lineage를 다시 검증한다.

두 Ed25519 authority는 local fixture의 `cluster_credential_epoch`와 `access_credential_epoch` anchor에 묶어 이번
여정 안에서 생성한다. private key는 메모리에만 있고 public authority evidence는 삭제되는 owner-private `/tmp`
root에만 둔다. 제품 verifier가 contract, deployment, purpose, generation, state digest, UUID authority/epoch,
valid-from/until, signature와 현재 anchor를 재검사한다. 이는 **합성 current-state 안의 계약 검증**이지 실제 운영
current authority가 아니다. receipt는 `synthetic_restore_authorities_validated=true`와
`actual_current_authority_validated=false`를 동시에 요구한다.

## disposition과 닫힌 gate

disposition inventory는 복원 candidate를 repeatable-read/read-only로 읽고 PostgreSQL system identifier·database
identity와 reconciliation risk register를 대조한다. 현재 정상 정산 fixture의 risk item은 0개다. 위험 행을
만들거나 임의 SQL로 처리하지 않는다. 기존 risk-rich 제품 시험은 credential/command 처리와 Unknown reservation·
hold·execution 보존을 별도로 대조한다.

restore command/log artifact는 local harness가 만든 서술 자료이고 독립 관측이 아니므로
`database_restore_execution_independently_observed=false`다. 서명 bit 변조 binding은 bundle directory를 만들지 않고
거절돼야 한다. 유효 bundle을 만들고 즉시 검증한 뒤 API process gate의 `restore disposition remains quarantined`를
확인한다. candidate 재시작 후 current authority 유효기간·anchor·서명·DB outcome을 다시 읽어 bundle을 검증하고
같은 gate가 계속 닫혀 있는지 확인한다.

risk item과 unresolved blocker가 0이어도 이 제품 계약은 activation authority가 아니다. normal process,
credential issuance, execution dispatch, Unknown release, GPU physical return, support acceptance는 모두 false다.
verifier DB mutation도 0이다.

## 검증 결과와 한계

신규 여정 집중 **16/16**, 복구·회계·disposition 관련 13파일 **182/182 통과**(경고2)했다. current authority의
만료·미래 시작·anchor generation/digest·purpose/deployment·epoch/key 실패8건, risk-rich Unknown 보존,
8-writer bundle 경쟁, CLI 비밀 비노출과 실제 DB outcome 재검사를 포함한다. 최신 전체 수집은 247파일·4,867건이며
전체 suite를 이번 단계에서 실행한 것은 아니다. Ruff 전체와 format760파일, mypy431 제품 소스, compileall,
OpenAPI, requirement268/원본11 hash 설계 검사를 통과했다.

현재 소스에서 제품 wheel7개를 다시 빌드하고 lock-bound dependency wheel31과 source bridge 없는 새 venv에 완전
offline 설치했다. module7·console entry point23과 전체 disposition 여정을 통과한 receipt는
`.local/release-disposition-recovery-journey-v0199/receipt-final.json`, mode0600, SHA-256
`b8e576ff3248145a9cae1e14aab367efc15b89cb333392b240ca482660cef414`다. 첫 offline 실행은 sandbox Unix socket
차단으로 PostgreSQL 시작 전에 실패했고 새 `/tmp` fixture만 허용한 로컬 실행에서 다시 통과했다. 신규 authority
시험의 첫8실패는 제품 함수와 시험 helper의 import 별칭 충돌이 원인이었고 별칭 수정 후8/8을 재검증했다.

실제 pilot current authority·독립 restore 관측, host/systemd/journal, managed DB/WAL/RPO/RTO, off-host custody,
실제 user program·cluster/LWS/Volcano/GPU, production accounting과 release candidate 수용은 아니다. 다음 로컬
작업은 현 4,867건 전체를 비중복 shard로 실행하고 RC 검증 자료를 갱신하는 것이다. 실제 P1/P2/P3 종료는 승인된
pilot source/fence·GPU, 동일 배포 사용자 여정, host/managed DB 복원 증거가 별도로 필요하다.
