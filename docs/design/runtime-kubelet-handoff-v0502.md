# v0.502 — 원래 전환 기록에서 fresh FD/기존 v4 whole 최초 기동으로 연결

schema062. [직전 전환/원복](runtime-kubelet-transition-v0501.md),
[기존 route 파일](runtime-kubelet-route-v0498.md),
[현재 상태](status.md), [남은 티켓](../handoff/sol-development/04-remaining-work.md),
[검증 기록](../evidence/runtime-kubelet-handoff-v0502-2026-10-09.json).
작업 일자는 한국 시간 2026-10-10이며 증거 파일명은 UTC 2026-10-09다.

## 계약과 구현

새 startup profile, observer/source, S1 journal, 중앙 회계기나 SQL을 추가하지 않는다.
기존 transition 모듈의 `OriginalKubeletRouteHandoff`가 installer 전용 deny-only guard다.
같은 creator의 기존 v4 whole 최초 listener/host/execution/frontend/Owned 경로를 재사용한다.
별도 bootstrap credential wire를 복제하지 않고 기존 private startup 파일을 기존 `_Custody`로 유지한다.

`runtime_kubelet_transition serve --directory PRIVATE_OPERATION --inputs PRIVATE_INPUT`은
실제 UID/GID0·고정 host·closed JSON을 검사하고 기존 `--serve-kubelet`을 같은 프로세스로 호출한다.
serve inputs의 필드는 정확히 `profile`, `kubelet`(`fd`, `identity`), `startup_file`이다.
profile은 기존 `gpu-platform-kubelet-route-transition/v1`이고 startup_file은 기존 v4 private 파일의 절대 경로다.
fd 번호는 현재 프로세스가 실제로 보유하고 있는 pidfd다. PID/경로를 찾아 열거나 옛 listener를 인수하지 않는다.
일반 inspect/serve 호출에 부분 handoff 인자·inspect handoff·다른 profile을 허용하지 않는다.

guard는 원래 route directory pin/plan/body/history·원래 activate intent/exited 기록·현재 published inode/bytes·
원래 defaults/clusterUID/nodeUID/boot·같은 endpoint를 대조한다.
명시적으로 공급된 fresh incarnation이 옛 incarnation과 다르고 parent PID metadata/ELF/cgroup/namespaces/UID/GID가 같은지 검사한다.
parent PID metadata는 supervisor incarnation/실제 재시작 증거가 아니다. exited 기록만으로 새 kubelet이 존재한다고 추정하지 않는다.
새 FD를 한 번 duplicate해 보유하고 pidfd pin/fdinfo PID/POLLIN 부재를 현재 대조한다.
root 승인·파일 이력·현재 FD는 user allocation/fence/물리 반환 또는 중앙 정산 권위가 아니다.

이미 연결된 primary socket/peer pidfd는 기존 `primary_pin`의 실제 SO_PEERCRED·kernel identity·
descriptor pin·nonblocking 검사로 대조한다. connect/reconnect/flag 변경/원래 borrowed FD 종료는 없다.
`OriginalKubeletResources`는 handoff에서는 이미 held concrete KernelProcessHandle을 duplicate하며 PID를 다시 열지 않는다.
일반 기존 v2/v4의 동작은 그대로다. 최초 listener의 원자 bind/기존 inode 거절·close 뒤 leaf 보존도 그대로다.

## Ready 순환 조건의 한정 분리

전환 후 새 kubelet이 아직 없는 whole endpoint를 기다리는 동안 Node Ready가 False/Unknown일 수 있다.
그 Ready가 transport bootstrap의 조건이면 endpoint를 처음 기동할 수 없는 순환이 생긴다.
정상 bootstrap은 여전히 Ready=True만 허용한다. JSON으로 Ready 생략을 선언할 수 없다.
기존 activate/check의 `bootstrap_current`도 transport-only/entry-only bootstrap을 거절한다.
transport 예외를 metadata route/Ready 복구 완료 증거로 전용하지 않는다.
위 concrete handoff가 현재일 때만 transport bootstrap이 명시적인 False/Unknown/True 한 개를 허용한다.
누락/중복/잘못된 Ready status와 unschedulable, subject/access/namespaceUID/nodeUID/boot/TLS/token 변경은 계속 거절한다.
기존 사용자/native/중앙 현재 권한·CAS·멱등/불변 이력·usage/release/원장/Credit 심사는 변경하지 않는다.

host cgroup-view 진입 전에는 기존 concrete HTTPS로 현재 subject/access/UID/boot와 원래 route/held pidfd를 확인한다.
이 시점에는 host view 전의 cgroup identity와 host 선언을 섞지 않는다.
이 entry-only bootstrap은 namespace 준비에만 쓰고 host installer에 전달하면 거절한다.
진입 후 실제 full KernelProcessHandle·같은 actor `_Custody`·이미 연결된 primary를 한 번 bind한다.
bound guard 없이는 실제 host bootstrap 생성/S1 opening을 허용하지 않는다.
원래 cgroup-view 복원, root 봉인, 최초 기동과 Owned cleanup의 경계는 유지한다.

## 실패·경쟁·수명

