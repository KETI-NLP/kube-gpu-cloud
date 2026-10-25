# 같은 64-link의 자기 공유 할당 단회 원문 수집

2026-10-26 · v0.829 후속/schema064 · 기준 `764e6686`.
[검증](../evidence/client-storage-active-window-2026-10-26.json) ·
[고정 실행 함수](../../scripts/runtime_client_storage_window.py).

## 구현한 범위

P1-O3/R2의 실제 allocation/backing·공유/해제 자료를 얻기 위한 고정 운영자 진단이다.
이미 완료한 비활성 actual64를 반복하거나 새 hook/mode/회계기를 추가하지 않는다.
기존 `_ClientStorageCapture` 하나의 원래39+storage2/64-link를 재사용하며,
기존 공유 진단의 저수준 ABI만 재사용한다. 별도 TargetTrace/OSBlockTrace를 설치하는
기존 `probe()` 전체를 중첩 호출하지 않는다. daemon/worker/API의 자동 실행 경로는 없다.

동일 PID/TID·boot·exact580 compiled/loaded profile·원래 권한과 자기 cgroup inode/level을
검사한 뒤, 전후64 link/program/tag/miss 검증 → arm1회 → 자기 workload → seal1회 →
41개 frame 읽기1회 → 자기 capture 정리 → 원래 FD 번호/device/inode/mode 집합 복귀를 확인한다.
다른 cgroup/소유 thread·현재 권한 상실·deadline·coverage drift/miss·부분 읽기·정리 실패는 성공이 아니다.
45초는 새 동작의 admission deadline이지 이미 커널에 진입한 ioctl을 강제 중단하는 보장이 아니다.
시간 초과를 원격 프로세스 종료나 GPU 반환으로 해석하지 않는다.

workload는 자기 `/dev/nvidiactl`·`/dev/nvidia0` FD, Root2개·각 Device/Subdevice와 UUID 확인,
고정16KiB NONCONTIGUOUS/CACHED/NO_MAP 시스템 메모리1개와 동일 객체 복제1회뿐이다.
GPU VA/channel·mmap·계산·다른 사용자 자원·reset·서비스 중지/노드 변경은 없다.
source Root → destination Root → GPU FD → control FD 순서로 자기 의무를 정리한다.
기존 `_close_once`의 I/O 전 Root 소비를 재사용하므로 Free 응답 유실을 재시도하지 않는다.
Free/close 하나가 실패해도 나머지는 수행하고, 정리는 재인가/deadline 성공에 종속시키지 않는다.
Root Free 성공·FD 복귀도 물리/firmware 완료가 아니다.

## 원문과 권위 경계

반환값의 비공개 projection은 repr/report에 포함하지 않는다. 이 함수는 **decode하지 않는다**.
호출자는 기존 순수 decoder를 호출하기 전에 전체41 frame·status·같은 scope/coverage와 실패 기록을
승인된 비공개 목적지에 내구 보존해야 한다. 새 host journal이나 source/S1을 만들지 않는다.
`raw_window_collected`는 읽기/정리 결과일 뿐이고 `decoded`/`durably_retained`는 여기서 항상false다.
scope는 synthetic/unqualified이며 physical/source/S1/회계 권위도 항상false다.
나중의 실제 진단 성공을 기존 사용자/source의 인증 원문이나 allocation/fence 권한으로 재명명하지 않는다.

검토 중 host 내 조기 decode를 제거하고 원문 수집/해석을 분리했다.
기존 중앙 Raw/archive/headACK·재전송/재시작·현재 권한/CAS/멱등성·원장/Credit 경로는 변경하지 않았다.
실패는 stage/예외 type만 report에 남기고 자격·예외 원문·kernel 주소를 출력하지 않는다.

## 실제 수행한 시험

고정4349파일 SHA에서6전체파일 **223수집/223실행/223통과(신규34)**,
669phase·원래 pytest exit0·경고2·pytest108.90초/부모110.367초다.
실패 단계별 cleanup·응답 유실/no retry·FD 재사용·권한 상실·다른 cgroup·deadline·
coverage drift/부분 원문·동시8구간·cold interpreter2회가 포함된다.
동시/새 프로세스 검사는 별도 가산하지 않으며 host/ioctl/BPF 양성은 TEST 포트다.

최초196은192통과/4실패였다. 가짜 Session의 `fd` 누락으로 정리가 실패했으며,
TEST를 보정하고 모든 실패 단계의 Free/FD-close 횟수 검사를 강화했다.
중간223통과 뒤 검토에서 조기 decode를 제거했고 최종 전체6파일을 다시 실행했다.
초기/중간은 보존·최종 가산0이다. 정적 ruff/format/mypy·diff 검사 통과,
새PG0·보존35DB 접근0·전체 프로젝트 수집/실행0이다.
감사29참조는 최종/초기/중간의 source 전후·nodeid/phase/JUnit·원래 PID/birth/exit를 결속한다.
SQL001..064/uv.lock·원본11·동결45와 직전 감사104참조를 재검사했다.

## 다음 실제 작업과 종료 조건

이번 turn의 cluster/host/GPU/source/제품DB/설치/중앙 전환은 모두0이다.
기존 비활성 승인을 활성 arm/자기 할당 권한으로 간주하지 않으며, 활성 범위를 별도 구체화해 확인 요청했다.
실제909/중앙 image와 역사 Raw/Gap·Unknown/Credit/slot은 그대로다.

다음은 승인된 실제 대상/현재 UID·boot·권한·영향 대조 → 같은64 활성 수집1회 →
개발 호스트 private/tmp에 전체 원문 보존 → 기존 decoder로 원래 Root/storage/공유/Free/close와
미관측·실패/포화 경계를 판정하는 것이다. 실패 시 원격 terminal/자기 의무를 확인하고 자동 재시도하지 않는다.
이는 backend의 한 구성요소 검사이며 전체 allocation/backing·위임/FD/VMA·지연/firmware·독립 end/fence의
적격성이나 실제 사용자/S1/정산 수용을 대체하지 않는다.

같은 실제 user/source/S1의 Raw/archive/headACK·유실/재전송/재시작/current,
적격 physical composite·중앙 비영GPU/LWS·지원 다중노드 → 동일P2 공식 설치/여정/복구 →
고정P3/RC·최종전수로 끝낸다. Unknown 우회·ALL/reset 반복·선택 센서 확장은 하지 않는다.
**첫 배포판은 미완료다.**
