# 현재 — schema062→064 실제 기존 백업의 격리 upgrade 검증

2026-10-22, v0.829 후속·기준 commit `39cbdb7`. [검증](../evidence/restore-database-upgrade-062-2026-10-22.json) · [현재 상태](status.md) · [필수 잔여](../handoff/sol-development/04-remaining-work.md). 아래053→057/059 설명은 당시 이력이다.

## 최소 보정과 유지한 경계

기존 도구는053 인계 TEST drill만 지원하고 graph11범주가 모두 비어 있지 않아야 했다. 실제062 백업은 closed interval0도 정상적인 보존 대상이므로 그 조건을 강요하거나 합성 행으로 채우지 않는다. 기존 snapshot/verifier에 **명시적인062 프로필**을 연결했다. `restore-database-upgrade-snapshot --source-schema-version 62`를 사용하며 기본값은 여전히53이다. 지원값은 정확한 정수53/62뿐이고 임의 historical version·bool·추정/자동 fallback은 없다. 잘못된 프로필은 자격 파일을 읽기 전에 거절한다.

source는 선택한 SQL001..053 또는001..062의 이름/원본 checksum 전체가 정확히 일치해야 한다. 누락·추가·변조·부분063·이미064인 입력은 거절한다. snapshot의 source version/migration count/불변 SHA를 pin하고 verify에는 프로필 override를 주지 않는다.053의 populated TEST 조건은 그대로다.062는 실제0값을 그대로 기록하며 이를 사용·정산·할당 수용으로 해석하지 않는다.

DDL은 기존 advisory lock·transaction·checksum·멱등성을 갖춘 `database.migrate`만 적용한다. 새 migrator/회계/권위/SQL은 없다.053→064는 기존11append/빈 새 table21·sequence1 검사,062→064는2append/새 relation0 검사다. 모든 기존 table/sequence 지문(이력 journal 제외), 원장·Credit·balance·graph·risk blocker는 같아야 한다.063/064의 새 대상 열은 **모든 행이 NULL일 때만** 역사 비교에서 제외하는 기존 경계를 유지한다. 중앙 target 행을 숨기지 않는다. 성공도 quarantine이고 API/worker 기동·자격 발급·명령 재개·Unknown 해제는 모두 false다.

## 실제 기존 archive의 새 /tmp 전환 결과

기존 승인 archive `/tmp/gp625.27xsvzI5/maintenance-database.dump`(719449bytes·0600·SHA256 `227ec33e9dc692d89d1036effc252f58ec6da9593ceab87fce1cab6c51791f20`)를 읽기 전용 FD와 원래 inode/권한/크기/시간·SHA로 고정했다. 새 `/tmp/gp-up62db.JMhvJC2U`의0700/Unix socket PostgreSQL에만 `pg_restore --single-transaction --exit-on-error --no-owner --no-privileges`로 복원했다. 원래 LOGIN 역할/owner/ACL 재현·제품/API/worker/issuer 기동은 없다.

공식062 snapshot의149지문을 기준으로 기존 migrator2개를 동시 실행해064를 확인했다. migration journal 외 **148지문·원장/Credit/balance·graph/Unknown risk가 보존**됐다. migration 재실행과 계획된 fixture 종료/재시작 뒤 결과가 같고, 전환 전062 검증·snapshot 변조는 거절했다. 새 fixture의 기본 transaction은 read-only이며 migration 연결만 명시적 owner override를 사용했다. 최종 정상 종료·pidfile 없음·데이터 private 보존·원래 archive 불변이다. 운영 분리 DB 역할의 실제 수용을 주장하지 않는다.

이것은 **실제 데이터 백업의 로컬062→064 보존 검증**이다. 이미 끝난062 단순 복원을 반복 수용으로 올린 것이 아니다. 백업은 과거 것으로 직전 현재 source와6지문 차이가 있었고, 이번 live DB를 읽지 않았으므로 최신 backup 일치·RPO/RTO·외부 custody·restore activation이 아니다. closed interval0이므로 실제 비영 정산도 아니다. 새 live dump 목적지의 기존 자동 보안 거절은 재시도/우회하지 않았다.

## 실제 환경·회귀·설치물

현재 pilot의 고정 endpoint/CA·주체·namespace UID3·노드 UID/boot/Ready2를 읽기 전용으로 대조했다. 공식 Deployment 이름4개의 Ready는 모두1·image는 `local-v0829-authority-5947e17`이다. 최종11명령 exit0·DB/Secret/exec·자원 변경0이다. 최초 private checker가 Deployment 이름2개를 추정한 GET 실패는 별도 기록하고 공식 `DEPLOYMENTS`로 보정했다. 권한 부족/제품 장애나 API404로 단정하지 않는다. **현재 live schema를 재조회하지 않았으며 마지막 실제 수용은062/867payload**다.

최종 관련9파일 **135수집/135 call/135통과**(신규22·기존113)·405phase·JUnit341.533초·실패/오류/skip0·경고2·원래 pytest/driver exit0이다. unsupported 프로필·빈062/기존053·정확한 migration 경계·합성 비영 원장/hold/Unknown·full dump/restore·부분063 재개/경쟁/멱등·sequence drift·snapshot 변조·CLI 비밀 미출력과 기존 quarantine/회계/설치/역할/복구를 새 `/tmp/g91t.qusgACyL`에서 검증했다. 합성 데이터는 실제 allocation/fence 증거가 아니다. 전체 프로젝트 수집/실행0이다. 첫 candidate의 계측 환경변수 누락은 collection 전 exit1·제품 수집0, 보정한 candidate2의26통과는 최종 수에 합산하지 않는다.

ruff/format·변경 서버2파일 mypy·design/OpenAPI/diff6검사 exit0이다. 서버wheel1만 offline 재빌드했고 기존6개는 SHA 그대로다.874payload/RECORD/metadata/dependency/entrypoint·새 offline 제품7/의존31/CLI27/runtime import39를 확인했다. source3944 전후 고정·SQL001..064/uv.lock/원본11/동결45/직전116봉인 보존·private 감사83참조다. 감사 `/tmp/gp-upgrade62.aJNJErZ6/audit-result.json`, SHA256 `4f8bd5eb9d6a9bc0ae68ffea2cb1b1349c8224293e8eeadf4d7a465478d77ce3`. native/image 빌드·실제 반입/rollout/DDL·host/GPU·Unknown 변경0이다.

## 다음 필수 개발·시험

최신 backup 목적지/custody·동일 시점 복구 보호를 해결한 뒤 같은 pilot의 실제062→064 DB-owner migrate→check·API-only 공급/공식 CAS, 전용 reader 신원/RBAC·현재 LWS/StatefulSet/Pod UID chain·공식 API/CLI 요청/승인/발급/실조회/거절/철회·재시작을 수용한다. 기존 승인된 개발 클러스터를 다시 요청하지 않는다. 과거 archive 전환을 live migration 완료로 치환하지 않는다. P1 원래 source-S1/GPU/LWS 비영 중앙 정산·지원 다중노드와 P3 고정 규모/동시·in-flight 장애·외부 custody/RPO-RTO·최종 안정 전체 회귀는 남는다. DB35 보존·Unknown/새 source/tenant/SQL/timeout 우회0·첫 배포판/RC 미완료다.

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
