# 사용자 LWS 최초 OCI와 원래 실행 custody 생성

2026-10-05 KST, v0.298, 기준 `062d0c1`, DB schema062. 기존 경로는 원래 signed bootstrap을 복원할 수 있었지만,
원래 사용자 입력에서 최초 비공개 OCI 파일과 같은 실행의 custody를 만드는 공급 경로가 없었다. 이번에는 이 경로를
구현했다. program/image는 필수이며 Secret 값을 요청자가 지정할 수 없다. 실제 sole creator/CRI 연결과 독립
allocation/fence·GPU 실행·전체 반환·같은 LWS 비영 중앙 정산 수용은 아직 미완료다.

[검증 기록](../evidence/runtime-initial-provision-v0298-2026-10-05.json)은 로컬 실행과 합성 공급자, 실제 pilot 미배포를 구분한다.
구현은 [runtime_provision.py](../../packages/agent/src/gpu_platform_agent/runtime_provision.py)에 있으며 기존 중앙 회계,
runtime guard, source head, deadline/device installer, signed journal과 bootstrap 구현은 수정하지 않았다.

## 최초 준비와 기존 실행 복원 분리

`prepare_bundle`은 아직 생성하지 않은 target의 `spec_sha256=0…0`만 받는다. 원래 `ServingProgram`과 검증된
`ImageRootfs`, 원래 allocation raw·GPU mapping, trusted provisioner의 명시적인 mount/netns를 요구한다.
호출자가 OCI body·argv·임의 환경 값·권한 bool을 보내는 공개 API나 CLI는 없다. 다른 이미지 unpack, netns 생성,
host mount 추가 또는 native 실행을 자동 수행하지 않는다.

원래 rank별 argv/cwd, literal 환경, CPU/memory, non-root·빈 capability·NoNewPrivileges·readonly image root,
명시된 namespace와 exact GPU device policy로 OCI config를 만든다. `$`, 빈 인수와 Secret 값은 literal로 유지한다.
기존 deadline 이름이 spec digest를 제외하는 규칙을 재사용하여 먼저 cgroup 경로를 정한 뒤 실제 OCI digest로 target을
완성한다. 기존 실행의 spec digest를 바꾸거나 hash 고정점을 요구하지 않는다.

새 bundle leaf만 원자적으로 생성하며 parent/leaf FD와 owner-only pin을 확인한다. `config.json`은 0600으로
O_EXCL 작성하고 file/directory fsync를 수행한다. 생성 후에도 원래 image/spec·mount/netns pin과 Kubernetes 입력을
다시 확인한다. 부분 작성, fsync 유실이나 후속 검증 실패의 원래 bytes는 남긴다. 같은 leaf를 덮어쓰거나 빈 directory를
기존 실행으로 채택하지 않는다. Secret을 포함하는 OCI bytes를 일반 record·오류·감사 출력에 넣지 않는다.

`create_node`는 **기존 provider의 `creation_lease`를 필수로 받아 그 안에서** head 조회와 현재 provider·clock을 검사한다.
원래 permission/ownership/allocation·boot·launch fence·start window를 확인하며, 아직 설치하지 않은 독립 deadline이나
GPU 반환 bit를 올리지 않는다. approved native ELF와 원래 runtime root pin도 실제 읽어 확인하되 실행하지 않는다.

그 다음 bundle에 원래 target/custody·journal/key 경로의 0600 `initial-custody.json`을 O_EXCL/fsync로 보존한다. 이는
한 번의 최초 공급 receipt이며 별도 operation journal/회계기가 아니다. 같은 bundle을 다른 fresh journal로 연결하려는
동시 요청이나 재시도는 거절한다. 원래 `RuntimeDispatchAuthority(create=True)`와 `SystemdDeadlineInstaller`,
`RuntimeHandler`, signed bootstrap을 구성하고 `GPUNode`와 bootstrap SHA를 반환한다. unit/device 설치와 native
Create/Start는 이 함수의 부수 효과가 아니며 기존 closed controller operation으로만 실행한다.

후속 입력·현재 권한 검사, bootstrap 작성 또는 provider lease 종료가 실패하면 owned journal handle만 닫는다.
claim/journal/bootstrap은 삭제하지 않는다. bootstrap이 남았다면 원래 SHA/pin/key로 기존 restore 경로를 사용한다.
bootstrap이 없는 초기 불확실 상태를 자동 복원하거나 새 root/key/generation으로 우회하지 않는다. Known은 같은 원래
Receipt를 재생하고 Unresolved는 재실행하지 않는다. 현재 owned 복구 권한은 기존 guard가 계속 검사한다.

## Secret과 저장소와 네트워크 입력 검사

Secret resolver는 주입된 기존 TLS Kubernetes transport로 exact namespace UID와 bound Secret name/UID/
resourceVersion/key를 읽는다. Opaque만 지원하고 삭제 중인 객체·stringData·누락 key·잘못되거나 비정규 base64·
UTF-8 오류·NUL·한도 초과는 거절한다. 빈 UTF-8 값은 허용한다. 같은 Secret의 여러 key는 한 응답에서 해결한다.
값은 원래 비공개 OCI 파일에만 들어간다. 새 credential 발급·Secret 쓰기·관측 token의 Secret 권한 전용은 없다.

