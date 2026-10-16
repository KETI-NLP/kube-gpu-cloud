# v0.661 — 잔여 RM OS 요청 크기 식별·주소 비출력 대조

기준 `1f70ce7` / schema062. 제품 source7b63306/image657 유지.
[검증 증거](../evidence/rm-os-request-sizes-v0661-2026-10-16.json).
P1-O3/R2의 잔여 자원 귀속을 좁히는 진단이며 실제 사용자 GPU/전체 반환/중앙 정산 수용은 아니다.

## 계약·구현

기존 `instructions`에 명시적 `rm_block_sizes=True`만 추가했다. RM/all-RM에만 허용하며
기본 RM624/UVM8개와 기존 all-RM4개 bytecode SHA는 이전과 정확히 같다. 기존 wire/S1/
actor/ALL·physical issuer·중앙 usage/release·원장/Credit/SQL은 변경하지 않았다.

새 `RMOSBlockSizeTrace`는 같은 current/boot/module/cgroup·owned FD/link backend를 재사용한다.
공개 `os_alloc_mem(void **address, NvU64 size)`의 진입 시 요청 크기를 thread map24 bytes에
고정하고 성공한 원래 output block의 object map16 bytes에 붙인다. 반환 register나 private
object 내용을 size로 해석하지 않는다. 정확한 block의 free 진입/복귀와 다른 thread 정리는 유지한다.
메타데이터 map 형식만 명시적으로 다르며 기존 기본16/8 bytes와15FD는 바꾸지 않는다.

원래 자기 map의 `BPF_MAP_GET_NEXT_KEY`만 읽기 전용으로 추가했다. 키는 bounded supervised
observer 내부 메모리에서 잠시 다루며 원문/보고/로그에 주소를 출력하지 않는다. 출력은 요청
크기·phase별 개수다. before/after counter 동일·pending 개수·free-entered 개수·현재성을
대조하고 순환/용량1024/lookup 유실/변경/ABA/누락/오류/불완전 create는 재시도 없이 거절한다.
phase `allocated`는 해당 OS block의 free 진입 미관측을 뜻하며 GPU가 사용 중이라는 뜻이 아니다.
비권위 값은 항상 false이고 새 release gate나 heap-zero 조건을 만들지 않는다.

## 실제 결과와 해석 한계

기존 승인 Spark helper/node/boot/현재 권한·제품 Ready4를 다시 확인했다. 기존660 운영자
도구의 부모 trace만 새 size trace로 대조하고 child는 동일 자기 root2·16KiB NO_MAP sysmem
요청1/duplicate1·정상 FD 등록/단회 정리를 수행했다. 부모15+child30 일시 trace FD·원래
CPU child/pidfd/pipe 수는 같고 새 host 파일/Pod/RBAC/mount/상주 observer/OS/배포/DB SQL은 없다.
GPU VA/channel/mmap/연산/reset·외부 FD export도 없다. 자기 metadata/sysmem/BPF 효과는 있다.

같은 부모 map은 child root/FD 정리 뒤 살아 있는 barrier와 정상 exit0·원래 pidfd 확인 뒤 모두
**130 생성/128 free 복귀/pending2**, 요청 크기 **40 bytes × 2, phase=allocated**였다.
부모/child hook12개의 kernel/BPF missed0·오류0, 자기 root/FD·trace/pidfd/pipe 정리 완료다.
child 내부의 기존69/68/pending1과 부모의 더 이른 capture는 다른 범위이며 합산하지 않는다.
수명/size 대조 terminal0이나 OS-block balanced=false·physical/execution/accounting=false다.

40은 allocator의 **요청 인자**다. 실제 물리 메모리 크기·GPU 메모리 양이나 자원 종류가 아니다.
vendor `os-interface.c`는 내부 padding/할당 경로를 처리하며 nvport wrapper의 tracking/header
여부도 build와 관련된다. 같은 크기의 서로 다른 객체가 가능하므로 source 후보를 찾았다는
이유만으로 해당 실제 block의 귀속을 확정하지 않는다. 보조 cache/metadata 추정 제외나
GPU 누수 단정·새 host-heap-zero gate·부분 ALL fallback은 하지 않았다.

## 시험·검토·보존

최종 관련10파일 **745 수집/745 실행/745 통과·신규82**, 경고2·실패/오류/skip0,
collection/JUnit exact·JUnit3.357초·source1640 전후SHA 일치/기존1636 SHA 불변이다.
기존2파일(core generator·TEST VM map 크기 hook) 보정+새 module/test2파일이다.
요청 NvU64 경계/진입-복귀 분리·동시 thread·foreign cgroup·중첩/ABA/실패/누락·기본12SHA·
CFG·map 형식 변경/재시작·28개 부분 setup·열거 변경/순환/용량/lookup/철회/ENOENT를 검증했다.
82개 신규 BPF/counter 긍정은 TEST 포트이며 실제 kernel 증거로 합산하지 않는다.
예비257 통과는 최종과 분리했고 전체 프로젝트 수집/실행은0이다.

후속 같은 설치의 공식 사용자 TLS GET에서 Ready4/restart0/runtime15 SHA와 원래
Secret non-release/PVC/DB UID/node boot/helper를 확인했다. ExecutionUnknown6/예약 active·
Unknown180µC/Credit 차단·source0/report 없음/release false를 보존했다. 운영 SQL/보존35DB
접촉0·SQL001..062/uv.lock/원본11/동결/서명/민감 dump·oldGap 보존이다.

## 다음 필수 개발·시험

P1-O3/R2: 40-byte 크기만으로 분류하지 말고 공개 호출 경계·정확한 vendor source/build의
독립 근거로 실제 block의 종류/귀속을 연결한다. 요청 크기와 물리 자원·보조 metadata를
구분하고 target shared/export/preexisting/pool/deferred/DMA 완전성과 누락/경쟁/재시작을 검증한다.
동일 user grant 전 capture/GPU/S1/raw/archive/headACK/current·독립 end/fence/완전 host
FD-VMA→기존 중앙 비영 정산→다중노드 학습/추론·진척/ETA·중지/drain→같은 P2 공식 여정/
복구→P3 장애·복구/runbook/RC·고정 source 전체 회귀는 남는다. 첫 배포판은 미완료다.
