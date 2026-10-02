# 노드 relay의 관리 capture 범위 검증

2026-10-03 KST, 기준 `b63410a`의 개발 증분 v0.270이다. [source 사전 확인](observation-source-check-v0269.md)에
이어 기존 capture 이력과 현재 관리된 API 범위를 [공식 읽기 전용 CLI](../../scripts/check_observation_node_relay_capture.py)로
연결했다. [검증 기록](../evidence/observation-capture-check-v0270-2026-10-03.json)은 로컬 시험과 실제 조회를 구분한다.
관리된 capture의 계획 종료/정리 이력과 현재 API 부재를 확인했으며, 호스트 전체 writer 부재나 GPU fence는 아니다.

## 기존 이력과 신원의 재사용

기존 `LiveSessionLifecycleJournal.verify_retained_receipt`가 고정 receipt digest·schema·scope/events·hash chain과
기존 snapshot 재계산을 읽기 전용으로 검증한다. 원래 capture manifest·Secret·source bundle·signing key를
다시 읽지 않는다. [기존 private SQLite helper](../../scripts/private_lifecycle_history.py)를 재사용하며 schema bytes,
원문 receipt/journal과 생성·정리 방식은 유지한다. 새 이력 테이블·회계기·allocation/fence 권위를 만들지 않는다.

relay의 등록/source·registration digest·주체·node UID/boot와 capture target digest·원래 image build를 연결한다.
stage/observer의 성공 종료·exit0/restart0과 coordinator 최종 보고, `DurationElapsed`/duration30·session/sequence/head,
7객체 정리 이력을 요구한다. 실패 또는 legacy capture를 계획 종료로 소급 승격하지 않는다. 원래 capture image
v0.245와 relay image v0.259는 서로 다른 목적이므로 같게 강제하지 않고 각각 등록/build와 plan에 대조한다.

현재 조회는 같은 source의 원래 system namespace에서 Job·session Pod·기록된 stage child를 확인하고 source label의
Pod 목록을 두 번 조회한다. 이름을 재사용한 다른 UID도 부재로 받지 않으며, terminal Pod가 남아 있어도 API 범위가
정리됐다고 하지 않는다. 현재 주체/cluster/system namespace UID·node UID/boot·Ready와 get/list 권한을 각 조회에서
재검사한다. 원래 trial namespace는 이력 binding에만 쓰며 이미 종료된 trial의 건강을 무관한 system 조회 조건으로
요구하지 않는다. Job의 SelfSubjectAccessReview는 core group이 아닌 `batch/jobs`다.

## 실제 조회와 경계

2026-10-02 16:29:21~16:29:35 UTC에 공식 CLI exit0을 수용했다. 원래 receipt의 digest
`7310a605…61f8a7f4`와 event head `e99b6350…fda7d93`가 기존 이력과 일치했다. Job/session/stage child의 현재 부재와
source-labelled Pod 목록 두 번의 빈 결과를 확인했다. 조회 전후 원래 receipt와 journal의 전체 bytes/SHA도 같았다.
현재 namespace/node/boot·권한은 확인했지만 node 원본 outbox나 socket 상태는 다시 읽지 않았다.

`managed_capture_api_scope_clear`는 이 관리된 API 범위에 한정된다. 다른 namespace·임의 host process나
advisory lock에 참여하지 않는 writer의 부재를 증명하지 않으므로 `exclusive_host_writer_verified=false`다.
API404·Pod 종료·이력이나 해당 bool을 재실행 차단·fence·물리 반환·후속 host 쓰기 승인으로 해석하지 않는다.
socket의 과거 독립 원복 확인과 이번 미조회도 구분한다. source signing key·원래 Secret·host exec·source HTTP·
DB 직접 연결·클러스터 영속 객체/ACK·GPU/정산 변경은0이다. Gap/LocalClose와 Unknown을 보존한다.

## 시험과 다음 작업

신규43개·최종 관련6파일 수집/실행/통과304/304/304·186.55초·exit0·실패/오류/건너뜀0·경고2다.
전체6,085는1.49초 수집만이다. 선행43통과와 system Python import 실패는 최종 결과에 합산하지 않는다.
원래 manifest/key 없이 재시작 조회·schema/scope/event 변조·binding/terminal/UID 교체·권한 철회·조회 사이 변경·
불완전 list·CLI plan 경쟁/비밀 비출력을 시험했다. 실제 조회는 pytest 통과 수에 더하지 않는다.

다음은 P1-O2의 fresh node 원본 guard와 source/managed 범위 재검사→공식 lifecycle dry-run/create/observe→
node ACK/witness→같은 원본의 두 번째 Pod 재시작→known UID 정리다. node ACK 쓰기와 source bearer의 임시 Secret
전달 범위 응답은 미수신이며 이 검사로 승인하지 않는다. 같은 승인 범위는 재승인하지 않는다. 이후 실제 사용자
LWS 전체 현재성·O3 독립 allocation/fence/반환·같은 실행 비영 정산·지원 GPU·동일 설치 P2/P3·고정 RC 전체 회귀가
남는다. 제품 package v0.263·actual 제품 image v0.259/schema062이며 첫 배포판은 미완료다.
