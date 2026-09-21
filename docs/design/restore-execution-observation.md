# v0.109 독립 restore 실행 관측·ACK 계약

2026-09-21. [v0.108 current-authority disposition](restore-disposition.md) 뒤의 비활성 P3-V2 로컬 단계다.
[검증 기록](../evidence/restore-execution-observation-2026-09-21.json), [현재 상태](status.md),
[남은 티켓](../handoff/sol-development/04-remaining-work.md)을 함께 본다.

## 목적과 경계

v0.108의 dump→target binding은 restore 수행 authority가 서명한 선언이어서
`database_restore_execution_independently_observed=false`였다. v0.109은 수행자와 다른 current authority가
restore command, dump read, exit, target 관측을 연속 서명한 내구 raw journal과 중앙 ACK를 검증한다.

이 로컬 구현의 합성 authority/event는 wire·신원·내구성 의미를 시험하기 위한 fixture다. 계약을 통과하면 해당 journal에
대해 `database_restore_execution_independently_observed=true`이지만, 실제 운영 observer 권한·설치·실행의 수용은 아니므로
`evidence_semantics_validated=false`다. 모든 process/credential/dispatch/Unknown-release gate는 계속 닫힌다.

## current observer authority

v0.104 `runtime_inventory_head` current evidence는 `gpu-platform-restore-current-authority/v1`의
`database-restore-observation` purpose여야 한다. deployment, anchor generation/state digest, canonical authority/epoch,
Ed25519 public key와 현재 유효기간을 exact 대조한다.

다음 세 authority의 authority ID, epoch, public key는 각각 달라야 한다.

1. `cluster_credential_epoch`: database restore binding 수행자
2. `access_credential_epoch`: restored-risk disposition 수행자
3. `runtime_inventory_head`: 독립 restore observer

수행 key를 이름만 바꿔 observer로 재사용하면 거부한다. private key는 입력·bundle·CLI에 들어가지 않는다.

## 내구 raw journal과 chain

owner-private journal은 `journal.json`과 canonical signed event 4개만 포함한다. 각 event는 source/epoch,
sequence, previous body SHA, operation/deployment/backup, reconciliation/inventory/binding SHA와 aware `observed_at`을
domain-separated Ed25519 서명으로 고정한다.

| sequence | kind | 고정 사실 |
| --- | --- | --- |
| 1 | `CommandObserved` | v0.108 binding의 restore command SHA |
| 2 | `DumpReadObserved` | quarantine manifest의 dump SHA·byte 수 |
| 3 | `RestoreExited` | exit code 0, log SHA, binding의 start/completion |
| 4 | `TargetObserved` | inventory의 PostgreSQL system identifier·database OID/name hash |

순서는 command 관측 ≤ binding start ≤ dump 관측 ≤ completion ≤ exit 관측 ≤ target 관측이어야 한다. 모든 timestamp는
observer authority 유효기간과 현재 verifier 시각 이내이고 event별로 역행하지 않아야 한다. sequence는 bool이 아닌
정수 1..4, 첫 previous는 zero head, 이후 previous와 journal head는 canonical body SHA chain과 exact해야 한다.
Gap, 순서 변경, 다른 restore의 event 재사용, signature/raw/descriptor/head 변경은 fail closed한다.

## 중앙 ACK와 재전송

`restore-execution-observation-bundle`은 먼저 v0.108 bundle과 현재 DB disposition을 전부 재검증한다. 그 뒤 raw event
bytes와 journal manifest를 그대로 owner-private O_EXCL/fsync bundle에 복사하고 다음 ACK를 canonical하게 기록한다.

- current source ID/epoch와 journal SHA
- contiguous `ack_sequence=4`, exact ACK head
- disposition bundle과 restore binding SHA
- raw event count와 identity/signature-chain 검증 결과
- independent execution observed=true, evidence semantics validated=false
- process/issuance/dispatch/Unknown release/support/cluster/DB/host 변경=false

같은 journal을 다시 제출하면 다른 새 output directory에서도 같은 bundle SHA와 ACK를 만든다. ACK 응답 유실은 같은
raw/hash 재전송으로 복구하고 새 event나 새 상태를 만들지 않는다. 같은 output directory의 동시 writer는 하나만 성공한다.
verifier는 v0.104/v0.108 원본, current authority, live DB, journal raw와 출력 bundle을 모두 다시 계산한다.

## 닫힌 gate와 다음 단계

`restore-execution-observation-process-gate`는 검증 성공 뒤에도 항상 실패한다. observer journal은 credential/lease 처리나
Unknown allocation/accounting/runtime 처분을 대신하지 않으며 systemd process를 재개하지 않는다.

새 `/tmp` PostgreSQL과 합성 raw journal에서 정상 chain, raw/signature/Gap, authority drift/key 재사용, ACK 재전송,
8 writer 경합, 재시작 verifier, CLI 비밀 비노출을 시험한다. cluster, GPU, host, systemd와 기존 보존 DB에는 접촉하지 않는다.

다음 P3-V2 단계는 승인된 격리 restore 환경에서 이 계약의 실제 observer를 배치하고 실제 v0.93 dump/외부 journal·archive·
key 복원, current cluster owner UID/epoch/allocation을 대조하는 것이다. 운영 authority와 설치 영향이 승인되기 전 합성
`independently_observed=true`를 운영 수용으로 사용하지 않는다.
