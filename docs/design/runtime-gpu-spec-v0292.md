# v0.292 GPU 장치 매핑과 실행 spec 제한

2026-10-05 KST, 기준 `1012844`. [원래 device 정책](runtime-device-policy-v0291.md)에 실제 UUID/minor 관측과
동일 target의 OCI 의미 검사를 연결했다. [검증 기록](../evidence/runtime-gpu-spec-v0292-2026-10-05.json)의 로컬
실행 fixture, 실제 pilot의 metadata 읽기, 미부착 kernel verifier를 구분한다. 실제 allocation/fence·node handler 배포·
GPU 프로그램·물리 반환·같은 LWS 비영 중앙 정산은 아직 수용하지 않았다.

## 원래 매핑과 신규 실행

`NvidiaInventory.device_minors()`는 고정 `nvidia-smi -q -x`의 full-GPU UUID와 Linux minor를 읽는다. XML의 attached
수·UUID/minor 중복·범위·정규 십진수·빈/N/A·entity를 검사한다. CSV의 minor selector나 고정 UVM major를 가정하지 않는다.
MIG/가상 장치 지원 범위를 추가한 것이 아니다. [NVIDIA 공식 query 문서](https://docs.nvidia.com/deploy/nvidia-smi/index.html)의
Minor Number와 XML 출력에 기반하며 vendor 출력 변경은 fail-closed로 처리한다.

`capture_mapping()`은 원래 boot와 hash로 고정한 ELF를 `/proc/self/fd`로 실행하고 고정 argv·제한 env·출력/시간 한도를
사용한다. 두 inventory 읽기와 두 장치 metadata 읽기 사이 UUID/minor·device/inode/owner/mode/rdev·boot를 비교한다.
명시적인 device open·reset/modprobe/compute-mode 변경은 없다. vendor query 자체는 드라이버 접근을 할 수 있으므로
이를 GPU 접근0이라고 표현하지 않는다. 원래 mapping은 immutable tuple이며 바뀐 관측을 adopt하거나 cache하지 않는다.

`GPUSpec.prepare()`는 기존 allocation 원문의 SHA와 원래 rank/generation/group/attempt/pod/container/node/boot,
GPU 수/UUID·binding UID/GID를 같은 RuntimeTarget에 대조한다. mapping/spec SHA를 기존 native custody에 묶고 기존 signed
bootstrap descriptor에 원래 mapping/승인된 root/mount/network namespace를 선택 필드로 보존한다. 기존 CPU descriptor와
custody bytes는 바꾸지 않는다. load/inspect/Known/owned 복구는 새 GPU 관측이나 device gate를 자동 생성하지 않는다.
새 key/journal/SQL/회계기는 없다. 구형 reader가 새 선택 필드를 받아들이거나 rollback 가능하다고 주장하지 않는다.

GPU profile의 신규 Create/Start는 같은 authority와 정확히 같은 policy의 기존 `RuntimeDeviceInstaller`를 반드시 요구한다.
누락/다른 gate는 handler에서 intent 전에 거절한다. native 효과 전후에는 원래 spec hash와 OCI 기한/cgroup 검사 외에
semantic 검사와 fresh mapping을 수행하고 기존 OS→device→source→provider→clock/권한 검사를 재사용한다.
intent 이후 오류나 효과 뒤 관측/권한 손실은 원래 Dispatch를 Unresolved로 보존하며 재실행하지 않는다.

이 profile은 trusted compiler/provisioner에 연결할 로컬 실행 계약이다. 아직 실제 API/worker/CRI deployment factory가
필수로 공급하는 production GPU 경로는 아니다. optional profile 없이 기존 CPU 경로가 존재한다는 사실을 GPU 정책 집행으로
수용하지 않는다. artifact/rootfs/명령·managed mount 내용/경로의 신원·network namespace의 원래 inode·exclusive custody와
현재 provider 권한은 실제 producer/provisioner가 독립 검증해야 하며 이 클래스나 metadata가 그 권위를 만들지 않는다.

## 장치와 privilege 경계

선택한 GPU의 exact character rdev, nvidiactl, 동적 nvidia-uvm, 기본 null/zero/full/random/urandom/tty만 policy에 넣는다.
nvidia-uvm-tools·다른 GPU·wildcard·block은 포함하지 않는다. 기본 PTY/ptmx·MIG·추가 장치로 지원 범위를 늘리지 않는다.
closed OCI는 non-root 원래 UID/GID·추가 root group 없음·capability 각 집합이 빈 값·noNewPrivileges·readOnly root,
정확한 승인 mount·nosuid·private 전파·별도 mount/pid/ipc/uts/network/cgroup namespace를 요구한다.
hook/host namespace·sysctl/알 수 없는 privilege 필드·host control socket·선택하지 않은 /dev 노출·다른 Pod의 kubelet
managed mount를 거절한다. 승인된 원래 Pod 데이터 volume의 rw는 허용한다. mount 문자열 승인만으로 실제 파일/내용의
소유권과 symlink 경계가 검증됐다고 주장하지 않는다.

정확한 `rwm`은 runc의 초기 device node 준비와 사용자 process 권한을 분리하기 위한 고정 정책 확장이다. `m` 단독이나
wildcard mknod는 받지 않고 기존 r/w/rw 동작은 유지한다. 사용자에게 CAP_MKNOD·root·권한 상승을 주지 않는다.
[OCI devices 계약](https://github.com/opencontainers/runtime-spec/blob/main/config-linux.md)과
[runc 초기 준비 순서](https://github.com/opencontainers/runc/blob/main/libcontainer/standard_init_linux.go)에 따른 설계이며
설치된 actual runc의 초기화/선택 장치 실행 성공은 후속 actual 시험으로 확인해야 한다. 미부착 verifier가 이를 증명하지 않는다.
기존 FD/외부 전달 FD·context·DMA는 deny-all만으로 회수되지 않는다. 독립 fence나 physical-return/정산 권한은 여전히 false다.

## 실제 pilot 범위와 다음 수용

신규81은 exact rwm matrix·32경쟁·효과 전후 mapping/현재 권한 손실의 Unresolved 무재실행·원래 descriptor 재시작/
Known/owned 복구·22 OCI 의미 거절·11 control/device mount 거절·원래 Pod rw mount·closed node/XML·sealed ELF
고정 query2회·boot/inventory/inode/time 변경 거절을 검증한다. positive provider/OS/BPF/device metadata는 fixture다.
최종 관련32파일 수집/실행/통과1,557/1,557/1,557·380.93초·실패/오류/건너뜀0·경고2이며 전체7,280은1.71초 수집만이다.
안정화 후 focused342/342·47.45초와 중간324/초기323통과1실패는 최종에 합산하지 않는다. 최초 mapper 시험은 fixture가
monkeypatch한 함수를 호출한 assertion 문제로, 원래 함수 별칭을 사용해 보정했다. 제품 경계는 완화하지 않았다.
offline wheel7·fresh dependency31/product7/module7/console26·source/wheel payload527·별도 fresh wheel-only2모듈 import와
Ruff/format8·mypy6·SQL/lock63·원본11·동결45·capture/raw·기존 runtime11모듈/원래 journal 계약을 확인했다.
잔여 시험/새 /tmp PG/native process0이며 새 wheel은 actual pilot 미배포다. 전체 고정 RC 회귀는 첫 배포판 수용에 남아 있다.

원래 cluster/node/helper UID·boot/Ready·pods/exec 권한과 기존 privileged/readOnly host mount를 전후 확인했다.
고정 metadata reader의 성공2exec로 workstation1의 UUID `GPU-4a80eb89-965d-e9f7-ec0f-a7727d94f789`와
spark-6bd6의 `GPU-217a6f07-bd96-2280-dd89-46bf9f274bab`, 각각 minor0·195:0/ctl195:255를 읽었다.
UVM은 workstation1 235:0, spark 500:0이다. 이 조회는 allocation/exclusivity가 아니다. standalone reader였으므로
제품 sealed mapper의 실제 pilot 실행을 수용하지 않는다. 앞선 CSV query 시도는 terminal 실패·stdout receipt 없음이고
구체적인 vendor 오류를 증명하지 않는다. 성공 XML 결과를 실패 시도에 소급하지 않는다.

현재 cgroup source를 같은 stdin 고정 전송으로 두 node에서 미부착 empty/rwm/2rules/64rules 네 종류씩 LOAD/info했다.
원래8개 ID는 FD close 뒤 ENOENT이고 root query 전후는 빈 목록이다. attach/task 이동·GPU 프로그램·host 파일/global
config/helper spec·privilege·mount/Secret/DB/중앙 회계 변경은0이다. 일시 kernel program 생성8개와 vendor 읽기는 있었다.
node/Pod heartbeat resourceVersion 변화는 신원 교체로 보지 않되 원문에 보존하며 UID/boot/runtime/container/image/controller/
mount/privilege/restart pin은 유지한다. 양쪽 snapshot의 Ready/current identity 검사를 생략하지 않는다.

다음 P1-O3는 완료한 mapping/spec 로컬 계약을 실제 exclusive producer/current provider와 API/worker/CRI scoped handler에
연결하고 원래 offline artifact·분리 child/key/journal·system manager/native mount·주체/영향/rollback을 배포 산출물에
고정하는 것이다. 기존 격리 pilot 승인에 변경분을 대조하되 동일 metadata/승인 질문은 반복하지 않는다. actual attach·runc
초기 준비·선택 GPU 허용/다른 GPU 및 FD 우회 거절·기한/재시작/단절/clock·모든 generation/thread/context 반환과 같은
LWS 기존 비영 중앙 정산을 수용한다. 이어 지원 GPU 다중 노드·동일 offline 설치 P2/P3·고정 전체 RC다. 첫 배포판은 미완료다.
