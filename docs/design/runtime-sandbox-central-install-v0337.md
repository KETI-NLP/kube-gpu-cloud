# v0.337 — CPU 최초 중앙 조회와 서명 bootstrap 복구 연결

2026-10-06 KST, 기준 `914ffde` / DB schema062.
[검증](../evidence/runtime-sandbox-central-install-v0337-2026-10-06.json)을 함께 확인한다.

## 실제로 보완한 연결

v0.336의 중앙 CPU 권한 API는 이미 존재하지만 CPU handler는 생성 시 current reader를 고정한다.
생성 뒤 중앙 wrapper를 추가하면 그 원래 구성 검사와 충돌한다. 이번에는 **같은 first factory에서 claim
전에 최종 NewAdmission을 읽고, 같은 authority를 만든 뒤 handler 생성 전에 중앙 wrapper를 연결**한다.
원래 post-mount caller/pidfd/namespace·creator lease·current native 권한·image/OCI·clock 검사는 유지한다.
중앙 I/O 뒤 native/caller/current를 다시 읽는다. GPU factory나 새 회계/권위/key/claim을 만들지 않는다.

`create_sandbox(..., permission_remote=...)`는 accepted preparation의 **같은** typed remote만 받는다.
CPU peer는 원래 held shim identity에서 유도하며 incoming task/factory가 지정할 수 없다.
deferred inputs/source launch factory는 기존 닫힌 입력 또는 같은 remote를 더한 닫힌 입력만 받는다.
명시적인 기존 native-only provider/fixture 계약은 보존하지만 실제 설치의 중앙 연결 완료로 해석하지 않는다.
새 설치 경로는 이 typed input을 공급해야 하며 중앙 API만의 성공은 native deadline/실행 허가가 아니다.

기존 signed bootstrap 안의 선택 `sandbox_permissions`는 profile/reference/원래 peer hash/고정 origin/
transport-kind만 보존한다. bearer·CA 내용·양성 권위·provider callback은 저장하지 않는다.
reference는 같은 CPU member/receipt/CID/OCI/policy/target/custody를 묶는다. origin은 기존 fixed-origin
transport의 주소이며 HTTP는 loopback만 허용한다. first factory에서 transport/origin/kind를 pin하고,
CPU central mask는 조회 전 같은 바인딩을 재검사한다. alias/different origin으로 자격을 보내지 않는다.

서명 descriptor가 있는 CPU bootstrap 복구는 같은 원래 preparation/remote와 정확한 descriptor를
필수로 받는다. omission/callback/different remote/peer/reference/origin/kind·GPU 혼합을 거절하며 원래
journal을 새로 만들거나 결과를 재실행하지 않는다. handler를 만들기 전에 같은 wrapper를 복구한다.
authority 생성의 I/O/lease 사이 목적지가 변경될 수 있으므로 복구 전 descriptor 대조에 더해 wrapper 생성
뒤에도 서명 descriptor와 재대조한다. origin/kind 변경은 native 효과나 bootstrap/journal 재작성 없이 거절한다.
legacy descriptor 없는 CPU bootstrap은 기존 native-only 계약을 유지하며 descriptor를 사후 추가하지 않는다.
같은 origin에서 credential은 회전 가능하나 매번 현재 auth/operator/project 권한을 재검사한다.
recovery-only/Known/Owned는 vanished NewAdmission을 재입장시키지 않고, 새 실행은 계속 차단한다.

## 실제 시험과 증거 수준

최종 source7·관련18파일/6개 비중복 shard, 전체364파일8,908 **수집만**을 분리한다.
최종 관련 수집/실행/통과는 **757/757/757**·실패/오류/건너뜀0이다. 95/142/227/178/27/88 모두 terminal exit0며
새31은 합계에 포함한다. terminal/JUnit/log hash는 검증 자료를 따른다. Ruff/format7/mypy5·fresh offline
wheel7/dependency31/console27·wheel-only10module/570payload와 CPU 권한5module·보호 검증도 통과했다.
새 시험은 실제 local API/auth/UoW·새 `/tmp` PG·C ELF/pidfd·서명 claim/bootstrap/journal·원래 Go
source/Connect/first authorizer를 사용한다. native permission/source/deadline/Pod/TLS는 fixture다.
Go/C ELF·TEST rootfs rename을 실제 pause/runc/GPU/OS deadline 설치나 정산 수용으로 승격하지 않는다.
32경쟁 한 claim, 중앙 유실/ceiling/nonce·I/O 뒤 native/current/origin 변경, 같은 journal Known/Unresolved,
복구 reader 누락/교체, 같은 목적지 자격 철회/복원, signed descriptor 손상과 source 전달을 검사한다.

