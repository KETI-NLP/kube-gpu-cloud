# 공용 GPU 플랫폼 현재 개발 상태

2026-11-08 · 실제 중앙/gateway `3e2de0ec` / 노드 설치 제품 `a7c501d2`·986파일 / DB schema068.
첫 팀 사용 배포판은 **미완료**다. 로컬 후속 agent의 자원·LWS/Volcano metadata 변환을 보완했다.
[남은 필수 티켓](../handoff/sol-development/04-remaining-work.md) · [최신 구현·계약](member-pod-runtime-policy.md) ·
[최신 검증](../evidence/member-pod-runtime-policy-2026-11-08.json).

## 이번 실제 실행·구현·검증

공식 Credit binding CAS2→3으로 새 실행만 기동420초·사용60초·cleanup30초를 예산에 반영했다.
가격/한도/과거 실행은 그대로다. 자격1800초·native 최소1500초·최대600초 관측을 대조했다.
새 group63adf05f의 원래 bootstrap2/S1·관측/rawACK와 전체 Ready1회는 통과했다.
Pending13.057초/True32.082초는 실제 표본이며 남은5효과의 전체 기동 시간은 검증하지 못했다.
첫 bind1회는 sandbox 변환에서 거절됐고 activation/start·사용자 GPU·비영 정산은0이다.
보존한 실제 입력으로 자원량 비교 경로 손실과 controller annotation 누락을 재현했다. 더 높은 권한 문제는 아니다.

자원/emptyDir 비교의 원래 Pod 필드 경로를 보존하고 명시적 새 recipe로 고정 controller metadata만 파생한다.
임의 annotation·독립 정책 덮어쓰기·일반 문자열의 수량 정규화는 거절한다. 원래 권한/owner/UID·전후 Pod·CAS/회계는 그대로다.
관련18전체파일 **947수집/947실행/947통과·신규75**, 실패/오류/skip/중복0·경고2·341.89초다.
고정 소스·새 `/tmp` PG 종료·Ruff/format3·mypy2·보존35DB 비기동이다. 전체 저장소 회귀는 아직이다.
초기 TEST/환경 오류·보정59·직전467은 합산하지 않는다. 실제 입력의 미래 opt-in 로컬 재현2개는 통과했지만
**수정 agent2모듈은 아직 양 노드 미공급/실행 미검증**이다. 실패한 원래 packet을 고쳐 재실행하지 않았다.

원래 frame2 exit0/자격·FD·namespace 정리·S1 24,576바이트 SHA 보존·NRI557/545초 exit0·raw49/127을 확인했다.
임시26 UID/RV 정리·독립 socket stat·system Pods/quota0·기존 namespace labels/source119/설치를 보존했다.
선택35테이블18변경/17동일이며 원장·usage/정산·Credit posting은 같다.
**이번 GPU예약2/Credit1,020μC Unknown은 유지**한다. 사고 접수/공식 종결·물리 반환·정상 정산은 아직 아니다.

## 다음 개발·시험

1. 이번 새63adf05f만 기존 공식 사고·원래 봉인/현재 source·별도 계정 원자 결정으로 복구한다. 과거 종결 사고는 반복하지 않는다.
2. 수정 agent의 offline 배포물/설치본을 검증해 양 노드 새 경로에 공급하고 새 독립 recipe를 준비한다.
   같은 새 실행의 모든 bind/activate/start·실제 GPU·독립 rawACK·긍정적 종료/차단·비영 usage/release/원장/Credit/claim CAS를 수용한다.
3. 지원 다중노드 학습/LWS/ETA·실패/경쟁/재시작 P1 → 같은 설치 offline/TLS/분리DB/API·CLI·worker P2 →
   비영 복원/RPO·RTO/고정RC/전체 회귀/runbook P3를 끝낸다. 선택 기능·source/driver/reset을 추가하지 않는다.

## 직전 metadata 전송 — 이전 증분

[원래 UDS 전송](publisher-metadata-read-transport.md)은 관련467통과와 실제 metadata3회2.365→0.468초를 수용했다.
당시 중앙35/노드986은 같았고 읽기 표본을 GPU/정산 수용으로 바꾸지 않았다. 이번 신규947과 합산하지 않는다.
위 후속은 agent2모듈도 바뀌므로 당시의 노드 재공급 불필요 판단을 현재 변경에 적용하지 않는다.

Unknown/retirement·현재 권한/CAS/멱등/불변 이력/원자 회계를 유지한다. 404·Pod 종료·누락·timeout·서명/ACK·
합성 증거만으로 반환/차단을 추정하지 않는다. 종결 사고·공급·source 회전·driver/reset과 선택 기능을 추가/반복하지 않는다.

## 이전 증분

[6ff338b3까지 상태 원문](status-history-through-6ff338b3.md) · [두 노드 공급·설치본365](pod-defaults-runtime-supply.md) ·
[Pod false 생략 수정](pod-namespace-default-projection.md). 이력의 당시 다음 작업을 현재 티켓으로 반복하지 않는다.
