# v0.361 — 원래 cgroup namespace 입력과 실제 PID1 진단

2026-10-06 KST, 기준 `f42ce78`, DB schema062.
[검증](../evidence/runtime-cgroup-view-v0361-2026-10-06.json).

## 목적과 구현

P1-O3의 실제 전용 runtime 설치를 진행하다 원래 PID1 신원 읽기가 거절되는 원인을 확인했다.
노드 종료나 Rancher kubeconfig 부족이 아니다. 기존 private Pod cgroup namespace에서 host PID1
경로가 `..`로 표현된다. 이를 normalize하거나 기존 `ShimIdentity` 경로 검증을 완화하지 않는다.
원래 kernel 입력 view를 준비하는 `runtime_cgroup_view.OriginalCgroupView`를 agent wheel에 추가했다.
별도 observer·권위 journal/key·회계기·dependency·중앙 positive provider는 없다.

독립 설치 승인값은 실제 boot UUID, 원래 PID1 executable SHA, 원래 cgroup namespace `(device,inode)`다.
Pod/request metadata에서 승인값을 채택하지 않는다. Root UID/GID·원래 PID/user namespace·고정
`/proc/1/exe`의 held regular FD/Root owner/mode/link/size/hash·boot를 검사한다. caller와 원래 PID1의
cgroup namespace FD를 CLOEXEC로 보유하고 Root owner와 `NS_GET_NSTYPE=CLONE_NEWCGROUP`를 검사한다.
원래 view와 다를 때만 실제 SYS_ADMIN을 요구하고 호출 스레드에만 cgroup `setns`를 적용한다.
mnt/pid/user/net view는 변경하지 않는다. 이미 같은 view이면 SYS_ADMIN 검사/`setns`가 필요 없다.

current는 동일 PID/TID·승인 policy·두 FD·원래 namespace·다른 view·manager/boot를 재검사한다.
fork/다른 thread/reentry/closed scope·교체된 FD·policy 변경은 거절한다. 자기 original FD로 복원하고
소유한 FD만 닫는다. target 손실이나 policy 변경을 original 복원에 전가하지 않는다. syscall 전에
복원을 arm하여 성공 직후 KeyboardInterrupt/SystemExit가 발생해도 원래 view를 복원한다.
진입/current의 중단 예외도 복원·FD 정리를 거친 typed 거절이다. 복원 자체가 실패하면 typed 거절로
종료하며 view가 복원됐다고 주장하지 않는다. 그 프로세스를 계속 서비스하거나 새 신원으로 채택하지 않는다.

이것은 신원 입력 준비이며 실행/allocation/fence 권위가 아니다. 기존 creator lease, original native/OS,
같은 source/current/중앙 심사와 signed first/restore custody는 계속 필수다. service/controller 신원과
worker 생성 **이전**에 view를 준비하고 worker 종료 **뒤**에 scope를 닫는다. 이전 signed identity/journal을
다른 view의 새 identity로 재작성하지 않는다. 기본 service에 자동 연결하거나 권한을 자동 승격하지 않았다.

## 실제 진단과 변경 범위

subject/cluster·system/product namespace UID·node UID/boot/Ready·helper UID/readOnly mount/access를
현재 환경과 대조했다. actual 제품은 image350, node 설치 payload는 `9b8e9c8`로 유지된다.
같은 system namespace/workstation1에 다음 임시 Pod 3개를 생성해 진단하고 known UID로만 정리했다.

| Pod | UID | 실제 권한·관측 |
|---|---|---|
| runtime-pilot-node-runtime-v0361 | 944df44c-5b91-41b2-b532-635b76a7c1d9 | SYS_CHROOT, PID1 exe/ns open EACCES |
| runtime-pilot-node-runtime-v0361-identity | 5bbe3cb3-959c-4ae3-a9ea-058a6ef4c456 | SYS_CHROOT+SYS_PTRACE, CapEff C0000/NNP1/seccomp2, AppArmor enforce에서 동일 EACCES |
| runtime-pilot-node-runtime-v0361-lsm | c9a63f23-d822-4108-b1ad-d41268b1bab9 | 같은 capability·Pod에만 AppArmor Unconfined, exe/ns 읽기 성공, private cgroup view의 `..`로 원래 PID1 typed 신원 거절 |

세 Pod는 hostPID=true/hostNetwork=false, cached350/Never pull, no token/readOnlyRootFS/
allowPrivilegeEscalation=false/seccomp RuntimeDefault, capability ALL drop 후 표의 권한만 추가했다.
readOnly `/host`와 RW `/var/lib/gpu-platform` 하위 hostPath 두 개를 사용했다. hostPID·RW parent·
SYS_PTRACE·Pod AppArmor 예외라는 실제 영향을 숨기지 않는다. ptrace/memory 읽기 호출은 하지 않았다.
daemon 시작 전 검사에서 모두 거절됐고 전용 root/state/log/receipt는 생성되지 않았다.

