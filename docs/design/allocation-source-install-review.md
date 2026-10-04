# 할당 source 설치·운영 영향 검토 — v0.47

v0.300은 [동일 CRI native 호출과 PID 입출력](runtime-cri-native-io-v0300.md)을 우선한다. 로컬 library만 구현했고
actual cluster/node/helper/global runtime/Secret/managed DB/GPU·중앙 회계·source/key/Gap/Unknown 변경0이다.
지정 shim root는 routing 주소이고 실제 native 실행은 원래 owner-private root/bundle/sealed ELF를 사용한다.
PID handoff·CRI selector·fixture lease는 물리 권위가 아니다. 새 standalone permissive BinaryName이나 observer를
배포하지 않는다. 다음 실제 sole provider/BinaryName은 원래 OCI/image/mount/CNI 소유와 inline watchdog/program,
cgroup 모드 및 SIGTERM→KILL을 연결해야 한다. 실제 scoped artifact/child/key/journal·mount/권한·config 적용/
재시작·타 workload 영향과 원래 pin/artifact rollback을 기존 pilot 승인에 직접 대조한다. 기존 RO helper를 몰래
RW로 바꾸거나 global runc/SystemdCgroup 설정을 이 library의 미지원 옵션 때문에 변경하지 않는다.
완료한 parser/PID/stdio와 metadata를 반복하지 않으며 actual GPU/전체 반환/LWS 정산·동일 설치 P2/P3·RC는 미수용이다.
아래는 당시 이력이다.

v0.299는 [사용자 LWS 지정 CRI 선택](user-lws-cri-routing-v0299.md)을 우선한다. 이미 승인된 pilot의 exact
cluster/node/boot와 helper UID/RO mount를 전후 대조하고 제한된 설정 읽기만 실행했다. 현재 metadata와 원문 설정은
active handler custody나 allocation/fence 권위가 아니다. 실제 runtime/helper/GPU/Secret/DB·중앙 회계 변경0이다.
NRI-only pre-Start는 upstream timeout/단절의 fail-open 회귀 때문에 독립 집행으로 채택하지 않는다. global
required_plugins를 추가하거나 원래 observer의 키/capability를 변경하지 않는다. 다음 동일 CRI의 scoped native
binary/root/bundle/pid/stdio·기한/device/provider와 전용 class 배포는 타 workload 영향·필요 mount/권한·config 적용/
재시작·원래 artifact/pin 기반 rollback을 기존 승인에 직접 대조한다. 동일 승인을 다시 묻거나 class 선택/metadata
읽기를 반복하지 않는다. native/GPU/전체 반환·같은 LWS 비영 정산 및 동일 설치 P2/P3·고정 RC는 미수용이다.
아래는 당시 이력이다.

v0.298은 [최초 OCI와 custody 공급](runtime-initial-provision-v0298.md)을 우선한다. 로컬 최초 공급 port만 추가했으며
실제 host/global runtime/helper mount·권한·Secret/managed DB/GPU/원래 source·중앙 회계 변경0이다. 실제 배포는 명시적인
managed mount/driver/default filesystem·netns/CNI, original source/allocation/creation lease와 단일 CRI 실행 주체를
공급해야 한다. 기존 container 옆의 별도 runc는 수용하지 않는다. 새 observer·RW host child·privilege·listener/credential
목적지·타 workload 영향/rollback을 기존 isolated pilot 승인에 직접 대조하며 기존 RO helper/전역 설정을 몰래 바꾸지 않는다.
초기 namespace inode/PVC/PV 읽기는 내용 불변성/네트워크 정책/allocation 독점성의 수용이 아니다. 아래는 당시 이력이다.

v0.297은 [이미지와 실제 rootfs 검증](runtime-image-rootfs-v0297.md)을 우선한다. offline OCI digest 사슬과 실제 파일 내용·
소유/권한/xattr/link·원래 root inode를 기존 GPU v3 custody와 실행 전후 검사에 연결했다. local tmp decompression 외 실제
host/global runtime/helper mount·privilege/Secret/managed DB/GPU/중앙 회계는 변경하지 않았다. 독립 allocation/fence나
immutable filesystem 권위는 아니다. 다음 실제 producer/worker/CRI factory가 이 program/image와 Secret/mount/network
custody를 필수 공급하도록 exact artifact/child/key/journal/listener·주체·권한·타 workload 영향/rollback을 기존 isolated
pilot 승인과 직접 대조한다. 같은 승인/metadata/diagnostic을 반복하지 않으며 실제 GPU/전체 반환/LWS 정산은 미수용이다.

