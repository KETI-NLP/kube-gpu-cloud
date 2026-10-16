# v0.645 — 원래 UVM 파괴와 지원되는 deferred wrapper 수명 연결

기준 `7ee2256` / DB schema062. [증거](../evidence/target-uvm-deferred-lifecycle-v0645-2026-10-16.json).
P1-O3/R2의 지연 정리 관측 보정이다. **실제 사용자 GPU·원래 pilot S1·전체 반환·중앙 정산·첫 배포판 완료는 아니다.**
OS/펌웨어 새boot와 노드 복귀는 v636/v637에서 이미 수용됐다. 동일 확인을 다시 요청해 개발 대기로 삼지 않는다.

## 계약과 기존 경로 재사용

설치의 closed 필드 `target_driver_observation`에 명시적 `runtime-original-target-driver-lifecycle/v2`를 추가했다.
v1과 필드 생략의 기존 기본 동작을 보존한다. tenant/CRI 요청이 선택하는 권한이 아니며,
independent/member/bound 선언과 원래 capture·actor에 같은 profile을 고정한다. 중간 v1/v2 전환이나
상실된 capture의 재채택을 거절한다. 기존 deadline→capture→grant/Open→signed `GPUDriverObservation` 순서,
원래 creator/GPUMap·cgroup inode/ancestor·시작 head/현재 권한·동일 locks·불변 이력을 재사용한다.
actor는 고정 state/coverage/own-close만 처리하고 journal·권한 callback을 받지 않는다.

v2는 기존 RM 후보4개 hook을 유지하고 UVM의 create/destroy/deferred 진입·복귀6개 hook을 사용한다.
원래 raw에 `UVM_release`의 `deferred_entries`, `deferred_returns`, `retired_objects`를 추가하고
정수·상한·단조성·동일 capture·hook/link/program 신원과 누락0을 검사한다. 여섯 authority 필드는 계속 false다.
새 source/key/SQL/상태 권위/회계기·임의 반환이나 Unknown 해제는 없다.
기존 ALL inventory·first-driver preflight·physical fact·독립 end/fence·중앙 usage/release/원장/Credit 조건을 낮추지 않는다.

## 정확한 객체와 지연 분기

새 agent `runtime_uvm_release_trace.py`는 원래 subtree에서 성공한 `uvm_va_space_create`의 공개 output**로
선택한 정확한 VA pointer만 private map에 보존한다. 다른 thread/CPU/cgroup의 destroy/deferred도 같은 pointer로 연결한다.
private 구조체 layout·stack·주소/offset 우회·다른 client 채택은 하지 않는다.

상태 map은88 bytes, thread key는 `[pid_tgid, closed-operation-id]`16 bytes/value16 bytes,
object value는40 bytes의 deferred/destroy 진입·복귀 및 retirement claim이다.
capture 전체1024객체·thread frame64·중첩8 상한을 두고 read/map/용량/중복/ABA/잘못된 중첩을 오류로 남긴다.
원래 PID/TID FD 소유 검사는 매번 유지하며 단회 진단의 main-thread 기본 제한은 바꾸지 않는다.
UVM21FD + RM15FD =36FD·10hooks다. partial setup/close는 자기 FD만 정리한다.

destroy 진입·복귀가 확인되고 deferred 진입·복귀가 일치할 때만 관측 map에서 객체를 retire한다.
deferred wrapper를 관측했다면 destroy 복귀 뒤에도 wrapper의 실제 복귀까지 pointer를 유지한다.
각 event flag와 retirement claim의 atomic FETCH_ADD로 경쟁 시 중복 retire를 막고,
aggregate return count를 완료 flag보다 먼저 갱신해 역전된 aggregate를 피한다.
관측되지 않은 deferred 호출을 timeout·FD close·Pod/API 부재로 보충하지 않는다.

**deferred-entry 자체가 누락되면 raw count만으로 동기 경로와 구분할 수 없다.** 이를 모든 누락을 counter가
검출한다고 주장하지 않는다. hook 신원/연속성·kernel/BPF missed0 검사가 필수이며 gap은 그대로 거절한다.
`retired_objects`는 이 관측 map의 수명 종료일 뿐 전체 GPU 자원 반환이나 fence 권한이 아니다.

exact580.178.04 source의 `uvm.c`186..278에서 PM lock trylock 실패 시 실제 VA destroy를 queue에
넘길 수 있고, deferred wrapper가 lock을 기다린 뒤 destroy하고 unlock하는 관계를 확인했다.
이번 실제 available_filter_functions 조회에서는 create/destroy/deferred만 지원되며
`uvm_release_va_space`, `uvm_release`, `__uvm_release`와 RM의 share 관련5함수는 노출되지 않았다.
FD-release hook을 요구하던 예비 prototype은 실제 hook을 열기 전에 폐기·보존했다.
보호 설정 변경/주소 우회나 deferred를 유도하기 위한 host power/suspend 변경은 하지 않았다.
RM root free와 공유 객체의 마지막 참조 파괴가 다르므로 전체 shared/export 반환은 여전히 미수용이다.

