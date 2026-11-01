# 권한 재검사 전송 비용 개선과 동일 Unknown 보호 검증

2026-11-01 · 기반 `6114a681` · v0.829 후속 / schema066.
[검증](../evidence/operating-r2-publisher-transport-2026-11-01.json).

## 실제 원인과 변경

workstation1 SSH가 복구됐고 세 노드 Ready·같은 UID/boot·기존 API/helper를 확인했다.
완료한 RBAC/member4/source4/설치를 반복하거나 더 높은 kubeconfig를 요구하지 않았다.
기존 publisher `current`의 읽기 전용 계측에서 SSAR 호출이 약1.2~1.3초로 대부분을 차지했다.

`RelayKubernetes.current`의 SSAR만 고정된
`/apis/authorization.k8s.io/v1/selfsubjectaccessreviews`에 `kubectl create --raw`로 POST한다.
고정된 built-in review이므로 generic create의 discovery/schema 부가 조회가 필요 없다.
새 HTTPS 구현·pool·worker·캐시·상태 권위·회계기는 만들지 않는다.
기존 PublisherKubernetes 상속 경로도 같은 변경을 사용한다.

기존 `_run`의 private kubeconfig FD/신원 전후 검사·같은 TLS transport/timeout/응답 상한을 유지한다.
매번 SSR의 계정·cluster/namespace UID·SSAR의 API version/kind/allowed true를 검증한다.
생성 전 node UID/boot/Ready/cordon 검사와 기존 journal/멱등성·UID/RV CAS도 그대로다.
권한 평가 실패·응답 유실·잘못된 응답·중복 JSON이면 즉시 실패하며 cache/fallback/자동 재시도0이다.
물리 GPU 반환·fence·정산 의미를 추가하지 않았다.

## 실제 A/B와 한계

같은 개발 호스트·계정·TLS·현재 두 노드에 대해 각 방식6회, 총12회의
GET 권한/current 검사 전체를 비교했다. 순서는 회차마다 바꿨다.
기존 방식 중앙값1,665.67ms, 고정 주소 방식482.27ms였고 각 노드/회차의 결과 digest가 같았다.
각 검사에서 기존6개 `_run` 호출을 모두 수행했다. SSAR는 매번 서버가 평가하는 virtual POST다.
권한 자체를 줄이거나 캐시해서 얻은 수치가 아니다.

이는 전체 관측기 준비·90초 실행 창·GPU 프로그램 성공의 증거가 아니다.
실제 publisher 생성/Secret 전송·source 재등록/활성화·host/BPF·GPU·DB/RBAC 변경0이다.
이전에 철회된 source의 private plan에서는 현재 대상 metadata만 읽었으며
오래된 source/owner/키를 다시 실행 권한으로 채택하지 않았다.
공식 최종 GET4/4는 Unknown6/예약 활성·ApiAbsent·Credit 보류180 microcredits/청구0·각 quota GPU2 유지다.

## 동일 Unknown의 기존 복구 계약 확인

기존 batch `RecoveryService`는 `require_batch`로 사용자 LWS를 CoordinatorMismatch로 거절한다.
`Investigations.change`는 조사 사건/검토·멱등·감사만 기록하며 예약 해제나 정산을 하지 않는다.
기존 운영 심사는 원래 NewAdmission pin과 같은 실행의 allocation/return 이력을 요구한다.
직전 실제 읽기 전용 조회에서 이 이력들이 없었던 사실을 이번 응답이나 새 pin으로 대체하지 않는다.
이 상태에서 실제 회수/정산 요청·새 프로젝트/예약·임의 SQL·timeout 해제0이다.

## 시험·보존

고정4,741SHA의 겹치지 않는9전체파일에서 **357수집/357실행/357통과**했다.
신규8개는 성공 후 권한 철회·응답 유실·잘못된 kind·중복 JSON에 대해 creation true/false의
동일 요청 재검사·단회 실패·fallback 없음이다. 기존 lifecycle/current/정리·응답 유실/journal·
원래 sequence/실패·경쟁·재시작 시험과 새/tmp PG Unknown 보호4개를 포함한다.
실패/오류/skip/중복/잔존 임시 PG0·Ruff check/format2·mypy1 통과다.
로컬 합성 GPU/cluster 결과와 실제 위 읽기 전용 계측은 구분한다.
현재 프로젝트 전체 수집/전수0·직전 관련/과거 전수 합산0이다.

audit26/직전23참조·중앙933/3ab·node933/ceaac·SQL001..066/uv.lock·원본11/동결45·
보존35DB 및 원래 원문/정리 이력 SHA를 보존했다. 최초 계측 응답 잘림은 성공 artifact로 복구 확인했고
읽기 전용 조회의 경로/배열 필터 실수는 성공 시험에 넣지 않았다. 비밀 출력/커밋0이다.

## 다음 개발·시험과 종료 조건

다음 필수 P1-O3/R2는 동일 Unknown의 원래 allocation/운영 차단 이력 부재를 다룰
정식 복구 계약·구현·실패/경쟁/재시작 검증이다. 물리 반환/재실행 차단의 실제 근거가 필요하며
더 높은 kubeconfig나 batch API/조사 의견·사후 pin·새 프로젝트/예약으로 해결하지 않는다.
이어 개선한 연속 경로의 기한 내 실제 GPU/LWS/NRI/raw/archive/headACK/current·유실/재전송/재시작·
독립 권위·기존 비영 원자 정산/claim·다중노드→동일P2 API/CLI/worker 여정→P3 장애/복구/
RPO·RTO/runbook/고정RC전수다. 완료 설치/권한 반복이나 선택 기능 추가0·첫 배포판 미완료다.