v0.296은 [사용자 프로그램 연결](runtime-user-program-v0296.md)을 우선한다. 기존 GPU native custody/bootstrap·중앙 권한
조회에 원래 draft/options·rank별 명령과 자원 검사를 추가했으며 실제 host/global runtime/helper mount·privilege·Secret/
managed DB/GPU·중앙 회계 변경0이다. image reference/annotation이나 Secret 이름·mount mode를 내용 검증으로 대체하지 않는다.
다음 실제 producer/worker/CRI factory의 mandatory program·verified rootfs·Secret/mount/network custody·원래 child/key/
journal/listener/주체·영향/rollback을 기존 isolated pilot 승인에 직접 대조한다. 같은 승인/metadata/diagnostic을 반복하지
않으며 v1 local 경로 통과를 v2 actual 배포/독점 GPU/전체 반환/LWS 정산 수용으로 승격하지 않는다. 아래는 당시 이력이다.

v0.295는 [중앙 현재 권한 연결](runtime-central-permissions-v0295.md)을 우선한다. 기존 handler/mTLS와 같은 원래 journal에
현재 제품 운영자·사용자 정책 조회만 추가했고 실제 cluster/host child/unit/GPU/Secret/managed DB/중앙 회계·원래 source/
key/outbox/Gap/Unknown 변경0이다. 조회의 중앙 소유 관계는 물리 장치 custody나 독립 fence 권위가 아니다. 실제 배포는 원래
native provider와 별도 제품 운영자 credential을 공급해야 하며 source ingest token을 전용하지 않는다. exact artifact/rootfs/
명령·host child/key/journal 지속성·listener/peer/operator credential 목적지·mount 내용/namespace inode·권한·타 workload 영향/
rollback을 기존 isolated pilot 승인과 대조한다. 동일 승인/diagnostic을 반복하지 않고 실제 producer/worker/CRI·GPU/LWS·
동일 설치 P2/P3·고정 RC로 이어간다. 신규 host/global runtime/helper mount·privilege 변경을 이번 수용으로 해석하지 않는다.

v0.294는 [GPU controller 상호 TLS](runtime-control-transport-v0294.md)를 우선한다. bounded accepted-socket port의 구현·
loopback 인증/복구 시험만 했으며 실제 listener/host child/key/journal·Secret/권한/mount/전역 runtime/GPU/중앙 회계 변경0이다.
trusted 배포가 기존 승인에 exact 대상·artifact/명령/지속성·listener와 peer credential 목적지·mount 내용/namespace inode·권한/
타 workload 영향/rollback을 대조하고 actual producer/current provider·worker/CRI에 연결해야 한다. mTLS 성공만으로 allocation/
fence/반환/정산 권위를 부여하지 않으며 동일 metadata/승인 질문이나 완료한 diagnostic을 반복하지 않는다.

v0.293은 [GPU node 복원과 actual 집행 시험](runtime-gpu-node-v0293.md)을 우선한다. 기존 isolated pilot 승인을 전용 transient
CPU service/원래 cgroup 검증으로 구체 대조하고 기존 두 helper/readOnly host mount·UID/boot/Ready/권한을 전후 확인했다.
현재 source 최종2exec/2unit/4attach와 별도 초기1회/membership 대조 보완 전2회의3exec/3unit/6attach는 모두 원래
InvocationID/PID/group으로 정리했다. 현재 source는 실제 `/proc/PID/cgroup`까지 원래 group과 대조한다.
비특권 child의 새 null 허용·zero/GPU 거절·같은 group의 deny-all/null 거절·exit0과 원래 program ID ENOENT를 확인했다.
직접 host 파일/전역 RKE2/containerd/helper mount·권한/Secret/DB/회계 변경0이지만 manager는 transient metadata/cgroup을
생성했다. 전체 host 쓰기0이나 이미 열린 GPU FD/context/DMA 회수를 주장하지 않는다. 새 원래 runtime child/key/배포
transport는 아직 설치하지 않았다. 다음 실제 producer/current provider·API/worker/CRI 연결·scoped 배포/GPU/장애/LWS·
동일 설치 P2/P3·고정 RC로 진행하며 같은 metadata/승인은 반복하지 않는다.

