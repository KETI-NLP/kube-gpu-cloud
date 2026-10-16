# v0.652 — 원래 S1 pin 이력·관측 스레드·grant 전 준비 연결

기준 `a9948ae` / DB schema062. [증거](../evidence/target-trace-durable-ready-v0652-2026-10-16.json).
추가 검토에서 권한 검사 함수 밖의 호출자 중단 경계를 보완했다. 명시적 request 취소 Event를
caller finally에서 전달해 같은 worker의 own FD 정리를 기다린다. 재현을 포함한 actor33개와
최신 고정 source의 최종331개가 통과했다. 보완 전330개는 예비 결과로 별도 보존한다.
P1-O3/R2의 원래 kernel capture 수명 보존을 공식 준비 경로에 연결했다(LOCAL).
**실제 pin/whole-owner 상실 뒤 연속성·적격 물리 반환/중앙 정산·첫 배포판 완료는 아니다.**

## 계약과 실행 순서

기존 공식 runtime의 `target_driver_observation`과 신원이 고정된 root `link_pin` 목적지가
함께 설정된 경우, 같은 kernel port/private bpffs directory를 재사용한다. RPC/사용자가
새 목적지나 FD를 선택하지 않는다. directory/inode 불일치·root port 부재·기존 capture slot
변조는 거절한다. 신규 mount/directory/권한/daemon은 만들지 않으며 실제 배포 변경도 없다.

원래 member signed S1의 순서는 다음과 같다.

1. tracing FD 이전 `GPUDriverCaptureStart`에 `trace_pins_required=true`를 기록한다.
2. 원래 RM/UVM 객체 생성 뒤 capture/coverage와 정확한 declaration·기존 목적지/토큰을
   `GPUDriverCapturePinIntent`로 내구 기록한다. 토큰은 원래 binding과 Start hash에서 유도한다.
3. 그 원래 객체22개(v1)/26개(v2)만 no-overwrite pin·전체 readback한 뒤 완전한 receipt를
   `GPUDriverCapturePins`로 기록한다.
4. `GPUDriverCaptureReady`에 Pins hash를 고정하고 원래 생존 actor·signed 이력·원래 inode/
   object metadata/누락0을 다시 확인한다. 이후에만 기존 allocation attempt/claim/grant/Open이
   가능하다. 이 준비 자체는 allocation/fence/physical/settlement 권위를 만들지 않는다.

순수 evidence 계약으로 옮긴 기존 object validator를 agent와 S1 replay가 공유한다. Start/
target/boot/cgroup/ancestor·compiled profile/coverage·map/program/link 관계·private pin receipt
전체를 검사한다. intent의 capture와 Ready의 capture가 같아야 하며 Start가 pin을 요구하면
intent/Pins가 없는 Ready는 거절한다. 과거 필드 생략 Start/Ready의 replay shape는 보존한다.
과거 비보존 경로를 내구 수명 증거로 승격하지 않는다. SQL/서버 API/중앙 release wire 변경0이다.

## 잠금·실패·정리 경계

원래 caller는 metadata→authority lease 잠금을 유지한다. 관측 actor는 kernel FD만 소유한다.
pin 전후 현재 권한 검사는 actor가 caller의 lock을 획득해 실행하지 않는다. 고정 작업의
authorization rendezvous에서 기다리는 **같은 caller**가 검사하고 actor에게 허용/거절만
전달한다. callback·journal·grant를 actor mailbox로 보내지 않는다. 느린 동일 요청은 기다리며
timeout 재전송/새 actor 생성은 없다. 철회·caller 취소는 같은 gate를 거절하고 own FD 정리를
끝낼 때까지 기다린다. 기존 state/coverage/close mailbox와 PID/fork 거절도 유지한다.

signed intent/Pins/Ready append 전후 응답 유실, 부분 pin, complete receipt 미확정은 모두
실패로 고정한다. 원래 signed 이력/부분 pin/Unknown을 보존하고 재pin·재채택·새 grant를
거절한다. 이미 commit된 같은 원문을 새 효과나 물리 권위로 바꾸지 않는다.

생존 capture의 grant 전 `_ready`도 원래 pin inode/object/현재 권한을 다시 검사한다. 복구용
candidate FD는 readonly map으로 열고 close 때 자기 FD만 닫는다. 원래 pin은 보존한다.
계획된 관측 종료나 후보 count 일치만으로 pin을 지워 GPU 반환을 주장하지 않는다.
owner 상실 뒤 기존 read-only bootstrap/S1 custody에서 이 receipt를 소비하는 경로와 알려진
적격 terminal pin 정리는 아직 남아 있다. 새 owner/source/key/journal/회계기는 추가하지 않는다.

