# 고정 소스 전체 로컬 회귀 수용과 실제 배포 잔여 조건

2026-10-31 UTC · 시험 commit `6ead2f776f83be92fce5a5887418cded7cfe7255` · v0.829 후속 · schema066.
[검증](../evidence/operating-full-regression-acceptance-2026-10-31.json) ·
[직전 보정](operating-cold-decoder-isolation.md) ·
[실제 R2 연결 경계](operating-r2-gateway-acceptance.md).

## 이번에 완료한 검증

동일한 고정 소스의 현재 전체 **33,847개를 수집·실제 실행·통과**했다.
실패·오류·건너뜀은 각각 0개다. 단순 수집이나 JUnit 개수만으로 통과를 표시하지 않았다.
독립 집계에서 각 ID의 setup/call/teardown이 모두 passed인지 확인했고,
전체 ID의 중복·누락 0개와 원래 8개 worker의 정상 종료를 대조했다.
7개 묶음은 각 4,231개, 나머지 1개는 4,230개다.

전체 실행 전후 **4,695개 파일 SHA가 동일**했고 원래 작업은 exit0으로 종료됐다.
각 worker의 새 `/tmp` PostgreSQL fixture를 정리한 뒤 잔여 postmaster PID 파일 0개를 확인했다.
기존 보존35DB를 시작하거나 migrate하지 않았다.

기존 Python 3.12.3 분리 시험 환경·offline Go·로컬 Unix socket/TLS·합성 관측·새 PostgreSQL을 사용했다.
로컬 동시성만 직전 16개에서 8개 묶음으로 줄였으며 현재 전체 ID와 파일 내 순서를 유지했다.
시험 제외, 제품/native/기존 TEST 기한 완화, 이전 소스의 통과 이월은 0이다.
이전 이력은 파일 실행 순서에만 사용했다. 관찰 대기가 끝났다는 이유로 원래 작업을 재시작하지 않았다.

## 이전 실패와 이번 통과의 구분

직전 관련 9개 전체 파일의 318개 통과와 새 8개 시험은 그대로 보존하며 전체 통과 수에 별도로 더하지 않는다.
이전에 실패한 격리 디코더와 Go 사전 생성의 원래 ID도 이번 전체 실행에서 세 단계 모두 통과했다.
이는 당시 Go 관찰 10초 실패의 원인이 확정됐다는 뜻은 아니다. 원인은 여전히 미확정이다.
기존 정상 경로·현재 권한/CAS·원래 Finish 거절과 최초 예외 보존·native 기한은 그대로다.

직전499의 33,839개 수집/10,258개 실제 call/10,256개 통과/실패2,
자기 worker8의 조건부 pidfd SIGINT1과 원래 16개 종료/임시 DB 정리 기록은 변경하지 않았다.
첫 관련 316개 통과/실패2와 별도 진단3/5개도 이번 통과로 재분류하거나 가산하지 않았다.

## 증거와 보존

비공개 `.local/regression-evidence/operating-full-cold-decoder-20261031/`의
`terminal-audit.json`은 **58개 참조**를 봉인한다. SHA256은
`797c8103893bec6327dde842c0d26532cdc8c14eb4a8f5001023d4b13e9cdfd8`이다.
수집 ID·세 단계 로그·각 worker/JUnit/결과·실행 계획·소스 전후 SHA·실행기/집계기를 연결한다.
원래 실행의 실제 경과 시간은 15,572.529104182497초다. 완료 날짜나 실제 배포 소요 시간의 예측이 아니다.
직전 관련 검증52참조와 직전 전체 실패106참조도 그대로 검증·보존했다.

전수 관찰 중 실제 클러스터에서는 인증/metadata 26회만 확인했다.
원래 R2/gateway/실행영역 UID, gateway Pod2 Ready/restart0, native RuntimeClass와
scoped10 부재/기존 generic10 UID를 해당 관찰 시점에 대조했다.
Secret 조회·exec·실제 변경은 0이다. 이 읽기 전용 기록은 실행·현재 예산·GPU·정산 증거가 아니다.

제품 payload **933파일/3ab4e1747590**, SQL001..066, uv.lock, 원본11문서 hash, 동결45자료를 보존한다.
이번 제품/운영 도구/TEST 변경, image 빌드·반입, host/native 설치·reset·재부팅은 0이다.
실제 DB/PVC/자격/RBAC/host/GPU/Unknown·기존 중앙 원장/Credit 변경도 0이다.
문서 갱신 commit의 구현 소스는 시험 commit과 동일하게 대조한다.

## 미완료와 다음 필수 작업

**이번 수용은 개발 호스트의 전체 로컬 회귀이며 첫 배포판·실제 GPU·독립 allocation/fence·비영 정산·RC 수용이 아니다.**
완료한 설치·이미지·시험 준비를 반복하거나 선택 기능을 추가하지 않는다.

1. **P1-O3/R2:** 앞서 자동 안전 검토가 보류한 같은 scoped canonical10 설치/이번 미사용 generic10의 원래 UID 조건 철회 범위를 확인한다.
   더 높은 kubeconfig의 문제가 아니며 내부 목표 재개를 새로운 승인으로 해석하거나 차단을 우회하지 않는다.
2. 현재 권한·원래 UID·정확 replay·같은 Draft/scope/정책/gateway의 현재성·예산을 재검사한다.
   member 읽기/placement/catalog을 연결하고 예약 전에 원래 중앙 소비자 종료와 단일 gateway 소비자 handoff를 확인한다.
3. 같은 실제 실행의 NRI/source/raw/archive/head/ACK/current·응답 유실/재전송/재시작·GPU/LWS/TLS·운영 종료·
   독립 allocation/fence 심사·기존 중앙 usage/release/원장/Credit의 비영 원자 정산·지원 다중노드를 수용한다.
   API404·Pod 종료·관측 누락·합성 fixture·ACK·옛 S1/닫힌 FD를 반환 권위로 채택하지 않고 Unknown을 임의 해제하지 않는다.
4. **동일 P2**의 완전 offline/TLS/분리 DB 역할·공식 API/CLI/worker 사용자·제한 자격/거절/철회·중지/정산/재시작 복구를 마친다.
5. **P3**의 지원 범위·동시 사용자·장애/upgrade·민감 backup/restore·외부 source/key/epoch 회수·RPO/RTO·운영 runbook·RC를 검증한다.
   후속 구현이 바뀌면 이번 옛 소스 통과를 최신 소스 전수로 표시하지 않는다.
