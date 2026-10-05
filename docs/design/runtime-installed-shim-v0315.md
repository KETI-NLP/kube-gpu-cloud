# v0.315 — 실행 가능한 original-manager shim과 설치 연결 입력

2026-10-05 KST, 기준 `b403f2c`, DB schema062.
[검증 기록](../evidence/runtime-installed-shim-v0315-2026-10-05.json).
이번 변경은 runnable entrypoint/연결 입력의 로컬 구현이다. actual sole creator 설치·GPU 권위·첫 배포판 수용은 아니다.

## 원래 실행 경로

`packages/agent/native/cmd/containerd-shim-gpu-platform-v1`은 공식 고정 containerd v2.2.3의
`manager.NewShimManager("io.containerd.gpu-platform.v1")`과 기존 `scopedshim.RunGroup`을 호출한다.
Start/Stop/Info/bootstrap/grouping/Task service를 복제하거나 별도 manager를 만들지 않는다.
internal shutdown plugin의 초기화 의존성을 명시하고 원래 shutdown callback에 connection/pidfd 정리만 등록한다.
InitFn에서는 namespace와 원래 shutdown service를 확인하고 CID resolver만 초기화한다. 이른 Connect는 하지 않는다.

실행 파일의 routing root는 `/var/lib/gpu-platform/runtime-custody/native-launch`로 고정한다.
환경 변수·첫 요청·사용자 CLI 인자로 다른 provider/root를 선택하거나 default runtime으로 재시도하지 않는다.
원래 manager는 additional handoff FD를 자식에 전달하지 않으므로 가상의 inherited FD를 가정하지 않는다.
creator가 미리 설치한 endpoint 입력을 읽어 private Unix SEQPACKET에 연결한 뒤 **기존**
`LoadOriginalLaunch → OriginalControl → NewNative → Group`을 사용한다.
전체 independently approved protobuf는 기존 Python `OriginalLaunch`의 CID-only 응답에서 받는다.
incoming options/rootfs/stdio를 resolver나 승인 입력으로 전달하지 않는다.

## 설치 입력 계약

`<fixed-root>/<containerd-namespace>/<64lowerhexCID>.json`은 원래 creator가 Task.Create **전에** 설치한다.
namespace는 containerd namespace이며 사용자/team 권한이나 Kubernetes namespace로 해석하지 않는다.
record는 새 journal/권위/원장/secret 저장소가 아닌 private transport routing 입력이다.
원래 bootstrap/journal/source/권한과 중앙 usage/release·Credit 경로를 대신하지 않는다.

입력은 Go `encoding/json.Marshal`의 정렬 key·UTF8/기본 string escaping·공백/개행 없는 canonical JSON,
최대64KiB, 정확히 아래12개 field다. 이는 기존 source 서명 canonical bytes를 변경하는 계약이 아니다.
nullable/누락/추가/중복 key·trailing data·namespace/CID/path traversal을 거절한다.

| field | 원래 설치자가 공급하는 값 |
| --- | --- |
| `profile` | `gpu-platform-runtime-cri-launch-client/v1` |
| `namespace`, `container_id` | 원래 containerd namespace, enrolled CID |
| `bundle` | 원래 canonical absolute bundle, basename=CID |
| `endpoint` | 원래 private SEQPACKET absolute socket path |
| `parent` | socket parent의 `device/inode/owner/group/mode` pin |
| `socket` | socket의 같은5개 pin과 `changed_ns`(ctime ns) |
| `peer_pid`, `peer_start_ticks`, `peer_boot_id` | 원래 listener 생성자의 incarnation |
| `peer_executable_sha256` | 원래 ELF의 SHA256 |
| `peer_namespaces` | mnt/pid/user 순서의 정확히3개 전체 pin |

root/namespace leaf는 현재 설치 owner의0700, file은0600·regular·nlink1이다.
모든 경로 component를 openat/NOFOLLOW로 검사한다. ancestor는 root/현재 owner 소유이며 group/other 쓰기를 금지한다.
기존 로컬 fixture 계약과 같이 conventional sticky `/tmp` ancestor만 예외다. symlink/fifo/공유 file로 우회하지 않는다.
최초 입력의 file inode/size/mtime/ctime/content SHA와 path pins를 고정하고 매 current에 재검사한다.
socket ctime도 고정해 unlink/rebind 때 inode 재사용을 같은 socket으로 채택하지 않는다.
다른 CID의 정상 설치로 directory 내용이 바뀌는 것은 해당 directory inode/policy가 유지되는 한 허용한다.

