# v0.196 installed-release isolated pilot host journey

2026-09-27 KST. [현재 상태](status.md),
[검증 기록](../evidence/release-installed-pilot-host-journey-v0196-2026-09-27.json),
[남은 티켓](../handoff/sol-development/04-remaining-work.md)을 함께 본다.

## 범위

v0.195는 같은 offline 설치의 bundle/install-root와 실제 API·worker process를 직접 연결했지만 host materialization,
service reconcile, API health의 내구 receipt chain은 만들지 않았다. 이번 변경은 상호 배타적인
`--run-pilot-host-journey`를 추가하고 v0.194 DB→v0.195 process 여정을 그대로 선행한다.

설치된 `gpu-platform-deploy`가 생성한 v2 bundle과 서로 다른 네 account를 `/tmp` mode0700 격리 host root의
passwd/group에 고정한다. 제품의 기존 host installer가 unit4와 credential source를 materialize하고 동일 operation
재전송을 replay한다. 이어 같은 새 venv의 설치 Python이 기존 service reconcile·API health 모듈을 불러 실제
materialized unit과 credential bytes로 API·worker4를 기동한다.

로컬 service-manager adapter는 unit의 `ExecStartPre`, `ExecStart`, `LoadCredential`을 파싱하고 materialized
credential을 격리 runtime 디렉터리에 projection한다. generated pilot config뿐 아니라 serving catalog/scope 등 중첩
JSON credential의 `/run/credentials/<unit>/...` 참조도 같은 격리 디렉터리에 투영한다. unit fragment SHA와 실제
process 생존을 기존 service receipt에 넣고, 제품의 pinned-leaf TLS probe를 composition wrapper로 호출해 기존 health
receipt를 만든다. 이 adapter는 systemd나 실제 UID 전환을 가장하지 않는다.

## 성공·경쟁·재시작·rollback

첫 host apply, service reconcile, health accept는 같은 operation replay가 효과를 반복하지 않음을 확인한다. 성공한
service 뒤 `expected-current=none` stale CAS도 process 접촉 전에 거절한다. 네 process를 다시 reconcile해 실제
stop/start하고 새 service receipt에 대해 health를 다시 수용한다.

두 번째 reviewed bundle은 account 이름만 바꾸어 첫 bundle과 다른 digest를 갖는다. host CAS로 후보를 적용한 뒤
user-serving worker start 실패를 주입한다. 기존 service reconciler가 이미 시작한 process를 모두 중단하고
`current_running_bundle_sha256=null`, `last_known_healthy=첫 bundle`, `rollback_required=true`를 내구 기록해야 한다.
그 뒤 첫 reviewed bundle을 새 host operation과 후보 digest CAS로 다시 적용하고 replay, service reconcile, 실제 TLS
health를 수행한다. 최종 host/service/health current는 모두 첫 bundle을 가리킨다.

완전 offline 실제 실행은 dependency31+제품7, module7, CLI23, schema061/role5를 선행했고 actual process preflight와
start를 각각14회, 성공 service cycle3회, health acceptance3회와 TLS probe6회를 확인했다. idle OIDC/cluster sentinel
contact는 0이다. 최종 private receipt SHA-256은
`53bba5eec3e17f7e90c809c255d0598f6ac0aa17ecbdf11d4f33713b3786956e`이다.

## 경계와 실패 기록

격리 passwd/group의 account는 **해석**됐지만 개발 host에 account를 만들지 않았고 process는 현재 verifier 사용자로
실행됐다. local adapter는 기존 ServiceManager protocol을 호출했지만 systemd, daemon-reload, enable, journal에는
접촉하지 않았다. 따라서 제품 service receipt가 존재해도 실제 pilot host·systemd·UID/GID credential isolation 수용은
아니다. managed DB, 실제 IdP, cluster/LWS/GPU, production accounting, 물리 반환/fence, P3 RC도 미수용이다.

첫 시험에서 host-only 분기 한 곳이 process orchestration을 건너뛰어 수정했다. 다음 시험은 generated serving catalog
안의 systemd credential 경로를 투영하지 않아 preflight가 닫혔고, 중첩 JSON credential까지 투영하도록 수정했다.
기본 sandbox가 `/tmp` PostgreSQL Unix socket bind를 거부한 실행은 환경 실패로 분리하고 승인된 로컬 fixture 실행으로
재검증했다. 첫 offline 성공 실행은 상대 output 경로를 안전 규칙이 거부해 영수증을 쓰지 않았으며 절대 private 경로로
전체 여정을 다시 실행했다. 어느 실패도 보존 DB·실제 host·cluster·GPU·production accounting을 변경하지 않았다.

## 시험과 다음 단계

host/process/DB/install 집중 시험은 **67/67**, 기존 host install·service failure/recovery·health CAS와 deployment 관련
묶음은 **173/173 통과**했다. 경고는 각 실행에서 기존 deprecation2건이다. 최신 전체 수집은 244파일·4,790건이며
전체 4,790건을 이번 단계에서 실행한 것은 아니다. 최근 전체 실행 기준은 v0.189의 4,706/4,706이다.

다음 독립 로컬 티켓은 이 installed host/service/health receipt를 기존 journal acceptance, backup custody,
restore-drill handoff/reconciliation과 연결해 package→복구의 성공·부분 실패·재시작·rollback을 검증하는 P3 묶음이다.
전용 실제 pilot host와 managed DB가 준비되면 현재 account·root/systemd 영향 범위를 재확인하고 동일 chain을 실제
service identity, journal, backup 책임으로 수용한다. 실제 P1 authority 입력이 먼저 확보되면 P1-O3/P1-V1/V2를
우선한다.
