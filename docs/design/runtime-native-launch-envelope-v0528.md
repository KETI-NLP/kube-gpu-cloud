# 첫 native 기동 capability 계약과 S1 이전 검증

## 실제 발견과 승인 범위 비교

기존 native admission 코드는 이미 rootful namespace/chroot/device 구성 mask와 original driver-FD 접근을 요구했다.
CPU mask는 `runtime_sandbox_current.ADMISSION_CAPS`의 bits0/1/3/5/6/7/8/18/21/27, GPU는 여기에 bit19, CNI는 별도의 bits21/12/13이다.
v506에 기록된 workstation1 전용 실행 envelope는 drop ALL + SYS_CHROOT18/SYS_PTRACE19/SYS_ADMIN21/SETPCAP8/NET_ADMIN12/NET_RAW13이다.
기존6은 metadata child의 CNI installer 요구4를 충족하지만 CPU/GPU broker의 기존 native 요구를 충족하지 않는다. 요구 mask 자체를 이번에 늘리지 않았다.
실제 같은6-capability 임시 Pod에서 CapEff/Prm/Bnd 모두 이6만 전달되고 NoNewPrivs1/Seccomp2임을 확인했다. privileged GPUOperator helper의 더 큰 mask를 이 Pod의 권위로 대체하지 않았다.
기존6에 없는 CHOWN0/DAC_OVERRIDE1/FOWNER3/KILL5/SETGID6/SETUID7/MKNOD27은 이번에 부여하지 않았다. 기존 승인과 다른 명시적7 변경분이며 기존 RBAC 부족이나 노드 꺼짐이 아니다.
현재 승인된 hostPID/Unconfined/RO host root/RW platform-parent와 workstation1 조건부 kubelet 전환을 전체 privileged·hostNetwork·RKE2/containerd 재시작·다른 node 전환·DB/PVC 변경 허가로 확장하지 않는다.

## 구현 계약

`runtime_gpu_host_runtime._validate_launch_envelope`는 독립 입력 해독 후 기존 daemon profile 검사를 먼저 실행한다.
execution이 명시된 v3/v4만 기존 GPU_ADMISSION_CAPS와 CNI_CAPS의 합집합13을 현재 호출 thread의 실제 UID/GID·CapEff/Prm/Bnd로 검사한다.
caller가 mask·PID/status reader·callback·임의 profile을 선택하지 않는다. CNI metadata child의 bootstrap mask3은 그대로이며 native13을 daemon에 부여하지 않는다.
`_configured`에서 link pin/current bootstrap·첫 writable S1를 열기 전에 거부한다. 최초 host-install intent/header를 소비하거나 원래 Unknown을 수정하지 않는다.
이 검사는 deny-only technical preflight이지 현재 native/source/central permission/deadline/allocation/fence의 positive proof가 아니다. 효과 직전 기존 native/OS/current/CAS 재검사를 그대로 유지한다.
legacy v1/v2 metadata-only와 execution=None bootstrap의 기존 해독·launch 조건은 유지한다. readonly inspect 및 기존 signed Owned의 read/cleanup/recovery에는 NEW native admission을 요구하지 않는다.
`check_first_inputs`의 독립 입력 검사가 이 검사나 실제 native 수용을 대신한다고 보고하지 않는다. 이번 guard의 보장 지점은 첫 writable S1 이전이며 listener/manager resource publication 자체의 무효과 인증은 아니다.
SQL/DTO/API·중앙 usage/release·원장·Credit·새 journal/key/authority는 추가하지 않는다.

## 최종 결과

