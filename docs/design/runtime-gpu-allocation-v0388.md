# v0.388 원래 GPU grant와 Open의 동일 transaction

2026-10-07 KST, 기준 `8684385`/개발 v0.388/DB schema062.
[검증](../evidence/runtime-gpu-allocation-v0388-2026-10-07.json),
[상태](status.md), [남은 필수 티켓](../handoff/sol-development/04-remaining-work.md).
[v387 커널 경계](runtime-device-boundary-v0387.md),
[기존 publication](runtime-allocation-publication-v0307.md),
[원래 creator](runtime-gpu-creator-lease-v0383.md)를 재사용한다.

## 실제 구현 범위와 수용 경계

`OriginalGPUAllocationIssuer`는 원래 `GPUNode`/GPU creation lease/kernel custody를 묶어
원래 장치 grant transaction에서만 Open을 발급한다. 별도 소유 DB·source·키·journal·회계기는 없다.
기존 중앙 permission reader와 원래 source outbox/head/ACK/publication을 그대로 쓴다.
새 구현의 로컬 positive GPU/root/BPF readback은 **명시적 TEST double**이다. 실제 root 설치,
사용자 GPU 실행, 독립 fence/물리 반환/중앙 정산 또는 운영 kubelet 수용이 아니다.

원래 host init pidfd·creator/daemon pidfd·host cgroup namespace·root/parent cgroup FD와
원래 root ProgramPin/정책을 독립 installer가 공급해야 한다. 들어온 CRI 요청이나 현재 pathname/
program tag에서 설치 권한을 발견·채택하지 않는다. 자동 root 부착·새 CLI/worker 기본 provider는 없다.
따라서 P1-O3 전체 완료가 아니라 **issuer 및 allocation-current 하위 경로의 구현·로컬 검증**이다.

## 기존 journal 안의 순서와 원문 복구

```text
같은 creator.metadata → 원래 runtime authority lease
  original custody/central permission 재검사 + deny-only claim
  GPUAllocationAttempt (불변, 아직 할당 사실 아님)
  기존 device-allow Dispatch → 실제 grant → DeviceProgram → Receipt0
  원래 root/member/creator/permission 재검사 → GPUAllocationOpen
  기존 AllocationSnapshot → 같은 source outbox → 원래 relay/head/ACK
```

Attempt는 같은 target/intent/creator/device UUID에 묶인다. 불확실한 효과를 worker 재시작이나
provider 제거 뒤 기본 positive current로 되돌릴 수 없게 한다. 동일 creator의 `gpu_claims`는 같은
metadata lock 아래 **deny-only 중복 방지 index**이며 서명된 원래 journal을 대체하는 권위가 아니다.
close/timeout/FD 부재/Owned deny에서 claim을 비우지 않는다. index 객체 교체도 owner 신원 검사에서 거절한다.
원래 creator/lease/claim/root pin을 유지하는 metadata worker 복구만 이번 positive 복구 범위다.
전체 creator 종료 뒤 새 index/daemon으로 Unknown을 재발급하는 복구는 구현·수용하지 않았다.

DeviceAllow가 이미 있거나 raw/source tail/Attempt가 남은 경우 새 allocate는 거절한다.
과거 DeviceAllow receipt·관측 시각을 뒤늦게 Open으로 승격하지 않는다. Open의 started_at은 이
**원래 allocator가 custody 검사를 끝내고 발급하는 논리적 Open 시각**이지, driver 최초 사용·GPU
context 생성·과거 attach 시각 또는 정산 구간의 추정치가 아니다. 준비된 member는 아직 실행하지 않는다.
실제 source/provider의 적격성 심사와 물리 반환 출처는 중앙 정산 전에 여전히 별도로 필요하다.

원래 signed Open의 payload에는 root/parent/원래 프로그램/creator·cgroup namespace, member cgroup/
program/plan, 원래 source registration와 정확한 sequence1 snapshot을 보존한다. 모든 실행/정산/반환
eligibility는 false다. 닫힌 replay 계약은 동일 Attempt, 성공한 device grant, plan/cgroup/program,
원래 intent와 Open/raw를 검사하고 duplicate/앞선 native execution/deny/stop을 거절한다.
Open commit 이후 publication 응답 유실은 같은 원문만 재복사하며 timestamp·source·session을 바꾸지 않는다.
권한/기한이 사라져도 보존 원문의 recover는 가능하고, grant 또는 새 관측을 재실행하지 않는다.

## allocation-current와 권한·Owned 정리

