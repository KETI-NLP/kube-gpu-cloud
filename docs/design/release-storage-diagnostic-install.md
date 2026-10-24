# 진단41의 공식 설치 선언·offline wheel·로컬 중앙 이미지 검증

2026-10-24 · 개발v0.829 후속/schema064 · 구현 기준 `e4ad6d59`.
[검증](../evidence/release-storage-diagnostic-install-2026-10-24.json) · [현재 상태](status.md).

## 구현과 유지한 경계

현재 공식 [설치 probe](../../packages/server/src/gpu_platform/entrypoints/release_install_probe.py)에
storage capture/decode/program/trace·history·사용자 view·wire/window와
[선언 검사](../../packages/server/src/gpu_platform/entrypoints/release_storage_diagnostic_probe.py)를
명시 추가해 필수 import를42→51로 확장했다. 임의 plugin/CLI 재귀 탐색은 하지 않는다.
과거 schema062의39 import·생성 probe **전체 bytes**·출력4개 key는 그대로다.
패키지/의존성/기존 전체 payload 검사 AST도 추가 부분을 제외하면 동일하다.

새 현재 전용 receipt는 명시 mode/profile/v4 window·41frame/361104byte·storage64행×32byte·
free entry/return 선언·factory 연결·기존35/37/39 frame·거절 mode와
진단 모델의 init=False/기본 False 경계를 검사한다. 64link 표기는 진단 계약의 선언값이며
실제 장착 수가 아니다. capture/actor를 생성하거나 host/GPU/DB를 열지 않는다.
등록된 개발 profile=True와 실제 source 신원/물리·정산 수용=False를 구분한다.
필수 key 누락/추가·bool/숫자 혼동·변조·비유한 값·잘못된 설치 경로를 거절한다.

[공식 설치 검증](../../scripts/verify_release_install.py)은 fresh wheel 환경 및 정확 image 결과에
같은 선언 receipt를 기록한다. 각 모듈의 실제 import 경로/SHA는 같은 고유 regular wheel
member와 비교하며 기존 source↔wheel↔전체 설치 payload 검사는 유지한다.
과거 전체 payload 검사가 새 파일 누락을 허용했다는 뜻이 아니라, 이번은 **명시 import와
선언 호환성**을 추가한 것이다. 중앙 usage/release·원장·Credit·권위 경로는 변경0이다.

## 실제 로컬 설치와 이미지

새 root는 `/tmp/gp-storage-install.jxvTZNAH`다. 고정된 기존 build tool161개를 읽기 전용으로
사용해 제품 wheel7개를 빌드했고 소스와 wheel의 **907파일 전체 SHA**가 같다.
SQL001..064·uv.lock·원본11·동결45와 이전 감사63/51/97/42참조를 보존·재검증했다.

Python3.12.3 새 wheel-only 환경에서 제품7·고정 의존 wheel31·CLI27·import51·복구help3·
pip check와 새 receipt를 실제 수용했다. 개발 dependency bridge/네트워크/외부DB0이다.
또 다른 새 /tmp 설치907파일 전체를 대조한 후 새 `-I -B` 독자3개에서 정상→설치 복사본의
LIMIT 변조 거절→원래 bytes 복구/동일 receipt 재수용을 확인했다. 원본 소스/wheel은
변조하지 않았으며 이는 GPU/센서/source 재시작 시험이 아니다.

같은 wheel을 공식 Containerfile·고정 local-v0350 base에서 pull=false/network=none으로
새 로컬 후보 image에 설치했다. 정확 config ID는
`sha256:76e777a875c15f9922a79d2d42efce52d9000a96d07c723296cdf3d09a02d4ba`,
태그는 `gpu-platform-pilot-runtime:local-v0829-storage41-a1ea3c2237a1`다.
registry digest가 아니다. label은 `e4ad6d59+storage41-a1ea3c2237a1`로
기준 commit+명시 payload overlay를 구분한다. 아직 커밋 전 bytes를 clean HEAD/RC로 표기하지 않았다.

Python3.12.14·nonroot10001·read-only·cap-drop ALL·no-new-privileges·network none·host mount0에서
공식 CLI27/import51/복구help3·pip check·전체907/같은 receipt를 실제 검증했다.
기존 로컬 image42개의 ID와 base layer prefix는 보존했다. Dockerfile의 기본 FROM ARG 경고1은
실제 사용한 명시 base 실패가 아니며 경고도 보존했다. image archive/ARM 실행·V6 재생성·
노드 반입/설치/롤아웃/RC 승격은0이다.

