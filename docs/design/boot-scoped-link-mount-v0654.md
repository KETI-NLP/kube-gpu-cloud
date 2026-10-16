# v0.654 — 새 boot의 전용 bpffs를 기존 승인 범위에 설치

기준 `2688eba` / schema062. [증거](../evidence/boot-scoped-link-mount-v0654-2026-10-16.json).
P1-O3/R2의 실제 pin 시험 전, 현재 전용 목적지가 없어진 원인을 확인하고 필수 설치 기반을 복구했다.
**실제 BPF pin·capture owner 상실 연속성·GPU 반환/정산·첫 배포판 완료는 아니다.**

## 실제 원인과 기존 승인

현재 Spark node/boot·cluster/system/product namespace UID·subject/helper UID·image·hostPID·RO host
root와 exec 권한을 재검사했다. 기존 `runtime-link-pins-v0415`는 원래 ext4 디렉터리 inode11010803만
남고 bpffs mount/private child는 없었다. 과거 boot의 mount receipt를 새 boot에 채택하지 않는다.
공유 `/sys/fs/bpf`는 별도 경로이며 private 전용 목적지를 대신하게 하거나 chmod하지 않는다.

[v412](runtime-link-mount-v0412.md)/[v415](runtime-link-mount-stdin-v0415.md)의 사용자 승인 범위는
동일 system namespace·Spark·hostPID/root/AppArmor Unconfined·SYS_CHROOT/SYS_PTRACE/SYS_ADMIN·
RO host root/RW exact platform-parent 아래 전용 mount다. 기존 read-only helper를 remount/쓰기
actor로 바꾸지 않고, 같은 조합의 별도 임시 installer를 사용했다. 새 CAP/RBAC/hostNetwork/SA token/
GPU 요청·host runtime/CNI 설정·DB 역할/데이터 변경은 없다. 이 mount 승인을 GPU 실행 권위로 쓰지 않는다.

## 구현·복구 계약

기존 stdlib-only `gpu_platform_agent.runtime_link_mount`의 opt-in v3 profile
`gpu-platform-runtime-link-mount/v3`를 추가했다. 입력/receipt shape와 v1/v2 경로·의미는 보존한다.
새 출력은 입력에서 임의 경로를 받지 않고, 검증된 실제 boot UUID의 hex로만 유도한다.

```text
/var/lib/gpu-platform/runtime-link-pins-boot-<원래 boot UUID hex>/original
```

`output_leaf(plan)`은 같은 boot에서 결정적이다. 매 실패마다 랜덤 새 이름을 택하지 않는다.
원래 plan digest·parent inode·PID1 birth/ELF·user/mount namespace·held pidfd·현재 effective capability·
실제 boot를 느린 I/O 전후 재검사한다. 동일 boot의 기존/부분 출력은 여전히 소비된 이름이며,
동일 인스턴스/새 프로세스 모두 재설치·재채택·제거하지 않는다. boot가 바뀌어야 다른 출력이지만
현재 OS boot 검사 없이는 그 새 이름을 사용할 수 없다. 과거 Unknown/누락 source를 소급 복구하지 않는다.

새 mount는 기존 승인 parent의 배타 생성한 디렉터리 FD에만 nosuid/nodev/noexec로 설치하고
host namespace에 남긴 뒤 actor namespace로 복귀한다. private child는 root0700이다.
`_mount_record`는 v1/v2 또는 정확한 v3 prefix+32 lowercase hex만 읽는다. 자기 point/leaf는
원래 plan에서 다시 유도해 대조하며, 임의 host 경로·shared bpffs·다른 boot receipt는 거절한다.
CLI/짧은 stdin transport·독립 module/input SHA와 no-overwrite 출력·readonly `check`를 재사용한다.
새 key/source/journal/accountant·BPF map/program/link/pin·GPU 연산/fact를 추가하지 않는다.

## 실제 효과와 원문/실패 보존

현재 boot `740756ad-e5bb-4547-8f43-85c3dba85604`에서 새 목적지 부재·원래 parent
device66306/inode11010780/root0755와 현재 생성/exec/UID 정리 권한을 확인했다.
same cached ARM toolkit v1.19.1/Never·root/hostPID/Unconfined/RuntimeDefault·ALL drop 후 기존 세
capability만 추가·RO host root/RW platform-parent·privileged/hostNetwork/token false로 server dry-run했다.
source는 ConfigMap/짧은 stdin에만 두고 host에 복사하지 않았다.

