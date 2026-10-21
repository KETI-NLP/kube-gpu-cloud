# P1-O3/R2-A — 원래 cgroup FD의 삭제 판독과 실제 종료 구성요소

2026-10-22 / 기준 `ae45347` / 개발 v0.829 후속 / schema062.
[현재 상태](status.md) · [검증](../evidence/original-cgroup-deleted-end-2026-10-22.json) · [기존 종료 계약](runtime-gpu-allocation-retired-v0443.md).

## 실제로 확인한 결함과 최소 변경

기존 `runtime_kernel_end.cgroup_end`는 held cgroup2 inode의 `nlink=0`만 Retired로 해석했다.
첫 실제 qualification은 live anchor·live pidfd/ populated 거절·원래 자식 exit0·같은 pidfd 양성 종료·
Empty까지 진행했지만 `original-unlink` 단계에서 AssertionError로 중단됐다. 이 harness는
제품 reader 호출 전에도 nlink0을 단언했으며, 첫 실패의 정확한 scalar는 보존하지 못했다.
그 결과를 실제 제품 함수가 반환한 특정 오류로 소급하지 않는다.

별도 자기 빈 cgroup 진단에서는 unlink 전후 nlink가2이고 동일 inode/owner/mode 및 cgroup2
fstatfs가 유지됨을 확인했다. 같은 FD의 커널 magiclink에는 원래 절대 경로 뒤의 정확한
` (deleted)` 표시가 있었다. 상대 `cgroup.events` open의 ENOENT는 보조 관측일 뿐 양성 종료 근거가 아니다.

