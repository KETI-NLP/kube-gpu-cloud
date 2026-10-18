# 원래 S1 custody의 GSP 진단 원문 보존

2026-10-19 KST·v0.738·schema062. [원래 요청 포착](gsp-allocation-origin.md)의 다음 **P1-O3/R2 로컬 증분**이다. [검증 기록](../evidence/gsp-original-raw-journal-2026-10-19.json). 기존 signed S1 journal에 제한 원문을 해석 전에 내구 저장하고, 같은 원문 재생과 불확실한 읽기의 비재시도를 구현했다. **실제 qualified loader·원문 archive/head·ACK·사용자 GPU/정산 수용은 아직 아니다.**

## 재사용과 권한 경계

[내부 adapter](../../packages/agent/src/gpu_platform_agent/runtime_gsp_raw.py)는 새 journal/source/key/table/회계기를 만들지 않는다. 원래 `OriginalTargetDriverLifecycle` 객체·creator PID·S1 authority·target·owner를 고정하고 기존 owner metadata lock→authority lease 순서로 직렬화한다. 매 읽기 전후와 내구 COMMIT 뒤에 원래 binding/cgroup/중앙 **Owned** 상태와 loaded-module 계약을 재검사한다. fork에서는 **상속된 잠금을 잡기 전에** 원래 owner PID 불일치를 거절한다.

여기서 현재성은 기존 원래 owner/cgroup/중앙 Owned/module custody 검사다. allocation source의 원래 등록과 attempt에서 Scope label을 유도하지만, 이것을 **NRI/GSP observer의 source/key/epoch 인증·독립 현재 allocation/head·공유 handle 소유권·성공/generation**이라고 부르지 않는다. send-function base와 link/program/tag/누락 값은 아직 내부 callback 입력이며 실제 kernel FD/backend 적격성은 입증되지 않았다.

독립 GSP 진단을 읽는 데 **관계없는 기존 RM/UVM probe의 건강·coverage**까지 요구하지 않는다. 필수 원래 custody와 module 검사는 유지한다. 이 분리는 기존 probe Ready/GAP을 수정·소급하지 않으며 진단을 물리 반환으로 바꾸지 않는다. 현재 scope를 잃었다가 돌아와도 ScopeLost/Gap 기록을 지우거나 새 epoch로 재arm하지 못한다.

## 내구 순서와 재전송

[닫힌 replay 계약](../../packages/evidence/src/gpu_platform_evidence/runtime_gsp_diagnostic.py)은 기존 `runtime_dispatch`의 선택적 진단 분기만 확장한다. 진단이 없는 legacy replay의 출력 shape는 그대로다. 기존 `SignedDispatchJournal`의 SQLite EXTRA 동기화·서명 chain·현재 head CAS·append-only trigger를 사용한다.

`Begin → Ready → Read intent → Raw → End` 순서다.

- Begin은 원래 GPUAllocationOpen/DriverCaptureReady의 digest와 동일 cgroup에 연결하며 create/start/stop 이후 소급 시작을 거절한다. mode별 한 번뿐이고 epoch/link/program 재사용·재arm을 금한다. 이 Begin 자체는 관측 FD를 설치하는 권한이나 물리 grant가 아니다.
- Ready의 return/entry link/program/tag와 두 miss counter는 닫힌 shape로 보존한다. ID/tag 변경·counter 역행·초기 miss를 거절한다. 실제 FD 소유·부착 attestation은 후속 backend의 몫이다.
- **Read intent를 먼저 COMMIT**한다. 그 뒤 callback 실패·원문 COMMIT 전 crash·응답 불확실성이 있으면 같은 sensor를 다시 읽지 않는다. intent 응답만 유실되어 실제 읽기가 0회였더라도 이를 재독 허가로 바꾸지 않는다.
- Raw를 **RPC/checksum/핸들 의미 해석보다 먼저 COMMIT**한다. 원문 COMMIT 응답만 유실된 경우 현재 custody를 다시 확인하고 동일 저장 바이트를 반환하며 callback 재호출·서명 chain 추가는 없다. 오래된 expected-head로 새로운 읽기를 수행할 수는 없다.
- 읽기 후 scope 상실은 이미 얻은 원문을 `current_after_read=false`와 ScopeLost로 보존한다. COMMIT 직후 scope 상실·불완전 문맥·miss도 원문을 지우지 않고 ScopeLost/Gap으로 닫는다. 권한이 나중에 돌아와도 해석 가능으로 재분류하지 않는다.
- Planned End는 완전한 제한 복사 문맥/현재 검사/누락0/보고된 local resource closure를 요구한다. **실제 owned FD 정리·Source End 연속성·GPU 전체 end/fence 증명은 아니다.** scope-loss cleanup 기록은 새 관측 admission을 요구하지 않으며 센서를 읽거나 재arm하는 권한을 주지 않는다.

## 제한 원문과 주소 미출력

[map projection](../../packages/agent/src/gpu_platform_agent/gsp_raw_projection.py)은 고정 map을 다음으로 줄이는 순수 CPU 함수다. I/O·RPC decoder·checksum 판정·source 인증을 하지 않는다.

| mode | 보존 wire | 별도 비주소 문맥 |
|---|---|---|
| allocation-request | entry112 + returned112 =224byte | phase/depth/error·scope/arm·pending-clear·copy-match·worker 1개 |
| free-copies | TX96 + RX96 =192byte | 같은 닫힌 scalar 문맥·worker 2개 |

