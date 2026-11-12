# kubelet 독립 installer 제어와 원래 응답 선보존

2026-11-12 현재: [정상 native SSH/pair 연결](native-ssh-pair-handoff.md).
완료한 GPU-free 실제 수명은 반복하지 않는다. 새 native child만 기존 capability/NNP로 축소하고 같은 caller의 원래 pair→기존 driver 연결을 구현했다.
관리자와 native 실행 신원을 분리·관련668통과/신규44부분집합이다. 실제6조회/compile만 했고 native/S1/GPU/정산 수용은 아직이다.
다음은 현재 native 선언/원래 S1→정상 같은-ID GPU·비영 정산 P1→같은P2/P3다. 아래는 이전 이력이다.

2026-11-12 현재: [양 노드 실제 수명 수용](kubelet-ssh-actual-acceptance.md).
Spark/workstation1의 실제 새 kubelet·같은 원래 SSH/peer·내구 응답/terminal을 수용했고 후속 읽기에서도 신원/기존 감독자·containerd 불변을 확인했다.
GPU 없는 수명/인증 대기는 해소됐다. 진단 owner를 native로 채택하지 않고 기존 인증→native pair 연결은 관련624통과로 회귀했다.
다음은 현재 새 native 입력·원래 SSH/예약 전 S1→정상 같은-ID GPU/비영 정산 P1→같은P2/P3다. 아래는 이전 이력이다.

2026-11-12 최신: [실패 단계 진단 보완](kubelet-ssh-failure-diagnostics.md).
실제 명령은 중단됐고 당시 정확한 예외는 미기록이다. 현재 기존 SSH/sudo prompt·같은 고정 명령 reader 도달은 별도 무효과 진단으로 확인했다.
닫힌 phase/안전 오류·인증 상태/배타 failure 기록을 연결했으며 조건/권한·회계는 완화하지 않았다.
새 단회 명령의 실제 수명→정상P1/같은P2/P3는 아직이다. 소비한 output/attempt는 재생하지 않으며 아래는 이전 이력이다.

2026-11-12 최신: [GPU 없는 kubelet 한정 수명 진단](kubelet-ssh-survival-probe.md).
운영자 결과 파일에서 양 노드 기존 sudo/root READY·native 미송신/예상 exit1을 확인했다. 관리 경로 확인 대기는 해소됐다.
현재 정확3프로세스·부모/boot·3노드 Ready/Longhorn10 healthy를 읽고 기존 transport/TTY/내구 store·검사기를 별도 GPU-free session에 연결했다.
단1회 kubelet pidfd SIGTERM과 원래 agent/containerd 불변·새 kubelet·같은 peer/SSH·종료 inventory를 검사한다.
실제 재시작은 아직이며 준비된 순차 명령의 결과가 다음이다. 기본 native/회계·보존 이력은 같고 아래는 이전 이력이다.

2026-11-12 현재: [운영자 인계 CLI](operator-ssh-control-handoff.md)·관련554통과/신규38부분집합이다.
기존 transport/root READY를 native bootstrap 없이 확인하는 단회 명령·현재성 GET·private cache와 같은 handle의 EOF 관측을 연결했다.
실제 metadata8조회는 통과했고 SSH/sudo/서비스/GPU/DB 변경0이다. 운영자 password 입력/root wrapper·실제 kubelet 재시작 수용은 다음이다.
그 결과를 받기 전 실제 제어 수명/원래 terminal·정상 GPU/정산으로 표시하지 않는다. 아래는 이전 이력이다.

2026-11-12 최신: [기존 관리 계정의 터미널 sudo 연결](operator-terminal-sudo.md).
운영자 UID0/boot/active agent를 양쪽 확인했고 새 자동화 SSH의 sudo-n은 비밀번호가 필요하다.
명시적 challenge/terminal reader/검증된 READY를 기존 같은 transport/startup에 연결·관련516통과/신규47부분집합이다.
기본 sudo-n은 유지되며 아래 noninteractive-only 설명은 당시 구현 이력이다. 새 키/권한·서비스/GPU/DB 변경0이다.
실제 인증/공급·GPU 없는 kubelet 한정 수명 수용은 다음이며 상위 kubeconfig/root SSH를 요구하지 않는다.

2026-11-12 실제 후속: [승인된 기존 root SSH id 조회](../evidence/approved-root-id-2026-11-12.json)를 두 노드 각1회 시도했으나 인증 거절/exit255였다.
원격 id 실행0이며 아래 미승인 표기는 11월8일 이력이다. 다른 자격 경로를 탐색하지 않고 이미 쓰는 관리 접속 방식/기존 키 파일 경로를 확인한다.
설치/권한·서비스·GPU/DB 변경0이고 실제 kubelet 재시작 생존 수용은 아직이다.