원래 PID1 executable SHA는 `b472aadf808bef87c0eb203056a77cb64bd268b71b756306013a53de68a94173`,
cgroup namespace는 `(4,4026531835)`다. 마지막 Pod 자체의 cgroup namespace는 `(4,4026534188)`이고
원래 PID1 unified cgroup 원문 SHA는 `d7fb0cf1969097ae2e5c8ee9c994f00d032dbf8862e2b3faa6cb4ed5499b69ae`다.
원문을 normalize하지 않았으며 self typed 신원 성공과 PID1 typed 거절을 구분한다.

새 primitive의 exact wheel module bytes를 기존 readOnly helper의 실제 node v359 wheel-only Python에서
메모리에 로딩하여 이미 원래 view인 경로를 확인했다. 실제 Root namespace FD/type ioctl·PID1 ELF/boot·
FD/current/close 검사는 성공했으나 `setns=0`, SYS_ADMIN 작업0이다. node package upgrade/fresh v361
전체 설치·cross-namespace entry 성공이나 node daemon 기동으로 표시하지 않는다.

## 새 권한 요청 차단과 보존

네 번째 `runtime-pilot-node-runtime-v0361-view`는 앞의 조합에 SYS_ADMIN을 추가해 원래 FD view를
진입·복원한 뒤 cap0/NNP1 자식의 전용 daemon Version만 확인할 계획이었다. server dry-run은
통과했지만 **실제 create tool이 자동 보안검토에서 거절되어 Kubernetes 생성 요청은 실행되지 않았다.**
이 Pod의 UID/actual namespace 진입/daemon 증거는 없다. hostPID+Unconfined+SYS_PTRACE+SYS_ADMIN+
hostPath 조합의 변경 권한을 명확히 승인할 필요가 있다는 판단이었다. 이는 노드 종료나 K8s API 권한
부족과 다르다. SYS_ADMIN은 광범위한 kernel/mount 조작 권한이므로 의도된 cgroup 한 종류보다 실제
권한 노출이 크다. 기존 privileged helper의 RW 전환/setns나 sandbox 우회로 대신 실행하지 않았다.
같은 범위의 승인은 반복하지 않지만 새 권한 조합의 차단을 임의로 승인됐다고 해석하지 않는다.

세 Pod와 차단된 이름의 현재 부재를 확인했다. 실제 설치44artifact SHA/mode/Root owner·prefix0700·
host Python/runc/CNI SHA·원래 PID1 peer를 다시 검사했다. 새 빈 Root0755 host staging 디렉터리
`runtime-pilot-stage-v0361`, `runtime-pilot-stage-v0361-identity`, `runtime-pilot-stage-v0361-lsm`는
보존했고 fourth `runtime-pilot-stage-v0361-view`는 없다. host 파일 변경0인 증분이 아니다.
ordinary RKE2/CNI/systemd unit·기존 helper·RBAC/Secret·DB/GPU 설정 변경0, source/key/custody 설치0,
Unknown/Credit/slot 해제0·보존35DB 시작/migrate0다. API/worker3/OIDC와 두 노드는 Ready다.
원본 capsule/부분·원문/설치·recoverable `/tmp/gp359.WHgUsZT7/preserved-uv-cache`를 삭제하지 않는다.

## 시험·검토와 다음 작업

최종 source pin/관련 시험/수집/static/offline wheel과 최초 실패는 연결된 검증 JSON에 기록한다.
처음 296 실행 중283 통과/13 TEST fixture 실패는 실제 dev UID1000에서 host namespace를 열려고 한
시험 코드 때문이었다. fixture의 Root monkeypatch는 권한이 아니다. original terminal 뒤 disposable
FD와 명시적 TEST namespace/type/Root double로 보정했다. 그 뒤296/296을 실제 재실행했고, 검토에서
중단 예외 복원 경로를 보정하여4개 시험을 추가한 최종 source를 다시 고정·재검증했다. 모든 원문은
보존하고 이전 소스의 통과를 최종 소스의 통과에 합산하지 않는다. 최종 source의 첫 재실행은 제한된
개발 sandbox에서 Unix socket bind가 EPERM으로 거절되어 peer175 중96통과/30실패/49오류였다.
제품/TEST 편집 없이 원래 socket fixture 실행 호스트에서 세 group을 다시 실행했다. 실행 환경 제한을
권위 조건 완화로 해결하지 않는다. local FD 시험은 실제 authority가 아니다.
private wrapper의 준비/substring 오류와 post-read assertion 실패도 성공 합계에서 제외한다. 마지막
post-read 오류는 wrapper가 내부 stage-absence 문자열을 교체하지 못한 문제이며 flattened read-only
inventory로 재검증했다. node artifact drift로 해석하거나 파일을 수정해서 통과시키지 않았다.

다음 필수 **P1-O3**은 허용된 실제 설치 경로의 original-view entry/복원과 전용 daemon 기동을 수용한 뒤,
같은 중앙 LWS member·concrete source/sole creator·canonical CNI·original native/OS·기존 signed
first/restore custody를 연결하는 것이다. full CPU·absolute deadline·단절/manager 복원·철회/경쟁/부하 →
실제 GPU allocation/fence/Open·같은 LWS 비영 중앙 정산/멀티노드·진척/ETA/중지/drain → 동일 offline
P2 공식 사용자 여정 → P3 실제 복구/RPO/RTO·고정 전체 RC다. 첫 팀 배포판은 미완료다.
