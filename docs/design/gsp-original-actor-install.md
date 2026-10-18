# 원래 GSP actor와 공식 설치 연결

2026-10-19 KST·개발 v0.741·schema062 유지. P1-O3/R2의 구현 증분이다. [이전 relay](gsp-observation-relay.md)와 [owned loader](gsp-owned-origin-loader.md)를 재사용한다. 실제 Spark/ARM 부착이나 물리 반환·GPU 정산을 로컬 시험으로 대체하지 않는다.

## 고정 설치 선언과 prospective 시작

공식 complete/actual-member/pending 선언의 선택 항목 `gsp_origin_observation`은 정확한 `runtime-original-gsp-allocation-origin/v1` 한 값만 받는다. 기존 `target_driver_observation`과 같은 retained actor가 필수다. 기본값은 항목 부재이며 None/False/provider·함수/주소/FD/epoch 입력은 받지 않는다. 전체 선언 hash·현재 권한·원래 creator·중앙 usage/release 경로는 그대로다.

예약 전 driver probe는 exact module/public send·port·copy symbol과 현재 traceable `os_mem_copy [nvidia]`를 읽기 전용으로 확인하고 주소를 버린다. 부적격 trace 후보를 예약 후에만 발견하지 않도록 한 것이다. 이 검사는 hook/BPF FD·private-map RUN·S1·source·GPU reservation을 만들지 않는다. `capture_ready/ALL_readability_verified/physical_authority=false`이며 **기존 필수 ALL 검사**를 그대로 수행한다. 실제 verifier/CPU/context/worker/누락/FD 정리는 별도 수용한다.

공식 prepare는 기존 driver capture→원래 allocator의 Attempt/device allow/Open→GSP Begin/설치/Ready/atomic arm→기존 capture retain 순서다. GSP 설치는 durable Open 후지만 native Create/Start 전이다. 이미 Open을 만든 뒤 설치가 실패해도 Unknown/claim/Credit을 임의 해제하지 않는다. 원래 객체를 부분 설치 전에 보관하고 worker 재시작이나 재요청으로 새 actor·source·epoch를 만들지 않는다. Ready 뒤의 실제 sample은 명시적 `retain_gsp_origin` 한 번이며 이른 phase0/빈 관측을 자동 state polling으로 소비하지 않는다.

## actor와 S1의 lock 분리

원래 `OriginalTargetTraceActor` 한 FD 스레드와 기존 rendezvous를 쓴다. `gsp_actor_port.py`는 고정 prepare/install/arm/sample/links/close만 전달한다. actor 안에서는 원래 PID/TID/root/boot/module과 fixed scope의 boot/cgroup/level·자기 resolved send를 검사하고 자기 FD만 조작한다. 새 actor·다른 scope/주소·재구성 port·임의 operation을 채택하지 않는다.

creator metadata/authority lease·현재 중앙 권한과 전체 S1 쓰기는 **대기 중인 원래 호출자**가 수행한다. mailbox에 권한 callback이나 S1 writer를 넘겨 actor가 그 lock을 다시 잡게 하지 않는다. FD-thread의 current는 현재 요청의 rendezvous만 기다린다. 설치 요청의 취소된 rendezvous를 trace에 영구 보관하지 않고, 다음 arm/sample 요청에 맞춰 동적으로 연결한 뒤 요청 종료 시 제거한다. 원래 actor가 죽으면 대체하거나 지연만으로 새로 시작하지 않는다.

샘플 전 current/CPU·owned metadata를 검사하지만 이미 읽은 raw 뒤에 actor-side current를 추가하지 않는다. 그러면 원래 caller가 Raw를 내구 보존하기 전에 철회 때문에 bytes를 잃을 수 있다. 복사 후 현재성은 기존 recorder가 판정해 Raw→ScopeLost/Gap으로 보존한다. 원문/112byte prefix는 이전과 같고 params[]·private map stamp·host 주소 export는 늘리지 않는다.

## 실패·경쟁·terminal cleanup

GSP 실패는 자기 diagnostic만 sticky로 종료하고 관계없는 기존 RM/UVM actor 이력을 강제로 지우지 않는다. 기존 strict coverage/누락 규칙은 바꾸지 않는다. 한 Ready 뒤 atomic arm, 한 소비 Read 뒤 Raw이며 응답 유실·동시 worker 재요청은 같은 커밋 bytes만 재생한다. no-rearm·head CAS·같은 source/key/epoch·불변 End/별도 Cleanup은 그대로다.

