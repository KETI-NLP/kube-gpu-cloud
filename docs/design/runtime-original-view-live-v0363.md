# v0.363 — 실제 원래 cgroup view·설치기·전용 daemon 검증

2026-10-06 KST, 기준 `5551677`, DB schema062.
[검증](../evidence/runtime-original-view-live-v0363-2026-10-06.json).

## 이번 수용 범위

사용자가 hostPID·Pod-only AppArmor Unconfined·SYS_CHROOT/SYS_PTRACE/SYS_ADMIN·read-only host root·
RW platform-parent 조합을 명시 승인했다. 이전 exact-combination 차단은 해소됐다. 현재 cluster/namespace/
node UID·boot·설치 원문·권한을 재검사한 뒤 새 `runtime-pilot-node-runtime-v0363` Pod를 생성했다.
기존 privileged helper를 RW로 바꾸거나 그 helper에서 setns로 우회하지 않았다.

workstation1/system namespace 한정이다. ALL drop 후 위 세 capability만 추가하고 seccomp RuntimeDefault,
readOnlyRootFilesystem·no privilege escalation·hostNetwork 없음·service-account token 없음·GPU 요청 없음,
cached image Never pull을 유지했다. hostPath는 read-only host root와 RW platform-parent 두 개다.
SYS_ADMIN은 cgroup 진입보다 넓은 kernel/mount 권한이고, hostPID/Unconfined/SYS_PTRACE 및 RW hostPath의
영향도 실제 존재한다. 이번 호출은 cgroup-only setns이며 ptrace/process-memory 요청은 0이다.
일반 RKE2/containerd endpoint·CNI·systemd unit·RBAC·Secret·DB·GPU 설정은 변경하지 않았다.

## 실제 수행과 입력 출처

v360 실제 node 설치 prefix의 44artifact SHA/mode/Root owner와 독립 PID1 ELF/libsystemd·boot·namespace,
원래 Python/runc/CNI 해시를 실행 전에 재검사했다. root/state·새 log/receipt·staging은 원래 없었다.
actual 제품 image는 v350, node 설치 payload는 `9b8e9c8` 그대로다. v362 공식 agent wheel의
SHA `db1bbbef26dd91fc91fff5c556a0fc296cfe6dd7741f2936958cc93d413e59f5`를 확인하고 최신
`runtime_cgroup_view`/`runtime_sandbox_installation` 두 module의 exact bytes를 원래 node Python에
메모리로 로드했다. site-packages를 업그레이드한 것이 아니며 development bridge나 TEST 신원은 없다.

실제 `OriginalCgroupView`는 original PID1 cgroup namespace의 Root/type/current·독립 boot/ELF pin을
대조하고 한 invoking thread만 진입했다. mnt/pid/user/net namespace와 host cgroup hierarchy는 변경하지
않았다. 진입 중 실제 `OriginalSandboxInstaller.capture_original`로 원래 PID1/controller typed kernel
신원을 전후 읽었다. 같은 service/current-reader 입력 준비를 검증했지만 service 권위를 발급하지 않았다.

새 private root/state를 Root0700으로 만들고 변경 없는 original containerd/shim·fixed runtime config를
사용했다. controller의 CapEff는 00000000002c0000이고 자식 daemon은 E/P/I capability를 모두 내려
CapEff 0·NoNewPrivs 1로 기동했다. private Unix socket의 같은 SO_PEERCRED와 SO_PEERPIDFD77·held
kernel handle을 확인한 뒤 Version RPC `2.2.3+unknown`를 받았다. Task.Create/native allocation 요청은 0이다.
원래 child PID 2241341의 held pidfd로 SIGTERM하고 같은 original child의 terminal **exit 0**을 확인했다.
원래 로그 14,574bytes/SHA `db779ba96a8f74e9eb297af7c79050cc7ea22166732235e8eed675933b2e8e88`와
receipt를 보존했다. 전체 작업 종료 뒤 원래 invoking-thread cgroup view로 복원하고 held FD 두 개를 닫았다.
이는 syscall·kernel 입력·daemon 호환성의 실제 증거이지 source/native/absolute deadline/fence 권위가 아니다.

## 정리와 보존

Pod UID `ddb900c7-4f6e-4869-81f7-060d6d75cff2`만 조건부 정리했다. fresh name/namespace UID read-back에서
현재 부재를 확인했다. 이전 wrapper의 metadata 결과는 과거 이름만 검사하므로 새 Pod 부재의 근거로
사용하지 않고 별도 `cleanup-readback.json`을 남겼다. 최초 별도 read-back은 interpreter import 준비
오류로 시작 전에 실패했고 같은 fixture interpreter로 재실행해 통과했다. daemon 시험 실패가 아니다.

node prefix/44artifact·새 Root0700 root/state·Root0600 log/receipt·빈 Root0755 staging placeholder는 그대로
남겼다. 원래 PID1 peer·Python/runc/CNI SHA와 API/worker3/OIDC·두 node Ready를 다시 확인했다.
root/state가 이제 존재하므로 최초 설치/최초 daemon 절차를 재실행하거나 지워서 재기원하지 않는다.
기존 signed first/restore 정책 없이 새 key/journal/custody를 만들지 않는다. 보존35DB·Unknown/Credit/
호출 slot 변경0이며 API404/Pod 종료/daemon exit를 물리 GPU 반환으로 해석하지 않는다.

## 실제 시험 결과

제품/TEST 소스 변경0이다. 고정 source4에 대해 view33/capture16/installer23 = runtime72,
release92의 비중복5파일 **164 수집/164 실행/164 통과**, 실패/오류/skip0을 original terminal과 JUnit으로
확인했다. 전체386파일 **9,577은 수집만**, 전체 RC 미실행이다. static4/mypy2(import skip)·보호SQL/lock63/
원본11/동결45/native59/history·same fixture host own pytest/새 tmp PG/native 잔여0도 확인했다.
다른 작업의 pytest1은 관찰만 하고 건드리지 않았다. 전체 wheel/새 native pair/ARM 실제 실행은 재실행하지
않았으며 v362 공식 offline7wheel/31dependency/console27/584payload 결과는 이전 동일 소스 증거다.

private 원문은 `/tmp/gp363.yq0lOH3J` 및 실제 node prefix에 보존한다. 공개 JSON은 whitelist metadata/hash만
담고 raw kubeconfig/target/자격/image 참조를 넣지 않는다. /tmp는 휘발성이므로 배포 수용 전에 운영 보존
위치로 이관할 항목이다. 이전 capsule/설치 원문/staging과 recoverable uv-cache도 삭제하지 않는다.

## 다음 필수 티켓

P1-O3의 original-view/installer/daemon 입력 gate는 이번 실제 검증으로 통과했다. 다음은 같은 중앙 LWS
member·concrete source owner/sole creator·canonical CNI·original native/OS·기존 signed first/restore를
actual 전용 runtime에 연결하고 full CPU/absolute deadline/단절/전체 manager 복원/철회/경쟁/부하를
검증하는 것이다. 이어 실제 GPU allocation/fence/Open·같은 LWS 비영 중앙 정산/멀티노드·진척/ETA/
중지/drain → 동일 offline P2 공식 API/CLI/worker 사용자 여정 → P3 실제 복구/RPO/RTO·고정 전체 RC다.
기존 중앙 usage/release·원장·Credit과 current/CAS/멱등/불변 이력/원자 감사 경로를 재사용한다.
첫 팀 배포판 미완료이며 새 회계기/선택 기능·합성 권위로 이 실제 gate를 대체하지 않는다.
