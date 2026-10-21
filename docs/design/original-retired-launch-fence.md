# P1-O3/R2-A — 원래 실행 종료와 재실행 차단 fact의 연결

2026-10-22 / 기준 `ef4cad5` / 개발 v0.829 후속 / schema062.
[현재 상태](status.md) · [검증](../evidence/original-retired-launch-fence-2026-10-22.json).

## 결함과 변경 범위

원래 allocation의 종료 경로는 live Close와 positive pidfd/cgroup 종료를 요구하는
Retired Close로 이미 분리되어 있었다. 그러나 fence producer는 먼저 `_armed_native()`를
호출하고 live Close만 허용했다. 따라서 원래 anchor가 양성 종료했는데도 다시 live anchor와
작동 중인 timer를 요구했다. 신규 로컬 회귀의 Empty/Retired 두 사례가 수정 전에 실패했다.
실제 pilot 거절을 이번에 재현했다는 뜻은 아니다.

공통 original installation/descriptor/PID1/boot/manager/gate/root·claim 검사를
`_installed_native()`로 분리했다. live deadline/fence는 기존 `_armed_native()`의 held live
kernel 검사와 timer readback을 그대로 수행한다. Retired fence만 immutable Close의 profile을
선택자로 사용해 같은 원래 `inspect_retired_end()`를 호출한다. live 검사 실패에서의 자동
fallback·새 PID/cgroup/claim 채택은 없다.

Retired 경로도 같은 typed custody/creation lease·현재 source와 권한·원래 Closed claim을
요구한다. 느린 census 앞뒤 original installation과 root를 재검사한다. 공통 observe는 세 번의
native 검사와 권한/remote registration 재검사·불변 journal 선행 기록·기존 outbox/ACK를 유지한다.
원래 pidfd의 양성 종료 및 원래 cgroup Empty/Retired가 필수다. Empty에는 같은 현재 member
deny가 필요하고, Retired는 원래 cgroup FD의 삭제 증거이지 pathname 부재가 아니다.

## wire와 호환성

`runtime-gpu-launch-fence-fact/v2`를 사용한다. live의 기존 armed readback은 유지하며
Retired는 `readback: null`로 기록한다. 종료한 anchor/timer가 현재 작동한다는 boolean을 만들지
않는다. Retired proof에는 정확한 `original_anchor`, `anchor_exit`, `member_end`를 포함하고
기존 `runtime_gpu_allocation.retired_proof`의 strict grammar를 재사용한다. fence ID도 이 원래
종료 identity를 포함한다. census 수치 변화만으로 별도 fence identity를 만들지는 않는다.

이전 v1 live fact는 원래 profile·digest로 계속 replay한다. v1을 Retired로 해석하지 않는다.
원래 target의 deadline을 effective_until로 사용하며 현재 시각이 그 deadline 이상이면 새 fact는
거절한다. 이번 변경은 종료 후 유효기간 연장이나 deadline 이후 복구 프로토콜이 아니다.
처음부터 보유한 full kernel custody도 계속 필요하며 anchor-only 이력에 timer를 소급 생성하지 않는다.
재시작/recover는 이미 commit한 bytes만 복원하며 새로운 종료/current 판독을 발명하지 않는다.

독립 source의 launch_fence capability와 기존 원문 전송 계약·중앙 회계는 같다. 이것만으로
물리 반환·미완료 GPU 작업/위임 부재·독립 deadline·settlement가 증명되지 않는다. 별도 원래
driver witness/전체 FD·VMA·현재 중앙 심사를 대체하지 않으며 모든 accounting/release/
settlement/execution flags는 계속 false다. DB migration·회계기·Unknown 해제는 추가하지 않는다.

## 검증 범위와 남은 필수 작업

실행 로직이 고정된 source2102의 **관련6파일230 수집·실행·통과(신규41/기존189)·690 phase·
실패/오류/skip0·경고2·원래 pytest/driver exit0·735.35초·정적4/exit0**다. 수정 전 두 실패는
별도 보존하며 합산하지 않는다. 시험 뒤에는 class의 낡은 설명 한 문장만 정정했고, 원래 시험
bytes와 정확한 문장 치환 대조로 실행 로직 변경0을 확인했다. 시험 manifest SHA는
`b2c70468260b42246c990f01879aaf4b204fe261210970b899b0a8c199071458`, 최종 manifest는
`9426f03280a0e6a7a6f6ed5ecd4d7cfe32ebc6eb0625b22c59954f616d10dab8`로 구분한다.

신규 positive PID1/BPF/end port는 TEST이며, 원래 journal/outbox·경쟁·응답 유실·동일 creator
source reopen·권한 철회·fresh PostgreSQL/API 회귀와 실제 pilot 수용을 구분한다. 새 /tmp
PostgreSQL의 종료 뒤 pidfile0과 다른 기존2098 source·SQL62/uv.lock/원본11/동결45·옛124+67
자료 hash 보존을 대조했다. 감사34자료의 SHA는
`c3317216fdce1f81075100ffb81c3c789a492ac4c0ebb393af83e41b252eecf7`다.
전체 프로젝트 수집/실행·이번 실제 pilot/GPU 시험은0이다. 클러스터/GPU/host 변경은 없으며
배포 image829에 이 소스가 반영되었다고 표시하지 않는다. 보존35DB를 접근하지 않는다.

다음은 같은 원래 실행의 Root/descriptor·위임/지연 수명·적격 독립 driver/end/fence 결속과
실제 source-S1/내구 Raw/archive/headACK·응답 유실/재전송/재시작 수용이다. 이후 같은 사용자
GPU/LWS 비영 중앙 정산·지원 실제 다중노드/진척·ETA/중지/drain→동일 설치 P2 사용자/복구→
고정 P3/RC·RPO/RTO·최종 안정 source 전수 순서를 유지한다. 완료한 bare CUDA/kernel/OS/
metadata 판독을 반복하거나 새 source/project/tenant/SQL/timeout으로 과거 Unknown을 우회하지 않는다.
**첫 배포판 미완료**다.
