# 노드 relay의 내구 생성과 UID 조건부 정리

2026-10-03 KST, 기준 `afea833`의 개발 증분 v0.268이다. 제품 package v0.263·actual image v0.259/schema062는
유지한다. [원본 ACK 재개](observation-node-relay-v0267.md)의 다음 공백이었던 실제 변경 lifecycle을
[운영자 CLI](../../scripts/run_observation_node_relay.py)로 구현했다. [검증 기록](../evidence/observation-relay-lifecycle-v0268-2026-10-03.json)은
로컬 mock/native CLI·새 `/tmp` DB 시험이며 actual relay 생성·node ACK 수용으로 해석하지 않는다.

## 생성과 정리의 분리

CLI의 `init|status`는 로컬 작업이다. `dry-run|create-next|observe|delete-next`는 고정 plan SHA·현재 event head와
명시적인 node ACK 쓰기/source bearer 전달 범위 flag를 요구한다. 기존 private SQLite scope/events·불변 trigger·
hash chain·exclusive 파일0600·fsync·원자 CAS를 [공유 저장 helper](../../scripts/private_lifecycle_history.py)로
분리해 기존 secure-import와 함께 사용한다. 기존 schema 문자열의 bytes/SHA가 같고 과거 scope/event 형식도
유지한다. 중앙 DB schema나 usage/release·원장·Credit의 새 회계기/권위를 만들지 않는다.

각 외부 단계는 현재 Kubernetes 주체·cluster/namespace UID·해당 resource의 현재 권한을 재검사한다.
생성은 node UID/boot·Ready/uncordoned도 필요하다. 정리는 이미 기록된 소유 UID와 현재 get/delete 권한을
검사하되 옛 boot·노드 건강·GPU·API 가동을 조건으로 요구하지 않는다. 기존 객체/제품 Secret/DB PVC·worker·
RBAC는 변경 대상이 아니다. 적용 대상은 고정 임시 Secret1·정책2·순차 Pod2뿐이다.

| 내구 상태 | 재개 동작 |
| --- | --- |
| CREATE intent만 있고 UID 없음 | Unknown 유지. 같은 POST 재전송·이름으로 adoption·정리 금지 |
| CREATE 응답 UID가 기록됨 | 현재 target/spec·같은 UID 재조회로 이어감. 추가 POST 없음 |
| DELETE intent와 소유 UID가 기록됨 | 현재 권한·GET 뒤 같은 UID 조건부 요청만 재시도 |
| 조건부 DELETE 뒤 API404 | API 객체의 시점 한정 부재만 기록. GPU 반환·fence·Credit 해제는 false |

첫 relay의 known UID·종료 상태·두 container의 실제 image ID·restart/exit·고정 ACK/witness report를 검사한다.
두 번째 Pod는 첫 report 수용 뒤에만 생성하며 같은 원본 DB의 전후 SHA와 첫 Pod의 최종 SHA까지 대조한다.
임의 log 필드/중복 JSON·업로드/회계 true·잘못된 head/UID/image는 수용하지 않는다. Secret 응답의 data나 임의
API 오류/log body를 journal/stdout에 보관하지 않는다. 정리는 생성 역순이고 다른 UID를 발견하면 중단한다.

native server dry-run에는 영속 UID/RV를 요구하지 않는다. Pod의 생략된 false, NetworkPolicy의 생략된 빈 ingress,
UID 조건부 요청에 대한 정상 Status의 선택적 UID도 구분한다. 이런 기본값은 강한 소유권·CAS 검사를 대체하지 않는다.

## 구현 결함 보정과 시험

계획의 embedded command가 dict 삽입 순서에 의존해 canonical JSON 재로드에서 불일치하던 결함을 수정했다.
중첩 target을 canonical 순서로 고정하며 unsafe plan의 재해시를 허용하지 않는다. 기존 실제 대상의 private plan은
같은 SHA로 `init/status`가 성공했고 이력 head0·생성 intent0이다. 이것은 로컬 operator 파일의 초기화이며 실제
source 인증이나 cluster 접촉이 아니다. 이 private 계획/자격을 저장소에 넣지 않는다.

신규77개는 새 lifecycle 파일76개와 계획 roundtrip 회귀1개다. 최종 관련8파일314/314·217.94초·exit0·실패/오류/
건너뜀0·경고2이며 전체5,999는1.45초 수집만이다. CREATE/DELETE 각 단계의 응답 유실, durable UID 재조회,
16동시 CAS, UID 교체, node boot 변경 뒤 정리, 첫 Pod 실패/두 번째 거절, report drift·SQL 불변/파일 권한과
[native adapter의 범위](../../tests/test_observation_node_relay_lifecycle.py)를 시험했다.
초기44실패/8통과의 직렬화 결함과 이전41/52/74/312통과는 최종 수에 더하지 않는다. mypy의 module 이름 중복은
`--explicit-package-bases`로 보정했다. actual 접촉·dry-run/create/delete·host ACK/자격 전송·DB 접속은0이다.

## 다음 실제 수용과 미완료 조건

node ACK/witness 쓰기와 source bearer의 제품 namespace 전달 범위 응답은 아직 미수신이다. 같은 승인 범위의
일반 개발/시험/재시도는 반복 승인 없이 진행한다. 독립 로컬 lifecycle 구현은 완료됐으나 이력 파일이나 flag를
실제 사용자 승인·allocation/fence 권한으로 승격하지 않는다. 원본 Gap/서명/key·Unknown·보존35DB·SQL/lock63·
원본11·동결45를 유지한다.

다음은 P1-O2의 fresh 대상/권한·API origin/CA·기존 writer 종료·source 인증→공식 CLI server dry-run→내구 UID
생성→실제 node ACK/witness→두 번째 Pod의 같은 원본 재시작→known UID 정리다. actual Status/defaults·image/CNI/
전송과 source 원문을 대조해야 하며 로컬 mock 수용이 이를 대신하지 않는다. 이후 실제 사용자 LWS 전체 신원/
철회/epoch/currentness, O3 독립 allocation/fence/기한/반환·같은 LWS 비영 중앙 정산, 지원 GPU·같은 설치 P2/P3·
고정 RC 전체 회귀가 남는다. 첫 배포판은 미완료다.
