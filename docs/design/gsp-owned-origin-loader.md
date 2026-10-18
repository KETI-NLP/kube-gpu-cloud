# 원래 S1에 연결한 owned GSP 요청 관측 loader

2026-10-19 KST·v0.739·schema062. [기존 내구 raw](gsp-original-raw-journal.md)의 **P1-O3/R2** 증분이며 [검증 기록](../evidence/gsp-owned-origin-loader-2026-10-19.json)을 따른다. 실제 syscall을 수행하는 내부 loader와 원래 S1 연결 코드를 구현하고, IO를 TEST로 대체해 실패/경쟁/재시작을 검증한다. **실제 ARM verifier/full register 문맥·Spark 부착·observer source 인증·archive/headACK·사용자GPU/정산 수용은 아직 아니다.**

## 기존 경로와 시작 순서

[owned trace](../../packages/agent/src/gpu_platform_agent/gsp_origin_trace.py)는 기존 `_UVMTrace/_Trace`의 ARRAY/KPROBE/perf-link 생성·link/program/tag/UID/cookie/누락 검사·원래 FD 역순 정리를 재사용한다. return/entry 두 global event와 한328byte map, 고정 arm control program만 사용한다. pin/replace/FD 검색·수동 source/handle/주소·새 journal/key/table/회계기는 없다.

[원래 custody 연결](../../packages/agent/src/gpu_platform_agent/runtime_gsp_origin.py)은 정확한 원래 `OriginalTargetDriverLifecycle`에서 기존 raw recorder를 만들고 PID/TID→owner metadata→같은 authority lease 순서를 유지한다. 시작은 원래 Open/Ready와 현재 중앙 Owned/cgroup/module·head CAS를 요구한다. 실제 port는 ARM/root/PID namespace와 pinned module SHA/build/srcversion을 검사하고 kallsyms의 유일한 NVIDIA public send/port/copy symbol을 전후 current 검사로 해석한다. 숨김·중복·타 module/타입·unaligned·alias는 거절하며 주소는 Scope 밖으로 출력하지 않는다. 이 symbol/모듈 검사는 source 인증이나 allocation 성공 증명이 아니다.

Begin을 내구 COMMIT한 뒤 새 map/FD를 설치한다. 두 link가 살아 있어도 map은 **disarmed**다. link ID/tag/누락0의 Ready를 기존 S1에 COMMIT하고 현재 권한을 재검사한 뒤에만 armed를 전환한다. Begin/Ready 응답 유실·부분 설치·arm 불확실성은 원래 FD만 정리하고 Gap/별도 Cleanup을 남기며 같은 epoch를 재arm하지 않는다. 새 wrapper는 이미 소비한 mode를 새로 설치하거나 살아 있는 sensor FD를 채택하지 못한다.

## 전체 map 재기록 경쟁 제거

관측이 살아 있는 ARRAY value를 userspace에서 통째로 다시 쓰면 BPF가 막 저장한 phase/원문을 덮어쓸 수 있다. 따라서 map 전체 초기화는 **event/link가 하나도 생기기 전 단 한 번**만 허용한다. Ready 뒤의 arm은 map의 epoch/stamp/전체 초기 상태를 대조한 고정 BPF control program이 `armed` 한 word를 CAS64(0→1)로 바꾼다. 다른 word를 바꾸거나 pending/error를 reset하지 않는다. 두 arm의 경합·변경된41word·재arm은 바이트를 덮어쓰지 않고 거절한다.

