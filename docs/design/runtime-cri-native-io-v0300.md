# 동일 CRI 실행의 native 호출과 PID 입출력 연결

2026-10-05 KST, 개발 v0.300, 기준 `ceffaf4`, DB schema062. 기존 사용자 LWS의 RuntimeClass 선택 다음 단계로,
containerd shim의 호출을 **원래 RuntimeHandler와 signed journal**에 연결하는 로컬 진입점을 구현했다.
shim의 PID 파일과 non-TTY 표준 입출력을 같은 native Create에 연결하며 별도 컨테이너나 sidecar runc를 만들지 않는다.
실제 cooperating provider와 BinaryName 설치는 아직 없으며, 이 문서의 구현을 실제 CRI·GPU 수용으로 해석하지 않는다.
[검증 기록](../evidence/runtime-cri-native-io-v0300-2026-10-05.json)은 최종 결과와 증거 수준을 구분한다.

## 원래 실행과 custody 연결

[runtime_cri](../../packages/agent/src/gpu_platform_agent/runtime_cri.py)의 `CRIInvocation`은 Create/Start/Kill/Delete/State와
해당 작업의 닫힌 옵션만 읽는다. value의 분리/equals 표기는 허용하되 중복 옵션·다른 container/root/bundle/PID/log·임의
flag·Run/Exec/Restore/Update/Checkpoint는 거절한다. 설치 주체가 원래 container ID의 handler를 공급해야 하며,
요청·환경·import 경로로 provider를 선택하거나 찾지 못한 ID를 기본 runc에 전달하지 않는다.

`CRINativeOptions`의 shim root와 no-new-keyring/no-pivot/delete-force/kill-all은 trusted 최초 공급 입력이다.
class pin이 있는 원래 target의 native custody digest 및 signed bootstrap에 보존한다. shim root는 routing 주소이며
열거나 실제 native root로 사용하지 않는다. 실행은 원래 owner-private root/bundle inode, sealed ELF와 고정 container ID로
이뤄진다. 새로운 승인 store·operation journal·회계·key·SQL·console entry point를 만들지 않는다.

진입점은 같은 authority lease 안에서 handler binding과 shim 호출을 대조하고 기존 handler/guard에 위임한다.
head/ACK, 현재 permission/ownership/allocation/source, 원래 production OS 기한/device gate와 intent-before-effect를
우회하지 않는다. CRI routing 주소·RuntimeClass·PID·fixture 현재성은 allocation/fence 권위를 제공하지 않는다.
실제 sole creator는 ordinary CRI의 경쟁 실행 및 spec/mount writer·권한 회수를 같은 custody와 협력시켜야 한다.

## PID 전달과 입출력

같은 pinned bundle의 `init.pid`만 native Create에 넘긴다. 열린 bundle FD 상대 경로를 사용하고 기존 leaf를 덮어쓰지 않는다.
성공 exit0 뒤에는 regular file·현재 UID·단일 link·안전한 mode·bounded 양의 PID·전후 file identity를 확인하고 file와 parent를
fsync한 뒤 기존 Receipt를 남긴다. 파일 부재/잘못된 값/fsync 실패/timeout/응답 유실은 원래 Unresolved를 보존한다.
Known exit0도 전달 파일이 사라졌으면 성공을 재구성하지 않으며 native Create를 다시 실행하지 않는다.
파일의 숫자는 shim handoff일 뿐 process start-time·boot·cgroup 소유권 또는 GPU 전체 반환의 증거가 아니다.

approved OCI의 `process.terminal=false`를 요구하는 non-TTY profile이다. 같은 Create의 fd0/1/2를 상속하고 native에
Secret을 포함한 host 환경이나 extra FD/console socket/임의 명령을 전달하지 않는다. 일반 native 모드는 기존처럼
입출력을 억제하며 `cri=None`의 custody/bootstrap bytes는 유지한다. native 컨테이너 입출력은 사용자 채널이며
State는 원래 sealed State의 id/status/pid/bundle만 닫힌 JSON으로 반환한다. native annotations/error body를 공개하지 않는다.
shim log 주소는 검사만 하고 열거나 native에 전달하지 않는다. 일부 State 출력·write 실패도 원래 이력을 지우지 않는다.

