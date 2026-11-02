# 원래 task·공유/비공유 FD 테이블 관측과 admission 연결

2026-11-02 · 기반 `4a51051e` · v0.829 후속 / schema066.
[선행 file 관측](task-file-observation.md) · [검증](../evidence/task-file-census-2026-11-02.json).

## 완료한 구현

`runtime_task_observation.py`와 `runtime_task_file_census.py`를 추가하고 기존
`runtime_gpu_kernel_custody`의 admission/pre-grant census에 연결했다. 이미 원래
pidfd를 보유하고 명시적으로 선언한 인프라 프로세스만 새 reader를 사용한다.
이름/PID 탐색으로 신뢰 대상을 추가하거나 root 프로세스 전체를 허용하지 않는다.
다른 호스트 task의 기존 FD reader·전체 task 집합/current·VMA 검사와 strict 반환 경로는 유지한다.
중앙 usage/release·원장·Credit·DB/API/권한 계약 변경이나 새 회계기는 없다.

한 원래 프로세스의 관측은 다음을 묶는다.

1. 원래 process/pidfd·root PID namespace와 `/proc`의 모든 TID/birth/cgroup을 전후 대조한다.
2. 공개 BTF를 검증한 `task` iterator의 양쪽 cut으로 FD 없는 task와 공유 thread도 확인한다.
   ns 단위 birth를 그대로 비교하며 coarse `/proc` tick으로 변환해 신원을 약화하지 않는다.
3. `KCMP_FILES`의 양쪽 비교로 leader와 공유하는 테이블을 구분하고, `task_file`의 두 완전한
   cut에서 보호 FD의 device/inode/mode/rdev와 task birth가 일치하는지 검사한다.
4. 직접 방문한 행이 없는 테이블은 기존 strict `/proc` reader의 **두 완전한 빈 cut/count0**도
   요구한다. 빈 EOF나 빠진 callback을 빈 테이블로 간주하지 않는다.
5. 네 stream의 session이 모두 달라야 하며 원래 process/task·program/link/BTF를 다시 확인한다.
   자기 iterator는 cut마다 닫고 모든 실패/close 오류에서도 나머지 자기 FD를 정리한다.

