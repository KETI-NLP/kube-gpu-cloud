# 일반 host의 원래 metadata 핸들 연결·zombie 관측과 권한 분리

2026-11-03 KST · 기반 `cd3aca33` · v0.829 후속 / schema066.
실제 관측은11-02 KST, 최종 회귀·기록은11-03 KST다.
[직전 실제 잔여](task-file-infrastructure.md) · [검증](../evidence/host-task-census-2026-11-03.json).

## 구현과 경계

`runtime_host_task_handle.py`의 `HostTaskHandle`은 전체 inventory에 이미 열거된 PID의
birth/cgroup을 하나의 보유 pidfd에 묶는 **metadata-only** 핸들이다.
fdinfo의 PID·원래 FD identity/CLOEXEC·boot·PID namespace·생성 process·birth/cgroup/state를
반복 대조한다. PID/name 재탐색·재개방/adoption·device FD 추출·executable/role 신뢰나
회계·grant 기능은 없다. `KernelProcessHandle`의 하위 클래스가 아니며 기존 creator/
인프라/커널 custody의 exact-type 권한 검사에 사용할 수 없다.

`host_process_descriptors`가 이 핸들의 생성과 정리를 소유한다. admission/pre-grant의
모든 일반 host 프로세스가 기존 task/file 커널 cut을 사용하고 PID별 한 번 수집한 결과를
그 TID들이 재사용한다. 이미 보유한 명시 인프라3개는 원래 핸들을 그대로 사용한다.
GPU 허용은 여전히 원래 creator/daemon·정확한 member cgroup·명시 인프라 심사로만 결정한다.
root/RKE2를 새 허용 목록에 넣지 않았다. 기존 FD reader export는 진단 호환용이며
production admission에서 커널 관측 실패 뒤 fallback으로 사용하지 않는다.

보호 metadata 두 cut·공유/비공유/양성 빈 table·task ns-birth·현재 cgroup·전체 task 집합/
VMA·최종 인프라 권한과1,048,576 상한을 유지한다. observer/end/retirement의 strict 반환
경로와 중앙 usage/release·원장/Credit·CAS/불변 감사는 변경하지 않았다.

## zombie를 관측하는 것과 실행 권한은 다르다

초기 실제 전체 sweep은 보유 pidfd가 종료 readiness를 보고하는 지점에서 거절했다.
이 기록만으로 당시 대상이 zombie였는지 이미 reap됐는지, 모든 실패 원인이 같은지는
확정하지 않는다. 다만 metadata 관측에도 무조건 alive 조건을 요구하는 결함을 분리했다.

새 핸들은 **생성 때부터 직접 관측한 Z 상태**만 고정한다. 해당 pidfd의 정확한 POLLIN·
여전히 같은 PID인 fdinfo·원래 birth/cgroup/Z 상태가 앞뒤로 일치해야 한다.
HUP/reap·PID 교체·live→zombie 전환·원문 누락은 거절한다. zombie라고 FD가 비었다고
반환하지 않고 기존 네 커널 stream과 필요한 strict 양성 빈 table 검사를 끝까지 수행한다.
실행 권한용 원래 process 핸들은 계속 종료를 거절한다.