PID 전달 I/O 뒤 현재 permission/ownership와 clock 역행을 재검사한다. 원래 bundle/source/launch timer가 없어도
현재 owned Kill/Delete는 원래 root와 custody로 가능하지만 성공·Pod 종료·API404를 release/Credit 환급으로 해석하지 않는다.
새 bootstrap의 CRI option을 구형 reader로 downgrade할 수 있다고 주장하지 않는다.

## upstream 계약과 지원 한계

[containerd 2.2.3 의존성](https://github.com/containerd/containerd/blob/v2.2.3/go.mod)의 go-runc v1.1.0과
[Create 호출 규약](https://github.com/containerd/go-runc/blob/v1.1.0/runc.go)을 참고했다. 현재 검증은 실제 로컬 ELF fixture이지
upstream go-runc client·shim/RKE2 fork나 runc daemon을 실행한 호환성 시험이 아니다.
이 library의 `entry`는 설치가 소유한 실제 resolver를 필수로 받는다. permissive standalone executable은 제공하지 않는다.

첫 IO profile의 Kill은 KILL/9만 지원한다. SIGTERM을 몰래 KILL로 바꾸지 않으며 기존 journal의 단일 Kill 결과를 다른
signal에 재사용하지 않는다. `--systemd-cgroup`/TTY/extra FD/exec/statistics 등 지원하지 않는 요청은 실패한다.
따라서 **전체 shim 호환성·제품 stop/drain 수용을 아직 선언하지 않는다.** 기존 OS anchor 아래 cgroupfs 경로를 쓰는 spec과
실제 전용 handler의 cgroup 모드, graceful SIGTERM 뒤 KILL 복구를 같은 원래 이력에 연결하는 조건이 남아 있다.
기존 pilot 기본 handler의 SystemdCgroup 설정을 이 library 때문에 전역 변경하지 않았다.

## 실제 배포와 다음 P1 시험

최종 고정 소스 관련56파일 수집/실행/통과2,265/2,265/2,265·실패/오류/건너뜀0이다. 비중복18/19/19파일 세
process에서826/783/656개가 통과했고 모두 terminal exit0다. 신규76개를 포함한다. JUnit 시간 합계1,722.668초는
wall time이 아니다. 전체327파일7,711은 수집만이며 전체 회귀 통과가 아니다. 실제 TestClient/auth/UoW·loopback TLS·
새 /tmp PostgreSQL과 로컬 ELF/journal/stdio/PID를 사용하되 OS/BPF/current/allocation/Kubernetes는 fixture다.
fresh 완전 offline wheel7/의존성31/module7/console26·추가 fresh wheel-only module4·source/wheel payload539,
Ruff/format7·mypy4·보존 hash를 확인했다. 최종 시험/새 /tmp PostgreSQL 잔여 process0이다.

이번 증분의 실제 pilot 접촉·cluster/host/runtime/helper 변경·GPU/Secret/managed DB/중앙 회계 변경은 모두 0이다.
v0.299의 pilot v0.259 readiness/config 읽기는 과거 기록이지 이번 current API/schema/head 검증이 아니다.
보존35DB·SQL001..062·uv.lock·원본11·동결45·역사적 원문/Gap/Unknown은 그대로 유지한다.

다음 P1-O3는 설치 소유의 실제 sole creator/provider와 BinaryName을 원래 CRI 실행에 연결하는 것이다.
현재 LWS compiler의 inline watchdog argv와 `ServingProgram`의 직접 argv를 동일 승인 의미로 조정하고, shim bundle/rootfs·
image·Secret·managed mount/CNI를 원래 OCI/custody에 연결해야 한다. 완성한 parser/PID/stdio 연결을 다시 구현하거나
새 diagnostic을 실제 집행으로 대체하지 않는다. exact artifact/host child/key/journal·mount/권한·cgroup 모드·config 적용과
재시작·타 workload 영향·원래 artifact/pin 기반 rollback을 기존 isolated pilot 승인에 직접 대조한다.

이어 실제 GPU 허용·우회·기한/단절/재시작/clock 장애·모든 generation/thread/FD/context/DMA 반환과 같은 사용자 LWS의
기존 중앙 비영 정산, 지원 GPU 다중 노드 학습·추론과 진척/ETA·중지/drain, 동일 offline 설치의 P2 사용자 여정·P3
배포/복구 수용 및 고정 소스 전체 RC를 완료한다. NRI-only callback이나 class/ACK/PID로 독립 fence를 대체하지 않는다.
