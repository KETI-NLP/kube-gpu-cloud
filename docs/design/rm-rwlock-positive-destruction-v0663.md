# v0.663 — 같은 RW-lock 파괴 양성·compiled free 경계 확인

기준 `ee39f27` / schema062. 제품 source7b63306/image657 유지.
[실제/LOCAL 증거](../evidence/rm-rwlock-positive-destruction-v0663-2026-10-16.json).
이 증분은 자기 RW-lock 진단의 원인을 닫는다. 사용자 GPU/전체 물리 반환·중앙 비영 정산은 아니다.

## 구현과 원래 경계

기존 generator에 명시적 `rm_rwlock=True`만 추가했다. RM624/UVM/all-RM/size/caller의
이전 **20개 bytecode SHA를 보존**하며 다른 mode와의 조합은 거절한다.
새 `RMRWLockTrace`는 public `void *os_alloc_rwlock(void)`의 원래64-bit 반환 포인터와
동일 `os_free_rwlock(void *)`의 진입/복귀를 연결한다. 크기/호출 이름으로 객체를 추정하지 않는다.
별도 output**/NV_STATUS ABI로 해석하지 않고 null 반환·중첩·중복·용량1024·누락·ABA를 거절한다.

같은 transient map에 phase1(생성)/2(free 진입)/3(양성 free 복귀)를 보존한다. phase3 뒤 같은
주소를 자동 재채택하지 않는다. 이는 제한된 자기 실험의 이력이지 장시간 workload의 일반
address-generation 해결이나 durable source/journal이 아니다. 모든 비권위 값은 false다.

새 운영자 전용 `RMOSRWLockComparison`은 기존 OS/caller 관측과 typed 관측을 함께 시작한다.
같은 원래 map들의 키는 내부에서만 비교한다. stable snapshot·phase 개수·현재성·네 hook
identity/missed를 재검사하고 exact pointer 일치 개수만 보고한다. 두 count나40-byte 크기가 같아도
키가 다르면 일치로 처리하지 않는다. 원래 OS pending counter를0으로 덮어쓰거나 이력을 지우지 않는다.
부분 setup·철회·경쟁에도 같은 owned FD만 단회 정리하고 재시작/새 observer로 재채택하지 않는다.

S1/actor/ALL/physical issuer·source/key·중앙 usage/release/원장/Credit/SQL은 변경하지 않았다.
이 비교를 새 물리 반환 gate나 host-heap-zero 조건으로 사용하지 않는다.

## 실제 결과와 원인

기존 승인 helper/node/boot/RO host root·현재 권한·Ready4를 대조했다. 같은 선택 cgroup의 자기
CPU child1/root2/16KiB NO_MAP sysmem duplicate1이며, 부모 OS15+typed15/child30으로 일시
FD60개다. 추가15FD는 정상 공개 lock wrapper4hook과 자기 map뿐이다. 새 권한/host 파일/Pod/
RBAC/mount/상주 observer/OS/제품/DB 변경·GPU VA/channel/mmap/연산/reset/export는 없다.

child가 root/FD를 정리하고 **아직 살아 있는 barrier**에서 이미 다음 양성 결과를 확인했다.
정상 exit0·원래 pidfd 뒤에도 같은 결과다. 종료/timeout/404/관측 부재를 반환 근거로 쓰지 않았다.

| 같은 원래 관측 | 생성/반환 | free 진입/복귀 | 결과 |
| --- | --- | --- | --- |
| OS 함수 hook | 130/130 | 128/128 | 원래 pending2 그대로 보존 |
| public RW-lock wrapper | 2/2 | 2/2 | typed pending0·양성 파괴 이력2 |
| 두 원래 map의 exact pointer 비교 | — | 양성 파괴2와 일치 | OS pending2 모두 일치·미일치0 |

부모8/child8 hook kernel/BPF missed0·오류0·원래 coverage 유지·자기 root/GPU/control FD·
trace/pidfd/pipe 정리 완료다. 따라서 **이번 실행의 OS pending2를 실제 잔존/누수로 해석할 수 없다.**
반대로 모든 GPU 자원/DMA 반환이 입증됐다는 뜻도 아니다. child 내부69/68/pending1과 부모의
더 이른 관측은 별도 범위로 보존하며 과거 Gap/Unknown을 소급 수정하지 않는다.

독립 읽기 전용 검사에서 원래 root-owned module FD의 고정 SHA와 원래 root-owned objdump FD를
유지했다. 같은 `os_free_rwlock` compiled body의 direct/tail relocation과 direct branch 심볼은
`kfree/vfree`, indirect branch0·`os_free_mem` call 없음이다. source상 `os_free_mem` 호출이 이 build의
wrapper 내부로 반영돼 그 심볼 경계를 통과하지 않는 것을 확인했다. 소스만 보고 inline을 추정한
것이 아니라 **typed callback 양성+같은 포인터+고정 바이너리 대조**를 구분해 기록했다.
raw asm/절대 kernel 주소/자격은 출력·저장하지 않았다. 이 결과는 해당 build/두 객체의 해제 경계다.

## 최종 시험과 보존

관련12파일 **904 수집/904 실행/904 통과·신규79**·경고2·실패/오류/skip0,
collection/JUnit exact·JUnit3.536초·source1644 전후SHA 일치/기존1641 SHA 불변이다.
기존 generator1 보정+새 module/test2다. 기존 기본20SHA·public64-bit 반환/null/void free·
동시 thread·foreign scope·양성 phase3/중복/재사용·누락/용량/CFG·28부분 setup·원래 map
읽기 실패/철회/경쟁·같은 개수/다른 키 거절·비권위/원문 보존을 검증했다.
신규 BPF/counter 긍정은 TEST와 실제를 구분한다. 초기388pass/24fail은 TEST syscall port의
기존 mem 함수 이름을 lock 함수로 고정하지 않은 문제였고 port만 보정했다. 예비70 통과를
최종에 합산하지 않는다. 전체 프로젝트 수집/실행0·RC 전수 통과를 주장하지 않는다.

후속 같은 설치 공식 사용자 TLS GET은 Ready4/restart0/runtime15 SHA·원래 Secret non-release/
PVC/DB UID/node boot/helper·ExecutionUnknown6/예약 active·Unknown180µC/Credit 차단·source0/
report 없음/release false 보존이다. 운영 SQL/보존35DB 접촉0·SQL001..062/uv.lock/원본11/
동결/서명/민감 dump·oldGap을 보존했다. 첫 배포판은 미완료다.

## 다음 필수 개발·시험

RW-lock 미스터리를 같은 idle 실험/종료 대기로 반복하지 않는다. P1-O3/R2는 지원 build의
**실제 GPU target/shared/export/preexisting/pool/deferred/DMA**와 compiled 관측 경계를 검증하고,
원래 user grant 전 capture→GPU/S1/raw/archive/headACK/current·독립 end/fence/완전 host FD-VMA를
같은 실행에서 수용하는 것이다. 이 host 동기화 객체 진단이나 부분 ALL 목록을 전체 반환 권위로
승격하지 않는다. 이어 기존 중앙 비영 정산/다중노드 학습·추론·진척/ETA·중지/drain→같은
P2 공식 사용자 여정/복구→P3 장애·복구/runbook/RC·고정 source 전체 회귀다.
