# P3-V2 — 원본/복원본 소유권·ACL·기본 ACL 직접 대조

2026-10-23 / 기준 `d63a646` / v0.829 / schema064.
[검증](../evidence/pilot-database-privilege-audit-2026-10-23.json) · [현재 상태](status.md).

## 해결한 공백과 범위

[직전 로컬 역할 복원](local-database-role-restore.md)은 기존 `verify_pilot_role`의 유효 권한과 데이터 지문을
검사했지만 원본 catalog 동등성은 검사하지 않았다. 기존 테이블의 DML 권한이 같아도 기본 ACL이 누락되면
이후 생성 객체의 권한은 달라진다. 새 감사는 기존 역할 검사·backup verifier·격리 복원·재시작을 유지하면서
신뢰된 현재 권한 snapshot과 복원본의 소유권/ACL/default ACL을 직접 대조한다. 새 회계/상태 권위는 없다.

`scripts/pilot_database_privilege_audit.py`는 현재 DB-owner 자격으로 REPEATABLE READ READ ONLY만 사용한다.
schema064/현재 owner·분리 역할5를 검사하고 DB 자체, control/public/fake_runtime schema,
table/partition/view/materialized view/sequence/foreign table, 열, 함수/프로시저 identity,
명시 type와 global/per-schema 기본 ACL을 읽는다. 예상 밖 사용자 schema는 무시하지 않고 거절한다.
grantor/grantee/privilege/grant-option을 이름으로 정규화하며 OID·ACL 배열 순서에 의존하지 않는다.
PUBLIC은 JSON null로 구분하고 NULL ACL은 hard-wired default로 해석한다. 빈 ACL 배열도 명시 처리한다.
이는 현재 `pg_default_acl`을 과거 객체에 소급 적용하는 것이 아니다.
[PostgreSQL 기본 ACL 설명](https://www.postgresql.org/docs/16/catalog-pg-default-acl.html),
[ACL 조회 함수](https://www.postgresql.org/docs/16/functions-info.html).

비밀번호·role 설정·함수 본문·행 데이터는 새 catalog에 저장하지 않는다. private canonical JSON/hash와
정확한 principal/scope/false flag를 검증하며 중복 key·symlink/hardlink·권한 완화·변조를 거절한다.
현재 정책 snapshot은 별도 artifact이며, 이전 dump와 같은 MVCC 순간에 수집했다는 증거가 아니다.
이전 backup manifest/dump/signed raw를 편집하거나 이 snapshot을 그때의 원문으로 소급하지 않는다.

## 새 fixture 안에서만 하는 DB 자체 ACL 복원

기존 `verify_local_database_role_restore`에 optional snapshot/hash pair와 공식 CLI를 연결했다.
기존 호출도 역할/데이터/재시작 검사를 유지하며 catalog 검증 여부를 별도 false/true 필드로 구분한다.
대상 DSN을 받지 않고 항상 새 owner-private `/tmp` Unix-socket DB를 생성한다.

별도로 만든 `drill`에 `pg_restore`할 때 DB 자체 ACL은 자동 복원되지 않는다.
`--create`는 원 archive의 DB 이름으로 복원하므로 여기에는 사용하지 않는다.
[PostgreSQL pg_restore 문서](https://www.postgresql.org/docs/16/app-pgrestore.html).
현재 정책의 DB ACL만 새 fixture의 known owner·기존5 principal/PUBLIC·CONNECT/CREATE/TEMPORARY와
정확한 grant-option으로 복원한다. grantor는 owner로 제한하고 SQL identifier는 인용한다.
현재 DB=drill/current=session=postgres/Unix socket 검사를 거쳐야 한다.
object/default ACL은 dump가 이미 복원한 상태를 검사할 뿐 자동 수리하지 않는다.

외부 `PGHOSTADDR`/`PGSERVICE`가 새 fixture나 명시 접속을 다른 대상으로 바꾸지 못하도록
캡처/복원 모두 접속·fixture 생성 전에 거절한다. 환경을 전역 수정하지 않는다.
명시 socket host라도 hostaddr가 TCP 목적지를 우선할 수 있는
[libpq 연결 규칙](https://www.postgresql.org/docs/16/libpq-connect.html)을 대조했다.
이 검사는 운영 DB를 수정하는 권한이 아니며, 신뢰하지 않는 dump를 실행하는 OS sandbox도 아니다.

## 공식 명령

설치 package가 보이는 개발 Python과 검토된 owner-private principal JSON을 사용한다.
principal은 migration/api/worker/user-serving-worker/serving-scope-worker의 정확한5개 이름이다.
자격은 파일로만 공급하며 아래 경로/hash는 현재 검토된 입력으로 치환한다.

```bash
python scripts/pilot_database_privilege_audit.py \
  --credential /tmp/reviewed/source.dsn --profile pilot \
  --principals /tmp/reviewed/principals.json --output /tmp/reviewed/current-privileges.json
python scripts/verify_local_database_role_restore.py \
  --capture /tmp/reviewed/capture --capture-sha256 CAPTURE_SHA256 \
  --principals /tmp/reviewed/principals.json --output /tmp/reviewed/restore-receipt.json \
  --privilege-snapshot /tmp/reviewed/current-privileges.json --privilege-sha256 POLICY_SHA256 \
  --max-dump-bytes 16777216 --timeout-seconds 120 --max-temp-bytes 536870912
```

실패한 intent/output은 보존하고 새 시도는 새 output/새 fixture를 사용한다. 같은 실패를 성공으로 채택하지 않는다.
재시작 전후 catalog·역할5·기존 전체 snapshot·원본 capture/정책 hash를 다시 확인한 뒤 자기 fixture를 종료한다.
성공 receipt는 종료 뒤에만 생성한다. operational activation/dispatch/Unknown release flag는 계속 false다.

## 실제 입력과 로컬 실행

현재 subject/cluster/namespace/node/boot·완료 runtime parent/head·접근 Secret UID와 제품4 UID/spec/Ready를
확인했다. 원본 plan 대신 normalized view를 진단기에 넘겼던 첫 시도는 DB 접속 전에 거절됐으며,
원래 plan을 그대로 사용해 재개했다. 제품 guard나 이력은 완화/편집하지 않았다.

실제 pilot은 TLS READ ONLY로만 읽었다. 현재 catalog는 DB1/schema3/관계150/열1189/루틴54/type1/
기본 ACL3이며 SHA `91c138f369b023eaa9e1b36e58e36a72259e6569ee6e65a3810235124d8c97f4`다.
기존 실제064 capture manifest d24909d8·dump14770355(1,408,199B)를 재사용했다.
최종 코드의 공식 CLI로 새 `/tmp` DB에 복원해 이 catalog와 역할5·데이터149객체 지문을 대조하고
로컬 DB 재시작 후에도 일치함을 확인했다. 실행 전후 원래 pilot의 같은 catalog·DB149지문·
DB UID06a7eb90·공유 Secret/source·완료 runtime head8ca52004·제품 UID/spec/Ready4는 같았다.
새 live dump·자격 사본·DB/cluster/host/RBAC/GPU/Unknown 변경·원문 반출0이다.

이는 **실제 사본/현재 권한을 입력으로 한 로컬 복구 검증**이다. managed DB 운영 복구,
전역 role/password/membership·TLS/SCRAM 자격 복원, RLS/함수 본문/서버 권한 전체 동등성,
외부 source/key/epoch 공동 복구·실제 RPO/RTO·LWS/GPU 정산·RC는 수용하지 않았다.
기존 installed payload877/제품 image f542c21e는 그대로이며 wheel/image build/import0이다.

## 시험·감사와 다음

최종 고정 source4025에서 **관련7파일 고유189수집/고유189통과**(신규42/기존147)다.
주 회귀는189수집/186통과/3TLS skip·JUnit525.545초, 같은 소스 보완은3수집/3통과·14.564초다.
원시 수집 합계192·통과189·skip기록3/미검증 잔여0·576phase·두 원래 pytest/driver exit0·
경고 각2회/2종이며 source 전후/두 실행 간 동일이다. 시간 합계를 단일 wall time으로 주장하지 않는다.
전체 프로젝트 수집/실행0·새 `/tmp/gpa-test.aQKBc1YA` pidfile0·보존35DB 접촉0이다.

신규42는 current catalog/공식 두 CLI·일곱 catalog drift·기본 ACL 누락·private 입력/SQL/역할 경계,
접속 환경 거절4·4경쟁자·실제 child SIGTERM/자기 경로 정리·실패 intent 보존/새 process 재시도·
재시작 전후 불일치 거절을 포함한다. 중간 SQL percent/빈 ACL 후보 실패와 recorder 환경 누락,
별도 복원 fixture를 자기 누수로 오인한 전역 `/tmp` TEST1 실패·중단 후보는 최종 성공에 합산0이다.
TEST는 자기 생성 경로만 추적하도록 고쳤다. 원래 pytest만 SIGINT로 중단했고 DB/보존35DB에 신호를 보내지 않았다.

private 감사 `/tmp/gp-privilege-audit.oPRxwgxb/audit-result.json` SHA
`24c1affbcc51cc420ca9fa3ac3861a575149998baa11193aa194cbdf7fa24ad0`/294자료에
명령·collection/phases/JUnit·실제 metadata/복원 receipt·실패/중단 원문을 보존했다.
직전903/로컬 역할31·도구161/기존 TLS 도구·SQL001..064·uv.lock·원본11/frozen45를 보존한다.

완료 image 전환·이번 catalog/로컬 복원을 반복하지 않는다. 다음 필수는 P1 원래 적격 물리 복구 또는
구체 공유 위험 분리→실제 LWS/GPU 비영 중앙 정산·지원 다중노드/P2 live 여정이다.
source365 지정 반출 승인·과거235 공동 복구와 P3 운영 자격/외부 원문·key/epoch 회수/custody/RPO-RTO,
지원 규모 고정·동시/in-flight 장애·최종 안정 전체 회귀/runbook/RC는 남는다. **첫 배포판 미완료**다.