[Linux7.0 kernfs inode 구현](https://github.com/torvalds/linux/blob/v7.0/fs/kernfs/inode.c)은 디렉터리 nlink를
subdirs+2로 갱신한다. [d_path 구현](https://github.com/torvalds/linux/blob/v7.0/fs/d_path.c)은
held dentry의 `d_unlinked` 상태에 삭제 표시를 붙인다. 공개 source는 이 판독의 근거이며,
현재 배포 커널 전체·GPU 자원 반환의 검증으로 쓰지 않는다.

생산 함수 한 개를 보정했다. 기존 nlink0 양성 경로는 그대로 보존한다. nlink가 남은 경우에도
**처음부터 보유한 FD의 cgroup2/inode/owner/mode와 정확한 원래 경로의 커널 삭제 표시**를
전후 대조할 때만 같은 Retired를 반환한다. `/proc/self/fd/<held-fd>`만 읽으며 pathname 부재/
unit404/ENOENT/새 MainPID를 채택하지 않는다. live 경로는 정확한 magiclink·기존 current path/
`cgroup.events populated0`를 계속 요구한다. 표시 전후 변동·외부/유사/도달 불가 경로·FD/원래 policy
변경은 거절한다. 파일명이 문자 그대로 `(deleted)`로 끝나도 삭제 표시로 오인하지 않는다.

기존 Retired/Empty 결과·원래 issuer/Close/journal·현재 권한/CAS·중앙 usage/release·원장/Credit은
바뀌지 않는다. 원래 handle을 유실한 후 다시 찾거나 live 검사 실패에서 자동 fallback하지 않는다.
함수 자체는 cgroup 생성·unlink·signal·재시도·GPU/장치 조작을 하지 않는다.

## 실제 구성요소 수용 범위

기존 승인 Spark GB10/580.178.04·kernel7.0.0-1019의 현재 UID/boot/helper/subject/권한을 확인했다.
기존 pod 부모 아래 자기 cgroup 경로 하나의 두 순차 inode·자식 한 개만 사용했다.
기존 승인 상한 memory.max2GiB/pids.max64·UID/GID65532·cap5종0·NoNewPrivs1이며 장치 접근은 없다.
부모는 처음부터 typed CgroupHandle과 KernelProcessHandle을 보유했다.

| 원래 관측 | 실제 확인 결과 |
| --- | --- |
| 자식 live | anchor_only 성공, pidfd_exit·populated cgroup 종료는 거절 |
| pipe 요청 뒤 원래 자식 exit0/reap | 같은 원래 pidfd 양성 종료, 같은 cgroup Empty |
| 자기 경로 unlink | nlink2와 정확한 held-FD 삭제 표시, 원래 cgroup Retired |
| 같은 경로 새 inode 생성 | old live inspect 거절, 원래 FD는 Retired, 새 FD는 Empty |
| 자기 FD 번호를 다른 자기 객체로 교체 | cgroup FD·pidfd 모두 거절, 보유 duplicate로 같은 원래 객체만 복원 |

이후 자기 자식/FD/cgroup·기존 부모 controls/siblings를 정리·원복하고 host23/제품 Deployment4/
Secret의 원래 UID·전체/비-release 해시를 다시 대조했다. 모듈4개는 메모리에서만 사용했으며
제품 image829/host 파일·권한·서비스·RBAC·hook/BPF·GPU/장치·DB35/Unknown/Credit/slot을 바꾸지 않았다.

첫 실제 controller는 exit1이다. 그 private harness가 마지막 단언 전에 써 둔 terminal JSON의0은
신뢰하지 않고, 원래 tool의 exit1·부분 결과와 정리 기록을 보존했다. 보정된 실제 원래 process exit0과
결과/사후 보존을 별도로 대조한다. 이 구성요소 시험을 실제 사용자 LWS의 원래 claim/source/S1/
device deny·독립 GPU end/fence·물리 반환·정산으로 승격하지 않는다.

## 최종 로컬 회귀와 보존

고정 source2101의 **관련7파일253 수집·실행·통과(신규23/기존230)·759 phase·실패/오류/skip0·
경고2·원래 pytest/driver exit0·정적4/exit0**다. 새 표시 경로의 외부/유사/도달 불가/문자 suffix·
읽기 실패·전후 drift·owner/group/original/policy/FD 변경과 legacy nlink0을 검사했다.
기존 kernel-end/anchor-only·retired Close/응답 유실·재시작/권한 상실·fence/physical 및 기존 API의
fact 수용과 정산 비발생을 함께 확인했다. cgroup/BPF/driver의 LOCAL TEST port와 실제 GPU를
혼동하지 않는다. PostgreSQL은 새 `/tmp` fixture만 사용하고 종료 뒤 새 pidfile0을 대조했다.
전체 프로젝트 수집/실행은0이며 이전429·수정 전1실패·실제 구성요소 결과를 합산하지 않는다.

생산1/기존TEST1/신규TEST1 외 기존2098 source·SQL001..062/uv.lock/원본11/동결45와 이전106+91
leaf hash는 동일하다. 최종 감사는 로컬/첫 실패/진단124자료·보정 실제67자료이며 SHA는
`f544170e082ea1d0d79de6ff36e435a186ea8672a235879129cefaa2b6403059`다.
소스 manifest SHA는 `dc3a0352bc6dad529ffc9a4d53015fa8b13be3b3add3531e12fb8113fcf0a3dd`이다.
첫 controller의 조기 terminal JSON0과 실제 exit1을 분리했고, 보정 실제 tool exit0/결과/사후 보존을
대조했다. 자기 임시 cgroup 효과와 기존 host/제품 변경0을 구분한다.

## 다음 필수 개발·시험

원래 cgroup2 FD의 Empty/Retired 지원 여부를 다시 미확인 티켓으로 반복하지 않는다.
완료한 host FD/VMA·kernel 종료 구성요소를 원래 Root/descriptor·위임/지연 수명과 독립
driver/end/fence 및 original claim/current에 결속해야 한다. 관측만으로 물리 authority를 만들지 않는다.
적격한 원래 실행의 공식 Begin/Ready/Create cut/Start current/retain/relay→실제 source-S1/
내구 Raw/archive/headACK·유실/재전송/재시작→같은 사용자 GPU/LWS 비영 중앙 정산·지원 실제
다중노드/진척·ETA/중지/drain→동일P2 공식 사용자/복구→고정P3/RC·RPO/RTO·최종 안정 source 전수다.
완료 ALL/OS/kernel/capture/공급 반복·같은 승인 재요청·새 source/project/tenant/SQL/timeout의
과거 Unknown 우회0이다. **첫 배포판 미완료**다.