공식 원래 owner의 terminal close는 그 원래 GSP FD부터 정리한 뒤 기존 actor/old traces를 닫는다. 새 `_dispose`는 내부 exact-owner cleanup이며 stale RPC가 고를 수 있는 관측 종료 경로가 아니다. Planned를 꾸미거나 native/GPU를 중지하지 않는다. journal/서명 admission이 사라져도 지역 owned FD 정리가 먼저이며, 기록하지 못한 End/Cleanup은 성공으로 표시하지 않는다. 같은 owner의 저장소 접근 복구 뒤에는 저장된 cleanup 결과만 추가하고 numeric FD를 재시도하지 않는다. metadata worker restart는 terminal close와 다르다.

## 검증과 실제 수용 경계

최종 **20파일640수집/실행/통과·신규40 포함·실패/오류/skip0·warning41·26명령 actual exit0**이다. 전체 **697파일22250수집만·최신 전수 실행0**이며 이전504·중간33·3통과를 합산하지 않는다. [봉인 검증](../evidence/gsp-original-actor-install-2026-10-19.json)의 audit31b412 exit0은 JUnit/114원문 참조/source1741 전후·이전1728불변/8보정/신규5·원본11/보존45·기본 actor5조건 결과/정리 및 두 scope의 GSP bytecode/초기 map 동등성을 대조했다.

초기 stage28통과/3실패는 TEST가 기존 context stub의 가상 TID를 실제 FD 스레드 ID처럼 비교해 발생했다. 실제 thread.native_id로 구별했고 생산 소유권 검사는 낮추지 않았다. 보정 뒤3통과·초기 정적 오류는 별도 보존이며 최종 source 결과에 합산하지 않는다. source 검토에서 설치-request의 취소된 rendezvous가 trace에 남을 수 있는 경로를 찾아 요청별 dynamic current로 보정했으며 이를 실행한 red로 표시하지 않는다.

로컬 kernel/syscall/module/환경/GPU 입력은 TEST다. 실제 crypto·S1/SQLite·retained threads/rendezvous를 사용해 FD 소유 스레드와 S1/권한 호출자를 분리하고, post-map 철회·소비 Read 응답 유실·동시 replay·terminal journal 장애 정리를 시험한다. 기존 fixture의 가상 TID와 실제 thread.native_id를 구별하며 가상 신원을 실제 ARM pt_regs 문맥 증거로 쓰지 않는다. 최종 수집/실행/통과·초기 실패·source/보존 hash·원문 근거는 status와 별도 검증 자료를 따른다.

실제 클러스터는 UID·node boot/kernel/arch/runtime/driver **label**·기존 helper UID/재시작·exec 권한의 읽기4건만 대조했다. namespace/노드/helper UID와 Spark boot는 이전 대상과 같고 Ready3·기존 Spark helper Running/restart2·exec SSAR yes다. driver label은 loaded module 검증이 아니며 allocatable GPU1은 idle/반환 증명이 아니다. 실제 exec·전달/host/hook/RPC 메모리/GPU/DB35·중앙 제품 source/Unknown/정산 변경은 없다. 새 table/key/source/journal/회계기도 없다. original native 키의 독립 인증·성공/generation·전체 allocation/end/fence/host FD-VMA·physical/회계 권위는 아직 입증하지 않았다. 제품718·Unknown180/source196/oldGap 본체를 새로 재검증하거나 해제하지 않는다.

다음 P1-O3/R2는 owner-loss 전에 outbox로 복사하지 못한 원문의 기존 signed bootstrap/S1 읽기 전용 recovery와, 새 고정 코드의 실제 ARM verifier/full pt_regs/x19/LR·CPU/worker/link/miss/FD 및 기존 source 전달 적격화다. 실제 직전 현재 node/boot/module/helper/workload·권한과 OS-copy/cgroup/112byte/control RUN의 추가 영향을 기존 승인 범위와 대조한다. 완료한 V6 전달/추가4hook·OS·과거 전수 반복이나 notrace/protection 우회는 하지 않는다.

이어 같은 실제 사용자GPU/LWS·독립 whole allocation/end/fence/FD-VMA·기존 중앙 비영 usage/release/원장/Credit·지원 다중노드 결과/진척·ETA/중지/drain→동일 설치P2 offline/TLS/분리DB/migrate→owner bootstrap→check/API·CLI·worker/제한 자격·복구→고정P3 장애/경쟁/upgrade/민감 backup·restore/source 철회/RPO·RTO/runbook/RC다. 안정 source 전수·새 payload/같은 설치 수용이 남고 첫 배포판은 미완료다.
