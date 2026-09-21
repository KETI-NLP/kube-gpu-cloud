# v0.107 복원 reconciliation receipt 계약

2026-09-21. [외부 anchor 격리](restore-quarantine-contract.md),
[current DB 복원 감사](restore-database-audit.md), [schema053 upgrade](restore-database-upgrade.md)를 하나의
비활성 검증 단위로 결합한다. [검증 기록](../evidence/restore-reconciliation-2026-09-21.json),
[현재 상태](status.md), [남은 티켓](../handoff/sol-development/04-remaining-work.md)을 함께 본다.

## 목적과 입력

`restore-reconciliation-bundle`은 다음 원본을 같은 호출에서 다시 검증한다.

1. v0.104 owner-private quarantine bundle과 기록된 SHA. verifier는 DB dump·외부 artifact6개·current anchor
   evidence8개의 원본 pin을 모두 다시 읽고 backup/current/plan을 재계산한다.
2. v0.105 current-schema populated snapshot 또는 v0.106 schema053 historical snapshot과 기록된 SHA.
3. owner-private DB credential로 연결한 현재 schema057 DB. current snapshot은 exact state 일치,
   historical snapshot은 053→057 뒤 historical object·회계·risk 보존과 새 runtime state 비생성을 재검사한다.

credential 경로·DSN, 원본 경로와 행 원문은 bundle/CLI 출력에 복사하지 않는다. compiler와 verifier는 DB를
repeatable-read/read-only로 읽고 cluster, host, service 또는 DB를 변경하지 않는다. current-schema 입력은
`populated_graph_required=true`인 drill snapshot만 허용하며 빈 DB snapshot을 운영 reconciliation으로 승격하지 않는다.

## 불변 bundle과 위험 register

`gpu-platform-restore-reconciliation-bundle/v1`은 owner-private 새 디렉터리에 O_EXCL/fsync로 다음 파일5개와
manifest를 쓴다.

- `quarantine-verification.json`: v0.104 verifier 결과
- `database-snapshot.json`: canonical snapshot
- `database-verification.json`: live read-only 재검증 결과
- `risk-register.json`: nonzero restored risk별 count·필수 조치·`Pending`
- `reconciliation-receipt.json`: 외부/integrity/risk blocker와 모든 비활성 gate

위험8종은 access credential, invocation credential, 승인 access lease, pending/issued command, unresolved
invocation slot, Unknown reservation, Unknown Credit hold, Unknown execution이다. register는 기존 DB의 count를
그대로 사용하고 각각 credential epoch 회전, invocation credential 폐기, 현재 권한 재승인, command effect 대조,
invocation 종료 대조 또는 allocation/accounting/runtime 증거 전 Unknown 유지 조치를 요구한다. 이 compiler는
행을 삭제·재전송·해제하지 않으며 별도 회계기를 만들지 않는다.

외부 anchor rollback/전진/동일세대 충돌은 `external:*`, 원장/Credit 불일치는 `database-integrity:*`, 복원 위험은
`database-risk:*` blocker로 합친다. anchor가 exact하고 기존 ledger/Credit/balance 재계산이 일치해도 모든 nonzero
risk는 `Pending`이다. `verify-restore-reconciliation-bundle`은 원본 quarantine bundle·snapshot·live DB를 다시
검증한 뒤 file SHA와 재계산 결과가 exact한지 확인한다. 원본 drift, DB drift, receipt 변조는 fail closed한다.

## 의도적으로 닫힌 gate

생성·검증 결과는 항상 다음 값을 유지한다.

- `restore_quarantined=true`
- process start, credential issuance, execution dispatch, Unknown release = false
- credential/command handling evidence validated = false
- external evidence semantics validated = false
- database backup binding semantics validated = false
- support accepted, cluster contacted, database changed, host changed = false

snapshot state와 live DB가 같은 것은 해당 snapshot이 v0.104 manifest의 dump에서 실제 복원됐다는 증명이 아니다.
두 SHA를 같은 receipt에 pin하지만 authoritative restore log나 dump→DB binding evidence가 없으므로
`database_backup_binding_semantics_validated=false`를 명시한다. 파일 hash는 외부 evidence의 의미나 운영자 권한도
증명하지 않는다.

`restore-reconciliation-process-gate`는 bundle과 모든 원본을 재검증한 뒤에도 항상 실패한다. migration role도
runtime gate로 사용할 수 없다. 성공하는 activation/resume command는 추가하지 않았다.

## 검증 경계와 다음 티켓

새 `/tmp` PostgreSQL에서 current populated graph와 schema053→057 양쪽 분기, 외부 anchor drift 보존, 원본·bundle·
DB drift, 빈 snapshot 거부, 8 writer 경합, 재시작성 verifier, process gate와 CLI 비밀 비노출을 시험했다. 기존
v0.104~106/upgrade/pilot 관련 회귀도 함께 실행했다.

이는 운영 backup/restore 수용이 아니다. 합성 외부 파일·DB graph이며 실제 v0.93 dump, 외부 journal/archive/key
복원, current cluster owner/allocation, credential·lease 회전/폐기, command/invocation 효과 대조, 두 단계 운영 승인,
systemd gate 연결과 재개 후 중복 dispatch0은 미검증이다. 다음 P3-V2 티켓은 현재 권한으로 수행한 위험별 disposition
evidence와 dump→DB restore binding을 별도 불변 receipt로 검증하는 것이다. 그 의미 validator와 승인 범위가 없으면
process gate를 열지 않는다.
