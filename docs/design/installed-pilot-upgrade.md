# 설치된 schema062→064의 공식 offline upgrade journey

## 후속 현재 — owner 선검사·이전39/현재40 import·동일 잠금 세션

[상세 계약·현재 결과·다음 작업](pilot-migration-owner.md) · [검증](../evidence/pilot-migration-owner-2026-10-22.json).

pilot migrate는 이제 현재/session DB-owner·5role flags·정확한 연속 journal prefix를 첫 DDL 전에 검사하고, 하나의 기존 advisory-lock connection에서 DDL→owner 재검사→역할 설정을 수행한다. 일반 migrator/GRANT SQL은 그대로며 SQL 파일별 transaction·부분 prefix 재개를 보존한다. whole-upgrade transaction/worker quiescence/restore activation은 아니다.

이전062 wheel에는 새 capture 모듈이 없으므로 이전 branch에만 원래 고정39개 import·동일 wheel 바이트 검증을 적용한다. 현재40개 PROBE 코드/검증과 이전 설치의 exact SQL001..062 검증은 유지한다. 최신 고정 source359 관련 통과·전체0·새 offline 실제 공식 CLI 전환 exit0/LOCAL TLS72·역할5/동시 migrate2·기존 Credit 중복0·계획 DB 재시작을 확인했다. 실제 pilot064 적용/사용자 접근 여정·P1/P3는 잔여다.

## 기존 구현·검증 이력

2026-10-22, v0.829 후속·기준 commit `d5a1735`. [검증](../evidence/installed-pilot-upgrade-2026-10-22.json) · [현재 상태](status.md) · [필수 잔여](../handoff/sol-development/04-remaining-work.md).

## 구현·경쟁 보정

기존 `scripts/verify_release_install.py`에 `--upgrade-from-wheel-dir`를 연결했다. 기존 다른 journey depth와 배타적이며 완전 offline dependency wheelhouse가 필수다. 이전/현재 제품7개를 각각 새 환경에 hash 고정·offline 설치하고 wheel에 결속된 중요 import·metadata·의존·CLI를 검사한다. 이전 설치가 읽은 실제 migration 이름/원본 checksum은 현재 보존 SQL001..062와 정확히 같아야 한다. version label만62로 바꾸거나 현재 코드를 과거 코드로 가장하지 않는다. 현재64나 누락·추가·변조 prefix는 DB 생성 전에 거절한다. 기존 fresh install/process/host/recovery 옵션은 유지한다.

기존 DB migrator의 세션 advisory lock `73488321`을 `provision_pilot_roles`도 재사용한다. 이전에는 DDL만 잠그고 뒤따르는 GRANT/REVOKE/default privilege 갱신은 잠금 밖이었다. 같은 잠금을 보유한 새 /tmp DB에서 provisioning이 기다리지 않고 완료되는 실패1개를 재현했다. 보정은 기존 context manager 한 곳을 사용하며 별도 잠금/상태/회계/권위를 만들지 않는다. DDL과 권한 설정은 각각 같은 잠금으로 직렬화되며 전체 CLI가 단일 transaction이라는 주장은 없다. 현재 owner/role 검사는 쓰기 전에 그대로 수행하고 실패 뒤 잠금 해제를 검증한다. read-only check는 권한을 수리하지 않는다.

## 공식 설치 전환 순서

기존 database journey의 새 `/tmp` PostgreSQL·테스트용 TLS terminator·5개 분리 LOGIN 역할을 재사용한다. 테스트 인프라의 역할/DB 생성 외 제품 작업은 공급한 두 환경의 console entrypoint만 실행한다.

1. 이전062 설치물의 DB-owner migrate→동일 운영 bootstrap→check로 시작한다.
2. 현재 설치물의 공식 source62 snapshot을 고정한다. 현재64 check는 아직062인 DB를 거절해야 한다.
3. 현재 설치물의 migrate CLI2개를 동시에 실행하고 migration/역할 검사 결과가 같아야 한다. 기존 verifier로 journal 외 table/sequence·원장/Credit·graph/Unknown risk 보존을 확인한다. 구버전 check는 이제064인 DB를 거절해야 한다.
4. 현재 migrate 재실행·**같은 bootstrap spec 재생**·분리5역할 check를 수행한다. bootstrap/audit/tenant/grant/Grant posting/enforcement는 각각1이며 두 번째 Credit을 만들지 않는다. 보존 검증도 다시 같아야 한다.
5. 계획된 fixture DB 종료/재시작으로 실제 postmaster PID가 바뀐 뒤 같은 지문·분리 역할/check를 확인한다. TLS downgrade는 DB 접촉 전에, plaintext startup은 terminator에서 거절한다. 정상 종료·fixture 정리는 기존 수명에 따른다.

