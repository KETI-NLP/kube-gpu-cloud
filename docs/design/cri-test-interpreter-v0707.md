# v0.707 — 분리 작업트리의 CRI stdio 시험 인터프리터 보정

기준 `7e1d71d` / DB schema062. [실제 결과와 불변 원문](../evidence/cri-test-interpreter-v0707-2026-10-17.json). 첫 팀 배포판은 미완료이며 원래 CRI 실패의 원인은 여전히 미확정이다.

## 원인과 최소 변경

원본629의 독립39파일 순서 재현에서 `test_actual_elf_stdin_stdout_stderr_are_same_inherited_non_tty_channel`이 `FileNotFoundError`로 실패했다. 해당 작업트리에는 `.venv/bin/python`이 없다. 이는 원전수의 launch-owner line194 실패와 다른 환경 오류이며 원전수의 기존 통과/실패를 소급 변경하지 않는다.

현재 소스의 별도 새 작업트리에서도 동일 실패를 먼저 확인했다. TEST 한 함수의 subprocess 실행 경로를 저장소 `.venv/bin/python`에서 `sys.executable`로 바꿨다. pytest를 실제로 실행한 인터프리터와 동일한 환경을 사용하는 것으로, 새 환경 설치나 symlink 생성·성공 기대값 완화가 아니다. 실제 C ELF·원래 custody/journal 복원·stdin/stdout/stderr bytes·native create 한 번·환경 전달 검사는 그대로다.

생산 Python/Go·fixture/CLIENT·제한 시간·현재 권한/CAS·불변 이력·기존 중앙 usage/release/원장/Credit에는 변경이 없다. 원본629의 실행 작업트리와 고정 입력은 건드리지 않았다.

## 실제 로컬 검증

- 저장소 `.venv`가 없는 새 작업트리에서 수정 전 1수집/1실행/1실패, 수정 후 1수집/1실행/1통과다. 원래 실패 원문도 보존했다.
- 코드 고정 후 관련 `test_runtime_cri.py`·`test_runtime_cri_transport.py` 두 파일은 **128수집/128 call 실행/128종료/128통과·실패/오류/skip0**이다. raw collection/report/JUnit ID와 모든 phase·source1711 전후SHA를 대조했다. 단독 red/green을 128건에 가산하지 않는다.
- 변경 파일 lint/format·diff 검사 통과다. 전체681파일 **21492건은 수집만·새 전수 실행/통과0**, 기존 정규화 case 순서와 동일·신규 case0이다. 이전 mypy/다른 소스 통과를 이번 결과로 재표기하지 않는다.
- source1711 중 나머지1710개가 불변이다. SQL001..062/uv.lock·원본11/동결45·native·역사적 서명 원문/dump·oldGap/Unknown을 보존한다. 로컬 SQLite fixture만 사용했고 보존35DB·운영 DB/GPU 변경0이다.

## 실제 환경 확인과 남은 조건

GET-only 조회에서 같은 cluster/node UID·boot와 두 노드 Ready, 기존 제품 image690의 네 Pod Ready/restart0을 확인했다. 개발 sandbox의 DNS socket 거절을 클러스터 장애로 해석하지 않는다. 이 조회는 실제 사용자 API 여정·GPU 할당/종료/fence/전체 inventory·물리 반환·비영 정산 수용이 아니다. 마지막 제품 수용694와 후보697 철회 상태를 유지하며 새 배포0이다.

원본629의39파일 순서 재현/session48746은 [독립 종료 대조](../evidence/cri-ordered-prefix-closure-2026-10-17.json)를 완료했다. **1160수집/call/종료·1159통과/환경 오류1·오류/skip0**, pytest exit1이다. raw collection/report/JUnit·원래 순서·source1710 전후SHA를 대조했다. 마지막 module에서 목표 CRI 시험 다음에 wire escaping 시험이 있어, 실행기의 `collected[-1]` 가정은 잘못됐다. 실행기 AssertionError/exit1과 실제 pytest 환경 실패1을 분리하며 두 실패로 가산하지 않는다. 이미 종료된48746은 다시 poll/재시작하지 않는다.

목표 CRI 시험은 call 약7.95초에서 실제 통과했고 원래 factory 반환/node/bound와 Finish를 확인했다. 원전수의 실패 call 약7.45초와 시간만 비교해 timeout이라고 단정할 수 없다. 원본 작업트리에 `.venv`를 뒤늦게 추가하지 않았고 이 환경 실패는 현재 보정 소스로 소급 통과 처리하지 않는다. 이 TEST 보정과 목표 시험의 별도 정상 결과 모두 원래 line194 원인의 해결 증거가 아니다.

후속은 새 `/tmp` Go 진단 복사본에서 정상 경로의 로그 I/O를 제거하고 실패 단계만 기록하는 고정8회 관측이었다. 세 native 복사 파일에만 진단을 넣고 원래 helper/생산 소스·검사·제한 시간은 유지했다. 모두 원래 양성 시험 정상·native 오류 로그0이며 source1711 전후SHA가 같다. harness 종료0을 제품 회귀8통과로 채택하지 않는다. 실제 EINTR/timeout/peer/factory 실패의 원인은 여전히 미확정이며 진단 복사본을 배포하지 않는다.

다음 **CI/P1-O3:** 같은 원래 peer의 메시지 수신 중단·deadline/current/FD 정리 경로를 분리 재현하고 CRI 원인을 보정한다. [Go의 EINTR 주의사항](https://go.dev/doc/go1.14#runtime)과 고정 Go1.25의 표준 수신 구현은 조사 근거이지 이번 실제 EINTR 발생의 증거가 아니다. 원인을 정하기 전에 이를 추측으로 보정하거나 긴 순서/전수를 반복하지 않는다. 이어 고정 보정 소스 전수→새 공식 offline 후보/설치자 검토→같은 실제 사용자 GPU의 독립 allocation/end/fence/전체 inventory/host FD-VMA·S1/raw/archive/headACK/current→기존 중앙 비영 정산/지원 다중노드·진척/ETA·중지/drain→동일 설치P2/P3/RC다. 부분 통과로 후보를 승격하거나 과거 Unknown을 해제하지 않는다.
