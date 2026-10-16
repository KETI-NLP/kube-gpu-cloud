# v0.671 — 원래 OS 관측 오류의 위치·errno·자기 phase

기준 `7cf8629` / 개발 v0.671 / schema062. 제품 source7b63306/image657 유지.
[실제·LOCAL 증거](../evidence/rm-os-error-provenance-v0671-2026-10-16.json). 전체 사용자 GPU/반환·정산·첫 팀 배포판은 미완료다.

## 원래 거절을 유지하는 진단 계약

이전 정상/SIGKILL probe의 OS errors5/3·생성 진입/복귀 불일치를 추정으로 분류하지 않는다.
명시적 OS-only `rm_error_sites_fd`를 사용하면 기존 guard의 실패 edge에만 private sidecar를
추가하고 **원래 error increment/exit로 다시 들어간다**. 기본 RM624/UVM/all-RM/sizes/callers/
rwlock/page/DMA/import의36 bytecode SHA는 그대로이고 새 OS 진단4개만 별도다. size/caller/typed
모드와 혼합하거나 원래 state/thread/object FD와 같은 sidecar FD를 쓰는 입력을 거절한다.

새 `_ErrorProgram`과 `RMOSErrorTrace`는 기존 OS capture/hook/프로그램·link 소유권/현재성/
정리를 재사용한다. 추가 map1/FD1은 ARRAY64×24bytes 값(count, public-code OR, own-phase mask)이다.
위치별 counter는 atomic add이고 code/mask는 atomic OR라 last-writer 덮어쓰기나 실제 사건의
순서처럼 표현하지 않는다. 합계와 원래 OS errors가 같고 원래 OS snapshot 전후가 같아야 한다.
sidecar lookup 누락/경쟁/overflow·미지원 code/phase/reserved·닫힌 FD 재사용은 거절한다.
오류가 모두 설명돼도 원래 probe의 errors0 guard는 유지된다. 새 authority/source/key/S1·ALL·
usage/release·원장·Credit·SQL·제품 release gate는 만들거나 완화하지 않았다.

공개 NV_STATUS 비영 return guard에서만 u32 status를, 공개 BPF map-update 실패에서만 음수
helper 반환을 양수 errno로 정규화해 저장한다. 단일 실패일 때만 exact code이며 여러 실패의
OR는 단일 status/errno로 decode하지 않는다. pointer·FD/PID·커널 stack·비공개 driver 구조는
보고하지 않는다. object-insert 실패 뒤 읽는 것은 **자기가 만든 원래 map**의 동일 key/phase뿐이다.
phase1/2는 mask2/4, 예상 밖 own phase는 mask8, 조회 부재/미확인은0으로 제한하며 원시 값을 내보내지 않는다.

