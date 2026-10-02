# 노드 원본 outbox의 ACK 재개와 relay 준비

2026-10-03 KST, 기준 `c749ff7`의 개발 증분 v0.267이다. 제품 package v0.263·actual image v0.259/schema062는
유지한다. [앞선 실제 보관과 API 재시작](release-pilot-archive-restart-v0266.md)은 완료돼 반복하지 않는다.
이번에는 중앙에 이미 보관된 원문을 **노드 원본 outbox의 ACK/witness로 연결하는 실행 코드**와 private 계획을
구현했다. [검증 기록](../evidence/observation-node-relay-v0267-2026-10-03.json)을 함께 읽는다. 로컬 시험과 실제
대상의 읽기 전용 확인이며, 실제 node ACK 쓰기나 사용자 LWS 정산의 수용은 아니다.

## 구현과 실패 재개

[준비 도구](../../scripts/prepare_observation_node_relay.py)는 기존 registration의 source ID/epoch/revision과
cluster/node UID·boot를 재사용한다. namespace UID/주체·API selector·초기 SQLite SHA·원문 건수·session/head를
고정한다. 새 디렉터리0700·파일0600·exclusive 생성과 파일/디렉터리 fsync를 사용하며 동시 준비는 한 요청만
성공한다. `relay.private.json`과 source bearer는 저장소에 넣지 않는다. stdout은 계획 SHA/개수 등으로 제한한다.

계획은 immutable 입력 Secret1개, relay egress/API ingress NetworkPolicy2개, 순차 Pod2개다. 기존 v0.259 image를
`Never` pull로 사용하며 UID10001·비특권·drop ALL·read-only rootfs·GPU0이다. SA token·host PID/IPC/network,
NRI socket·새 observer/RBAC는 없다. hostPath는 해당 source의 기존 `outbox` 하나이며 `DirectoryOrCreate`나
상위 source/private key를 mount하지 않는다. init은 고정 SHA의 projected 입력만 regular 파일0600으로 복사한다.
tmpfs는 입력용이며 ACK/원문은 기존 node SQLite에 남는다. 제품 Secret/Deployment를 patch하는 계획도 아니다.

시험된 guard를 Pod command에 그대로 넣어 기존 `inspect_retained_outbox`, `ObservationOutbox.flush`와
`ObservationRemote`를 사용한다. 디렉터리 advisory flock 아래 owner/mode/link·schema/trigger/integrity·등록과
서명·단일 연속 head를 검사한다. 누락 파일·recovery journal·다른 scope/head·quarantine은 remote/쓰기 생성자
호출 전에 거절한다. 이 lock은 relay끼리만 직렬화하며 다른 observer의 중단이나 GPU fence를 증명하지 않는다.

처음 ACK/witness0이면 초기 SQLite SHA도 일치해야 한다. 정상 ACK 쓰기는 bytes를 바꾸므로 중간 실패 뒤에는
초기 파일 SHA를 다시 강제하지 않는다. 같은 등록/서명 원문/head·연속 ACK prefix·witness 진행과 현재 중앙
session/receipt/archive를 대조해 남은 ACK만 재개한다. witness commit→ACK 사이 중단이나 최종 ACK 뒤 응답
유실도 이력을 삭제하지 않고 재개한다. 두 번째 Pod는 완전 ACK와 같은 원문/head·중앙 현재성을 재검사한다.

이 증분은 이미 중앙에 있는 원문의 readback 수용이다. receipt 누락은 **POST 전에 중단**하며 기존 일반 outbox
재전송 경로를 대체하지 않는다. `delivered`는 기존 flush의 새 ACK 개수이고, 별도 `submitted=0`을 반환한다.
완전 ACK 뒤 재시작은 `delivered=0`이어야 한다. 현재성/epoch/head/receipt/archive 충돌은 기존 중단/quarantine을
따른다. 중앙 usage/release·원장·Credit 직접 변경이나 중복 회계기는 없으며 원문/Gap/Unknown을 유지한다.

## 실제 대상 확인과 검증 한계

2026-10-02 15:14:05 UTC 현재 Kubernetes 주체/cluster·제품 namespace UID·workstation1 UID/boot·Ready/
uncordoned·API Service/Deployment UID·selector/image를 전후 대조했다. 최종 metadata GET9개와 로컬 private
plan 생성은 성공했다. native Service8443의 named `targetPort=https`를 containerPort8443과 대조했다. 숫자형
targetPort만 기대했던 진단2회 실패는 보정했고 노드/Pod 장애로 해석하지 않는다. 초기 SQLite SHA는 과거 pin이며
이번 host에서 재조회한 해시가 아니다. source token 인증/전송, dry-run/create, host ACK/witness 쓰기와 DB 접속은0이다.

[시험](../../tests/test_prepare_observation_node_relay.py)은 fixture 서명 원문과 새 `/tmp` PostgreSQL을 사용한다.
신규62/62·최종8파일258/258·174.71초·exit0·실패/오류/건너뜀0·경고2다. 전체5,922는1.41초 수집만이다.
원본/ACK/witness 보존·부분 commit 재개·경쟁·응답 유실·현재성/epoch/receipt/archive 충돌·unsafe rehashed plan·
private 파일과 CLI 비밀 비출력을 검증한다. 실제 CNI·image 실행·node ACK/GPU 수용은 아니다. 최종 수집/통과 수와
초기 sandbox DB socket 제한/fsync 기대값 오류·fixture table 오기와 이전 실행은 최종 통과에 합산하지 않는다.
SQL/lock63·원본11·동결45·보존35DB와 비밀 제외·Ruff/format2·mypy1·문서 검사를 수용했다.

## 다음 필수 개발과 시험

같은 승인 범위의 개발·시험·재시도는 재승인 없이 진행한다. 다만 이번 actual relay의 **node ACK/witness 쓰기와
source bearer의 클러스터 Secret 전달**은 기존 read-only/운영자 사본 검사와 다른 영향이다. 그 변경분의 범위
질문은 이미 제시했고 응답 미수신이다. 일반 진행 승인을 새 host/credential 영향으로 확대하지 않는다.

다음은 P1-O2의 현재 권한/UID/boot·기존 writer 종료·source 인증→고정 계획의 server dry-run→내구 CREATE
intent/실제 UID 기록→첫 relay와 ACK 재개→두 번째 Pod의 같은 원본 재시작이다. 생성 응답이 불명확하면 같은
CREATE를 맹목 재전송하거나 이름만으로 adoption하지 않는다. 정리는 확인된 UID의 조건부 삭제로 임시 Pod/
정책/Secret만 대상으로 하며 원본 outbox/서명/Gap/key는 보존한다. **실제 변경 lifecycle operator와 uncertain
CREATE/DELETE 수용은 이 준비 도구만으로 구현·완료된 것이 아니다.**

이어 실제 사용자 LWS 전체 source/session/rank/Pod 연결·철회/epoch/currentness, P1-O3 독립 allocation/fence/
기한/반환·같은 LWS 비영 중앙 정산, 지원 GPU 다중 노드·동일 설치 P2/P3·고정 RC 전체 회귀를 수용한다.
첫 배포판은 미완료이며 이 guard나 metadata를 물리 반환 또는 actual 클러스터 수용으로 승격하지 않는다.
