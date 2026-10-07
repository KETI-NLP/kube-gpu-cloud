# v0.402 — 원래 root 설치 member의 Owned-only 정리

기준 `cc1d870597c1af5d86f6cd84cd43fa7fceb3eb70`/schema062.
검증 자료: [원래 결과](../evidence/runtime-gpu-owned-v0402-2026-10-07.json).

## 계약과 구현

`runtime_gpu_node.restore_owned(directory, bootstrap_sha256, actor=..., permission_remote=...)`는
독립적으로 승인된 root actor가 원래 signed bootstrap/key/journal을 연다. actor는 새 creator/shim이 아니다.
원래 signed controller/shim/manager/target/native/custody/중앙 origin·peer·reference를 바꾸지 않는다.
actor는 실제 자기 PID/birth/boot·root uid/gid·원래 PID1의 user/PID namespace·현재 thread namespace와
필요한 기존 capability를 검사한다. 기존 private systemd manager는 원래 PID1 peer와 새 actor를 구분한다.
actor는 원래 managed parent와 그 자식 밖에 있어야 한다. 이전 controller/shim의 생존을 요구하지 않는다.

원래 journal의 `GPUKernelAttempt`와 `GPUKernelProgram`만 읽는다. 원래 target/controller/PID1,
cgroup namespace inode·root inode1·원래 parent inode·protected-major policy·program ID/load time/owner/tag를
대조한다. 같은 ID/이름/tag로 발견한 다른 프로그램·cgroup을 채택하지 않는다. 원문에 프로그램이 없으면 거절한다.
`Program`이 보존됐지만 `Ready` 응답이 손실된 경우 원래 pin을 읽어 Owned 정리만 할 수 있다.
Ready를 새로 기록하거나 Unknown을 완료로 바꾸지 않는다. Root 프로그램 load/attach/detach는 하지 않는다.
느린 kernel/private-manager I/O 뒤 actor/PID1/namespace/inode/정책/원래 reader를 재검사한다.

기존 `RuntimeDispatchAuthority`에 GPU Owned-only mode를 pin한다. mode와 exact typed reader가 일치해야 한다.
current callback 또는 중앙 응답이 양성이라도 Create/Start/device-allow/anchor/timer 설치는 lease 진입부터 차단한다.
reader는 allocation/source/독립 deadline 비트를 false로 반환한다. `launch_fenced=True`는 신규 실행 차단이며,
GPU context/DMA/fence/물리 반환 증거가 아니다. 같은 origin의 자격 회전은 가능하지만 origin/peer/ref 교체는 거절한다.

같은 중앙 `CentralRuntimePermissions`가 원래 peer/reference로 현재 Owned 권한을 AND한다.
동일 `GPUNode`/`RuntimeHandler`/`ScopedRunc`/device installer가 기존 원래 root/app/invocation과
signed dispatch/receipt를 사용한다. device-deny는 원래 app allow의 cgroup inode·anchor invocation을 요구한다.
이번 복구 mode의 닫힌 operation은 state/device-deny/terminate/kill/delete다. unit 쓰기는 허용하지 않는다.
기존 실제 `PrivateSystemdManager.__call__`은 deadline의 busctl 조회만 받는다. 기존 TEST가 class 호출을
OS write fixture로 바꾸는 것을 실제 write 구현으로 취급하지 않는다. 실제 GPU 첫 deadline 설치/Owned stop에
같은 원래 PID1 stream의 닫힌 unit write·accepted-job/결과 경로를 연결하는 필수 구현이 남았다.
현재 권한·CAS·flock/RLock·멱등성·불변 이력·원자 중앙 회계/감사와 Unknown 재실행 금지는 유지한다.
close는 새로 연 actor/PID1/root/parent/private-manager handles만 닫는다. 원문·key·SQLite·cgroup/BPF는 보존한다.
새 store/회계기/allocator/관측자/키/SQL/외부 API는 없다.

## 범위와 남은 작업

이번 경로는 **root 설치 원문을 직접 보존한 original member**만 지원한다.
공유 root를 빌린 다른 member는 signed cross-journal root reference가 아직 없으므로 거절한다.
원래 process-local `gpu_claims`나 현재 디렉터리 목록을 전체 멤버 inventory로 해석하지 않는다.
공유 parent stop/root detach·전체 원래 graph 복구는 미완료이며, 앱 정리 완료로 이를 추론하지 않는다.

다음 P1-O3는 최초 효과 전 기존 내구 이력에 original 전체 member/root reference를 보존하고,
동일 중앙 Owned 권한으로 공유 graph 정리의 경쟁·재시작·권한 철회·PID/inode 재사용을 검증하는 것이다.
trusted 운영 member builder의 concrete 입력과 실제 deadline write도 최초 설치 경로에 모두 적용해야 한다.
동일 승인 host 조합은 반복 승인하지 않고 실제 효과 직전 최신 대상/권한/영향을 대조한다.
actual GPU 집행/철회/전체 반환·적격 중앙 비영 정산/멀티노드 → 동일 actual P2 offline 공식 사용자 여정 →
P3 복구/RPO/RTO/고정 RC·최종 전체 회귀가 남는다. 첫 배포판 완료가 아니다.

## 검증 수준

TEST root/PID1/private OS/BPF 양성과 실제 로컬 signed SQLite/OCI/ELF를 구분한다.
소스/새 설치본·실패/경쟁/재시작·offline/새 /tmp PG·정적/보호 결과 및 수집/실행 수는 검증 JSON에 기록한다.
fixture GPUKernel 원문을 실제 root allocation/fence/반환/중앙 정산 권위로 취급하지 않는다.
과거 v400/v397/v396의 원인 미확정 실패도 새 부분 통과로 대체하지 않는다.
