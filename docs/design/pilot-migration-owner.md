# Pilot migration의 DDL 전 owner 검사·062→064 offline 전환 보정

2026-10-22 / v0.829 후속 / 기준 commit `e6a8c36` / 개발 schema064.
[현재 상태](status.md) · [검증](../evidence/pilot-migration-owner-2026-10-22.json) · [기존 설치 전환](installed-pilot-upgrade.md) · [직전 실제062 백업/복원](pilot-current062-backup-restore.md).

## 실제 전환 전에 발견·재현한 결함

기존 `gpu-platform-server migrate`는 일반 migrator로 DDL을 적용한 뒤 `provision_pilot_roles`에서 owner를 검사했다. 새 /tmp 합성062 DB의 entrypoint 시험에서 잘못된 owner 자격은 최종 exit2로 거절됐지만 migration063·064가 먼저 기록되는 실패를 **1수집/1 call/1실패**로 재현했다. 이 재현은 load를 고정한 로컬 시험이며 실제 pilot 사고를 주장하지 않는다. 보정 후에는 실제 private config/LOCAL verify-full TLS/별도 CLI process의 잘못된 superuser login·runtime role flag·알 수 없는 journal도 DDL 전에 거절하는 사례를 추가했다.

또 별도 실제 offline upgrade verifier가 이전 설치의 import probe 단계에서 exit1로 실패했다. 원래 child stderr는 보존되지 않아 그 구체적인 예외 문자열을 단정하지 않는다. 다만 SHA 고정된 이전 server wheel을 AST/파일 목록으로 검사해 **기존 필수 import39개·새 database_backup_capture 모듈 부재**를 확인했다. 현재40개 probe를 이전062에도 적용한 계약 불일치를 보정했고 같은 이전 wheel로 공식 installed CLI 전환을 다시 통과했다.

## 구현과 유지한 경계

`database.migrate_pilot`을 기존 pilot `migrate` 명령에 연결했다. 새 권위/회계/SQL/CLI 옵션은 없다.

1. 기존 분리5 principals 형식을 검사한다. 기존 세션 advisory lock `73488321`을 얻은 뒤 다섯 LOGIN role의 비특권 flags와 **current_user=session_user=현재 DB-owner=명시 migration principal**을 확인한다. SET ROLE로 owner처럼 보이는 다른 session도 거절한다. 잠금 대기 중 role flag가 바뀌면 대기 후 현재 값을 다시 검사한다.
2. 첫 DDL 전에 기존 journal이 설치된 SQL의 **이름·checksum 전체가 맞는 연속 prefix**인지 검사한다. fresh/빈 journal과 정상 중단 prefix는 허용하고 gap·추가/미래 SQL·checksum 변조는 거절한다. source062만 강제하는 새 조건이 아니며 정상 fresh 설치와 기존 유효 prefix의 재개를 유지한다.
3. 같은 connection/같은 잠금을 유지한 채 기존 `_migrate_connection`과 기존 역할 설정을 실행한다. GRANT 직전에도 owner/role flags를 재검사한다. 별도 잠금/상태 저장소/repair SQL은 만들지 않았다.
4. 기존 runtime role의 membership/schema/object privilege 검사는 원래 `verify_pilot_role`로 수행한다. `check`는 계속 read-only이며 권한을 수리하지 않는다. 이 owner 선검사를 모든 역할/권한의 사전 수용이나 외부 관리자 변경 배제라고 주장하지 않는다.

일반 `migrate` 본문은 connection-owned helper로만 추출했고 AST가 원래 본문과 같음을 대조했다. 기존 GRANT/REVOKE/default privilege SQL14개도 그대로다. standalone `provision_pilot_roles`는 같은 기존 잠금·현재 owner 검사를 재사용한다. local init/일반 migrator·중앙 usage/release·원장/Credit 경로는 바꾸지 않았다.

**단일 세션 잠금은 전체 upgrade의 단일 transaction이 아니다.** SQL 파일별 transaction과 기존 GRANT 단계의 부분 진행/멱등 재생을 보존한다. SQL064 전 중단 뒤063이 남으면 유효 prefix에서 명시적으로 재개한다. DDL 후 owner 변경/실제 child exit73 뒤064가 남아도 DB를 초기화하거나 journal을 편집하지 않는다. 현재 owner를 다시 대조한 기존 경로의 새 실행으로 재검증/역할 설정한다. 자동 retry·runtime quiescence·writer exclusion·운영 rollback/restore activation은 이 함수의 기능이 아니다.

## 이전 import 프로필과 현재 검사의 분리

현재 `PROBE`는 **40개 코드 문자열 자체가 이전과 동일**하고 기존 현재 wheel payload/import hash 검사를 그대로 수행한다. 이전062의 branch만 명시적 `SCHEMA062_PROBE`와 고정39개 목록을 사용한다. 원래 이전 wheel의 목록과 정확히 같음을 대조했다. 설치 시 실제 old 코드의 SQL001..062 전체 checksum을 검증하는 기존 절차도 유지한다. version label만으로 과거 코드라고 인정하지 않는다.

