# v0.345 — 원래 PID1·controller mount view·실제 CPU 기한

2026-10-06 KST, 기준 `3a56b3b`, DB schema062.
[현재 상태](status.md), [남은 작업](../handoff/sol-development/04-remaining-work.md),
[검증](../evidence/systemd-manager-pilot-v0345-2026-10-06.json)을 함께 본다.

## 실제 환경에서 확인한 두 계약 오류

개발 호스트 UID1000/private socket0700/sudo 제약을 실행 클러스터의 권한 장애로 해석하지 않는다.
기존 kubeconfig의 현재 subject/cluster·namespace UID, 두 node UID/boot/Ready, 원래 Toolkit
DaemonSet/helper UID·container ID·privileged/read-only host-root mount를 전후 대조했다.
현재 workstation1/spark-6bd6는 모두 원래 node/boot며 H200을 전제로 하지 않는다.

두 helper의 PID/user namespace는 실제 host PID1과 같지만 mount namespace는 별도다. 기존
`controller.namespaces == manager.namespaces` 조건은 승인된 별도 controller view까지 거절했다.
새 설치 객체는 동일 boot와 PID/user namespace를 요구하되 이미 서명하는 원래 controller mount
신원을 사용한다. mount를 생략·PID1 view로 대체·현재 값으로 재채택하지 않는다. `setns`나 mount 변경도 없다.

`PrivateSystemdManager(..., controller=original)`는 keyword-only 명시 설치 입력이다. 해당 controller의
PID/Root UID·GID/boot/PID·user namespace·전체 kernel incarnation과 실제 invoking thread의 세 namespace를
socket 연결 전과 각 OS read 전후 대조한다. 생략한 legacy 호출에는 기존 세 namespace 동일 조건을 유지한다.
`InstalledSandboxCurrent`의 first/서명 restore가 기존 descriptor의 같은 controller를 공급하며 새 descriptor
필드·key·원장·승인 boolean은 없다. 다른 thread mount view는 원래 PID1 view여도 거절한다.

