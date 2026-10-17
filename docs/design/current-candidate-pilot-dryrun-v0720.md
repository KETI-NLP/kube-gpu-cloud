# v0.720 — 후보718의 현재 pilot admission·스토리지 대조

고정 제품 소스 `5bdb283` / schema062·같은 전체 회귀77364를 유지한다. [실제 원문·독립 대조](../evidence/current-candidate-pilot-dryrun-v0720-2026-10-17.json). 생산/TEST 변경·신규 pytest 수집/실행/통과0이며, 전수가 읽는 main은 바꾸지 않고 문서 branch만 커밋한다. 전체681파일21512건의 최종 수용은 대기 중이다.

## 현재 환경과 영향 범위

GET-only로 기존 제품 namespace UID·노드/Deployment/Pod/PVC를 대조했다. WS1/Spark는 기존 UID/boot에서 Ready·uncordoned, WS2는 Ready·기존 cordon 유지다. 제품4개는 image690/Ready1씩·원래 Pod Ready/restart0이고 DB/OIDC도 Ready/restart0이다. 이 메타데이터를 새 user GPU 실행·전체 inventory·fence/물리 반환·정산 증거로 승격하지 않는다.

DB/archive PVC2개는 Bound이고 현재 Longhorn volume2개의 engine은 WS1 running이다. **각각 WS1/Spark에 RW1개씩·running/failedAt 빈 값**으로 연결되며 기존 desired3/실제RW2의 degraded 표시를 유지한다. v637에서 복원한 양 노드 copy가 다시 단일 copy로 줄었다는 증거는 아니다. 목표 수를2로 낮추거나 세 번째 노드를 추가/uncordon·replica 삭제/salvage·재설치하지 않았다. 이는 완전 데이터 일치·HA·RPO/RTO 수용도 아니다.

## 같은 승인 대상의 실제 server dry-run

기존 승인된 `gpu-platform-pilot-release-v0580`의 **원래 Secret UID1개·제품 Deployment UID4개만** 사용했다. v713 당시 대상과 현재 namespace/node UID·boot·Ready/Deployment UID를 먼저 대조하고, 기존 공식 설치자가 현재 subject/cluster/namespace/node 신원·쓰기 사이 current 재검사·CAS·non-release 보존을 그대로 수행했다. 임의 resource/새 권한/새 installer는 없다.

새 LOCAL 후보718의 고정 image config ID·manifest로 **실제 server dry-run5건 모두 exit0**이다. 설치자 runner의 CLI 호출은 GET33·SELF_IDENTITY6·SERVER_DRY_RUN_ONLY5이며, discovery를 포함한 HTTP 요청 총수로 세지 않는다. self identity/admission 호출은 단순 GET-only가 아니라 영속 효과 없는 서버 검증이다. 실제 apply/import/Pod 재시작·host/DB/GPU·중앙 회계 효과0이다.

전후 Secret data/resourceVersion·Deployment spec/labels/UID/generation의 집계 해시가 일치했다. Secret 원문은 메모리/stdin에서만 사용하고 파일·출력·커밋하지 않았다. 공개 기록은 메타데이터/해시/요청 종류만 포함하며 raw data/token/password/DSN 필드 부재도 확인했다. dry-run 성공은 노드 image 반입·후보 Ready나 P1/P2/P3 수용이 아니다.

## 다음 개발·시험

같은77364의 실제 종료·worker8개·모든 실패/raw collection/JSONL/report/JUnit/source1713 전후SHA를 대조한다. 새 종료 감사기는 v2의 상세 `failure_details` 분리를 유지하고 현재21512/source1713에 맞춰 준비·AST 검사만 했다. **실제 원래 handle 종료 코드가 관측된 뒤에만** 한 번 실행한다. timeout/출력 부재/파일 하나만으로 종료를 추정하거나 전수를 재시작하지 않는다.

전수 수용 후 같은 build의 남은 실제 전달/core hook·현재 권한/영향 범위를 대조하고, 같은 user GPU/독립 allocation/end/fence/전체 inventory/host FD-VMA/S1/raw/archive/headACK/current·기존 중앙 비영 usage/release/원장/Credit·지원 다중노드/진척·ETA/중지/drain→같은 설치P2 공식 offline/TLS/분리DB/API·CLI·worker/access/복구→P3 고정 지원 범위의 장애·upgrade·민감 backup/restore/RPO·RTO/runbook/RC를 수용한다.

거절된 source/ELF 전달을 재시도/재포장하지 않았다. SQL001..062/uv.lock/원본11/동결45·native/서명/dump·oldGap/Unknown180과 과거 Finish/Begin 정확한 원인 미확정을 보존한다. 제품 마지막 실제 image690/수용694·697 철회·후보718 LOCAL·첫 팀 사용 배포판 미완료다.