Linux pidfd는 종료 후 zombie에도 대응할 수 있으며 readiness와 reap은 구분된다.
[Linux pidfd 설명](https://man7.org/linux/man-pages/man2/pidfd_open.2.html),
[커널 종료 구현](https://raw.githubusercontent.com/torvalds/linux/v6.8/kernel/exit.c).
이 구분은 프로세스 관측 계약일 뿐 GPU backing·queued work·fence/물리 반환을 증명하지 않는다.

공개 BTF의 반복 parse 비용은 최대2개의 **전체 원문 bytes를 key로 하는 불변 ABI decode**만
캐시해 줄였다. 새 관측마다 실제 BTF read/SHA와 program/link/current를 다시 대조한다.
캐시에 권한·관측 양성·FD/프로세스·회계 상태는 없고 원문이 달라지면 별도 decode한다.
최대 raw2×64MiB이며 실제 BTF 원문은 그보다 작다. 새 권위 캐시가 아니다.

## 최종 소스 실제 검증

기존 개발 W1/Spark boot/helper UID·계정/exec 권한을 전후 확인하고 제품5모듈을 자기
메모리에서 실행했다. 기존 root helper/host 관측/BPF 승인과 비교해 순차 최대1,024 process,
65,536 task·FD/VMA 각1M·동시 program2/link2/iterator1·프로세스 사이90초 한도를 기록했다.
이 한도는 syscall 자체의 hard deadline이나 물리 효과 권한을 뜻하지 않는다.
file callback의 일시 참조 보유를 포함하지만 GPU 호출/FD복제·서비스/host파일·노드/RBAC/DB
변경은 없다. 새 전체 설치/source 회전/중앙 rollout도0이다.

두 노드의 자기 CPU 자식1개씩을 정상 종료하되 아직 reap하지 않은 원래 zombie로 유지해
실제 task/file cut·양성 빈 table·자기 FD 복구/원래 child.wait exit0을 수용했다.
자기 CPU의 빈 FD 결과를 물리 권위로 올리지 않는다.

Spark의 새 전체 metadata sweep은 **554 process/2,873 task·FD alias69,795/VMA alias114,802**와
마지막 inventory 일치를 완료했다. 보호 metadata alias1,000개도 관측했으나 허용 심사를
수행한 것이 아니며 GPU 사용 가능/반환을 의미하지 않는다.
W1은 **516 process/2,893 task·FD alias93,961/VMA alias103,216**을 검사한 뒤 다음 대상의
`pidfd_open`에서 거절했다. 정확 errno/대상은 이 닫힌 기록에 없으므로 종료/권한 부족/
물리 상태로 단정하지 않는다. 불완전 sweep은 수용하지 않았으며 자기 FD를 전부 정리했다.

최종 소스의 두 zombie·두 host sweep은 순차 program/link2,144·iterator4,288·최대 동시2·
map/pin/상시 hook0이다. 이전 소스의 RKE2 단독49 TID 관측과 두 부분 sweep 거절은
별도 실패/수용 원문으로 보존하며 최종 소스 수용으로 합산하지 않는다.
**원래 owner/lease의 실제 admission·native 인계·GPU/LWS/독립 반환/비영 정산 수용은0**이다.

## 로컬 시험과 보존

최종 관련24전체파일 **1,259수집/1,259실행/1,259통과·신규32**다.
동일 소스 core23파일1,223(374.68초)+중복 없는 strict 반환1파일36(0.55초)·제품 TEST1,251/
운영자 진단8이며 별도 collect도1,223+36/실행0·동일 JUnit ID다.
신규32와 기존에 있던 추가 범위68(membership32/strict 반환36)을 구분한다.
runner의 이전 관련 ID 차집합100은 신규 구현 시험 수가 아니며 원문 그대로 보존했다.
실패/오류/skip/중복/잔여PG0·경고4회/2종·관련35 SHA·Ruff check/format11/mypy5·audit51이다.

초기 선택29실패/341통과는 제거된 legacy 진단 alias와 로컬 namespace TEST 포트를 보정해
해결했다. mypy의 nullable FD annotation3도 고쳤다. 중간1,220/선택373 및 이전1,159는
최종에 합산하지 않는다. 일반 사용자/새 `/tmp` fixture만 사용했으며 보존35DB 접근0이다.
로컬 자기 CPU pidfd 시험의 root/PID namespace는 명시 TEST 포트다. 실제 native zombie
수용은 위 두 노드 별도 기록으로만 증명한다.

기반4,819파일·직전 audit21참조·SQL001..066/uv.lock·원본11/동결45를 보존했다.
공식GET4/source6/옛401×4·원문92·Unknown6/보류180/청구0/GPU예약2·원래 API/DB/PVC/
Ready3/user-worker0/가드를 재확인했다. 실제 설치는933/2611 그대로다.
현재 프로젝트 전체 수집/전수0·첫 배포판 미완료다.

## 다음 필수 구현·시험

**P1-O3/R2: 전체 host 관측 세션의 원래 task 수명/coverage 연결**로 W1의 enumerate→pidfd
취득 경쟁을 처리한다. 제안은 전역 커널 task/file 참조 cut과 원래 공유/비공유/빈 table
coverage를 결합하는 것이며 아직 구현된 계약이 아니다. 누락을 건너뛰거나 readiness/
API 부재로 물리 반환을 추정하지 않는다. 현재 완료한 일반 reader·CPU/zombie 관측은
다시 gate로 반복하지 않고 실제 실패/경쟁/재시작·원래 owner/전체 FD/VMA/current/native
인계와 필요한 고정 전체 공급/실제 적용을 묶는다.
이어 독립 allocation/fence/반환·적격 GPU/LWS/NRI/raw/archive/headACK/current·기존 비영 원자
회계·다중노드→동일P2 사용자 여정→P3 배포/복구/RC·전체 회귀다.
Unknown SQL/timeout/별칭·quota 우회/선택 확대0이다.
