# 실제 pilot 최신062 백업·동일 snapshot 격리 복원 수용

2026-10-22 / 기준 commit `70de5e0` / 개발 schema064·실제 source062.
[현재 상태](status.md) · [공식 수집 계약](database-backup-capture.md) · [검증](../evidence/pilot-current062-backup-restore-2026-10-22.json) · [필수 잔여](../handoff/sol-development/04-remaining-work.md).

## 이번 승인과 실제 범위

사용자가 명시 승인한 `gpu-platform-pilot-release-v0580/postgres-0`의 최신 READ ONLY 백업·감사와 새 /tmp 격리 복원만 수행했다. 목적지는 같은 개발 호스트의 `/tmp/gp-pilot-backup.DvNr1xk7/current062-capture`다. 기존의 다른 목적지 거절을 우회하거나 과거 dump를 최신 자료로 표시하지 않았다. 자격·원문은 출력/커밋/외부 반출하지 않았다. 실제 source schema062를 재조회했으며 제품 image ref는 기존 `local-v0829-authority-5947e17` 그대로다. 이번 이미지 content/payload 재검증·제품 재배포는 없다. 개발064/875payload를 실제 설치물 수용으로 승격하지 않는다.

기존 검증기를 재사용해 operator `user-25cp2`·endpoint/CA·cluster/namespace/node UID와 boot, DB Pod UID `acafc568-a472-4517-9093-6ce4b9e601b5`·container/image ID·restart0·Ready, PVC UID `05d86de1-6790-49ac-bda7-b3543f64aa3c`·원래 PV/Bound를 확인했다. Secret UID/비release material/전체 data digest와 기존 제품 Deployment4의 UID·generation·spec·image ref·Ready1도 전후 동일했다. 과거 승인 archive의 SHA도 유지됐다. 현재 권한을 검사했고 새 RBAC·역할·host 설정은 만들지 않았다.

## 전송 실패와 보존한 두 시도

첫 임시 Kubernetes Pod port-forward에서 DB DNS 신원과 원래 CA의 verify-full/TLS1.3·READ ONLY 접속은 성공했다. 이후 전달 stream의 `connection reset by peer`와 연결 종료가 발생했고 공식 capture는 원래 process exit2였다. `intent.json`·빈 `empty.pgpass`만 남았고 DB dump/완결 manifest는 없었다. 실패를 성공으로 계산하거나 같은 출력을 재개/삭제/덮어쓰지 않았다. 해당 전송 process는 직접 소유한 handle로 종료·wait했다.

현재 신원을 다시 대조하고 Service/Pod 5432의 개발 호스트 직접 TCP 접근은 각각 timeout임을 확인했다. 기존 SSH `workstation1` 접속·host key 검증을 이용한 unprivileged loopback 전달로 원래 Pod IP에 연결했다. host 파일·서비스·방화벽·권한 변경은 없다. DB host는 원래 DNS를 유지하고 `hostaddr`만 loopback으로 지정했으므로 DB TLS 신원 검증을 끄지 않았다. 이 경로에서 기존 owner login `gp_migration`을 READ ONLY session에만 사용했다. owner의 전역 권한을 축소한 새 계정이나 SQL 쓰기 배제 장치라고 주장하지 않는다.

두 번째는 승인된 같은 목적지 **내부**의 새 `tls-ssh-attempt-2` 디렉터리다. 실패 종료와 원인을 확인한 명시적 새 시도이며 자동 retry/부분 resume가 아니다. 원래 부분2파일의 SHA를 유지했다. 완결 bundle5파일과 새 자격/감사는 private parent0700·민감 파일0600으로 보존했다. SSH 전달도 직접 소유한 process만 종료·wait했고 살아 있는 제품/DB process를 중단하지 않았다.

## 공식 수집과 실제 복원 결과

기존 제품 명령 `capture-database-backup --source-schema-version 62`와 `verify-database-backup`을 현재 고정 source에서 각각 exit0으로 실행했다. wheel에 새로 설치된 binary를 시험한 것은 아니며 현재 source의 공식 CLI다. 기존 exact062 migration checksum·원장/Credit/balance/risk 감사를 같은 REPEATABLE READ READ ONLY transaction에서 수행하고 exported snapshot을 pg_dump에 전달했다. 수집에는 기존 검증된 Ubuntu client/libpq16.15 private 도구를 재사용했고 source PostgreSQL은16.14다. 도구 재다운로드/호스트 패키지 설치는 없다.