원래 route/defaults/body/operation directory/boot·wire·fresh FD·primary/custody가 변하면 repair 없이 거절한다.
기존 startup preflight와 S1 전·runtime/prepare/frontend 후·각 serve 반복에서 guard를 다시 검사한다.
current 결과를 Ready/GPU lease로 저장하지 않는다. 검사 뒤 privileged 비협조 writer까지 원자 CAS라고 표시하지 않는다.
검사와 실제 effect 사이의 기존 현재 권한/native 심사를 guard로 대체하지 않는다.
SIGTERM 요청/재전송은 기존 activate/restore 계약 그대로이며 serve는 kubelet/containerd/RKE2에 signal을 보내지 않는다.

guard와 자신의 duplicate FD는 기존 command의 inner ExitStack에 속한다.
정상 drain은 자기 descriptor만 닫고 원래 caller FD·파일/leaf/기록을 유지한다.
constructor의 read-only 입력/directory 검증은 새 FD duplicate보다 먼저 수행한다.
duplicate 뒤 실패는 cleanup guard 안에 있어 잘못된 입력으로 자기 FD를 남기지 않는다.
drain이 불확실하면 기존 `_uncertain_originals`/`pop_all`이 guard/fresh FD/custody/primary도 함께 유지한다.
controller 유실 뒤 남은 listener를 unlink/rebind하거나 새 인수자로 승격하지 않는다.
새 source/epoch·보존 Gap·Unknown/Credit/slot 강제 해제·새 프로젝트 우회는 없다.

## 검증 수준과 다음 작업

로컬 실험은 실제 /tmp 파일/child SIGTERM·pidfd·Unix socket·sealed Go/gRPC 왕복·
깨끗한 child interpreter의 `os._exit(79/80)`·현재 guard 동시 조회와 기존 lifecycle 실패 drain이다.
root/고정 host 및 endpoint의 /tmp 매핑·HTTPS/Ready·namespace entry·source/native/domain/execution 긍정은 TEST다.
TEST 양성은 actual kubelet 전환/whole native/GPU allocation/fence/반환/정산 수용이 아니다.
초기 fixture 경계 실패, tuple/JSON 배열 비교 버그, TEST custody 재쓰기/빈 head 기대값/fork 상속 오류 원문은 보존한다.
제품 검사를 완화하지 않았고 fork 유실 시험은 새 깨끗한 interpreter로 고쳤다. 초기 통과는 최종 회귀에 합산하지 않는다.
최종 수집/실행/통과 수와 정적 검증은 연결된 증거/최신 상태에 기록한다.
최종 관련14파일 530 수집/실행/통과·신규49·JUnit229.457초·fail/error/skip0·경고2다.
전체526파일 14,384 수집만/전수 실행0·DB 시험/접속0·fixture parent empty·보존35DB0이다.

실제 작업은 GET/configz만 수행했다. 제품4 원래 UID/spec/Ready1·node/boot/helper/기존 endpoint를 대조했다.
actual Pod exec·host/서비스/RBAC/capability/source/epoch/DB/GPU 변경은 없다.
installed v499 payload/source v500 binding에는 이번 모듈 조합이 아직 공급되지 않았다.

추가 코드 검토에서 실제 최초 host 기동의 SELF 경계를 확인했다.
`OriginalGPUHostRuntime.start`는 기존 host.install(parent/creator)로 같은 실행자를 SELF cgroup으로 옮긴다.
반면 현재 `_Custody.approve/current`와 bound guard는 그 전의 full actor identity/cgroup을 고정한다.
따라서 확정된 SELF 배치 이후에도 현재 actor 검사에 걸릴 수 있다. 위 lifecycle 성공 포트는 TEST이며 이 실제 이동을 검증하지 않는다.
이를 정상 기동으로 과장하거나 cgroup 검사를 생략하지 않는다. Unknown/새 actor/PID 인수로 해결하지 않는다.
**다음 P1-O3 개발·시험은 기존 S1의 원래 Known creator response/held kernel SELF와 actor custody의 한 번뿐인 연결**이다.
같은 PID/start/UID/GID/boot/ELF/namespaces 및 원래 plan/확정 응답/현재 권한을 유지하고
실패·모호한 응답·foreign cgroup·경쟁·재시작/불확실 drain을 시험한 뒤에 공급한다. 별도 상태 권위나 journal을 만들지 않는다.

그 다음 안정된 전환/인계 조합을 기존 whole builder/wheel/v6 capsule로 한 번 묶어 공급하고
같은 source4의 official material/current CAS로 결속한다. 중간 helper별 반복 공급/CAS는 하지 않는다.
새 kubelet.conf.d RW·SETPCAP/NET_ADMIN/NET_RAW·한 node kubelet 재기동/공유 Pod30/42 영향은 아직 적용하지 않았다.
이미 승인된 SYS/mount/RBAC 범위를 재질문하지 않는다. 새 실제 변경분은 원래 backup/rollback·현재 권한과 대조한다.
그 뒤 한 node actual 전환/공백/비소유 pass-through/실패 원복·RuntimeClass/full packet/양 arch CNI·NP→
지원 GPU/독립 raw/archive/headACK/재전송/current/철회·반환→same-user LWS 비영 기존 정산·멀티노드→같은 P2/P3/RC·최종 전체 회귀다.
첫 배포판은 아직 미완료다. 완료 identity/named worker/옛 CAS를 현재 다음 티켓으로 반복하지 않는다.
