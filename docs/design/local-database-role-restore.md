# v0.829 후속 — 실제064 사본의 로컬 소유권·ACL 복원

2026-10-23. 기준 `d46adb5` / schema064. P3-V2의 독립 가능한 복구 검증이다.
[검증 기록](../evidence/local-database-role-restore-2026-10-23.json)과
[직전 정상 DB 재시작](pilot-database-restart.md)을 구분한다.

## 해결한 공백

공식 capture의 custom dump에는 소유권·ACL이 들어 있다. 직전 실제064 사본의 복원은
`--no-owner --no-privileges`를 사용했으므로 데이터149지문 일치만으로 다섯 운영 역할의 복원을
수용할 수 없었다. 기존 [역할 검사](pilot-database-role-check.md)를 재사용해 이 공백을 검증했다.

`scripts/verify_local_database_role_restore.py`의 `verify_local_role_restore`는 검증된 capture와
검토된 배포 설정의 다섯 역할명, 새 private output, 세 예산만 받는다. 대상 DSN을 받지 않는다.
새로운 제품 API·설치기·회계기나 복구 활성화 권한을 만들지 않았다.

1. 기존 capture verifier로 manifest·dump·snapshot을 고정하고 현재 설치 schema와 대조한다.
   dump는 소유자 전용 `/tmp` 계층에 있어야 한다. 기존 output·남은 intent를 덮지 않는다.
2. O_EXCL/fsync intent로 시도를 예약한 뒤 새 owner-private `/tmp` Unix-socket PostgreSQL을 만든다.
   원래 역할 비밀번호·전역 role dump·membership은 가져오지 않는다. 다섯 LOGIN은 오직 이
   격리 fixture 안에서 생성하며 기존 비특권 flags/분리 계약을 따른다.
3. `pg_restore --single-transaction --exit-on-error --no-password`로 소유권·ACL을 포함해 복원한다.
   `--no-owner`/`--no-privileges`는 쓰지 않는다. 시간·논리 저장소 예산을 검사하며 실패 시 직접
   소유한 restore child만 종료한다. 이는 OS 디스크 quota나 악성 dump 실행 sandbox가 아니다.
4. 복원 DB의 기본 transaction을 read-only로 설정하고 각 역할 자신의 로컬 연결로 기존
   `verify_pilot_role`을 호출한다. 기존 `_audit`의 전체 snapshot도 대조한다. 누락 권한을
   `provision_pilot_roles`로 자동 수리하거나 과거 tenant/bootstrap을 새로 만들지 않는다.
5. 실제 로컬 PostgreSQL stop/start 뒤 다섯 역할·전체 snapshot·원래 capture를 다시 검증한다.
   성공/실패 모두 해당 fixture를 종료하고 일회성 복원 데이터는 제거한다. 원본 capture는 보존한다.
   종료 후에만 private 성공 receipt를 만든다. 실패한 intent는 보존하며 새 output으로 새 fixture를 쓴다.

`isolated_restore_drill.py`는 같은 `scripts.local_postgres` import를 사용하도록 정규화했다.
직접 실행 경로와 기존 격리 복원 회귀도 함께 시험했다. 제품 package/SQL/lock/image는 변경하지 않았다.

## 실제 입력과 로컬 실행을 구분한 결과

직전 승인 경로에 보존된 실제064 capture를 재사용했다. 새 live capture·클러스터 조회·Pod 교체·권한 변경은 없다.

- manifest SHA `d24909d88b543d6fd7f3f3e6db52b4ef9ff2499f173471ef0f1c011f930529b5`.
- dump SHA `1477035570ee5c42a3e258ab007c5c46688fadbee632b9afebe8117acd57ca28`, 1,408,199 bytes.
- 새 로컬 복원에서 다섯 역할의 현재 유효 권한과 전체149객체 지문이 일치했고, 실제 로컬 재시작 후에도 일치했다.
- 원본 capture·직전 감사426자료/외부14참조를 다시 hash 대조했다. 원래 DB·보존35DB·host/GPU·Unknown 변경0이다.