현재 모듈이 빠졌다고 자동 fallback하거나 wheel 안에서 발견한 임의 목록으로 줄이지 않는다. CLI에 현재 검사를 낮추는 옵션을 추가하지 않았다. 이전39개 역시 누락/추가·다른 경로·동일 wheel과 다른 바이트를 거절한다. bool/float/문자열/다른 schema 프로필을 거절하고 원래 package7·의존31·CLI27 및 fresh environment 경로 검사도 유지한다. 과거 목록에 앞으로의 현재판 전용 모듈을 덧붙이지 않는다.

새 nested critical module을 합성 installed/site·source payload fixture에서 평탄화하던 두 TEST 경로도 실제 package 경로로 수정했다. 제품의 현재40개 요구를 낮추거나 current import 비교를 생략하지 않았다. 기존 `RUNTIME_MODULES` 재수출도 명시적으로 보존했다.

## 안정 소스의 실제 시험·설치물 검증

최종 관련11파일 **359수집/359 call/359통과**(신규49·기존310)·1077phase·JUnit380.244초·실패/오류/skip0·경고2·원래 pytest/driver exit0이다. source3965 전후 동일·새 `/tmp/g98t.ZKfzHM2q` 시험 fixture pidfile0을 확인했다. 전체 프로젝트 수집/실행0이다.

신규 owner30개는 잘못된 actor/role flags·현재/session owner·journal 거절, fresh062/부분063/이미064/새 설치, 동시3개/재생, GRANT 전 owner 변경·잠금 대기 중 권한 변경, SQL064 전 실패의063 보존, 실제 child exit73와 별도 새 process의 성공 재시작을 포함한다. 이전 import19개는 현재40개/이전39개 경계·실제 격리 import·동일 wheel hash·누락/추가/변조 거절을 포함한다. 기존 역할/062 restore-upgrade/설치/자격/백업/현재 import/합성 image 회귀를 같이 실행했다. 합성 image 응답은 실제 Docker/native image 수용이 아니다.

초기 owner 후보27통과와 import 보정 전의 중간290통과는 최신359에 합산하지 않는다. 첫 installed 후보의 이전 probe 실패1도 보존했다. import 후보1은33통과/36setup 오류(자동 정리된 암묵 재수출), 후보2도33통과/36setup 오류(nested fixture 경로), 보정 후보3은69통과였다. 최종 전 소스를 안정화했으며 앞선 소스 통과를 최신 소스 통과로 표시하지 않는다.

정적8검사 exit0(ruff/format·서버3파일 mypy·script1파일 module/standalone scoped mypy·design/OpenAPI/diff)이다. 전체 저장소 typecheck가 아니다. server wheel1 재빌드·원래6개 재사용·875payload/RECORD/metadata/deps·도구161 전후 일치·fresh offline 제품7/의존31/CLI27/current import40을 확인했다. 최종 server wheel658565bytes/SHA256 `376272814db956c44e88a834ba8efc0544df2a301b186927269e2e7a95858d83`다.

별도 새 offline 설치물의 **공식 `verify_release_install.py --upgrade-from-wheel-dir` 원래 process exit0**도 확인했다. 실제 이전062/현재064 설치물·LOCAL TLS72·분리역할5·DB-owner·동시 migrate2·bootstrap/Credit 중복0·구버전 check 거절·전후 보존·계획 DB 재시작이 통과했다. local TLS terminator와 합성 초기 사용자는 실제 managed DB/제품 사용자/GPU 수용이 아니다. 운영 복구/Unknown release는 계속 false다.

private 감사 `/tmp/gp-owner-migrate.bA3NGJxU/release/audit-result.json`, SHA256 `7c4d3b25e3f0bd1375f93466b63af2368b9388613a2283492158d19070e420fa`,174참조다. 직전 실제 backup/restore 감사191참조와 SQL001..064·uv.lock·원본11·동결45·서명 원문을 보존했다. 이번 실제 cluster/live DB 재조회·새 민감 export·RBAC/host/제품/Unknown 변경·DB35 시작/접속/migrate/신호·실제 image build/import/rollout0이다. 마지막 실제062/기존 image5947e17/867과 개발064/875를 구분한다.

## 다음 개발·시험

보정 wheel의 실제 image 공급과 같은 pilot의062→064 owner migrate/check·기존 역할 보존을 연결한다. 전환 시점 source/backup freshness·쓰기 영향/원복 접근·변경분을 기존 승인과 대조한다. 완료한 실제 data-only 백업/복원이나 이번 로컬 owner/이전 import 보정을 이유 없이 반복하지 않는다.

공식 API-only 공급의 현재 `pilot_api_access_inputs.prepare`는 여전히 `restricted-reader-v1`만 허용한다. 중앙 LWS의 `restricted-serving-reader-v1` 공급 연결·현재 신원/namespace·키/epoch 보존·CAS/실패/재시작을 다음 독립 구현 대상으로 확인했다. 이어 같은 설치의 중앙 provider/epoch와 공식 사용자 요청/승인/발급/조회/거절/철회·제품 재시작을 실제 검증한다. 가짜 agent나 새 source/tenant로 기존 Unknown을 우회하지 않는다.

P1 실제 LWS root UID chain/사용자 실행·원래 source-S1/Raw/archive/headACK/현재성·독립 물리 증거/GPU/비영 중앙 정산·지원 다중노드, P3 고정 동시/in-flight 장애·외부 custody/실제 RPO-RTO·최종 안정 전체 회귀는 남는다. **첫 배포판/RC 미완료**다.