현재 범위는 Secret key별 UTF-8 8KiB와 전체 process env 128KiB다. bind source는 nofollow로 접근 가능한 root/현재
provider owner이며 group/world-writable root는 허용하지 않는다. 따라서 임의 PVC permissions와 모든 사용자 쓰기 배치를
수용했다고 주장하지 않는다. 실제 managed output/driver mount의 접근 권한과 프로그램 쓰기 여정은 scoped 설치에서
확정·시험해야 한다. 이 제한을 이유로 기존 Secret/PVC 권한이나 내용에 자동 chmod/chown을 수행하지 않는다.

현재 rank의 PVC/PV name/UID·Bound 상태·volumeName·access mode와 PV claimRef의 namespace/name/UID를 대조한다.
trusted provider가 전달한 bind source는 실제 inode/device/owner/mode/rdev를 pin하고 symlink·부적절한 writable
source를 거절한다. character device는 parent FD의 metadata로만 검사하며 장치를 열지 않는다. netns는 실제 FD의
NS_GET_NSTYPE과 inode identity를 확인한다. 이 검사들은 **mount 내용의 불변성, PVC/PV에서 host source로의
물리 매핑, network policy 설치 또는 allocation 독점성의 증거가 아니다.**

namespace 유형 검사는 [Linux nsfs UAPI](https://github.com/torvalds/linux/blob/v6.12/include/uapi/linux/nsfs.h)의 ioctl을
사용한다. [OCI Linux 설정](https://github.com/opencontainers/runtime-spec/blob/v1.2.0/config-linux.md)의 명시적 namespace
path와 device/cgroup 입력을 구성하지만 실제 runtime·default filesystem/driver mount 수용을 대신하지 않는다.

이 pin과 API 재검사는 최초 공급용이다. mount/netns pin을 새 journal schema로 저장하거나 기존 bootstrap 계약을
바꾸지 않았다. 이후 native 실행과 복원에서는 실제 cooperating provider가 원래 managed mount 내용·storage mapping·
netns custody를 현재 검사해야 한다. 선언된 경로/hash를 실제 소유 증거로 승격하지 않는다.

## 실제 배포의 필수 경계

이 factory는 ordinary CRI가 이미 생성한 사용자 container 옆에 별도 runc 실행을 시작하는 NRI 관측 hook이 아니다.
배포할 sole creator는 원래 allocation·revocation/source writer와 같은 lease를 사용하고 일반 CRI의 별도 Create/Start를
배제해야 한다. fixture RLock/no-op lease, 자기 일관적인 program/image나 API metadata는 이 권한을 만들지 못한다.
별도 daemon이 기존 LWS Pod UID를 붙여 중복 실행하는 구성은 수용하지 않는다.

실제 image/rootfs·driver library/default filesystem mount·managed storage/CNI와 전용 runtime을 연결하고 native provider의
실제 독점 권위·우회 차단·모든 generation/thread/FD/context/DMA 반환을 검증해야 한다. API404·Pod 종료·device deny·
source ACK·새 Secret 확인을 물리 반환으로 추정하지 않는다. Unknown/Credit/slot과 원래 Gap은 그대로 보존한다.

실제 배포 전 exact artifact/host child/key/journal/listener·credential 목적지·필요한 mount/권한·타 workload 영향·rollback을
기존 isolated pilot 승인에 직접 대조한다. 동일 승인을 다시 묻거나 완료한 metadata/CPU diagnostic을 반복하지 않는다.
기존 RO helper를 RW로 바꾸거나 전역 RKE2/containerd/kubelet/NRI 설정을 몰래 수정하지 않는다.

## 시험과 다음 티켓

신규 시험은 실제 로컬 비공개 파일·sealed ELF·원래 journal/bootstrap을 사용한다. Kubernetes 객체·netns·OS/BPF와
sole creator/allocation provider는 fixture이며 실제 cluster authority로 해석하지 않는다. UID/RV/key·encoding·PVC/PV
변조, 파일/inode 교체, 32개의 초기 bundle/custody 경쟁, 부분 fsync/Secret 변경, 권한 철회, bootstrap 유실·lease 종료
실패와 Known/Unresolved 원래 재시작을 검증한다. 실제 일반 파일·symlink의 netns 거절과 character device 미개방도 검사한다.
최종 통과·전체 수집만·초기 실패/중단의 수치는 검증 기록과 최신 status에 분리해서 기록한다.

다음 P1-O3는 **실제 sole creator/CRI 연결과 현재 native provider의 scoped pilot 배포**다. 최초 공급 port가 완성됐다는
이유로 실제 provider 권위를 완료 처리하지 않는다. 실제 GPU/우회/독립 기한/재시작·단절/clock/전체 반환·같은 LWS 기존
비영 중앙 정산, 지원 다중 노드, 동일 offline 설치의 P2 사용자 여정과 P3 복구·배포 수용·고정 전체 RC까지 이어간다.
선택 UI나 새로운 부가 기능은 추가하지 않는다.
