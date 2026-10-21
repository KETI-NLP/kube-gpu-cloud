# v0.443 — original pidfd·cgroup kernel 종료와 기존 Close 재사용

2026-10-22 후속: [원래 cgroup FD의 삭제 판독](original-cgroup-deleted-end.md)에서 현재 pilot의
nlink2/커널 삭제 표시와 실제 Empty→Retired·경로/FD 교체 거절을 검증했다. 아래443의 nlink0 전용
구현과 실제 kernel 미수용 설명은 이력이다. 새로운 GPU 물리/source-S1/정산 수용을 뜻하지 않는다.

기준 `e1f737061dfec53d7716838e7b771e8a586caf8e`/개발443/schema062.
[status](status.md)/[검증](../evidence/runtime-gpu-allocation-retired-v0443-2026-10-08.json).
actual 제품435·AMD capsule436은 직전 확인 이력이다. 이번 actual 연결/배포/host 변경은 없다.

## 해결한 필수 종료 경로

v442 정상 Close는 live original anchor를 요구한다. 기존 timer/RuntimeMaxSec가 anchor를 중지한 뒤에는 그 경로를 쓰지 않는다.
명시적 `allocation-close-retired`는 같은 살아 있는 original creator가 **처음부터 보유한 kernel handles**로 종료를 검증한다.
live 검사 실패에서 자동 fallback하지 않으며 새 caller PID/경로/종료 시각·성공 boolean을 받지 않는다.
기존 current 권한/ownership·boot·GPU claim·root/parent/BPF link/policy는 그대로 확인한다.
owner/handle이 유실된 뒤의 재발견/adoption은 구현하지 않았다. 이 상태는 원래 signed raw 및 독립 recovery의 별도 대상이다.

## 커널 양성 증거와 누락의 차이

`runtime_kernel_end.pidfd_exit`는 정확한 typed KernelProcessHandle의 retained fd identity·원래 snapshot·실제 boot를 검사한다.
같은 pidfd의 POLLIN을 두 번 확인한다. POLLHUP만/ERR/NVAL·다른 inode·재사용 FD·closed/fork owner는 거절한다.
kernel fdinfo의 Pid는 원래 PID 또는 reaped 뒤 -1만 허용한다. `/proc/<PID>` 부재를 근거로 새 pidfd를 열지 않는다.
원래 pidfd가 kernel process object를 보유하므로 PID 재사용이나 새 MainPID 발견을 종료 증거로 쓰지 않는다.

`cgroup_end`는 같은 typed CgroupHandle·policy와 실제 cgroup2 fstatfs/원래 inode/owner/mode를 전후 확인한다.
held kernfs inode의 link count0은 **원래 inode unlink라는 양성 kernel 상태**다. 단순 경로 FileNotFound와 다르다.
원래 inode가 남아 있으면 exact current path/inode를 유지하며 `cgroup.events populated 0`으로 descendant를 포함한 empty 상태를 확인한다.
Unknown/중복/잘린 events·populated1·FD/inode/path 교체·검사 중 link count 변경은 거절한다. 새 OS unlink/stop/signal은 실행하지 않는다.
실제 pilot kernel에서 retired FD의 cgroup2 readback이 지원되는지는 아직 수용하지 않았다. ENODEV/권한 거절이면 성공 fallback 없이 닫는다.

`inspect_retired_end`는 native installer의 **보존된 signed original deadline anchor/kernel snapshot**과 typed custody를 대조한다.
root/parent/link/host init/creator/boot를 확인하고 같은 original anchor pidfd 종료와 member end를 census 전후 대조한다.
Empty member라면 기존 device-deny 성공·정확한 deny tag/owner/plan/inode·현재 effective root/deny BPF까지 요구한다.
Retired inode라면 사라진 unit/새 MainPID/member program을 다시 찾지 않는다. 원래 root gate와 claim은 계속 보유한다.
whole original host의 bounded task/thread cgroup/FD census에는 이제 anchor도 member/subtree에 남을 수 없다.
보호된 character-device FD·읽기 실패·task birth/cgroup race는 거절하고 root monitor whitelist는 없다.
결과의 digest/count는 driver context/DMA 반환이나 물리 witness가 아니다.

## 기존 journal·회계·권한 경로