## durable terminal의 멱등 경로 보정

예비 S1 시험에서 durable `capture_closed=true` 뒤 예전 값과 같은 관측이면 append를 생략하면서
새 kernel 조회를 허용하는 결함을 발견했다. 기존 producer의 journal state에서 terminal을 먼저 검사해
재관측 전에 거절한다. v1 direct/threaded와 v2에서 조회 횟수·원문 불변/실패·자기 FD 정리·claim 보존을 확인한다.
현재 권한 검사는 그대로 수행하며 종료 후 허용되는 것은 원래 signed bytes를 읽는 retained 경로뿐이다.
pending 객체가 있어도 논리 end는 기록할 수 있지만 그 end는 물리 반환/FD cleanup 성공을 뜻하지 않는다.

## 실제 구성요소 결과와 영향

같은 Spark 새boot740756ad·kernel7.0-1019/driver580.178·기존 승인 root/hostPID·RO helper 자기 cgroup에서
RM root3개와 빈 UVM2개를 생성·다른 thread/CPU19에서 추가 생성·종료했다.
RM3/3/3/3·UVM2/2/2/2·오류0, UVM retired2·**deferred 진입0/복귀0**이다.
10hook 모두 kernel/BPF missed0·metadata pool2회/조회16회에도 같은 actor·join/36FD EBADF를 확인했다.
실제 kernel이 새 map/bytecode/deferred hook을 받아들였다는 증거이며 **실제 deferred 분기 실행 성공은 아니다.**
deferred/경쟁/누락·실패 interleaving은 LOCAL bytecode 시험에만 해당한다.

이번 intent는 support wrapper에서 직접 구성해 빈 VA/RM 효과를 명시했다. 실행된7모듈 payload/remote SHA와
후속 현재성 결과를 고정했다. terminal 보정은 해당7모듈 밖의 original S1 producer 변경이며 실제 helper
payload는 최신 소스와 일치한다. 시험/문서 변경만으로 actual을 반복하지 않는다.
GPU 등록/mmap/채널/메모리/계산/reset·다른 client 종료0·신규 CAP/RBAC/Pod/mount/host 파일/상주 observer/
OS/제품/DB/cgroup/power 변경0다. 후속 GET에서 Rancher Ready4·원래 DB UID/Ready/WS1·volume6의
WS1/Spark RW각1을 확인했다. desired3/degraded는 남으며 HA/RPO/RTO 수용은 아니다.

## 시험·보존·다음

안정화 source1613·관련21파일은 **1,022 수집·1,022 실행·1,022 통과**다.
collection/JUnit exact·JUnit830.588초·경고3·실패/오류/skip0·전후SHA 일치다.
기존 fork-denial 시험의 multi-threaded-fork deprecation을 포함해 실제 summary의 경고3을 기록했다.
문서/원본11 hash·OpenAPI·CRI proto·Ruff check/format·diff whitespace·보호 경로 불변의7개 검사도 exit0이다.
이전1330 통과나 예비 통과를 최신 소스 통과로 합산하지 않는다. 전체 회귀 수집/실행0이다.
기존11 source 보정·새2개·이전1600 SHA 불변이며 net 신규99개다.
예비 unsupported FD-release prototype은87실행/86pass/1failure(누락 진입과 동기 경로의 구분 불가),
지원 component70pass, producer79실행/78pass/1failure(terminal 멱등 결함), 보정 관련4pass는 각각 별도다.
첫 최종1019 수집은 결함 보정을 위해 정확한 pytest PID에 SIGINT·중단했다.
SIGINT 뒤 tmp_path teardown KeyError/exit1도 보존하며 이 실행은 최종 통과로 세지 않는다.
초기 VM state key 폭 오류도 제품 guard 완화 없이 시험 emulator에서 보정했다.
기존 offline Go module cache·새 private build cache·시험 자식 umask022/민감 parent077·새 /tmp PG만 사용한다.
35DB·SQL001..062·uv.lock·원본11·동결/native/역사 signed raw·민감 DB dump·oldGap/Unknown180을 보존한다.

다음 **P1-O3/R2**는 지원 범위를 고정한 target shared/export/deferred/DMA 완전성과 원래 end/fence·완전 host
FD/VMA의 적격 독립 반환 검증, 같은 실제 user grant 이전 capture→GPU→기존 S1/raw/archive/headACK/current 수용이다.
현재580 ALL/first-driver 미지원 gate를 생략하지 않고 이 구성요소를 자동 대체 권위로 쓰지 않는다.
이어 기존 중앙 비영 정산·다중 노드 학습/추론·진척/ETA·중지/drain→같은 설치 P2 공식 offline/TLS/분리 역할/
API·CLI·worker/복구→P3 runbook/RC·고정 source 전체 회귀로 닫는다. 선택 기능이나 추가 OS 강제교체를 늘리지 않는다.