최신 보완: [공식 재시작 검사·내구 claim/응답 목록 결합](retained-installer-stream-inspection.md).
관련469통과/신규48부분집합으로 소비한 연결의 재사용도 막았다. 아래421은 이전 후보의 로컬 결과다.
실제 root wrapper/kubelet 재시작 수용은 여전히 다음이며 과거 기록을 현재 권한으로 승격하지 않는다.

2026-11-08 · 기반 `f3591fff` · 노드/중앙 제품8b005b68·gateway3e2de0ec·schema068 유지.
[현재 상태](status.md) · [통신 유실의 실제 원인](route-interruption-control.md) ·
[직전 사고 종결](incident-original-terminal-loss-disposition.md) ·
[이번 검증](../evidence/kubelet-independent-installer-control-2026-11-08.json).
이번 수용은 **로컬 구현·시험**이다. 실제 SSH root wrapper·kubelet 재시작·정상 GPU/정산은 아직 아니다.

## 기존 경로에 연결한 구현

`runtime_ssh_installer_transport.OriginalSSHInstallerTransport`는 기존 OpenSSH의 한 번 생성한
binary Popen/pipe를 그대로 `OriginalInstallerStartup`에 전달한다. 기존 bootstrap/port/paired driver와
현재 API 권한·동일 UID/boot·source·원장 경로를 재사용한다. 다른 owner를 찾거나 재생하지 않는다.
새 listener·상주 데몬·Kubernetes RBAC나 회계기는 추가하지 않는다.

대상 IP/port·관리 계정·기존 identity 파일·known-hosts·SSH 실행 파일 SHA·prefix/manifest·boot/attempt를 명시한다.
현재 권한 callback 전후에 argv·계획·공개 host-key bytes·파일/디렉터리 pin을 다시 대조한다.
SSH의 사용자 config·password/keyboard prompt·agent forwarding·proxy·multiplex·TTY·port forwarding을 끈다.
SSH 자격 자체는 읽어 기록하지 않으며 stdin bootstrap의 플랫폼 자격은 기존 목적지로만 전달한다.
nonroot 계정은 기존 `sudo -n` 경로만 사용한다. sudo 정책·새 계정/키를 자동으로 만들지 않는다.

durable launch intent/fsync 뒤에만 Popen을 시도한다. 기동 실패도 intent를 소비하며 다른 Popen으로 재시도하지 않는다.
현재 권한 철회나 입력/identity/policy 변조는 private bootstrap 전에 거절한다.
SSH라는 argv 이름이나 이 음성 검사만으로 실제 재시작 독립성·GPU/실행 권한을 부여하지 않는다.

## 원래 원격 child와 응답 보존

stdlib-only `runtime_retained_installer_stream`을 고정 SSH 명령에 내장한다. 원격 root·같은 boot·host PID namespace,
kubepods가 아닌 cgroup·고정 prefix/manifest를 확인한 뒤 원래 child 한 개만 생성한다.
원래 native frame은 그대로이며 새 wrapper가 GPU/프로세스 신호나 current 검사를 대체하지 않는다.

원래 child의 각 stdout line은 배타 생성0600 파일과 directory fsync·동일 inode/name/nlink 검증을 마친 뒤에만 전달한다.
partial write/fsync/이름 유실/hardlink/경로 교체는 보존 실패다. 해당 bytes를 정상 응답으로 보내거나 원문을 고치지 않는다.
응답은 최대2MiB/line·4,096개·합계64MiB로 제한한다. 입력의 bootstrap code/자격 bytes는 journal에 저장하지 않는다.
store 실패 뒤에는 새로운 입력 전달도 거절한다. 연결 유실 뒤에도 같은 child의 뒤따르는 응답/실제 child exit를 보존한다.
child를 kill/restart하거나 기존 영수증을 실행 권한으로 재생하지 않는다.

입력은 FD poll과 중단 가능한 write로 처리한다. 원래 child 종료 뒤 입력 thread를 join하여
대기 중인 Python buffered-reader daemon 때문에 wrapper가 abort하는 문제를 방지한다.
SSH HUP은 wrapper에서 무시하지만 stdin EOF는 원래 frame의 기존 input-loss guard로 전달한다.
활성 실행의 불명확성/Unknown과 원래 custody는 기존 정책대로 남는다. reconnect/adoption·자동 refund는 없다.
`terminal.json`의 original-child exit는 SSH/wrapper 종료값과 구별하며, exit0 자체도 GPU 반환/회계 권한은 아니다.

