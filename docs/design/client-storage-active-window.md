# 같은 64-link의 자기 공유 할당 단회 원문 수집

## 현재 — 고정 전달물·개발 호스트 내구 원문 인수 준비

2026-10-26 · 기준 `255e032c` · [별도 검증](../evidence/client-storage-active-packet-2026-10-26.json).

실제909 prefix를 다시 설치하지 않고 원래 설치물909/파일45·root stat/manifest SHA를 실행 전후 검사하는
**130,678바이트**의 공개 단회 전달물을 고정했다. SHA256은
`88add4931362ffdf7008a1b26a4b629f50be32c3cb71e2b12fa4295758b367e2`다.
원래 bootstrap launcher를 재사용하며 두 해석기(`rm_outer_close_decode`, `rm_root_free_decode`)만
설치물 대비 메모리 overlay로 허용한다. 기존 비활성 qualifier의 coverage 함수와 고정 활성 수집 script도
같은 새 Python 프로세스의 메모리에서만 읽는다. 설치/서비스/노드/DB·source/키 변경 경로는 없다.
이 해시와 whitelist를 이번에 Spark에서 검증했다는 뜻은 아니다. **전송/활성/GPU 시도0**이다.

원문 목적지는 개발 호스트의 owner-private/tmp뿐이다. 기존 `_write_new`의 O_EXCL/NOFOLLOW/
파일 fsync를 재사용하고 원래 directory FD에 상대 기록 → 디렉터리 fsync → 같은 파일의 전체 재읽기
바이트 대조를 마친 뒤에만 strict JSON/41-frame/기존 의미 decoder를 호출한다.
상위 symlink/`..`·비공개가 아닌 경로·부분 write/fsync/readback 오류는 해석하지 않는다.
기존/부분 파일은 덮어쓰기·삭제·재시작 채택하지 않는다. 권한 상실·해석 거절 뒤에도 이미 받은 바이트는 남는다.
이것은 시험 응답 파일이며 제품 S1/새 journal·Source 신원·물리/fence/회계 권위가 아니다.

응답은 준비 당시 고정한 cluster/node/boot 및 **synthetic** source/execution/capture UUID와 결속한다.
실제 자기 cgroup inode/level은 host의 원래 own-scope 검사와 응답의 제한된 Scope 형식으로 확인할 항목이며,
이 응답이나 임의 UUID를 실제 등록 Source/사용자 holder의 인증 원문으로 승격하지 않는다.
원문이 있어도 미관측/invalid semantics·원격 실패를 빈 성공 inventory로 처리하지 않는다.
`decoded=True`도 기존 diagnostic Inventory의 모든 physical/source/accounting=false 경계를 유지한다.

고정4351 repo파일 SHA와 별도 고정10개 임시 입력에서 **외부 임시 TEST 모듈1개 33수집/33실행/33통과**,
99phase·원래pytest exit0·경고2·6.49초/부모7.236초다. 기존 고정 collect의 TEST host/ioctl 포트에서
실제 report→원문 파일→기존 decoder를 연결했고, 전체 host 전달물의 개발 prefix 거절도 검사했다.
실제 Spark/BPF/GPU 양성은 없다. 파일/디렉터리 fsync 순서·재읽기·부분 기록·경로 교체·현재 권한 상실·
O_EXCL 경쟁·두 cold process의 옛 부분 파일 거절을 포함한다.
최초26의23통과/3실패는 strict JSON의 기존 `ProtocolError`를 TEST에서 `ValueError`로 기대한 오류다.
명시 예외를 보정하고 readback 경계를 보강한 뒤 최종33을 재실행했으며 초기 결과는 별도 보존/가산0이다.
초기 receiver와 현재 receiver SHA를 따로 보존했다. 공개 전달물 자체는 재생성하지 않았다.

감사 `/tmp/gp-active64-packet.5WzUhuNe/audit-result.json` SHA
`1ea8286b9a7b1245c828c2d2964a6f5e8cd4f76560dd4f551670dafb23a969b3`/33참조다.
기존 제품/scripts/tests는 변경하지 않았고 직전223의 코드 해시·감사29참조도 재검사했다.
직전223을 이번33에 가산하거나 전체 프로젝트 회귀로 보고하지 않는다.
새PG/35DB 접근·실제 cluster/host/DB/설치/전환0·SQL64/lock/원본11/동결45 보존이다.

**다음:** 별도 확인 중인 활성 범위가 확정되면 현재 대상/UID/boot/권한·설치물/영향을 먼저 대조하고
고정 전달물1회 → 전체 원문 내구 보존 → 기존 해석·실패/미관측 판정으로 이어간다.
원격 terminal 확인 전 같은 packet을 재전송하거나 timeout을 프로세스/자원 종료로 해석하지 않는다.
준비 기록의 `approval_received=false`/시도0과 과거 비활성 기록은 수정하지 않고 이후 실제 권한/시도를 별도 기록한다.
이 구성요소 시험 뒤에도 아래 필수 실제 user/source/S1·적격 backend/중앙 정산·P2/P3/RC 조건은 남는다.

## 이전 구현·시험 — 고정 수집 함수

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
