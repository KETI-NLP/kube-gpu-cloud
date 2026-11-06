# 기동 전 중단의 원래 S1 재실행 거절

2026-11-06 · 기반 `7a8cbe83` / v0.829 / schema068.
[현재 상태](status.md) · [중앙 보존 참조](incident-custody-installed-supply.md) ·
[검증](../evidence/incident-native-retirement-2026-11-06.json).

후속 [두 노드 실제 공급과 공식 거절/재생](incident-native-installed-denial.md)을 완료했다.
아래 로컬 증분 당시의 미공급 표시는 이력이다. 새 설치의 지원 S1 gate는 거절했으나 옛 바이너리 전체의
fence나 장치 재수용·최종 사고 결정으로 해석하지 않으며 GPU2/Credit780μC Unknown은 유지한다.
후속 [커널 S1 파일 쓰기 차단](incident-original-S1-write-fence.md)은 옛 writer에 대한 제한된 파일 차단
모듈과 실제 새 TEST 파일2개를 검증했다. 원래 파일 적용·현재 GPU 종료/장치 재수용 수용은 아직이다.

현재 사고의 중앙 attempt retirement를 원래 FIRST/S1의 **새 host intent 거절**에 연결했다.
로컬 구현과 실패·경쟁·재시작 시험은 완료했다. 실제 두 노드에서는 기존 기록만 읽었으며,
새 코드 공급과 거절 표식 발행은 아직 하지 않았다. 이는 실제 종료·장치 재수용·물리 반환의 증명이 아니다.

## 거절 계약과 구현

새 agent 모듈 `gpu_platform_agent.incident_native_retirement`의 `retire`는 기존 관리자 자격으로
정확한 deployment의 incident/custody API를 GET한다. 현재 요청·계획·custody SHA, 원래 group/attempt,
중앙 retirement/quarantine, node/boot/native attempt와 원래 bootstrap-ready 전체 bytes를 대조한다.
원래 template·S1 header/head·metadata bytes/SHA·디렉터리 inode/owner/mode도 결속한다.
서버가 참조를 보존했다는 사실을 원문 검증이나 반환 권위로 승격하지 않는다.

원래 S1만 `existing_only`로 연다. 동일 SQLite `BEGIN IMMEDIATE` 안에서 host operations가 비어 있고
원문/head가 그대로인지 검증한 후 `incident-native-retirement.json`을 exclusive/0600으로 최초 생성한다.
짧은 쓰기를 처리하고 파일·부모 fsync, 경로/FD 신원, 현재 권한/응답·boot·원문을 다시 확인한다.
S1 SQLite 원문·불변 이력·기존 키는 바꾸지 않고 중앙 POST·회계 쓰기도 하지 않는다.

S1의 새 host intent도 같은 writer lock 안에서 표식을 검사한다. 따라서 먼저 intent가 기록되면
retire는 거절되고, 먼저 표식이 생기면 새 intent는 거절된다. bootstrap의 새 시작 검사와 FIRST
activate/start에도 연결했으며, 기존 응답 기록·원래 정리·역사적 조회를 막지 않는다.
이 직렬화는 지원 FIRST/S1 경로의 새 host intent에 대한 것이지 모든 커널 실행의 포괄적 fence가 아니다.

부분·외부·symlink·hardlink·디렉터리 표식도 새 시작을 거절한다. 이를 수리·삭제·교체해 재시작을
허용하지 않는다. 완전하고 정확한 동일 표식만 재인증 후 fsync/readback 재생할 수 있다.
발행 후 권한 철회·응답 유실·fsync 실패는 성공으로 표시하지 않으며 보수적인 거절 상태를 보존한다.
`status`는 역사적 metadata 조회만 제공한다. 모든 반환·fence·장치 재수용·정산 권위 필드는 false다.

## 운영 순서와 적용 한계

