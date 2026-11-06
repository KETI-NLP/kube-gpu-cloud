# 공용 GPU 플랫폼 현재 개발 상태

2026-11-06 · 기반 `50967912` / v0.829 후속 / DB schema068.
첫 팀 사용 배포판은 **미완료**다. 현재 필수 작업은 **P1-O3/R2의 기동 전 중단 복구**다.
[남은 전체 범위](../handoff/sol-development/04-remaining-work.md) ·
[이번 실제 source 검증과 HTTP 수정](incident-pre-native-installed-probe.md) ·
[검증](../evidence/incident-pre-native-body-limit-2026-11-06.json).

## 이번에 완료한 범위

후보 `50967912` 제품985파일의 중앙·두 노드 offline 공급과 설치본795수집/실행/통과·신규0을 완료했다.
실제 두 source가 원래 원문·현재 원래 root/파일 차단·장치를 검증하고 자기 context4KiB A5/free/destroy를 수용했다.
각4기록과 GPU를 반복하지 않는 status/metadata 재생, source119·원래 S1 24,576바이트/차단 보존을 확인했다.
중앙 보존은 실제153,608바이트 요청이 공통64KiB 한도로413을 받아 아직 미완료다. 부분 보존/회계는 없다.
정확한 보존 POST만266,240바이트로 전달하는 수정과 관련4전체파일 **94수집·94실행·94통과·신규25**를 완료했다.
실패/오류/skip/중복0·경고2,2,488 code SHA·Ruff/format5·mypy4·새 `/tmp` DB 종료를 확인했다.
수정의 실제 공급·동일 기록 재전송·사고 결정은 남아 있다. 이전795와 합산하지 않으며 전체 수집/전수는 미실행이다.

[앞선977 공급과 원래 inode2개 실제 차단](incident-original-S1-installed-fence.md)의174참조는 보존했다.
이번 실제 공급236참조와 HTTP 수정21참조를 추가했다. TEST fixture와 실제 source 판정을 구분한다.

## 실제 상태와 남은 조건

중앙은 `50967912`의 기존3 Ready/사용자 worker0, gateway는 `f6f4b9d8` 그대로다.
노드 새 설치와 중앙·gateway 전체가 같은 최종 후보라는 P2 수용은 아직 아니다.
사고 `0cd14f4c-a948-416f-8b8f-c7006296eaac`는 AwaitingFencing이며,
**GPU 예약량2/Credit780μC Unknown**과 중앙 quarantine을 유지한다. 413 뒤35테이블에서 보존/회계 쓰기0을 확인했다.
기존 guard2는 유지했고 삭제 재시도·우회는 없다. 중앙 이미지 전환과 자기 context 진단2회만 수행했다.
driver·BPF·reset/reboot·DB migration은0이다.

다음 개발·시험은 아래 순서다.

1. HTTP 한도 수정을 중앙에 offline 공급하고 **동일한 원래 두 journal·요청·멱등키를 재전송**한다.
   실제 source 검증·GPU 호출·파일 차단·source 회전·driver/reset/reboot를 반복하지 않는다.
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
