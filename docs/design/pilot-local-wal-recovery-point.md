# v0.119 개발 fixture의 WAL 복구점 고정

2026-09-22. [현재 상태](status.md) · [검증 기록](../evidence/pilot-local-wal-recovery-point-2026-09-22.json).
[v0.118 로컬 WAL drill](pilot-local-wal-recovery.md)의 후속이다. 운영 managed DB 복원 수용은 아니다.

## 발견한 오류 경계

v0.118은 `pg_basebackup` 뒤 marker commit과 snapshot을 대조했지만, archived WAL 전체를 재생했다.
snapshot 이후 변경이 생기면 그 변경도 후보 DB에 들어올 수 있다. 또한 PostgreSQL이 recovery 중 읽기 전용
연결을 받아들이는 시점과 recovery target에서 실제 승격되는 시점은 다르다. 초기에 snapshot 대조가 통과해도
승격 전에 정지·재시작하면 뒤의 WAL이 계속 재생될 수 있다. 이 경합을 실제 새 `/tmp` DB 시험에서 관측했다.

## 변경한 로컬 계약

신뢰 가능한 자체 생성 fixture에서 snapshot 직후 `pg_current_wal_lsn()`을 target으로 고정한다. 이후 별도
transaction의 marker를 commit해 같은 archive에 포함한다. 그 transaction이 들어 있는 정확한 WAL segment의
archive `.done`을 기다린다. 새 후보 DB는 `recovery_target_lsn`, inclusive, promote를 설정하고, **조회 가능**
상태가 아니라 `pg_is_in_recovery()=false`를 확인한 뒤 기존 read-only DB/ledger/Credit/balance snapshot을
대조한다. snapshot 전 marker는 있어야 하고 snapshot 뒤 marker는 없어야 한다. 후보를 정지/재시작한 후에도
같은 상태인지 시험한다.

음성 대조는 동일 base backup만 적용하면 snapshot 전 marker가 없어 실패하고, target 없이 WAL을 끝까지
재생하면 snapshot 뒤 marker가 들어와 실패한다. 정상 CLI receipt에는 local target LSN·archive 완료 확인·
승격·늦은 commit 제외를 기록하지만 이는 이 도구가 **자체 생성한 단일 writer fixture**에만 해당한다.

원장/Credit 계산기, SQL migration, Unknown·quota·slot release 경로는 추가하지 않았다. 이 로컬 LSN은
운영 provider backup의 recovery point·외부 artifact epoch와 묶이지 않았고, 동시 writer 정지/분산 일관성을
검증하지 않는다. receipt는 서명된 운영 증거가 아니며 임시 DB는 삭제된다. 실제 RPO/RTO·off-host custody,
process/credential/dispatch, P1 allocation/fence/GPU 반환 및 P3 release 수용은 모두 false다.

다음 gate는 식별된 격리 pilot의 managed DB provider에서 backup/WAL과 같은 복구점의 DB snapshot 및
외부 artifact를 보존·독립 복원하고, 실제 시간/손실·host credential/systemd/journald/worker 복구를 검증하는
것이다. 이 fixture receipt로 process를 활성화하거나 Unknown/Credit/slot을 해제하지 않는다.
