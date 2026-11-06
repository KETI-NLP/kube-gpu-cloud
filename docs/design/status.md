# 공용 GPU 플랫폼 현재 개발 상태

2026-11-06 · 기반 `3f761794` / v0.829 후속 / DB schema068.
첫 팀 사용 배포판은 **미완료**다. 현재 필수 작업은 **P1-O3/R2의 기동 전 중단 복구**다.
[남은 전체 범위](../handoff/sol-development/04-remaining-work.md) ·
[이번 실제 공급과 거절](incident-native-installed-denial.md) ·
[검증](../evidence/incident-native-installed-denial-2026-11-06.json).

## 이번에 완료한 범위

현재 제품976파일·7wheel과 결속된 amd64/arm64 native 묶음을 offline 빌드해 두 노드의 새 비활성 경로에
설치했다. 기존967파일 설치·모든 기존 manifest·source119파일·키·원래 S1 원문24,576바이트와 이력은 보존했다.
설치본 관련8전체파일은 **263수집·263실행·263통과·신규0·실패/오류/skip/중복0·경고2**다.
직전 소스263은 더하지 않는다. 전체 저장소 수집/전수 실행은 이번0이다.

설치된 공식 retire/status 명령으로 원래 S1에 deny-only 표식2개를 보존하고, 별도 프로세스의 재생2회를
확인했다. 공식 명령8회와 설치된 새 S1 gate의 거절을 수용했다. 옛 바이너리를 덮어쓰거나 재활성화하지
않았으며, 모든 옛/커널 실행 경로의 fence 또는 장치 재수용을 증명한 것은 아니다.
임시4객체는 UID/RV 조건으로 정리했고 quota0·임시 운영자 자격 제거를 확인했다.

## 실제 상태와 남은 조건

중앙은 `a1a76d6a`의 기존3 Ready/사용자 worker0, gateway는 `f6f4b9d8` 그대로다.
노드 새 설치와 중앙·gateway 전체가 같은 최종 후보라는 P2 수용은 아직 아니다.
사고 `0cd14f4c-a948-416f-8b8f-c7006296eaac`는 AwaitingFencing이며,
**GPU 예약량2/Credit780μC Unknown**과 중앙 quarantine을 유지한다. 전후35테이블은 동일하다.
기존 guard2는 유지했고 삭제 재시도·우회는 없다. 서비스·driver·BPF·GPU·reset/reboot·DB migration은0이다.

다음 개발·시험은 아래 순서다.

1. 원래 기동 전 종료와 **현재 실행 종료·자원 회수·장치 재수용**의 적격 생산자/검증기를 연결한다.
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
