# v0.332 — allocation 없는 CPU handler·원래 kernel caller와 CRI 연결

2026-10-05 KST, 기준 `12441a4` / v0.331 / DB schema062.
[검증](../evidence/runtime-sandbox-cri-v0332-2026-10-05.json)의 고정 source/terminal/JUnit/offline hash를 우선한다.
이번 P1-O3 구현은 CPU owner/plan 조립에 필요한 실행·인증 경로다. 기존 Python recipient/first factory는 아직
GPU-only이며 운영 CPU owner/Pod UID plan/installer·concrete permission/deadline provider를 설치한 것은 아니다.
이 경로를 기본 runc/default-positive provider나 실제 pause/GPU 수용으로 표시하지 않는다.

## 계약과 구현

`SandboxRuntimeHandler`는 기존 `OriginalSandboxMemberPreparation`의 accepted receipt/실제 CID에 묶인
`SandboxExecutionTarget`·bounded image/config/OCI·`ScopedRunc`·`RuntimeDispatchAuthority`를 받는다.
새 회계기나 journal 구현은 없다. 기존 guard/dispatch/signed journal의 intent→native I/O→result와 원래
creator lease를 그대로 사용한다. clock와 원래 shim 신원을 반드시 제공해야 하며 allocation/head/GPU device/
GPU deadline installer를 섞을 수 없다. native/current reader·preparation·CRI options·policy·target/custody와
원래 boot/shim을 고정하고 각 호출에 대조한다. fork는 기존 journal mutex에 들어가기 전에 거절한다.

`SandboxCRIShimAuthorizer`는 원래 installer가 보유한 `ProcessHandle`의 구체적인 FD만 복제한다. missing/closed
handle을 pidfd_open·새 PID·UID/socket discovery로 채우지 않는다. 원래 parent/child incarnation·ELF/정확한 argv/
cgroup/namespace와 실제 caller의 held PID object를 같은 existing lease에서 검사한다. **resolver 전에** 인증하고
current/신원/custody를 resolver/native/응답 I/O 전후에 다시 검사한다. close는 자신의 pidfd 복제만 닫으며 원래
handle/listener/journal/Unknown/회계는 보존한다.

NEW Create/Start는 기존 sandbox preparation/TLS graph와 명시적인 CPU native current의 permission/ownership/
source/독립 deadline/fence/시간 제한을 요구한다. 그 phase는 호출 전체에 고정된다. 해당 호출이 자체 Known
receipt를 만든 뒤에도 post-effect current를 Known 검사로 낮추지 않는다. 다음 독립 호출의 Known 재조회·
Owned kill/delete/State는 기존 dispatch의 현재 권한/소유권과 원래 journal을 요구하되 vanished NewAdmission
graph/source/spec를 다시 요구하지 않는다. 권한 철회는 Known/Owned에서도 거절한다. 시간 초과/신호/PID 인계
실패·effect 중 current 손실은 원래 Unresolved를 유지하고 재실행하지 않는다.

기존 `runtime_cri.invoke`는 정확한 두 handler 타입만 수용한다. 기존 CID/bundle/root/options·non-TTY fd0/1/2·
bounded State projection·PID 인계와 마지막 current 검사를 그대로 적용한다. `CRIServer`의 typed kernel
authorizer 집합에 CPU 타입을 추가하되 **기존 일반 callback port는 CPU handler를 수용하지 않는다**.
이 constructor가 first-request provisioning/key 생성/새 journal/positive 권한을 만드는 것은 아니다.
아직 original first factory/launch owner 조립이 없으므로 incoming CID만으로 이 handler를 만들 수 없다.

## 실패·경쟁·재시작 시험과 증거 수준

새 50건은 실제 local CPU C ELF/CRI argv/stdio/PID handoff/State/signed journal과 proc/pidfd/SCM_RIGHTS IPC를 쓴다.
이 ELF는 **runc가 아니고 컨테이너를 만들지 않는다**. central/TLS/Pod/boot/native permission/deadline/CNI/image
정책은 fixture다. `/proc`의 PID object 검사나 reply ACK가 allocation/fence/GPU 반환·정산 권위는 아니다.

시험은 정상 Create/Start/State와 Known reopen, 모든 CPU current 거절, resolver 전 외부 caller/target/FD/ELF/
argv 거절, 32경쟁의 native1회, 자기 Known 뒤 phase downgrade 거절, effect 중 current 손실과 Unresolved reopen,
timeout/신호/missing/bad PID, Known/Owned 권한 철회, GPU target/provider·missing handle/CRI/boot 거절, fork 중
원래 lock 진입 전 거절, 일반 callback 차단, 실제 original kernel IPC의 세 FD/응답 유실/같은 authorizer 재시작과
installer port 교체를 검사한다. journal reopen/같은 authorizer 재시작은 **전체 manager crash 복구가 아니다**.

최종 source6의 관련35파일 **수집/실행/통과1,406/1,406/1,406**, 실패/오류/건너뜀0이다.
비중복252/170/232/142/445/165 모두 terminal exit0이며 전체359파일8,719는 **수집만**이다.
JUnit/log/source/offline hash는 위 JSON을 따른다. 이번 pytest/새 /tmp PG/native controlfixture 잔여0·
무관한 pytest 관측0/변경0을 확인했다.
focused36 및 보완 후88은 최종 합계에 더하지 않는다. 관련 실행은 private devsafe Python3.12.3/development
`.pth` bridge, 수집/static/fresh offline은 `.venv` Python3.12.10이다. fresh wheel-only proof는 별도 설치·source
payload/새 타입/필수 인자 검증이며 native 설치 수용이 아니다. native Go/paired overlay는 unchanged로 이전
v0.330 증거이며 이번 재실행으로 표시하지 않는다. 역사 v0.330 간헐 실패의 근본 원인은 여전히 미확정이다.

## 다음 필수 조립과 실제 수용

다음 P1-O3는 **원래 daemon sandbox store/실제 CID·Pod UID plan에서 CPU source member를 등록하고,
post-mount 최초 kernel caller에서 이 CPU handler를 같은 기존 first factory/launch owner에 조립하는 것**이다.
원래 store image와 approved config/exact OCI를 공급하고 concrete CPU permission/current·독립 OS deadline/
kernel custody를 연결한다. 새 회계/journal/key·fake GPU0/allocation·기본 OCI 자동 승인/rewrite는 하지 않는다.
이번 이미 bound handler용 authorizer를 최초 provisioning 권한으로 올리지 않는다. 원래 holder/creator lease·
existing bootstrap/Known/Unresolved/Owned 복구와 전체 manager listener 수명·부하/지연/역사 실패 원인을 검증한다.
actual scoped CPU/GPU allocation effect/result/Open → 같은 offline 실제 GPU/LWS 비영 정산/다중 노드/진척·ETA/
중지·drain → P2 공식 API/CLI/worker 여정 → P3 장애/upgrade/backup/restore/RPO/RTO·고정 전체 RC다.

SQL001..062/uv.lock/원본11/동결45/역사 원문/모든 native Go source/manifests는 보존한다. 보존35DB 기동/
migrate0, actual pilot 접촉/host runtime/node/Secret/GPU/managed DB 변경0다. API 회귀는 새 `/tmp` PostgreSQL만 쓴다.
이미 승인된 같은 범위는 반복 승인하지 않는다. 첫 팀 배포판은 미완료다.