연결 전후와 기존 control의 각 current에서 socket pins·SO_PEERCRED·**SO_PEERPIDFD**가 같은 원래 peer인지 검사한다.
지원하지 않는 kernel에서 숫자 PID의 pidfd_open/UID-only fallback이나 자동 발견/재등록을 하지 않는다.
held kernel pidfd의 poll/fdinfo, boot/start ticks, live UID/GID, namespace pins, 안전한 원래 ELF bytes를 함께 검사한다.
ELF는64MiB 이내·regular·nlink1·root/현재 owner·실행 가능·setuid/setgid/group-other writable 금지다.
`/proc/PID/exe`와 namespace는 intentional kernel magic link이며 일반 installation 경로의 symlink를 허용하는 예외가 아니다.

실패한 metadata 연결은 닫으며 원래 journal/Unknown은 건드리지 않는다. 성공 연결과 held pidfd는 원래 shim shutdown까지
소유하고 현재성 상실을 새 process/socket으로 rebasing하지 않는다. 정리는 admission/control 자원만 닫고 allocation,
GPU 물리 반환·fence·예약·Credit·call slot을 해제하거나 timeout으로 추정하지 않는다.

## 로컬 검증과 실제 수용의 경계

native 전체 race 시험은 닫힌 입력/교체/시작 identity/ELF/namespace·실제 child exit/held pidfd·CID-only metadata 원문과
shutdown 정리를 검사한다. original launch 승인 protobuf와 sender는 fixture이며 실제 GPU/positive allocator가 아니다.
기존 Python original launch/control/origin 회귀를 별도로 실행한다. Go parent/subtest 합계와 leaf를 중복 합산하지 않는다.
child helper의 부모 process 내 no-op test entry는 실제 assertion 수와 구분한다.

공식 기존 checksum cache만 사용해 `GOPROXY=off GOSUMDB=off GOTOOLCHAIN=local`, `-mod=readonly`,
`CGO_ENABLED=0 GOOS=linux GOARCH=amd64|arm64`로 실제 실행 파일을 build한다.
build target은 `./cmd/containerd-shim-gpu-platform-v1`, options는 `-buildvcs=false -trimpath -ldflags='-s -w'`다.
amd64에서 `-v`를 실행하는 것은 원래 entrypoint의 version smoke일 뿐 containerd Task.Create/GPU/설치 수용은 아니다.
arm64는 cross-build만 하며 실행으로 표시하지 않는다. artifact SHA/bytes/build-info와 실제 통과 수는 JSON을 우선한다.
Python source/의존성/console/SQL/uv.lock은 바꾸지 않으며 새 Python wheel 수용을 실행했다고 보고하지 않는다.

## 다음 필수 작업

완료한 entrypoint/CID lookup/control이나 같은 metadata 진단·동일 승인을 반복하지 않는다.
다음은 **actual sole creator가 independently approved request·active group origin·기존 owner/control listener와
이 설치 record를 조립/보존하는 공급 경로**, 원래 signed bootstrap 복원 및 sandbox/GPU app의 서로 다른 준비/권한이다.
이 실행 파일만 설치하거나 JSON/PID/ELF를 채우는 것을 allocation issuer 구현으로 표시하지 않는다.
이어서 독점 allocation effect/result·원래 Open, 완전 offline artifact bundle의 checksum/정확한 handler 선택·scoped 설치가 필요하다.
host install/새 권한/credential 목적지/runtime restart/다른 workload 영향과 rollback은 기존 승인에 exact 대조한다.

실제 GPU 전체 generation/thread/FD/context/DMA 반환·같은 사용자 LWS 비영 중앙 정산·다중 노드/진척/ETA/중지/drain
→ 동일 offline P2 공식 API/CLI/worker 여정 → P3 장애/upgrade/배포/복구/RPO/RTO·고정 전체 실행 RC 순서를 유지한다.
보존35DB는 시작/migrate하지 않으며 합성 fixture/metadata/API404/Pod 종료를 실제 권위나 반환으로 해석하지 않는다.