## 실제 적용 시 영향과 현재 접근 확인

예정된 새 host 자료는 같은 prefix/state 아래 attempt별0700 응답 디렉터리와 `/run/gp-original-ssh-stage-<attempt>`뿐이다.
후자는 root0700이고 기존 native frame이 같은 FD의 TMPFS를 검증한 뒤 자격을 쓴다.
정상 정리 후의 빈 stage 디렉터리와 원문은 임의 삭제하지 않는다. 보존/정리는 원래 신원과 결과를 대조해 처리한다.
root 실행은 기존 관리 권한을 소비하며 새 sudo/SSH 권한을 주지 않는다. 실제 공급 전에 이 수명·디스크 한도·기존 승인 범위를 대조해야 한다.

이번 실제 읽기에서 원래 cluster/node boot·중앙/gateway 입력은 같았다.
`airc@10.1.92.11`, `jinwon@10.1.92.13`의 기존 SSH `id -u`는 각각1000으로 성공했다.
두 계정의 `sudo -n -- id -u`는 모두 `a password is required`로 거절됐다. SSH 연결 실패나 Kubernetes 권한 부족이 아니다.
이어 기존 root SSH의 `id -u` 확인을 요청했으나 안전 검토가 별도 root 자격 경로 사용으로 거절해 **실행되지 않았다**.
직접 root 확인 승인 또는 기존 관리 실행 수단의 명시가 필요하다. 비밀번호나 private key 값을 채팅으로 요구하지 않는다.
새 root 계정/키를 출시 조건으로 추가하거나 이 거절을 다른 권한 경로로 우회하지 않는다.
이번 host wrapper/세션/stage 생성·service 재시작·키/권한 변경·GPU/DB 쓰기는0이다.

## 시험과 보존

관련11전체파일 **421수집/421실행/421통과**·신규50(부분집합)·실패/오류/skip/중복0·경고2다.
pytest47.97초, runner48.82초다. 새 `/tmp` PostgreSQL은 종료·제거했고 보존35DB는 기동하지 않았다.
Ruff/format4·mypy2 통과다. 기존 source369/설치본369·별도 신규50를421에 더하지 않는다. 전체 저장소 회귀는 아직이다.

실제 로컬 CPU Popen/pipe/파일/fsync·FD poll을 사용했다. 기존 port와의 통합에서 늦은 응답의 같은 pending,
단 한 번의 요청·원래 closure/child exit, 입력/출력 부분 전달, store 실패, 동시 배타 기록,
현재 권한 철회, argv/key/prefix/대상 변조·thread 소유권·기동 실패/재기동 거절을 검증했다.
별도 TEST CPU agent의 종료/교체는 실제 kubelet 재시작이나 SSH 생존 수용이 아니다.

초기37/36통과/1실패는 큰 TEST parameter ID가 자식 환경의 ARG_MAX를 넘은 구성 오류였다.
통합48/46통과/2실패 및 초기 전체419/417통과/2실패는 **실제 입력 thread 종료 결함**으로 wrapper exit-6이었고 수정했다.
중간37/46/48 통과는 최종 결과와 합산하지 않는다. 원래 실패 로그/수집/JUnit을 그대로 보존했다.
SQL001..068·uv.lock·원본11·동결45·내구92·직전 실제 사고 audit173과 기존 제품 소스는 같다.
이번 audit57참조 SHA는 `6244980d3aa53d8420c2d3354004b08f178012818aba240e80e0646d1462d405`다.

## 다음 필수 수용

1. 승인된 관리 실행 수단을 확인한다. root SSH id 확인은 아직 미실행이며 기존 계정의 sudo 거절을 우회하지 않는다.
2. 같은 새 원래 SSH child/응답 store로 실제 **GPU 없는** kubelet 재시작 전후 생존·현재성·정확 응답/종료·원문을 수용한다.
   대상 kubelet·DB/Rancher/스토리지 영향·원복을 먼저 고정한다. 실제 실패는 같은 handle/원문으로 확인하고 재전송하지 않는다.
3. 그 전 새 사용자 GPU는 실행하지 않는다. 이후 정상 같은-ID GPU/raw/headACK/종료·차단/비영 정산 P1,
   지원 다중노드·장애 P1→같은 설치 P2/필수 개인 glue 공식화→비영 복원·RPO/RTO·고정RC·전체 회귀 P3다.
   완료한 사고/공급/source/driver 회전이나 선택 기능을 반복·추가하지 않는다.