`KCMP_FILES`만으로 실행 중인 task의 선형화 가능한 테이블 수명을 증명하지 않는다.
실행 중 비교의 race 경고를 받아들여 위 신원/커널 cut/빈 테이블의 양성 관측 안에서만 사용한다.
RKE2나 다른 프로세스를 SIGSTOP하지 않으며 raw `files_struct` 포인터를 역참조하지 않는다.
[Linux kcmp 설명](https://man7.org/linux/man-pages/man2/kcmp.2.html),
[커널 비교 구현](https://raw.githubusercontent.com/torvalds/linux/v6.8/kernel/kcmp.c),
[task/file iterator 구현](https://github.com/torvalds/linux/blob/v6.8/kernel/bpf/task_iter.c).
이 조합도 순간 전체 host/GPU backing·queued reference·독립 allocation/fence/물리 반환의 권위는 아니다.

공개 task 프로그램은 TGID/TID/start_boottime만 출력한다. 기존 96byte scalar framing,
명시 read-error/terminal·상한·잘림/중복/session 거절·program ID/tag/load-time/uid·map0 및
link target/PID readback을 재사용한다. 파일 내용/경로/자격/커널 포인터 출력·GPU FD 복제·
실패 후 `/proc` fallback·새 owner/adoption·retry-until-green은 없다.
read 루프의45초는 syscall 사이 검사이며 syscall 자체의 hard deadline은 아니다.

같은 census 안에서는 이미 완료한 인프라 허용 검사를 `(PID,cgroup,major,minor)`별로
중복 제거한다. TID/birth/cgroup/VMA는 계속 검사하고 전체 원래 인프라/current를 끝에서 다시
확인한다. 다음 census나 재시작으로 양성 캐시를 넘기지 않는다. 전체 FD 상한1,048,576을
캐시된 공유 alias에도 적용한다. preflight는 이제 짧은 metadata BPF를 load/attach할 수 있지만
device policy/root boundary·slot·journal·GPU grant를 만들지 않는다.

## 실제 두 노드 검증과 영향

현재2611/source6의 boot/helper UID·계정/exec 권한과 변경 범위를 전후 대조했다.
기존 개발 전용 클러스터/root helper/CAP·공개 코드 메모리 전달/BPF 시험 승인 안에서
W1/TITAN RTX·Spark/GB10의 **자기 CPU 자식1개씩만** 대상으로 제품4모듈을 메모리 실행했다.
각 자식은 leader·공유 thread·비공유 비어 있지 않은 thread·비공유 빈 thread의4 TID를 가진다.
자기 thread2개만 `unshare(CLONE_FILES)`하고 빈 thread는 자기 FD만 닫는다.
`/dev/null`·`/dev/zero`·pipe·익명 memfd만 사용했다.

노드별 안정/FD 변동 관측 각1회·총4회를 수용했다. 모두 task4/보호 metadata4행·공유 결과 일치·
private `/dev/zero`·양성 빈 테이블·자기 FD 집합 복구·원래 자식 exit0/stderr0이다.
변동 모드에서는 관측 전후 memfd counter 증가와 shared thread 생존으로 **중첩2회**도 확인했다.
이전 기본 CPU 시험의 미계측 경쟁과 구분한다. 실제 GPU major가 아닌 자기 CPU 장치 major1 시험이다.

총 program8/익명 link8/iterator16·map/pin/상시 hook0이다. 호스트 서비스/파일/노드/RBAC·GPU
open/계산/reset·driver/reboot·DB/Unknown 변경0이다. 관측 callback은 잠시 원래 file 참조를
보유하므로 실제 GPU FD에 적용할 때 마지막 fput 지연 가능성까지 영향으로 기록해야 한다.
이번 자기 CPU 검증에는 GPU FD가 없다. 새 전체 패키지 설치·source 회전/중앙 rollout이나
실제 원래 인프라 전체 census/pre-grant·native 인계·GPU/LWS/반환/정산 수용은 아직 아니다.

## 시험과 보존

최종 관련21전체파일 **1,159수집/1,159실행/1,159통과·신규61**·373.99초·경고2다.
별도 collect1,159/실행0·동일 JUnit ID·실패/오류/skip/중복/잔여PG0·관련30 SHA·
Ruff check/format11파일/mypy6모듈·audit29를 확인했다.
신규61은 새2 TEST파일58건과 기존 인프라3건이다. runner의 원래 `new_tests=58`은
새 파일만 세는 detector 값으로 보존하고 이전 두 최종 ID 집합과의 차집합61을 별도 기록했다.
최종에는 제품 TEST1,151·운영자 진단8건이 포함된다. 예비325/직전323·1,007은 합산하지 않는다.
현재 프로젝트 전체 수집/전수는0이며 최종 RC 전수가 남았다.

합성 BTF/bytecode VM·명시 kernel/process TEST ports·실제 로컬 CPU FD 정리를 구분한다.
task birth/소실/cgroup 이동·별도/빈/공유 테이블·alias 변경·부분 stream·session 재생·보호 inode
변경·BTF/current 교체·load/read/close 실패·재시작의 저장 관측 재사용 거절·전체 상한·최종 권한
철회와 기존 경쟁/strict 반환 시험을 포함한다. 이 TEST 양성은 실제 allocation/fence 권한이 아니다.

기반4,811파일과 SQL001..066/uv.lock·원본11/동결45·직전 audit35참조를 보존했다.
보존35DB는 시작/접근하지 않았고 fixture는 새 `/tmp`만 사용했다. 공식 GET4/source6/옛401×4·
원문92·Unknown6/보류180/청구0/GPU예약2·중앙 Ready3/user-worker0·원래 API/DB/PVC/가드를
독립 재확인했다. 실제 설치는933/2611/source6 그대로이며 이번 구현은 실제 미배포다.

## 다음 필수 티켓

**P1-O3/R2: 연결된 보정 전체의 원래 인프라/host census와 native 인계 실제 수용**이다.
task 전체 집합 변동은 여전히 거절하므로 이번 CPU table 통과만으로 이전 Spark 실패가 해결됐다고
하지 않는다. 같은 승인 두 노드에서 원래 owner/lease·전체 FD/VMA/current와 실패/경쟁/재시작을
확인하고, 필요한 보정과 고정 offline 전체 공급/실제 적용을 같은 묶음으로 연결한다.
기본 CPU 관측이나 구성요소만 별도 설치/FIRST/source CAS/중앙 정렬하는 gate는 반복하지 않는다.
이어 독립 allocation/fence/반환·적격 실제 GPU/LWS/NRI/raw/archive/headACK/current·기존 비영
원자 회계·다중노드→동일P2 사용자 여정→P3 배포/복구/RC·전체 회귀다.
Unknown SQL/timeout/별칭·quota 우회·추가 GPU 필수 요구/선택 확대0·첫 배포판 미완료다.
