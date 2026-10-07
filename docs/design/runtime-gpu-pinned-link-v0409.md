# v0.409 — 원래 GPU root link의 내구 pin과 제어 전용 재열기

기준 `6e4f43a07f7448b42ad0a077f6574677c532b17a`/개발 v0.409/schema062.
[검증 기록](../evidence/runtime-gpu-pinned-link-v0409-2026-10-07.json).
P1-O3의 필수 내구 custody 구현이다. 전체 중앙 Owned/S1 detach, 운영 builder,
actual GPU 집행·전체 반환·중앙 정산·첫 배포판 수용은 아직 완료하지 않았다.

## 선택과 수명 경계

새 original link만 기존 bpffs의 private directory에 보존한다. bpffs pin은 객체의
참조를 보유한다. 보통 파일 open은 link 객체에 사용할 수 없으므로 O_PATH로 원래 inode를
잡고 그 FD의 `/proc/self/fd/<fd>`로 OBJ_GET 한다. 원래 directory FD 아래 OBJ_PIN도
같은 방법으로 고정하며 pathname 교체와 객체 선택을 분리한다.
근거는 [Linux v6.8 bpffs 구현](https://raw.githubusercontent.com/torvalds/linux/v6.8/kernel/bpf/inode.c)과
[Linux v6.8 UAPI](https://raw.githubusercontent.com/torvalds/linux/v6.8/include/uapi/linux/bpf.h)다.
개발 호스트의 C 헤더 대조·emulated syscall 시험은 실제 pilot 커널 지원 증거가 아니다.

이 포트는 mount/mkdir/unlink/chmod/attach/update/detach를 하지 않는다. 새 pin은 OBJ_PIN6,
Known 원래 inode 재열기는 OBJ_GET7만 한다. 기존 kernel/link command 목록은 바꾸지 않는다.
pin 경로가 남은 것만으로 Known이 되지 않는다. link ID/tag 검색, 디렉터리 순회, 기존 leaf
채택, legacy 설치·v0.408 volatile link의 소급 전환을 하지 않는다.

프로세스가 사라져도 살아 있는 원래 bpffs mount와 Known pin이 있으면 같은 kernel 객체를
다시 열 수 있다. **container 전용 mount가 그 container와 함께 소실되는 구성은 충분하지 않다.**
운영 연결에서는 원래 host mount namespace의 지속 mount 또는 이미 수명이 보장된 원래 mount를
사용하고 directory/device/inode를 보존해야 한다. host reboot/mount 소실/원문 누락은
이 경로로 복구하거나 물리 반환·fence를 추정하지 않는다. 오래된 boot 이력은 새 boot에 채택하지 않는다.

## 같은 journal과 생성 조건

trusted optional `link_pin_port`는 original installer 생성 전에 공급한다. 같은 kernel/link port와
원래 binding digest로 만든 고정 leaf만 받는다. 새 profile은
`runtime-gpu-kernel-pinned-link-installation/v1`이며 기존 두 profile의 원문과 기본 경로는 유지한다.

```text
GPUKernelAttempt (원래 directory/identity/leaf 포함)
  → GPUKernelLink (full ProgramPin·LinkPin)
  → GPUKernelPinIntent (같은 Attempt/Link digest)
  → OBJ_PIN / 원래 O_PATH inode에서 OBJ_GET·identity 재대조
  → GPUKernelPin (device/inode/owner/mode/nlink/size/mtime/ctime)
  → GPUKernelProgram → GPUKernelReady
```

기존 authority mutex/creator metadata와 서명 journal CAS·hash chain·불변 replay를 쓴다.
pin 원문 없이 새 profile의 Program/Ready를 수용하지 않는다. directory는 원래 소유자의
0700 bpffs이며 leaf는 그 소유자의 0600/nlink1/size0 일반 inode여야 한다. bool은 정수로 받지 않는다.
권한 IO 뒤 original link/program/root 및 directory/leaf identity를 다시 검사한다.
이미 존재하는 leaf는 커널의 atomic no-overwrite에 앞서 충돌로 거절하며 교체·삭제·채택하지 않는다.

의도/효과/확인 원문 유실 시 attempted/Unknown을 보존하고 새 attach/pin을 재실행하지 않는다.
알려진 Program 뒤 Ready 유실은 기존 같은 owner/FD의 readback만 가능하다.
생성 조건은 완화하지 않았으며 새 key/store/schema/회계기는 없다.

## 제어 복구와 생성 수용을 분리

`reopen_known_root_link`는 같은 original signed journal에 **Known Link + Known Pin**이 있는 경우만
원래 inode를 연다. 느린 기존 중앙 state 권한 IO 전후 target/custody, 원문 전체, root identity,
cgroup namespace, 원래 destination을 대조하고 link ID/program ID/root ID/type과 full ProgramPin을 검사한다.
경로 교체 시 열었던 원래 inode만 대상으로 하되 current pathname의 변화도 거절하고 자기 candidate FD만 닫는다.

Known Pin 뒤 Program/Ready 응답이 유실되어도 제어용으로 재열 수 있다. Program/Ready를 보충하거나
원문을 바꾸지 않는다. **Known pin 원문이 없으면 경로가 있어도 재열지 않는다.**
생성과 정리 조건을 분리하되 Unknown을 Known 실행·반환·정산으로 승격하지 않는다.
반환된 객체는 installer/creator/allocation current provider가 아니며 GPU Owned restore는 아직 새 mode를 거절한다.
중앙 state 확인은 전체 member의 Owned 정리 mask나 S1 parent prerequisite를 대신하지 않는다.
native detach 앞에는 그 전체 증명과 기존 S1의 내구 intent/result를 연결해야 한다.

공개된 original link mutex → pin mutex 순서를 쓴다. 반대 순서는 detach callback의 pin current와
교착될 수 있으므로 결정적 순서 시험으로 고정했다. restore 내부의 새 candidate link mutex는
그 객체가 외부에 제공되기 전에만 검사한다.
자기 FD close/pin 존재/OBJ_GET/서명 원문은 GPU FD/context/DMA 종료나 물리 반환 Receipt가 아니다.

## 실제 환경·영향

같은 승인 hostPID/AppArmor Unconfined/SYS_CHROOT·SYS_PTRACE·SYS_ADMIN/RO host root/RW platform-parent
조합은 재요청하지 않는다. 이번은 로컬 구현과 읽기 전용 대조이며 실제 mount/pin/BPF/Pod 변경은 없다.
제품·system namespace와 기존 GPU Operator helper 두 UID를 읽기 전용으로 확인했다.
GPU Operator 설정/기존 RW runtime mount는 변경하지 않으며 RO host root를 쓰기 허가로 해석하지 않는다.

09:36:33Z 추가 RO exec2와 전후 API read2에서 두 원래 boot/host PID1 namespace,
cgroup2/bpffs mount를 대조했다. workstation1의 기존 runtime-pilot은 root 0700이며,
spark의 platform-parent/runtime-pilot 및 두 노드의 link-pins는 아직 없다.
이는 mount/커널 BPF 동작 수용이 아니라 현재 provisioning 입력의 읽기 전용 근거다.
관측된 shared bpffs mount root는 sticky 0700이다. 포트의 exact 0700 private directory를
mount root와 혼동하지 않으며, 후속 전용 mount 아래 원래 0700 child directory를 사용한다.

운영 provisioning의 예상 영향은 승인된 platform-parent 아래 전용 private bpffs mount/directory/leaf다.
예를 들어 `/var/lib/gpu-platform/runtime-pilot/link-pins`는 **후속 구현의 후보 경로이지 이번 실제 설치 경로가 아니다.**
원래 host namespace/parent identity·existing mount와 현재 권한을 먼저 대조하고,
같은 S1의 최초 설치 의도/확인을 남기며 shared `/sys/fs/bpf`, host daemon 설정·다른 노드/namespace를 변경하지 않는다.
외부 GPU FD 소유자 종료/이동/whitelist를 승인 범위에서 임의로 추론하지 않는다.

## 검증과 남은 필수 작업

실제 nofollow filesystem walk, 기존 signed SQLite/CAS, 새 OS 프로세스, C UAPI 헤더 시험을 수행한다.
bpffs/BPF/root/GPU 양성은 명시적 TEST emulation이다. 실제 ordinary `/tmp`를 bpffs로 받지 않는 음성 시험도 있다.
Known/Unknown·원문 응답 유실·중복/변조·권한 철회·inode/permission/nlink 교체·경쟁·restart를 검증한다.
최종 수집/실행/통과·새 설치본·첫 실패/중단 이력은 검증 기록에 별도로 보존하며 합산하지 않는다.

검증 중 원래 Owned graph 경쟁 사례가 90초 진단 dump 뒤 JUnit 없이 종료된 실행도 보존한다.
단독 재현은 83초에 통과했으나 종료 원인은 미확정이며 새 부분 통과로 해결을 선언하지 않는다.
runner는 JUnit parse 전에 원래 Popen exit를 기록하고 모든 원래 프로세스를 drain하도록 보정한다.
stack dump 진단 시점만 300초로 늘리며 제품 deadline/시험 단언을 완화하지 않는다.

다음 P1-O3는 같은 closed 전체 inventory/current 중앙 Owned, Known creator/parent 결과와 원래 pin을
기존 S1 내구 detach 제어로 연결하고 운영 builder/provisioning을 연결하는 것이다.
특히 parent 소실 뒤 metadata/control 복구가 새로운 admission/current provider를 만들지 않는지,
detach intent/result 유실·철회·동시 실행·whole-owner restart를 시험한다.
이어 actual P1 GPU 집행/전체 반환/적격 기존 중앙 비영 정산/멀티노드 → 같은 actual P2 공식 offline 여정 →
P3 복구/RPO/RTO/RC와 최종 전체 회귀다. 보존35DB·SQL001..062·uv.lock·원본11·동결45·과거 원문은 유지한다.
