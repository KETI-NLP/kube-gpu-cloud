# CRI journal 소유 서비스의 재시작과 종료

2026-10-05 KST, 개발 v0.304, 기준 `0744e48`, DB schema062. 별도 CRI client를 받아 원래 journal을 수명 동안
소유하는 [CRIOwner](../../packages/agent/src/gpu_platform_agent/runtime_cri_owner.py)를 구현했다. 설치자가 보존하는
같은 listening socket을 빌려 제한된 동시 호출을 처리하고 종료 시 기존 native 효과를 취소하지 않고 drain한다.
새 journal/key/authority/회계·자동 listener 생성/검색·실제 provider 설치는 없다.
[검증 기록](../evidence/runtime-cri-owner-v0304-2026-10-05.json)은 실제 pilot 읽기와 로컬 서비스 시험을 구분한다.

## 원래 listener와 journal 수명

설치자가 이미 만든 nonblocking Unix seqpacket listener와 원래 private parent/socket pin을 필수로 받는다.
family/type/listening 상태·원래 pathname·kernel socket FD identity·parent/socket mode/owner/inode를 대조하고
자체 duplicate만 닫는다. caller의 원래 listener FD와 flags, socket pathname·receipt·bootstrap·journal은 변경/삭제하지 않는다.
서버/receipt pin을 자동 재채택하거나 같은 이름에 새 socket을 bind하지 않는다. receipt는 기존 v1 client protocol의
같은 필드만 반환하며 파일에 쓰거나 새 authority bool을 넣지 않는다.

설치자는 같은 listener를 manager가 소유하도록 구성하고 service 재시작 뒤 같은 signed bootstrap/journal/key와
현재 provider를 다시 조립한다. 실제 systemd socket activation unit을 배포/수용한 것은 아니다. manager/socket 자체의
재생성·node reboot·새 boot/source/epoch 회수는 이 warm restart 수용 밖이며 원래 Unknown과 기록을 보존한 별도 복구가 필요하다.
socket/PID/receipt 존재나 absence를 allocation/fence·물리 반환/중앙 정산 권위로 올리지 않는다.

동일 process의 listener FD identity에 대한 weak lease는 두 owner 객체/accept loop의 중복과 capacity 배가를 막는
일시적인 I/O 보호다. 영속 상태/할당 source가 아니며 cross-process 독점성을 증명하지 않는다. 설치 manager의 단일
service handoff와 원래 signed journal의 lifetime flock·creation lease·actual current provider는 여전히 필수다.
fork-inherited owner는 PID 검사로 거절한다. 새 process는 원래 head outbox를 signing key 없이 다시 열고 새 current reader를
조립해야 한다. 기존 reader의 owner_pid를 덮어쓰거나 새 source/session/key를 만들지 않는다.

## 동시 처리와 종료 경계

trusted 설치 capacity는1..32이며 bool/float를 받지 않는다. slot을 먼저 확보하고 accept해 executor의 무제한 pending queue에
연결을 쌓지 않는다. active call은 capacity 이내이며 추가 연결은 이미 설치된 kernel backlog에 머문다. listener 현재성은
accept 전후 재검사한다. drift/철회·stop 뒤 새 dispatch를 막되 이미 accepted된 native 효과는 원래 이력 아래 완료한다.
원래 CRIServer와 mandatory handler resolver/현재 peer authorizer·permission/allocation/source/deadline/device 검사를 재사용한다.

stop은 trusted service owner의 Event이며 wire 옵션이 아니다. executor를 drain한 뒤에만 duplicate를 닫을 수 있다.
실행 중 close/두 번째 run을 거절하고 stop·handler 오류·응답 유실 때문에 native를 cancel/replay하거나 Known/Unresolved를
지우지 않는다. accepted peer 거절은 제한된 실패 count만 남겨 다른 현재 호출을 계속 처리한다. raw exception·peer/Secret·
native 출력은 노출하지 않는다. 이 count는 회계/감사를 대체하지 않으며 중앙 usage/release·원장·Credit은 기존 경로 그대로다.

## 실제 환경과 다음 배포 결정