기준 `6832866` / schema062·실제 제품 image523/host Python527/source revision6 유지다. 개발528 사전 검사는 아직 실제 host에 설치하지 않았다.
workstation1의 기존 승인6-capability 임시 Pod에서 실제 CapEff/Prm/Bnd·NNP1/Seccomp2를 읽었다. CNI 검사는 통과하지만 기존 native+CNI 고정13 요구 중 CHOWN/DAC_OVERRIDE/FOWNER/KILL/SETGID/SETUID/MKNOD7이 없다.
`_configured`의 첫 writable S1 전에 기존 native/CNI mask를 함께 검사한다. 새 capability·권위·회계기0·native 효과 직전 재검사/metadata-only/read/Owned 경계 유지다.
신규45 포함 관련14파일 **553 수집/실행/통과**·fail/error/skip0·경고2·고유 case/동일 final source/collection-JUnit exact다. 전체550파일 **15,198 수집만/전수 실행0**이다.
실제 GPUMap/NVML/CDI 원문3·device-plugin/DCGM 현재 프로세스 후보2를 읽었다. 이는 다음 실행자·allocation/fence/물리 반환 권위가 아니다. native/state/netns 경로는 아직 부재다.
임시 Pod1/NetworkPolicy1은 원래 UID 조건 정리·제품4 spec/Ready와 원래 node/helper 보존이다. 추가 capability/host write/kubelet 신호/source CAS/새 group·예약·GPU·수동 DB/보존35DB·기존 pilot DB 접촉0이다.
source1479 중 기존1 변경/신규 test1·native70/SQL-lock63/원본11/frozen45/history/직전 private371 보존이다. **첫 native/Owned/GPU/독립 물리 반환/기존 비영 중앙 정산·첫 배포판 미완료**다.
**다음 P1-O3 개발·시험:** 기존 승인6과 다른 위7의 workstation1 전용 Pod capability 변경분을 먼저 확정한다. scoped native parent13과 metadata child CNI3을 구분·privileged=false/NNP/RO host root/RW exact parent/hostNetwork=false/DB·다른 node 변경0 경계다.
그 뒤 current coherent 설치 조합과 독립 opaque·actual group/Pod selector·original manager FD를 준비→효과 직전 권한/UID/boot/scope/primary feature·공유 Pod 영향→checked first whole/조건부 원복·Owned 복구→GPU/독립 raw/headACK/current/물리 반환·기존 중앙 usage/release·원장·Credit 비영 정산/멀티노드→같은 P2 사용자·복구→P3 수용/최종 전수 실행이다.
동일 승인 재질문/기존 공급·rollout만 대체 작업으로 반복/새 예약의 성급한 Unknown 생성/강제 해제/guard 완화/선택 기능·종료 조건 축소0이다.

## 실패·경쟁·재시작 시험과 증거 한계

신규45는 고정 mask/누락7, v3/v4의 CNI positive와 native rejection before writable S1, actual /tmp S1의 Unknown 원문을 보존하는32 경쟁/새 호출,
원래 Unknown의 readonly reopen2와 NEW launch 검사 부재, disposable TEST user namespace의 실제 thread kernel mask positive1 및13bit×Eff/Prm/Bnd39 누락 거절이다.
v3/v4 shape는 실제 closed parser로 먼저 검증한다. TEST uid/cap seam은 사전 해독 뒤에만 사용하고 guard 자체는 monkeypatch하지 않는다. syscall kernel40은 positive host/native 권위가 아니다.
첫45는43 통과/2 실패: TEST root seam이 input validation보다 먼저 적용됐고 v4 fixture의 install directory를 두 번 만들었다. TEST 입력/실제 예외 이름만 보정했다.
집중45와 초기 related 실행은 최종553에 중복 합산하지 않는다. 첫 related 중 TEST 경쟁을 fake byte stand-in에서 실제 S1 Unknown 보존으로 강화했다. 그 source_changed 실행은 최종으로 채택하지 않고 안정 source로14파일을 새로 실행했다.
실제 첫 host 입력 읽기는 `ctr tasks info` 미지원 exit3 뒤 중단됐으며 두 번째 검토 driver는 출력 파일 이름 충돌로 host exec 전에 중단됐다. 세 번째는 원래 current API containerID의 tasks list/held kernel incarnation을 재검사했다.
실제 InfrastructureKernelProcessHandle의 원래128MiB bound를 사용해 DCGM ELF를 읽었다. 진단 PID·candidate CDI/NVML/GPU mapping을 다음 executor 권위로 채택하지 않았다.
첫6-cap Pod driver는 snapshot의 node 필드명을 잘못 사용해 create 전에 KeyError로 중단됐다. 원래 driver/실패를 보존·검토 driver의 실제 UID/boot 비교로 수정했고 create는1회다.
임시 객체 정리는 original UID precondition의 Pod/NetworkPolicy DELETE1씩이며 GET 부재는 물리 반환/emptyDir 소거/CNI packet enforcement 증거가 아니다.
기존 제품 image523과 host527은 그대로다. 개발528 guard를 설치했다거나 actual first native/GPU를 통과했다고 주장하지 않는다. full collection은 full pass가 아니다.

## 다음 실행에서 유지할 경계

위7개의 전용 Pod capability delta가 확정되기 전에는 이를 추가하거나 FIRST/native·kubelet signal·새 group 예약을 실행하지 않는다.
정적 독립 입력 준비와 효과 직전 current 권한·scope expiry/UID/boot·원래 FD 검사는 필수다. scope 만료 `2026-10-11T15:08:20.940314Z`를 임의로 연장하지 않는다.
source revision6/ACK0/빈 retained·session0/관측 부재는 독립 allocation/fence/물리 반환/정산 권위가 아니다. incoming CRI packet/합성 fixture를 자기 승인하지 않는다.
중앙 Unknown/Credit/slot 강제 해제·수동 SQL·새 회계기·기존35DB/old pilot 접촉0을 유지한다. 완료 조건은 기존 P1→같은 P2→P3의 실제 증거와 최종 전수 실행이며 staging helper 종료로 축소하지 않는다.
