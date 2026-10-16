# v0.662 — 잔여 할당의 client RW-lock 생성 경로 실제 대조

기준 `a2f4313` / schema062. 제품 source7b63306/image657 유지.
[실제/LOCAL 증거](../evidence/rm-lock-call-provenance-v0662-2026-10-16.json).
P1-O3/R2의 호출 출처를 좁혔으며 사용자 GPU/전체 반환/중앙 비영 정산 수용은 아니다.

## 계약·구현·영향

기존 generator에 명시적 `rm_block_callers=True`를 추가했다. RM/all-RM/size가 모두 명시된
경우에만 허용한다. 기존 RM624/UVM/all-RM/size **16개 bytecode SHA는 그대로**다.
새 `RMOSBlockCallerTrace`는 같은 current/cgroup·owned FD/map/link를 재사용하며 thread96/
object88 bytes에 동일 할당 진입의 public `bpf_get_stack` helper67 결과를 붙인다.
max8 kernel frames·user-stack flag0·실패/zero/과다 길이 거절·빈 tail 초기화를 유지한다.
성공한 원래 output pointer와 묶고 return register/다른 thread의 frame을 채택하지 않는다.

주소는 일시 자기 map과 supervisor 내부 메모리에서만 다룬다. exact loaded build/boot·
원래 module text anchor·현재 `kallsyms`의 [nvidia] 구간으로 심볼 이름만 대조하며 외부 출력/
원문에 주소를 저장하지 않는다. alias는 보존하고 불명/외부/끝 경계는 unresolved로 남긴다.
ARM $d/$x와 GNU local data label은 구간 경계일 뿐 함수명이 아니다. 비함수 이름이 안전한
C 함수명 형식이 아니어도 경계를 버리지 않고 opaque로 보존하며 함수명으로 출력하지 않는다.
모든 호출 frame을 포괄한다고 주장하지 않고 `call_chain_complete=false`를 유지한다.

size reader에는 fixed decode/extra-field hook만 추가해 기존 size 결과를 보존했다.
현재성·원래 scope/owner·stable counter/pending/free-phase·누락·오류·용량·ABA·단회 정리는
유지한다. S1/actor/ALL/physical issuer/source/key·usage/release/원장/Credit/SQL 변경은 없다.

실제 전 기존 helper/node/boot/RO host root·현재 권한·Ready4와 승인 영향을 대조했다.
같은 선택 cgroup·부모15+child30FD·CPU child1/root2/16KiB NO_MAP sysmem duplicate1이다.
추가 관측은 제한된 kernel helper frame과 read-only module/symbol metadata이며 새 권한/
host 파일/Pod/RBAC/mount/상주 observer/OS/제품/DB 변경이 아니다. GPU 연산/VA/channel/
mmap/reset·외부 FD export도 없다. metadata/sysmem/일시 BPF 효과는 명시적으로 있다.

## 실제 결과·vendor 대조

최종 동일 source의 부모 map은 child가 root/FD를 정리한 live barrier와 정상 exit0·원래 pidfd
확인 뒤 모두 **130 생성/128 free 복귀/pending2·요청40 bytes×2**였다. 두 원래 block의
bounded call-chain은 모두 다음 생성 경로를 포함한다.

`os_alloc_mem ← portSyncRwLockCreate ← serverAllocClient ← serverAllocResource ← rmapiAllocWithSecInfo`

나머지 관측 frame은 증거에 보존했다. 부모4/child8 hook의 kernel/BPF missed0·오류0,
같은 부모 coverage 신원·자기 root/GPU/control FD·trace/pidfd/pipe 정리 완료다.
원래 child 내부69/68/pending1과 부모의 더 이른 capture는 다른 범위여서 합산하지 않는다.
수명/출처 대조 terminal0이나 OS-block balanced=false·physical/execution/accounting=false다.

고정 vendor source에서 server는 client entry용 `portSyncRwLockCreate`를 호출한다.
nvport의 생성/초기화 경로는 wrapper와 OS rwlock을 만들고 파괴 경로는
`portSyncRwLockDestroy → os_free_rwlock → os_free_mem`을 사용한다. 따라서 확인한 것은
**client RW-lock 생성 경로의 귀속**이지 전체 GPU buffer 반환이 아니다. wrapper/내부 OS
lock의 정확한 typed pointer 일치·파괴 완료와 compiled inline/free hook coverage는 별도 검증해야 한다.
compiler inline이나 실제 leak은 아직 입증하지 않았고, lock/cache 추정 제외도 하지 않았다.

후속 읽기 전용 점검에서 `os_alloc_rwlock`/`os_free_rwlock` 두 함수가 normal ftrace의
정확한 [nvidia] 이름으로 제공됨을 확인했다. **새 hook attach/해제 callback 검증은 아직 아니다.**
notrace 우회나 보호된 core 함수 hook을 제안하지 않는다.

처음 두 시도는 ARM mapping marker/GNU local data label 형식 검사에서 거절됐다.
constructor metadata 단계이므로 BPF/실험 child/GPU 효과0이며 원문을 보존했다. 실제 형식
대조 뒤 비함수 경계의 opaque 처리를 보정했다. 신원/누락/반환 검사는 완화하지 않았다.

## 시험·보존·다음

최종 관련11파일 **825 수집/825 실행/825 통과·신규80**·경고2·실패/오류/skip0,
collection/JUnit exact·JUnit3.514초·source1642 전후SHA 일치/기존1637 SHA 불변이다.
기존3 보정+새 module/test2이며 TEST VM은96-byte frame에 맞는 비중첩 map stride만 보정했다.
진입/복귀·동시 thread·helper 실패·누락/ABA·기본16SHA/CFG·28부분 setup·module reload anchor·
심볼 alias/return PC/불명/비함수 경계·주소 비출력·비권위를 검증했다. BPF/frame 긍정은 TEST와
실제를 분리한다. 초기330pass/1fail과 예비331/70/80은 최종에 합산하지 않는다. 전체 회귀0다.

후속 공식 사용자 API TLS GET은 제품4 Ready/restart0/runtime15 SHA·원래 Secret non-release/
PVC/DB UID/node boot/helper·ExecutionUnknown6/예약 active·Unknown180µC/Credit 차단·
source0/report 없음/release false 보존이다. 운영 SQL/보존35DB 접촉0·SQL001..062/uv.lock/
원본11/동결/서명/민감 dump·oldGap을 보존했다. 첫 배포판은 미완료다.

다음 **P1-O3/R2:** 공개 `os_alloc_rwlock` output과 동일 원래 block·`os_free_rwlock`의 양성
진입/복귀를 연결하고 compiled inline 및 중복 callback/누락/경쟁/재시작을 검증한다.
해제 callback 부재를 잔존으로 단정하거나 RW-lock을 임의 제외하지 않는다. 이어 target shared/
export/preexisting/pool/deferred/DMA 완전성·같은 user GPU/S1/raw/archive/headACK/current·독립
end/fence/host FD-VMA→기존 중앙 비영 정산/다중노드→같은P2/P3/RC·고정 source 전수다.
