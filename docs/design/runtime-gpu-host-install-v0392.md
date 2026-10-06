# v0.392 CID 전 원래 parent 생성·SELF creator 배치

2026-10-07 KST, 기준 `cb0a81c`/개발 v0.392/DB schema062.
[검증](../evidence/runtime-gpu-host-install-v0392-2026-10-07.json), [상태](status.md),
[필수 티켓](../handoff/sol-development/04-remaining-work.md),
[parent 현재성](systemd-gpu-parent-v0391.md),
[원래 root 설치](runtime-gpu-kernel-install-v0390.md)를 함께 확인한다.

## 설치 순서와 기존 journal 재사용

parent/creator 설치는 사용자 CID보다 앞선다. target/CID-bound RuntimeDispatchJournal에
이미 일어난 host 효과를 소급 기록하거나 가짜 target을 만들지 않는다. 기존 S1InstallJournal의
동일 `s1-install.sqlite` scope/events/hash chain/불변 trigger에 두 역할의 HostIntent/HostKnown을
추가한다. 새 DB/테이블/키/소유권 서비스/회계기는 없다. 기존 SQL001..062와 uv.lock은 불변이다.

GPUHostPlan은 cluster/node/boot, 원래 S1 attempt/manifest digest, 실제 installer SELF와
원래 PID1의 birth/UID/GID/실행파일/cgroup/namespace를 묶는다. CID/member/grant가 없다.
SELF와 PID1은 root 및 같은 PID/user namespace여야 한다. mount view 차이는 명시적으로
유지하며 invoking thread의 view를 검사한다. 실제 host cgroup namespace와 cgroup2 root
inode1·원래 held FD/현재 경로도 검사한다. private cgroup namespace의 `/`는 host root가 아니다.

순서는 기존 모든 Kubernetes CREATE 응답 → parent HostIntent → parent HostKnown →
creator HostIntent → creator HostKnown → 원래 SELF pidfd 캡처다. host 기록 이후 Kube 효과를
뒤에 삽입하지 않는다. 각 intent/response는 BEGIN IMMEDIATE CAS로 기록되고 동일 plan/역할의
동시 intent에는 하나만 IntentDurable을 받는다. 나머지 호출은 재생성 권한을 받지 않는다.
scope/hash/head를 매번 검증하고 returned 상태는 deep copy다. Known의 exact replay만 멱등이다.

기존 snapshot/create_progress/durable_status는 host Unknown도 반영한다. host 기록이 있을 때만
`host_installation_pending=true`를 덧붙이며 이는 host 수명/정리가 남았다는 뜻이다. 두 Known을
기록해도 unit을 종료한 것은 아니므로 true가 유지된다. no-host legacy wire는 그대로다.
기존 Kubernetes UID rollback_review는 host 기록이 있으면 S1HostCleanupRequired로 거절한다.
Kube 정리만으로 host 소유권/정리/물리 반환을 완료한 것처럼 보이지 않게 한다.

## 원래 PID1의 닫힌 효과와 readback

인증된 기존 private PID1 socket/peer pidfd/승인된 OS ELF codec을 사용한다. 기존 DeadlinePlan
포트는 계속 read-only다. GPUHostPlan 전용 trusted 설치기만 생성된 이름에 StartTransientUnit을
호출한다. mode는 `fail`, auxiliary unit/ExecStart/요청 PID 목록/임의 argv는 없다.
parent는 기존 scope-bound managed `.slice`, creator는 plan digest-bound `.scope`다.
creator 속성은 Description, Slice=exact parent, Delegate=true, PIDs=[현재 installer SELF]다.
같은 포트에서는 역할별 dispatch를 효과 전에 deny-only 기록한다. 새 포트에서도 기존 S1
Unknown이 있으면 matching metadata를 조회해 채택하거나 다시 StartTransientUnit하지 않는다.

