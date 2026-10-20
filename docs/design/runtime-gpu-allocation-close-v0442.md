# v0.820 — Close 시각 이전 driver 관측 결속

[현재 물리 fact 계약](runtime-gpu-physical-fact-v0450.md)을 따른다. 원래 NVML ALL provider가 있는 fresh Close는 driver 관측·cleanup 후 host end·현재 권한을 확인하고, 그 이후 시각과 `driver_witness`를 같은 기존 S1 Close에 원자적으로 기록한다. observer/creator/scope/GPUMap/ALL/infrastructure와 원래 provider slot을 대조한다. 원문 응답 유실은 새 관측이나 새 종료 시각 없이 복구한다.

driver 부재/명시 RM 진단의 logical end와 과거 witness 없는 Close는 기존 계약대로 보존한다. 그것으로 새 physical v2 fact나 fresh claim CAS를 허용하지 않으며, 늦은 관측으로 옛 Close를 고치지 않는다. claim·Unknown·예약/Credit/slot 해제, 새 source/key/SQL/회계기·host 변경은 없다. 아래 v442의 지원 한계/다음 작업은 당시 이력이며 최신 status/04를 우선한다.

# v0.442 이력 — 원래 GPU allocator의 정상 종료 원문

기준 `9c67a4275b8bc111f8b165d72885fc47c6722a7f`/개발442/schema062.
[status](status.md)/[검증](../evidence/runtime-gpu-allocation-close-v0442-2026-10-08.json).
actual 제품435·AMD capsule436은 직전 확인 이력이며 이번 증분에서 다시 연결하거나 배포하지 않았다.

## 종료 사실과 반환 권위의 분리

기존 issuer는 Open과 live continuation만 발행했다. 이번에는 같은 original creator의 명시적 `allocation-close`를 연결한다.
호출자가 종료 원문·시각·PID·경로를 제출하거나 Pod 종료/404/ACK를 종료로 해석하는 API가 아니다.
현재 원래 GPU claim·lease·ownership·boot·권한을 확인하고 같은 root BPF/member deny와 live anchor를 재검사한다.
기존 device-deny 성공은 필요조건일 뿐이다. 미확정 operation은 거절하고 native 실행이 있었으면 kill/delete 성공도 필요하다.
기록된 성공만으로 종료하지 않으며 구체적 native readback을 추가한다.

`OriginalGPUKernelCustody.inspect_end`는 독립적으로 보유한 typed deadline kernel/anchor custody를 사용한다.
같은 원래 pidfd·cgroup inode·systemd invocation·anchor snapshot·root boundary·deny program pin/tag/owner를 전후 확인한다.
전체 원래 host의 `/proc`에서 task와 thread별 cgroup·FD를 읽는다. 최대65,536 task·1,048,576 FD를 넘거나 읽을 수 없으면 거절한다.
원래 member/subtree에 남을 수 있는 것은 같은 live anchor뿐이며 어떤 process/thread의 보호된 character-device FD도 거절한다.
creator/root daemon을 예외로 whitelist하지 않는다. task birth/cgroup 변경도 거절한다.
개별 exited task/FD의 FileNotFound는 별도 원래 gate 검증 하에서 처리하며 그 누락만으로 종료를 발행하지 않는다.
원문에는 census digest/count만 남기고 host argv·FD 목록을 저장하지 않는다.

원래 creator metadata→journal lease 순서에서 두 번 native readback하고 각 slow read 이후 현재 권한을 다시 확인한다.
종료 시각은 최종 현재 검증 시각이다. 과거 종료를 추정하거나 deadline 시각으로 소급하지 않는다.
Open/resources/started_at을 보존하며 기존 sequence/previous_hash 체인에 ended_at만 더한다.
**GPU claim은 계속 보유한다.** driver context/DMA 종료·물리 반환·독립 fence를 증명하거나 예약/Credit/호출 slot을 해제하지 않는다.
실제 driver/NVML 조회를 구현한 것처럼 표시하지 않는다.

## 원문·ACK·재시작

