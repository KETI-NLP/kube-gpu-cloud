# v0.699 — V6 후보 release-only 설치자 LOCAL 준비

기준 `81cc1e3e3f097ae260c3de928f892edf5361174a` / schema062. [검증 기록](../evidence/v6-release-installer-readiness-v0699-2026-10-17.json). 준비된 제품 후보는 sourcee1bcd81/image697이고 실제 마지막 제품은 source75d4796/image690/v694다. 이번은 로컬 설치자 보정이며 실제 공급·배포·GPU·정산 수용이 아니다. 첫 배포판은 미완료다.

## 계약·구현

기존 공식 설치자의 닫힌 release 목록이690까지여서 준비된697 후보를 거절했다. `scripts/update_release_pilot_runtime.py`의 허용 집합에 검토된 `v0.697` 한 문자열만 추가했다. 사용자 입력의 임의 버전·인접 미검토696/698·개행은 기존 외부 I/O 전 검사에서 계속 거절한다. 일반적인 버전 범위/최신 자동 선택·새 권한/SQL/API/회계기는 만들지 않았다.

현재 subject·cluster/namespace UID·node UID/boot/Ready를 쓰기 사이 다시 확인하고, 기존 Secret release material과 네 Deployment의 image/spec만 CAS로 전이하는 계약을 유지한다. Secret/Deployment 응답 유실과 재시작은 원래 UID·현재 resourceVersion으로 재검사한다. 이미 적용된 효과는 반복하지 않으며 foreign/mixed/동시 non-release 변경은 거절한다. DB/TLS/OIDC/archive/catalog/scope/DSN 등 non-release 값과 기존 schema062, 현재 권한·불변 영수증·원자 회계/감사 경계는 그대로다.

## 실제 수행한 시험과 후보 불변

관련14파일643개를 수집·실행·통과했다. 신규10개·경고2·실패/오류/skip0이며 JUnit node ID와 collection이 정확히 일치한다. 추가한7개 양성·경쟁 사례는 응답 유실/멱등 재실행1, same-schema dry-run/apply2, 마지막 foreign target1, 쓰기 사이 subject/boot/namespace 상실3이다. 추가한3개 음성 사례는 미검토696/698/개행697을 외부 I/O 전에 거절한다. 실제 cluster/DB/권한 port는 TEST이며 fixture Ready를 실제 수용으로 표현하지 않는다.

baseline633개는 collection만 했고 실행/통과 수에 더하지 않는다. source1704 SHA는 최종 관련 시험 전후 동일하며 이전1702개는 불변이다. 이번 바뀐 두 source는 설치자와 그 시험뿐이다. 전체 프로젝트 회귀 수집/실행0이고 이전3865 통과를 이번 결과에 더하지 않는다.

기존 후보의 wheel↔현재 source payload756 SHA `bf4b3985af6854b88273d8f96a8667ac834ec781e5a72817323d0a86cb1669ab`와 whole ARM frontend 입력이 같다. v698 private91개 SHA를 재확인했다. 제품 wheel/image/capsule을 재빌드·relabel하지 않았으며 candidate source/image는 계속 e1bcd81/697이다. 개발699의 설치자 변경을 새 제품 배포로 표시하지 않는다.

## 영향·미완료

원격 source/진단 전달·클러스터·host·운영DB/보존35DB·Docker build·새 hook/GPU·중앙 비영 정산0이다. SQL001..062/uv.lock/원본11/동결45·native·역사적 원문/dump·oldGap/Unknown180/예약/Credit/slot을 보존했다. 이전 전달 범위 요청에는 답변이 없으며 거절된 작업을 재시도/우회하지 않았다. 설치자 LOCAL 준비는 ALL-driver·독립 end/fence/물리 반환이나 P1/P2/P3 전체 수용이 아니다.

다음 **P1-O3/R2:** 대기 중인 데이터 전달 범위 응답을 확인하고 같은 build의 exporter/peer 마지막 참조·전역 core hook 영향을 검증한다. 준비된 공식 V6 후보와 새 불변 ARM 설치를 같은 원래 capture에 연결하며 설치만 반복하지 않는다. 전체 inventory/독립 current/end/fence/host FD-VMA→같은 실제 user GPU/S1/raw/archive/headACK/current→기존 중앙 비영 usage/원장/Credit→지원 다중노드/진척·ETA/중지·drain→같은P2 여정/복구→P3 장애/backup·restore/RPO·RTO/runbook/RC·고정 source 전수다. 부분 metadata 권위 승격·과거 Gap/Unknown 소급 해제0이다.