진단에는 고정된 단계 이름만 추가했다. `upgrade.current.migrate` 등은 사용자 경로/argv/DSN/원문 stderr를 노출하지 않는다. 인식하지 못한 진단 label은 subprocess 전에 거절한다. timeout을 성공/실행 종료로 간주하거나 그 이유만으로 재실행하는 기능은 없다.

## 실제 실행한 로컬 검증과 한계

최종 관련10파일 **226수집/226 call/226통과**(신규36·기존190)·678phase·JUnit347.887초·실패/오류/skip0·경고2·원래 pytest/driver exit0이다. source3946 전후 동일·새 `/tmp/g92t.KVLwQu2m` fixture 종료 pidfile0을 확인했다. 신규 계약·source profile·quarantine/변조·journey 배타성·owner 실패/잠금 대기·진단 비밀 미출력과 기존 설치/역할/TLS/복원·process/host/recovery를 검증했다. 전체 프로젝트 수집/실행0이다.

별도 공식 CLI 1회는 기존 schema062 server wheel SHA `c6dfba84b4153ed93e58e37c6c58e61d7e825d54672598863f89c7e08276b635`와 이번064 server wheel SHA `3fc1d85a85249946a58905a7977197aefdffba089b1e1bad4d24114eb41d299b`를 사용했다. 이전/현재 각 제품7·의존31·CLI27·중요 runtime import39 검증 뒤 위 전환·역할5/경쟁2/기존 bootstrap·Credit 중복0/재시작을 통과했다. LOCAL TLS 연결76개를 관측했으며 receipt와 원래 process exit0·두 wheel set/source SHA 불변을 대조했다. 이는 synthetic 운영 bootstrap과 **실제 설치된 두 바이너리의 로컬 여정**이다. 실제 pilot image ref/content·managed DB TLS/역할·운영 복구 activation·GPU/비영 사용량 정산 수용이 아니다.

초기 installed 후보1은 일반 subprocess 오류, 후보2는 `upgrade.current.migrate` 단계에서 실패했다. 후보2는 당시 생산 잠금 보정과 겹쳐 source pin도 false이므로 최종 수에 가산하지 않는다. 원래 하위 stderr를 보존하지 않아 정확한 PostgreSQL catalog 오류는 단정하지 않는다. 별도 결정적 잠금 우회 red는1수집/1실패이며 보정 후 candidate99통과도 최종226에 합산하지 않는다. 초기 mypy의 release dict 타입 오류는 cast로 보정했다. 최종 전에 코드를 안정화했고 관측 timeout만으로 원래 process를 재시작하지 않았다.

정적8검사(ruff/format·서버1파일 mypy·스크립트2파일 module/standalone scoped mypy·design/OpenAPI/diff)는 exit0이다. 서버wheel1 재빌드/기존6 SHA 재사용·874payload/RECORD/metadata/deps/entrypoint 일치·build tool161 불변이다. SQL001..064/uv.lock/원본11/동결45/직전83봉인 자료를 보존했다. private 감사는 `/tmp/gp-upjourney.d9Qi9HS8/audit-result.json`, SHA256 `d8d8b8306c7e5b9539d9563646f33429676e50591bafbf27a6f4b2e06ed724b6`,90참조다. 이번 실제 클러스터/API/live DB/host 재조회·변경·새 dump·반입/rollout0이다. 마지막 실제062/image5947e17/867과 개발064/874를 구분한다.

## 재현·다음 필수 개발/시험

공식 verifier의 기존 `--wheel-dir`, `--uv`, `--python`, `--project-root`, `--dependency-requirements`, `--dependency-wheelhouse`, `--output`에 보존한062 wheel set의 `--upgrade-from-wheel-dir`만 추가한다. 다른 `--run-…-journey`와 함께 사용하지 않는다. 기존 root 새 생성·private output/O_EXCL·의존 lock/export/hash 조건을 유지하며 개발 site bridge는 사용하지 않는다. actual 자격/DB 주소를 이 로컬 fixture 명령에 공급하지 않는다.

다음은 **최신 backup/custody·동일 시점 복구 보호 후 같은 pilot의 실제062→064 DB-owner migrate/check·API-only 공급/공식 CAS**, 전용 reader 현재 신원/권한·실제 LWS UID chain·공식 API/CLI 발급/실조회/거절/철회·재시작이다. 기존 새 민감 dump 목적지 거절은 재시도/우회하지 않았다. 과거 archive의 격리 전환은 직전 수용 이력이고 반복하지 않는다. P1 원래 source-S1/GPU/LWS 비영 중앙 정산·지원 다중노드, P3 고정 규모/동시·in-flight 장애·외부 custody/RPO-RTO·최종 안정 전체 회귀는 남는다. DB35/Unknown/새 source-tenant/SQL/timeout 우회0·**첫 배포판/RC 미완료**다.