이는 **실제 사본을 입력으로 한 로컬 검증**이지 managed DB의 운영 복구·실제 사용자 프로세스 활성화가 아니다.
기존 역할 checker가 검사하는 유효 권한 범위이지 모든 PostgreSQL ACL/default ACL의 원본 catalog 동등성 감사도 아니다.
DB 전체 복원 외의 전역 역할·password/membership·TLS/SCRAM 자격 복원은 수용하지 않았다.
실제 사본의 usage/ledger graph는 비어 있으므로 GPU 비영 정산 또는 populated graph 수용으로 확대하지 않는다.
외부 원문·object·키/epoch·철회 이력 공동 복구, off-host custody, 실제 RPO/RTO도 여전히 미수용이다.
모든 activation/issuance/dispatch/Unknown release/support flag는 false다.

## 실패·경쟁·재시작 및 최신 시험

새 TEST19는 소유권/ACL 복원과 실제 로컬 DB 재시작, 누락 INSERT·다른 역할명·데이터 불일치·중단 예외·
재시작 후 검사 실패·원본 변경의 거절/fixture 종료/성공 receipt 부재, 역할명/예산 입력 거절을 포함한다.
경쟁 시험은 O_EXCL 예약 원시연산의 두 thread 중 하나만 성공함과 전체 함수의 순차 재시도 거절이다.
전체 복구 함수의 동시 multi-process 실행 수용으로 주장하지 않는다. 기존 격리 복원 시험의 child SIGTERM 정리도 회귀했다.

최신 관련6파일 **147수집/147 call/147통과**(신규19/기존128), 441phase, JUnit413.082초,
실패/오류/skip0·경고2·원래 pytest/driver exit0다. 시험 중 source4003은 전후 동일했다.
전체 프로젝트는 이번 수집0/실행0이며 최종 RC 전수 회귀는 남는다.
후보12통과는 import 정규화 중 소스 고정 검사가 실패해 driver exit1이었다. 최신147에 합산하거나 고정 소스의
성공으로 재사용하지 않았다. mypy의 이중 모듈 import 오류는 동일 import 정규화로 보정했다.
두 script를 함께 검사할 때는 namespace package를 정확히 해석하도록 `--explicit-package-bases`를 사용한다.
Ruff/check-format·두 script mypy·설계268요구/원본11hash/7398링크·OpenAPI `--check`·diff 검사의
여섯 정적 검사는 모두 exit0다. schema/권한 checker나 시험 제외 조건을 완화하지 않았다.

private 감사 `/tmp/gp-acl-restore.SekpJw4g/audit-result.json`은31참조이며
SHA `7bcf1802107fbbd6dfc35f07b2da0e42867e0d8099b9310c574d7dcfe0630f75`다.
수집/phase/JUnit/원래 종료·source·실제 receipt를 대조했다. SQL001..064·uv.lock·원본11·동결 자료는 유지한다.

## 다음 개발·시험

P1은 원래 적격 물리 복구 또는 구체 공유 위험 분리 뒤 실제 source-S1/raw/headACK/current·독립 allocation/end/fence/
FD-VMA와 같은 LWS/GPU의 비영 중앙 정산·지원 다중노드가 필요하다. 과거 signed Close/FD 공백이나 tenant 차단을
새 tenant/source/서명/SQL로 우회하지 않는다. P2는 그 실행과 연결된 live 전체 사용자 여정이다.

P3는 외부 원문·키/epoch·철회·미결 명령 공동 복구와 현재 권한/회계 대조, 지원 규모 고정·동시/in-flight 장애,
운영 자격·custody/RPO-RTO·최종 전체 회귀/runbook/RC다. 데이터 전용 복원·정상 DB 재시작/870초·이번 로컬 역할 복원을
다음 신규 작업으로 반복하지 않는다. **첫 배포판은 미완료다.**