이 선택은 ARRAY 값 공유의 동시 접근 주의와 atomic 갱신 원칙에 부합한다. [Linux ARRAY 문서](https://docs.kernel.org/bpf/map_array.html), [BPF ISA atomic 규칙](https://docs.kernel.org/bpf/standardization/instruction-set.html). 고정 SOCKET_FILTER를 RUN 한 번/repeat1/flags0·14byte 합성 입력으로 실행하며 socket·인터페이스·live XDP를 열거나 패킷을 주입하지 않는다. 의도한 부수 효과는 **자기 private map의 CAS**뿐이다. [Linux BPF RUN 문서](https://docs.kernel.org/bpf/bpf_prog_run.html). 실제 kernel에서 이 program/verifier/반환값을 수용했는지는 로컬 interpreter 통과와 구분한다.

## 원문·누락·철회와 종료

소비 Read intent 이후에만 실제 sample callback을 호출하고, 기존 projection으로 entry112+return112와 비주소 문맥을 만들어 기존 Raw에 저장한다. 포인터/private stamp/map hash·직렬화 params[]는 export하지 않는다. sample 후 scope 상실은 이미 복사한 원문을 버리지 않고 기존 recorder가 ScopeLost로 보존한다. link identity/shape 자체가 적격하지 않아 callback이 실패하면 소비 intent/ReadFailed를 남기며 재독하지 않는다. 정상 link의 nonzero miss는 raw와 함께 보존한 뒤 Gap으로 닫는다.

공유 `_UVMTrace`는 owned metadata 읽기만 `_coverage_rows()`로 분리했다. 기존 공개 `coverage()`는 전후 current/CPU 검사와 **누락0 거절 정책이 그대로**다. 새 diagnostic callback은 원문을 읽은 직후 current가 상실돼도 원문을 보존할 수 있도록 owned metadata만 읽고, 외부 current 판단은 원래 recorder에 맡긴다. 이를 권한 없는 새 sampling 허가로 쓰지 않는다. stale CAS는 live capture를 정리하는 권한이 아니다.

Raw COMMIT 응답만 유실되면 같은 owner가 같은 저장 바이트를 재생하며 sensor를 다시 읽지 않는다. Raw 후 철회를 확인했는데 ScopeLost End의 COMMIT도 실패한 경우는 같은 원래 capture 객체에 mode 손실을 먼저 sticky로 남긴다. 새 raw wrapper도 이를 지울 수 없고 권한 복귀로 해석 가능으로 바꾸지 못한다. 이 메모리 상태는 새 source/권위가 아니며 프로세스 전체 소실 시 원래 owner/FD를 재구성하는 기능도 아니다.

종료는 current 권한이 사라져도 원래 PID/TID의 FD만 DISABLE/역순 close한다. 실패/불확실한 close는 sticky이고 numeric FD를 재시도하지 않는다. 기존 Gap/ScopeLost End를 덮어쓰지 않고 새 `GSPDiagnosticCleanup`을 같은 S1 chain에 **End 이후 한 번** 추가한다. Cleanup은 지역 정리 결과 보고일 뿐 source 연속성·GPU 반환/fence·정산 권위가 아니다. End/Cleanup 응답 유실 재생은 원래 FD를 다시 만지지 않는다. 별도 table/schema/중앙 회계 변경은 없다.

커밋 전 실패 검토에서 **lease 자체가 실패하면 정리에도 도달하지 못하는 결함1건**, 읽기 단계의 lease 소실과 CAS 뒤 두 번째 journal 검사 소실의 같은 결함2건을 실제 red로 재현했다. 정리를 서명 발행 admission과 분리해 보정했다. 같은 owner metadata→journal mutex 순서로 **한 번의 서명 snapshot CAS**를 검사하며 stale caller는 여전히 live FD를 닫지 못한다. journal 자체가 없거나 서명 발행 lease가 실패해도 지역 FD부터 정리하고 오류를 반환한다. 기록할 수 없던 End/Cleanup을 성공으로 꾸미지 않는다. 같은 원래 owner가 storage 접근을 회복하면 동일 정리 결과만 append하며 FD 재시도·새 관측·GPU 반환 권위는 없다. 읽기/해석 중 journal 상실도 local cleanup을 막지 않는다.

## 검증 범위와 다음 실제 수용

최종 source1731에서 **관련12파일797수집/실행/통과·신규107 포함·실패/오류/skip0·warning25·18개 명령 actual exit0**다. runner62258의2c5600 exit0을 확인했다. 신규는 loader/control73·signed S1 결합24·Cleanup 닫힌 계약10건이다. 전체 **690파일22114수집만·최신 source 전수 실행0**이며 이전 source660/중간73·20·144/보정 전793·795/과거 전수를 더하지 않는다. Ruff/format8·mypy5·design/원본11/diff0이다.

독립 auditfbe3e5 exit0으로 JUnit 고유 ID/collection/raw·source1731/이전1723불변/4보정·신규4/보존45·S1의 기존2 table/4불변 trigger를 대조했다. 고정47dc7ec의 기존 다섯 GSP event replay와 새 계약의 결과가 같고, 기본 strict coverage의 정상·probe miss·recursion miss·cookie·foreign program5조건도 결과와 syscall 순서가 정확히 같았다. 이것은 CPU/fake syscall 대조이며 실제 kernel 적격성으로 확대하지 않는다.

새 시험은 고정 control bytecode의 CPU interpreter·fake syscall/link/perf/map/RUN와 실제 crypto/기존 S1 SQLite를 결합한다. map word41개 변조·CAS 경합·설치 syscall16단계 실패·누락/FD 정리 실패·Ready/Read 선행·scope 상실·COMMIT 유실·새 wrapper/타 thread/fork 거절을 검사한다. 최초 TEST는 존재하지 않는17..25번째 설치 syscall에도 실패를 기대해9건 실패했고 실제16단계에 한정해 보정했다. 중간 통과·실패를 최종 통과 수에 더하지 않는다.

이번 실제 cluster/host/hook/BPF RUN/RPC 메모리/GPU/DB35/중앙 정산/source/Unknown 조회·변경0이다. kernel/FD IO는 TEST 대체다. 제품718/Unknown180/source196/oldGap의 과거 상태는 새 조회/해제로 표시하지 않는다. source 인증·성공 allocation·generation·whole GPU/physical/회계 권위는 계속 false다.

다음 **P1-O3/R2**는 원래 actor/공식 설치 경로와 이 내부 port 연결, 실제 ARM verifier/full pt_regs/x19/LR·CPU/worker 문맥·link/miss/정리 적격화와 기존 raw archive/source relay/head·ACK의 전달/응답 유실/재전송/재시작이다. Free의 원래 handle 소유권/성공·generation·독립 전체 inventory/현재성은 별도 입증하며 요청 copy witness로 대체하지 않는다. 새 전역 OS-copy/cgroup/선택112byte read와 추가 private-map control RUN은 완료한 V6 추가4hook과 영향이 다르므로 실제 직전 현재 workload/환경/권한과 승인 범위를 대조한다. notrace/protection 우회나 private driver 구조 탐색은 하지 않는다.

이후 같은 사용자GPU/LWS·독립 whole allocation/end/fence/host FD-VMA·기존 중앙 **비영** usage/release/원장/Credit·지원 다중노드 결과/진척·ETA/중지/drain→동일 설치P2 offline/TLS/분리DB/migrate→owner bootstrap→check/API·CLI·worker/제한 자격·복구→고정P3 장애/경쟁/upgrade/민감 backup·restore/source 철회/RPO·RTO/runbook/RC다. backend/소스가 고정된 뒤 최신 전수·새 payload·같은 설치 수용이 필요하며 첫 배포판은 미완료다. SQL001..062/uv.lock/원본11/보존45·중앙 accounting·oldGap/Unknown을 유지하고 선택 기능·완료한 V6/OS/전수 반복은 추가하지 않는다.
