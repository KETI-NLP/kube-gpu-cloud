# 공용 GPU 플랫폼 현재 개발 상태

## 현재 — 2026-11-08 runtime 경로 사전검사

[계약·실제 원인](runtime-path-preflight.md) · [검증](../evidence/runtime-path-preflight-2026-11-08.json).
첫 배포판은 **미완료**다. 새6bb61cc1은 publisher/전체 Ready 뒤 첫 bind의 upstream 소켓 불일치로 거절됐다.
activation/start·사용자 GPU·비영 정상 정산0이다. 잘못된 개인 author 선언과 예약 전 교차 검사 누락을 확인했다.
host frame의 prefix/RPC/netns/static·유효 원문 교차 검사를 추가했다. 자동 경로 수정·실패 packet 재전송은 없다.
관련13전체파일 **488수집/488실행/488통과**·신규42·실패/오류/skip/중복0·경고2·76.62초다.
새 `/tmp` PG 종료·Ruff/format3·mypy1·SQL68/lock/원본11/동결45/내구92·보존35DB 비기동을 확인했다.
초기467통과/21 setup 오류·직전551/947은 합산하지 않는다. 전체 저장소 회귀는 아직이다.
원래 frame/관측2개씩 exit0·26UID 정리·자기 caller 종료·S1 24,576바이트/source119 보존을 확인했다.
이번 사고a0ecec30만 원래 차단/불변 봉인·기존 source 각4기록·자기4KiB 검증과 별도 계정의 공식 결정dacc5023으로 종결했다.
해당GPU2/hold1,020μC·quota6만 반환했고 결정35테이블7변경/28동일·금액0 사고 표지1·재전송 추가 쓰기0이다.
과거 Unknown/영구 retirement·물리 반환/정상 정산 false는 유지한다. 계정 분리는 독립된 사람이 아니다.
노드a9bb9961/03531b09/986·중앙/gateway3e2de0ec·schema068은 같고 재공급/source/driver/reset/RBAC 변경0이다.

다음 개발·시험은 새 독립 author의 올바른 upstream 소켓 선언과 양 packet의 예약 전 검사 → 같은 정상 사용자
GPU·독립 raw/headACK·긍정적 종료/차단·비영 정산/예약·claim CAS P1-O2/O3다.
이어 지원 P1 → 같은 설치 P2(필수 개인 glue 공식화) → 비영 복원/고정RC·전체 회귀 P3를 끝낸다.

## 직전 publisher Pending — 이전 증분

2026-11-08 · 실제 중앙/gateway `3e2de0ec` / 노드 새 설치 제품 `a9bb9961`·986파일 / DB schema068.
첫 팀 사용 배포판은 **미완료**다. publisher 준비의 일시적 NotReady를 보완하고 이번 실행만 공식 종결했다.
[남은 필수 티켓](../handoff/sol-development/04-remaining-work.md) · [현재 계약·실제 범위](publisher-ready-pending.md) ·
[최신 검증](../evidence/publisher-ready-pending-2026-11-08.json).

## 이번 구현·실제 복구

새 group4d051c61은 publisher 생성 전 관측 Ready 경쟁에서 중단했고 native bind/activate/start·정상 사용자 GPU/정산은0이다.
host 도구2개의 typed Pending만 보완했다. 효과 없는 같은 journal만 대기하며 권한/신원·graph·deadline·불명확한 효과의 거절은 유지한다.
원래 frame/관측2개씩 exit0·S1 24,576바이트·source119·23UID 정리/자기 caller 종료를 확인했다.
이번 사고bfb57321만 원래 종료/S1·신규 실행 차단·불변 봉인·기존 source의 자기4KiB 생성/해제/종료로 검증했다.
별도 플랫폼 계정의 공식 원자 결정2924f1ab로 예약GPU2/hold1,020μC·quota6개만 반환했다.
결정35테이블은7변경/28동일·금액0의 사고 표지1개이며 같은 키 재전송의 추가 쓰기는0이다.
과거 Unknown·원래 attempt 영구 retirement·물리 반환/정상 정산 false는 유지한다. 별도 계정은 독립된 사람이 아니다.

관련12전체파일은 **551수집/551실행/551통과**·신규24·실패/오류/skip/중복0·경고4·581.82초다.
새 `/tmp` PG 종료·고정 소스·Ruff/format3·mypy2·SQL68/lock/원본11/동결45/내구92·보존35DB 비기동을 확인했다.
집중24·초기 fixture 오류/중단 보고83건 중59통과·직전947은 최종 회귀 수에 합산하지 않는다. 전체 저장소 회귀는 아직이다.
노드03531b09/986·중앙/gateway·source119·기존 S1/설치/보호자료를 유지했다. host 도구만 바뀌어 노드 재설치는 없다.
driver/reset/RBAC/서비스/source 회전은0이며 이번 사고 종결을 정상 GPU/비영 정산 성공으로 바꾸지 않는다.

## 다음 개발·시험

1. 이번 Pending 보완을 쓰는 새 원래 paired 수명에서 정상 사용자 GPU·비영 정산 P1-O2/O3를 수용한다.
   같은 새 실행의 모든 bind/activate/start·실제 GPU·독립 rawACK·긍정적 종료/차단·비영 usage/release/원장/Credit/claim CAS P1-O2/O3를 수용한다.
   현재420초 기동/60초 사용·drain/자격/관측 예산을 대조한다. 실패 packet이나 과거 시각은 바꾸지 않는다.
2. 지원 다중노드 학습/LWS/ETA·실패/경쟁/재시작 P1 → 같은 설치 offline/TLS/분리DB/API·CLI·worker P2 →
   비영 복원/RPO·RTO/고정RC/전체 회귀/runbook P3를 끝낸다. 선택 기능·source/driver/reset을 추가하지 않는다.
   필수 개인 glue의 공식 도구 통합은 P2에 남는다. 완료한 사고·공급은 반복하지 않는다.

## 직전 공급·metadata 전송 — 이전 증분

[제품a9bb9961의 offline 공급](member-policy-runtime-supply.md)은 양 노드03531b09/986·설치본947통과를 수용했다.
이번 host 도구 수정은 이 agent 공급을 반복하지 않는다. 당시 group63ad 사고와 이번 group4d05는 별개다.

[원래 UDS 전송](publisher-metadata-read-transport.md)은 관련467통과와 실제 metadata3회2.365→0.468초를 수용했다.
당시 중앙35/노드986은 같았고 읽기 표본을 GPU/정산 수용으로 바꾸지 않았다. 이번 설치본947과 합산하지 않는다.
그 뒤 agent2모듈에 필요한 공급은 완료했다. 이번 host 도구2개만의 변경에는 노드 재공급이 필요하지 않다.

Unknown/retirement·현재 권한/CAS/멱등/불변 이력/원자 회계를 유지한다. 404·Pod 종료·누락·timeout·서명/ACK·
합성 증거만으로 반환/차단을 추정하지 않는다. 종결 사고·공급·source 회전·driver/reset과 선택 기능을 추가/반복하지 않는다.

## 이전 증분

[6ff338b3까지 상태 원문](status-history-through-6ff338b3.md) · [두 노드 공급·설치본365](pod-defaults-runtime-supply.md) ·
[Pod false 생략 수정](pod-namespace-default-projection.md). 이력의 당시 다음 작업을 현재 티켓으로 반복하지 않는다.