[공개 hash-helper 계약](https://docs.kernel.org/bpf/map_hash.html)과
[upstream v7.0 check_flags](https://github.com/torvalds/linux/blob/v7.0/kernel/bpf/hashtab.c#L1081)는
NOEXIST와 기존 key의 EEXIST 의미를 대조하는 근거다. 이를 설치 Ubuntu kernel binary와 동일하다는
증거나 실제 자원 종류/물리 상태의 근거로 쓰지 않는다. 실제 errno는 원래 실행에서 직접 수집했다.

## 실제 결과와 해석 한계

기존 helper/namespace/node/boot UID·현재 exec 권한·Ready4/원래 DB UID·RO host root·고정
kernel7.0.0-1019-nvidia/driver580.178.04/module SHA/build-id/srcversion·normal ftrace8을 확인했다.
기존 자기 child/import 승인에 대한 변경분은 **동일20hook**에서 임시 map/FD1을 추가한 것뿐이다.
새 hook symbol·host 파일/Pod/RBAC/mount/OS/제품/DB 변경0이다. 합계76 trace FD·같은 자기16KiB
비연속 메모리·부모 root2/child root1·child 새 control/GPU FD2/import1이고 수신 FD는 먼저 닫는다.

처음 reason-only source는 정상 종료에서 object_insert1/nested_create4로 나뉘었다. 해당 원문과
실행 source를 별도로 보존한 뒤 errno/phase를 보강했다. 최종 두 실행은 새 private 목적지의
정상/SIGKILL이며 각20 module SHA가 최종 source와 일치한다. 두 remote terminal은 모두1이다.
원래 Python traceback의 이미 주소 비출력 snapshot 보존이지 guard bypass/성공 결과가 아니다.

| 최종 원래 실행 | OS errors | object_insert | 실패 뒤 동일 key의 own phase | nested_create |
| --- | --- | --- | --- | --- |
| 정상 child 종료 | 5 | 1회, errno17(-EEXIST), exact | mask2, phase1 | 4회 |
| 원래 child SIGKILL | 3 | 1회, errno17(-EEXIST), exact | mask2, phase1 | 2회 |

오류 합계가 sidecar와 정확히 같다. 이 두 실패는 allocation-status/ENOMEM 분류가 아니라 원래
NOEXIST 객체 삽입 시의 기존 key 충돌이다. phase1은 **관측 map에 create가 남아 있었다**는 뜻이지
GPU/메모리가 물리적으로 살아 있었다는 뜻이 아니다. 실패한 update와 뒤의 key lookup은 하나의
원자 동작이 아니므로 같은 원래 세대라고 증명하지 못한다. free-return 진행 phase2(mask4)를
관측한 것도 아니며, 조회 사이의 경쟁을 완전히 배제했다는 주장도 하지 않는다.

코드상 실패한 create-return은 원래 thread frame을 지우지 않고 거절한다. LOCAL에서는 같은
thread의 후속 create가 nested_create로 거절되는 경로와 phase1/2 충돌·ENOMEM 대조를 재현했다.
하지만 실제 합계는 per-thread 순서 이력이 아니므로 실제4/2 전부가 이 충돌 이후 같은 TID에서
파생됐다고 단정하지 않는다. EEXIST key의 자원 종류·같은 세대·양성 파괴/free 경로는 미입증이다.
이전 typed RW-lock/compiled inline 결과는 후보 근거이지 이번 원래 key의 귀속 증명이 아니다.

정상 OS170/171/170/169·pending1/errors5, SIGKILL171/172/171/170·pending1/errors3과 원래 거절을
그대로 보존했다. 기존 typed import1/page1/DMA2·exact backing link1/unlinked SGT1은 부모 참조가
모두 사라져도 유지됐다가 child 종료 뒤 같은 release1/free1/unmap2를 보였다. typed 오류/20hook
missed0·trace76FD/export2FD/child·socket·pidfd 정리다. 이를 전체 target/물리 반환·비영 정산으로
올리거나 OS key를 임의 삭제/대체/phase 변경하지 않는다. heap/cache 추정 제외·heap-zero 새 gate0이다.

## 최종 검증과 보존

관련34파일 **2183 수집/2183 실행/2183 통과·신규106**·경고 총17회(8 shard)·실패/오류/skip0·collection/JUnit exact·source1664 전후SHA 일치/기존1657 불변·전체0다.
신규106은 위치별 실패·u32 status와 errno/OR·phase1/2/미확인·EEXIST/ENOMEM·frame latch·
foreign/empty restart/누락·stable sum·닫힌FD·16FD/29부분 setup·CFG·기본36SHA와 원래 probe
실패/정리를 확인한다. TEST ARRAY 초기화·실패 frame의 동일 TID·free 진입/복귀 PID fixture를
수정한 예비 수치는 최종에 합산하지 않는다. reason-only 회귀2169는 child8개/JUnit은 종료했지만
보강 중 source SHA 검사가 거절해 최종 집계에서 제외했다. 최종2183은 새 collection/실행과
전후 동일 source다. 실제 전체 probe 거절은 LOCAL 성공 수와 분리한다.

정적7개 명령/실제 exit code는 증거 verification에 기록한다. 사후 공식 사용자 TLS GET·Ready4/
restart0/runtime15 SHA·원래 Secret 비release/PVC/DB UID·node boot/helper·Unknown180µC/
Credit 차단/예약active·source0/report없음/releasefalse를 확인했다. 35DB/운영SQL 접촉0·로컬 DB는
새 /tmp만·SQL001..062/uv.lock/원본11/동결/역사적 서명/민감 dump/oldGap 보존이다. RC 고정 source
후 전체 회귀는 남으며 이번 전체 수집/실행0이다.

## 다음 필수 개발·시험

다음 **P1-O3/R2:** 같은 충돌 key/원래 세대를 기존 typed 양성 파괴·고정 binary의 공개 free 경로에 연결한다. RW-lock/cache·물리 잔존·free-return gap으로 추정하거나 map 강제 삭제로 통과시키지 않는다. 세대 안전한 실패/경쟁/재시작·전체 target/원래 S1/current/end/fence/완전 host FD-VMA→실제 user GPU/raw/archive/headACK/기존 중앙 비영 정산·다중노드→같은P2/P3/RC·고정 source 전수로 이어간다. oldGap/Unknown 소급 해제0다.