issuer는 정상/retired Close 모두 같은 `_close` engine과 원래 creator→journal lock 순서를 사용한다.
두 native readback과 각각 이후 current 권한을 재확인하며 Open/resources/started_at·GPU claim을 보존한다.
종료 시각은 최종 현재 검증 시각이며 추정된 과거 exit 또는 deadline으로 소급하지 않는다.
미확정 operation은 계속 거절하고 native 실행이 있었다면 기존 kill/delete 성공 조건을 유지한다.
Retired 경로는 이미 중지된 anchor나 removed inode에 새 device-deny/stop을 강제하지 않는다. 기존 실패/Unknown 결과를 수정하지 않는다.
새 `runtime-gpu-allocation-retired/v1` payload는 full original anchor·positive pidfd end/member state를 Open/invocation/hash에 묶는다.
codec만으로 kernel 출처를 수용하지 않는다. legacy journal의 claim parsing과 달리 native reader는 실제 signed original capture를 필수로 대조한다.
기존 journal에 native capture가 있으면 replay도 같은 full snapshot을 요구한다. 이전 v1 Close raw/codec/체인은 유지한다.

같은 GPUAllocationClose→AllocationSnapshot→outbox/head/ACK engine을 재사용한다. committed raw는 재관측/새 native effect 없이 복구한다.
Closed가 존재하면 current allocation bit를 명시 false로 유지하며 새 allocate/observe/reopen으로 regrant하지 않는다.
명시 mTLS operation의 현재 peer 권한·exact 세 필드 요청을 요구하며 raw/PID/경로/권위 flag 주입은 거절한다.
기존 중앙 usage/release·3 meter·원장/Credit·CAS/멱등·불변 history/원자 감사를 그대로 쓴다.
claim/Unknown 예약·Credit·호출 slot을 해제하지 않는다. 새 SQL/schema/키/source/회계기나 physical-release/fence positive bit는 없다.

## 실제 로컬 시험과 합성/actual 경계

신규68: kernel end28·retired issuer/codec/native reader40이다.
kernel end 중 fresh local child13의 actual pidfd를 사용한다. live 거절·직접 pipe exit/reap·같은 FD 재확인·owner/FD/boot/mask 손실을 시험한다.
개발 호스트의 기존 process를 중지하거나 host cgroup을 unlink하지 않았다. 실제 GPU/클러스터 종료 시험으로 표시하지 않는다.
cgroup/root/BPF/GPU/anchor/proc 양성은 명시 TEST ports다. native root·deny·현재 원문을 default-positive 운영 callback으로 바꾸지 않는다.
32 competing closes, journal/snapshot/outbox 전후 응답 유실, metadata restart/revoked 뒤 committed raw replay,
두 slow read 뒤 권한 상실, original snapshot/hash/inode/boot/target/exit 변조, peer 거절·extra field, Empty deny/race를 시험한다.
예비62와 추가6은 최종 결과에 합산하지 않는다.
고정1,336·관련19파일 source/새 offline7제품31의존성 prefix 각각 **693 수집/실행/통과**다.
원래4 Popen씩 terminal·552.003/509.208초·fail/error/skip0·신규68은693에 포함한다.
raw ID690 동일·기존 import-time UUID3만 명시 정규화 후693 동일하며 원래 차이를 보존한다.
전체469파일 **12,354는 수집만**이며 최종 전체 회귀 실행0이다. TEST dependency bridge와 공식 same-install P2 여정은 구분한다.
Ruff/format1,172/mypy567·SQL/lock63·원본11/동결45/native62/history·직전442 private75를 대조했다.
actual cluster/host/resource/credential/DB 연결·변경0·보존35DB 접촉0·Unknown/Credit/quota/slot 변경0이다.

## 다음 필수 개발·시험

P1-O3의 original whole-owner/retained custody 종료 recovery와 독립 launch-fence/deadline/physical-release fact producer를 연결한다.
이미 구현한 same creator의 retained pidfd deadline 종료를 반복하지 않는다. 유실된 원래 kernel handle의 재생성/부재를 positive로 삼지 않는다.
이어서 최신 제품/node를 기존 공유 release/CAS/공식 설치로 배포하고 현재 UID·권한·영향을 재확인한다.
same 적격 LWS/GPU·모든 allocation 반환·기존 중앙 비영 정산·멀티노드 학습/추론·진척/ETA·중지/drain을 실제 수용한다.
그 다음 same P2 offline 분리 DB/migrate→owner bootstrap→check/API·CLI·worker→P3 복구/RPO/RTO/RC·최종 전체 회귀다.
첫 배포판 미완료·동일 승인 host 조합 재질문/NET 권한 확대·SQL/timeout·새 tenant/project 우회는 없다.