같은 원래 creator와 claim, original root/member의 direct/effective program, 원래 unit invocation,
전체 original OCI/driver mapping·FD census, signed Open을 매번 재검사한다. allocation bit만 공급하며
source/deadline/fence/permission을 참으로 만들어 주지 않는다. 늦은 driver/host IO 뒤 기존 중앙 권한과
원래 provider를 다시 읽고 원래 kernel/claim 신원을 재확인한다. 중앙 snapshot은 distributed lock이 아니다.
기존 cooperative writer가 같은 custody를 공유해야 하며 actual 운영 composition은 아직 수용하지 않았다.

provider가 없거나 deny intent가 있으면 새 launch에 사용할 allocation positive는 없다. 원래 lease가
lost여도 Owned deny/stop/kill 정리는 새 GPU admission을 요구하지 않는다. 반대로 기존 현재 권한/
ownership 검사나 원래 cgroup/program 신원은 생략하지 않는다. deny는 Open/raw/claim을 지우지 않고
열린 FD/context/DMA의 물리 반환을 증명하지 않는다. 생성과 정리를 혼동하지 않는다.
마지막 Known 복구 시험에서 GPU proof 손실이 원래 완료 결과 조회를 막는 문제와 실패한 느린
proof 뒤 권한을 재검사하지 않는 문제를 재현했다. GPU proof가 실패하면 allocation bit만 false로
mask하고 중앙 권한/원래 provider를 다시 읽는다. 이미 끝난 native 결과 조회는 재실행 없이 가능하며
새 launch는 여전히 거절한다. signed Open/claim/outbox·Unknown은 보존한다. direct issuer.current의
거절은 고정 private-safe 오류로 남기며, 이를 물리 반환이나 과거 할당 해제로 변환하지 않는다.

등록 전 legacy lease의 mutex와 새 creator lock 사이 경합도 다룬다. mutex 획득 후 provider가 이미
등록됐으면 mutex를 먼저 놓고 creator→journal 순서로 재진입한다. 같은 lock 순서를 모든 bound current와
grant에 적용한다. 원래 creator/daemon/immutable journal을 대체하는 보조 allocator lock은 없다.

## host proof와 FD-export 호환성

