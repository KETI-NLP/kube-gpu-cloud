# v0.226 NRI 동기화 완료와 소켓 lease 원복 결합

2026-09-28 KST. [현재 상태](status.md),
[검증 기록](../evidence/nri-s1-synchronized-socket-session-v0226-2026-09-28.json),
[남은 티켓](../handoff/sol-development/04-remaining-work.md)을 함께 본다.

## 목적과 범위

v0.205의 소켓 lease는 apply와 same-inode 원복을 각각 내구화했지만, observer가 Register/Configure/final
Synchronize 응답을 마쳤다는 사실과 원복 시점을 하나의 재시작 가능한 결정으로 묶지 않았다. 단순 socket connect,
Pod 종료 또는 API404를 완료 증거로 쓰지 않기 위해 `nri_s1_socket_lease_session.py`를 추가했다.

이번 구현은 로컬 Unix socket과 합성 NRI peer에서만 검증했다. 실제 pilot host socket, Kubernetes 객체, GPU,
managed DB와 중앙 회계를 변경하지 않았다. ready/decision/final receipt의 모든 authority·release·accounting 필드는
false이며 기존 observation outbox, 중앙 usage/release, 원장과 Credit 경로를 대체하거나 복제하지 않는다.

## 계약과 내구 순서

root helper의 `coordinate-prepare`는 exact registration digest, source ID/epoch/revision, node UID/boot ID,
attempt ID, socket device/inode/uid/gid/mode/ctime, 정책과 1~30초의 절대 UTC deadline을 mode0600
`socket-lease-session-plan.json`에 O_EXCL+fsync로 고정한다. 기존 v0.205 SQLite lease도 아직 Prepared/head-zero인지
대조한다. plan이나 registration, boot, socket/policy가 달라지면 apply 전에 닫힌다.

observer는 기존 outbox에 Register와 Configure를 기록하고 final Synchronize callback을 내구 기록한 뒤 그 응답을
보낸 경우에만 `session.ready`가 된다. 그 다음 source UID가 registration/source/node/boot, NRI session ID,
outbox sequence/head와 ready 시각을 `nri-runtime-ready.json`에 O_EXCL+fsync한다. Configure만 받았거나 EOF/Gap인
session은 ready 파일을 만들지 않는다.

`coordinate-run`은 plan 파일 flock으로 경쟁 coordinator를 직렬화한 뒤 다음 순서를 지킨다.

1. deadline·boot·registration·socket CAS를 다시 검사하고 v0.205 lease를 한 번만 적용한다.
2. exact source UID가 쓴 private ready receipt를 plan window와 identity에 대조한다.
3. `ReadyObserved`, `TimedOut`, `ReadyInvalid` 또는 `ApplyOutcomeUnknown` 결정을 먼저 O_EXCL+fsync한다.
4. 결정 뒤 crash해도 재시작은 apply를 반복하지 않고 같은 inode의 원래 권한만 복원한다.
5. Restored/Original/current/durable이 모두 참일 때만 final receipt를 쓴다. 경쟁 replay는 같은 receipt를 읽기만 한다.

ready 성공은 NRI runtime 동기화 완료 사실일 뿐 allocation/fence 권한이 아니다. timeout, 잘못된 ready, apply syscall의
불확실성은 accepted=false로 보존된다. 원복 CAS가 실패하면 final receipt를 만들지 않으며 운영자가 retained journal과
현재 socket을 조사해야 한다.

## 검증과 실제 실행 전 조건

정상 ready→결정→원복, timeout, invalid ready, deadline 전 apply 차단, apply chmod 실패와 unknown 재시작,
결정 직후 crash와 원복 재개, 두 coordinator 경쟁, final replay, Configure/Synchronize/EOF와 CLI 위임을 검사했다.
집중 **51/51**, 전체 NRI+사용자 LWS **676/676**가 통과했다. 처음 제한 sandbox의 Unix socket bind EPERM 16건은
제품 실패와 분리했고 socket 허용 환경에서 재실행했다. 현재 전체 **5,088건은 수집만** 했으며 최신 전체 실행은
v0.224의 5,070/5,070이다. agent mypy84, compileall, Ruff/format과 offline wheel 빌드 및 새 모듈 포함도 확인했다.

클러스터에 보존된 v0.206 image ID `0eddcaa1…574d`는 이번 v0.226 소스를 포함하지 않는다. 다음 actual 단계는 현재
source로 새 offline image를 만들고 독립 inspect/SBOM/취약점·license gate를 통과한 exact digest만 workstation1에
import해야 한다. 이어 새 user LWS/source/attempt의 registration과 socket metadata를 다시 고정하고, 영향 범위를
명시적으로 대조한 짧은 actual lease에서 raw/head/ACK·Gap/replay/restart를 수집한다. 그 결과는 기존 P1-O3
authority provider와 중앙 settlement에만 넣는다. 사용 가능한 지원 GPU면 P1-V2를 진행할 수 있으며 H200은 이 단계의
필수 조건이 아니다.
