# v0.223 최신 wheel의 offline 설치·정산·복구 여정

2026-09-28 KST. [현재 상태](status.md),
[검증 기록](../evidence/current-offline-release-journey-v0223-2026-09-28.json),
[남은 티켓](../handoff/sol-development/04-remaining-work.md)을 함께 본다.

## 발견한 release gate 회귀

v0.222의 최신 제품 wheel 7개와 보존된 hash-pinned dependency wheel 31개를 source bridge 없이 새
`/tmp` venv에 설치해 disposition 복구 여정을 재수용했다. 첫 실행은 설치 probe에서
`installed release distribution changed`로 닫혔다. 실제 wheel에는 v0.205가 추가한
`gpu-platform-nri-s1-socket-lease` console script가 있었지만 `verify_release_install.py`의 고정
entry-point 계약과 총계는 v0.199의 23개에 머물러 있었다.

verifier의 agent entry-point 목록에 socket lease를 추가하고, 별도 숫자 상수 대신 계약 목록의 합으로
고유 총계를 계산하게 했다. 시험은 7개 package `pyproject.toml`의 실제 `[project.scripts]`와 verifier
계약 전체가 같음을 대조한다. 현재 계약은 module 7개·console entry point **24개**다. 이후 package
script가 늘거나 빠지고 verifier 갱신이 누락되면 source-level 시험과 실제 설치 probe 양쪽에서 닫힌다.

## 최신 설치·사용자·회계·복구 실행

수정 뒤 같은 현재 wheel bytes로 완전 offline 설치를 재실행했다. dependency31, 제품 wheel7, module7,
console entry point24/24와 `pip check`가 통과했다. 설치된 entry point만 사용한 새 `/tmp` PostgreSQL
여정에서 schema migrate/bootstrap, API·CLI, worker 6회 재시작, 기존 중앙 admission/settlement·원장·
Credit을 실행했다. fixture 회계는 실제 변경됐지만 production accounting은 변경하지 않았다.

동일 populated fixture의 actual custom `pg_dump`를 별도 새 `/tmp` PostgreSQL에 실제 restore하고 source
snapshot과 candidate DB가 같음을 확인했다. 합성 external/current authority로 reconciliation과
disposition bundle을 만들고 candidate restart 뒤 재검증했으며 normal process, credential 발급,
execution dispatch gate는 전후 모두 닫혀 있다. 실제 current authority나 독립 restore observer,
off-host custody, managed DB, 물리 GPU 반환은 수용하지 않았고 risk/blocker 0을 활성화 권한으로
바꾸지 않았다.

첫 수정 후 제한 sandbox 실행은 24개 CLI 검사까지 통과한 뒤 Unix socket 거절로 임시 PostgreSQL
`pg_ctl`이 시작되지 않았다. 제품 판정에서 제외하고 남은 process/directory 0을 확인한 뒤 socket 허용
환경의 새 fixture에서 최종 여정을 실행했다.

## 시험과 판정

- release install focused **57/57 통과**, 경고2
- install/user/populated/disposition 및 pilot DB/process/host/recovery 관련 **153/153 통과**, 경고2
- 현재 전체 **5,070건 수집만** 수행
- 최신 전체 실행은 v0.219의 **5,069/5,069**이며 이번 code/test 변경 뒤 5,070건 전체 실행은 아직 아니다
- Ruff 전체, format 783파일, packages/scripts/tests compileall, OpenAPI·PodResources/NRI proto,
  offline lock57 통과

최종 private receipt는 mode0600·5,166 bytes였고 SHA256을 evidence JSON에 기록한 뒤 wheel·receipt·collection
log를 포함한 exact `/tmp` parent를 삭제했다. 보존35DB, cluster, host account/systemd, managed DB, GPU,
production accounting 접촉은 0이다. H200은 이 offline gate에 필요하지 않다.

이는 최신 P2/P3 로컬 설치·복구 기반을 다시 통과시킨 것이며 P2 live pilot 또는 P3 release candidate
수용은 아니다. 다음 필수 live 순서는 credential 회전과 exact import 승인→actual node image/smoke→
새 LWS/source/socket lease→기존 settlement·현재 GPU P1-V2다. 이어 실제 pilot host/managed DB/API·CLI·
worker와 backup/restore, 원격 CI를 수용한다.