ARM node의 실제 `/proc/1/stat` 시작 tick은 0이다. 이는 누락/미확인 값을 뜻하지 않는다.
[Linux proc 구현](https://github.com/torvalds/linux/blob/master/fs/proc/array.c)은 boot-time nanoseconds를
clock ticks로 변환해 출력한다. 실제 0 관측이므로 정확한 수치를 유지하며 1로 고쳐 쓰거나 synthetic
PID로 대체하지 않는다. 숫자 parser는 PID1에만 0을 허용하고 `ShimIdentity`는 PID1/parent0/UID·GID0에만
이 조합을 허용한다. 다른 PID의 0, 음수/boolean/범위 초과, 잘못된 parent/UID/GID는 계속 거절한다.
원래 boot·실행 ELF·namespace·held socket peer pidfd/current inspection은 모두 필수다. 0이 권한을 부여하지 않는다.

owner PID를 lock 전에 확인해 fork child가 다른 parent thread가 보유한 RLock에서 기다리거나 원래
manager를 사용하는 것을 거절한다. parent의 원래 연결/FD는 child 거절로 닫지 않는다.
기존 현재 중앙 AND·source/creator lease·State/kernel/OS gate·Known/Owned/Unresolved는 그대로다.

## 실제 승인 범위와 효과

v0.293의 승인된 원래 helper/isolated system-manager CPU profile과 비교했다. 같은 node/helper를 사용하고
고유 transient service 하나/노드, UID/GID65534·빈 capability·NoNewPrivileges·Type=exec·cgroup SIGKILL을
고정했다. 이번 RuntimeMaxSec6초는 기존20초보다 짧다. GPU open/ioctl/CUDA/BPF load/attach는 없다.
host 직접 파일·전역 containerd/RKE2 설정·helper mount/privilege·RBAC·Secret/DB/Unknown/회계 변경도 없다.
systemd는 자신의 transient metadata/cgroup/로그를 생성하므로 모든 host 쓰기가0이라고 하지 않는다.

고정 source capsule을 stdin으로 전달하고 host Python 시작 전에 `env -i`로 loader 환경을 분리했다.
원래 OS libsystemd ELF/root ownership/hash와 PID1 실행 ELF·namespace/boot, SAME stream의
SO_PEERCRED(1,0,0)/SO_PEERPIDFD를 대조했다. 제품 `_Bus`/canonical/strict typed consumer의 그대로인
선택 정의를 사용한다. 시험이 만든 positive callback·다른 socket의 busctl 응답을 제품 응답으로 쓰지 않는다.

두 최종 CPU service에서 original InvocationID/MainPID/actual membership·Root cgroup inode/UID·빈
child CapEff/Prm/Bnd/Amb·NoNewPrivs1·original pidfd를 확인했다. 같은 인증 stream으로 unit metadata를
읽은 뒤 판독 연결을 닫았다. controller/PID1은 child group 밖이다. 원래 child pidfd가 종료되고 같은
InvocationID의 Result=timeout/MainPID0/ExecMainPID가 대조됐다. 같은 원래 invocation으로만 stop/필요 시
reset-failed하고 not-found를 확인했다. 이 부재/exit는 GPU 반환·Unknown 해제 증거가 아니다.

실제 두 node의 제품 `ShimIdentity`/`KernelProcessHandle`/`PrivateManagerPolicy`/approved OS loader/
same-stream codec 원문 정의도 별도 무효과 capsule로 검사한다. ARM의 실제 start0을 synthetic으로
변경하지 않는다. 이는 원래 신원/전송 primitive의 실제 검사이며 설치된 wheel의 전체
`PrivateSystemdManager`→signed first/restore→runc/pause 경로 수용은 아니다.

초기 helper loader 환경 거절은 socket/unit 전 실패했다. 뒤의 TEST capsule import 누락과 잘못된 property
interface는 각각 CPU service 하나를 생성했지만 원래 finally 정리를 수행했다. 최종 actual 읽기로 앞선
계획 이름3개의 not-found를 확인했다. 실제 service/child 총4, 최종 기한 시험2와 초기 진단2를 구분한다.
초기 local127 실행/126 통과/TEST 예외 기대1실패 및 PID1 zero 보완 전 고정본은 원문 보존·최종 합계 제외다.

## 회귀와 완료 경계

최종 관련 수집/실행/통과 **869/869/869**, 실패/오류/건너뜀0·20파일/8개 비중복 shard 모두 terminal
exit0다. 새31은 포함하며 이전 고정810/초기 진단은 제외한다. 전체372파일9,204는 collection-only다.
Ruff/format8/mypy4·fresh offline7wheel/31dependency/27console·wheel-only10module/576payload와 변경 계약
4module·보호/문서 및 같은 actual fixture host의 이번 pytest/새 /tmp PG/native 잔여0·무관한 pytest
관측1/변경0을 확인했다. 최종 actual 제품 primitive의 두 node 모두 exit0이며 ARM의 실제 start0을 유지한다.

고정 source·비중복 관련 shard의 수집/실행/통과, 전체 collection-only, terminal/JUnit/log SHA,
Ruff/format/mypy·fresh 완전 offline7wheel/31dependency/27console·wheel-only·보호/종료 결과는 검증 JSON을 따른다.
살아 있는 기존 시험은 원래 handle로 terminal까지 관측한 뒤에만 source를 보완했다. 보존35DB는
시작/migrate하지 않았고 fresh `/tmp` PG만 사용한다. SQL001..062/uv.lock·원본11·동결45·native43·역사 raw를 보존한다.

이번 실제 CPU 단절/timeout은 production armed absolute timer·clock fault·agent crash·whole manager 복구,
full rootful runc/pause나 original source/control lifetime의 수용을 대체하지 않는다. GPU allocation/fence/Open/
모든 generation/context 반환·같은 사용자 LWS 비영 중앙 정산·멀티노드·진척/ETA/중지/drain도 남아 있다.
첫 팀 배포판/전체 RC는 미완료다.

다음 P1-O3는 이 실제 신원/transport를 signed 설치 descriptor의 first/restore와 원래 source/control
수명에 조립해 actual CPU native/armed absolute OS/agent 중단/원래 manager 재개·철회/경쟁/부하·자연
Begin/Finish를 수용한다. 같은 승인/완료한 device diagnostic은 반복하지 않는다. 이후 actual GPU/LWS·같은
offline P2 공식 API/CLI/worker → P3 실제 장애/upgrade/backup/restore/RPO/RTO·고정 전체 RC다.
