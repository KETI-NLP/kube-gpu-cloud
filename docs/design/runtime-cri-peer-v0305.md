# 원래 CRI shim과 호출 프로세스의 신원 검사

2026-10-05 KST, 개발 v0.305, 기준 `65a888d`, DB schema062. 기존 CRIServer의 주입용 peer 검사에
[실제 Linux 신원 검사](../../packages/agent/src/gpu_platform_agent/runtime_cri_peer.py)를 연결했다.
이 구현은 호출자를 검증하는 로컬 배포 부품이며 실제 sole creator/current provider나 GPU 권위의 설치가 아니다.
[검증 기록](../evidence/runtime-cri-peer-v0305-2026-10-05.json)은 로컬 커널 시험과 미배포 상태를 구분한다.

## 원래 shim과 socket peer

설치자는 자신이 관리하는 원래 shim의 PID·parent PID·boot·start ticks·UID/GID·ELF SHA·cgroup·mnt/pid/user
namespace 신원을 명시적으로 공급한다. 이름 검색, 첫 연결자의 parent 자동 채택, 재시작 시 새 신원 캡처는 하지 않는다.
같은 신원의 digest를 기존 CentralRuntimePermissions에 묶고 원래 target boot·authority·custody와 대조한다.
부모 pidfd를 유지하며 죽은 프로세스, incarnation 변화, fork-inherited 소유자는 거절한다.