공식 모듈은 `retire|status`, 원래 `--startup-file`, 새 private `--output`을 받는다.
retire에는 `--original-ready`, `--deployment-id`, 정확한 `--server`, `--token-file`과 기존 TLS pin을 사용한다.
root와 `/var/lib/gpu-platform`의 기존 journal만 허용하며, CLI 출력에는 표식 SHA와 권위 false만 낸다.
자격 값을 명령행/채팅에 넣지 않는다. 구체 옵션은 모듈 `--help`로 확인한다.

이 명령을 현재 노드에서 바로 실행한 것은 아니다. 기존 source-bound 설치의 옛 S1/FIRST 코드는 표식을
검사하지 않으므로, 먼저 같은 설치에 검증한 모듈과 호출 경로를 공급해야 한다. 표식만 쓰고 native fence가
됐다고 보고하지 않는다. S1 operations가 이미 있거나 원래 pin/boot가 달라지면 이 경로를 적용하지 않는다.
정상 반환의 과거 pin이나 기존 최종 사고 결정의 kernel-transition/장치 근거를 대신 생성하지 않는다.

## 실제 읽기 전용 확인

기존 사고 `0cd14f4c-a948-416f-8b8f-c7006296eaac`, group
`cc0faedb-57e3-4c1d-a9ff-fde8e68c402c`의 공식 설치본 CLI GET3개를 확인했다.
기존 두 helper UID와 boot를 고정한 뒤 root의 원래 S1을 read-only로 읽었다.
두 metadata 총24,576바이트의 SHA·header/head·디렉터리 pin은 보존 참조와 같았다.
operations0과 관리 parent 경로 부재도 관측했지만, 어느 쪽도 실제 반환/차단 근거로 해석하지 않았다.
새 거절 코드 설치0·표식0·호스트 쓰기0·GPU 호출0이다.

같은 중앙3 Ready/사용자 worker0·4 Deployment/Secret UID·gateway2/binding·guard2를 보존했다.
READ ONLY35테이블은 전후 동일하며 GPU 예약량2/Credit780μC Unknown과 이전 종결 사고도 그대로다.
새 source·키·BPF·서비스·driver·reset·reboot·DB migration은 없다. 정책 삭제 재시도/우회도 없다.

## 시험과 다음 필수 작업

관련8전체파일 **263수집/실행/통과·신규44·실패/오류/skip/중복0·경고2**다.
실제 로컬 SQLite/파일/fsync/경쟁과 새 `/tmp` PostgreSQL API를 사용했다. 호스트/GPU 선언은 TEST이며
실제 클러스터 반환 수용이 아니다. 수집/JUnit ID 일치·2,473 source SHA 불변·fixture DB 종료를 검증했다.
Ruff/format7파일·mypy4파일을 통과했다. 예비 결과는 더하지 않으며 이번 전체 저장소 수집/전수 실행은0이다.

초기 전체 실행은225통과·시험 fixture의 가상 root/FD 문제5실패·삭제된 `/tmp` Go cache 참조33오류였다.
운영 검사를 약화하지 않고 해당 TEST projection과 보존된 offline Go cache 경로를 보정한 뒤,
전체8파일을 다시263통과했다. 초기 신규 시험의 단언/스레드 사용 보정과 private 읽기 어댑터의
입력 형태/import 오류도 예비 진단으로 남겼고 최종 통과 수에 합산하지 않았다.

다음 **P1-O3/R2**는 같은 source-bound 설치에 거절 경로 공급·실제 원래 시도의 거절 검증,
원래 기동 전 종료 및 현재 자원 회수/장치 재수용의 적격 근거를 연결하는 것이다.
그 뒤 기존 독립 중앙 결정·원자 회계/감사로 해당 보류만 처리한다. 이 단계 전에는 Unknown을 유지한다.
이후 같은 GPU 정상 계산·원문/headACK·실제 종료/차단·비영 정산·지원 다중노드 P1,
동일 설치 P2와 P3 비영 원장 복원·운영·고정RC/최종 전수로 마친다. 선택 기능이나 재차 driver 연구를 추가하지 않는다.
