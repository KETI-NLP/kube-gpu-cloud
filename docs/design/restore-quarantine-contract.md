# v0.104 복구 격리 manifest·외부 고수위 대조 계약

2026-09-21. [복구 설계](recovery.md)의 P3-V2를 실제 restore drill 전에 fail-closed로 준비하는 로컬 계약이다.
[검증 기록](../evidence/restore-quarantine-2026-09-21.json), [현재 상태](status.md),
[남은 티켓](../handoff/sol-development/04-remaining-work.md)을 함께 본다. 이 단계는 DB를 복원하거나 process를
활성화하지 않으며 backup 또는 restore 수용을 주장하지 않는다.

## DB-only backup을 거부하는 입력

`gpu-platform-backup-manifest/v1`은 canonical backup/deployment UUID, exact schema057, DB dump의 절대 경로·
SHA-256·byte 수·recovery point와 다음 여섯 외부 artifact 참조를 모두 요구한다.

- immutable object version/completion manifest
- unresolved invocation request journal
- observation raw archive manifest
- policy/runtime/template revision 집합
- revocation/tombstone journal
- signing key **reference와 복원 절차**; credential/private-key bytes 자체가 아님

manifest에는 backup 시점의 여덟 단조 anchor도 고정한다: access/cluster credential epoch, cluster dispatch epoch,
invocation request head, observation source head, revocation/tombstone head, runtime inventory head, serving backend epoch.
DB dump는 최대 1TiB까지 stream hash하며 메모리에 적재하지 않는다. 외부 artifact는 완성 manifest/journal 참조이며
각 256MiB 상한이다. owner 이외 writable 파일, symlink, hardlink, 비정규 파일, 크기/hash 불일치는 거부한다.

현재 상태 `gpu-platform-restore-current-state/v1`은 같은 deployment ID와 `recovery_mode=true`를 요구한다.
API는 `read-only`, worker는 `dispatch-off`, issuer는 `issuance-off`의 exact 격리 상태여야 한다. 여덟 current anchor는
generation/digest뿐 아니라 별도 보존 evidence path/hash를 가진다. hash 고정은 byte 무결성일 뿐 evidence 작성자의
신원이나 실제 cluster 의미를 인증하지 않는다.

## 대조 결과와 자동 해제 금지

각 current generation이 backup보다 작으면 `rollback`, 크면 `newer-external-state`, generation은 같으나 digest가
다르면 `same-generation-conflict` blocker다. deployment ID 차이도 blocker다. 더 최신 외부 상태는 성공이 아니다.
복원된 과거 DB에 최신 revocation·이미 전송한 Create/invoke·현재 runtime을 정합화해야 하기 때문이다.

모든 anchor가 exact match이면 `declared_anchor_match=true`가 될 수 있지만 다음 값은 항상 유지된다.

- `restore_quarantined=true`
- `normal_process_start_allowed=false`
- `credential_issuance_allowed=false`
- `execution_dispatch_allowed=false`
- `unknown_state_release_authorized=false`
- `ledger_balance_recomputed=false`, `evidence_semantics_validated=false`, `support_accepted=false`

즉 exact match는 자동 활성화 권한이 아니다. 실제 current cluster Execution/owner UID/epoch/allocation, 키·철회 유효성,
unresolved invocation/issued command, 기존 중앙 ledger/open interval/provisional entry/balance를 별도 대조해야 한다.
불명확한 실행·quota·Credit hold·invocation slot은 Unknown으로 남긴다. API404·Pod 종료·관측 누락 또는 이 bundle로
물리 반환을 추정하지 않는다. 새 회계기는 없으며 후속 drill은 기존 usage/release·원장·Credit 경로를 재사용한다.

## bundle·검증·process gate

`restore-quarantine-bundle`은 owner-private 새 directory에 정규화한 backup/current/plan과 manifest를 O_EXCL·fsync로
생성한다. manifest는 DB dump, 여섯 artifact, 여덟 current anchor evidence와 두 원본 입력을 모두 pin한다. verifier는
exact 파일/pin 집합, 원본과 bundle 재파싱, 모든 hash와 plan 재계산을 확인한다. 동시 writer 중 하나만 성공한다.
CLI 결과에는 경로나 원문을 출력하지 않는다.

`restore-process-gate`는 bundle 검증 뒤에도 모든 runtime process 시작을 명시적으로 실패시킨다. 아직 기존 systemd
unit에 자동 연결하지 않은 이유는 정상 설치를 복구 상태로 오인해 중단하지 않기 위해서다. 실제 restore 절차에서는
별도 restore 전용 unit/config가 이 gate를 `ExecStartPre`로 사용해야 한다. 향후 활성화 경로는 현재 권한 재검사,
외부 anchor 조정, ledger 재계산, 두 단계 운영 승인과 append-only receipt를 구현·시험한 뒤에만 추가한다.

이번 로컬 시험은 synthetic byte와 generation 비교다. 실제 pg_dump/pg_restore, 구버전 migration, populated graph,
외부 journal/키 복원, current cluster 조회, 원장 재계산, token/lease/Create/invoke 비부활, process 재개 순서는
P3-V2의 미완료 조건이다. cluster·host·기존 DB·Credit·quota·호출 slot은 변경하지 않았다.
