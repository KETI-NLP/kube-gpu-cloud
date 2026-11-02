# 커널 보유 file 참조 기반 FD 메타데이터 관측

2026-11-02 · 기반 `24d5bdf5` · v0.829 후속 / schema066.
[직전 실제 실패](admission-census-failure.md) ·
[검증](../evidence/task-file-observation-2026-11-02.json).

## 이번 구현과 실제 수용 범위

`runtime_task_file_layout.py`와 `runtime_task_file_observation.py`를 구현했다.
기존 `/proc` 이름 열거→stat 사이 소실을 무시하는 대신, Linux `task_file` iterator가
보유한 task/file 참조에서 공개 inode 메타데이터를 읽는다. Linux는 해당 callback 동안
참조를 유지한다. [공식 설명](https://docs.kernel.org/bpf/bpf_iterators.html),
[커널 구현](https://github.com/torvalds/linux/blob/v6.8/kernel/bpf/task_iter.c).
이는 순간 전체 FD 수명·GPU backing/반환의 증명이 아니다.

현재2611/source6의 원래 helper/boot/권한을 재검사하고 W1/TITAN RTX·Spark/GB10에서
공개 BTF를 읽었다. 선언된 타입/크기·signedness·pointer target·정렬·익명 union·함수
prototype·중복/bitfield를 검증한다. 버전별 추측 offset이나 NVIDIA private 구조체는 쓰지 않는다.
실제 서로 다른 ABI를 다음과 같이 처리했다. 단위는 byte다.

| 공개 필드 | W1 | Spark |
| --- | ---: | ---: |
| task_struct.pid | 2488 | 1904 |
| task_struct.start_boottime | 2840 | 2256 |
| file.f_inode | 168 | 32 |
| inode.i_ino | 80 | 64 |
| inode.i_sb | 56 | 40 |

두 노드에서 자기 CPU 자식1개씩·원래 pidfd를 유지한 채 수집 각2회/총4회를 실제 실행했다.
각 회의 864byte 프로그램은 map0·익명 link1이며 read가 있어야 실행된다. 정상 수집 뒤
FD 생성/종료를 요청한 수집 모두 metadata4행·원래 leader/`/dev/null` inode/mode/rdev 일치·
자기 FD 집합 복구를 확인했다. 각 자식은 exit0·stderr0이며 session은 노드별1→2로 달랐다.
**FD 변동을 요청했지만 수집 순간과의 중첩은 미계측**이다. 실제 경쟁 시험 통과로 승격하지 않는다.
shared thread가 있는 CPU 자식 시험이며 private table coverage를 실제 수용한 것은 아니다.

이 실제 단계는 기존 개발용 root helper/CAP·메모리 전달/BPF 시험 승인과 비교해
대상을 자기 CPU 자식으로 제한했다. 총 program4/link4·map/pin/상시 hook0·
GPU 장치 open/계산/reset·서비스/노드/RBAC/DB 변경0이다. 공개 제품2모듈의 원문/SHA만
같은 helper의 자기 메모리에 전달했다. 프로그램은 검증된 공개 필드9개만 읽고 kernel pointer
scratch는 출력하지 않는다. 자기 자식은 `/dev/null`·pipe·익명 memfd만 사용했고 host 파일을
쓰지 않았다. 자기 원래 FD/link를 닫았으며 새 설치/source 회전·중앙 rollout도 하지 않았다.

## 메타데이터 계약과 실패 경계

`observe_task_files`는 정확한 `KernelProcessHandle`·root·현재 원래 신원을 요구한다.
기존 pidfd를 CLOEXEC/min3으로 복제하고 `.task.pid_fd`만 사용한다. 재사용 가능한 숫자 PID나
TID fallback으로 바꾸지 않는다. Linux 구버전의 TID selector는 TGID 해석 문제가 있어 쓰지 않는다.
프로그램 ID/tag/load-time/uid·map0과 link ID/program/target `task_file`·정확 PID/비-TID를
실제 readback한다. BTF 원문 SHA와 원래 process/current도 전후 대조한다.

고정 96byte little-endian record는 magic·종류·session·seq·TGID/TID/birth·FD·
공개 device/inode/mode/rdev만 담는다. Linux 내부 dev_t와 glibc st_rdev 인코딩은 구분한다.
파일 내용/경로·명령·환경·자격·커널 포인터·NVIDIA private 데이터는 내보내지 않는다.
필드 읽기 실패는 명시 error record이고 전체 decode가 거절된다. 누락 행을 건너뛰지 않는다.

단일 session·연속 data seq·중복 task/FD·동일 TID birth·형식/상한·마지막 terminal을 검사한다.
terminal seq는 데이터 수가 아니라 마지막 데이터 index이며 빈 경우0이다.
종료/잘림·추가 bytes·오류·범위 초과·신원 변경은 거절한다. 새 program/link/iterator 재시도나
관측 복구·`/proc` fallback은 없다. read 루프는 syscall 사이에45초 한도를 검사하며
전체 transport wall의45초 hard bound를 뜻하지 않는다. 모든 실패와 close 오류에서도
나머지 자기 FD의 LIFO 정리를 계속한다. 원래 호출자의 pidfd는 닫지 않는다.

**완료된 transport는 task/table coverage가 아니다.** 커널 iterator는 leader와 files를
공유하는 nonleader를 생략한다. 빈 terminal도 방문 task/빈 table의 증거가 아니며
`TaskFileObservation`에는 admission/coverage/물리 권한 필드가 없다.
이 구성요소는 아직 `runtime_gpu_kernel_custody`의 실제 admission에 연결하지 않았다.
기존 FD/VMA/current·strict allocation-end/observer 검사를 그대로 유지한다.

## 시험·현재 상태

최종 관련8전체파일 **323수집/323실행/323통과·신규91**·별도collect323/실행0·
동일 JUnit ID·실패/오류/skip/중복/잔여PG0·경고2·2.52초다. 새91은 합성 BTF/실행 bytecode
VM·명시 UAPI/process TEST ports와 실제 CPU descriptor 정리 시험이며 GPU 권위가 아니다.
공개 필드별 읽기 실패, pointer 미노출, terminal/seq, 전후 program/link/process/BTF 변경,
load/read/decode/close 실패 후 자기 FD 전부 정리·재시도0과 기존 strict 반환을 포함한다.
Ruff check/format4/mypy2·관련14 SHA·기반4,805 SHA·audit35를 확인했다.
예비26/70과 직전1,007은 최종에 합산하지 않는다. 초기 mypy annotation4·Ruff 스타일 오류는
실제 전송 전 보정했고 pytest 실패는0이다. 현재 프로젝트 전체 수집/전수0·보존35DB 접근0·
fixture는 새/tmp만 사용했다. SQL001..066/uv.lock·원본11/동결45는 보존했다.

공식 GET4/source6/옛401×4·원문92·Unknown6/보류180/청구0/GPU예약2·중앙 Ready3/
user-worker0·DB/PVC/가드가 그대로임을 독립 대조했다. 실제 설치는 계속933/2611이다.
새 제품2모듈을 메모리에서 실행한 실제 수용이지 새 전체 패키지 설치나 GPU/LWS 수용이 아니다.

## 다음 필수 구현·시험

P1-O3/R2의 다음은 **원래 host/task·공유/비공유 files table coverage를 이번 커널 관측에
결합하고 admission/pre-grant에 연결**하는 것이다. task 생성/종료·birth/PID 재사용·cgroup 이동·
private/빈 table·스트림 중단/재시작을 긍정적인 커널 신원/coverage로 검증해야 한다.
missing FD/task 무시나 retry-until-green으로 Spark의 전후 집합 거절을 없애지 않는다.
기존 strict 반환·독립 driver/allocation/fence/반환 심사를 대체하지 않는다.

이번 기본 CPU 수집을 다시 gate로 반복하거나 구성요소만 따로 설치/FIRST/source CAS/
중앙 rollout하지 않는다. coverage 보정과 같은 구현 묶음의 실제 관측·원래 native/독립 반환·
실패/경쟁/재시작→적격 GPU/LWS/NRI/raw/archive/headACK/current·기존 비영 원자 회계·다중노드→
동일P2→P3/RC와 최종 전수로 이어간다. 추가 GPU/클러스터·반복 승인·선택 기능 확대0이며
첫 배포판은 미완료다.
