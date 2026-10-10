# v0.506 — 승인된 실제 host envelope·같은 과정의 사전 검사와 전환

기준 `b9c7e751eff942ca14f84917a5b53b4c362fdb2a`/v0.505/schema062.
[상태](status.md)/[남은 티켓](../handoff/sol-development/04-remaining-work.md)/
[검증](../evidence/runtime-kubelet-checked-activation-v0506-2026-10-10.json).
이번 실제 증거는 **workstation1에서 승인된 envelope와 살아 있는 원래 FD 준비 검사**다.
실제 drop-in 발행·kubelet 재기동·whole listener·GPU·LWS 비영 정산 수용은 아니다.

## 승인 대기 해소와 실제 검사

사용자가 현재 요청으로 기존 pending 변경분을 승인했다. 같은 범위는 다시 묻지 않는다.
workstation1 한 노드·hostPID·Unconfined·RO host root·RW platform parent에
고정 kubelet.conf.d RW 및 SETPCAP/NET_ADMIN/NET_RAW를 더한 범위다.
기존 SYS_CHROOT/SYS_PTRACE/SYS_ADMIN을 유지하고 privileged=false·NNP·RuntimeDefault·
readOnlyRootFilesystem·hostNetwork=false·SA token 자동 mount=false를 유지했다.
전체 RKE2/containerd/NVIDIA 재시작·다른 노드·DB/PVC·기존 pilot 변경으로 확대하지 않는다.
원래 defaults/99 leaf inode·bytes 조건부 원복과 원래 held pidfd 전환 범위는 승인됐지만 이번에는 signal0이다.

현재 GET에서 제품4 원래 Deployment UID/spec/Ready1·양 노드 UID/boot·helper UID/image/containerID·
원래 CRI endpoint·RuntimeClass 부재를 확인했다. 공유 nonterminal Pod는 AMD30/ARM42다.
원래 UID 고정 RO helper에서 workstation1 kubelet config-dir/argv/start ticks/ELF 해시와
defaults inode/hash·고정99 leaf 부재를 독립적으로 읽었다. 진단 PID 자체는 권위가 아니다.

격리 system namespace의 임시 Pod/deny-all 정책 각1개를 server dry-run 뒤 생성했다.
실제 kernel CapEff/CapPrm/CapBnd의 승인된 6 capability·NoNewPrivs=1·Seccomp=2를 확인했다.
기존 **설치 v504**의 OriginalCgroupView로 독립 PID1 namespace에 진입/현재성/원래 invoking view 복원을 확인했다.
명시 독립 readback과 현재 kernel incarnation을 대조한 원래 kubelet pidfd를 같은 과정에서 보유했다.
고정 primary Unix endpoint에 연결·SO_PEERCRED 및 SO_PEERPIDFD로 실제 peer PID 객체를 보유했다.
기존 KernelProcessHandle/primary_pin으로 비소유 connected nonblocking 채널을 검사했다.
descriptor 숫자/진단 PID/이번 종료된 probe의 FD는 다음 실행자가 인수할 수 없다.
새 실행 때 같은 과정에서 새 current 원래 FD를 준비한다. 자동 프로세스 검색/이름 기반 인수는 없다.

defaults의 device/inode/bytes 해시를 전후 보존·99 leaf 부재 유지·host configuration write/signal0이다.
임시 Pod `077a1fa0-1dfa-4207-b2c4-e8aa97077a54`와 정책은 원래 UID precondition으로 정리했다.
Pod 부재는 node emptyDir의 물리 삭제나 GPU 반환 증거가 아니다. 제품4/node/boot/helper/endpoint는 정리 후도 유지다.
RO helper에서 원래 capsule10/source 원문·key·outbox119의 SHA와 원래 parent/mount/link pin을 재확인했다.
정확한 `runtime-transition-stage-v0506` 빈 mountpoint는 보존한다. host 구성 변경0은 이 mountpoint 생성까지 0이라는 뜻이 아니다.
새 startup CLI/제품 payload 공급·source CAS·DB 접속·GPU 요청·정산은 수행하지 않았다.

## 정식 checked activation: 파일 검사와 종료 요청을 분리 실행하지 않기

기존 `runtime_kubelet_transition`에 **activate-checked**를 추가했다. 새 profile/journal/source/회계/SQL은 없다.
기존 transition v1의 closed 입력은 `profile`, `kubelet:{fd,identity}`, `startup_file`이다.
startup_file은 기존 whole first-start v4/host bootstrap v4의 완전한 입력이어야 한다.
기존 단순 activate/observe/restore/check/serve wire와 저권한 운영 원복은 유지한다.

같은 Python 과정에서 기존 startup 명령을 직접 호출한다. 검사 subprocess나 성공 receipt를 전환 권한으로 쓰지 않는다.
원래 private input custody·actor·normal Ready=True bootstrap·host view·already-connected primary를 재사용한다.
명시 원래 held kubelet FD를 duplicate하여 SAME kernel PID 객체를 검사한다. reusable PID로 다시 열지 않는다.
검사와 전환의 host/endpoint를 원래 route plan 및 선언 listener path와 정확하게 결속한다.
검사 전후 현재 custody/view/primary/parent/ELF/leaf를 다시 확인한 뒤 기존 activate를 호출한다.
기존 activate의 현재 권한·node UID/boot·defaults·원래 process 재검사·내구 intent·SIGTERM1회는 그대로다.
기존 `--check-kubelet`은 여전히 쓰기 없이 검사만 한다. 전환 인수나 transport NotReady 예외를 받아들이지 않는다.

