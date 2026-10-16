# v0.695 — 원래 live anchor/member 종료 경쟁 보강

기준 `580d69b` / DB schema062. 개발 소스만 변경했으며 실제 제품의 마지막 수용은 source `75d4796` / image690 / v694다. [LOCAL 증거](../evidence/original-anchor-member-end-v0695-2026-10-17.json). 첫 팀 배포판은 미완료다.

## 발견과 경계

`runtime_gpu_allocation_end.census`는 전체 `/proc` PID 목록을 먼저 얻은 뒤 task/FD/VMA를 순회한다. 초기 목록 뒤 member parent가 자식을 만들고 사라지면, 사라진 parent의 조회는 건너뛰고 새 자식은 초기 목록에 없어 anchor만 보이는 TEST를 재현했다. 이것이 실제 pilot 물리 반환 실패를 입증한다는 주장은 하지 않는다. 기존 concrete live-end가 별도 member-population 거절을 건너뛰는 회귀는 보정 전1통과/1실패로 확인했다.

[Linux cgroup2 문서](https://docs.kernel.org/admin-guide/cgroup-v2.html)는 PID/TID 목록이 정렬·원자 스냅샷이 아니며 fork의 cgroup 상속과 `cgroup.events`의 재귀 populated 의미를 설명한다. 따라서 호스트 전체 PID 목록의 정지를 요구하지 않고 원래 대상 member subtree의 양성 종료 조건을 보완한다.

## 계약·구현

새 read-only `anchor_only`는 원래 `CgroupHandle`/`KernelProcessHandle`의 owner PID·policy/inode·현재 anchor 신원을 확인한다. 원래 FD 아래 `cgroup.procs`와 `cgroup.threads`에 같은 anchor PID 하나만 있어야 한다. 직접 자식의 기존 CgroupIdentity(root-owned/cgroup2) 조건과 FD/inode를 고정하고 각각 `populated=0`을 읽어 그 하위 전체에 live task가 없음을 확인한다. 자식 신원/목록과 root member 목록을 다시 읽고 전체 snapshot을 두 번 대조한다. 상한·권한/신원/목록 손실·symlink·교체·중복/포화/잘린 읽기·새 thread/child·PID 재사용/owner 상실은 거절한다. 자동 재시도나 새 PID/경로 재채택은 없다.

기존 `OriginalGPUKernelCustody.inspect_end.current()`가 이 검사를 기존 host FD/VMA census 앞뒤에서 수행한다. root/member device deny·원래 claim/현재 권한·deadline·anchor custody는 계속 별도로 필요하다. helper 성공은 None일 뿐 새 종료/fence/반환 fact나 실행 권한을 만들지 않는다. 기존 기록 shape·S1/SQL/API·중앙 usage/release/원장/Credit·CAS/멱등성/불변 이력/원자 감사·release timestamp는 변경하지 않는다.

live anchor가 없어졌을 때 이 경로를 성공시키지 않는다. 별도 retired end는 기존 positive pidfd exit와 원래 kernfs unlink/재귀 empty 검사로 유지한다. 생성/살아 있는 anchor 검사 때문에 적격 retired 복구를 막지 않는다. 무관한 호스트 PID 변화·무관한 cgroup 목록의 동결도 요구하지 않으며 freeze/kill/cgroup 쓰기0이다.

## driver 조건·실제 증거와 구분

[NVIDIA 공식 최신 헤더](https://raw.githubusercontent.com/NVIDIA/go-nvml/main/pkg/nvml/nvml.h)의 ALL=3은 compute/graphics/MPS 외 유형도 포함한다. [기존 실제 Spark580 기록](spark-new-boot-acceptance-v0636.md)의 mode3 InvalidArgument를 이번에 재실행하거나 해결했다고 표시하지 않는다. 부분 목록 합치기·RM USER-only·V5 typed counter/사슬로 기존 전체 inventory 요구를 대신하지 않는다. physical fact issuer의 ALL/current/end/fence와 전체 FD/VMA 조건은 그대로다.

구현 시험은 개발 호스트의 LOCAL/TEST 검사다. 새 실제 cgroup/GPU·설치/재배포·observer/source/key/epoch·운영DB/35DB 접근0이다. 사용자 firmware 결과에 대한 별도 읽기 전용 SSH/Kubernetes 상태 확인에서는 원래 Spark UID/boot·kernel7.0.0-1019-nvidia·GB10/driver580.178.04·RKE2 active·노드Ready와 빈 dpkg audit를 확인했다. 이는 새 end/fence/GPU 시험이나 runtime690 사용자 여정의 재수용이 아니다. v694의 자기16KiB 실제 V5 관측/115pin 정리와 사용자 API/Unknown180 확인은 과거 증거로만 보존하며 보정된 end/fence의 actual 수용으로 소급하지 않는다. 실제 사용자 GPU 정산·지원 다중노드·P2 전체/P3/RC는 남아 있다.

## 시험과 보존

보정 전 재현2개는1통과/1실패다. 새 TEST 디렉터리의 기본 group-write mode 때문에 예비114개에서64통과/fixture 오류50이었고, 보호 검사를 유지한 채 fixture만 explicit0700으로 보정했다. 그 뒤 좁은114개는 통과했다. 두 추가 FD/retired negative 시험과 최종 고정 source로 관련13파일 **527 수집/527 실행/527 통과·신규56**을 별도로 검증했으며 이전 실행을 합산하지 않는다.

새52개는 실제 로컬 directory FD I/O에 명시적 TEST cgroup2/superblock/owner/process 포트를 사용한다. 현재 신원 손실·before/after census 경쟁·late fork/exit·member/thread/자식 population·symlink/읽기 한계·원래 FD 닫힘·빈 자식 positive·global PID 안정성 비의존·실패 후 cached 성공 거절·보유 FD 정리를 포함한다. 기존 child pidfd/retired end/driver/physical/fence/source 회귀도 실행했으나 실제 GPU/fence 권위는 아니다.

최종 source1698 전후 SHA 일치·기존1697 중1694 불변·변경3/새TEST1이다. 전체 프로젝트 수집/실행0이며 RC 고정 후 전수는 남는다. SQL001..062/uv.lock/원본11/동결45·native/signed raw/dump·v694 원문/oldGap/Unknown은 보존한다.

다음 **P1-O3/R2:** 지원 driver 전체 inventory·독립 end/fence/host FD-VMA의 적격 경로를 검증하고, 보정 묶음이 고정된 뒤 공식 offline 설치물/같은 실제 사용자 GPU·S1/raw/archive/headACK/current→기존 중앙 비영 usage/원장/Credit을 수용한다. ALL 미지원·RM USER-only 거절을 부분 관측으로 우회하지 않는다. 이어 지원 다중노드/진척·ETA/중지·drain→같은P2 공식 여정/복구→P3 장애/backup·restore/RPO·RTO/runbook/RC·고정 source 전수다. 완료한 OS/V5 설치/owner 상실 반복·중복 회계기·oldGap/Unknown 소급 해제0이다.
