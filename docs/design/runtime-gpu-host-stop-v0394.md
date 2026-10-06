# v0.394 원래 creator scope의 내구 종료 복구

2026-10-07 KST, 기준 `096fa09`/DB schema062.
[이전 공식 조립](runtime-gpu-host-runtime-v0393.md), [현재 상태](status.md),
[필수 티켓](../handoff/sol-development/04-remaining-work.md).

## 구현 범위

원래 host/runtime owner가 없어도 독립 설치자가 승인한 외부 cleanup actor가 같은 원래 S1의
Known creator scope만 종료할 수 있도록 연결했다. 새 actor는 UID/GID0, 같은 boot/PID·user
namespace이며 원래 managed parent 밖에 있어야 한다. 다른 mount view는 기존 private manager
정책에 따라 검사한다. 원래 creator·daemon을 새 owner로 채택하거나 새 daemon을 생성하지 않는다.
`OriginalGPUHostStop`은 같은 인증된 PID1 private stream, original peer pidfd, 원래 unit
Description/InvocationID/ControlGroup와 보존한 cgroup inode를 효과 전에 반복 검사한다.

같은 `s1-install.sqlite` events/hash chain/BEGIN IMMEDIATE CAS에 다음 순서를 기록한다.

```text
original creator Known → Subscribe → HostCreatorStopIntent
→ StopUnit(original creator, fail) 한 번 → HostCreatorStopJob
→ 같은 원래 stream의 exact JobRemoved → HostCreatorStopResult
```

JobRemoved는 닫힌 `uoss` signature, 같은 creator 이름, accepted job path와 uint32 ID,
정해진 여섯 result만 받는다. 실제 신호가 StopUnit 응답보다 먼저 도착해도 bounded queue로 보존한다.
다른 unit의 job은 후보가 아니며 충돌·잘못된 shape·한도 초과는 거절한다. callback 예외는 C 경계를
넘기지 않는다. 관찰 중에도 actor/peer/view 현재성을 재검사하며 재연결·system bus fallback은 없다.

