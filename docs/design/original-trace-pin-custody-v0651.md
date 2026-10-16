# v0.651 — 원래 관측 객체의 pin 보존·읽기 전용 복구 포트

기준 `3d35f60` / DB schema062. [증거](../evidence/original-trace-pin-custody-v0651-2026-10-16.json).
P1-O3/R2의 fact commit 전 owner 상실에 대비하여 원래 kernel capture 객체를 보존하고
그 객체만 다시 읽는 하위 포트를 구현했다. **공식 startup/S1 통합·실제 pin·관측 연속성·
사용자 GPU 반환/정산 수용은 아직 아니다.** 새 observer/source/key/journal/회계기를 만들지 않는다.

## 계약과 구현

`runtime_target_trace_pins.py`의 `OriginalTargetTracePins`는 기존 `TargetTrace`의 RM/UVM v1
또는 UVM deferred v2 원래 객체만 받는다. 기존 `OriginalLinkPinPort`의 private bpffs 경로·
directory/leaf inode 검사·원자 no-overwrite OBJ_PIN IO를 공유한다. 기존 device-link public
API는 typed original/current/lock·readback 검사를 유지한다. 임의 FD의 public 채택 API는 없다.

v1은 고정22개, deferred v2는26개 map/program/link를 모두 보존한다. boot/cgroup namespace·
원래 target cgroup/ancestor·map layout/ID·program tag/UID/map 관계·명명된 entry/return link의
program 관계/cookie/누락0을 닫힌 선언에 고정한다. private inode와 원래 object ID를 함께
검사하고 get-by-ID/discovery/현재 pathname 대체·protected probe/address/offset 우회는 없다.

효과 전후 `before_effect`와 원래 trace 현재성을 검사한다. 전체 leaf가 없음을 효과 전에
검사하고 한 번만 시도한다. 부분 생성·효과 후 응답 유실·권한 상실은 부분 pin을 보존한 채
거절한다. 같은 인스턴스의 재시도와 새 인스턴스의 기존 leaf 건너뛰기/완성/재채택 모두 없다.
완전한 receipt와 전체 readback 이전에는 성공을 반환하지 않는다. 이 receipt는 그 자체로
권한이 아니며 **호출자가 원래 signed S1에 pin 전 intent/선언, pin 후 완전 receipt를 내구
기록해야 한다. 현재 하위 포트는 signed S1 provenance를 대신 검증하지 않는다.**

`RetainedTargetTracePins`는 저장된 정확한 inode/object만 열고 map OBJ_GET에
`BPF_F_RDONLY`(8)를 사용한다. 고정 map의 count만 lookup하며 map update/attach/detach/
원래 pin 삭제·새 trace 생성은 하지 않는다. kernel pointer/TGID/주소를 내보내지 않는다.
현재 권한·boot/namespace·모든 object metadata/누락과 file inode를 읽기 전후 검사한다.
count 조회 실패/느린 I/O 중 철회·누락 증가·신원 변경은 값을 반환하지 않는다.

own reopened FD만 정리하고 원래 FD/pin은 보존한다. fork는 상속된 lock 획득 전에 거절하고
동시 조회는 직렬화한다. 예외/권한 철회 후에도 candidate FD 정리를 시도하며 정리 불확실성을
다음 close 성공으로 지우지 않는다. sample에는 allocation/physical/settlement/execution
긍정이 없다. count·receipt·계획된 종료를 관측 연속성 또는 전체 반환으로 승격하지 않는다.

## 구현 경계와 실제 영향

공식 startup 옵션, 원래 actor mailbox, `CaptureReady`/grant interlock, 원래 S1 intent/receipt
소비 경로에는 아직 연결하지 않았다. DB/API/SQL/중앙 release wire·원장/Credit은 변경0이다.
이 포트는 기존 bpffs directory를 요구하며 mount/directory/daemon/권한을 만들지 않는다.
부분/Unknown pin과 적격 종료 후 알려진 pin 정리의 운영 통합은 다음 작업이다.

이번 pin 관련 실제 host/cluster/GPU 효과·실제 DB 시험은0이다. BPF/bpffs/driver 긍정은
명시적 TEST다. 실제 private directory/inode/FD/thread/fork·새 process 재열기 시험과
실제 kernel pin/whole-owner 연속성 시험을 구분한다. 앞선 Spark OS 문의에 대한 별도 SSH
읽기 전용 확인에서 kernel7.0.0-1019-nvidia/GB10 driver580.178.04/RKE2 active를 확인했지만,
이를 새 GPU·pin·물리 반환 수용으로 세지 않는다. 신규 OS/firmware/reboot 효과0이다.

## 검증과 보존

고정 source1621·관련8파일 **424 수집/424 실행/424 통과·신규69**다. 실패/오류/skip0·
경고2·JUnit318.732초이며 collection/JUnit의 exact case 집합·전후 source SHA를 대조했다.
기존1618 source SHA는 불변·기존 production1개 보정과 새 production/test2개 추가다.
예비79/88pass는 이전 source의 결과로 보존하며 최종에 합산0이다. 전체 프로젝트 수집/실행0이다.
새 시험은 v1/v2, 부분 생성/응답 유실,32개 경쟁자, 철회/느린 GET·lookup, 잘못된 receipt/
object/inode, fork/새 process 재열기, 후보 FD 정리와 readonly/info/state syscall ABI를 검사한다.
BPF/bpffs/driver는 명시적 TEST이므로 실제 kernel pin/연속성 수용으로 승격하지 않는다.
설계 링크/원본 hash·OpenAPI·CRI proto·Ruff/check-format·diff 공백·보호 경로 불변의 정적
검사7개도 통과했다. 경고2개는 기존 Starlette/httpx·anyio deprecation이다.

SQL001..062·uv.lock·원본11 hash·동결/native·역사 signed raw·기존 민감 dump·35DB를
보존한다. Unknown180/oldGap·현재 권한/CAS/멱등/불변 이력/기존 중앙 원자 회계 경계는 유지한다.
마지막 수용 제품 source `b401f05373078344dc1640d1eb1176426221862b`/image0.616은 그대로다.

## 다음 개발·시험

다음 **P1-O3/R2**는 이 하위 포트를 원래 S1의 grant 전 pin intent→완전 receipt→Ready와
원래 전용 actor에 연결하는 것이다. 부분/응답 유실/owner 상실은 원래 Gap을 유지하고 새 grant를
거절한다. 동일 receipt의 읽기 전용 복구 소비와 알려진 적격 종료 정리를 구현·시험한다.
실제 pin 단계는 fresh 환경/대상/기존 bpffs와 승인 영향 범위를 대조한 후 수행한다.
불필요한 perf 배치 수정·새 상주 observer·추가 OS 교체를 반복하지 않는다.

이어서 같은 실제 사용자 grant 전 capture→GPU/S1/raw/archive/headACK/current와 target
shared/export/deferred/DMA·원래 end/fence/완전 host FD-VMA의 적격 독립 반환→기존 중앙 비영
정산·다중노드 학습/추론·진척/ETA·중지/drain→같은 설치 P2 공식 offline/TLS/분리 역할/API·CLI·
worker/복구→P3 runbook/RC·고정 source 전체 회귀다. **첫 팀 사용 배포판은 미완료다.**