`OriginalGPUKernelCustody`는 root UID/GID0, 원래 host init PID1, 같은 pid/user namespace,
원래 cgroup2 root inode1/parent의 host 절대 level·full64 inode, creator가 관리 parent 안에 있음을
검사한다. 원래 ProgramPin에 compiler의 map-free instruction tag도 대조한다. tag만으로 권위는 없다.
tag 계산은 [Linux v6.8 원문](https://github.com/torvalds/linux/blob/v6.8/kernel/bpf/core.c)의
`bpf_prog_calc_tag`와 대조했으며, 실제 미부착 verifier 증거는 v387에 별도로 남아 있다.

full host `/proc`의 protected-major character FD를 읽는다. 원래 creator/daemon 이외의 foreign FD는
monitor/control device라는 이유로 허용하지 않는다. current에서는 원래 member subtree의 FD만
추가로 허용한다. birth 변경/접근 불가/목록 한도 초과는 거절한다. 닫힌 FD/소멸한 PID를 반환 사실로
기록하지 않는다. 이 census만으로 기존 context/DMA/전체 generation 소유권 또는 반환을 증명하지 않는다.

명시적 native ABI OCI seccomp profile은 sendmsg/sendmmsg, io_uring 3개, pidfd_getfd,
ptrace/process_vm_readv/process_vm_writev를 막고 noNewPrivileges를 요구한다. canonical bytes로
bool/int 등 완화도 거절한다. 기존 승인 OCI를 몰래 고치거나 default compatible로 해석하지 않는다.
SCM_RIGHTS/FD sharing을 사용하는 Ray 등은 이 profile의 호환성 수용이 없으며, 단순 syscall 차단을
실제 CUDA/NCCL/추론의 우회 방지·정상 동작 증거로 올리지 않는다. 실제 compiler 승인/설치·ABI enforcement와
필수 멀티노드 학습·추론 호환성 검증은 다음 운영 설치 묶음의 **필수 조건**이다. 사용자 제품 범위를
호환되지 않는 임의 프로그램으로 축소해 완료시키지 않는다.

## actual 현황과 다음 필수 묶음

최종 source1,227 고정·관련20파일986은 모두 수집/실행/통과·실패/오류/skip0다.
비중복244/249/247/246의 원래 네 Popen 모두 exit0·source 전후 동일·386.243초다.
전체407파일10,167은 수집만이며, 새 wheel-only98/98·제품 module323 새 prefix를 확인했다.
fresh offline7제품/31의존성/27entrypoint/598payload·공식 로컬 API/CLI/worker 재시작6/dump restore,
clean mypy522/Ruff·format1,058·보호63/11/45/native62/history를 확인했다. 로컬 PG는 새 /tmp만 썼다.
초기 실패와 보정 전974/983·설치86/95·Known 회귀2실패/1통과→보정3/3은 별도 보존하며
최종986에 합산하지 않는다. root/BPF/GPU positive 시험은 TEST 모델이지 실제 GPU 수용이 아니다.

18:06:23 UTC original subject/cluster/product namespace/node UID·boot/helper UID·RO host mount·Ready/
restart/image를 GET으로 재확인했다. exec/원문 DB 접촉/host·NET·RBAC·Unknown 변경0이다.
actual image350/payload9b8e9c8/native pair365 그대로다. 이번에 실제 grant/current/정산을 실행하지 않았다.
18:11:31 UTC에는 같은 helper/UID·boot·RO mount를 전후 재확인하고 host proc mount에서
NVIDIA FD 영향 census를 수행했다. workstation1은 process446/FD3,445 중 GPU FD owner3,
spark는 process668/FD5,176 중 owner6이며 두 sample 모두 unreadable/vanished0이었다.
NVIDIA capability device까지 포함한 character majors는 각각 **195·235·238 / 195·500·503**이다.
v387의 좁은 장치 이름 조회 major 집합을 전체 driver mapping으로 올리지 않는다. Kubernetes Pod와
`nvidia-persistenced.service`, spark의 UID126 `/user.slice/.../session-c1.scope` process3이
GPU/modeset FD를 보유했다. process cmdline/environment/Secret·driver query·GPU context 생성·
종료·task 이동은 하지 않았다. 역할을 Pod명이나 cgroup 문자열만으로 allocation 권위로 분류하지 않는다.
이 census는 sample이며 지속 권위·context/DMA 반환 증거가 아니다. 현재 상태 그대로 root gate만
붙여도 이 기존 FD는 회수되지 않고 새 issuer의 foreign-FD admission은 거절될 것이다.
original installer는 이 실제 대상의 운영 처리·반복 preflight·중간 실패 복구를 다뤄야 한다.
사용자 세션/host service를 무조건 종료하거나 whitelist해서 실제 할당 성공을 만들지 않는다.
최종 안전 검토에서 일반 `system.slice`를 관리 parent로 허용하면 host service가 gate 안에서
새 GPU FD를 열 수 있다는 결함을 보정했다. parent는 cluster/node/boot에 묶인
`/system.slice/gpu-platform-gpu-<scope digest>.slice`/절대 level2로 제한한다. 이름은 설치 권위가
아니며 원래 inode/creator/root program을 계속 검사한다. broad slice/다른 boot·node·cluster는 거절한다.
현재 기존 GPU deadline anchor/device installer는 `/system.slice/<service>`를 사용하므로 이 새
전용 slice에 실제로 라우팅하는 OS/OCI/installer composition을 **아직 구현하지 않았다**. 이 상태에서
actual issuer가 동작한다고 주장하거나 일반 system.slice로 fallback하지 않는다. 다음 운영 설치 묶음에서
원래 승인한 bundle/plan/profile과 함께 anchor routing을 구현·검증해야 한다.
bound issuer의 plain device-allow 호출도 거절한다. 기존 trusted GPU controller의 device-allow 단계를
이 allocate transaction으로 라우팅하는 composition은 아직 자동 연결하지 않았다. 호출자가 새 root
신원/정책을 네트워크 요청으로 제공하게 만드는 shortcut 대신 original installer가 먼저 묶어야 한다.
사용자의 hostPID/AppArmor Unconfined/SYS_CHROOT·SYS_PTRACE·SYS_ADMIN/RO host root/RW platform-parent
승인을 유지하며 동일 질문을 반복하지 않는다. 전역 root GPU gate는 Operator/plugin/exporter/host GPU
client의 신규 open에 별도 영향을 주므로 exact original installer와 영향을 먼저 구현·대조한다.
기존 privileged helper로 denied NET 변경이나 미구현 global installation을 우회하지 않는다.

다음 P1-O3는 전용 slice의 GPU deadline anchor routing과 original parent/creator/root boundary
installer의 intent/result·실패 보존,
원래 GPU 독립 native/OS deadline-current와 운영 kubelet ingress, 전체 driver/FD-export 호환성을
한 실제 설치 경로로 묶는 것이다. 이후 승인 영향 범위 안에서 actual attach/access/우회/deadline/
철회/race/worker·owner recovery/전체 물리 반환을 검증한다. 동일 적격 실행의 기존 중앙 usage/release·
원장·Credit 비영 정산과 지원 GPU 멀티노드 → 동일 offline P2 공식 여정 → actual P3 복구/RPO/RTO/
고정 RC 순서를 유지한다. v386 미재현 source 최초 Begin 거절의 실제 반복 시작 안정성 조건도 남긴다.
선택 UI/HA/SLA/새 tenant·DB/Unknown 우회 없이 첫 배포판은 아직 미완료다.
