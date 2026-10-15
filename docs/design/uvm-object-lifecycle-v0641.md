# v0.641 — 정확한 UVM 객체 생성·다른 CPU/thread 파괴·관측 누락 검사

기준 `1d5055d` / DB schema062. [검증 증거](../evidence/uvm-object-lifecycle-v0641-2026-10-16.json).
P1-O3/R2의 실제 구성요소 진척이다. **실제 사용자 GPU allocation·RM 전체 반환·kernel deferred 분기·S1/중앙 정산 수용은 아니다.**

## 선택한 경계와 포인터 신원

같은 Spark580.178.04의 `uvm_va_space_create`/`uvm_va_space_destroy`는 ftrace에 노출돼 있다.
NVIDIA 공식 [동일 tag 구현](https://github.com/NVIDIA/open-gpu-kernel-modules/blob/580.178.04/kernel-open/nvidia-uvm/uvm_va_space.c)은
생성 성공 시 output parameter에 새 객체를 쓰며, 파괴에서 채널 중지·대기 작업 flush·자원 정리와 객체 free를 수행한다.
반면 OS worker wrapper는 stack 준비 실패로 조기 반환할 수 있다. wrapper return만으로 RM 정리 완료를 발행하지 않는다.

새 `runtime_uvm_lifecycle_probe.py`는 ARM64 공개 함수 인자/반환 ABI에서 성공한 생성의 output pointer8 bytes만 읽는다.
원래 자기 main PID/TID의 새 객체 하나만 선택하고, 그 객체의 파괴를 다른 thread/CPU에서도 맞춘다.
과거 객체/기존 allocation·현재 다른 client를 채택하지 않는다. 객체 내부/private 구조체 offset·user memory·다른 객체 내용은 읽지 않는다.
포인터와 output-parameter 주소는 임시 map 내부에만 있으며, 결과·예외·원문 파일로 내보내지 않는다.

array에는 create/destroy 진입·복귀, 오류와 선택한 파괴 thread의 제한된 metadata를 둔다.
작은 hash에는 선택한 바깥 파괴 호출의 thread별 depth만 두어, 중첩된 다른 객체의 return이 바깥 완료를 소비하지 않게 한다.
map 포화/read 실패·중복 생성·포인터 재사용·선택 객체 재귀/깊이 초과는 오류로 latch한다. 누락은 timeout 성공이 아니다.
기존 원래 PID/thread/boot·host namespace/current와 정확한 nvidia/nvidia_uvm 버전·동일 device inode/rdev·kernel driver 등록을 검사한다.

## 실제 실패로 보정한 전역 BPF dispatch

첫 실제 실험은 생성/close 뒤 최종 검사에서 거절됐다. 별도 count 진단은 create1/1·destroy1/1에 오류19를 확인했다.
CPU별 event20개가 격리된 관측20개를 만드는 것이 아니라 같은 함수의 전역 BPF를20번 호출한 문제였다.
Linux [kprobe/perf handler](https://raw.githubusercontent.com/torvalds/linux/v6.12/kernel/trace/trace_kprobe.c)는 BPF를 CPU별 perf output 검사보다 먼저 실행한다.
이 코드와 실제 반례에 따라 **함수·진입/복귀당 단일 event/link**로 보정했다. PID/객체 scope는 perf output filter가 아니라 BPF가 직접 제한한다.

최종 구현은 maps2·programs4·events4·links4, 총14개 owned FD만 보존한다.
기존 RM/device-enforcement syscall policy를 넓히지 않고 이 UVM 구현 안에서만 perf-link create/info UAPI를 사용한다.
자기 link의 id/program id/tag·함수·entry/return type·offset0·cookie·creator uid를 검사한다.
전후 kernel kprobe/kretprobe missed와 BPF recursion misses가 모두0이어야 하며 짧은 info 응답/다른 link·누락은 거절한다.
ring buffer/perf output에 의존하지 않고 map을 읽으므로 output drop을 빈 GPU로 해석하지 않는다.
CPU 집합이 바뀌거나 현재 권한이 사라져도 결과는 거절하되 자기 FD 정리는 계속한다.

## 실제 최종 결과와 영향

최신 동일 소스의 별도 실행에서 같은 boot/kernel7.0.0-1019/driver580.178.04를 재검사했다.
자기 `/dev/nvidia-uvm`에 `UVM_INITIALIZE(flags0)` 한 번만 수행해 **빈 VA 공간 하나**를 만든 뒤 다른 Python thread가 닫았다.
그 일회용 thread만 CPU19 singleton affinity로 제한했고 perf anchor는 CPU0였다. 부모/사용자 workload/node affinity는 바꾸지 않았다.
결과는 **create 진입1/복귀1, 정확한 객체의 destroy 진입1/복귀1, 오류0, 네 hook 모두 kernel/BPF missed0, own FD 정리 성공**이다.
공개 UAPI offset/enum13개는 개발 host와 실제 ARM에서 각각 syntax-only로 확인했다. pytest 통과 수에 합산하지 않는다.

기존 승인 root/hostPID·RO helper/같은 namespace·현재 권한 범위다. 신규 CAP/RBAC/Pod/mount·host 파일/설정·driver 교체는 없다.
정상 UVM 종료가 기존 driver queue를 기다릴 수는 있으나 reset·다른 client 종료·GPU 등록/mmap·VRAM/채널 할당·계산은 하지 않았다.
빈 UVM 객체의 생성/해제까지 driver 무효과라고 표현하지 않는다. 실패한 시험도 서로 다른 단회 intent이며 자동 재전송/기존 session 채택은 없다.

자기 FD를 worker에 넘길 때는 협력하는 lock/custody가 close 이전에 단회 소비한다.
Thread.start가 실행 전/후에 중단되거나 늦게 worker가 실행돼도 같은 FD 번호를 재차 닫지 않는다.
affinity 실패에도 자기 FD close는 시도하고 성공으로 표시하지 않는다. join timeout은 완료·죽음·물리 반환이 아니며 재시도하지 않는다.

## 시험·보존·남은 수용

최종8파일 **552 수집·552 실행·552 통과(신규78)**, collection/JUnit exact·JUnit38.965초·경고2·실패/오류/skip0다.
bytecode emulator, 명시 TEST OS/driver/link 포트와 로컬 실제 thread를 구분했다. 누락/중복/다른 객체·중첩 return·map full/read 오류,
CPU drift·current 상실·부분 create/link/enable/info 실패·kernel/BPF missed·정보 위조·start 경쟁/늦은 worker·재사용 FD/닫힌 source를 회귀했다.
예비29/78pass와 초기 실제 실패·이전 소스 single-dispatch 성공은 최종에 더하지 않는다. 전체 회귀 수집/실행은0다.

source1601=기존1599 SHA 불변+구현/TEST2개다. SQL001..062·uv.lock·원본11·동결/native/역사 서명·기존 민감 DB dump를 보존했다.
보존35DB/실제DB 접속·Unknown180/예약/Credit/원장 mutation·새 key/source 등록·제품 배포는 없다.
후속 GET의 Spark Ready/uncordoned·Rancher4·원래 DB Pod UID/Ready·volume6의 WS1/Spark RW각1은 유지됐다.
desired3/actual2의 degraded는 남으며 HA/RPO/RTO 수용은 아니다. 실제 제품은 source b401f05/image616이다.

다음 **P1-O3/R2**는 이 UVM 관측을 실제 original owner/target allocation 신원·기존 signed S1에 연결하고,
여전히 없는 **RM root/자원 전체의 지연 정리 증거**를 지원되는 OS allocation/free/worker 경계와 정확한 source/ABI로 닫는 것이다.
원래 kernel/pidfd/cgroup·전체 host FD/VMA와 결합한 source의 현재성·실패/경쟁/재시작을 검증한다.
다른 thread에서의 정상 파괴를 실제 kernel deferred 분기로 표시하거나 UVM 하나만으로 전체 GPU 반환을 발행하지 않는다.
notrace 우회·전역 GPU free 강제·old Gap/Unknown 소급 해제 없이 실제 P1 GPU/기존 중앙 비영 정산·다중 노드 → 같은 P2/P3/RC·고정 source 전체 회귀를 진행한다.
첫 팀 사용 배포판은 아직 미완료다.
