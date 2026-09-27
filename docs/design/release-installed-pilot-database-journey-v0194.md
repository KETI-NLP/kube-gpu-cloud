# v0.194 installed-release pilot database journey

2026-09-27 KST. [현재 상태](status.md),
[검증 기록](../evidence/release-installed-pilot-database-journey-v0194-2026-09-27.json),
[남은 티켓](../handoff/sol-development/04-remaining-work.md)을 함께 본다.

## 범위

v0.193은 같은 완전 offline 설치에서 로컬 fixture Credit 정산까지 연결했지만 pilot 설정의 DB-owner migration과
process별 credential을 그 설치물로 실행하지 않았다. 이번 변경은 `verify_release_install.py`에 명시적인
`--run-pilot-database-journey` 깊이를 추가한다. 기존 user/execution depth와 동시에 선택할 수 없고 complete
dependency wheelhouse가 없으면 설치 전에 실패한다.

검증기는 새 `/tmp` PostgreSQL과 시험 전용 loopback TLS terminator를 만들고 설치된 새 venv의 console entry point만
사용해 다음 순서를 실행한다.

1. 실제 wheel7 manifest를 pilot config에 고정하고 `gpu-platform-deploy plan`으로 자동 migration과 local fixture
   seed가 꺼졌는지 확인한다.
2. DBA fixture가 비특권 LOGIN 5개와 migration principal 소유의 전용 DB를 만든다. 각 process는 서로 다른 0600
   DSN file로 같은 endpoint를 `sslmode=verify-full`과 pinned CA/SCRAM으로 사용한다.
3. 설치된 `gpu-platform-server migrate`가 SQL001..061과 runtime role grant를 적용한다.
4. 설치된 `gpu-platform-bootstrap apply`가 provider-independent OIDC graph, quota, 기존 Credit rate/binding/grant/
   budget/enforcement, user policy와 등록 agent를 한 원자 transaction으로 만든다. 같은 입력 재실행은 기존 receipt를
   반환하고 Grant·posting·audit를 중복하지 않는다.
5. 설치된 `gpu-platform-server check`가 다섯 credential 각각으로 exact migration name/checksum을 확인한다.
   migration과 check를 다시 실행하고 DB read-only snapshot이 변하지 않는지 확인한다.

추가 probe는 migration principal이 DB owner인지, 모든 role이 non-superuser/non-CREATEDB/non-CREATEROLE/
non-replication/non-BYPASSRLS LOGIN인지 확인한다. runtime role은 `control` 사용 권한은 있지만 DB/control schema
CREATE와 `fake_runtime` 사용 권한은 없다. 검증 SQL은 상태만 읽으며 bootstrap mutation은 기존 offline bootstrap과
Credit service가 수행한다.

## 실패 경계와 비밀

worker DSN을 `sslmode=disable`로 바꾼 설치 command는 config 검증에서 실패하고 TLS event를 추가하지 않아야 한다.
TLS terminator는 PostgreSQL plaintext startup도 거절한다. subprocess 출력은 DB명, principal과 password를 매번
검사하며 receipt에는 DSN·credential·tenant/project/agent identity가 없다. 긴 pytest 경로가 PostgreSQL Unix socket
한도를 넘긴 최초 실패 뒤 DB fixture만 짧은 전용 `/tmp/gp-pilot-db-*`에 두고 종료 시 제거하도록 고쳤다. 실제
offline 실행의 첫 receipt 저장 시도는 상대 경로를 계약대로 거절했고 같은 전체 실행을 절대 경로로 다시 수행했다.

이 TLS terminator는 Unix-only 개발 PostgreSQL 앞의 시험 도구이며 managed DB topology가 아니다. 선언된 OIDC와
controller version은 연결·조회하지 않았다. host account/systemd, API TLS listener, 실제 IdP, managed backup/WAL,
cluster/LWS/GPU, production accounting과 P3 RC 수용 근거가 아니다.

## 시험과 다음 단계

신규/확장 집중 시험은 **35/35**, pilot deployment·operating bootstrap·DB TLS 관련 묶음은 새 `/tmp` PostgreSQL에서
**76/76 통과**했다. 최신 전체 수집은 240파일·4,758건이며 전체 4,758건을 이번 단계에서 실행한 것은 아니다.
최근 전체 실행 기준은 v0.189의 4,706/4,706이다.

완전 offline 실제 실행은 dependency31+제품7 설치, module7, CLI23 뒤 TLS 연결 36회, schema061, distinct role5,
bootstrap/Grant/posting/audit 각 1회와 migration/check replay 불변성을 확인했다. 보존35DB·managed DB·cluster·host·
GPU·production accounting 접촉은 0이다.

다음 독립 로컬 티켓은 같은 설치물로 pilot API TLS listener와 네 runtime process의 preflight→start/restart→
`/health/live`·`/health/ready`를 distinct DB role 및 시험 OIDC에 연결하고, 기존 service bundle→격리 install root→
reconcile receipt를 package-to-process 여정으로 검증하는 것이다. 실제 전용 managed DB/host 또는 P1 authority 입력이
확보되면 해당 live 수용을 우선한다.