v0.292은 [GPU 매핑과 실행 spec 제한](runtime-gpu-spec-v0292.md)을 우선한다. 실제 원래 두 helper/readOnly host 범위에서
vendor XML UUID/minor·device lstat2exec와 현재 source 미부착 verifier2exec/8loads·원래 FD 회수를 수용했다. GPU 프로그램/
attach/task 이동/host 파일·global config/helper spec·privilege·mount/Secret/DB/중앙 회계 변경0이다. vendor query 자체의
driver 읽기는 있었다. 앞선 CSV 시도는 terminal 실패이며 구체 vendor 오류나 native 관측을 수용하지 않는다.
로컬 GPU profile은 아직 actual producer/CRI factory가 필수 공급하는 배포 경로가 아니다. 다음은 exclusive producer/current
provider·API/worker/CRI scoped 배포·같은 원래 artifact/rootfs/명령·managed mount 내용/namespace inode·분리 host child/key/
journal·system manager/native mount/주체/타 workload 영향/rollback의 고정이다. 기존 격리 pilot 승인과 변경분을 대조하되
동일 metadata/승인은 반복하지 않는다. 실제 attach/runc 준비/GPU 우회·기한/장애/전체 반환·같은 LWS 비영 정산은 미완료다.

v0.291은 [원래 device 정책](runtime-device-policy-v0291.md)을 우선한다. 같은 signed journal/lease의 원래 cgroup/program pin과
새 launch 검사만 추가했다. actual pilot 두 node의 미부착 LOAD/info·FD 회수8개는 verifier 증거이며 attach/task/GPU/host file/
global config/helper spec·privilege·readOnly mount/Secret/DB/회계 변경은0이다. root cgroup에 정책을 부착하지 않았다.
다음은 exact GPU mapping·privilege/spec 제한·exclusive producer/current provider와 API/worker/CRI의 scoped handler다.
원래 child/key/artifact/journal·system-manager/native mount·주체/타 workload 영향/rollback을 기존 승인에 대조하며 같은
읽기/승인 질문은 반복하지 않는다. 기존 GPU FD/context/DMA 회수·물리 반환·비영 중앙 정산은 별도 actual 증거를 요구한다.

v0.290은 [custody 복원과 설치 검사](runtime-bootstrap-v0290.md)를 우선한다. 원래 key/journal·target/native pin·source 정책을
재시작에 보존하고 검사 CLI를 offline 설치했지만 actual provider/CRI/host 실행기를 설치하지 않았다. 검사/서명은 GPU 권한이
아니다. 다음은 실제 device custody와 API/worker/CRI에 이 bootstrap을 연결한 scoped 배포·GPU/LWS·P2/P3·RC다. host path/mount/
주체·원래 artifact·rollback을 기존 pilot 승인에 구체 대조하고 같은 metadata/승인 질문은 반복하지 않는다.

v0.289 현재 판단은 [노드 실행 경로 조립](runtime-handler-v0289.md)을 우선한다. 기존 custody·OS 설치·current head·
OCI/native를 조립했지만 executable/CRI 연결·실제 allocation producer·node 배포는 미완료다. 실제 workstation1의
`/var/lib/gpu-platform`와 boundary-observer는 root0:0/0755이며 별도 runtime-custody child는 없었다. 기존 관측 경로를
runtime root로 전용하지 않는다. DBus/cgroup/기존 containerd 경로 metadata 읽기2exec/최종1exec·host/cluster 변경0이다.
다음은 고정 offline artifact/executable과 target별0700 runtime child/0600 key·journal 지속성·system-manager/native 호출
mount/주체·payload/build SHA·rollback을 실제 producer/device 정책/API/worker/CRI 연결 산출물에 고정하고 기존 격리
pilot 승인에 대조하는 것이다. 경로 존재/부재와 socket 모드가 설치/쓰기/권한 확장을 승인하지 않는다. 기존 readOnly helper를
몰래 writable로 바꾸거나 전역 RKE2/containerd를 변경하지 않는다. 같은 metadata/승인을 반복하지 않으며 GPU/LWS·P2/P3·RC는 남는다.

