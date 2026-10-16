# v0.672 — 원래 OS publication 세대와 typed RW 파괴 연결

기준 `8deb233` / 개발 v0.672 / schema062. 제품 source7b63306/image657은 그대로다.
[최종 실제·LOCAL 증거](../evidence/rm-publication-generation-v0672-2026-10-16.json). 첫 팀 배포판·사용자 GPU/반환·중앙 비영 정산은 미완료다.

## 계약·구현

이전 실패 뒤 phase1 조회만으로는 key의 원래 자원/세대를 식별할 수 없었다. 이번 명시적
`observe_rw_generation=True`는 `observe_os_failures=True`를 요구한다. 기존 단일 generator·
typed RW·OS 진단·hook/current/FD 정리를 확장하며, 기본36+기존 OS 진단4 bytecode SHA를
모두 보존한다. 새 release gate/source/key/회계기·S1/ALL·usage/release/원장/Credit/SQL 변경0이다.

전용 private ARRAY counter의 atomic FETCH_ADD로1024 이내 단회 표식을 예약한다. 실패 시에도
재사용하지 않는다. **OS NOEXIST publication 성공 후에만** 같은 원래 PID/TID의 RW-create
frame이 depth1이고 pair 슬롯이 비어 있을 때 public output pointer/표식을 전달한다. RW 복귀는
그 frame의 exact output과 current OS 행의 동일 표식/phase1을 대조한 뒤 private RW 이력을
NOEXIST로 만든다. 실패한 OS publication은 이전 표식을 새 RW frame으로 채택하지 않는다.
RW 파괴의 원래 진입/복귀는 기존 phase1→2→3이며 token을 유지한다. phase3 이력·기존 OS
key를 자동 교체/제거하거나 실패 frame을 reset하지 않는다. 이것은 주소를 세대로 간주하는 방식이 아니다.

OS 삽입 실패에서는 공개 errno17과 자기 OS phase1/nonzero token·같은 key의 RW phase3/
동일 token·OS 재조회 token/phase 불변일 때만 별도 연결 count를 더한다. 원래 errno/phase
sidecar와 오류 합계를 유지하며 모든 edge는 **원래 error increment/exit**로 돌아간다. 보고는
`post_failure_token_linked_positive_RW_free` 개수만이고 pointer/token/PID/FD/private driver 필드를
직렬화하지 않는다. typed free 진입만·표식 불일치·OS 재조회 변경/누락은 연결하지 않는다.

중요한 한계: **실패한 map update와 뒤의 조회는 원자 동작이 아니다.** 이번에 입증한 것은
실패 뒤 조회된 OS 행의 원래 성공 publication 세대와 RW 양성 free의 연결이지 실패 순간에
충돌한 행의 세대까지 원자적으로 식별했다는 뜻은 아니다. 실제 per-thread 전체 사건 순서도
수집하지 않았다. 조회 뒤 임의 delete는 CAS가 아니므로 다음 보정에서도 그대로 사용할 수 없다.

shared map은 OS owner가 한 번만 만들고 닫는다. RW는 원래 FD를 빌리며 별도 `_keep`/close하지
않는다. state/thread/object FD·link tuple drift, 재진입/닫힌 owner, setup 실패를 거절한다.
스냅샷 전후 raw RW counter·OS 오류 합계의 안정성을 대조한다. `RW_counter_guards_clean`은
오류0/entry-return 균형 표시일 뿐 전체 typed 이력이나 반환 권한이 아니다. RW 오류를 raw로
기록할 수 있어도 이를 clean/성공으로 바꾸지 않는다. 합성/native fake는 실제 권한이 아니다.

## 실제 승인 범위와 결과

기존 cluster/제품·system namespace/node/helper UID·boot·현재 exec 권한·RO host mount·
Ready4/원래 DB UID를 대조했다. 같은 kernel7.0.0-1019-nvidia/driver580.178.04/module SHA/
build-id/srcversion와 normal ftrace10을 확인했다. v671 대비 추가 영향은 **일시16FD·기존 v663에서
검증한 공개 RW wrapper4hook**뿐이며 합계92FD/24hook이다. bounded OS/RW 객체 map 각1024×16,
RW thread64×32/OS thread64×24·counter1×8·sidecar64×32다. 기존 자기16KiB NONCONTIGUOUS
NO_MAP·부모 root2/원래 child root1/import1/수신FD 먼저 close·정상/SIGKILL 두 순차 대조다.
새 host 파일/상주 observer/Pod/RBAC/mount/OS/제품/DB 변경·GPU 계산0이다.