승인된 exact pilot cluster·node UID/boot/Ready·기존 gpu-operator helper UID/RO host mount를 전후 대조했다.
workstation1과 spark-6bd6에서 기존과 동일한 whitelist config 항목만 읽었다. 두 원문은 같은 SHA이며 runc/NVIDIA
handler에 SystemdCgroup=true가 선언돼 있다. import/default와 active daemon의 merge는 확인하지 않았으므로 NRI table
생략을 plugin 비활성으로 해석하거나 원문 선언을 active config 수용으로 해석하지 않는다.

현재 CRI profile은 cgroupfs/원래 system-manager anchor 하위 group만 지원한다. `--systemd-cgroup`을 무시/번역하거나
global runc/NVIDIA 설정을 false로 변경하지 않는다. 첫 전용 handler 후보는 자체 명시적인 cgroupfs 옵션이며 기존 handler와
독립적이어야 한다. actual sole creator가 첫 승인 OCI의 cgroup/mount/netns/rootfs를 해당 원래 anchor에 일치시켜야 한다.
이 후보 선택은 아직 설치/승인이 아니라 지원 범위와 실제 설정의 차이를 드러내는 설계다. raw OCI hash나 fixture creation
lease만으로 실제 CRI 독점성·source/fence/GPU 반환을 선언하지 않는다.

다음 P1-O3는 concrete sole creator/current exclusive provider·production peer incarnation/권한 검사와 원래 bootstrap을
이 서비스에 연결한 scoped 배포다. 전용 BinaryName/handler·첫 OCI와 readonly rootfs/Secret/mount/CNI·원래 source/현재
중앙 권한을 실제로 공급한다. exact artifact·host child/key/journal·manager-held socket/unit·cgroup 선택·listener와 자격
목적지·필요 mount/권한·restart/타 workload 영향/원래 pin rollback을 기존 격리 pilot 승인에 직접 대조한다.
동일 승인을 다시 묻거나 완료한 IPC/FD/owner drain·bundle/명령/TERM/KILL·같은 metadata/CPU diagnostic을 반복하지 않는다.

이어 actual GPU 허용/우회·기한/manager·재시작/단절/clock·모든 generation/thread/FD/context/DMA 반환과 같은 LWS의
기존 중앙 비영 정산, 지원 다중 노드/진척/ETA/중지/drain을 수용한다. 동일 offline 설치의 공식 API/CLI/worker P2·
배포/복구/운영 P3·고정 전체 RC가 남아 있다. 첫 팀 배포판은 미완료다.

## 검증 기록

최종 관련33파일 수집/실행/통과1,369/1,369/1,369·실패/오류/건너뜀0이다. 비중복12/10/11파일의458/389/522개가
세 terminal exit0·경고각2로 통과했고 신규29개를 포함한다. 전체332파일7,874는 수집만이며 전체 회귀 통과가 아니다.

로컬 실제 listener/peer/FD·bounded threads·sealed ELF·서로 다른 두 fixture process의 원래 bootstrap/journal 복원을
시험했다. OS/BPF/current/allocation/Kubernetes·peer 권한은 fixture이며 실제 installed manager service/containerd/runc/GPU
시험이 아니다. 초기 fork-inherited reader 실패는 PID 보호 검사로 인해 발생했으며 keyless 원래 outbox 재개로 보정했다.
focused17/20/28통과와28통과1실패 및 보정 후29통과는 최종 관련 회귀에 합산하지 않는다.
fresh 완전 offline wheel7/의존성31/module7/console27과 별도 wheel-only module5·payload545를 확인했다.
Ruff/format2·mypy1·SQL/lock63·원본11·동결45·capture/raw와 다른 baseline package 원문을 보존했다.
최종 시험/새 /tmp PostgreSQL 잔여 process0·보존35DB 기동/migrate0이며
실제 pilot resource/host/global runtime/helper/Secret/managed DB/GPU/회계·원래 source/key/Gap/Unknown 변경0이다.
문서353개/로컬 링크3,260·인계9개/링크807의 local link/fence 오류0을 확인했다.
renderer가 없어 rendering_verified=false이며 저장소 Markdown 형식과 실제/로컬 증거 구분을 유지했다.