[systemd cgroup interface](https://systemd.io/CONTROL_GROUP_INTERFACE/)와
[transient 설정 원문](https://github.com/systemd/systemd/blob/main/docs/TRANSIENT-SETTINGS.md)의
slice/scope/PIDs 계약과 대조했다. `mode=fail`은 **unit 이름 충돌**에 대한 조건이지 PID 소속의
CAS가 아니다. 따라서 두 효과 모두 새 single-threaded/childless installer SELF만 허용한다.
creator/daemon을 먼저 캡처한 뒤 이동하거나 다른 process/PID 목록을 넘기지 않는다. source/RPC/
worker thread·daemon child 시작보다 먼저 배치해야 한다. 이 초기 순서의 공식 startup wiring은
아래 미완료 항목이다. 기존 프로세스의 프로필을 변경해 이 조건을 흉내 내지 않는다.

accepted `/job/N`은 완료 증거가 아니다. 기존 `/unit/...` typed validator는 넓히지 않고 job
응답만 별도 닫힌 decoder로 검사한다. 이어 exact Unit Id/Description/nonzero InvocationID,
active/substate, Slice/Scope.ControlGroup, 실제 원래 cgroup identity를 읽고 반복 검사한다.
creator는 이동 후 SELF 신원이 **cgroup 하나만** 계획대로 달라졌는지도 확인한다. init/peer/view/
root/원래 SELF를 IO 전후 재검사한다. 두 역할의 invocation 재사용도 거절한다.
최초 readback은 Known 기록과 함께 보존하며, 복구 readback은 그 retained inode/invocation을
사용한다. 현재 matching inode를 새 원래 pin으로 재캡처하지 않는다.

## 실패·복구·효과의 한계

intent 기록 실패 전에는 효과가 없다. intent durable 뒤 reply 유실, accepted create reply 유실,
readback timeout/신원 불일치, Known 기록 전 유실은 Unknown을 보존한다. 타임아웃은 read-only
대기를 끝낼 뿐 intent/hold/Credit/호출 slot을 해제하지 않는다. Known 기록 후 reply 유실은
같은 원래 process/boot/birth와 invocation/inode를 재검사해 무효과 Known 조회할 수 있다.
단순 readback 실패를 실제 fence/정리/반환으로 바꾸지 않는다.

creator_handle은 두 durable Known/current가 있어야 original SELF KernelProcessHandle을 준다.
기존 OriginalDaemonProcess/OriginalDaemonCreator와 같은 kernel handle 타입이며, caller는 이 새
handle만 소유한다. 설치기는 borrowed manager/journal을 닫거나 unit을 stop/detach하지 않는다.
kernel root installer/issuer/기존 source Open/outbox/head/ACK 및 중앙 usage/release·원장·Credit을
대체하지 않는다. 결과의 allocation/물리 반환/정산 flag는 모두 false다.

동일 살아 있는 owner의 metadata port 재열기는 전체 owner 소실 복구가 아니다. 다른 birth/
실행파일/namespace/new matching daemon으로 Known을 채택하지 않는다. readback의 반복 표본은
모든 시간의 원자 snapshot/ABA 보장도 아니다. root Ready나 이 두 unit의 존재는 GPU grant가 아니다.

## 승인과 실제 운영 영향

기존 hostPID/AppArmor Unconfined/SYS_CHROOT·SYS_PTRACE·SYS_ADMIN/RO host root/RW platform-parent
승인은 유지하며 반복 요청하지 않는다. 이 구현의 실제 효과는 원래 PID1에 두 transient unit을
만들고 **새 installer SELF만** 기존 Pod cgroup에서 전용 scope로 옮기는 것이다. 기존 daemon/
사용자 task/서비스/GPU FD를 옮기거나 종료하지 않는다. Pod 종료가 이 host scope를 정리한다는
가정도 하지 않는다. 공식 수명/원래 owner 복구/host unit 정리 수용이 먼저 필요하다.

이번 actual 단계는 초기20:14:55/최종20:25:46 UTC GET-only/exec0으로 원래 cluster/두 node UID·boot/helper의
RO mount를 재확인한 것뿐이다. 실제 unit 생성/SELF 이동/BPF 부착/GPU 집행·반환·정산은 없다.
actual image350/payload9b8e9c8/native pair365는 그대로다. 이전 FD census는 갱신하지 않았다.
보존35DB/host/NET/RBAC/DB/Unknown 변경0이며 local DB는 새 /tmp fixture만 사용한다.

## 다음 필수 개발·시험

P1-O3 공식 pre-CID startup이 이 host 설치기→원래 creator/daemon→root installer/issuer를
직접 조립하도록 연결하고 전체 owner 소실/host 수명·원래 unit 정리 절차를 구현·시험한다.
운영 CRI/native/OS-current·driver/FD-export와 승인된 지원 GPU/멀티노드 호환성을 실제로 대조한다.
이어 actual 신규 access/철회/deadline/race/restart/전체 context 반환→same 적격 실행의 기존
중앙 비영 정산/지원 멀티노드→동일 actual P2 공식 offline 사용자 여정→P3 복구/RPO/RTO/고정 RC다.
Unknown 재발급·새 tenant/회계기·일반 system.slice fallback·선택 기능으로 우회하지 않는다.
현재 첫 배포판은 미완료다.

## 최종 고정 검증 결과

관련44파일1,815 수집/실행/통과·실패/오류/skip0·비중복506/364/369/576·원래 네 Popen exit0·
source1,236 전후 동일·662.880초다. 전체411파일10,307은 수집만/전체 회귀 실행·통과0이다.
새 wheel-only347/347·unique347·제품 module350 새 prefix·development product bridge 없음이다.
fresh offline7/31/27entrypoint/603payload·공식 로컬 API/CLI/worker 재시작6/dump restore와
원래 호스트 clean mypy527/Ruff·format1,067·보호63/11/45/native62/history를 통과했다.
초기 namespace setup/응답 identity 필드 보정 전 실패·예비·TEST selector coverage 오류·sandbox 정적 오류는
검증 자료에 별도 보존하며 최종 관련/설치 수에 합산하지 않는다. actual 수용은 위 경계 그대로다.