이 연결도 사전 검사의 성공을 미래 lease로 만들지 않는다. 검사와 실제 syscall 사이의 비협조 privileged writer까지
원자 통제로 보장하지 않는다. 이후 fresh kubelet/원래 primary/first whole/native/user current gates는 계속 필요하다.
publish 후 권한이 철회되면 원래 bytes/intent를 보존하고 signal을 거절한다. 새 실행 승인과 최소 restore는 분리한다.
동일 원래 operation/FD 재호출은 기존 signal intent를 관측할 뿐 재전송하지 않는다.

## 원래 pidfd 종료 관측의 경쟁

로컬 실제 child 신호 시험에서 최초 poll 이후 full kernel identity 조회 중 프로세스가 X/Z로 바뀌는 경쟁을 확인했다.
live inspector가 거절했는데 pidfd가 아직 POLLIN 전이면 즉시 오류로 보일 수 있었다.
기존 observe에서 같은 원래 FD pin을 재확인하고 **최대50ms 한 번** 실제 kernel exit event만 기다린다.
poll 전후 동일 fd pin·허용 이벤트를 확인한다. event가 없으면 원래 오류를 그대로 거절한다.
timeout·X/Z 문자열·permission 오류·404·Pod·관측 누락을 종료나 물리 반환으로 해석하지 않는다.
다른 FD/PID 검색·signal retry·새 operation·상태 복구·회계 효과는 없다.

## 시험·보존·실제 수용의 경계

최종 고정 source의 관련16파일 **501 수집/실행/통과**·신규26·JUnit470.375초/pytest470.50초·fail/error/skip0·경고2다.
전체529파일 **14,489 수집만/전수 실행0**이며 전체 통과로 표시하지 않는다.
새 사례는 checked CLI 양성/closed 입력·invalid actor/held FD/primary/ELF/leaf/execution/endpoint/defaults·
current 권한4단계·signal intent 재전송0·same-process CLI·readonly check 분리·실제 exit race/비종료 거절·
16경쟁 한 신호·첫 검사 뒤 inode/primary flags 변화다. 원래 transition/원복/재시작/whole/SELF/S1 회귀를 포함한다.
로컬 실제 pidfd/Unix/sealed ELF/Go/S1 SQLite를 사용한다. root/HTTP/권한/native 긍정은 TEST다.
PostgreSQL/보존35DB 접촉·시작/migrate0이다. SQL001..062/uv.lock63·원본11/frozen45/native70/서명 이력·직전 private60 SHA를 보존한다.
source1445·기존 모듈2 수정/신규 test1·기존 다른1442 불변·중앙 usage/release/원장/Credit 변경0이다.

첫 local21은20pass/1fail·다음23은22pass/1fail이었다. 진단은 exception의 파일/행/종류만 기록했고 비밀/locals는 기록하지 않았다.
최대50ms 원래 pidfd 관측 보완 뒤 집중23 통과·추가 경쟁/변조3을 포함한 최종 관련 회귀는 따로 기록한다.
초기 실패와 집중 통과는 최종 수에 합산하지 않는다. guard 완화나 실제 kubelet 전환 재시행은 없다.
RO kernel driver 첫 실행은 원문 로그 이름 충돌로 결과 기록에 실패했다. 원문/실패를 보존하고 새 reviewed 출력으로 다시 읽기만 했다.
이름 충돌은 host 변경이나 kubelet signal 실패가 아니다. 실제 Pod/정책 생성/정리는 각각 한 번이다.

## 다음 필수 개발·시험

**P1-O3:** 완전한 실제 사용자 LWS/binding/source/native/permission/driver/infrastructure/원문 입력을 정식 경로로 준비하고,
현재 개발 조합을 기존 whole/wheel/v6 capsule·동일 source current CAS로 실제 전환과 한 번 묶어 공급한다.
이번 probe/완료 GET-only 역할·identity·named worker·빈 outbox/CAS를 다시 수행하며 대체하지 않는다.
같은 과정에서 원래 FD/actor를 준비→activate-checked→원래 exit 관측→독립 fresh held kubelet→
최초 whole listener·비소유 full packet·공백/실패 운영 원복을 검증한다. **승인 대기가 아니라 입력/실제 수용 작업이 남았다.**
원래 defaults/containerd/NVIDIA/DB/PVC/old pilot·Unknown을 보존하고 동일 승인 범위는 다시 묻지 않는다.

이후 RuntimeClass/양 arch CNI·실제 NP→지원 GPU/독립 raw/archive/headACK/재전송/current/철회/물리 반환→
same-user LWS 비영 기존 정산·멀티노드→같은 P2 offline/API·CLI·worker/복구→P3 runbook/RC·최종 전체 회귀다.
선택 기능·중복 회계·Unknown 예약/Credit/slot 강제 해제0이다. 첫 배포판은 미완료다.
