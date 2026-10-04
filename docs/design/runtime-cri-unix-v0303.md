# 별도 CRI 호출 프로세스와 원래 journal 소유자 연결

2026-10-05 KST, 개발 v0.303, 기준 `cbd6620`, DB schema062. 매번 별도 프로세스로 실행되는 shim BinaryName 호출을
원래 journal의 수명 소유 프로세스에 연결하는 로컬 IPC와 전용 진입점을 구현했다. 호출마다 journal을 다시 열거나
새 실행기·권위 store·회계를 만들지 않는다. 실제 sole creator/current provider·owner service/listener 배포와 GPU 반환·
같은 사용자 LWS의 중앙 비영 정산 수용은 아직 남아 있다.
[검증 기록](../evidence/runtime-cri-unix-v0303-2026-10-05.json)은 실제 로컬 프로세스/FD와 fixture 및 pilot 미수용을 구분한다.

## 원래 소유 프로세스와 닫힌 호출

[runtime_cri_transport](../../packages/agent/src/gpu_platform_agent/runtime_cri_transport.py)의 CRIServer는 설치자가 이미
accept한 Linux Unix SOCK_SEQPACKET 연결 하나를 받는다. listener 생성·target 등록·provider 설치/기본 grant는 없다.
mandatory resolver는 동일 원래 RuntimeHandler를 반환하고 현재 peer PID/UID/GID·target/custody/operation authorizer는
원래 journal lease 안에서 효과 전후 검사한다. callback은 None 반환 또는 거절만 허용하며 permission bool을 받지 않는다.
원래 handler의 현재 permission/ownership/allocation/source/deadline/device와 중앙 승인 검사는 그대로 필수다.

요청은 고정 profile·새 nonce·기존 closed CRI argv 세 필드뿐이다. 기존 parser와 원래 class/root/bundle/PID/옵션/signal
binding을 재사용한다. generic runc·exec/TTY/extra FD·임의 provider/import/config/env 선택은 없고 알 수 없는 항목을
default runc로 전달하지 않는다. argv는 사용자 프로그램 argv가 아니라 이미 닫힌 shim의 lifecycle 호출이다.
canonical JSON·중복 키 거절·40,000/65,536 bytes 상한과 bounded packet I/O를 적용한다. peer credential/socket inode는
로컬 경로 신원이지 allocation 독점성·실제 shim executable·현재 권한·fence를 증명하는 값이 아니다.

CRIClient는 원래 0700 parent pin과 0600 socket의 device/inode/owner/group/mode 및 server peer UID/GID를 대조한다.
연결은 열린 원래 parent FD로만 해결하며 연결·응답 뒤에도 pin을 검사한다. abstract socket·TCP·DNS/proxy·자동 재접속/
새 pin 재채택은 없다. 접속 실패나 socket 재생성은 original operation의 결과 유실로 처리해야 한다. trusted 설치자는
원래 journal/bootstrap/key를 보존한 서비스 재시작과 새 listener의 명시적 receipt 갱신을 함께 관리해야 한다.

## 비 TTY 표준 입출력과 원래 native 효과

[runtime_cri_stdio](../../packages/agent/src/gpu_platform_agent/runtime_cri_stdio.py)는 Create에서만 정확히 SCM_RIGHTS
FD3개를 받는다. stdin은 읽을 수 있어야 하고 stdout/stderr는 쓸 수 있어야 한다. 일반 파일·pipe/FIFO·socket·null device
범위이며 directory/O_PATH/TTY와 null 이외 character device는 거절한다. 이 유형 검사는 GPU context/DMA 반환 증거가 아니다.
권한 있는 실제 shim/provider가 원래 사용자 입출력임을 별도로 공급해야 한다.

