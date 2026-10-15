# v0.644 — 공식 startup의 grant 이전 관측과 원래 trace 스레드

기준 `8b18f33` / DB schema062. [검증 증거](../evidence/target-driver-official-startup-v0644-2026-10-16.json).
P1-O3/R2의 공식 공급·수명 연결이다. 실제 helper 구성요소와 LOCAL original/S1/startup 시험을 구분한다.
**실제 사용자 GPU/원래 pilot S1·중앙 정산·전체 GPU 반환 수용이나 첫 배포판 완료는 아니다.**

## 실행 순서와 명시적 설치 입력

공식 first native 준비는 RPC worker에서 실행된다. v643의 main-thread 전용 관측을 단순 호출하면
grant 이전에 거절되고, main thread에 owner/current callback을 보내면 worker가 가진 creator/authority lock과 역전될 수 있다.
새 `runtime_target_driver_actor.py`는 **고정된 kernel 관측 FD만** 원래 전용 스레드가 소유하게 한다.
권한·원래 target/creator/GPUMap/cgroup·journal 검사는 기존 호출 스레드의 동일 metadata/authority lease 안에 남는다.
actor mailbox는 state/coverage/own-close와 고정 index만 받으며 외부 callback·경로·바이트코드·grant·journal 쓰기를 받지 않는다.

설치 execution 선언의 선택 필드 `target_driver_observation`은
`runtime-original-target-driver-lifecycle/v1` 문자열 하나만 허용한다. tenant/CRI 요청의 선택 필드는 아니다.
선택자 없는 independent 선언→현재 member 해석→bound execution에서 같은 값을 보존하고 기존 입력 해시/현재성 검사를 유지한다.
필드를 생략한 기존 AMD/다른 driver 경로는 그대로다. 지정했는데 지원하지 않거나 준비에 실패하면 조용히 생략하지 않는다.
기존 ALL inventory·first-driver preflight·physical fact·정산 조건을 우회하거나 다른 profile로 성공을 합성하지 않는다.

기존 `prepare_native`는 원래 root boundary→anchor/timer→동일 issuer 구성 후,
**device grant 이전**에 capture를 한 번 준비한다. 기존 allocate가 signed Open을 내구 기록한 뒤 같은 capture의 관측을 기존 S1에 남긴다.
시작/응답 유실·현재성 상실·metadata issuer 슬롯 유실은 원래 deny-only index를 보존하며 새 actor/maps/capture로 바꾸지 않는다.
capture는 grant/fence/전체 반환 권위가 아니고 모든 기존 authority false 필드를 유지한다.

## 스레드·재시작·종료 경계

기존 단회 RM/UVM 진단은 기본 main-thread 제한을 유지한다. 명시적 actor 경로에서만 최초 스레드 바인딩을 허용하며,
이후 각 syscall/close는 **같은 PID/TID**만 허용한다. actor는 기존 root/host namespace/boot/driver/module/build·CPU/link 누락을 계속 확인한다.
메타데이터 worker는 원래 map FD를 직접 사용하거나 다른 actor를 채택하지 않는다.
queue/lock/thread·scope 신원도 고정한다. 응답이 느리면 같은 thread/요청을 기다리고 취소·재전송·재생성하지 않는다.

기존 allocation-observe가 같은 capture를 먼저 관측하고 allocation-close/close-retired는 계획된 논리 종료를 먼저 기록한다.
이미 닫힌 capture의 반복 terminal 요청은 원래 signed end만 읽으며 새 관측은 거절한다. 누락된 issuer slot을 관측 생략으로 처리하지 않는다.
**논리 end는 kernel cleanup/물리 반환 성공이 아니다.** 후속 allocation/정산 경로는 여전히 독립된 기존 조건을 검사한다.
terminal append 뒤 trace close가 불확실하면 실패를 보존하고, 두 번째 idempotent close가 정상이어도 첫 불확실성을 지우지 않는다.

`restart_workers()`는 같은 actor를 유지한다. execution terminal `close()`는 worker drain 뒤 해당 원래 creation lease의 capture만 정리한다.
이 metadata cleanup은 새 논리 end를 만들거나 native를 stop/재개·반환·refund하지 않는다.
actor/부모 전체 상실 후 다시 붙는 guardian이나 자동 복구는 이번 구현이 아니다. 원래 Gap·claim/Unknown을 보존한다.

## 실제 결과

