# task-file capacity TEST adapter 보정

## 범위와 원인

v0.822는 `d15e757`에서 분리한 기존 저장소 작업트리의 TEST1파일 보정이다. 생산 소스는 `9e6d4f9`/schema062 그대로다. 원래 전수 실행이 main을 읽는 동안 main의 HEAD·작업 트리·source2065를 고정했다. 원래 전수와 watcher가 실제 종료하고 전체 감사·봉인·실패 ID 대조를 통과한 뒤 `2963b82`를 main에 fast-forward 통합했다.

원래 전수의 `test_task_file_capture.py` 7건 중 정상 읽기와 `[read]` 실패 주입 2건이 `SimpleNamespace`의 `_capacity` 부재로 실패했다. 같은 literal ID 2건을 원래 소스에서 재실행해 같은 `AttributeError`를 확인했다. 생산 `_TaskFileCapture.sample()`은 원래 native의 `_capacity()`를 호출하고 실제 native는 소유권/고정 profile 검사를 가진 상속 구현을 사용한다. TEST adapter만 옛 interface에 머물렀다. 생산 검사를 없애거나 capacity 상수/fallback으로 대체하지 않는다.

## 구현과 검증

TEST adapter에 `_capacity()`를 구현해 원래 `_TaskFileNative.CAPACITY`를 반환한다. 정상 읽기의 호출 횟수1을 확인하며 capacity 거절을 새 실패 사례1건으로 추가했다. 첫 실패는 시도를 소비하고 두 번째 sample은 거절하며 원래 wake→file 역순 Owned 정리는 유지한다. 현재성 거절은 capacity 접근 전이며 기존 부분 설치·구성 교체·중복 진입 검사도 유지한다.

별도 저장소 작업트리의 원래 상대 경로로 **8건 수집·실행·통과(신규1), 실패/오류/skip0**다. 별도 작업트리의 agent/evidence/server 모듈에서 실제 import했으며 literal collection·24개 setup/call/teardown·JUnit·pytest/driver exit0을 대조했다. lint/format/diff3검사도 통과했다. source2065 중 TEST1파일만 다르고 다른2064파일은 같다. private 예비8/최종8과 원래 실패2 재현을 새8 또는 전수에 합산하지 않는다.

private `/tmp/gp822-regression.qvDPRpzx`의 `task-file-worktree-audit.json`은 종료된 관련 자료64개의 bytes/SHA, 원래 실패 재현, 시험 PID 종료와 자기 새 /tmp fixture의 PG pidfile 잔여0을 대조했다. audit script SHA `9fc65037`, result SHA `bbbe938d`, 작업트리 source manifest SHA `4c772e77`다. 이 예비 감사 당시 실행 중이던 나머지 전수 자료는 봉인하지 않았고, 아래 최종 종료 후 별도로 봉인했다. [기계 판독 증거](../evidence/task-file-capacity-fixture-2026-10-21.json).

## 전수 실행은 별도

원래 main `d15e757`/source2065 SHA `a0fec873`에서 전체882파일26878건을 수집하고 고정8shard로 모두 실행했다. 최종 결과는 **26876통과/TEST2실패·오류/skip0**다. 각 interpreter의 literal collection·전체3phase·JUnit·8개 원래 driver exit를 대조했다. shard6만3359실행/3357통과/위2실패·exit1이고 나머지7shard는 exit0이다. 예비7·이전394·실패 재현·private/브랜치/통합 후8 반복을 합산하지 않는다.

2026-10-20 21:05:17 UTC에 원래 coordinator와 watcher의 실제 종료를 확인한 뒤 `audit_full.py`(`d463bde0`/result `9c40a21c`)가 source2065·SQL62·uv.lock actual bytes·원본11·동결45·이전211봉인과 자기 process/새 /tmp PG pidfile 잔여0을 대조했다. uv.lock89377byte/SHA `f19e81db`는 원래 commit과 같다. `seal_full.py`는 닫힌 원문179개를 봉인했다(result SHA `0a3511a4`). `check_integration_gate.py`는 전체 실패 ID가 보정2건과 정확히 일치함을 확인했다. 조용함·소요 시간에 따른 재시작/신호는0이다. 초기 부분 snapshot은 private checkpoint와 기계 판독 증거의 이력으로 남긴다.

전체의 옛2실패와 보정 후8통과는 서로 다른 TEST 소스다. 옛 전체가 녹색이라고 표기하거나 이8건을 전체 통과 수에 더하지 않는다. **최종 안정 source의 전체 회귀는 별도 잔여**다.

보정 commit `b70e7c8` 뒤 별도 작업트리에서 **전체882파일26879건을 새로 수집만** 했다. 생산 모듈도 작업트리에서 import했으며 source2065를 전후 대조했다. `test_task_file_capture.py`만7→8건이고 다른881파일의 사례 수는 같다. 각 interpreter의 literal ID를 보존하며 UUID 등 가변 parameter를 지우거나 서로 같은 ID로 정규화하지 않는다. phase0·pytest/driver exit0이며 **전수 실행/통과0**이다. private `fix-collection-audit.json`은 종료된14자료와 원래 PID 종료·새 /tmp fixture의 PG pidfile 잔여0을 대조했다. 감사 script SHA `035db6dc`/result `669708aa`다. 원래26878 전수를 대체·재시작하지 않았다.

통합된 main `2963b82`에서 원래 상대 저장소 경로로 다시 **8건 수집·실행·통과/신규1·실패/오류/skip0·lint/format/diff3 통과**를 확인했다. main의 agent/evidence/server 모듈 import·literal ID/24phase/JUnit·source2065를 대조했다. `audit_integrated.py`는 종료된 새20자료, 원래179와 이전211봉인·SQL62/uv.lock/원본11/동결45, 감사 시점 관련 process/새 /tmp PG pidfile 잔여0을 대조했다(script SHA `6e605f75`/result `1d3c267e`). 생산 변경0이며 원래 source2065 중 다른2064파일은 같다. 문서 검증·검토·최종 커밋 후 대조는 이 감사 뒤 별도로 기록한다.

## 실제 수용과 다음 개발·시험

이번 gp822 실제 cluster 작업은 기존 승인 환경의 읽기 전용 identity/status 15명령뿐이다. 같은 cluster·두 노드 Ready와 제품4 Deployment desired/ready1·image718을 관측했다. GPU 모듈 버전을 새로 실행 확인한 것은 아니다. Secret 원문·host exec·새 GPU/hook/권한/설치·node import/rollout·업무 source/Unknown/Credit/slot/정산 쓰기0이며 DB35 시작/접속/migrate/신호0이다. 마지막 업무 group 상태는 v818의 이전 관측으로, 이번 현재 상태로 바꾸어 쓰지 않는다.

원래 전수 종료·감사·TEST 보정 통합·관련 재검증은 완료했다. 다음 필수 P1-O3/R2-A는 exact580 적격 inventory/physical backend와 원래 실제 source/S1/current/내구 Raw/archive/headACK·선행 witness·독립 allocation/end/fence/전체 FD-VMA다. 이어 같은 사용자 GPU/LWS 비영 중앙 정산·지원 실제 다중노드→동일 설치P2의 offline/TLS/분리DB·공식 API/CLI/worker 여정→고정P3/RC·최종 안정 source 전수다. TEST/LOCAL·ACK·Pod 종료는 실제 물리 권위가 아니며 완료 OS/ALL 거절/선택 진단을 반복하지 않는다. **첫 팀 사용 배포판 미완료**다.