참조한 공식 계약은 [systemd Manager XML](https://raw.githubusercontent.com/systemd/systemd/main/man/org.freedesktop.systemd1.xml),
[sd-bus signal match](https://raw.githubusercontent.com/systemd/systemd/main/man/sd_bus_add_match.xml),
[process](https://raw.githubusercontent.com/systemd/systemd/main/man/sd_bus_process.xml)이다.
`fail`은 pending job 충돌 조건이지 InvocationID의 원자 비교-종료 CAS가 아니다.
외부 특권 주체가 검사와 StopUnit 사이에 같은 이름의 unit을 교체하지 않는 승인된 설치 소유 범위가
필요하다. 이 조회 조합을 독립 allocation/fence로 격상하지 않는다.

## 유실·경쟁·재시작

동일 S1 intent winner만 한 번 dispatch한다. intent 기록 응답이 유실되면 재개하더라도 재종료하지
않는다. accepted StopUnit reply가 유실되거나 cleanup actor 전체가 사라져 원래 JobRemoved를
잃으면 Unknown을 유지한다. 404/GC/현재 matching unit/다른 관찰자를 근거로 완료하지 않는다.
같은 살아 있는 actor가 accepted job과 원래 listener를 보유한 경우만 Job/Result 기록 유실이나
늦은 원래 신호를 무효과 보완할 수 있다. terminal result는 다른 actor가 무효과 조회할 수 있다.
negative result도 Known job 결과일 뿐 성공·반환은 아니다. 실패/timeout 뒤 자동 재신호·SIGKILL은 없다.

stop intent는 기존 host installer의 새 admission/current를 차단하는 deny-only marker다.
모든 native/member 실행의 독립 fence를 완성한 것은 아니다. 기존 daemon startup/stop Unknown,
GPU claim/root slot, 원문, parent/BPF/app unit, 예약·Credit·호출 slot은 그대로 남는다.
같은 중앙 usage/release·원장·Credit/source/outbox/head/ACK를 사용하며 새 DB/table/키/회계기는 없다.

## v1 보존과 새 v2 종료 정책

새 host request는 `gpu-platform-original-gpu-host-install/v2`와 닫힌
`termination_profile=creator-term-only-v1`을 명시한다. 새 creator scope에만
KillMode=control-group, KillSignal=SIGTERM(15), SendSIGKILL=false,
TimeoutStopUSec=5,000,000을 설정한다. parent와 기존 앱/GPU unit의 정책은 바꾸지 않는다.
기존 v1 request의 필드/Description/digest/creator 이름/생성 속성은 정확히 보존한다.
동일 digest 아래 속성 의미를 바꾸지 않는다. 복구는 현재 실제 kill 정책도 재검사하며 다른 정책의
기존 scope를 자동 변경하거나 종료하지 않는다. TERM을 무시하는 프로세스를 강제로 지우지 않는다.

## 운영 진입점과 영향

새 console entrypoint/의존성 없이 다음 private module CLI를 제공한다.

```text
python -m gpu_platform_agent.runtime_gpu_host_stop --stop-creator PRIVATE_FILE
```

이전 닫힌 journal/manager/daemon config를 private 파일로 읽고 기존 S1 read-only snapshot과
동일 directory/database inode custody를 확인한 뒤 writable로 다시 연다. 이력이 바뀌거나 같은
bytes의 다른 S1 파일로 교체되면 host 효과 전에 거절한다. original PID1·OS library와 설치
소유 scope는 독립 설치 입력으로 승인돼야 한다. 일반 tenant API에서 actor/target을 선택하지 않는다.
opaque 오류만 출력하며 비밀이나 config 원문은 출력하지 않는다.

적용 시 영향은 원래 creator scope 내부 프로세스에 대한 명시적 SIGTERM과 같은 S1 쓰기다.
parent 밖 existing workload·GPU FD를 이동/종료하지 않는다. parent/app unit/BPF 정리는 별도
기존 Owned 경로와 실제 반환 증거가 필요하다. 기존 host 권한 조합은 반복 승인하지 않는다.
이번 증분에서 실제 PID1 unit 생성·종료/BPF 부착/GPU 효과는 수행하지 않았다.

## 증거 수준과 다음 필수 작업

실제 local AF_UNIX/libsystemd typed codec와 SQLite를 사용하지만 PID1/root/unit stop 양성은
명시적 TEST projection이다. JobRemoved done은 해당 creator stop job 성공일 뿐 물리 GPU 반환,
재실행 fence, 사용자 LWS 중앙 정산, 전체 owner/host/GPU 정리 복구 수용이 아니다.
[최종 검증 기록](../evidence/runtime-gpu-host-stop-v0394-2026-10-07.json)은 고정 source의
관련 실행/통과와 전체 수집만, wheel-only/로컬 offline/actual GET-only를 분리한다.

다음 P1-O3는 운영 CRI/native-current/member 공급과 기존 Owned 복구의 parent/root/app 수명
연결·실패/경쟁/전체 owner 재시작 시험이다. 승인된 같은 실제 노드의 영향을 확인해 GPU 집행·철회·
전체 반환→같은 적격 중앙 비영 정산·지원 멀티노드→동일 실제 P2 공식 사용자 여정→P3
장애/복구/RPO/RTO/고정 RC와 최종 전체 회귀를 수용한다. 첫 배포판 미완료다.

## 최종 고정 검증 기록

새 DB/table/키/소유 store/회계기/console entrypoint 없음·기존 중앙 usage/release·원장 경로 유지다.
고정 source1,243·관련48파일 **1,932 수집/실행/통과**·실패/오류/skip0이다.
비중복689/387/470/386·원래 네 Popen exit0·소스 전후 동일·628.944초다.
전체414파일 **10,383은 수집만**이며 전체 회귀 실행/통과0이다. 예비/초기/설치 수는 합산하지 않는다.
새 wheel-only464/464·unique464·제품 module360 새 prefix·development product bridge 없음이다.
fresh offline7제품/31의존성/27entrypoint/607payload·새 /tmp PG의 공식 API/CLI/worker 재시작6/
dump restore와 Ruff·format1,074·원래 개발 인터프리터 비증분 mypy531·보호63/11/45/native62/history 통과다.
실제 local AF_UNIX/libsystemd 신호·typed codec/SQLite를 사용하되 PID1/root/unit stop 양성은 명시적 TEST다.
JobRemoved done은 creator stop job 성공일 뿐 GPU 물리 반환/독립 fence/중앙 정산 증거가 아니다.
actual21:17:18 UTC GET-only/exec0·원래 UID/boot/Ready2/helper 재확인·보존35DB/host/NET/RBAC/DB/Unknown 변경0다.
