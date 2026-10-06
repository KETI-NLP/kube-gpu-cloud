# v0.387 관리 cgroup 밖 GPU 장치 접근 경계 — allocator의 필수 집행 primitive

2026-10-07 KST, 기준 `c7d8049`/개발 v0.387/DB schema062.
[검증](../evidence/runtime-device-boundary-v0387-2026-10-07.json),
[현재 상태](status.md), [남은 필수 티켓](../handoff/sol-development/04-remaining-work.md).
[기존 device 정책](runtime-device-policy-v0291.md), [GPU spec](runtime-gpu-spec-v0292.md),
[원래 journal](runtime-dispatch-journal-v0281.md), [publication](runtime-allocation-publication-v0307.md)을 유지한다.

## 구현과 결정의 범위

새 metadata sender 대신 실제 커널에서 실행 가능한 장치 경계 bytecode와 상속 readback을 구현했다.
기존 member의 device-allow만으로 다른 cgroup의 GPU 접근을 통제하거나 exclusive allocation을
증명할 수 없기 때문이다. **실제 allocator/current provider 및 운영 kubelet 진입점은 여전히 미구현**이다.
이번 primitive를 allocator 완료로 대체하지 않는다. 전역 설치 경로·journal operation·source·키·DB·회계기는
추가하지 않았다. 자동 CLI/worker 배포도 없다. 기존 `RuntimeDeviceInstaller`는 여전히 exact `DevicePolicy`만
허용하며, 새 boundary를 기존 member 설치 호출에 끼워 넣어 host root에 부착할 수 없다.

`cgroup_device_boundary.DeviceBoundaryPolicy`는 독립 installer가 승인할 정확한 driver character-device
major 집합과 원래 관리 parent의 **host hierarchy 절대 level/전체64bit cgroup ID**를 받는다. 최대16개
정렬·유일 major, level1..64와 non-root ID만 허용한다. root level0, root ID0/1, bool, wildcard,
base device major1/5, caller bytecode, maps, mutable ownership state, monitor 예외를 받지 않는다.
정책 SHA는 profile/major/level/전체 ID에 묶이며 원래 프로그램 identity와는 구분한다.

보호 major의 모든 minor/별칭·nvidiactl·uvm 접근을 관리 parent의 실제 descendants로 제한한다.
보호 character access의 알 수 없는 bit/zero 및 알 수 없는 device type은 거절한다. block/다른 major는
이 경계에서 그대로 통과하므로 전체 host의 null/tty/일반 IO를 deny-all 하지 않는다. 각 member의 exact
GPU UUID→device node/privilege/spec·device policy는 별도로 제한해야 한다. 관리 parent 안의 모든 실행에
특정 GPU를 독점 배정하는 기능이 아니며 다른 ancestor 제한을 override하지 않는다.