v0.288 현재 판단은 [설치와 재시작 복구](systemd-deadline-install-v0288.md)를 우선한다. 동일 custody/journal의
unit 설치·원래 pin 관측·Known/Unresolved 재개·owned stop을 구현했고 실제 dev user-manager CPU 정상/유실2시험·
최종 unit6개 정리를 수용했다. production node unit·actual allocation/fence/GPU 권한이나 LWS 정산 수용은 아니다.
다음은 actual allocation custody producer/node handler에 installer/current-head/native transport를 조립한 전용 pilot 배포다.
exact host child path/owner/mode·비밀 전달·journal 지속성·system DBus/runtime mount와 호출 권한·config/reload 필요 여부·
타 workload 영향·원래 InvocationID rollback을 기존 격리 pilot 승인에 대조한다. 배포 경로/소유권은 아직 미확정 입력이며
이 문서가 새 host 권위를 부여하지 않는다. 기존 readOnly helper를 몰래 writable로 바꾸거나 전역 RKE2/containerd 정책을
변경하지 않는다. 같은 읽기/ACK/승인은 반복하지 않으며 실제 GPU 전체 반환/LWS·동일 설치 P2/P3·RC는 남는다.

v0.287 현재 판단은 [원래 OS 기한 연결](runtime-native-deadline-v0287.md)을 우선한다. 두 pilot node의 도구/DBus/cgroup
가용성은 실제 읽기로 확인했다. 기존 readOnly helper는 변경하지 않았고 unit/native CPU/GPU를 실행하지 않았다.
production readback gate도 기존 provider의 독립 deadline 권한을 올리지 않는다. 다음은 고유 target의 unit3/CPU native
설치 transaction과 실제 allocation producer/node handler다. 새 host journal/root/bundle의 path/owner/mode·비밀·지속성·
mount/권한·원래 unit invocation 복구/정리와 타 workload 영향을 기존 격리 pilot 승인에 대조한다. 기존 helper를 몰래 writable로
바꾸거나 전역 RKE2/containerd 정책을 변경하지 않는다. 같은 도구/읽기/ACK 승인은 반복하지 않으며 GPU/LWS·P2/P3·RC는 남는다.

v0.286 현재 판단은 [현재 head 연결](runtime-allocation-head-v0286.md)을 우선한다. 기존 outbox/remote·guard/journal의
로컬 source currentness를 연결했지만 node host의 실제 allocation producer/handler를 설치하지 않았다. 서명/head/ACK는
device custody·fence·독립 deadline 권한이 아니다. dev host의 변경 guard CPU2시험은 user unit10개 정리로 끝났고
그 시험에 actual head reader는 설정하지 않았다. 다음 설치는 actual allocation custody·node handler/containerd/OCI와
이번 reader의 원래 source/outbox/custody 조립이다. 권한·지속성·config/reload/rollback·타 workload 영향은 concrete diff로
기존 격리 pilot 승인에 대조하며 같은 승인/읽기/ACK를 반복하지 않는다. GPU/LWS·P2/P3·RC는 미완료다.

v0.285 현재 판단은 [보호된 native 실행](scoped-native-launch-v0285.md)을 우선한다. dev host의 고유 CPU container/
user unit 범위에서 sealed Create/Start와 같은 journal 재시작·실제 Start Receipt 유실/무재실행을 확인했다.
최종 정상/유실 시험의 정확한 unit10개를 정리했으며 전역 host 정책/system-manager·cluster/node·source/GPU는 변경하지
않았다. TEST-ONLY current reader는 실제 allocation/source 권한이 아니다. dev bundle FD 동작은 확인됐고 다음 설치는
actual current reader/custody·node handler의 권한/지속성/config/reload/rollback·실제 containerd/OCI 호출 영향을 기존
격리 pilot 승인과 대조한다. 같은 승인/읽기/ACK/설치를 반복하지 않는다. GPU/LWS·P2/P3·RC는 미완료다.

