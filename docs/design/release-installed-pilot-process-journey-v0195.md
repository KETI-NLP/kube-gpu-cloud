# v0.195 installed-release pilot process journey

2026-09-27 KST. [현재 상태](status.md),
[검증 기록](../evidence/release-installed-pilot-process-journey-v0195-2026-09-27.json),
[남은 티켓](../handoff/sol-development/04-remaining-work.md)을 함께 본다.

## 범위

v0.194는 완전 offline 설치물의 pilot TLS DB migration/bootstrap/check를 닫았지만 그 설치의 bundle/install-root와
실제 API·worker process를 연결하지 않았다. 이번 변경은 `verify_release_install.py`에 상호 배타적인
`--run-pilot-process-journey` 깊이를 추가하고 v0.194 DB 여정을 그대로 선행한다.

같은 새 venv의 실제 `gpu-platform-deploy`로 네 process preflight와 process별 account projection을 계산하고
`gpu-platform-systemd-bundle/v2`를 생성·재검증한다. 내구 install-root를 초기화하고 bundle install/동일 operation
replay, `expected-current=none` CAS activation/replay, recovery/status 불변을 실행한다. DB·cluster·service manager에
접촉하지 않는 bundle/install receipt의 경계는 유지한다.

그 뒤 systemd를 가장하지 않고 원본 pilot config로 설치된 `gpu-platform-server` process를 직접 실행한다.

1. common/user-serving/scope worker는 먼저 각각 `--once`로 빈 queue를 처리한다.
2. pilot TLS API와 세 worker 장기 process를 동시에 시작해 모두 살아 있는지 확인한다.
3. DB만 중지한 동안 같은 pinned TLS API의 `/health/live`는 200을 유지하고 `/health/ready`는 503으로 닫혀야 한다.
4. DB 재시작 뒤 ready 200 복구를 확인하고 네 process를 모두 종료한다.
5. 동일 네 process를 다시 시작해 live/ready와 process 생존을 재확인한 뒤 종료한다.

OIDC JWKS와 user-serving/scope cluster origin은 이 여정 전용 loopback sentinel 하나에 고정한다. idle process가 외부
adapter에 접촉하면 sentinel count가 증가해 실패한다. 실제 실행은 contact 0이었다. API health는 기존 공개 계약인
`{"status":"ready","profile":"pilot"}`을 사용하며 schema061 exactness는 선행 installed check와 readiness 내부 검사에
묶는다.

## 경계와 실패 처리

isolated bundle은 서로 다른 service account 4개를 **선언**하지만 account를 생성하거나 credential ownership을
적용하지 않는다. install-root activation은 배포 선택 receipt일 뿐 unit materialization, systemd reconcile 또는 process
기동 증거가 아니다. 실제 process는 verifier가 직접 시작했으며 receipt에 두 사실을 별도 필드로 기록한다.

DB outage는 liveness와 readiness 의미를 분리할 뿐 작업 release, 물리 GPU 반환, fence, Unknown Credit·quota·slot
해제 근거가 아니다. worker queue가 비어 있었으므로 cluster/LWS/GPU 사용자 실행·정산 증거도 아니다. OIDC provider는
선정하거나 호출하지 않았다. managed DB, 실제 host account/systemd/journal/backup·restore와 P3 RC는 미수용이다.

첫 실제 offline 시도는 script-mode orchestration import가 package 경로만 사용해 제품 설치 전에 실패했다. 실행
형태별 조건부 import를 추가했다. 첫 process 통합 시험은 공개 ready body에 존재하지 않는 `schema_version` 필드를
기대해 실패했고 기존 health acceptance 계약과 동일한 최소 body로 수정했다. 성공 receipt에는 DSN, password,
tenant/project/agent identity가 없다.

## 시험과 다음 단계

신규/확장 집중 시험은 **49/49**, release install·service accounts·install-root·pilot deployment·bootstrap·DB TLS·
API health 관련 묶음은 **122/122 통과**했다. 최신 전체 수집은 241파일·4,772건이며 전체 4,772건을 이번 단계에서
실행한 것은 아니다. 최근 전체 실행 기준은 v0.189의 4,706/4,706이다.

완전 offline 실제 실행은 dependency31+제품7·module7·CLI23, schema061/role5/기존 bootstrap 뒤 isolated bundle4,
preflight4, worker once3, API+worker4의 start/restart 2 cycle, DB outage ready fail/recovery와 external contact0을
확인했다. 보존35DB·managed DB·host service·cluster·GPU·production accounting 접촉은 0이다.

다음 독립 로컬 티켓은 이 installed v2 bundle을 process별 account가 있는 격리 host root에 materialize하고 기존
host-install→service reconcile→API health receipt를 실제 설치 process 증거와 결합해 성공·부분 실패·재시작·rollback을
검증하는 것이다. 그 다음 승인된 실제 pilot host/managed DB에서 동일 receipt chain과 journal/backup 책임을 수용한다.
실제 전용 P1 authority 입력이 먼저 확보되면 P1-O3/P1-V1/V2를 우선한다.
