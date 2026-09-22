# v0.115 pilot backup 책임·격리 인계 계약

2026-09-22. v0.114의 다음 독립 P2-D1 로컬 묶음이다. [검증 기록](../evidence/pilot-backup-custody-2026-09-22.json)과
[현재 상태](status.md)를 함께 본다. 이 구현은 managed DB나 외부 보관소에서 백업을 실행하지 않는다. 기존
`gpu-platform-backup-manifest/v1`의 안전한 생성·검증과 복원 인계가 범위다.

## 명시 책임과 목표

owner-private `gpu-platform-pilot-backup-custody/v1` spec은 managed database provider, DB backup operator,
external artifact custodian, signing-key custodian, restore operator의 식별자를 모두 요구한다. RPO/RTO, backup 주기,
retention, restore drill 주기는 양의 명시 값이어야 하고 주기가 RPO보다 길면 거절한다. recovery point와 backup 완료는
timezone-aware timestamp여야 하며 선언된 간격이 RPO 안인지 산술 대조한다. 이는 운영 DB의 실제 recovery point,
WAL 수집, 백업 주기 준수 또는 복원 완료시간 측정이 아니다. `actual_rpo_validated=false`,
`actual_rto_validated=false`를 고정한다. 운영자가 제공해야 하는 ENV-11 값은 제품 기본값으로 대체하지 않는다.
기존 backup manifest의 `database.recovery_point`는 opaque 식별자이므로 spec의 시각과 동일 시점인지 이 계약만으로
증명하지 못한다. 실제 provider의 LSN/타임스탬프·WAL 근거를 별도 수용해야 한다.

## 기존 복원 계약 재사용

입력에는 기존 read-only `restore-database-snapshot`의 SHA와 v0.104의 exact-schema backup manifest 형식을 사용한다.
snapshot의 ledger/Credit/balance 재계산과 무결 blocker를 검사한다. DB dump 및 외부 artifact6종은 기존 v0.104
`_normalize_backup`의 path/size/SHA 검사를 재사용하며 0600 regular single-link 파일만 받는다. anchor8종도 같은
형식으로 보존한다. private key bytes를 새 bundle에 복사하지 않고 signing-key reference만 기존 manifest로 참조한다.

`backup-custody-bundle`은 owner-private 새 디렉터리에 기존 restore-quarantine 입력으로 바로 사용할
`backup-manifest.json`, redacted custody plan, source spec/snapshot SHA를 고정한 manifest를 O_EXCL/fsync로 만든다.
검증은 외부 원문을 다시 읽어 source 변경·파일 변조·권한 완화·누락을 거부한다. 동시 writer 중 하나만 새 output을
만들고 기존 output은 건드리지 않는다. 생성 중 비정상 종료로 남은 불완전 directory는 verifier가 거부하며 자동 삭제나
복원 승인을 하지 않는다. 운영자는 별도 검토 후 새 경로로 다시 시도한다.

입력 snapshot과 dump가 같은 DB 순간을 담았다는 것은 manifest hash만으로 증명할 수 없다. 그래서
`database_dump_matches_snapshot=false`, `database_dump_restored=false`, `off_host_custody_validated=false`,
`external_artifact_semantics_validated=false`를 고정한다. 실제 복원 시험에서는 동일 dump를 격리 새 DB에
`pg_restore`한 뒤 기존 `verify-restored-database`로 table/sequence·원장·Credit·Unknown을 read-only 대조한다.
그 후에도 v0.104 `restore-quarantine-plan|bundle`, v0.107~110 current authority/외부 artifact 분리 검증을 거쳐야 한다.
이 bundle 자체는 process 시작, credential issuance, dispatch, Unknown 해제, GPU 반환/fence 권한이 아니다.

## 운영 미완료 조건

managed provider가 누구인지, backup/WAL·off-host immutable store·보존·암호화·key/credential·접근 책임과 실제
RPO/RTO는 승인된 환경에서 확인해야 한다. 실제 두 시점 이상의 backup schedule, snapshot/dump 일치,
전체 외부 archive/journal/key reference 복구, 복원 소요시간, 현재 cluster/epoch/권한과 worker restart/rollback은
이번 합성/임시 DB 시험으로 수용하지 않는다. 보존35DB, 운영 DB, cluster/host는 변경하지 않았다.
