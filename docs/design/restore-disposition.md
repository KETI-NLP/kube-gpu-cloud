# v0.108 복원 current-authority disposition 계약

2026-09-21. [격리 bundle](restore-quarantine-contract.md), [DB 감사](restore-database-audit.md),
[reconciliation receipt](restore-reconciliation.md) 다음의 비활성 P3-V2 단계다.
[검증 기록](../evidence/restore-disposition-2026-09-21.json), [현재 상태](status.md),
[남은 티켓](../handoff/sol-development/04-remaining-work.md)을 함께 본다.

## 목적과 신뢰 경계

v0.107의 risk count는 처리 대상을 식별하지 않고 모두 `Pending`이었다. v0.108은 당시 DB의 위험 항목을
owner-private canonical inventory로 고정하고, 현재 external anchor에 고정된 두 Ed25519 authority가 서명한
dump→DB binding과 item별 disposition을 검증한다. 서명 자체로 DB 상태를 덮어쓰지 않는다. verifier는 현재
schema057 DB의 실제 lease revision/revocation generation/event, credential tombstone, command state,
invocation termination receipt/slot과 Unknown 상태를 repeatable-read/read-only로 다시 판정한다.

이 구현은 복원 명령을 실행하지 않고 기존 중앙 제품 경로도 대체하지 않는다. 시험의 처리 동작은 기존 access lease
API, invocation credential service, serving command repository와 독립 invocation termination receipt를 사용한다.
별도 회계기, timeout release, 임의 SQL release 또는 invocation 재전송은 없다.

## inventory와 현재 authority

`restore-disposition-inventory`는 v0.107 reconciliation manifest와 file hash를 검증하고 다음 위험8종의 item identity와
판정에 필요한 복원 시점 revision/generation만 0600 파일에 기록한다.

- access credential token hash와 lease/issuer epoch·key·revision
- invocation credential ID/backend
- 승인 access lease ID/revision/revocation generation
- outbox/serving/scope command kind와 ID
- invocation slot의 group/invocation ID
- Unknown reservation·Credit hold ID
- Unknown attempt/group/deployment/invocation kind와 ID

item 수는 v0.107 register count와 exact해야 한다. DB system identifier, database OID와 database-name hash도 target으로
고정한다. DSN, token 원문, 행 전체와 경로는 출력하지 않는다. inventory compiler도 read-only이며 cluster/host/service를
접촉하지 않는다.

`cluster_credential_epoch` evidence는 `database-restore-binding`, `access_credential_epoch` evidence는
`risk-disposition` purpose의 exact current-authority 문서여야 한다. deployment, generation, state digest, authority/epoch,
Ed25519 public key와 현재 유효기간을 anchor에 대조한다. evidence와 signed document, restore command/log는
owner-private regular file만 허용한다.

## 서명된 binding과 disposition

`gpu-platform-database-restore-binding/v1`은 domain-separated 서명으로 backup/deployment, v0.107 SHA, inventory SHA,
manifest의 database dump SHA, snapshot/state SHA, target identity, canonical operation UUID/시간, restore command/log SHA를
결합한다. command/log 원문은 SHA 대조에만 읽고 bundle이나 CLI에 복사하지 않는다. 이로써 current authority가 선언한
복원 계보는 검증하지만 독립 관측자가 restore 실행 자체를 확인한 것은 아니므로
`database_restore_execution_independently_observed=false`다.

`gpu-platform-restore-risk-disposition/v1`은 inventory ordinal마다 다음 현재 DB 판정과 exact한 결과만 서명할 수 있다.

| 위험 | 처리 판정 |
| --- | --- |
| access credential | lease state/revision/revocation generation 또는 issuer epoch/key가 바뀐 `Invalidated`; 만료만으로는 아님 |
| invocation credential | 내구 `revoked_at`이 있는 `Revoked` |
| 승인 lease | 증가한 revision/generation과 같은 revision의 불변 `Revoke` event가 있는 `Revoked` |
| command | 기존 종류별 terminal state인 `Reconciled` |
| invocation slot | slot이 없고 termination receipt 또는 기존 Succeeded가 있는 `Terminated` |
| Unknown reservation/hold/execution | 같은 행과 Unknown 상태가 남은 `RetainedUnknown` |

서명자가 처리 완료를 주장해도 현재 DB 결과와 다르면 거부한다. Unknown이 없어지거나 확정 상태로 바뀌면
`InvalidTransition`이며 이 receipt가 release authority가 되지 않는다. access credential 행 삭제도 처리 완료로 세지 않는다.

## 불변 bundle과 닫힌 gate

`restore-disposition-bundle`은 inventory, 정규화한 binding, disposition, receipt와 manifest를 owner-private 새 디렉터리에
O_EXCL/fsync로 쓴다. verifier는 v0.104·v0.107 원본, current authority/evidence/artifact, target과 현재 DB 결과를 전부
다시 계산한다. 동일 디렉터리 writer 경합은 하나만 성공한다.

첫 다섯 위험이 모두 현재 DB에서 처리됐을 때만 `credential_and_command_handling_validated=true`다. 마지막 세 위험은
모두 그대로 Unknown이어야 `unknown_retention_validated=true`다. 그러나 retained Unknown은 계속 blocker이고 다음 값은
항상 유지한다.

- restore quarantined = true
- process start, credential issuance, dispatch, Unknown release, support accepted = false
- independent restore execution observation, cluster contact, verifier DB mutation, host change = false

`restore-disposition-process-gate`는 모든 원본을 재검증한 뒤에도 실패한다. activation/resume 명령은 없다.

## 검증 범위와 다음 단계

새 `/tmp` PostgreSQL의 합성 populated graph에서 서명 domain/current anchor, item별 실제 상태, false signed claim,
command/log 위변조, 경합 생성, CLI 비밀 비노출, 재검증과 gate 폐쇄를 시험한다. 양성 시험도 Unknown allocation/Credit/
execution은 해제하지 않는다.

이는 실제 v0.93 dump나 운영 restore log, 외부 journal/archive/key 복원, current cluster owner UID/epoch/allocation,
systemd restore 격리와 두 단계 승인, process 재개 후 중복 dispatch0을 수용한 결과가 아니다. 다음 P3-V2 티켓은 승인된
restore 환경에서 실제 dump와 독립 restore 실행 관측, 외부 artifact 복원, current cluster 대조를 결합하는 것이다.
그 증거와 P2-D1 live 설치가 없으면 process gate를 열지 않는다.