임시 Pod `31461b7a-b7fa-4d4c-be02-3c51b1d5579d`에서 공식 installer의 최초 install receiver는
**exit0**·stderr 없음이었다. mount ID6363/bpf device1048700/root inode1·private inode4965892/root0700
완전 receipt와 독립 module/input SHA를 보존했다. 새 프로세스 `check`도 같은 receipt로 exit0이었다.
원래 Pod/ConfigMap UID precondition으로만 정리했고, 이후 기존 RO helper에서 PID1 host namespace의
같은 mount/private inode·FS magic을 검증했다. 과거 v415 ext4 inode/무mount/child 부재도 유지됐다.
임시 자원 API 부재는 GPU 반환이나 실행 프로세스 사망의 증거로 사용하지 않는다.

임시 검증 wrapper 결함도 분리해 기록한다. 첫 deploy는 독립 dry-run 로그를 O_EXCL로 다시
저장하려다 **CREATE/의도 이전** 종료했다. 원래 로그를 보존하고 별도 현재 dry-run 파일명을 썼으며,
정확한 새 Pod/ConfigMap 부재와 의도 부재를 확인한 뒤 최초 CREATE만 했다. 다음 deploy와 install은
내부 작업/내부 현재성 검사·완전 출력 저장 뒤 wrapper의 `exec` 전역 변수 `p`가 덮여 outer 후속
검사에서 AttributeError였다. **CREATE/mount 재전송은 하지 않았다.** wrapper binding을 별도 이름에
고정한 새 readonly check와 현재 권한 검사로 대조했다. 제품 검사를 완화하거나 성공 mount를 실패로
지우지 않았고, 위 오류를 새 GPU/원문 수용 성공으로 합산하지 않는다.

실제 영향은 새 전용 host directory2/bpffs1·임시 Pod1/ConfigMap1의 생성/원래 UID 정리다.
mount/receipt·과거 출력은 보존한다. BPF pin/program/link/관측 daemon·GPU 등록/계산/reset·다른
client 종료·제품 image rollout·운영 DB 접속·35DB·Unknown180/oldGap·Credit 변경0이다.
마지막 실제 수용 제품 source `b401f05`/image0.616과 이번 standalone module 검증은 구분한다.

## 시험·검토와 다음 필수 작업

안정화 source1627·관련6파일 **181 수집/181 실행/181 통과·신규23**·경고2/실패·오류·skip0이다.
JUnit42.097초·collection/JUnit exact·전후 SHA 일치·이전1624 source SHA 불변이다. v1/v2 보존,
타 boot·입력/point 변조·32경쟁·부분/응답 유실/인스턴스 재생성 뒤 재시도·receipt 신원/권위 변조·mountinfo
경계와 기존 pin/builder/host 입력을 검증했다. syscall/mount/BPF 양성은 LOCAL TEST이며 실제 설치
결과와 합산하지 않는다. 예비91pass·초기 Ruff B023(TEST lambda binding) 보정은 별도다.
전체 프로젝트 수집/실행0·새 /tmp fixture만·SQL001..062/uv.lock/원본11/동결·원래 signed raw 보존이다.
설계 링크/원본 hash·OpenAPI·CRI proto·Ruff/format·diff·보호 경로 불변의 정적 검사7개도 통과했다.

다음 **P1-O3/R2**는 이 **원래 새 boot receipt**를 기존 pin port/builder에 공급하고, 알려진 원래
객체/명시적 관측 종료의 정리 경계와 실제 pin→FD owner 상실→**그 뒤 새 자기 RM/빈 UVM 생성·종료**
양성 대조를 수용하는 것이다. 같은 boot의 mount 설치를 반복하거나 pin 존재/누락0/count 정체만으로
연속성을 선언하지 않는다. 이어 같은 실제 user GPU/S1/raw/archive/headACK/current·shared/export/
deferred/DMA·독립 end/fence/완전 host FD-VMA→기존 중앙 비영 정산·다중노드 학습/추론·진척/ETA·
중지/drain→같은 설치 P2 공식 사용자 여정/복구→P3 운영/장애·복구/RC·고정 source 전체 회귀다.
첫 배포판은 미완료이며 선택 기능·추가 OS 교체로 범위를 늘리지 않는다.
