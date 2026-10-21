# v0.829 후속 — 설치·복구 DB 역할의 실제 준비 검사

2026-10-21. 기준 `aa734f3` / schema062. 기존 P2-D1의 분리 DB 역할과 P3-V2의 복구 검증을 보완한다.
[실행 증거](../evidence/pilot-database-role-check-2026-10-21.json)를 따른다.

## 중단 범위와 재현한 결함

옛 실행의 Unknown을 안전하게 해소할 원문/물리 근거가 부족하다는 사실은 모든 로컬 구현을 중단할 이유가 아니다.
기존 수정계획 R4/R5와 P2-D1/P3-V2의 독립 로컬 작업은 진행할 수 있다. 실제 P1 수용 → 동일 설치 P2 → P3/RC의
최종 수용 순서는 그대로이며, 새 tenant/project/source/예산으로 기존 실행의 위험이나 예약을 우회하지 않는다.

기존 `gpu-platform-server check`는 다섯 credential에서 migration 이름/checksum만 확인했다. 실제 새 `/tmp` DB와
TLS/SCRAM 설치 시험에서 API 역할의 `control.tenants` INSERT를 철회했는데도 `database_roles_ready=5`로 성공했다.
따라서 schema_migrations 읽기가 남아 있는 복원본의 다른 권한 누락은 이력 검사만으로 발견할 수 없다. 기존 snapshot v1은 데이터·회계
대조 계약이지 DB 역할/ACL 수용 계약이므로, 그 형식이나 옛 증거를 소급 변경하지 않는다.

## 기존 check 경로의 최소 보완

`verify_pilot_role`을 기존 `check` 및 `migrate` 뒤 runtime-role 확인에 연결했다. 별도 설치기·복구 승인기·회계기를
만들지 않는다. 각 process의 원래 credential을 사용하고 하나의 bounded REPEATABLE READ READ ONLY transaction에서
다음을 확인한다.

- 실제 current/session user와 설정의 principal, 현재 DB-owner와 migration principal 일치.
- 기존 다섯 LOGIN/INHERIT 역할의 비-superuser/non-CREATEDB/non-CREATEROLE/non-replication/non-BYPASSRLS 조건.
- runtime이 다른 네 배포 역할의 member가 아닌지 확인. INHERIT FALSE여도 SET ROLE 가능한 직접 membership을 거절한다.
- control USAGE 및 기존 모든 control table의 DML, sequence 권한, function EXECUTE와 migration 이력 SELECT.
- runtime의 control/public CREATE, fake_runtime schema 접근, DB CREATE, control table 소유·TRUNCATE/REFERENCES/TRIGGER,
  migration 이력 쓰기 권한이 없어야 한다.

현재 권한 검사이며 영구 lease가 아니다. 이후 DBA 변경을 고정하거나 미래 권한 변경을 방지한다고 주장하지 않는다.
검사 실패가 GRANT/REVOKE/migration/원장·Credit 변경을 실행하지 않으며 재접속·반복 검사도 자동 복구하지 않는다.
기존 명시 `migrate`의 provisioning 책임은 유지한다. 오류는 기존 CLI의 redacted 오류 경로를 사용한다.

이는 **기존 runtime 네 역할이 같은 control DML 폭을 갖는 계약**의 준비 검사다. process별 최소 table 권한 분리나
모든 PostgreSQL 권한/DDL/RLS의 완전한 보안 감사를 새로 수용한 것은 아니다. `/health/ready`의 기존 schema 의미와
복구 격리/process gate, 실제 GPU allocation/fence/release 조건도 변경하지 않는다.

## 시험과 증거 구분

새 `/tmp` PostgreSQL에서 실제 역할·권한 변경, TLS/SCRAM migrate → owner bootstrap → check, 16개 동시 읽기 검사와
read-only 기본 transaction, 다른 credential·DB-owner·role flag·member·권한 drift의 반복 거절을 검증한다.
새 fixture의 실제 custom dump를 `--no-owner --no-privileges --exit-on-error`로 별도 DB에 복원해 데이터 snapshot은
같지만 역할 검사는 거절함을 확인한다. 명시적인 기존 owner provisioning 후 역할 검사와 원래 데이터 대조가 다시
통과한다. 이 fixture는 실제 pilot DB 백업이나 사용자 GPU 비영 정산 증거가 아니다.

기존 오류 재현, 중간 48건, 최종 관련 회귀와 전체 collect-only를 합산하지 않는다. private harness의 긴 Unix socket
경로로 발생한 PostgreSQL 시작 실패도 별도 보존한다. 짧은 자기 job 경로를 사용했으며 제품 guard/시간 제한/시험
제외를 완화하지 않았다. literal collection·setup/call/teardown·JUnit·원래 process 종료·새 PG 정리를 대조한다.

최종 관련 **6파일143 수집·실행·통과/실패·오류·skip0·429 phase·exit0**이며 신규23건이다. 최종 전체는
**901파일27404 수집만·본문 실행0**이다. 중간48건은 합산하지 않으며 이전 소스의 전수27381 통과는 그대로 보존한다.
source2093 중 위 생산2/TEST1만 다르고 다른2090 source는 같다. 정적4/exit0, 새 PG pidfile0과 원래 시험 종료를
감사했다. private 감사68자료의 SHA는 `5971186b42f0b0ff18e24bc1aea73c1bc15b093fa1518ff1e8318f8543a22412`다.

## 배포 상태와 다음 작업

이번 생산 변경은 DB adapter와 CLI 두 파일이며 TEST 한 파일을 보완했다. SQL001..062·uv.lock·원본11·동결45와
기존 전체 회귀/공급 봉인을 보존한다. 클러스터·host·제품 DB·DB35·Unknown/Credit/slot 변경은 없다.
이미 배포된 image829와 Spark의 비활성 설치를 이번 코드가 포함된 것으로 재표기하지 않는다. 새 image/후보 label이나
반복 OS/driver/ALL·선택 observer는 만들지 않았다.

다음은 이번 최종 소스의 고정 전체 회귀와 검토된 공급 반영이다. 실제 P1-O3/R2-A는 원래 source/S1/current·내구
Raw/archive/headACK·유실/재전송/재시작, 적격 독립 allocation/end/fence/전체 FD-VMA, 같은 사용자 GPU/LWS 비영
중앙 정산과 지원 다중노드가 남는다. 옛 Unknown의 적격 복구 또는 구체적인 위험 분리 경로 없이 새 실행을 발행하지
않는다. 이어 동일 설치 P2 사용자·복구 여정과 고정 P3/RC·RPO/RTO·최종 안정 소스 전수를 수용한다.
**첫 배포판은 아직 미완료다.**
