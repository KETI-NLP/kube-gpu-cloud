# v0.244 — 보존된 실제 pilot backup의 격리 local restore

2026-09-30 KST. 기준 commit `d1b42b9`, 제품 source/actual v0.244/schema062는 그대로다.
[현재 상태](status.md) · [증거](../evidence/release-pilot-backup-local-restore-v0244-2026-09-30.json).

## 원본과 실행 범위

v0.242의 실제 pilot upgrade 전에 만든 schema061 custom archive는 당시 backup/list 검증만 했고 복원은 실행하지 않았다.
이번에는 보존된62,932,051 bytes/SHA `ab3e9f3b68e5d63d15723ec9bb5eabd1671cfdbcb8cc096387a3f4652d8d01a3`를
legacy receipt/validation과 다시 대조한 뒤 **새 owner-private `/tmp` PostgreSQL**에만 복원했다. 원본 archive는 변경/삭제하지
않았고 live cluster·원본 pilot DB·보존35DB에는 접속하지 않았다. 과거061 backup이지 현재062 DB의 새 snapshot은 아니다.

`LocalPostgres`의 network-listen 없는 UDS fixture와 bundled PostgreSQL16.2 `pg_restore --exit-on-error --no-owner
--no-privileges`를 사용했다. restore exit0(28.97초) 뒤 기존 migrator만으로061→062와 멱등 재실행을 수행했다.
역사적061 migration61개의 name/checksum을 현재 보존 SQL과 대조했고, 전환 뒤 기존 schema verifier가62를 확인했다.
owner/ACL/DB role은 복원하지 않았으므로 process별 role/TLS/managed 운영 복원을 수용한 결과가 아니다.

## 데이터·이력과 회계 검증

전체143개 base table을 READ ONLY/REPEATABLE READ에서 읽었다. 큰 이력 테이블을 메모리에 모두 올리지 않도록
동일 canonical `to_jsonb(t)::text` 정렬을 server cursor/512행씩 SHA256에 누적했다. 새 회계기를 만들지 않고 기존
`restore_database_audit`의 ledger/month-segment·Credit/rate/pricing/balance·graph/risk 함수를 재사용했다.

schema_migrations를 제외한142테이블/4,158,471행의 count·모든 row SHA와 sequence6개는061→062 전후 exact 일치했다.
멱등 migrator 재실행 뒤 전체 table/sequence fingerprint도062 snapshot과 같았다. ledger0/usage0·published rate1·hold1·
balance period1의 기존 재계산 mismatch0과 위험집합 일치를 확인했다. 이는 실제 청구 사용량이0인 **당시 backup**에 대한
검증이며 값이0인 검증을 비영 사용량/가격·rounding 수용으로 확대하지 않는다.

backup에 external identity2·user spec1·pending/issued command1은 있으나 closed interval/priced usage·observer raw/checkpoint·
invocation/lease는0이다. 따라서 전체 populated operational graph나 현재 실제 Unknown1 복원을 증명하지 않는다.
복원 command1은 terminal로 바꾸거나 재발행하지 않았다. API/worker/issuer는 미기동이고 dispatch/credential issuance/
Unknown release/normal start는 승인하지 않았다. 총 수행118.30초는 이 local drill 시간일 뿐 운영 RTO가 아니다.

061 snapshot SHA `67fe7115f8b6532582aee3ad58bccdb7d39b5af15e013cfff9f253b2734cfd1c`,
062 snapshot SHA `ca6d34035abd0b609699f7615a88eb4fae1daa14130a3372010a804d3cdcfed1`,
receipt SHA `5374dc3dff4b0ff73c06c5113915ab133d1ebeaf229d155e53c31be2dfafb9f7`이다.
복원 fixture는 finally에서 종료하고 정확한 임시 child directory를 정리했다. 보존 원본 backup/receipt와 private drill 증거는
남겼으며 데이터·credential·DB URL 원문은 출력/커밋하지 않는다.

## 다음 gate

현재 source/runtime 권한과 실제 Unknown 정산은 이 restore와 별개다. 새 source 설치가 과거 누락 이력을 소급 증명하지 않으며
현재 reviewer·동일 attempt/allocation·독립 fence/반환 자료가 없으면 Unknown을 보존한다.
P3는 여전히 실제 target/custody/retention/RPO/RTO, 비영 청구/현재 Unknown·credential/slot/source archive를 포함하는 현행
backup, role/TLS·외부 journal/key/epoch 복원·철회·quarantine gate와 독립 승인·재개 후 중복 효과0을 필요로 한다.
이번 결과와 최신 전체 로컬 회귀는 P3 준비 증거이지 managed 복구·P1/P2/P3 전체 완료가 아니다.
