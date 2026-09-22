# v0.116 pilot 격리 복원 drill 인계 계약

2026-09-22. [backup custody](pilot-backup-custody.md)의 불변 bundle을 기존
[restore quarantine](restore-quarantine-contract.md) 및 [DB read-only audit](restore-database-audit.md)에 연결하는
로컬 P2-D1/P3-V2 인계다. managed DB·host·cluster에 대한 실제 복원 수행이나 process 재개 계약이 아니다.

## 입력과 정확한 결합

`gpu-platform-pilot-restore-drill-handoff/v1`은 custody bundle/SHA, quarantine bundle/SHA, 후보 DB의 0600
credential을 받는다. 먼저 두 기존 verifier를 재실행해 custody spec·snapshot·dump·외부 artifact6와 quarantine의
current anchor8·격리 상태를 원문까지 다시 확인한다. quarantine의 pinned backup manifest가 **바로 이 custody bundle의
파일 경로와 SHA**여야 하며 backup/deployment 신원도 같아야 한다. 다른 백업의 quarantine을 UUID만 맞춰 끼워 넣을 수 없다.

후보 DB에는 기존 `verify-restored-database`의 repeatable-read/read-only transaction만 사용한다. schema057의 모든
base table/sequence·ledger/Credit/balance 및 Unknown 위험을 source snapshot과 재대조한다. 후보 credential 원문은
검증 전후 동일해야 하고 bundle에는 원문 대신 private 절대 경로와 SHA만 기록한다. 생성된 두 JSON과 manifest는
새 owner-private 디렉터리에 O_EXCL/fsync로 고정한다. verifier는 외부 source와 후보 DB를 다시 읽으며, 누락·변조·
권한 완화·source/candidate drift를 거부한다. 중단된 output은 자동 복구/삭제하지 않고 새 경로로 재시도한다.

`candidate_database_equals_snapshot=true`는 그 주소의 현재 DB 상태가 snapshot과 같다는 **읽기 전용 사실**이다.
동일한 원본 DB를 후보로 넣어도 이 사실은 성립하므로 `database_dump_restored_provenance_validated=false`를 고정한다.
local 시험은 동일 custom dump를 새 `/tmp` DB에 실제 pg_restore하고 검증하지만, 그 절차가 운영 인계 receipt의
source 증명으로 승격되지 않는다. backup 시점/WAL 연속성, 실제 RPO/RTO, off-host custody, 외부 archive/journal/key의
복원 의미, current authority, 두 단계 승인도 모두 미검증이다.

anchor drift나 DB risk가 있어도 그 종류를 `unresolved_blockers`에 보존한다. exact match와 원장 재계산에도
`restore_quarantined=true`, process/credential/dispatch·Unknown 해제·GPU 물리 반환/fence·support 승인=false다.
기존 P3-V2 reconciliation/disposition/observer/external artifact·current authority 경로를 대체하지 않는다.

## 운영 인계의 남은 증거

승인된 격리 환경에서 provider의 실제 backup/WAL/LSN·dump와 snapshot의 동일 시점, 별도 새 DB의 restore log·완료
시간, 외부 artifact의 replay/key/revocation 의미, current cluster/observer/UID·epoch, credential 폐기와 worker
restart·rollback을 독립 수집해야 한다. 이는 P2-D1/P3-V2 수용과 process 활성화의 선행조건이며, 이 로컬 receipt
하나로 통과시키지 않는다. 기존35DB와 host/cluster는 이번에 변경하지 않았다.
