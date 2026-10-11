# 승인된 native parent 권한의 실제 전달·FD 준비 수용

## 현재 승인과 범위

직전 요청은 workstation1 전용 Pod의 CHOWN/DAC_OVERRIDE/FOWNER/KILL/SETGID/SETUID/MKNOD7이었다.
이번 실제 사용자 응답 “그래 승인할테니까 진행하자. 앞으로 이런건 물어보지말고 그냥 진행해.”를 그 변경분 승인으로 적용했다.
자동 goal continuation을 승인으로 취급한 것이 아니다. 승인된 동일 범위의 반복 질의는 하지 않는다.
기존 SYS_CHROOT/SYS_PTRACE/SYS_ADMIN/SETPCAP/NET_ADMIN/NET_RAW6에만 위7을 추가했다.
새 mask·회계기·중앙 정책·SQL·source 등록/회전 변경0이다. metadata child CNI3 정책도 그대로다.
실제 metadata child를 node에서 기동한 것은 아니므로 CNI3 축소의 이번 긍정 증거는 로컬 disposable TEST userns 회귀다.

전용 system namespace의 workstation1 Pod1만 사용했다. root UID/GID0·dropALL·privileged=false·NNP1·RuntimeDefault/seccomp2·AppArmor Unconfined·hostPID=true·hostNetwork=false·automount=false다.
호스트 루트는 RO·정확한 `/var/lib/gpu-platform`만 RW이며 이번 host 파일 쓰기는0이다. kubelet 설정 RW mount도 이번 읽기 시험에서는 추가하지 않았다.
다른 node 전환·RKE2/containerd 재시작·DB/PVC·old pilot·Unknown/Credit/slot 강제 해제·host-root device filter 변경을 이번 승인으로 추론하지 않았다.
추가7은 자격/UID 전환·device inode 구성·원래 child 정리 등에 필요한 기술 권한이며, tenant나 물리 반환 권위가 아니다.

## 실제 결과와 실패 구분

추가7의 CapEff/CapPrm/CapBnd 정확 전달, 기존 CNI 사전 검사와 native+CNI13 mask 일치를 실제 invoking thread에서 확인했다.
그러나 GPUMap 수집은 기존 `capture_mapping`에서 RuntimeGPUDeviceSpecRejected로 거절됐다. 원본 driver·실패 출력·terminal을 보존했다.
별도 진단의 `/dev/nvidiactl`, `/dev/nvidia0`, `/dev/nvidia-uvm` O_RDONLY open은 errno1/EPERM·nvidia-smi exit255다. `/dev/nvidia1`은 errno2였으며 물리 반환 증거로 해석하지 않았다.
추가 capability는 GPU device 허용 정책 변경이 아니다. 정확한 ancestor device filter·driver 실패 원인은 이번에 증명하지 않았으며, 새 privileged/GPU resource/device 허용으로 우회하지 않았다.
기존 관리 creator/S1 경로와 실제 장치 접근 경계를 먼저 대조한다. 원래 helper의 GPUMap/CDI/NVML 후보를 native allocation/fence 현재성으로 대신하지 않는다.

첫 FD 진단은 host cgroup view 진입 전에 ShimIdentity를 읽어 거절됐다. 제품 결함이라고 보고하지 않고 원본 실패를 보존·별도 검토 driver를 기존 공식 순서로 수정했다.
최종 같은13-cap Pod에서 OriginalCgroupView 진입/current, 원래 kubelet ELF/argv/start-ticks·kernel FD와 기존 primary stream의 SO_PEERCRED/SO_PEERPIDFD·원래 kernel handle을 전후 대조했다.
보유 FD를 닫고 invoking cgroup namespace를 원복·원래 defaults inode/bytes/99 부재·parent capability를 보존했다.
현재 PID1의 ELF·namespace로 만든 진단 policy는 읽기 시험의 기술 입력일 뿐 독립 승인 native manager 정책/FIRST 권위가 아니다.
FD는 시험 종료 뒤 살아 있는 manager custody가 아니다. 실제 첫 manager는 효과 직전 원래 FD를 새로 독립 보유해야 한다.

## 정리·회귀·불변 경계

Pod UID `3225f48a-5b58-4e3c-9bf4-d6962157b4c8`와 NetworkPolicy는 원래 UID 조건으로 정리했다.
API 부재는 GPU 반환·emptyDir 소거·fence 증거가 아니다. deny-all policy 생성도 실제 packet enforcement 수용이 아니다.
제품4 UID/spec/Ready·Secret hash·node UID/boot/helper·공식 TLS Draft1/placement1/Ready scope5/policy2/Credit 금액을 전후 대조했다.
동일 내부 fixture issuer/key/subject의 만료된 읽기 token2만1시간 갱신·제품/source credential 회전0이다. OIDC 제공자를 확정한 것이 아니다.
Credit as_of는 조회 시간이며 금액/권리 신원과 구분한다. scope 만료 `2026-10-11T15:08:20.940314Z`는 연장하지 않았다.

관련3파일111 수집/실행/통과·경고2·fail/error/skip0·66.19초다. 실제 local kernel/userns·TEST 중앙/metadata/native 긍정과 실제 node13 mask/FD 읽기를 구분한다.
전체551파일15,233은 수집만·전수 실행0·이전 v529 관련449 중복 합산0이다. 코드·시험 source1480 변경0이다.
SQL001..062/uv.lock·native70·원본11·frozen45·signed history·직전 private77+94 SHA 보존이다. 이번 DB fixture 기동/수동 DB/보존35DB/old pilot DB 접촉0이다.
첫 whole/Owned/GPU/독립 physical release/기존 중앙 비영 정산·P2/P3·첫 배포판은 미완료다. 제품 코드 변경이 아니라 승인된 실제 수용·진단 증분이다.

## 다음 필수 작업

추가7의 승인 대기는 해소됐다. 같은7을 다시 묻거나 단순 공급 반복으로 대신하지 않는다.
실제 device 접근 경계·기존 관리 creator/S1 순서를 대조하고, 독립 원문·opaque/native·current coherent 조합·actual group/Pod selector·원래 manager FD를 준비한다.
static 준비 없이 새 Unknown 예약을 만들지 않는다. 효과 직전 scope/권한/UID/boot/primary feature·공유 Pod 영향을 확인한 뒤 workstation1 checked first whole·조건부 원복·Owned를 실행한다.
그 뒤 실제 GPU/독립 allocation·fence/raw/headACK/current/물리 반환/기존 usage·release·원장·Credit 비영 정산·멀티노드→같은 P2 공식 사용자·복구→P3 운영/RC/최종 전수 실행이다.