raw SHA는 wire bytes 연결의 SHA256이다. 원래 params[]/전체4096byte page/private driver 구조를 추가로 읽지 않는다. map의 pending pointer·function base·private stamp·map hash는 projection/journal/출력에 넣지 않는다. worker ID는 닫힌 PID/TID 범위만 허용한다. 부적합 RPC bytes도 제한 길이와 문맥 shape를 만족하면 먼저 보존하며, 이것을 checksum/성공 응답으로 바꾸지 않는다. journal `observed_ns`는 보존 시각이지 GPU 완료 시각이 아니다.

모든 진단의 `accounting_eligible/release_verified/execution_enabled/physical_authority/original_source_authenticated/generation_established/all_target_GPU_resources_proven`은 **불변 false**다. 합성 map·S1 서명·원문 hash·PID·copy 일치·miss0·cleanup 보고·ACK 어느 것도 물리 권위가 아니다. 중앙 usage/release·원장·Credit 경로와 Unknown hold는 변경하지 않았다.

## 검증 범위와 잔여

최종 고정 source1727에서 **11파일660수집/실행/통과·신규116 포함·실패/오류/skip0·warning23·17개 명령 actual exit0**다. 원래 runner29135의 최종b43d44 exit0을 확인했다. 새 시험은 signed custody34·닫힌 replay56·비주소 projection26건이다. 기존 original-allocation95·Free-native119·Free-decoder133·allocation-recovery33·keyless capture-recovery31·physical-fact38·dispatch-journal55·driver-capture40건을 함께 검증했다. 기존 API 회귀는 새 `/tmp` PostgreSQL/Unix socket만 생성·사용·종료·정리했다. 보존35DB는 접근하지 않았다.

전체는 **688파일22007수집만·최신 source 전수 실행0**이다. 관련660/중간28·71/이전 source 전수21544를 전체22007통과로 바꾸지 않는다. `audit-final-result.json`의0eb174 actual exit0으로 고유 JUnit ID와 collection·전후source·raw 참조를 대조했다. 새 진단 앞의 원래16기록을 고정7996603 replay로도 재생해 두 mode 모두 canonical 출력이 정확히 같고 새 진단 key가 없는 것을 확인했다. 같은 fixture는 기존2 table/4불변 trigger만 유지하며 physical/회계 권위 false다. Ruff/format7·mypy4·design/원본11·diff도 exit0이다. 기존1721source 중1720불변/기존runtime_dispatch1개17행 확장·신규6개/current1727·보존45/SQL001..062/uv.lock/원본11을 유지했다.

새 시험은 실제 crypto/기존 S1 SQLite와 **가짜** kernel/cgroup/sensor fixture, CPU bytecode interpreter와 순수 계약 모델이다. CAS/경쟁8호출의 단일 읽기·intent/Raw COMMIT 전후 응답 유실·재시작 서명 replay·현재 권한 상실/복귀·재서명 변조·raw 크기·누락/불완전 문맥·원래 lock 순서·fork 잠금·기존 probe와 독립성을 검증한다. 실제 kernel verifier/full pt_regs/x19/LR·Spark hook·GPU 실행·물리 정산을 실행한 것은 아니다.

fork red는 다른 thread가 owner lock을 보유한 상태에서 child가 새 wrapper를 생성할 때 잠금에서 멈추는 문제였다. 원래 PID를 lock 전에 검사하도록 고쳐 green을 확인했다. 초기 fixture는 sandbox가 `/usr/bin/sleep`의 root 소유를65534로 매핑하여 기존 실행파일 보안 검사에서 setup 오류가 났다. 보안 조건은 낮추지 않고 정상 UID 환경·가짜 kubeconfig·offline·새 `/tmp` fixture에서 최종 회귀한다. 중간/초기 결과는 최신 최종 통과에 더하지 않는다.

다음 **P1-O3/R2**는 실제 owned loader와 고정 program/link/누락/closure의 kernel 대조, 원래 source/S1/NRI/cgroup·full register/x19/LR·철회/종료/FD 정리, 그리고 **기존 raw archive/head·ACK**의 응답 유실·재전송·재시작 연결이다. 현재 adapter의 내부 callback만으로 actual backend나 relay 수용을 선언하지 않는다. 요청 발행자→공유 handle 소유·성공/generation·완전 inventory/독립 현재성을 별도로 입증한다.

그 뒤 같은 사용자GPU/LWS·독립 전체 allocation/end/fence/host FD-VMA·기존 중앙 **비영** usage/release/원장/Credit·지원 다중노드 결과/진척·ETA/중지/drain→동일 설치P2 offline/TLS/분리DB/migrate→owner bootstrap→check/API·CLI·worker/복구→고정P3 장애/경쟁/upgrade/민감 backup·restore/source 철회/RPO·RTO/runbook/RC다. backend/소스 고정 뒤 최신 전수·새 payload·같은 설치 수용이 남는다.

이번 실제 cluster/host/hook/GPU/DB35/정산/source/Unknown 변경·조회0이다. 제품718/Unknown180/source196/oldGap의 과거 상태를 새 조회했다고 표시하지 않는다. 새 전역 OS-copy entry/return·cgroup helper·선택112byte read는 기존 V6 추가4hook과 영향이 다르므로 실제 직전 현재 환경·workload·권한과 승인 범위를 대조한다. 보호 우회·개인 driver·새 회계기·선택 UI·완료한 V6/OS/전수 반복 없이 첫 배포판 목표를 유지하며 아직 미완료다.