- 실제 새 dump: **1,389,834bytes**, SHA256 `00cfa5be2501ba4ecc4c9974a7eca5aa0b0001c3ce20494def37b5950fef81f2`.
- 최종 manifest SHA256: `5390968d26653b8f91810c2eb37804a3f6310c6f917b173f386c1978f059ee22`.
- 새 `/tmp/gp-current062.9DkNYj8y/restore-fixture` Unix-only PostgreSQL에만 `pg_restore --single-transaction --exit-on-error --no-owner --no-privileges` exit0.
- source062/복원062·migration62·**149지문(그중 sequence6)**·같은 snapshot 전체가 일치했다. 기존 원장/Credit 재계산과 Unknown/risk도 그대로다.
- 계획한 해당 fixture 재시작 후와 음성 검증 후에도 같은 전체 지문이었다. manifest SHA 변조와 잘린 dump 파생본의 offline 거절2개를 확인했다. 원본 bundle/dump는 변경하지 않았다.
- fixture를 정상 종료하고 원래 owned PID/birth와 pidfile 부재를 확인했다. private 데이터는 보존했다. 원래 LOGIN·owner/ACL·제품 API/worker·issuer·복구 activation을 복원/시작하지 않았다.

capture manifest의 `database_dump_restored=false`·`database_dump_matches_snapshot=false`는 **수집 단계의 불변 결과로 유지**했다. 복원 일치는 별도 restore 증거다. sequence 관측과 복원 값은 이번에 일치했지만 writer exclusion·non-MVCC sequence 동결/ABA 부재·WAL/PITR 보장을 의미하지 않는다. 이후 write가 가능한 source의 계속된 최신성도 보장하지 않는다. current064 custody/quarantine 검증에062 snapshot을 넣지 않았다.

## 관련 회귀와 감사

기존 `test_database_backup_capture.py`·`test_restore_database_upgrade_062.py` 두 파일을 별도 새 /tmp fixture·명시 LOCAL TLS 도구로 실행했다. **53수집/53 call/53통과**,159phase·JUnit135.781초·실패/오류/skip0·경고2·원래 pytest/driver exit0이다. 신규 제품 코드/시험은 없으며 전부 기존 사례다. 전체 프로젝트 수집/실행0이다. 첫 TEST 실행은 기존 telemetry plugin의 필수 cache 환경값 누락으로 수집 전에 exit1·수집/call0이었다. 환경만 보정한 별도 최종 실행과 합산하지 않는다. 실제 전송 실패 exit2와 TEST bootstrap 실패를 숨기지 않는다.

고정 source3961 전후 동일·최종 시험 fixture pidfile0·직전 private 감사396참조 전부 보존을 확인했다. 문서/원본11 hash·OpenAPI·diff 정적3검사도 exit0이다. SQL001..064·uv.lock·원본11·동결45·도구와 기존 wheel 자료를 변경하지 않았다. 신규 wheel/image 빌드·클러스터 리소스/host/원본 DB/PVC/worker/Unknown 변경·보존35DB 시작/접속/migrate/신호0이다. 중앙 회계/권위/CAS/멱등성/불변 감사 경로는 바꾸지 않았다.

private 감사 `/tmp/gp-current062.9DkNYj8y/audit-result.json`, SHA256 `162fabfa64a4253e9d5bb3c602097ece18c1bfc0e14c7a2f3c260891d1e03ee2`,191참조다. 실제 dump·snapshot·자격은 커밋에 포함하지 않는다. local 복원 소요는 서비스 RTO가 아니며 같은 개발 호스트 보존은 off-host custody가 아니다. /tmp만의 보존을 장기 재해 복구 수용으로 표시하지 않는다.

## 다음 개발·시험과 남은 종료 조건

최신 실제062 **data-only 백업/격리 복원 일치**는 이번에 수용했으므로 같은 작업을 이유 없이 반복하지 않는다. 다음은 전환 시점의 backup freshness·쓰기 영향/원복 접근을 대조한 뒤 같은 pilot의062→064 DB-owner migrate/check와 기존 역할 보존, 공식 API-only 접근 파일 공급/CAS다. 이어 중앙 provider/epoch·같은 설치의 사용자 요청/승인/발급/조회/거절/철회·제품 재시작을 실제 검증한다. 이번 백업 승인 자체를 운영 DDL/worker 정지/rollout 승인으로 확대하지 않는다. 새 적용은 현재 환경·해당 변경 범위를 기존 승인과 대조한다.

reader의 빈 목록/원래 LWS 부재는 실제 root UID chain·사용자 실행·물리 반환 증거가 아니다. P1 원래 source-S1/Raw/archive/headACK·현재성·독립 물리 증거/GPU/LWS 비영 중앙 정산·지원 다중노드, P3 고정 동시/in-flight 장애·외부 custody/실제 RPO-RTO·최종 안정 전체 회귀는 남는다. Unknown은 SQL/timeout/새 source-tenant로 우회하지 않는다. **첫 배포판/RC 미완료**다.