받은 FD는 CLOEXEC로 수신하고 자체 복사만 소유한다. 열린 handle의 identity/flags·현재 process/thread·native 객체를 검사한다.
caller의 세 원래 FD를 모두 먼저 검사한 뒤 복사하며 client는 내부 parent/socket을 열기 전에 원래 입출력을 보존한다.
앞선 dup 또는 내부 open이 뒤의 닫힌 FD 번호를 채워 잘못 수용하는 경로도 거절한다.
ContextVar로 같은 호출에만 묶고 [원래 sealed native Create](../../packages/agent/src/gpu_platform_agent/scoped_runc.py)의
subprocess fd0/1/2에 전달한다. 영속 owner의 전역 fd0/1/2를 dup2하지 않으며 caller FD는 닫지 않는다. 기존 in-process
CRI 호출의 표준 입출력 상속은 유지하고, transient handle을 custody/bootstrap이나 다음 Known Create에 기록/재생하지 않는다.
Start/TERM/KILL/Delete/State는 FD를 받지 않는다.

oversize/truncated packet·과다/잘못된 ancillary rights·잘못된 요청/응답·dispatch/응답 실패에도 수신한 모든 FD와 자체
복사를 닫는다. response에도 FD는 금지한다. 서버가 송신하는 State는 기존 closed projection만 포함하고 raw annotations나
native 출력은 전달하지 않는다. 요청 nonce/digest·operation·result shape·false authority ceilings를 응답과 대조한다.

서버와 client는 자동 재실행하지 않는다. IPC timeout은 native timeout과 다르며 client 연결 종료로 원래 native 작업을
취소하거나 이미 기록된 Receipt를 지우지 않는다. 응답 유실은 원래 Known, native Receipt 유실은 원래 Unresolved로
남는다. 현재 권한을 다시 검사한 같은 journal/target의 원래 재시작 복구만 허용하며 새 key/journal/generation으로 우회하지 않는다.

