# v0.627 — 승인된 실제 pilot DB 백업과 격리 복원

기준 `ce6cf62` / schema062. 사용자가 현재 `gpu-platform-pilot-release-v0580` DB를 지정된 개발 호스트 private 경로로 백업하고 새 `/tmp` PostgreSQL에만 복원하는 범위를 명시적으로 승인했다. [직전 준비](spark-target-package-cohort-v0626.md)의 승인 대기는 이번 답변으로 해소됐다. [검증 증거](../evidence/pilot-maintenance-database-restore-v0627-2026-10-13.json)는 실제 pilot 데이터의 로컬 복원이며 운영 복구·GPU 정산·첫 배포판 수용은 아니다.

## 실제 수행

현재 namespace·node boot·기존 helper·DB Pod UID/Ready·현재 pods/exec 권한을 다시 확인했다. 원래 PostgreSQL에서 `default_transaction_read_only=on`, statement/lock timeout을 둔 `pg_dump --format=custom --no-password`만 실행했다. effect 전 exclusive private intent를 기록했고, 완료 후 원래 Pod UID를 재확인했다. 원본 DB·worker·Unknown·보존35DB를 변경하지 않았다.

덤프는 승인된 `/tmp/gp625.27xsvzI5/maintenance-database.dump`에만 생성했다. 부모0700·파일0600·owner·regular file을 확인하고 719,449 bytes 및 SHA256을 고정했다. 덤프·자격·원문은 출력하거나 커밋하지 않았다. `/tmp` 보관은 유지보수용 임시 사본이며 장기 백업·보존 SLA를 보장하지 않는다. 원문은 보존하고 별도 삭제하지 않았다.

`scripts/local_postgres.py`의 기존 `LocalPostgres`를 새 owner-only 임시 디렉터리에서 사용했다. TCP listener 없이 private Unix socket만 열고, 새 DB에 `pg_restore --exit-on-error --no-owner --no-privileges`를 실행했다. 기존 중앙 회계를 사용하는 `restore_database_audit.database_snapshot`과 `verify_restored_database`로 읽기 전용 repeatable-read 감사와 동일 후보 재검증을 했다. 새 회계기·SQL 환불·schema migration·기존 DB 접속은 없다.

복원 exit0·schema/migration62·상태 객체149·원장/Credit/잔액 mismatch0을 확인했다. 기존 hold Unknown180μC와 deployment ExecutionUnknown revision6을 그대로 복원했다. Unknown reservation/hold/execution 세 종류의 복구 blocker도 유지했다. 정상 API/worker/issuer·dispatch를 시작하지 않았고, 복원 PostgreSQL은 종료 후 해당 새 임시 디렉터리만 정리했다.

원장 interval/segment 및 priced usage는 **0건**이다. 빈 원장의 대조 성공은 실제 비영 GPU 정산의 성공이 아니다. `require_populated_graph=False`로 감사했고 완전한 운영 이력 요건을 완화하거나 충족했다고 주장하지 않는다. `--no-owner --no-privileges` 복원은 분리 운영 역할/ACL 복구 검증이 아니며 RPO/RTO·외부 원문/key와 DB의 공동 snapshot·source live fingerprint 일치는 미수용이다. 덤프 자체의 일관된 pg_dump snapshot과 복원 후보 재검증을 구분한다.

## 시험·현재 상태

관련 기존 두 파일은 **17 수집·17 실행·17 통과**(신규0·경고2·fail/error/skip0·JUnit76.95초)다. 전체 수집/실행은 이번0이며 과거 수집/통과를 합산하지 않는다. 수집 목록과 JUnit nodeid·source1589 전후 hash·새 PostgreSQL 정리를 대조했다.

복구 관련 기존 두 시험 파일의 실행 결과와 source/JUnit 대조는 연결된 증거를 따른다. 합성 fixture의 populated graph·실패/변조/재시작 시험은 실제 pilot의 빈 사용량 기록과 별개다. 첫 로컬 복원은 sandbox에서 PostgreSQL socket 시작 제한으로 실패했고 dump import 이전에 종료·새 디렉터리 정리됐다. 같은 승인 범위의 실행 환경에서 새 fixture로 재실행해 성공했으며 첫 실패를 보존하고 합산하지 않았다.

실제 제품 API TLS·Ready4·DB/PVC/Secret UID·설치 모듈 hash·Unknown180/예약/exposure block, Rancher Ready4와 원래 workstation1 replica UID를 GET-only로 재확인했다. GUI/driver/kernel/reboot/GPU·RBAC·host mount·회계 변경은 없다. SQL001..062·uv.lock·원본11·동결/native/서명 이력·source1589·과거 증거를 보존한다.

## 다음 필수 작업

P1-O3 유지보수의 DB 백업/로컬 복원 준비는 이번에 수행했으므로 반복하지 않는다. 다음은 기존 원문/키의 보존·quarantine, factory 모듈의 실제 root 원복과 승인된 host 유지보수를 실행할 root 운영 경로를 연결하는 것이다. SSH 사용자는 비대화형 sudo 권한이 없었고 기존 helper의 host root는 read-only다. 이를 remount하거나 보안 경계를 우회하지 않는다. 사용자가 확인한 SSH 불가 시 현장 복구 대응을 유지한다.

이후 검토된610/6.17/headers/DKMS 조합의 실제 install/build/load/필요 boot와 GB10 ALL/headless/native·독립 recovery → 같은 두 노드의 실제 P1 NRI/raw/headACK/current/GPU/적격 반환·기존 비영 정산/다중노드 → 그 동일 설치 P2/P3/RC·고정 source 전체 회귀다. DB 복원을 물리 반환/fence나 old Unknown 해제 권한으로 사용하지 않으며 선택 기능을 추가하지 않는다. 첫 배포판은 미완료다.