기존 signed native journal에 `GPUAllocationClose`를 먼저 append하고 같은 원문을 기존 AllocationSnapshot/outbox에 복사한다.
replay codec은 같은 original Open·registration/session·boundary·deny/invocation·sequence/hash·불변 allocation을 확인한다.
publisher는 journal에 이미 committed된 정확한 Close만 받아들인다. caller supplied Closed나 Closed 뒤 continuation/reopen은 거절한다.
원문 append/복사/outbox/응답 유실은 원래 raw를 복구한다. 이미 committed된 Close의 재전송에는 새 census나 native effect를 실행하지 않는다.
같은 creator의 metadata restart만 허용한다. 다른 PID/fork/whole-owner loss를 adoption으로 처리하지 않는다.
닫힌 mTLS operation에 `allocation-close`만 추가하며 현재 peer/operation 권한·세 필드 요청을 유지한다.
native_invoked 및 physical_release/settlement/execution/accounting 권위 flag는 false다. ACK는 반환 승인과 별개다.
중앙 usage/release·원장/Credit·현재 CAS/멱등·원자 감사 경로를 재사용하며 새 SQL/schema/key/회계기는 없다.

## 지원 한계 — 정상 종료만

이 경로는 **원래 anchor가 아직 살아 있는 정상 종료**다. 기존 systemd RuntimeMaxSec/timer가 anchor를 이미 중지했거나
원래 cgroup·pidfd custody를 잃었다면 거절한다. deadline 후 자동 종료 복구를 완료했다고 주장하지 않는다.
원래 retained kernel 종료/owner 이력을 이용하는 별도 recovery와 독립 launch-fence/deadline/physical-release producer는 필수 미완료다.
그 복구에서 cgroup 부재·API404·source 만료를 성공으로 바꾸지 않는다. claim 해제는 적격 독립 반환과 중앙 심사 뒤의 기존 경로다.

## 시험과 보존

신규79: issuer/codec/transport47, concrete native reader32다. 원래 journal/outbox·pidfd·mTLS/새 /tmp PostgreSQL을 사용한다.
양성 root/BPF/GPU/anchor와 `/proc`는 명시 TEST fixture다. actual allocation/fence/driver-return 수용이 아니다.
32경쟁의 single Close, 각 append/outbox 전후 응답 유실, metadata restart와 revoked 이후 committed raw replay,
권한/ownership/claim/lease/clock/kernel/member/boundary 상실, fork, caller raw/extra field, protected FD/thread-private FD를 시험한다.
고정1,333·관련16파일 source/새 offline7제품31의존성 prefix 각각 **593 수집/실행/통과**다.
원래4 Popen씩 terminal·541.592/523.725초·fail/error/skip0이다. 신규79는593에 포함한다.
raw ID590 동일·기존 import-time UUID3만 명시 정규화 후593 동일하며 원래 차이를 보존한다.
전체467파일 **12,286은 수집만**이며 최종 전체 회귀 실행0이다. 의존성 TEST bridge와 공식 same-install 사용자 여정은 구분한다.
예비 TLS fixture tuple unpack 및 synthetic anchor의 기존64hex cgroup 문법을 시험에서 교정했다.
sandbox `/proc` identity 거절은 유지하고 개발 호스트에서 검증했다. 예비/교정 결과는 최종 통과 수에 합산하지 않는다.
Ruff/format1,169/mypy566·SQL/lock63·원본11/동결45/native62/history·직전441 private76을 대조했다.
이번 actual cluster/host/resource/credential/DB 연결·변경0, 보존35DB 접촉0이다. Unknown/Credit/quota/slot 변경0이다.

## 다음 필수 개발·시험

P1-O3의 original deadline/owner 종료 recovery와 독립 launch-fence/deadline/physical-release 사실 producer를 구현·검증한다.
이어 최신 제품/node 묶음을 기존 공유 release/CAS/공식 설치로 배포하고 현재 UID·권한·영향을 재확인한다.
same 적격 사용자 LWS/GPU·모든 allocation 반환·기존 중앙 비영 정산·멀티노드/진척·ETA·중지/drain을 실제 수용한다.
그 다음 same P2 offline 분리 DB/migrate→owner bootstrap→check/API·CLI·worker→P3 복구/RPO/RTO/RC·최종 전체 회귀다.
첫 배포판 미완료다. 동일 승인 host 조합은 재질문하지 않으며 NET_ADMIN/NET_RAW 확대·Unknown SQL/timeout·새 tenant/project 우회는 없다.
