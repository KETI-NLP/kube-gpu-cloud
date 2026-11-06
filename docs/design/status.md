# 공용 GPU 플랫폼 현재 개발 상태

2026-11-06 · 기반 `0ad26105` / v0.829 후속 / DB schema068.
첫 팀 사용 배포판은 **미완료**다. 현재 필수 작업은 **P1-O3/R2의 기동 전 중단 복구**다.
[남은 전체 범위](../handoff/sol-development/04-remaining-work.md) ·
[이번 완전한 원문과 중앙 사고 결정 연결](incident-pre-native-probe.md) ·
[검증](../evidence/incident-pre-native-resolution-2026-11-06.json).

## 이번에 완료한 범위

원래 S1/ready/종료 bytes와 현재 원래 루트·파일 차단·자기 context 결과를 결속한 네 번째 기록을 구현했다.
같은 원래 3기록에서의 정확한 prefix 확장·재시작은 metadata만 추가하며 GPU를 재실행하지 않는다.
제한된 기동 전 비취득 판정을 기존 최종 소비자·Credit/quota·감사 원자 경로에 연결했다.
3기록·서명·빈 이력만으로 결정하지 않고 실제 실행/사용량/호출 근거가 있으면 이 분기를 거절한다.
관련14전체파일은 **457수집·457실행·457통과·신규50·실패/오류/skip/중복0·각 cohort 경고2**다.
로컬 lease/S1/parser/서명 journal·새 `/tmp` PG/HTTP는 실제이며 root-owner/immutable/host/CUDA는 TEST model이다.
2,487 code SHA·Ruff/format8·mypy5·DB 종료를 대조했다. 앞선407을 더하지 않으며 전체 수집/전수는0이다.

[앞선977 공급과 원래 inode2개 실제 차단](incident-original-S1-installed-fence.md)의174참조는 보존했다.
보존된 원래 S1 두 개24,576바이트와 ready/종료 hash의 새 parser 적용성을 확인했다.
이는 현재 source 판정이 아니다. 새 공급·GPU 호출·host 변경·실제 사고 결정은0이다.

## 실제 상태와 남은 조건

중앙은 `a1a76d6a`의 기존3 Ready/사용자 worker0, gateway는 `f6f4b9d8` 그대로다.
노드 새 설치와 중앙·gateway 전체가 같은 최종 후보라는 P2 수용은 아직 아니다.
사고 `0cd14f4c-a948-416f-8b8f-c7006296eaac`는 AwaitingFencing이며,
**GPU 예약량2/Credit780μC Unknown**과 중앙 quarantine을 유지한다. 현재 읽기 전용35테이블은 이전과 동일하다.
기존 guard2는 유지했고 삭제 재시도·우회는 없다. 서비스·driver·BPF·GPU·reset/reboot·DB migration은0이다.

다음 개발·시험은 아래 순서다.

1. 구현된 같은 후보를 중앙·노드에 공급하고 실제 source의 **원래 원문·현재 원래 루트/파일 차단·장치** 검증을
   수용한다. 완료한 최종 소비자 구현·파일 차단이나 driver/reset/reboot를 반복하지 않는다.
   새 gate의 거절·표식·빈 S1·Pod/parent 부재만으로 이를 대신하지 않는다. 권한 철회·boot/장치 불일치·
   실패/경쟁·응답 유실·재시작을 검증하며, 과거 kernel/driver 영수증을 새 사고에 재사용하지 않는다.
2. 기존 독립 중앙 사고 결정과 원자 회계·감사로 해당 보류만 처리한다. 그 전에는 Unknown을 유지한다.
3. 같은 GPU 정상 사용자 계산→원문/headACK→실제 종료/차단→비영 중앙 정산·반환을 같은 실행 ID로 수용하고,
   지원 다중노드 학습/LWS·진척/ETA·기한·rank 장애·재전송·worker 재시작을 검증한다.
4. 같은 설치의 P2 offline/TLS/분리 DB 역할·공식 사용자 여정, P3 비영 원장 복원·운영·고정RC/최종 회귀로 마친다.

이전 종결 사고·완료한 접수/참조·설치·source 회전·driver/reset/reboot를 다시 다음 작업으로 만들지 않는다.
SQL001..068·uv.lock·원본11·동결45·내구92·보존35DB 비기동과 기존 중앙 회계 경로를 유지한다.

## 상세 계약과 이력

[현재 복구 적용성](current-recovery-applicability.md) · [운영 반환 계약](first-release-operating-contract.md) ·
[수정계획](release-simplification-revision-plan.md) · [시험 안내](../handoff/sol-development/05-test-runbook.md).
이전 상태19,639줄은 [3f761794까지의 상태 이력](status-history-through-3f761794.md)에 bytes 그대로 보존했다.
그 안의 당시 다음 작업은 현재 지시가 아니다. 티켓별 원래 상세 계약도 남은 작업 문서의 이력 링크에서 확인한다.