[Python 3.12 socket 규약](https://docs.python.org/3.12/library/socket.html#socket.socket.recvmsg)과
[ContextVar 규약](https://docs.python.org/3.12/library/contextvars.html)을 참조했다. 라이브러리 설명은 실제 설치·peer 권한·
FD 소유·GPU 수용을 대신하지 않으며 위 실패/경쟁/재시작 경계는 로컬 syscall 시험으로 별도 검사한다.

## 전용 BinaryName 진입점과 설치 범위

새 console entry `gpu-platform-runtime-cri`는 고정 설치 receipt
`/var/lib/gpu-platform/runtime-custody/cri-client.json`을 owner-private/nofollow로 읽는다. receipt는 승인된 socket/parent
pin·peer UID/GID만 가지며 credential/새 authority bool은 없다. CLI argv/env로 receipt/provider를 선택하지 않는다.
`--help`는 설치 파일/소켓/클러스터를 읽거나 만들지 않는 packaging 검사다. `main`의 receipt_path keyword는 trusted
embedding/시험 입력이지 public CLI 옵션이 아니다. 제품 metadata와 기존 offline entry-point 계약에 같은27번째 entry를 넣었다.

CLI는 stdout State를 bounded projection으로 쓰고 원래 native exit code를 반환한다. receipt/peer/응답/write 실패는
`RuntimeCRIOutcomeUnavailable`만 출력한다. 성공하지 않은 CLI 응답은 효과 부재나 반환을 뜻하지 않는다. 실제 설치자가
전용 handler의 BinaryName·고정 receipt와 sole creator/current provider·owner listener를 함께 공급해야 한다. 이 console
추가만으로 실제 CRI provider나 전체 upstream shim 호환성을 수용하지 않는다.

## 검증 범위와 실패 기록

최종 관련32파일 수집/실행/통과1,340/1,340/1,340·실패/오류/건너뜀0이다. 비중복11/11/10파일의456/498/386개가
세 terminal exit0·경고각2로 통과했으며 신규54개를 포함한다. 전체331파일7,845는 수집만이며 전체 회귀 통과가 아니다.

신규54경우의 focused 시험은 최종 fixture 보정 뒤54통과·실패/오류0이다. 실제 Unix peer/ancillary rights·별도 Python
호출 프로세스·local sealed ELF·signed journal을 사용하되 OS/BPF/current/allocation/Kubernetes와 shim 권한 검사는 fixture다.
32경합의 단일 Create·현재 권한/peer 철회·Known/Unresolved 재시작·client timeout 뒤 native Known 보존·context 격리·
잘못된/과다/truncated FD와 응답 FD 전체 정리·고정 socket/parent 교체 거절을 검사한다. 실제 installed BinaryName이나
containerd/runc/GPU·전체 반환·중앙 비영 정산을 시험한 것으로 해석하지 않는다.

중간 local verifier가 만든 상위 `/tmp` 경로의 mode0775 때문에 원래 private-ancestor 검사가 거절한 실행은
500통과/15실패/825fixture 오류였다. 이는 native 효과 전의 경로 거절이며 제품 검사를 완화하지 않았다. 새 mode0700
경로에 고정 소스/최종 fixture를 두고 관련 회귀를 통과했으며 이전 JUnit을 보존했다. 앞선52통과 및 FD 보정 전1,338통과도
최종 결과에 합산하지 않는다. FD 실패 fixture는 endpoint의 open이 이전 hole을 재사용할 수 있으므로 endpoint 생성 뒤
새 FD 번호를 닫도록 보정했다. native timeout 시험의 초기 실패도 fixture의1초 timeout을4초로 바꾼 기록으로 구분한다.

fresh 완전 offline wheel7/의존성31/module7/console27과 별도 wheel-only module4·payload544를 확인했다. Ruff/format6·
agent mypy3와 script 단독 `--follow-imports=skip` 검사1은 통과했다. script의 넓은 의존성 검사에는 baseline과 동일한
24오류가 있어 넓은 type 검사 통과를 주장하지 않는다. 기존 전체 LWS manifest 네 입력은 byte 동일하며 SQL001..062·
uv.lock·원본11·동결45·원래 capture/raw를 보존한다. 보존35DB 기동/migrate·실제 pilot 접촉/변경은0이다.
최종 시험과 새 /tmp PostgreSQL 잔여 process도0이다.
문서352개/로컬 링크3,255와 인계9개/링크803의 local link/fence 오류0을 확인했다.
renderer 부재는 rendering_verified=false로 남긴다.

## 다음 실제 P1 수용

다음 P1-O3는 concrete sole creator/current exclusive provider와 영속 owner service/listener의 연결·scoped pilot 배포다.
원래 creation lease·첫 승인 spec/rootfs/Secret/mount/netns/CNI·source head·현재 중앙 권한·선택 cgroup 모드를 조립하고
전용 BinaryName/receipt를 실제 handler에 연결한다. 현재 peer callback의 production 구현은 실제 shim process의 원래
incarnation/권한 scope와 철회를 검사해야 하며 PID 숫자/UID나 fixture authorizer로 대체하지 않는다.

exact node/host child/key/journal/artifact·listener/자격 목적지·필요 mount/권한·서비스 재시작과 타 workload 영향·원래
artifact/pin rollback을 기존 격리 pilot 승인에 직접 대조한다. 동일 승인을 다시 묻거나 완료한 IPC/FD·bundle·명령/TERM/KILL·
metadata/CPU diagnostic을 반복하지 않는다. 기존 helper RO mount나 global runtime을 몰래 변경하지 않는다.

이어 actual GPU 허용/우회·기한/manager·owner 재시작/단절/clock 장애·모든 generation/thread/FD/context/DMA 반환,
같은 LWS의 기존 중앙 비영 정산과 지원 다중 노드 학습·추론/진척/ETA/중지/drain을 수용한다. 같은 offline 설치의 공식
API/CLI/worker 사용자 여정 P2, 배포·복구·운영 runbook P3와 고정 전체 RC는 남아 있다. API404·Pod 종료·관측 누락·
원문/ACK·peer/FD/hash/signal/fixture를 실제 allocation/fence/물리 반환·정산 권위로 승격하지 않는다. 첫 팀 배포판은 미완료다.
