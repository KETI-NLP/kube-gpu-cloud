# v0.664 — 공유 system-page 객체의 마지막 참조 뒤 양성 해제

기준 `29c28a1` / schema062. 제품 source7b63306/image657 유지.
[실제/LOCAL 증거](../evidence/rm-shared-system-pages-v0664-2026-10-16.json). 첫 배포판과 실제 user GPU/정산은 미완료다.
이전 RW-lock 진단은 반복하지 않았다. NVML580/최신 ALL 차이는 v629/v636의 확인된 이력이며
새 발견/추가 OS 교체의 근거로 재사용하지 않는다.

## 계약과 구현

NVIDIA580.178.04 공개 [nv.c](https://github.com/NVIDIA/open-gpu-kernel-modules/blob/580.178.04/kernel-open/nvidia/nv.c)의
`nv_free_pages`는 user mapping 참조가 남으면 NV_OK를 반환하면서 실제 해제를 연기할 수 있다.
따라서 그 성공 status나 root 종료를 page 반환으로 승격하지 않는다. 별도
[nv-vm.c](https://github.com/NVIDIA/open-gpu-kernel-modules/blob/580.178.04/kernel-open/nvidia/nv-vm.c)의
실제 system-page free 함수 경계를 관측한다. public source의 구현 경계이지 모든 DMA/자원 반환 보장은 아니다.

기존 generator에 명시적 `rm_system_pages=True`만 추가했다. 이전 RM624/UVM/all-RM/size/caller/
RW-lock **24 bytecode SHA 불변**이며 조합 혼용을 거절한다. 새 `RMSystemPagesTrace`는
`nv_alloc_system_pages(nv_state_t *, nv_alloc_t *)`의 원래 두 번째 인자를 opaque identity로
보존하고 NV_STATUS 성공과 같은 `nv_free_system_pages(nv_alloc_t *)`의 진입/void 복귀를 연결한다.
성공 status를 포인터 반환이나 output**로 오해하지 않고 private 구조체/페이지 주소/참조수를 읽지 않는다.
새 bytecode에 kernel memory-read helper113·stack helper67도 없다.

같은 transient map에 phase1/2/3을 보존한다. 누락·중첩·중복·capacity1024·부분 setup·원래
현재성/함수/scope 변경·주소 재사용·재시작 재채택을 거절한다. stable counter/map phase만 읽고
주소는 출력하지 않는다. 이는 페이지 개수/물리 bytes/whole-GPU 반환 권위가 아니다.

기존 자기 16KiB NO_MAP sysmem duplicate probe에 explicit bool opt-in으로 연결했다. 생략하면
이전 출력/경계 그대로다. ExitStack이 세 trace의 부분 실패를 정리하며 원래 root/FD는 I/O 이전
소비해 단회 정리한다. 새 페이지 관측이 성공해도 원래 OS 관측 Incomplete를 덮거나 정상화하지 않는다.
S1/공식 actor/ALL/physical issuer/source/key·중앙 usage/release/원장/Credit/SQL 변경0다.

## 실제 수용: 공유 참조와 페이지 해제의 분리

기존 승인 helper/node UID/boot/RO host root·현재 exec 권한·Ready4·원래 DB UID를 확인했다.
고정 kernel7.0-1019/driver580.178/module SHA/build-id/srcversion와 두 정상 ftrace 함수를 RO 확인했다.
그 뒤 같은 자기 root2/NO_MAP request16KiB/duplicate1·정상 own FD 등록에 일시 page trace15FD를
더해 총45FD/12hook을 사용했다. 새 Pod/RBAC/mount/host 파일/상주 observer/OS/제품/DB 변경0,
GPU VA/channel/mmap/연산/export/reset0다. in-memory reviewed overlay이며 ARM 제품 설치 수용은 아니다.

| 같은 prospective opaque page 객체 | 생성 | free 진입/양성 복귀 | pending |
| --- | --- | --- | --- |
| shared 생성 뒤 | 1 | 0/0 | 1 |
| source root 해제 뒤 | 1 | 0/0 | 1 |
| 마지막 shared root 해제 뒤 | 1 | 1/1 | 0 |
| 마지막 자기 GPU/control FD close 뒤 | 1 | 1/1 | 0 |

오류0·12hook kernel/BPF missed0·원래 FD45 및 own root/device FD 정리 완료다.
첫 root 종료로 반환되지 않고 마지막 공유 root 뒤 같은 객체의 양성 해제가 발생했다.
물리 page 수/bytes를 검증하지 않았으므로 request16KiB와 같다고 주장하지 않는다.
원래 OS69/68/pending1·Incomplete는 그대로다. lock/cache 임의 제외나 all-host-heap-zero gate0다.
contiguous/import/export/preexisting/pool/deferred/DMA/firmware·전체 target resource graph 및
같은 user capture/S1 연결은 여전히 미입증이다. 새 반환 fact/oldGap 소급 증명0다.

후속 RO 대조에서 같은 module의 contiguous alloc/free와 DMA map/unmap도 정상 ftrace 목록에
있음을 확인했다(기존 system-page2와 합6). attach/할당0이며 실제 DMA 동작/양성 해제 수용은 아니다.
다음 구현은 공개 지원 ABI의 원래 입력/출력과 imported 분기를 대조해야 하며,
private 구조체 offset 추측이나 단순 성공 status로 완전성을 채우지 않는다.

## 최종 시험·환경 보존

관련25파일 **1347 수집/1347 실행/1347 통과·신규100**·경고3종(8 shard 총17회)·실패/오류/skip0·collection/JUnit exact·source1646 전후SHA 일치/기존1641 불변·전체0다.
opaque 인자/NV_STATUS/void free·동시/외부 thread·실패/중복/누락/ABA/용량·CFG·helper 부재·
28부분 setup·miss/link/ftrace/scope·map phase/읽기 경쟁·원래 probe 실패/root-FD 단회 정리·
공식 target actor/S1/physical 거절·first-driver ALL/driver 회귀를 검사했다. kernel 긍정은 TEST와
위 actual component를 구분한다. 예비230 통과는 최종에 더하지 않았다.
첫 sandbox 회귀는1141 통과/206 custody fixture setup error였고 같은 소스의 host-context
재실행을 최종으로 삼았다. host 직렬 실행은 살아서 진행 중임을 확인한 뒤 자기 PID/시작 신원을
대조해 SIGINT·terminal을 기록했다. 동일 수집1347개/고정 소스를 8개 독립 fixture로 실행하고
JUnit ID 합집합·중복/누락0을 대조했다. production guard 완화/검사 범위 축소0이며 예비·중단
실행을 최종에 더하지 않는다. 모든 결과 원문을 별도로 보존했다.
모든 shard exit0 뒤 최초 집계기의 경고2회 고정 가정이 기존 physical-fact fork 거절 시험의
추가 DeprecationWarning을 거절했다. pytest를 재실행하거나 경고를 숨기지 않고 기존 terminal0/
JUnit/출력을 다시 대조해 경고3종·총17회를 집계했다. 이는 테스트 실패가 아닌 집계기 오류다.

후속 같은 설치 공식 사용자 TLS GET/Ready4/restart0·runtime15 SHA·원래 Secret non-release/
PVC/DB UID/node boot/helper·Unknown180µC/Credit 차단/예약 active·source0/report 없음/release false를
확인했다. DB SQL/35DB 접촉0·SQL001..062/uv.lock/원본11/동결/서명/민감 dump/oldGap 보존이다.

## 다음 필수 개발·시험

다음 **P1-O3/R2:** target의 contiguous/import/export/preexisting/pool/deferred/DMA 지원 경계·같은 원래 signed S1/current/end/fence/완전 FD-VMA를 연결하고 실제 user GPU→기존 중앙 비영 정산/다중노드→같은P2/P3/RC·고정 source 전수를 수용한다. 부분 ALL fallback·host-heap-zero 새 gate·oldGap/Unknown 소급 해제0다.
이번 양성 page 반환 하나를 완전성/권한으로 승격하거나 OS/lock 진단을 반복하지 않는다.