## 검증과 실제 영향

새 시험은 원래 signed S1·실제 actor/locks·private inode/FD 위에서 명시적 TEST BPF/bpffs/
driver를 사용한다. 실제 kernel pin/owner 상실 연속성·GPU 계산/반환·정산 시험과 구분한다.
signed 기록 순서/누락/변조·부분 효과·append 응답 유실·실행 전 재검사, caller 권한 철회/취소·
지연 요청·기존 root 목적지 공급을 검증한다. 초기 예비의 issuer 참조 실패는 기존 fixture가
원래 signed journal을 준비하며 issuer를 교체하는 동작을 잘못 참조한 TEST 결함이었다.
현재 authority의 issuer를 사용하도록 시험만 보정했으며 제품 검사를 완화하지 않았다.

최신 고정 source1624·관련11파일 **331 수집/331 실행/331 통과·신규41**다. 새 시험 파일의36개+
기존 startup5개이며 실패/오류/skip0·경고2·JUnit1682.522초다. collection/JUnit의 exact
case 집합·전후 source SHA를 대조했다. 기존1614 source SHA 불변·기존7개 보정+새3개다.
예비89/32/26/23/33pass·보완 전330pass와 초기1pass/1fail은 최종에 합산하지 않는다.
보완 전330pass 뒤에도 코드 검토로 권한 검사 밖 중단 경계를 찾아 재현1개를 추가하고
같은 관련 전수를 새 고정 source에서 다시 실행했다. 전체 프로젝트 수집/실행0이다.
설계 링크/원본 hash·OpenAPI·CRI proto·Ruff/check-format·diff 공백·보호 경로 불변의
정적 검사7개도 통과했다. 경고2개는 기존 Starlette/httpx·anyio deprecation이다.
이번 실행 클러스터/노드·실제 GPU/운영 DB 접근·배포·OS/firmware
변경0·보존35DB 접촉0이다. SQL001..062·uv.lock·원본11 hash·동결/native·역사 signed raw·
민감 dump·Unknown180/oldGap을 보존한다. 마지막 실제 수용 제품은 source
`b401f05373078344dc1640d1eb1176426221862b`/image0.616이며 이번 개발 소스와 구분한다.

## 다음 개발·시험

kernel 수명 검토에서 [upstream perf task 종료 경로](https://github.com/torvalds/linux/blob/v7.0/kernel/events/core.c)의
task context 제거와 [perf-link file 참조](https://github.com/torvalds/linux/blob/v7.0/kernel/bpf/syscall.c),
[kprobe 등록/BPF dispatch](https://github.com/torvalds/linux/blob/v7.0/kernel/trace/trace_kprobe.c),
[perf trace 등록/해제](https://github.com/torvalds/linux/blob/v7.0/kernel/trace/trace_event_perf.c)를 구분했다.
task context 종료만 보고 kprobe BPF도 종료됐다고 단정하지 않는다. kprobe의 PERF_DEL 처리와
BPF-before-output 경로가 별개이므로 추측으로 create hook 배치를 바꾸지 않는다.
이는 지원 NVIDIA Ubuntu kernel의 byte 동일성이나 실제 owner 상실 후 연속성 증거가 아니다.
다음 실제 시험은 owner 상실 전 객체의 종료만 볼 것이 아니라 **상실 후에도 자기 새 RM/빈 UVM
생성·종료가 관측되는지** 양성 대조를 포함해야 한다. pin 파일/누락0/count 정체만으로 통과하지 않는다.

다음 **P1-O3/R2**는 기존 read-only 원래 bootstrap/S1 lock과 현재 권한을 재사용한 보존
receipt 소비·owner 상실 복구, 알려진 적격 terminal 정리다. 실제 지원 host의 현재 bpffs/
target/승인 영향을 확인하고 원래 객체 pin·FD owner 상실 후 수명/누락·재시작을 실제 검증한다.
새 source로 oldGap을 소급 증명하거나 Start/Ready/ACK를 연속성/반환 권위로 삼지 않는다.

같은 실제 user grant 전 capture→GPU/S1/raw/archive/headACK/current·target shared/export/
deferred/DMA·원래 end/fence/완전 host FD-VMA의 적격 독립 반환→기존 중앙 비영 정산·다중노드
학습/추론·진척/ETA·중지/drain→같은 설치 P2 공식 offline/TLS/분리 역할/API·CLI·worker/복구→
P3 runbook/RC·고정 source 전체 회귀는 남는다. 첫 팀 사용 배포판은 미완료다.