v0.284 현재 판단은 [native State와 PID 연결](native-runtime-state-v0284.md)을 우선한다. 같은 dev CPU 범위의
sealed State/PID·기존 journal 재시작을 수용했고 정확한 user unit5개를 정리했다. 실제 pilot source GET은 기존
head16/Gap·실행/회계 false이며 node host에 새 handler·권한·config/reload를 설치하거나 source를 등록하지 않았다.
이 negative readback이나 local custody는 실제 allocation/fence 권한이 아니다. 다음은 actual allocation/source current
reader·같은 custody와 node system-manager handler의 영향/권한/지속성/config/reload/rollback 대조다. sealed
Create/Start의 bundle FD 저장 경로도 실제 확인한다. 같은 승인 질문/읽기/ACK는 반복하지 않는다.

v0.283 현재 판단은 [OCI 기한 연결](oci-deadline-v0283.md)과 [최신 상태](status.md)를 우선한다. 실제 dev host의
rootless CPU container1개와 고유 user unit5개만 생성·정리했고 global host 권한/정책·서비스·cluster/node·GPU·DB는
변경하지 않았다. 이는 node root handler의 승인/설치/현재 source/독립 fence/전체 GPU 반환 수용이 아니다.
다음 설치는 actual current head/native State/PID·system manager/handler 권한·지속성/config/reload/rollback 영향을
기존 격리 pilot 승인과 대조한다. 같은 질문/읽기/ACK는 반복하지 않는다. GPU/LWS 비영 정산·P2/P3·RC는 미완료다.

v0.282 현재 판단은 [OS 절대 기한](systemd-deadline-v0282.md)과 [최신 상태](status.md)를 우선한다.
개발 host의 user manager에 고유 transient unit3개/CPU2개만 만들고 기한·pidfd/cgroup를 시험한 뒤 unit을 정리했다.
기존 host daemon/config·cluster/node·GPU·managed DB 변경0이며 owned Persistent stamp2개는 보존한다.
user diagnostic/WakeSystem=no는 node production의 독립 deadline 권한이 아니다. 다음은 actual current head/custody·
CPU OCI cgroupsPath/process/exe·launch 전 OS 확인·우회/단절/restart/manager 장애/전체 generation이다.
actual system manager/boot·anchor/runtime root/spec·handler 지속성/권한/config/reload/rollback의 concrete 영향을 기존
pilot 승인과 대조한다. 같은 승인/읽기/ACK/설치를 반복하지 않으며 GPU/LWS 비영 정산·P2/P3·RC는 미완료다.

v0.281 현재 판단은 [내구 dispatch 연결](runtime-dispatch-journal-v0281.md)과 [최신 상태](status.md)를 우선한다.
v0.278 actual imports 읽기는 완료됐고 S1 진단 관측/원본 relay 수용은 [v0.275](observation-node-relay-actual-v0275.md)의
증거를 따른다. 아래 초기 S1 미실행/다음 작업 표기를 현재 작업으로 반복하지 않는다.
S3는 guard와 sealed ELF/private root/spec native transport를 로컬 수용했다. 개발 호스트 runc State2회이지 actual
node Create/Start·current head/custody·독립 OS deadline·전체 GPU 반환 수용은 아니다. live authority/정산 수용은 없다.
기존 signed journal 저장/불변 trigger/EXTRA/flock은 native intent/result에도 재사용했지만 current_reader는 시험용이다.
새 중앙 권위/회계/SQL·config/socket/host 설치 변경은 없다. 다음 설치는 해당 concrete handler/host 영향·지속성·복구를
기존 격리 pilot 승인과 대조한다. 준비되지 않은 설치의 포괄 승인이나 완료한 읽기/ACK 승인은 다시 요청하지 않는다.

v0.123 [오프라인 후보 검토](nri-s1-offline-review-contract.md)에서 현재 UID 조회에는 `namespaces/kube-system get`·`selfsubjectreviews create`가 추가로 필요함을 확인했다. 아래 S1 초안의 node-only ClusterRole은 이 진입점에 충분하지 않다. 실제 image/manifest·Pod Security·socket/host journal 권한과 승인 검토가 없어 S1 `NotReadyForApproval`은 유지된다.

