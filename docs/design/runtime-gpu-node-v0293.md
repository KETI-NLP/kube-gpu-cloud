# v0.293 GPU 전용 복원 진입점과 실제 장치 접근 거절

2026-10-05 KST, 기준 `7975ff1`. [GPU spec 계약](runtime-gpu-spec-v0292.md)을 원래 node handler의 전용 controller port로
연결하고 실제 두 node에서 원래 cgroup의 device 정책 부착과 새 open 거절을 검증했다.
[검증 기록](../evidence/runtime-gpu-node-v0293-2026-10-05.json)의 로컬 provider/OS/BPF fixture와 actual kernel/CPU 증거는
서로 다른 수준이다. 실제 exclusive allocation·API/worker/CRI 배포·CUDA 실행·전체 GPU 반환·같은 LWS 비영 정산은 미완료다.

## 원래 GPU 실행기의 복원과 호출

`runtime_gpu_node.restore()`는 기존 signed bootstrap과 journal/key·target/native/root/bundle pin·source 정책을 검증한 뒤
같은 GPUSpec의 exact DeviceInstaller를 명시적으로 재구성한다. GPU profile이 없는 CPU descriptor는 거절하며 기존 gate를
몰래 덮어쓰지 않는다. map 재관측·device load/attach·unit 설치·새 key/journal/SQL/회계기는 없다. inspection-only bootstrap
CLI는 여전히 검사만 하고 gate를 자동 생성하지 않는다. 이 factory는 그 검사 CLI와 분리된 trusted GPU provisioning port다.

controller 요청은 operation·원래 target SHA·custody SHA 세 문자열뿐이다. 로컬 요청 객체를 분리하고 closed shape/operation을
검사하며 caller가 경로·새 target/plan·권한 bool·arbitrary command/bytecode를 선택하지 못한다. 같은 원래 authority lease 아래
unit 설치/device allow·deny/native Create·Start/Kill·Delete/State/owned unit 정리를 기존 handler/installer에 위임한다.
Known/Unresolved 무재실행·source 없는 recovery-only·현재 permission/ownership 재검사는 기존 경로 그대로다.
원래 launch gate 객체의 존재/신원은 새로운 Create/Start에만 요구한다. gate 손실로 Known 반환이나 owned Kill/Delete를
막지 않으며, 이 경우에도 현재 permission/ownership을 생략하지 않는다.

이 port 자체는 network listener나 인증 endpoint가 아니며 public API에 노출하지 않았다. 실제 배포 transport는 인증·권한을
검사하고 original cooperating current_reader와 source reader를 공급해야 한다. default positive reader는 없고 요청/ACK/서명으로
allocation/fence/deadline bool을 채우지 않는다. factory가 존재하거나 로컬 restore가 성공한 것을 actual producer/CRI 배포로
수용하지 않는다. source 상실 뒤 owned 복구는 유지하되 새로운 launch를 허용하지 않는다.

## 실제 isolated pilot 장치 집행 시험

기존 승인된 cluster/node/helper UID·boot/Ready·pods/exec 권한과 privileged/readOnly host mount를 전후 검사했다.
고정 source를 stdin으로 전송해 원래 helper에서 host Python으로 실행했다. host 임의 파일을 써서 실행하지 않았고 helper의
mount/권한이나 전역 containerd/RKE2 설정을 바꾸지 않았다. 이 방식은 diagnostic source capsule이며 설치된 wheel/production
node controller가 실제 호출된 증거는 아니다.

`device_enforcement_probe.probe()`는 고유한 transient service 하나의 부재를 먼저 확인하고 Type=exec·UID/GID65534·빈
capability·NoNewPrivileges·CPU process RuntimeMaxSec20초·KillMode=control-group을 고정한다. 원래 InvocationID/MainPID,
PID start/exe·pidfd·cgroup device/inode/owner와 실제 process UID/GID·CapEff/Prm/Bnd/Amb0·NoNewPrivs1을 다시 읽는다.
MainPID 주장만 믿지 않고 `/proc/PID/cgroup`의 실제 membership도 원래 group과 직접 대조한다.
첫 null-only exact rwm program은 새 null의 RDONLY/WRONLY/RDWR open을 허용하고 zero/GPU195:0의 세 open을 EPERM으로
거절한다. child가 스스로 SIGSTOP한 것을 원래 PID에서 확인한 뒤 같은 group에 deny-all MULTI를 추가한다. 기존 정책을
detach/replace/override하지 않고 같은 child의 새 null/zero/GPU open9개가 EPERM인 것을 확인한다. GPU ioctl/CUDA 계산은 없다.