고정 helper123은 task의 actual ancestor ID만 읽는다. full64bit 비교·forward jump만 있고 map/반복/
사용자 제공 instruction/네트워크/셸 효과가 없다. [Linux helper 구현](https://github.com/torvalds/linux/blob/v6.6/kernel/bpf/helpers.c)
및 [cgroup device hook](https://github.com/torvalds/linux/blob/v6.6/kernel/bpf/cgroup.c)을 대조했다.
실제 두 kernel의 verifier 수용을 따로 시험했으며 다른 커널의 지원을 일반화하지 않는다.

## 기존 커널 경로의 재사용과 상속 검사

같은 `BpfDeviceKernel.loaded`가 exact 기존 DevicePolicy/새 DeviceBoundaryPolicy만 받는다.
고정 BPF_LOAD/INFO/GET_FD/QUERY/MULTI attach 이외 syscall·detach/replace/override는 추가하지 않았다.
같은 loader의 FD 회수, owner/원래 ProgramPin/readback, verifier log 비노출 조건을 유지한다.
`effective`는 기존 QUERY syscall에 고정 QUERY_EFFECTIVE1을 사용한다. effective query의 반환 flags0을
direct MULTI2와 혼동하지 않고 count/유일 ID/범위를 검사하며 오류를 빈 목록으로 바꾸지 않는다.

`current_effective(original_ancestor_fd, original_member_fd, original_pin)`은 서로 다른 원래 cgroup FD의
identity를 보존하고, original direct attachment·원래 program info 및 member effective 목록을 전후
재검사한다. direct root attachment만 있고 member에 상속되지 않는 경우, 중간 program 손실과 FD group
교체는 거절한다. 재시작 후 캐시로 통과하지 않는다. 같은 기존 journal lease와 cooperating writer 직렬화,
host cgroup namespace·원래 parent/path/FD pin·permission/current/boot는 **caller가 계속 검증해야 한다**.
이 sampled readback만으로 원자적 ownership/AllocationOpen/current를 만들지 않는다.

## actual 영향과 검증 수준

승인된 subject `user-25cp2`, cluster/node UID·boot·helper UID/controller/read-only host mount·Ready/
restart/image/containerID와 kubeconfig inode/mtime를 전후 확인했다. 17:32 UTC 읽기 전용 진단은
workstation1의 TITAN RTX/driver610.43.02/kernel6.8.0-134-generic/major195·235,
spark-6bd6의 GB10/driver580.95.05/kernel6.11.0-1016-nvidia/major195·500을 확인했다.
두 GPU의 compute mode는 Default다. H200 필수 조건이나 권한 부족/노드 꺼짐 문제로 바꾸지 않는다.
이 조회는 완전한 driver capabilities/host GPU 이용자 census가 아니다. nvidia-smi는 driver control query를
수행하므로 원래 private receipt의 `GPU_open=false` 묶음 flag를 문자 그대로 no-driver-open 증거로 쓰지 않는다.
실제 CUDA allocation/workload·reset·compute-mode 변경은 수행하지 않았다.

17:34 UTC 두 노드에서 각2개 정책(전체64bit ID2종)을 임시 LOAD/INFO하고 원래 FD4개를 닫았다.
각 프로그램은 map0/미부착이고 두 kernel verifier가 승인했다. 이 ID들은 승인된 parent inode가 아닌
**verifier 시험 상수**다. helper의 실제 반환값/관리 ancestry/access allow-deny 집행·실제 allocator를
시험한 것이 아니다. cgroup attach/task 이동/host 파일·RKE2/kubelet/CNI/NET/RBAC/DB/Unknown 변경0이다.
original parent·driver 전체 major·원래 journal intent/result를 갖춘 전역 설치는 아직 구현·수용하지 않았다.
actual image350/payload9b8e9c8/pair365 그대로이며 보존35DB 접촉0이다.

로컬 bytecode/access 행렬·64bit alias 거절·UAPI·원래 loader·상속 query·중간 손실/재시작은 TEST 모델이다.
최종 수집/실행/통과와 fresh wheel/offline 결과·초기 실패는 검증 JSON과 최신 status에 구분한다.
실제 root/member 부착·FD 전달·context/DMA 반환·중앙 비영 정산·P2/P3/RPO/RTO/RC 증거로 올리지 않는다.

## 다음 P1-O3 완료 조건 — 선택 기능이 아닌 필수 경로

1. 원래 host cgroup namespace/관리 parent FD·absolute level·원래 manager/deadline-anchor와 전체 driver
   major를 실제로 고정한다. parent 안의 concurrent member를 기존 중앙 예약/current·원래 creator/journal
   custody와 함께 배타적으로 소유하는 실제 issuer를 구현한다. source publication/Open을 gate receipt나
   관측 시각에서 만들어내지 않는다. 별도 소유 DB/회계기·default-positive callback은 허용하지 않는다.
2. root GPU 경계 부착은 GPU Operator/toolkit/device-plugin/exporter·host graphics/CUDA·다른 Pod의 신규
   driver 접근에 영향을 준다. 승인된 hostPID/caps/read-only host root/RW platform-parent 조합과 별개로
   정확한 영향 대상·기존 FD/context·중간 실패 보존/운영 복구를 대조한다. 무조건 부착하거나 원래 privilege를
   tenant에 주지 않는다. 프로그램 detach/reset/재부착을 암묵적 rollback으로 사용하지 않는다.
3. 같은 original member device policy·independent deadline/native/source·운영 CRI 경로에서 actual allow/
   deny·race·권한 철회·재시작·clock/단절·FD 전달 우회·전체 generation/context 반환을 시험한다. Open/mknod
   차단은 이미 열린 FD/context/DMA를 회수하지 않는다. Pod 종료/API404/NVML 관측 부재도 반환 권위가 아니다.
4. 적격 실제 물리 반환과 현재 중앙 심사를 통해 같은 실행의 기존 usage/release·원장·Credit 비영 정산 및
   멀티노드를 수용한다. 이후 동일 offline 설치의 P2 공식 여정→actual P3 복구/RPO/RTO→고정 RC다.
   v386의 미재현 최초 source Begin 거절은 실제 반복 시작 안정성 조건에 그대로 남긴다.
