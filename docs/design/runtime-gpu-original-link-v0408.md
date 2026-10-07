# v0.408 — 원래 root link 생성 원문과 exact-object native 정리

기준 `542145cf175f5997fbb3ee891ce9ed9e72ceff59`/개발 v0.408/schema062.
이 증분은 P1-O3의 root 정리 선행 구현이다. 공유 parent 뒤 중앙 Owned 기반 내구 detach 전체 경로,
whole-owner 소실 복구 및 실제 GPU 반환/정산 수용이 완료됐다는 뜻은 아니다.

## 커널 방식 선택

Linux cgroup의 legacy detach는 exclusive/override 모드에서 전달한 program을 선택 조건으로 쓰지 않는다.
따라서 조회 후 다른 privileged actor가 mode를 바꾸는 경쟁을 기존 원래 journal flock만으로 원자화했다고
주장할 수 없다. LINK_DETACH는 원래 link 객체를 대상으로 한다. 이번 코드는 legacy PROG_DETACH를 추가하지
않고 새 original 설치에 link를 선택하는 별도 typed port를 구현한다.
근거는 [Linux v6.8 cgroup 구현](https://raw.githubusercontent.com/torvalds/linux/v6.8/kernel/bpf/cgroup.c)과
[Linux v6.8 UAPI](https://raw.githubusercontent.com/torvalds/linux/v6.8/include/uapi/linux/bpf.h)다.
pilot의 실제 커널 지원/집행 성공은 이 소스 대조 또는 개발 호스트 헤더 시험만으로 인정하지 않는다.

기존 ALLOW_MULTI 설치와 v1 signed bytes/ProgramPin은 보존한다. 기존 root를 새 link로 소급 변환하거나
link ID·tag·디렉터리 발견으로 원래 소유를 재구성하지 않는다. 권한 있는 외부 actor의 link update/detach를
막는 독립 fence를 이 객체 FD가 제공한다는 주장도 하지 않는다.

## 계약과 구현

- `cgroup_device_link.py`: 닫힌 command15/28/34만 사용한다. 기본 kernel port의 command 목록은 변경하지 않는다.
  새 설치는 load된 원래 program과 root group/현재 mode를 느린 권한 IO 뒤 재검사하며 exclusive slot을 바꾸지 않는다.
  반환된 같은 FD에서 link ID/program ID/cgroup ID/attach type을 pin하고 program ID/time/owner/tag도 기존 port로 대조한다.
- `runtime_gpu_kernel_install.py`: trusted opt-in `link_kernel`만 받는다. 기존 metadata/mutex 아래 같은 원래 journal에
  `GPUKernelAttempt → GPUKernelLink → GPUKernelProgram → GPUKernelReady`를 남긴다.
  새 profile은 `runtime-gpu-kernel-link-installation/v1`이다. link 원문 없이 Program/Ready를 기록하지 못한다.
  효과/원문 유실 시 새 attach·legacy fallback은 없다. 알려진 Program 뒤 Ready만 유실되면 같은 원래 FD로 readback만 한다.
- evidence replay는 원래 Attempt profile과 link/program/root를 대조한다. legacy Attempt의 link 추가와 중복·변조를 거절한다.
  기존 DB schema/SQL/key/ledger는 변경하지 않는다.
- `runtime_gpu_kernel_custody.py`: 같은 원래 link FD를 빌리며 기존 kernel current 전후에 재검사한다.
  기존 allocation/central current/usage/release/원장/Credit 경로를 바꾸거나 추가하지 않는다.
- `runtime_gpu_owned.py`: 현재 restore API에는 원래 link FD 인자가 없다. 따라서 새 profile을 legacy program-only 검사로
  낮춰 복구하지 않는다. 새 mode의 복구 port가 연결되기 전에는 이 경로를 거절한다.

native detach는 원래 객체의 RLock 아래 한 번만 command34를 호출한다. 직전 callback/current 검사가 철회되면
효과 전에 거절한다. syscall 또는 후속 readback이 유실되면 attempted/Unknown을 보존하며 absence로 재시도하지 않는다.
관찰된 syscall 결과에도 `physical_release_verified/settlement_authorized`는 false다.
**이 native primitive 호출 전에 내구 intent를 보존할 책임은 제어 경로에 있으며, 그 중앙 Owned/S1 연결은 아직 미완료다.**

## 소유자 수명 경계

같은 원래 installer/FD가 남은 worker 재시작과 whole-owner 소실은 다르다. 마지막 FD close는 link를 제거할 수 있다.
close를 반환 Receipt로 쓰지 않으며 소실 뒤 새 FD/link/program을 채택하지 않는다.
이 증분은 bpffs mount/pin, host filesystem 쓰기, 새 credential/store나 노드 변경을 실행하지 않는다.
따라서 whole-owner 소실을 견디는 original link custody는 남은 필수 구현이고 기본 배포 builder도 아직 legacy다.
실제 집행 전 원래 platform-parent 경로·link 보존 방법의 영향 범위를 기존 승인과 대조해야 한다.
이미 승인한 hostPID/AppArmor/권한/mount 조합은 다시 승인 요청하지 않는다.

## 검증 수준과 다음 작업

[검증 원문 인덱스](../evidence/runtime-gpu-original-link-v0408-2026-10-07.json)를 따른다.
실제 로컬 signed SQLite/hash/CAS·C UAPI 헤더 대조와 TEST root/PID1/BPF/link 양성을 구분한다.
mode 변경 경쟁은 TEST exclusive foreign program을 원래 link detach가 건드리지 않는 native 대상 선택 시험이다.
실제 pilot kernel/root allocation/fence/FD/context/DMA/물리 반환의 증거가 아니다.

다음 P1-O3는 original link의 전체 소유자 소실 내구 custody 및 같은 전체 original inventory/current 중앙 Owned,
Known creator/parent job을 묶는 내구 detach 제어와 운영 builder 연결이다. syscall/원문 유실·철회·경쟁·재시작을 시험한다.
그 다음 실제 P1 GPU/전체 반환/적격 기존 중앙 비영 정산/멀티노드 → 같은 실제 P2 offline 공식 사용자 여정 →
P3 복구/RPO/RTO/고정 RC·최종 전체 회귀를 진행한다. 선택 UI나 부가 기능은 추가하지 않는다.
