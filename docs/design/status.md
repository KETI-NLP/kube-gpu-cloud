# 공용 GPU 플랫폼 현재 개발 상태

2026-11-08 · 실제 중앙/gateway `3e2de0ec` / 노드 설치 제품 `a7c501d2`·986파일 / DB schema068.
첫 팀 사용 배포판은 **미완료**다. 현재 필수는 **새 원래 실행의 전체 기동 시간·정상 GPU·비영 정산 P1 수용**이다.
[남은 필수 티켓](../handoff/sol-development/04-remaining-work.md) · [최신 구현·계약](publisher-metadata-read-transport.md) ·
[최신 검증](../evidence/publisher-metadata-read-transport-2026-11-08.json).

## 이번 구현·검증

기존 owner-private UDS proxy로 publisher 메타데이터 전송 비용을 줄였다.
매 객체의 새 SSR/SSAR·namespace/node UID/boot·사양·상태 검사는 그대로이며 객체/권한 캐시는 없다.
경로·PID/thread·원래 자격 FD를 고정하고 범위 내 exec/변경 요청·오류 후 fallback/재시작을 거절한다.
실제 review201을 확인해 POST200/201을 처리하며 GET/선택적404의 기존 의미는 유지한다.

관련10전체파일 **467수집/467실행/467통과·신규50**, 실패/오류/skip/중복0·경고4·494.88초다.
새 `/tmp` PG 종료·고정 소스·Ruff/format5·mypy4다. 보완 전461과 예비 시험은 합산하지 않는다.
전체 저장소 수집/회귀는 아직이며 TEST API/fixture는 실제 allocation/fence 권한이 아니다.

실제 같은 metadata/권한 검사3회는 기존2.365초→UDS0.468초였다. GET15/POST review6을 매번 요청했다.
질의 전달 subprocess21→0이며 별도 proxy1/초기 whoami1은 구분한다. 자기 proxy/복제 FD/socket 정리·원래 FD 보존이다.
이 표본은 전체 Ready/GPU/정산 수용이 아니다. 중앙 READ ONLY35와 설치·node/boot/helper는 전후 같다.
새 cluster 객체·exec·GPU/BPF·RBAC·예산 변경0이다. 설치986/양 native 폐쇄·이전 공급/원문 보존 증거,
SQL68/lock/원본11/동결45/내구92·보존35DB 비기동을 유지했다. 이번 감사39참조다.
개인 어댑터의 하위 출력 경로 오류와 실제201 거절은 보존했고 객체/설치를 재실행하지 않았다.

## 다음 개발·시험

1. 새8bce3de6 설치를 재공급하지 않고 최신 원래 installer에 연결한다. 기존 기동 창/예산 모델을 재구현하지 않는다.
   실제 준비·매 효과 전체 Ready·native 동작·deadline/drain과 자격/최대600초 관측을 함께 대조하고 필요한 사전 설정만 적용한다.
   같은 실행의 정상 GPU·독립 raw/headACK·긍정적 종료/차단·기존 비영 usage/release/원장/Credit/claim CAS를 수용한다.
2. 지원 조합의 양 노드 학습/LWS·정확성·진척/ETA·기한/중지/drain·rank/source Gap/재전송·재시작/경쟁 P1을 끝낸다.
3. 같은 설치 offline/TLS/분리DB/migrate→owner bootstrap→check/공식 API·CLI·worker P2,
   비영 backup/restore·외부 source/key/epoch 회수·RPO/RTO·고정RC/전체 회귀/runbook P3를 수용한다.

Unknown/retirement·현재 권한/CAS/멱등/불변 이력/원자 회계를 유지한다. 404·Pod 종료·누락·timeout·서명/ACK·
합성 증거만으로 반환/차단을 추정하지 않는다. 종결 사고·공급·source 회전·driver/reset과 선택 기능을 추가/반복하지 않는다.

## 이전 증분

[6ff338b3까지 상태 원문](status-history-through-6ff338b3.md) · [두 노드 공급·설치본365](pod-defaults-runtime-supply.md) ·
[Pod false 생략 수정](pod-namespace-default-projection.md). 이력의 당시 다음 작업을 현재 티켓으로 반복하지 않는다.
