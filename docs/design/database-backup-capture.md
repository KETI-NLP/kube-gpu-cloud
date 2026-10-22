# 동일 exported snapshot의 공식 DB 백업 수집

2026-10-22, v0.829 후속·기준 commit `3d998ac`. [검증](../evidence/database-backup-capture-2026-10-22.json) · [현재 상태](status.md) · [필수 잔여](../handoff/sol-development/04-remaining-work.md).

## 보정한 공백과 재사용

기존 공식 recovery journey는 snapshot 감사와 pg_dump를 별도 DB transaction에서 수행했다. 그 사이 commit된 행이 dump에만 들어갈 수 있어 같은 시점 비교의 실행 가능한 수집 경로가 필요했다. `gpu-platform-deploy capture-database-backup`과 `verify-database-backup`을 추가하고 기존 journey도 같은 수집 함수를 사용하도록 연결했다. 기존 restore 감사의 connection-owned read 부분만 추출해 원래 table/sequence·원장/Credit/balance·risk 재계산을 재사용한다. 새 회계/권위/SQL/원장 보정은 없다.

명시 source062 또는 현재064만 허용한다.062는 기존 historical exact migration checksum/정상0값 프로필이고,064는 기존 current snapshot 프로필이다.053/부분063/추정 fallback은 없다. `REPEATABLE READ READ ONLY`·UTC transaction을 열고 기존 감사를 수행한 뒤 `pg_export_snapshot()`을 같은 transaction에서 export한다. transaction을 유지한 채 별도 pg_dump의 `--snapshot`으로 넘기고 감사/원장·Credit·risk를 다시 비교한다. 이 방식은 [PostgreSQL pg_dump 공식 snapshot 기능](https://www.postgresql.org/docs/16/app-pgdump.html)에 따른다.

[PostgreSQL sequence는 일반 행과 달리 snapshot에 고정되지 않는다](https://www.postgresql.org/docs/16/transaction-iso.html). 관측 전후 sequence 차이는 실패로 처리하지만 write 배제/동결·ABA 미발생·복원 값 일치를 추정하지 않는다. `source_sequences_frozen=false`와 `database_dump_matches_snapshot=false`를 유지한다. 실제 복원과 기존 verifier의 전체 지문 비교는 별도 필수다. snapshot ID는 WAL/LSN·독립 물리 증거·RPO가 아니다.

## 실행·실패·현재성 경계

운영자가 승인된 source/destination 범위를 확인하고 owner-private credential·도구 디렉터리·새 출력 디렉터리·source version을 명시한다. 기본 pilot은 password/verify-full/CA가 필수이며 source/CA를 수집 전후 재검사한다. 명시 local 프로필은 새 /tmp Unix socket만 허용하고 보존35DB 경로/암묵 source·service/options/URI 우회는 거절한다. dump 자격은 argv/stdout가 아니라 명시 환경 변수로만 전달한다. ambient PG 대상·비밀번호·서비스·passfile/client cert를 child에 승계하지 않는다.

pg_dump/pg_restore는 기존 executable 소유자·mode 검사와 SHA pin을 재사용한다. dump는 기존 파일을 열지 않고0600 FD에 출력하고 시간/크기 초과·child 실패·헤더/카탈로그 오류를 거절한다. 직접 생성한 read-only child만 종료·wait하며 사용자 process/DB를 중단하지 않는다. 기존 snapshot/credential·도구/CA drift나 계정 회계 불일치도 완결 manifest를 만들지 않는다. 기본 크기 상한1GiB/child 시간300초이며 초과 실패 뒤 부분 파일은 보존한다. 무제한 수집 성공이나 디스크/RTO 보장이 아니다.

출력 parent는 owner0700·새 디렉터리만 허용한다. `intent.json`, `database.dump`, `database-snapshot.json`, 빈 일반 `empty.pgpass`, 최종 `bundle.json`을0600으로 생성·fsync한다. 빈 passfile은 기본 .pgpass 의존과 /dev/null의 libpq 경고를 피한다. 최종 manifest는 마지막에 생성하며5개 정확 파일/내부 source·계약/불허 flags·hash를 검증한다. 같은 출력의 동시 수집은 한 실행만 성공한다. 중단·불완전 출력은 덮어쓰거나 자동 재실행/복구하지 않고, verify는 source DB에 접속하지 않는다. 소유자 확인만으로 민감 export 승인을 생성하지 않는다.

성공도 restore quarantine이며 process start/credential issuance/dispatch/Unknown release/GPU 반환/지원 수용·off-host custody·actual RPO/RTO는 모두 false다. capture 자체는 실제 restore를 수행하지 않는다. 나중의 실제 복원 일치는 별도 기존 verifier/journey 증거로 누적하며 원래 capture manifest의 false 값을 덮어쓰지 않는다.062 snapshot은 기존 upgrade 검증 입력이며 current064 custody/quarantine 입력으로 가장하지 않는다. 기존 current-schema custody/activation 경계는 바꾸지 않았다.

## 실제 수행한 로컬 검증

최종 관련10파일 **176수집/176 call/176통과**(신규31·기존145)·528phase·JUnit377.582초·실패/오류/skip0·경고2·원래 pytest/driver exit0이다. source3959 전후 동일·새 `/tmp/g95t.IoiDcrub` fixture 종료 pidfile0을 확인했다.

신규31개는 현재064 실제 custom dump→새 DB single-transaction restore→기존 verifier 전체 일치, sparse062 exact snapshot, 합성 비영 중앙 원장/Credit/Unknown 보존, export 뒤 독립 writer commit의 dump 제외, non-MVCC sequence drift 거절, mode/대상/프로필/예산·hash/재계산 변조 거절, 동시4개 한 winner, CLI 비밀 미출력, 실제 child process os._exit(73) 뒤 불완전 출력 보존/비재시도, LOCAL verify-full TLS와 CA/자격 변경 거절을 포함한다. 합성 사용량은 실제 allocation/fence/비영 정산 수용이 아니다.

기존 snapshot/053·062 upgrade/custody/격리 restore/official recovery·설치 회귀도 같은 고정 source에서 실행했다. 전체 프로젝트 수집/실행0이며 후보/실패는 최종 수에 합산하지 않는다. 첫 후보는24수집/13통과·11실패(캐시 도구775·hardlink 조건 거절), 둘째는23통과·1실패(번들 libpq TLS 미지원), 셋째는26통과 뒤1실패(/dev/null passfile 경고)였다. 이후 private 도구 복사/빈 passfile로 보정한 후보32통과와 별도 TLS1통과도 최종 수에 합산하지 않는다. 초기 mypy 타입/가변 tuple 진단은 보정했고 최종 전에 source를 고정했다.

## 도구·offline 설치·실제 환경 구분

원래 pgserver cache의 파일·mode/hardlink를 바꾸지 않고 TEST-only private 복사본을 사용했다. TLS 지원 시험은 Ubuntu16.15 client/libpq 두 archive를 다운로드만 했다. trusted Ubuntu keyring→cached InRelease VALIDSIG→정확 Packages SHA→deb SHA→추출 native 파일3개를 대조했다. 패키지 설치/호스트 설정 변경0이다. /tmp 전용 wrapper는 library 경로만 결속한다. 최신 저장소/전체 의존 closure·OS/GPU/실제 pilot 수용은 아니다. 재현 시 TLS 지원 도구 경로를 `GPU_PLATFORM_BACKUP_TLS_PG_BIN`으로 명시하며, 없으면 해당 LOCAL TLS 사례는 skip이므로 수용으로 표시하지 않는다. 이번 최종 실행은 실제로 해당 도구를 공급했다.

정적8검사 exit0(ruff/format·서버4파일 mypy·script1파일 module/standalone scoped mypy·design/OpenAPI/diff)이며 전체 저장소 typecheck가 아니다. 서버wheel1 재빌드·기존6 SHA 재사용·875payload/RECORD/metadata/deps·새 offline 제품7/의존31/CLI27/runtime import40을 확인했다. 새 모듈을 명시 release-critical import에 포함했다. 서버wheel658203bytes/SHA256 `e1ad2d48b6d7507a82bad3b37be9b92c0d21083772fdf69d8eb72fc2a9ee8c61`다. 별도 새 offline 설치의 공식 verifier `--run-pilot-recovery-journey`도 원래 process exit0·source/wheel SHA 불변이었다. LOCAL 역할5/schema064·TLS36연결, 같은 수집→기존 custody/quarantine→실제 격리 restore/재시작 일치·중단 bundle 거절·복구 단계의 회계 변경0을 확인했다. 외부 anchor/journal/ENOSPC는 합성이며 actual authority/외부 custody/RPO-RTO/운영 restore activation은 미수용이다.

private 감사 `/tmp/gp-backup-capture.TZ6sPLrH/audit-result.json`, SHA256 `79f9aab0ebaa38f9dc9670da0cff16b558b63a4c25ee0a8826c82b936348ed5b`,396참조다. 선택된 도구 provenance는 cached Ubuntu InRelease/Packages/deb/native 파일 SHA 체인으로 대조했다. cache 도구161개도 전후 동일하다. 원문 자격/DB dump는 공개 문서나 커밋에 넣지 않는다.

이번 actual cluster/API/live DB 재조회·민감 dump·host/GPU/Unknown/rollout은0이다. 기존 거절된 새 민감 목적지 export는 재시도/간접 우회하지 않았다. 마지막 실제062/image5947e17/867과 개발064/875를 구분하며 직전 reader 인증 증거를 이번 source의 실제 제품 배포로 승격하지 않는다. 보존35DB·SQL001..064/uv.lock/원본11/동결45·직전72봉인 자료를 유지했다.

## 운영 재현과 다음 개발/시험

운영 명령은 `gpu-platform-deploy capture-database-backup --database-credential PRIVATE_DSN --pg-bin PG_BIN --source-schema-version 62 --output NEW_PRIVATE_DIRECTORY`다. 기본 profile은 pilot/verify-full이며 실제 대상/민감 목적지의 유효한 권한·도구/접근 경로를 먼저 대조한다. 자격 원문을 shell argv나 채팅에 넣지 않는다. 결과의 bundle SHA로 `gpu-platform-deploy verify-database-backup --directory PRIVATE_DIRECTORY --bundle-sha256 SHA`를 수행한다. 두 명령은 migration/restore activation이 아니다.

명시 로컬 fixture만 `--profile local`을 사용한다. 기존 공식 offline verifier의 `--run-pilot-recovery-journey`는 새 DB에서 동일 수집→기존 custody/quarantine→실제 restore/재시작 비교를 실행한다. source062는 기존 명시 historical snapshot/upgrade verifier로 검증하며 current064 custody 입력으로 변조하지 않는다. 외부 raw/archive/spool·서명 키/epoch/cursor/TLS/OIDC custody와 실제 권한/격리/RPO-RTO는 별도다.

다음은 승인된 민감 목적지의 최신 실제062 수집→별도 새 /tmp 실제 restore·같은 snapshot의 원장/Credit/Unknown 대조·복구 보호, 같은 pilot의 실제062→064 DB-owner migrate/check·공식 API-only 공급/CAS·중앙 provider/epoch와 같은 설치 공식 사용자 요청/승인/발급/조회/거절/철회·제품 재시작이다. 실제 LWS root UID chain/사용자 실행도 필요하다. 완료 reader 공급/인증·OS/과거 archive 복원/새 자료 없는 journal 탐색은 반복하지 않는다. P1 원래 source-S1/Raw/archive/headACK·현재성/독립 물리 증거·GPU/LWS 비영 중앙 정산·지원 다중노드, P3 고정 동시/in-flight 장애·외부 custody/RPO-RTO·최종 안정 전체 회귀는 남는다. DB35/Unknown/새 source-tenant/timeout 우회0·**첫 배포판/RC 미완료**다.