호출자는 받아들인 Unix seqpacket 연결에서 SO_PEERPIDFD로 얻은 **원래 연결자의 kernel PID object**를 사용한다.
SO_PEERCRED의 숫자 PID를 다시 pidfd_open해 대체하지 않는다. descriptor가 가리키는 Pid·원래 start ticks·liveness를
대조하고 duplicate만 소유한다. 연결자 PID가 사라지거나 다른 live PID object를 공급하면 거절한다.
Linux의 [UAPI 정의](https://raw.githubusercontent.com/torvalds/linux/v6.17/include/uapi/asm-generic/socket.h)와
[socket 구현](https://raw.githubusercontent.com/torvalds/linux/v6.17/net/core/sock.c)을 대조했다.
이는 실제 pilot node의 kernel/seccomp 지원을 확인한 기록이 아니다. 지원/권한 거절 시 숫자 PID fallback은 없다.

부모와 호출자의 UID/GID·직접 부모 관계·boot·cgroup·세 namespace를 검사한다. 현재 실행 ELF SHA와 설치 소유
고정 argv prefix를 확인하고, /proc/cmdline의 CRI 호출을 기존 closed parser로 읽어 wire 호출과 의미가 같은지 대조한다.
container/root/bundle/PID/log/options는 원래 native binding으로 재검사한다. 원문 cmdline·환경·Secret은 출력/저장하지 않는다.

## 원래 lease와 중앙 권한

CRIServer는 구체적인 CRIShimAuthorizer가 공급됐을 때만 kernel peer 핸들을 가져와 같은 원래 authority lease 안에서
처리한다. 부모/호출자 pidfd는 native 효과와 실행 후 검사까지 살아 있다. 느린 중앙 권한 I/O 뒤에도 프로세스와 설치 정책을
재검사하고 현재 CentralRuntimePermissions를 재사용한다. None 반환만 성공이며 별도 grant나 긍정 provider 기본값은 없다.
기존 explicit callback port는 호환 보존하지만 그 callback이 kernel incarnation을 검사한다고 주장하지 않는다.

호출자 종료·권한 철회·응답 유실은 native 효과가 없었다는 뜻이 아니다. 실행된 Known 또는 효과 뒤 Receipt 손실의
Unresolved는 같은 원래 signed journal에 남는다. 새 key/journal/generation으로 재실행하지 않는다.
원래 Create stdio·owned TERM/KILL/Delete·source/allocation/deadline/device gate·중앙 usage/release·원장·Credit은 그대로다.
원래 Gap/Unknown·예약·호출 slot을 해제하지 않는다. peer 자격을 source credential이나 GPU 반환 권위로 전용하지 않는다.

## 신원 검사가 보장하지 않는 것

Python interpreter의 ELF SHA와 argv는 Python 코드 provenance가 아니다. 설치자가 고정 launcher·패키지·환경을 보호하고
실제 sole creator가 첫 승인 OCI/rootfs/Secret/mount/CNI와 경쟁·철회를 관리해야 한다. host root가 악의적으로 동작하지
않는다는 trusted node 경계를 바꾸지 않는다. 동일 cgroup/PID/namespace·서명·ACK는 allocation/fence/물리 반환/정산의 증거가 아니다.

warm authorizer 재시작은 원래 shim 신원만 다시 열 수 있다. shim 교체/소멸이나 node boot 변화 때 자동 채택하지 않는다.
현재 권한과 원래 custody를 지키는 controller의 owned 복구 경로와 설치자 복구가 필요하다. 이 구현은 unit/BinaryName·
전용 handler를 자동 설치하거나 기본 SystemdCgroup 설정을 바꾸지 않는다.

## 시험과 다음 배포

새 시험은 실제 /proc·kernel pidfd·원래 socket peer handle·다른 PID object 거절·미지원/권한 거절·FD 회수·직접 부모·
ELF/boot/namespace/cgroup/argv 변화·동일 lease의 경쟁·실행 후 권한 철회·같은 Known 복구를 다룬다.
새 peer 시험의 shim은 disposable Python fixture이고 boot/중앙 정책·OS/BPF/current/allocation은 명시적 fixture다.
별도 Python client/Unix/SCM_RIGHTS와 sealed native ELF는 실제 로컬 실행이며 installed containerd/runc/GPU 수용은 아니다.
개발 venv Python의0775 실행 파일은 올바르게 거절됐고 검사를 완화하지 않고 /usr/bin/python3 fixture를 사용했다.
처음 fixture import/표준 라이브러리 경로와 central reader 연결 오류는 보정했으며 중간 결과를 최종 합계에 더하지 않는다.

최종 고정 소스 관련34파일 수집/실행/통과1,417/1,417/1,417·실패/오류/건너뜀0이다. 비중복12/11/11파일의
458/437/522개가 세 terminal exit0·경고각2로 통과했고 신규48개를 포함한다. 전체333파일7,922는 수집만이다.
보강 전1,410통과·focused41/41/48통과와 중간 실패는 최종에 합산하지 않는다.
fresh 완전 offline wheel7/의존성31/module7/console27·별도 wheel-only module4·source/wheel payload546,
Ruff/format3·mypy2·SQL/lock63·원본11·동결45·capture/raw와 다른 baseline package bytes 보존을 확인했다.
최종 시험/새 /tmp PostgreSQL 잔여 process0·보존35DB 기동/migrate0이며 실제 pilot 접촉/변경0이다.
렌더러가 없어 rendering_verified=false이며 저장소 Markdown 형식과 local/actual 증거 수준을 유지했다.

다음 P1-O3는 이 원래 shim 신원과 immutable launcher를 actual sole creator/current provider·owner service에 공급하는
scoped 배포다. 첫 승인 OCI의 cgroupfs anchor·readonly image/Secret/mount/CNI·원래 source·별도 제품 운영자 현재 권한을
연결하고 kernel peer 지원·exact host child/unit/권한/자격 목적지/restart/rollback을 기존 pilot 승인과 직접 대조한다.
같은 승인·완료한 IPC/peer/FD 시험·metadata/CPU diagnostic은 반복하지 않는다. actual GPU/우회/장애/전체 반환·같은 LWS
비영 중앙 정산·지원 다중 노드/진척/ETA/중지/drain·동일 offline 설치 P2/P3·고정 전체 RC와 첫 팀 배포판 수용은 남아 있다.