초기 focused28는 26통과/실패2다. TEST remote를 deepcopy해 thread lock 복사에 실패했고,
잘못된 origin 거절은 되었지만 bootstrap 오류 분류가 불일치했다. 원문은 보존하고 보완했다.
focused2의3실행/2통과/실패1은 새 source TEST에서 원래 Go manager fixture 선택이 빠진 문제였으며
명시적으로 선택한 focused3의1통과로 확인했다. 최종 합계에 더하지 않는다.
그 뒤 초기 고정 source의 관련755/755통과를 확인했지만 검토에서 복구 중 origin/kind 변경 경쟁을 발견했다.
결정적 부정 시험2/2실패로 그 틈을 재현하고 wrapper 후 재대조로 보완한 focused2/2통과를 확인했다.
초기755와 모든 focused 결과는 변경된 최종 source의 회귀 합계에 더하지 않으며 원문/source hash를 보존한다.

프로세스 종료 점검은 **시험을 실행한 같은 escalated host**의 `/proc`/PID namespace에서 한다.
이전 v0.336의 ordinary shell 점검은 isolated shell 범위였으며 host-wide 증거로 소급 사용하지 않는다.
현재 별도 host-wide 재확인은 이전 v0.336 및 초기 v0.337 fixture 잔여0·새 `/tmp` PG0,
무관한 pytest1 관측/변경0이었다. 최종 시험 뒤 같은 host(PID1 systemd/PID namespace 확인)의 새 종료 점검에서도
이번 pytest/native fixture·새 /tmp PG 잔여0·무관한 pytest 관측1/변경0을 확인했다.
이전 raw 증거는 수정하지 않고 범위 한계/새 점검을 별도 기록한다. 무관한 프로세스는 종료하지 않는다.

SQL001..062·uv.lock·원본11·동결45·역사 원문·native Go/manifests를 보존한다.
actual pilot/host runtime/node/GPU/Secret/managed DB 변경과 보존35DB 기동/migrate는 없다.

## 다음 필수 구현: 독립 OS deadline와 CPU 설치의 준비/실행 분리

현재 GPU `DeadlinePlan`은 allocation-bearing RuntimeTarget를 요구하고 OCI는 그 service 하위 cgroup이다.
CPU OCI는 `/gpu-platform/pause-<CID>`로 별도 고정되어 있어 GPU timer metadata를 CPU에 붙이는 것만으로
독립 집행을 증명할 수 없다. 또한 CPU first factory는 claim **전에** independent deadline current를 요구하는데,
기존 OS installer는 이미 있는 signed journal을 요구한다. 이것을 fixture true나 다른 journal로 우회하지 않는다.

다음은 allocation 없는 원래 CPU identity/CID의 deadline plan·정확한 CPU cgroup binding을 기존 OS reader/
installer/journal/bootstrap에 연결하고 **효과 없는 준비 custody와 실제 Create/Start 허가를 분리**하는 것이다.
원래 caller/source·현재 중앙/native permission/ownership·boot/clock·불변 claim/plan을 준비 때도 유지하고,
실제 실행은 retained 원래 invocation·정확한 cgroup·독립 OS 집행/current/fence 검사를 통과해야 한다.
unit/result 유실·철회·경쟁·재시작·helper/Owned stop을 같은 journal에서 검사한다. 원래 OCI를 자동 승인/
rewrite하거나 진단 timer·없어진 process/unit를 실제 deadline/반환 권위로 사용하지 않는다.
concrete native current reader와 실제 설치/CPU native client reply/caller 수명·원래 manager 전체 복구,
역사 Finish/enrollment 실패 RC 부하·지연 수용은 여전히 필수다.

이어 actual GPU allocation/effect/result/Open·사용자 LWS 비영 정산·다중 노드/진척·ETA/중지/drain,
같은 offline P2 공식 API/CLI/worker 여정, P3 실제 장애/upgrade/backup/restore/RPO/RTO·고정 전체 RC를
수용한다. 첫 팀 배포판은 미완료이며 같은 승인/완료한 CPU 중앙 first·restore 연결은 반복하지 않는다.
