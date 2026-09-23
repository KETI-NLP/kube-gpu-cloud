# v0.106 schema053→057 복원 upgrade drill 계약

> 현재 v0.182 제품 코드는 schema053→059로 확장됐다. schema058의
> `observation_source_registration_times`와 `serving_usage_candidate_provenance`, schema059의
> allocation authority 표5개는 historical upgrade에서 빈 표여야 하며 과거 source 등록
> 시각이나 allocation authority를 backfill하지 않는다.
> 아래 schema057 표기는 v0.106 당시 계약 이력이다.

2026-09-21. [populated DB 복원·회계 재대조](restore-database-audit.md)의 historical migration 후속이며,
[검증 기록](../evidence/restore-database-upgrade-2026-09-21.json), [현재 상태](status.md),
[남은 티켓](../handoff/sol-development/04-remaining-work.md)을 함께 본다. 제품 인계 기준 schema053을 새 `/tmp`
PostgreSQL에 복원해 현재 schema057로 올리는 합성 로컬 drill이다. 운영 DB·cluster·service 활성화 수용은 아니다.

## exact schema053 source snapshot

`gpu-platform-deploy restore-database-upgrade-snapshot`은 owner-private DSN만 읽고 repeatable-read/read-only
transaction에서 SQL001..053의 이름과 현재 저장소 원본 checksum이 정확히 일치하는지 확인한다. 누락·추가 migration,
checksum drift, schema057 DB 입력을 거부한다. v0.105와 같은 base table/sequence 지문, 기존 원장·Credit·balance
재계산, graph 11범주와 restored risk blocker를 기록하며 빈 graph는 허용하지 않는다.

초기 지원 source는 인계 기준인 schema053 하나로 고정한다. 숫자만 받아 임의 historical version을 신뢰하거나
unknown DDL을 current로 올리지 않는다. snapshot은 owner-private O_EXCL 파일이고 SHA와 내부 state SHA를 함께 pin한다.

## 기존 migrator만 사용

snapshot/verifier는 DDL을 적용하지 않는다. migration은 기존 `gpu-platform-server migrate`가 사용하는 동일
`database.migrate` 경로만 사용한다. 각 SQL 파일의 transaction, migration checksum, PostgreSQL advisory lock과
재실행 멱등성을 그대로 재사용하며 별도 restore migrator나 회계기를 만들지 않는다.

시험은 schema053 full dump를 새 DB에 실제 복원한 뒤 다음 순서를 수행했다.

1. migration054만 한 transaction으로 완료하고 verifier가 incomplete release를 거부하는지 확인한다.
2. 두 migrator를 동시에 시작해 advisory lock 뒤 055..057을 정확히 한 번 완결한다.
3. current verifier를 통과한 뒤 migrate를 다시 실행해 결과가 byte-for-byte 동일한지 확인한다.

## upgrade 후 보존·비생성 조건

`verify-restored-database-upgrade`는 current SQL001..057 exact 집합을 먼저 확인한다. source의
`public.schema_migrations`를 제외한 모든 기존 table과 sequence 지문이 같아야 하며 ledger, Credit, balance,
graph, restored risk blocker도 exact하게 같아야 한다. migration054..057이 추가할 수 있는 object는 다음으로 제한한다.

- observation link/revocation 2개 table
- user serving engine profile 1개 table
- scope/objects/commands/events 4개 table과 event sequence 1개
- operating bootstrap receipt 1개 table

새 table 8개에는 행이 없어야 한다. migration이 scope, command, credential, bootstrap receipt나 다른 runtime 권한을
만들면 검증을 거부한다. historical row drift, 예상 밖 object, snapshot tamper도 실패한다. 복원 뒤 observer raw,
ledger, external identity, checkpoint의 기존 불변 trigger가 계속 삭제를 차단하는지 확인한다.

성공 결과도 `restore_quarantined=true`이고 process start, credential issuance, execution dispatch, Unknown release는
모두 false다. 기존 credential/승인 lease/미완료 command·invocation slot/Unknown reservation·hold는 삭제하거나
재생하지 않고 동일 blocker로 남긴다. API404·Pod 종료·관측 누락은 반환·fence 증거가 아니다.

## 합성 fixture와 남은 범위

graph 데이터는 current 제품 경로로 생성한 뒤 v54+ table/sequence와 migration journal을 제외한 data-only dump를
exact schema053 fixture에 적재했다. 이 조립 단계만 PostgreSQL superuser `--disable-triggers`를 사용했다. 그 DB를
historical source로 full dump/restore한 이후의 migration·지문·불변 trigger 검증에는 bypass를 사용하지 않았다.
따라서 실제 v0.93 운영 백업 파일이나 당시 실행 바이너리를 재현했다는 뜻은 아니다.

아직 외부 invocation/revocation/archive/signing-key artifact 복원, current cluster owner UID/epoch/allocation 대조,
restored credential·lease의 실제 회전/폐기, 이미 발행된 Create/invoke 비재전송, restore 전용 systemd gate,
두 단계 운영 승인과 process 재개 후 중복 효과0 검증이 남는다. 이 조건 전에는 activation command를 추가하지 않는다.