후속 v0.122의 [로컬 canary 사전검사](nri-canary-preflight-contract.md)는 등록/key/boot/outbox를 확인하는 주입 연결 실행기만 추가한다. image/manifest·현재 node UID provider·socket 권한 검토가 아직 없으므로 이 문서의 S1 `NotReadyForApproval` 판정과 host-level 변경 범위는 유지한다.

2026-09-18. [source 조사](allocation-source-review.md)와 [다음 구현](allocation-lifecycle-v2-design.md)에 대한 배포 검토다. **판정: 실제 authority 설치는 NoGo, NRI 관측 canary는 NotReadyForApproval.** 배포 가능한 image/manifest는 아직 없으며 이번에 설치/등록/설정 변경을 하지 않았다. 아래 객체/자원은 설계 상한이지 렌더링 완료된 manifest 실측 수가 아니다.

## 범위별 결정

| 단계 | 범위 | 이번 상태 |
|---|---|---|
| S0 | 개발 호스트 Python v2 모델·callback inbox·NRI fake peer 적합성 | 다음 구현 가능; 실제 socket/클러스터 변경 없음 |
| S1 | workstation1의 NRI 관측 canary + 지정 namespace의 CPU0GPU 시험 | 코드/image/bundle 완성 후 설치 검토; 현재 미승인·미실행 |
| S2 | spark-6bd6까지 관측 확대·arm64 검증 | S1 수용 후 별도 변경 범위 제시 |
| S3 | 실제 allocation authority·launch fence·독립 deadline/반환 | 선택 profile·runtime 변경·우회/장애 수용이 없어 NoGo |
| DRA 전환 | 기존 advertiser 교체·Claim/CDI 경로·장치 지원 | 별도 migration 검토; S1/S2에 포함하지 않음 |

기존 Volcano1.15.2/LWS0.10.0 설치·GPU0 CPU 시험 승인은 유효하다. 그 승인을 host NRI plugin 등록·kubelet/CRI 변경·DRA 전환 승인으로 확장하지 않는다. 단순 socket 존재 조회와 plugin Register는 구분한다. 후자는 runtime의 callback 대상 목록을 바꾸며 CPU 시험도 기존 컨테이너 생성 경로에 영향을 줄 수 있다.

## S1 구체 배포 초안

대상 cluster UID는 `6ed4093c-ef08-4bab-947c-d60283ac91d1`, 첫 node는 workstation1/UID `cc37d04e-4cc6-4613-b278-7b1f5ee6bea2`다. 이 선택은 관측 canary 설계이며 노드를 이미 확보/배타 예약한 사실이 아니다. 최종 제출 전에 현재 node UID/boot·기존 workload 소유자/유지보수 허용 조건을 다시 확인한다.

| 객체 | 설계 수량·권한 |
|---|---|
| Namespace | gpu-platform-source-system1, gpu-platform-source-trial1; 총2 |
| ServiceAccount | system namespace boundary-observer1; 사용자 kubeconfig 재사용 안 함 |
| ConfigMap |1; 고정 cluster/node/source/profile·관측 Pod UID allowlist·크기/시간 제한 |
| DaemonSet |1; 첫 단계 node affinity metadata.name=workstation1, 기대 Pod1; 전 노드 rollout 금지 |
| Role / RoleBinding | trial namespace에 각각1; 대상 Pod get/list/watch만, secrets/exec/create/delete 권한 없음 |
| ClusterRole / Binding | 각각1; nodes get만, resourceNames=[workstation1]; node UID는 본문 대조 |
| CPU 검증 Job | trial namespace1; GPU 요청0, deadline300초, restartPolicy=Never |
| 합계 | 최대10개 새 최상위 객체; controller 자식 Pod·SA token은 별도. 기존 이름 충돌 시 생성 중단 |