첫 정상 대조 뒤 borrowed FD 신원 검사를 보강하고 원문과 당시 trace source를 별도 보존했다.
최종 정상/SIGKILL은 새 목적지에서 실행했으며 각22 module SHA가 최종 source와 일치한다.
앞선 로컬 wrapper 문자열 오류는 원격 실행 전 종료였고 실제 시험 횟수/성공에 합산하지 않는다.

| 최종 원래 실행 | OS 오류/거절 | 실패 뒤 동일 publication token의 RW phase3 | RW 생성/free/오류 |
| --- | --- | --- | --- |
| 정상 child 종료 | 5·terminal1 | 1회 | 2/2/0 |
| 원래 child SIGKILL | 3·terminal1 | 1회 | 2/2/0 |

두 경우 OS 오류는 object_insert EEXIST1 + nested_create4/2 그대로이고 OS pending1/errors5/3를
유지했다. 전체 probe를 성공으로 처리하지 않았다. 동일 원래 token의 typed 파괴가 확인된
현재 OS 행을 물리 잔존/누수로 해석하지 않지만 전체 GPU 반환으로도 올리지 않는다.

[v663 고정 binary 근거](rm-rwlock-positive-destruction-v0663.md)의 module SHA를 새 실제 preflight와
대조했다. 해당 compiled `os_free_rwlock`은 direct/tail kfree/vfree, indirect branch0,
os_free_mem call 없음이다. 이번에 disassembly를 다시 실행한 것은 아니다. 같은 build의 공개
free 경계가 일반 OS hook을 통과하지 않는다는 근거를 재사용한다. 다른 binary에 일반화하지 않는다.

기존 page1/import1/DMA2는 부모 참조/FD 종료 뒤 유지됐다가 child 종료 뒤 같은 양성 free1/
release1/unmap2가 관측됐다. exact backing link1/unlinked imported SGT1·24hook missed0·
각92 traceFD/export2FD/child/socket/pidfd 정리다. child 종료 자체는 반환 근거가 아니다.

## 최종 시험·보존

관련35파일 **2299 수집/2299 실행/2299 통과·신규116**·경고 총16회(8 shard)·실패/오류/skip0·collection/JUnit exact·source1667 전후SHA 일치/기존1658 불변·전체0다.
신규116은 성공 publication/표식 유일성·실패 시 표식 비채택·같은 key/다른 세대·phase1/2/3,
다른 thread/cgroup·여러 output·상한/재시작·확인 조회 사이 token/phase/삭제 경쟁·오류 합산·
40 기존 bytecode/CFG·58 setup 실패 지점·32FD 단회 소유권/정리·FD drift/누락 거절을 검증했다.
초기 TEST 배열의 두번째 state 초기화와 coverage 오류 주입 시점을 보정한 예비 결과는 합산하지 않는다.
관련 native port 성공은 합성이며 실제 kernel 실행은 위 두 원문으로 구분한다. RC source 고정 뒤
전체 회귀는 아직이며 이번 전체 수집/실행/통과0이다. 정적7개 실제 명령 결과는 증거에 기록한다.

사후 같은 설치 Ready4/restart0/runtime15 SHA·공식 사용자 TLS GET·Secret non-release/PVC/DB
UID/node boot/helper·Unknown180µC/Credit 차단/예약active·meter source0/report없음/releasefalse
보존을 확인했다. 로컬 DB는 새 /tmp만이며 보존35DB·운영 SQL 접촉0, SQL001..062/uv.lock/
원본11/동결45/역사적 서명/민감 dump/oldGap 보존이다. 실제 overlay는 제품657/ARM 설치 수용이 아니다.

## 다음 필수 개발·시험

다음 **P1-O3/R2:** 확인된 공개 typed free 경계를 원래 OS 수명 관측에 세대 안전하게 반영한다. lookup→delete를 CAS로 간주하지 않고 불변 실패 이력·재사용/겹침/누락/owner 상실/재시작·전체 target probe를 검증한다. 동일 귀속 진단 반복이 아니라 원래 S1/current/end/fence/완전 host FD-VMA→실제 user GPU/raw/archive/headACK/기존 중앙 비영 정산·다중노드→같은P2/P3/RC·고정 source 전수로 진행한다. oldGap/Unknown 소급 해제0다.