child는 두 단계 통과 후 exit0이고 service Result=success·원래 ExecMainPID를 대조한다. RemainAfterExit는 원래 invocation
확인용이며 unit metadata의20초 자동 삭제를 의미하지 않는다. 원래 pin으로 stop/필요 시 reset-failed하고 not-found를 확인한다.
알 수 없는 creation 또는 교체된 invocation을 이름만으로 adopt/stop하지 않는다. controller 손실 중 살아 있는 CPU child는
고정 RuntimeMaxSec/TimeoutStopSec 대상이지만 manager 손실 시험이나 actual 독립 deadline 수용은 이번에 하지 않았다.

현재 probe source의 최종 actual 결과는 workstation1과 spark 각각 service1/CPU child1/program2/attach2·exit0이다.
원래4개 program ID는 cgroup/FD 종료 뒤 ENOENT이고 root cgroup query 전후는 빈 목록이다. 앞선 counter 구분 전 workstation1
성공1회와 PID membership 직접 대조 보완 전 두 node 성공2회도 별도 보존했다. 전체 실제 효과는 service/child5·program/
attach10이다. 최종 두 결과에 과거 결과를 중복 합산하지 않는다. manager는 transient metadata/
cgroup과 관리 로그를 생성할 수 있으므로 모든 host 쓰기가0이었다고 주장하지 않는다. 직접 host 파일/전역 설정/helper/
Secret/DB/중앙 회계 변경은0이다. original source/key/outbox/Gap/Unknown은 건드리지 않았다.

최초 source placeholder compile1실패는 cluster exec 전에 terminal이며 unit/attach0이다. 초기 로컬 probe fixture의10 setup
오류는 개발 Python에 pidfd Python attribute가 없어서 fixture patch가 실패한 결과다. 시험에 명시적 fixture attribute를
공급했으며 production 경계를 완화하지 않았다. actual 두 node의 해당 native pidfd 동작은 실제 성공으로 따로 검증했다.

[Linux device controller 문서](https://www.kernel.org/doc/html/latest/admin-guide/cgroup-v2.html#device-controller)는 BPF device
접근 정책을 설명한다. [systemd service 원문](https://github.com/systemd/systemd/blob/main/man/systemd.service.xml)의 Type=exec/
RuntimeMaxSec/RemainAfterExit 의미를 참고했다. upstream 문서는 actual unit 결과나 설치된 binary attestation을 대체하지 않는다.
이번 cgroup 정책 성공은 기존/외부 전달 FD·GPU context/DMA 철회·모든 generation/thread/다른 cgroup의 접근 차단을 증명하지
않는다. GPU UUID allocation 권한·source currentness·물리 반환·release/정산의 권위를 부여하지 않는다.

## 최종 로컬 회귀와 설치 검증

신규 controller20·diagnostic11개와 focused31/31·22.84초를 확인했다. 복구 경계 보완 후 최종 관련34파일의
수집/실행/통과는1,588/1,588/1,588·408.65초이며 실패/오류/건너뜀0·경고2다. 전체7,311개는1.72초 수집만 했다.
membership 대조 전1,586/358.71초와 wrapper 복구 보완 전1,587/402.31초·focused30/15.76초는 terminal 성공 이력으로
보존하되 현재 최종에 합산하지 않는다. 새 /tmp PostgreSQL만 사용했으며 기존35DB는 기동/migrate하지 않았다.

최종 source의 wheel7과 source/wheel payload529를 대조했다. fresh 완전 offline 환경의 제품7/의존성31/module7/console26과
별도 fresh wheel-only 환경의 신규2모듈 import를 확인했다. native 효과 없이 import하는 검사이며 실제 배포/DB/클러스터
수용은 아니다. Ruff/format4·mypy2·SQL001..062/lock63·원본11·동결45·원래 capture/raw·기존 runtime17모듈/journal을
대조했고 잔여 증분 pytest/새 /tmp PostgreSQL/native process0이다. 실제 core API/worker4개의 v0.259·Ready1은 재조회했지만
API 인증/TLS health·DB schema·원래 source head를 이번에 재검증하지 않았다. 공개 JSON에 source/wheel/JUnit/actual 원문
SHA와 로컬·실제·미완료 경계를 기록한다.

## 다음 필수 배포와 시험

다음 P1-O3는 이 GPU 전용 controller port를 실제 exclusive producer/current provider와 API/worker/CRI transport에 연결하는
것이다. 원래 artifact/rootfs/명령·managed mount 내용/namespace inode·host child/key/journal 지속성·system manager/native
mount·주체/영향/rollback을 배포 산출물에 고정하고 기존 isolated pilot 승인에 변경분을 대조한다. 같은 metadata/승인 질문이나
완료한 diagnostic attach를 반복해 대체하지 않는다. 실제 runc 초기 device 준비·선택 GPU 실행/우회·기한/manager·handler 재시작/
단절/clock·전체 generation/thread/context 반환·같은 LWS 기존 비영 중앙 정산이 남아 있다. 이어 지원 GPU 다중 노드·동일 offline
설치 P2/P3·고정 전체 RC다. 첫 배포판은 미완료다.