같은 Spark boot/kernel7.0-1019/driver580.178·기존 승인 root/hostPID·RO helper 자기 cgroup만 사용했다.
최종 동일 source에서 전용 원래 스레드가 여덟 hook/30FD를 보유하고 자기 RM root3개·빈 UVM2개를 생성/종료했다.
추가 생성·종료는 다른 thread/CPU19에서 수행했다. RM candidate3/3/3/3·UVM2/2/2/2·오류/각 hook 누락0이다.
메타데이터 pool을 두 번 새로 만들어16회 조회해도 같은 actor였다. actor join·own FD30개 각각 EBADF를 확인했다.
초기 성공 후 close 불확실성 latch/transport identity를 보정했으므로 초기 payload와 최신 payload를 구분·각 SHA/결과를 보존한다.

영향은 일시적 kernel hooks/metadata handles·자기 스레드 affinity뿐이다. 신규 CAP/RBAC/Pod/mount/host 파일/상주 observer·OS/제품/DB 변경0이다.
GPU 등록/mmap/채널/메모리/계산/reset/다른 client 종료0이며 빈 UVM VA/RM metadata 효과 자체는 명시한다.
이번 intent는 root-only label 대신 RM3/빈 UVM2와 root+empty-VA 효과를 명시한다.
다만 nested wrapper의 `channel_VASpace_memory_reset_or_setters=false` composite label은 안쪽에 그대로 상속됐다.
이 label을 빈 UVM VA 무효과의 근거로 쓰지 않는다. 원래 intent는 수정하지 않고 실행 remote SHA·명시된 empty FD2·실제 counter로 정정한다.
label만 바꾸기 위해 실제 metadata 객체 생성/종료를 추가 반복하지 않는다.
후속 GET은 Rancher Ready4/원래 DB UID·Ready·WS1/volume6 양 node RW각1 유지다. desired3/degraded는 여전히 남는다.

## 시험과 남은 수용

안정화 source1611·관련27파일 **1,330 수집·1,330 실행·1,330 통과·신규33**다.
collection/JUnit exact·JUnit1497.605초·경고3·실패/오류/skip0·실행 전후 source SHA 일치이며 전체 회귀 수집/실행은0이다.
기존9파일 보정·새3파일·이전1599 source SHA 불변이다. runner의 고정 경고 필드2는 실제 pytest summary3으로 정정해 증거에 표시한다.
기존 fork-denial 시험의 multi-threaded-fork deprecation이 추가됐으며 runner 원문/결과·JUnit은 덮어쓰지 않는다.
문서/원본11 hash·OpenAPI·CRI proto·Ruff check/format·diff whitespace·보호 경로 불변의7개 검증도 exit0이다.
신규33개는 actor·closed 선언/해석·grant 전 준비/유실·다중 worker·S1·기존 control/종료 순서를 다룬다.
첫48pass/5setup error는 신규 시험의 target fixture 오연결이었다. 기존 managed native fixture를 그대로 사용하도록 보정했다.
보정 중55pass/1failure는 independent TEST 입력에 이미 금지된 Pod 이름을 남긴 경우였고 fixture에서 제거했다.
제품 권한/입력/소유권 검사를 낮추지 않았다. 예비14·13·1 및 진단 통과를 최종 수에 더하지 않는다.
기존 offline Go cache와 새 private build cache·시험 자식 umask022/parent077·새 /tmp PG만 사용한다.
35DB·SQL001..062·uv.lock·원본11·동결/native/역사 서명·민감 dump·oldGap/Unknown180을 보존한다.

다음 P1-O3/R2는 이 공식 opt-in을 포함한 같은 실제 user group의 grant 이전 capture→GPU 실행→S1/raw/archive/headACK/current를 수용하는 것이다.
같은580.178.04 원문의 readonly 검토에서는 `uvm_release_va_space`가 PM lock 경합 때 실제 VA 파괴를 queue에 넘기고 반환할 수 있음을 확인했다.
반면 정확한 `uvm_va_space_destroy` 본문은 channel/range/GPU 정리와 queue/event flush·deferred list 처리를 포함한다.
이 source 관계는 현재 exact-pointer 관측이 필요한 이유이며 populated GPU/지연 분기의 실제 수용은 아니다. 이를 위해 host suspend/power 변경을 수행하지 않았다.
RM client의 자체 map 비움과 `serverFreeShare`의 마지막 참조 파괴도 별개이므로 root free만으로 shared/export 반환을 선언하지 않는다.
여전히 남은580 ALL/first-driver gate를 생략하지 않고, target RM/UVM 외 shared/export·kernel deferred/DMA와
원래 end/fence·완전 host FD/VMA의 적격 독립 반환을 입증해야 한다. 자기 helper/빈 VA/candidate count는 그 증거가 아니다.
그 뒤 기존 중앙 비영 정산/다중노드 학습·추론·진척/ETA·중지/drain,
동일 설치 P2 공식 사용자 여정/복구, P3 runbook/RC·고정 source 전체 회귀로 닫는다.
