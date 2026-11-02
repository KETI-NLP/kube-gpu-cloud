# 전체 host task/file/VMA 관측과 실행 전 검사 연결

2026-11-03 KST · 기반 `b930bc9c` · v0.829 후속 / schema066.
[직전 한계](host-task-census.md) · [검증](../evidence/global-host-census-2026-11-03.json).

## 바꾼 계약과 유지한 경계

일반 프로세스를 먼저 열거한 뒤 PID별 pidfd를 여는 admission 경로를 전역 커널
task/file/VMA 관측으로 교체했다. PID별 재개방·누락 건너뛰기·성공할 때까지 재시도는 없다.
`runtime_host_metadata_programs.py`가 map-free reader를 만들고
`runtime_host_metadata.py`가 원래 program/link identity·BTF·boot/PID namespace와
여섯 독립 stream을 관리한다. 기존 원래 pidfd reader는 별도 API/진단으로 보존하며
전역 관측 실패의 fallback으로 사용하지 않는다.

순서는 task coverage → file A → VMA A → file B → VMA B → 기존 권한 심사 →
task coverage/current → 보호 holder의 birth/cgroup 재검사다.
보호 FD/VMA identity는 두 cut에서 같아야 하고 모든 task의 ns-birth·files/mm 존재·
leader 공유 여부는 전후 같아야 한다. 각 stream의 형식·session·순번·양성 종료와
상한을 검사한다. 양성 `files=NULL`/`mm=NULL`와 빈 EOF는 다르다.
files가 있지만 행이 없으면 기존 strict 두 빈 FD cut까지 필요하며, mm가 있는데
양성 VMA coverage가 없으면 거절한다. 익명 VMA도 세고, 각 mm의 관측 행 수가
같은 cut의 `map_count`와 정확히 일치해야 한다. 조기 종료/잠금 실패를 빈 관측으로
수용하지 않는다. task의 files/mm 주소는 존재·동일성 비교만 하며 출력/역참조하지 않는다.

