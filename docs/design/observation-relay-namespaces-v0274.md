# 노드 relay와 API namespace 신원 분리

2026-10-03 KST, 기준 `c7270d3`의 개발 증분 v0.274다. [실제 PSA 거절](observation-relay-admission-v0273.md) 뒤
외부 자격 목적지 변경이 미승인인 동안 독립적인 로컬 계약·구현·실패/경쟁/재시작 시험을 진행했다.
[검증 기록](../evidence/observation-relay-namespaces-v0274-2026-10-03.json)을 따른다. 새 observer/회계기·namespace
정책 완화가 아니라 기존 outbox relay의 실행 위치 분리다. 실제 ACK/재시작·첫 배포판은 아직 미완료다.

## 신원과 객체 배치

[준비 도구](../../scripts/prepare_observation_node_relay.py)의 v1은 원래 target·계획 bytes와 SHA로 유지된다.
v2는 기존 `namespace/namespace_uid`를 **API 신원**으로 유지하고 `relay_namespace/relay_namespace_uid` 쌍을
추가한다. 불완전한 쌍·잘못된 이름/UUID·API 또는 cluster UID와의 alias를 거절한다. 새 plan은 별도 attempt/
private 디렉터리에 준비하며 옛 plan/journal을 덮어쓰지 않는다. 계약 downgrade/위험한 변경의 재해시도 거절한다.

Secret1·egress 정책1·비특권 GPU0 순차 Pod2는 relay namespace에 배치하고 API ingress 정책1은 제품 namespace에
남긴다. egress의 API namespace+Pod selector와 ingress의 relay namespace+Pod selector를 같은 peer 안에 함께
고정한다. DNS는 기존 kube-system/kube-dns로 한정한다. 정책을 wildcard로 넓히거나 namespace label/RBAC를
변경하지 않는다. CA·API TLS Host/SNI·기존 node/outbox·원문/head·source 등록/epoch·image는 그대로다.

v0.259 image에 넣는 `verify_existing/relay_existing` 함수의 source bytes는 변경하지 않았다. 기존 중앙 receipt/
archive readback과 `ObservationOutbox.flush`의 ACK/witness를 재사용하며 새 제출/usage/release·원장·Credit 경로는
없다. relay namespace로 API TLS origin을 바꾸지 않는다. ACK/readback·API 부재는 fence나 GPU 반환 권한이 아니다.

## 현재 권한과 내구 재개

[lifecycle CLI](../../scripts/run_observation_node_relay.py)는 실제 객체의 namespace로 resource/group/subresource
권한을 심사한다. 생성/관측은 API와 relay 두 namespace의 현재 UID·현재 주체/cluster·node/boot/Ready를 검사한다.
기록된 UID 정리는 해당 객체 namespace의 현재 UID/get/delete 권한을 검사하고 반대편 namespace나 node/API
건강을 요구하지 않는다. 반대편 신원 변경이 새 생성에는 차단 사유지만 그곳의 객체를 소유한 것으로 추정하지 않는다.
CREATE intent/UID 응답 유실은 Unknown으로 보존하고 재POST/adoption하지 않는다. 기존 journal schema/이력은 그대로다.

v2 `dry-run/create-next`는 기존 node ACK/source 전달 flag에 더해
`--approve-cross-namespace-source-token-delivery`를 요구한다. 없으면 Kubernetes 호출 전에 중단한다. 이미 만들어진
객체의 `observe/delete-next`에는 새 자격 전달 flag를 요구하지 않으며 기존 명시 범위 flag·plan/head CAS를 유지한다.
이 flag는 사용자의 목적지 변경 승인을 대신하지 않는다. 승인된 같은 작업은 단계마다 재승인하지 않는다.

[관리 capture 검사](../../scripts/check_observation_node_relay_capture.py)는 새 relay 배치와 별개로 원래 capture의
system namespace/UID를 조회한다. 새로운 relay 위치로 과거 writer 이력이나 원래 Gap을 다시 증명하지 않는다.

## 로컬 검증과 남은 실제 수용

로컬 시험은 배치/정책/TLS origin·두 namespace UID/권한·철회/신원 충돌·Unknown CREATE·CAS 경쟁·동일 journal
재시작/역순 UID 정리·현재 중앙 readback/원본 ACK·회계 불변을 다룬다. 신규58·최종7파일367/367·173.62초·exit0·
실패/오류/건너뜀0·경고2다. 전체6,149는1.45초 수집만이다. 선행49통과/7.56초를 중복 합산하지 않는다.
Ruff/format5·mypy3은 통과했다. 처음 mypy의 module mapping 오류는 `--explicit-package-bases`로 다시 검사했고
제품 typing 결함으로 바꾸지 않는다. 전체 수집은 실행/통과가 아니며 로컬 mock/새 `/tmp` DB는 실제 PSA·CNI·
host ACK·GPU 수용이 아니다.

공식 prepare/init/status로 별도 private v2 후보를 로컬에 준비했다. 원래 입력 SHA/등록/API target·node/outbox/head는
같고 신규 journal head0/intent0이다. relay UID는 v0.273의 마지막 조회 pin이며 이번 native 현재성/수용이 아니다.
옛 v1 plan·journal의 같은 SHA/head0도 로컬에서 재검증했다. 실제 cluster/source HTTP·host/socket·DB 직접 연결·
자격 목적지 변경·GPU·회계 접촉/변경은0이다. 제품 package v0.263·마지막 actual image v0.259/schema062를 구분한다.

다음 P1-O2는 기존 system namespace로 source Secret1·Pod2·egress1의 목적지 변경 범위가 확정되면 fresh 주체/
두 namespace UID/PSA·node/boot·관리 capture/source 인증→고정 v2 계획 server dry-run→첫 ACK/witness→같은 원본
두 번째 실행→역순 known UID 정리다. 이 범위 질문은 이미 제시됐고 아직 새 응답은 없다. 추가 선택 도구/기능 대신
이 실제 경로를 이어간다. 이후 사용자 LWS 전체 현재성·O3 독립 allocation/fence/반환·비영 중앙 정산·지원 GPU·
동일 설치 P2/P3·고정 RC 전체 회귀를 수용해야 한다.