payload canonical SHA는
`a1ea3c2237a1906c726755b482ee444292619384045a651792cde7222a40f33f`다.
옛897 V6/설치 prefix·동결 원격15모듈 packet은 최신907 전체 release 증거가 아니다.

## 시험·실패 이력·검토

변경은 제품2모듈·scripts1·TEST8파일이다. 같은4289 소스 SHA의10전체파일
**562수집/562실행/562통과(신규114)**·1686 setup/call/teardown 통과·pytest/driver exit0이다.
JUnit25.576초/pytest wall28.16초·기존 FastAPI/Starlette 경고2이며 실패/오류/skip0이다.
새PG/SQLite/전체 프로젝트 수집·전수 실행0, 이전22/497을 새 통과 수에 합산하지 않는다.
핵심 [신규 시험](../../tests/test_release_storage_diagnostic_probe.py)과
[과거 AST/설치 시험](../../tests/test_runtime_pilot_install.py)은 새 선언의 제한된 차이만
명시 정규화한 뒤 원래 패키지/의존성/전체 payload AST와 과거062 probe bytes를 비교한다.

초기422는421통과/1실패였다. 새 검사에서 실제 KINDS 이름에 잘못 접두사를 붙인
구현 오류를 기존 producer 선언과 맞춰 수정했다. 수정 확인114는 예비다.
확장 회귀562의560통과/2실패는 기존 AST 시험이 허용된 현재 전용 추가 자체를 거절한 것으로,
그 추가만 명시 비교하고 나머지 AST/옛062 bytes는 그대로 보존했다. 확인2 뒤 코드를 고정해
최종562를 다시 실행했다. 초기/예비는 모두 보존·최종 가산0이다.

Ruff check/format·제품2모듈 mypy·diff 정적4명령은 통과했다.
scripts를 함께 지정한 최초 mypy는 기존 이중 module-name 문제로 중단됐다.
별도 explicit-package-bases 검사에서 기존 조건부 journey import의 no-redef2개가
현재/손대지 않은 기준 e4ad6d59 양쪽에 동일하게 재현됐다. suppress/부수 수정0이며
scripts mypy를 통과로 보고하지 않는다.

감사 `/tmp/gp-storage-install.jxvTZNAH/audit-result.json` SHA
`23e52dc0653d4a1c4bd634b0ede5b7f5c0ed2eb0a2a016a51b6839c1072b53df`/321참조가
원래 collection/phase/JUnit/PID/birth/terminal·실패·최종 source·설치/이미지·보존을 결속한다.
wheel 빌드 당시와 최종 소스의 차이는 기존 AST TEST1파일뿐이며 모든 제품/script bytes는 같다.
실제 BPF/link/GPU/source/DB·클러스터 작업0이며 Unknown/Credit/slot/역사 Raw·Gap을 건드리지 않았다.

문서 후 변경20파일·감사321참조·최종 비문서 SHA·요구사항268/원본hash11·상대 링크8156개·
fence 균형과 diff 검토를 통과했다. 검토 기록은 같은 root의 `review-result.json`이며
SHA는 `d1cc2158d17876d4c2717ffce915034b8787366f330e8d68911dea8716330a2f`다.

## 다음 필수 개발·시험

P1-O3/R2 공급 준비의 다음은 최신907 payload로 기존 native pair/V6 manifest·AMD/ARM 캡슐·
중앙 archive를 결속하고 공식 offline 설치/누락·변조/재시작 검증을 완료하는 것이다.
native code 변경이나 기존 ELF bytes를 새 하드웨어 검증으로 올리지 않는다.

실제64는 정확한 전달물/목적지 승인 경계와 현재 UID/boot/권한/영향 대조가 남는다.
기존62 승인/완료를 새64/원격15모듈에 확대하거나 거절된 전달을 재시도하지 않았다.
완료62·보호 notrace4·멈춤을 일으킨 GPU reset은 반복하지 않는다.
같은 실제 사용자/source/S1/Raw/archive/headACK·재전송/재시작/current와 적격 독립
GSP/backing/end/fence·기존 중앙 비영GPU 정산/다중노드가 필수다.
같은P2 offline/TLS/분리 DB/API·CLI·worker·복구와 P3 공동 복구/RPO-RTO/동시·in-flight/
고정 RC 최종전수가 남으며 **첫 배포판 미완료**다.