Linux task/file iterator의 보유 참조와 VMA iterator의 mm 참조·mmap read lock을 사용한다.
VMA stream에서만 vm_mm의 count를 읽는다. file table 공유에 의한 iterator 생략과
mm 공유를 구분하고, 양성 공유 사실 없이 leader 결과를 대신 쓰지 않는다.
잠금은 stream 사이에 풀릴 수 있어 단일 원자 snapshot이나 모든 순간의 fork/exit/
queued driver 참조 포괄을 주장하지 않는다.
[Linux task iterator 원문](https://raw.githubusercontent.com/torvalds/linux/v6.8/kernel/bpf/task_iter.c).

GPU를 보유하지 않은 일반 task의 cgroup 이동은 새 실행 허가와 무관하므로 동결 조건에서
제외했다. 실제 보호 holder는 기존 creator/daemon·정확한 member cgroup·명시 인프라만
허용하고, 기존 원래 인프라/current를 검사 끝에 다시 대조한다. root/RKE2 허용 목록,
새 권한·회계기·Unknown 해제는 없다. strict 반환/retirement 및 기존 중앙 usage/release·
원장·Credit·현재 권한/CAS·원자 감사 경로는 변경하지 않았다.

## 실제 영향과 검증 수준

같은 승인 W1/Spark의 원래 helper UID·boot·계정/exec 권한과 현재 제품 scope를 확인했다.
관측 한 번은 program3/link3·순차 iterator6/동시1·map/pin0이다. 117,440,624바이트의
익명 CPU 수신 buffer를 task cut 전에 할당·prefault하고 readv로 재사용한다.
관측 중 자기 mm의 page fault/버퍼 증설을 피하며 오류에도 mmap/FD를 정리한다.
일시 file/mm 참조·mmap read lock은 마지막 fput·map/unmap을 지연시킬 수 있다.
45초 검사는 syscall 사이의 한도이며 syscall 자체의 hard deadline이 아니다.
새 상시 hook·GPU ioctl/FD 복제·서비스 중지·host 파일·RBAC/노드·DB 변경은 아니다.

실제 단회 전체 관측은 W1 **581 process/2,958 task·FD alias94,337/VMA alias433,027·2,155ms**,
Spark **551 process/2,871 task·FD alias69,799/VMA alias299,299·1,239ms**로 완료했다.
각6 session/전후 coverage 일치·자기 FD 집합 복구를 확인했다. VMA 수에는 익명 및
공유 alias가 포함돼 이전 map_files 수와 단순 비교하지 않는다.
이는 전체 metadata 수용이며 설치된 새 payload·GPU 실행·독립 물리 반환·정산의 수용이 아니다.

W1에서는 같은 승인 system namespace/native14와 기존 원래 설치에 공개6모듈을 메모리로
연결해 실제 원래 owner/lease·PID1/root/parent·인프라의 읽기 전용 사전 검사를1회 수행했다.
90,922ms 뒤 거절했고 slot/claim0·journal 불변·GPU 실행0이다. 원래 daemon exit0/parent
JobRemoved(done)·자기2UID/RV 정리/Memory 자격0과 별도 S1/process/unit/cgroup·이전 로그/
route·빈 native root를 확인했다. 실제 GPU 허가/반환·정산 성공이 아니다.

오류 진단의 legacy table/task/handle3모듈은 기존933 payload에 없고 이번 메모리6모듈에도
빠져 세부 위치가 비었다. 따라서 이번 실제 거절의 원인은 미확정이며 진단 결합 누락과
제품 거절 원인을 혼동하지 않는다. root boundary의 load/attach가 없다는 legacy report
필드는 읽기 전용 metadata BPF까지 없었다는 뜻으로 사용하지 않는다.
초기 로컬 stdin 제어의 dry-run 전용 시도와 종료 뒤 EOF receive 거절은 별도 보존했다.
효과 재시도·설치된 파일 덮어쓰기·Spark 추가 owner/서비스 시험은 하지 않았다.

## 시험·운영 기록

최종 관련25전체파일 **1,327수집/1,327실행/1,327통과·신규68**다.
신규는 전역 관측66개와 bookend 뒤 보호 holder 신원 재검사2개다.
별도 collect1,327/실행0·동일 JUnit ID·제품 TEST1,319/운영자 진단8·실패/오류/skip/
중복/잔여PG0·377.17초/경고2종·38 SHA·Ruff14/mypy6을 확인했다.
초기200·중간216/243·선택12 통과는 최종 수에 가산하지 않는다.
첫 통합 실행은 fixture 전환 오류6개를 발견한 뒤 자기 시험만 SIGINT로 중단했다.
부분 JUnit581개와 teardown KeyError를 별도 보존했으며 최종 성공으로 계산하지 않았다.
TEST 어댑터를 전역 인터페이스/진단·birth bookend에 맞게 고치고 같은 최종 소스로 전부 재실행했다.
현재 프로젝트 전체 수집/전수는 이번0이며 실제 원래 owner 연결 결과는 연결된 검증 자료에 기록한다.
모든 로컬 DB는 새 `/tmp` fixture만 사용하고 보존35DB는 시작하지 않는다.
시험용 커널/namespace/프로세스 선언은 TEST 포트이며 실제 allocation/fence 권한이 아니다.

기반4,824 SHA·직전 audit51참조·이번 private audit99참조를 대조했다.
SQL001..066/uv.lock·원본11/동결45·보존35DB를 유지했다. 원래 owner 정리 뒤 공식GET4/
source6/옛401×4/원문92·Unknown6/보류180/청구0/GPU예약2·원래 API/DB/PVC/Ready3/
user-worker0/가드와 실제933/2611 설치를 다시 확인했다. 이 보존 검사는 회계 해제나
GPU 수용이 아니다.

## 다음 필수 구현·시험

P1-O3/R2의 새 관측을 실제 원래 owner/current/native 인계·독립 allocation/fence/반환과 연결한다.
로컬 payload는940파일/add2d6beb7a4이며 아직 공급/설치 수용이 아니다.
다음은 전체 의존·진단 closure를 결속하고 원래 owner 거절의 정확 분기 및 관측/권한
검사 비용·경쟁/재시작을 확인하는 것이다. 단독 metadata 수집 시간을 전체 owner
사전 검사 시간으로 사용하거나, 원인 미확정을 조건 완화의 근거로 삼지 않는다.
필요한 전체 고정 공급/실제 적용은 이 연결에 묶고 기본 CPU/관측·완료 FIRST/source CAS/
중앙 정렬을 별도 반복 gate로 만들지 않는다. 실제 실패/경쟁/재시작과 같은 실행의
GPU/LWS/NRI/raw/archive/headACK/current·기존 비영 원자 정산·다중노드를 수용한 뒤,
동일 설치 P2 공식 API/CLI/worker 사용자 여정 → P3 배포/장애/복구/runbook/RC·전체 회귀다.
과거 Unknown/원래 Gap·원문은 보존하고 소급 allocation/반환이나 quota/Credit 우회는 하지 않는다.
첫 배포판은 아직 미완료다.