CPU Job template에는 [scheduling gate](https://kubernetes.io/docs/concepts/scheduling-eviction/pod-scheduling-readiness/)를 둔다. Job/Pod UID를 먼저 고정하고 관측기 등록·동기화 및 allowlist 반영을 확인한 뒤 운영용 설치기가 해당 소유 Pod의 gate만 제거하도록 준비한다. 관측 SA에는 gate 제거 권한을 주지 않는다. 이 준비 없이 Job을 먼저 실행하여 초기 이벤트를 놓친 결과를 수용 성공으로 표시하지 않는다.

관측 Pod resource 초안은 requests100m/128Mi, limits500m/256Mi, 로컬 spool64MiB/10,000records다. CPU Job requests100m/128Mi, limits500m/256Mi이며 모든 container의 GPU 요청0을 렌더 후 확인한다. image digest(amd64/arm64), registry·image 크기/기존 cache 유무·PullPolicy, 최종 test command는 미확정이다. 해당 항목이 채워지기 전 이 표만으로 apply하지 않는다.

NRI socket의 hostPath는 실제 확인한 `/run/nri/nri.sock` 한 개(type Socket)다. socket 연결은 읽기 전용 mount라고 표시해도 관측만 강제되지 않으므로 원래 큰 권한으로 취급한다. 코드가 ContainerAdjustment/UpdateContainers/eviction을 보내지 않는지 wire 시험·이미지 검토로 검증한다. 관측 plugin도 느린 callback/잘못된 응답으로 runtime 진행에 영향을 줄 수 있어 영향0이라고 주장하지 않는다.

journal은 전용 `/var/lib/gpu-platform/boundary-observer/<source-id>`만 사용한다. source 하위 디렉터리0700·파일0600, root/소유자·symlink 검사, fsync·용량 상한을 검증한다. hostPath 생성은 새 노드 쓰기 작업으로 설치 diff에 포함하고 제거 시에도 증거를 자동 삭제하지 않는다. signing key는 노드별 owner-only 파일로 생성/보관하며 공개키를 별도로 고정 검토한다. API 서버 Secret이나 로그에 개인키를 내보내지 않는다.

privileged=false, hostPID=false, hostNetwork=false, capabilities drop ALL, allowPrivilegeEscalation=false, readOnlyRootFilesystem=true를 목표로 한다. host socket 접근을 위한 UID/GID/mode·SELinux/AppArmor 조건은 추가 실측해야 하며 root 실행 또는 추가 권한이 필요하면 최종 diff에 명시한다. `/host` 전체·`/dev/nvidia*`·CRI socket·kubelet checkpoint는 S1에 mount하지 않는다. API 자격은 별도 SA의 제한 projected token만 사용한다.

관측 대상은 allowlist에 등록된 trial Pod UID다. 그러나 NRI transport는 대상 외 Pod의 args/env/annotations도 전달할 수 있으므로 namespace Role만으로 수신 정보 전체를 격리했다고 주장하지 않는다. parser에서 allowlist projection만 영속화하고 민감 필드를 버린다. 중앙으로 전송하는 데이터·egress endpoint/TLS 정책은 최종 bundle에서 고정하며, S1은 자동 usage/ACK/정산 전송을 포함하지 않는다.

## 설치 전 통과 조건

1. S0의 Python 모델·wire/단절/원문 제한 시험 및 기존 관측/journal 회귀를 통과한다. 세 가지 accounting/release/execution gate는 false다.
2. 이미지 두 arch의 digest·SBOM/의존성·console/health 동작을 고정한다. source image를 시스템/노드에서 즉석 설치하지 않는다.
3. 최상위10개 이내 실제 render 결과와 RBAC·hostPath·affinity·CPU/GPU 합계를 자동 집계한다. 의존 namespace 생성 전 server dry-run 불가 항목과 가능한 항목을 구분한다. 새 resource에만 생성 권한을 사용하고 기존 GPU Operator/RKE2/Volcano/LWS를 patch하지 않는다.
4. 기존 source/fixture 키와 다른 profile/domain, node/boot/UID mismatch 중단, timestamp 미확인→Unknown을 확인한다. NRI protocol/version 수용·socket 권한·등록 이름/index 충돌을 점검한다.
5. CPU canary의 event 대비 실제 CRI 상태·POST_START 누락·plugin 종료/재접속·slow callback·중앙 단절·spool full·원문 비밀 필드 제거를 시험할 명령과 기대 결과를 준비한다. plugin 등록만으로 source authoritative를 true로 바꾸지 않는다.
6. 정확한 UID 기반 생성/응답 유실 복구·중단·삭제 목록과 사용자 영향/최대300초 시험창을 제시한다. 이 결과가 준비된 뒤 필요한 배포 확인을 마지막 단계로 요청한다.

현재1~6은 설치용 완료 산출물이 없으므로 승인 질문을 하지 않는다. 막힌 설치를 기다리는 대신 S0 구현을 진행할 수 있다.

## S1 중단·복구 절차

- 관측기 등록/동기화 실패, protocol 불일치, kubelet/CRI 지연·타 namespace container 생성 오류 증가, node UID/boot 변경, spool full 또는 신원 불일치 시 canary 실패로 기록한다. 플랫폼 신규 실행은 계속 비활성이다.
- 먼저 CPU Job의 새 실행을 멈추고 API/CRI 상태를 읽어 실제 종료를 확인한다. API 삭제 응답만으로 source test 종료/반환을 확정하지 않는다.
- 설치 기록의 UID와 manifest hash가 일치하는 observer DaemonSet을 제거하여 재등록을 멈춘다. 이름만 같은 기존 객체는 삭제하지 않는다. plugin 연결 종료 뒤 다른 workload의 생성 상태가 기준으로 복구됐는지 확인한다.
- journal/key/head/export·오류 원문 projection은 보존한다. source 등록이 있었다면 철회 사실을 기록하고 과거 이력을 재서명/삭제하지 않는다. RBAC/ConfigMap/SA/Job/namespace는 소유 UID·자식 잔존·증거 보존을 확인한 뒤 정리한다. host journal 디렉터리는 자동 삭제하지 않는다.
- runtime에 잔존 연결/이상이 있어도 containerd/RKE2/노드 재시작·GPU reset·다른 Pod 종료를 자동 수행하지 않는다. 이미 확인한 영향 범위의 복구 조치로 해결되지 않으면 별도 유지보수 검토가 필요하다.

## S3/DRA 전환의 추가 조건

현재 DRA API가 있다는 이유로 전환하지 않는다. 같은 물리 GPU를 legacy device-plugin과 DRA가 동시에 독립 광고하면 중복 할당 위험이 있으므로 단일 advertiser 원칙이 필요하다. 기존 Operator의 `devicePlugin.enabled=false`는 해당 GPU stack에 영향을 주는 설정으로, canary label 하나와 동등한 좁은 변경이 아니다. DRAExtendedResource gate·GB10/TITAN 지원·driver root·MIG/sharing 비활성·Claim/CDI·driver-manager 동작을 먼저 검증한다.

전환 대상에서 신규 제출 차단→기존 allocation/모든 runtime generation/독립 fence 조사→유휴 확인→원본 설정·image·source epoch/head 백업→advertiser 전환→capacity/Pod claim·GPU canary 수용 순서가 필요하다. 조회가 안 되는 allocation이 있으면 drain 완료로 표시하지 않는다. 유지보수용 전용 GPU/노드 확보 여부는 아직 미확인이다.

rollback도 신규 제출을 막고 DRA Claim/소비자·CDI·원본 event를 조사한 뒤, 실제 반환이 확인된 범위에서만 기존 advertiser를 복원한다. release 실패·source boot 교체·checkpoint 충돌이면 Unknown/hold를 유지한다. 이미 발행한 ledger/Credit을 되돌리거나 old epoch journal을 덮어써서 복구하지 않는다.

NRI required plugin 정책/CRI proxy/kubelet instrumentation 등 runtime 변경을 선택할 경우 [RKE2 설정 템플릿](https://docs.rke2.io/advanced)을 기준으로 현재 설정 생성 경로·imports를 확인하고 원본 diff를 만든다. 생성된 config.toml을 임의 수정하지 않는다. 전역 required_plugins는 다른 workload/static Pod에 영향을 줄 수 있으며 node 재시작 후에도 미승인 실행이 막히는지, source 부재·기존 Created container의 Start가 우회하지 못하는지 검증해야 한다. 현재 default-validator 실효 설정은 미확인이다.

## 승인과 수용의 구분

이번 연구는 NoGo 사유와 S0→S1→S3의 해소 조건을 문서로 남겼다. 새 privileged 배포·RKE2 재시작·DRA 전환은 별도 준비 범위다. 기존 설치 승인은 유지한다. [검증 JSON](../evidence/allocation-source-review-2026-09-18.json)에 실제 수행한 읽기와 수행하지 않은 설치/GPU 작업을 분리해 기록한다.
