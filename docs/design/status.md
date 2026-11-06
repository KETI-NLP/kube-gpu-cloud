# 공용 GPU 플랫폼 현재 개발 상태

2026-11-06 · 실제 중앙 제품 코드 `3e2de0ec` / v0.829 후속 / DB schema068.
첫 팀 사용 배포판은 **미완료**다. 기동 전 사고 복구는 끝났으며 현재 필수 작업은 **P1 정상 GPU·비영 정산 수용**이다.
[남은 전체 범위](../handoff/sol-development/04-remaining-work.md) ·
[이번 실제 source 검증과 HTTP 수정](incident-pre-native-installed-probe.md) ·
[최종 실제 검증](../evidence/incident-pre-native-disposition-2026-11-06.json).

## 이번 로컬 후속

[실행 요청 중단 뒤 공식 조회](admission-restart-inspection.md)를 추가했다. 첫 HTTP 전에 대상/키 SHA를
내구 기록하고, 별도 process는 원래 intent/응답과 현재 API를 GET-only로 대조한다. 응답 유실과
NetworkPolicy CAS 유실을 재발행하거나 현재 상태·404로 실행/반환·회계 권한을 만들지 않는다.
실제 보존된29파일의 옛 형식도 무변경으로 대조했다. 새 원격/GPU 호출·공급은0이며 아래 실제 P1 수용을 대신하지 않는다.
[관련6전체파일246수집/실행/통과·신규43](../evidence/admission-restart-inspection-2026-11-06.json),
실패/오류/skip/중복0·경고2다.2,490 SHA·새 `/tmp` PG 종료·Ruff/format3·mypy2를 확인했다.
TEST 한 단언의 형식 정리/AST 동일 대조 뒤 재검증1개는 고유246에 더하지 않는다. 전체 저장소 수집/전수·실제 공급은0이다.
오래된 수정계획·운영 계약의 현재/이력 표기도 사고 종결 상태에 맞춰 보정했다. 조회 도구를 GPU 시험의 새 gate로 만들지 않는다.

## 이번에 완료한 범위

후보 `50967912` 제품985파일의 중앙·두 노드 offline 공급과 설치본795수집/실행/통과·신규0을 완료했다.
실제 두 source가 원래 원문·현재 원래 root/파일 차단·장치를 검증하고 자기 context4KiB A5/free/destroy를 수용했다.
각4기록과 GPU를 반복하지 않는 status/metadata 재생, source119·원래 S1 24,576바이트/차단 보존을 확인했다.
실제153,608바이트 요청의 공통64KiB 한도413을 수정해 정확한 보존 POST만266,240바이트로 전달한다.
관련4전체파일 **소스94수집/실행/통과·신규25**, **설치본94수집/실행/통과·신규0**을 확인하고 중앙에 공급했다.
같은94를188로 더하지 않으며 이전 후보795와도 합산하지 않는다. 실패/오류/skip/중복0·pytest별 경고2다.
동일한 원래 두 journal/body/key를 GPU 재호출 없이 보존하고 기존 별도 관리자·CAS·원자 회계/감사로 해당 사고를 종결했다.
원래 GPU예약2/Credit보류780μC·연결quota6개만 반환했다. 과거 사용량/attempt Unknown·grant·영구 retirement는 보존했다.
물리 반환·정상 측정 정산은 false이며 계정 분리는 독립된 사람의 심사를 뜻하지 않는다.
2,488 code SHA·Ruff/format5·mypy4·새 `/tmp` DB 종료를 확인했다. 전체 저장소 수집/전수는 미실행이다.

[앞선977 공급과 원래 inode2개 실제 차단](incident-original-S1-installed-fence.md)의174참조는 보존했다.
이번 실제 공급236참조·HTTP 구현21참조·최종 실제 결정145참조를 보존했다. TEST fixture와 실제 source 판정을 구분한다.

## 실제 상태와 남은 조건

중앙은 `3e2de0ec`의 기존3 Ready/사용자 worker0, 노드 설치는`50967912`, gateway는`f6f4b9d8`다.
노드 새 설치와 중앙·gateway 전체가 같은 최종 후보라는 P2 수용은 아직 아니다.
사고 `0cd14f4c-a948-416f-8b8f-c7006296eaac`는 **ResolvedOperatorBorneUnmeasured**다.
원래 보류와 해당 node quarantine을 해소했다. 선택35테이블의 정확한 delta와 별도 동일-key 재생의 추가 쓰기0을 확인했다.
기존 guard2는 유지했고 삭제 재시도·우회는 없다. GPU 호출은 자기 context 진단2회이며 사고 결정의 추가 호출은0이다.
driver·BPF·reset/reboot·DB migration은0이다.

다음 개발·시험은 아래 순서다.

1. 전역 임시 GPU/scoped Pod 차단2개의 원래 UID 조건 철회 범위 확인을 마치고 정상 GPU 수용을 진행한다.
   현재 두 객체는 유지하며 미완료 철회를 재시도/우회하지 않았다. 원래 attempt는 다시 실행하지 않는다.
2. 같은 GPU 정상 사용자 계산→원문/headACK→실제 종료/차단→비영 중앙 정산·반환을 같은 새 실행 ID로 수용하고,
   지원 다중노드 학습/LWS·진척/ETA·기한·rank 장애·재전송·worker 재시작을 검증한다.
3. 같은 설치의 P2 offline/TLS/분리 DB 역할·공식 사용자 여정, P3 비영 원장 복원·운영·고정RC/최종 회귀로 마친다.

이전 종결 사고·완료한 접수/참조·설치·source 회전·driver/reset/reboot를 다시 다음 작업으로 만들지 않는다.
SQL001..068·uv.lock·원본11·동결45·내구92·보존35DB 비기동과 기존 중앙 회계 경로를 유지한다.

## 상세 계약과 이력

[현재 복구 적용성](current-recovery-applicability.md) · [운영 반환 계약](first-release-operating-contract.md) ·
[수정계획](release-simplification-revision-plan.md) · [시험 안내](../handoff/sol-development/05-test-runbook.md).
이전 상태19,639줄은 [3f761794까지의 상태 이력](status-history-through-3f761794.md)에 bytes 그대로 보존했다.
그 안의 당시 다음 작업은 현재 지시가 아니다. 티켓별 원래 상세 계약도 남은 작업 문서의 이력 링크에서 확인한다.
